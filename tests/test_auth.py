"""Accounts, sessions, lockout and the permission table (app/auth.py)."""

from __future__ import annotations

import time
from pathlib import Path

import pytest

from app import auth
from app.auth import ADMIN, OPERATOR, PUBLIC, VIEWER, AuthError

GOOD = "correct horse battery"


# --- passwords -----------------------------------------------------------------


def test_a_password_is_hashed_with_a_salt_and_verified() -> None:
    first, second = auth.hash_password(GOOD), auth.hash_password(GOOD)
    assert first != second and first.startswith("$argon2id$v=19$") and GOOD not in first  # a different random salt each time
    assert auth.verify_password(GOOD, first) and not auth.verify_password(GOOD + "x", first)
    assert not auth.verify_password(GOOD, "not a hash") and not auth.verify_password(GOOD, "md5$1$2$3$4$5")
    assert not auth.verify_password(GOOD, "$argon2id$v=19$m=8,t=1,p=1$bm90IGEgaGFzaA$bm90IGEgaGFzaA")  # damaged: no answer, no crash
    old = auth.hash_scrypt(GOOD, n=2**10)  # an account made before Argon2id
    assert old.startswith("scrypt$1024$") and auth.verify_password(GOOD, old) and not auth.verify_password(GOOD + "x", old)


@pytest.mark.parametrize(
    ("password", "message"),
    [("short", "at least 12"), ("x" * 300, "at most"), ("aaaaaaaaaaaaaaaa", "repetitive"), ("alice-the-admin", "same as the username")],
)
def test_weak_passwords_are_refused(password, message) -> None:
    with pytest.raises(AuthError, match=message):
        auth.check_password_rules(password, "alice-the-admin")


def test_usernames_are_checked() -> None:
    assert auth.check_username(" alice.b ") == "alice.b"
    for bad in ("", "ab", "has space", "semi;colon", "x" * 41):
        with pytest.raises(AuthError):
            auth.check_username(bad)


# --- users ---------------------------------------------------------------------


@pytest.fixture
def users(tmp_path: Path) -> auth.UserStore:
    return auth.UserStore(tmp_path)


def test_users_are_stored_as_hashes_and_survive_a_restart(users: auth.UserStore, tmp_path: Path) -> None:
    assert not users.has_users()
    alice = users.add("Alice", GOOD, ADMIN)
    assert users.has_users() and "correct horse" not in (tmp_path / "users.json").read_text()
    again = auth.UserStore(tmp_path)
    assert again.by_username("alice").id == alice.id and again.get(alice.id).role == ADMIN
    assert auth.verify_password(GOOD, again.by_username("ALICE").password_hash)


def test_a_username_can_only_be_used_once_in_any_case(users: auth.UserStore) -> None:
    users.add("alice", GOOD, ADMIN)
    with pytest.raises(AuthError, match="already taken"):
        users.add("ALICE", GOOD + "2", OPERATOR)


def test_the_last_active_administrator_cannot_be_removed_demoted_or_disabled(users: auth.UserStore) -> None:
    alice = users.add("alice", GOOD, ADMIN)
    for action in (lambda: users.delete(alice.id), lambda: users.set_role(alice.id, OPERATOR), lambda: users.set_disabled(alice.id, True)):
        with pytest.raises(AuthError, match="at least one active administrator"):
            action()
    bob = users.add("bobby", GOOD + "b", ADMIN)
    users.set_role(bob.id, OPERATOR)  # fine: alice is still an administrator
    assert users.get(bob.id).role == OPERATOR
    users.set_disabled(bob.id, True)
    users.delete(bob.id)
    assert users.by_username("bobby") is None


def test_changing_a_password_replaces_the_hash_and_checks_the_rules(users: auth.UserStore) -> None:
    alice = users.add("alice", GOOD, ADMIN)
    with pytest.raises(AuthError):
        users.set_password(alice.id, "short")
    users.set_password(alice.id, "a brand new passphrase")
    assert auth.verify_password("a brand new passphrase", users.get(alice.id).password_hash)
    assert not auth.verify_password(GOOD, users.get(alice.id).password_hash)


