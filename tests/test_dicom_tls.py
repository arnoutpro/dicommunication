"""Optional DICOM TLS: outgoing associations to a node set up for TLS, and the plain-language reasons when it fails."""

from __future__ import annotations

import datetime as dt
import ipaddress
import ssl
import time

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID
from pynetdicom.sop_class import Verification as VerificationUID
from pynetdicom import AE

from app import dicom_tls
from app.dicom_client import associate, reject_reason
from app.models import LocalAE, RemoteNode
from app.node_test import test_remote as run_node_test
from tests.test_router_scheduler import _free_port

LOCAL = LocalAE(ae_title="DICOMM", timeout_seconds=3)


def _key():
    return ec.generate_private_key(ec.SECP256R1())


def _pem_key(key) -> bytes:
    return key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())


def _make(subject: str, issuer=None, issuer_key=None, *, ca=False, names=(), addresses=(), client=False, days=30, start=-1):
    key = _key()
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, subject)])
    now = dt.datetime.now(dt.timezone.utc)
    builder = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(issuer.subject if issuer is not None else name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now + dt.timedelta(days=start))
        .not_valid_after(now + dt.timedelta(days=start + days))
        .add_extension(x509.BasicConstraints(ca=ca, path_length=None), critical=True)
    )
    alt = [x509.DNSName(n) for n in names] + [x509.IPAddress(ipaddress.ip_address(a)) for a in addresses]
    if alt:
        builder = builder.add_extension(x509.SubjectAlternativeName(alt), critical=False)
    usage = ExtendedKeyUsageOID.CLIENT_AUTH if client else ExtendedKeyUsageOID.SERVER_AUTH
    if not ca:
        builder = builder.add_extension(x509.ExtendedKeyUsage([usage]), critical=False)
    cert = builder.sign(issuer_key or key, hashes.SHA256())
    return cert, key


@pytest.fixture()
def pki(tmp_path):
    """A CA, a server certificate for 127.0.0.1, one for another name, an expired one, and a client certificate."""
    files: dict[str, str] = {}

    def save(label: str, cert, key=None):
        path = tmp_path / f"{label}.pem"
        path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
        files[label] = str(path)
        if key is not None:
            key_path = tmp_path / f"{label}.key"
            key_path.write_bytes(_pem_key(key))
            files[f"{label}_key"] = str(key_path)

    ca, ca_key = _make("Test CA", ca=True, days=365)
    save("ca", ca)
    save("server", *_make("server", ca, ca_key, addresses=["127.0.0.1"]))
    save("other_name", *_make("other", ca, ca_key, names=["pacs.example"]))
    save("expired", *_make("old", ca, ca_key, addresses=["127.0.0.1"], days=10, start=-40))
    save("self_signed", *_make("selfsigned", addresses=["127.0.0.1"]))
    save("client", *_make("workstation", ca, ca_key, client=True))
    other_ca, other_key = _make("Other CA", ca=True, days=365)
    save("other_ca", other_ca)
    save("stranger", *_make("stranger", other_ca, other_key, client=True))
    return files


def _server(cert: str, key: str, *, ca: str | None = None, require_client: bool = False, plain: bool = False):
    port = _free_port()
    ae = AE(ae_title="TLS_SCP")
    ae.add_supported_context(VerificationUID)
    context = None
    if not plain:
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(cert, key)
        if require_client:
            context.load_verify_locations(ca)
            context.verify_mode = ssl.CERT_REQUIRED
    server = ae.start_server(("127.0.0.1", port), block=False, ssl_context=context)
    time.sleep(0.05)
    return server, port


def _node(port: int, **extra) -> RemoteNode:
    return RemoteNode(name="pacs", ae_title="TLS_SCP", host="127.0.0.1", port=port, **extra)


def _echo(remote: RemoteNode):
    _ae, assoc = associate(LOCAL, remote, [VerificationUID])
    try:
        return assoc.is_established, reject_reason(assoc)
    finally:
        if assoc.is_established:
            assoc.release()


def test_a_node_without_tls_is_not_changed() -> None:
    node = RemoteNode(name="n", ae_title="N", host="127.0.0.1", port=104)
    assert node.tls is False and dicom_tls.tls_args(node) is None


def test_a_client_key_needs_its_certificate() -> None:
    with pytest.raises(ValueError, match="client certificate"):
        RemoteNode(name="n", ae_title="N", host="h", port=104, tls=True, tls_client_key="/x/key.pem")