def test_a_damaged_users_file_reads_as_no_users(tmp_path: Path) -> None:
    (tmp_path / "users.json").write_text("{not json")
    assert auth.UserStore(tmp_path).list() == []


# --- sessions ------------------------------------------------------------------


def test_a_session_expires_when_idle_and_when_old() -> None:
    now = [1000.0]  # a fake clock: the test must not depend on how fast the machine runs
    sessions = auth.SessionStore(idle_seconds=15, absolute_seconds=50, clock=lambda: now[0])
    token = sessions.create("u1")
    assert sessions.get(token).user_id == "u1" and sessions.get("wrong") is None and sessions.get("") is None
    now[0] += 10
    assert sessions.get(token) is not None  # seen again: the idle clock restarts
    now[0] += 20
    assert sessions.get(token) is None  # idle too long
    long = auth.SessionStore(idle_seconds=500, absolute_seconds=20, clock=lambda: now[0])
    token = long.create("u1")
    now[0] += 12
    assert long.get(token) is not None  # in use, and still young
    now[0] += 12
    assert long.get(token) is None  # too old even though it was in use
    edge = auth.SessionStore(idle_seconds=15, absolute_seconds=50, clock=lambda: now[0])
    token = edge.create("u1")
    now[0] += 15
    assert edge.get(token) is not None  # exactly the limit is still fine; only longer expires
    now[0] += 15.01
    assert edge.get(token) is None


def test_signing_out_and_changing_a_password_end_sessions() -> None:
    sessions = auth.SessionStore()
    keep, other, someone_else = sessions.create("u1"), sessions.create("u1"), sessions.create("u2")
    sessions.delete_user("u1", keep=keep)
    assert sessions.get(keep) and sessions.get(other) is None and sessions.get(someone_else)
    sessions.delete(keep)
    assert sessions.get(keep) is None


def test_tokens_are_not_kept_in_the_clear() -> None:
    sessions = auth.SessionStore()
    token = sessions.create("u1")
    assert token not in sessions._sessions and len(token) >= 40


# --- lockout -------------------------------------------------------------------


def test_repeated_wrong_passwords_lock_the_name_and_the_address() -> None:
    limiter = auth.LoginLimiter(lock_after=3, lock_seconds=0.3)
    for _ in range(2):
        limiter.failed("alice", "10.0.0.9")
    assert limiter.wait("alice", "10.0.0.9") == 0
    limiter.failed("Alice", "10.0.0.9")
    assert limiter.wait("alice", "10.0.0.9") >= 1
    assert limiter.wait("alice", "10.0.0.77") >= 1  # the name is locked wherever it comes from
    assert limiter.wait("someone-else", "10.0.0.9") >= 1  # and the address, whatever the name
    assert limiter.wait("someone-else", "10.0.0.50") == 0
    time.sleep(0.35)
    assert limiter.wait("alice", "10.0.0.9") == 0  # the lock runs out


def test_a_good_login_clears_the_count() -> None:
    limiter = auth.LoginLimiter(lock_after=3, lock_seconds=60)
    limiter.failed("alice", "10.0.0.9")
    limiter.failed("alice", "10.0.0.9")
    limiter.succeeded("alice", "10.0.0.9")
    limiter.failed("alice", "10.0.0.9")
    assert limiter.wait("alice", "10.0.0.9") == 0


# --- the permission table ------------------------------------------------------