def test_tls_works_with_the_authority_set(pki) -> None:
    server, port = _server(pki["server"], pki["server_key"])
    try:
        ok, _ = _echo(_node(port, tls=True, tls_ca_file=pki["ca"]))
    finally:
        server.shutdown()
    assert ok


def test_an_untrusted_authority_is_explained_and_verification_can_be_turned_off(pki) -> None:
    server, port = _server(pki["server"], pki["server_key"])
    try:
        ok, why = _echo(_node(port, tls=True))
        assert not ok and "authority" in why and "CA certificate" in why
        ok, _ = _echo(_node(port, tls=True, tls_verify=False))
    finally:
        server.shutdown()
    assert ok


def test_a_self_signed_expired_or_misnamed_certificate_is_explained(pki) -> None:
    for label, words in (("self_signed", "self-signed"), ("expired", "expired"), ("other_name", "not made out for the address")):
        server, port = _server(pki[label], pki[f"{label}_key"])
        try:
            ok, why = _echo(_node(port, tls=True, tls_ca_file="" if label == "self_signed" else pki["ca"]))
        finally:
            server.shutdown()
        assert not ok and words in why, (label, why)


def test_the_host_name_check_can_be_turned_off(pki) -> None:
    server, port = _server(pki["other_name"], pki["other_name_key"])
    try:
        ok, _ = _echo(_node(port, tls=True, tls_ca_file=pki["ca"], tls_check_hostname=False))
    finally:
        server.shutdown()
    assert ok


def test_a_plain_port_and_a_missing_file_are_explained(pki) -> None:
    server, port = _server("", "", plain=True)
    try:
        ok, why = _echo(_node(port, tls=True, tls_ca_file=pki["ca"]))
    finally:
        server.shutdown()
    assert not ok and "did not answer with TLS" in why
    assert "not found" in dicom_tls.probe(_node(port, tls=True, tls_ca_file="/nowhere/ca.pem"))


def test_mutual_tls_needs_the_client_certificate(pki) -> None:
    server, port = _server(pki["server"], pki["server_key"], ca=pki["ca"], require_client=True)
    try:
        ok, why = _echo(_node(port, tls=True, tls_ca_file=pki["ca"]))
        assert not ok and ("client certificate" in why or "closed the connection" in why), why
        ok, _ = _echo(_node(port, tls=True, tls_ca_file=pki["ca"], tls_client_cert=pki["client"], tls_client_key=pki["client_key"]))
        assert ok
        ok, _ = _echo(_node(port, tls=True, tls_ca_file=pki["ca"], tls_client_cert=pki["stranger"], tls_client_key=pki["stranger_key"]))
        assert not ok  # a certificate from another authority is refused
    finally:
        server.shutdown()


def test_the_node_test_says_why_the_tls_association_failed(pki) -> None:
    server, port = _server(pki["server"], pki["server_key"])
    try:
        result = run_node_test(LOCAL, _node(port, tls=True), dest_ae="DICOMM", storage_ready=False)
    finally:
        server.shutdown()
    association = next(check for check in result.checks if check.name == "Association")
    assert not result.ok and "authority" in association.message


def test_the_form_saves_tls_and_the_file_paths_are_never_exported(tmp_path) -> None:
    import json

    from fastapi.testclient import TestClient

    from app.main import create_app
    from app.settings_transfer import export_settings
    from app.store import ConfigStore

    store = ConfigStore(tmp_path / "config")
    data = {
        "name": "pacs", "ae_title": "PACS", "host": "127.0.0.1", "port": "2762",
        "tls": "on", "tls_check_hostname": "on", "tls_ca_file": "/secure/ca.pem",
        "tls_client_cert": "/secure/client.pem", "tls_client_key": "/secure/client.key",
    }
    with TestClient(create_app(store)) as client:
        assert client.post("/config/remotes", data=data, follow_redirects=False).status_code == 303
        node = store.load().remotes[0]
        assert node.tls and not node.tls_verify and node.tls_check_hostname and node.tls_client_key == "/secure/client.key"
        assert "TLS" in client.get("/config/remotes").text
        page = client.get(f"/config/remotes?edit={node.id}").text
        assert "/secure/ca.pem" in page
        refused = client.post("/config/remotes", data={**data, "tls_client_cert": ""}, follow_redirects=False)
        assert refused.status_code == 400 and "client certificate" in refused.text
    exported = json.dumps(export_settings(store, ["remotes"]))
    assert '"tls": true' in exported and "/secure" not in exported