@pytest.mark.parametrize(
    ("method", "path", "role"),
    [
        ("GET", "/static/css/app.css", PUBLIC),
        ("GET", "/health", PUBLIC),
        ("POST", "/login", PUBLIC),
        ("GET", "/lite", VIEWER),
        ("GET", "/lite/api/status", VIEWER),
        ("GET", "/lite/api/history", VIEWER),
        ("GET", "/", OPERATOR),
        ("GET", "/router", OPERATOR),
        ("POST", "/router", ADMIN),
        ("POST", "/router/abc123/delete", ADMIN),
        ("POST", "/router/abc123/run-now", OPERATOR),
        ("GET", "/router/abc123/runs", OPERATOR),
        ("POST", "/tools/c-find-advanced/run", OPERATOR),
        ("GET", "/tools/dicom-import/abc", OPERATOR),
        ("POST", "/tools/hl7-send/run", OPERATOR),
        ("GET", "/config/remotes", ADMIN),
        ("POST", "/config/transfer/export", ADMIN),
        ("GET", "/config/users", ADMIN),
        ("GET", "/logs/download", ADMIN),
        ("POST", "/api/fs/pick-directory", ADMIN),
        ("GET", "/api/remotes", ADMIN),
        ("POST", "/api/tools/c-find/run", OPERATOR),
        ("GET", "/something/nobody/planned", ADMIN),  # deny by default
        ("DELETE", "/lite", ADMIN),  # a method the rule does not list falls through
    ],
)
def test_who_may_use_which_url(method, path, role) -> None:
    assert auth.policy_for(method, path).role == role


def test_roles_rank_and_allow() -> None:
    assert auth.allows(ADMIN, OPERATOR) and auth.allows(OPERATOR, OPERATOR) and auth.allows(OPERATOR, VIEWER)
    assert not auth.allows(VIEWER, OPERATOR) and not auth.allows(OPERATOR, ADMIN) and not auth.allows(None, VIEWER)
    assert auth.allows(None, PUBLIC)


@pytest.mark.parametrize(
    ("target", "expected"),
    [("/tools/dicom-import", "/tools/dicom-import"), ("/router?x=1", "/router?x=1"), ("", "/"), ("https://evil.example/", "/"), ("//evil.example", "/"), ("/\\evil", "/"), ("/a\r\nSet-Cookie: x", "/"), ("javascript:alert(1)", "/")],
)
def test_the_page_to_return_to_is_always_on_this_site(target, expected) -> None:
    assert auth.safe_next(target) == expected


def test_network_exposure_is_read_from_the_environment() -> None:
    assert not auth.network_exposed({})
    assert not auth.network_exposed({"DICOMM_LISTEN_HOST": "127.0.0.1"})
    assert not auth.network_exposed({"DICOMM_HTTP_BIND": "127.0.0.1"})
    assert auth.network_exposed({"DICOMM_LISTEN_HOST": "0.0.0.0"})
    assert auth.network_exposed({"DICOMM_HTTP_BIND": "0.0.0.0"})
    assert auth.network_exposed({"DICOMM_LISTEN_HOST": "10.1.2.3"})


def test_login_is_required_once_an_account_exists_or_when_exposed(tmp_path: Path) -> None:
    state = auth.AuthState(users=auth.UserStore(tmp_path))
    assert not state.required()
    state.users.add("alice", GOOD, ADMIN)
    assert state.required()
    assert auth.AuthState(users=auth.UserStore(tmp_path / "empty"), exposed=True).required()


def test_landing_page_depends_on_the_role() -> None:
    assert auth.landing_for(VIEWER) == "/lite" and auth.landing_for(OPERATOR) == "/" and auth.landing_for(ADMIN) == "/"


def test_the_real_argon2id_setting_works_and_has_more_memory_than_owasps_minimum() -> None:
    from argon2 import PasswordHasher

    from app import auth

    assert (auth.ARGON2_MEMORY_KIB_DEFAULT, auth.ARGON2_TIME_DEFAULT) == (128 * 1024, 2)
    assert auth.ARGON2_MEMORY_KIB_DEFAULT >= 19 * 1024 and auth.ARGON2_TIME_DEFAULT >= 2  # OWASP's minimum: 19 MiB, 2 passes, 1 lane
    real = PasswordHasher(time_cost=auth.ARGON2_TIME_DEFAULT, memory_cost=auth.ARGON2_MEMORY_KIB_DEFAULT, parallelism=1)
    stored = real.hash("correct horse battery staple")
    assert "$argon2id$v=19$m=131072,t=2,p=1$" in stored
    assert auth.verify_password("correct horse battery staple", stored) and not auth.verify_password("another password!!", stored)