def _listener(tmp_path, **local):
    from app.mwl_scp import WorklistSCP
    from app.store import ConfigStore

    store = ConfigStore(tmp_path / "config")
    port = _free_port()
    store.save_local(LocalAE(ae_title="DICOMM", host="127.0.0.1", port=port, storage_scp_enabled=True, **local))
    scp = WorklistSCP(store)
    scp.start()
    return store, scp, port


def _call(port: int, **extra):
    node = RemoteNode(name="me", ae_title="DICOMM", host="127.0.0.1", port=port, **extra)
    return _echo(node)


def test_the_listener_is_plain_unless_tls_is_ticked(tmp_path) -> None:
    store, scp, port = _listener(tmp_path)
    try:
        assert scp.running and _call(port)[0]
        ok, why = _call(port, tls=True, tls_verify=False)
        assert not ok  # a TLS client cannot talk to a plain listener
    finally:
        scp.stop()


def test_the_listener_serves_the_apps_own_certificate_over_tls(tmp_path) -> None:
    store, scp, port = _listener(tmp_path, tls=True)
    try:
        assert scp.running and scp.last_error is None
        own = str(store.data_dir / "tls" / "cert.pem")
        assert _call(port, tls=True, tls_ca_file=own)[0]
        assert _call(port, tls=True, tls_verify=False)[0]
        ok, why = _call(port, tls=True)
        assert not ok and "self-signed" in why
        assert not _call(port)[0]  # a plain client is refused
    finally:
        scp.stop()


def test_the_listener_can_require_a_client_certificate(tmp_path, pki) -> None:
    store, scp, port = _listener(
        tmp_path, tls=True, tls_cert_file=pki["server"], tls_key_file=pki["server_key"],
        tls_ca_file=pki["ca"], tls_require_client_cert=True,
    )
    try:
        assert scp.running
        assert not _call(port, tls=True, tls_ca_file=pki["ca"])[0]
        assert _call(port, tls=True, tls_ca_file=pki["ca"], tls_client_cert=pki["client"], tls_client_key=pki["client_key"])[0]
        assert not _call(port, tls=True, tls_ca_file=pki["ca"], tls_client_cert=pki["stranger"], tls_client_key=pki["stranger_key"])[0]
    finally:
        scp.stop()


def test_a_missing_certificate_stops_the_listener_with_a_reason(tmp_path) -> None:
    _store, scp, _port = _listener(tmp_path, tls=True, tls_cert_file="/nowhere/cert.pem")
    assert not scp.running and "not found" in scp.last_error


def test_the_local_tls_rules_and_export(tmp_path) -> None:
    import json

    from app.settings_transfer import export_settings
    from app.store import ConfigStore

    with pytest.raises(ValueError, match="CA certificate"):
        LocalAE(tls=True, tls_require_client_cert=True)
    with pytest.raises(ValueError, match="certificate file"):
        LocalAE(tls=True, tls_key_file="/x/key.pem")
    store = ConfigStore(tmp_path / "config")
    store.save_local(LocalAE(tls=True, tls_cert_file="/secure/cert.pem", tls_key_file="/secure/key.pem", tls_ca_file="/secure/ca.pem"))
    exported = json.dumps(export_settings(store, ["local"]))
    assert '"tls": true' in exported and "/secure" not in exported


def test_a_node_that_closes_right_after_the_handshake_is_reported(pki) -> None:
    """Some systems drop the alert that says why a certificate was refused and just close the connection."""
    import socket as _socket
    import ssl as _ssl
    import threading as _threading

    context = _ssl.SSLContext(_ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(pki["server"], pki["server_key"])
    listener = _socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen(2)
    port = listener.getsockname()[1]

    def serve() -> None:
        conn, _ = listener.accept()
        try:
            context.wrap_socket(conn, server_side=True).close()  # handshake done, then gone, with no alert
        except OSError:
            pass

    _threading.Thread(target=serve, daemon=True).start()
    try:
        reason = dicom_tls.probe(_node(port, tls=True, tls_ca_file=pki["ca"]))
    finally:
        listener.close()
    assert reason and "closed the connection" in reason, reason