def test_an_unknown_username_costs_as_much_as_a_known_one() -> None:
    from app import auth

    # The throwaway hash for an unknown (or disabled) name has the current cost (and is Argon2id), so the answer takes as long.
    dummy = auth._dummy_hash()
    assert dummy.startswith("$argon2id$") and not auth.needs_rehash(dummy)
    assert dummy.split("$")[3] == auth.hash_password("correct horse battery staple").split("$")[3]  # the same m, t and p


def test_a_scrypt_hash_is_recognised_waited_for_and_upgraded_at_sign_in(tmp_path) -> None:
    import time

    from app import auth

    old = auth.hash_scrypt("correct horse battery staple", n=2**8)  # an account made with the earlier hash
    assert auth.needs_rehash(old) and not auth.needs_rehash(auth.hash_password("correct horse battery staple"))
    assert auth.needs_rehash("$argon2id$not a valid hash") is True  # damaged: treated as needing a new one, no crash
    # An Argon2id hash made with other settings than the current ones is upgraded too (the tests' settings: 8 KiB, 1 pass).
    from argon2 import PasswordHasher

    assert auth.needs_rehash(PasswordHasher(time_cost=1, memory_cost=8, parallelism=1).hash("x" * 14)) is False
    assert auth.needs_rehash(PasswordHasher(time_cost=1, memory_cost=16, parallelism=1).hash("x" * 14)) is True
    # The wait for an old hash: the rest of the time one current check takes (a current hash has none).
    auth._COST_SECONDS[:] = [0.2]
    start = time.perf_counter()
    auth.pad_to_current_cost("wrong", old)
    assert time.perf_counter() - start >= 0.19
    current = auth.hash_password("correct horse battery staple")  # made before the timer: hashing is the slow part on a busy runner
    start = time.perf_counter()
    auth.pad_to_current_cost("wrong", current)
    assert time.perf_counter() - start < 0.1
    store = auth.UserStore(tmp_path)
    user = store.add("alice", "correct horse battery staple", "admin")
    assert store.upgrade_hash(user.id, "correct horse battery staple", old) is False  # not the hash that is stored: left alone
    store._change(user.id, lambda u, _all: setattr(u, "password_hash", old))
    assert store.upgrade_hash(user.id, "correct horse battery staple", old) is True
    upgraded = store.get(user.id).password_hash
    assert upgraded.startswith("$argon2id$") and not auth.needs_rehash(upgraded) and auth.verify_password("correct horse battery staple", upgraded)


def test_signing_in_with_a_scrypt_hash_works_and_upgrades_it(tmp_path) -> None:
    from fastapi.testclient import TestClient

    from app import auth
    from app.main import create_app
    from app.store import ConfigStore

    store = ConfigStore(tmp_path)
    app = create_app(store)
    users = app.state.auth.users
    user = users.add("alice", "correct horse battery staple", "admin")
    old = auth.hash_scrypt("correct horse battery staple", n=2**8)
    users._change(user.id, lambda u, _all: setattr(u, "password_hash", old))
    auth._COST_SECONDS[:] = [0.01]
    with TestClient(app, base_url="http://localhost") as client:
        wrong = client.post("/login", data={"username": "alice", "password": "wrong wrong wrong"}, follow_redirects=False)
        assert wrong.status_code == 401 and users.get(user.id).password_hash == old  # a wrong password changes nothing
        right = client.post("/login", data={"username": "alice", "password": "correct horse battery staple"}, follow_redirects=False)
        assert right.status_code == 303
    now = users.get(user.id).password_hash
    assert now != old and now.startswith("$argon2id$") and not auth.needs_rehash(now)
