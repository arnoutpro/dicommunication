import re
from pathlib import Path

from app.uids import IMPLEMENTATION_CLASS_UID, UID_ROOT, new_uid

APP = Path(__file__).resolve().parent.parent / "app"


def test_new_uid_uses_own_root_and_is_valid():
    uid = new_uid()
    assert uid.startswith("1.3.6.1.4.1.68233.")
    assert uid.is_valid and len(uid) <= 64
    assert new_uid() != uid


def test_implementation_class_uid_is_under_the_root():
    assert IMPLEMENTATION_CLASS_UID == UID_ROOT + "1"
    assert IMPLEMENTATION_CLASS_UID.is_valid


def test_app_never_uses_pydicoms_generate_uid_or_implementation_uid():
    """Every UID the program makes must come from app.uids, so none carries pydicom's root."""
    bad = []
    for path in APP.rglob("*.py"):
        if path.name == "uids.py":
            continue
        text = path.read_text(encoding="utf-8")
        if re.search(r"\bgenerate_uid\b|PYDICOM_IMPLEMENTATION_UID", text):
            bad.append(str(path.relative_to(APP)))
    assert not bad, bad


def test_generated_objects_carry_the_root():
    from app.tools.store import build_test_instance

    ds = build_test_instance()
    for value in (ds.SOPInstanceUID, ds.StudyInstanceUID, ds.SeriesInstanceUID, ds.file_meta.ImplementationClassUID):
        assert str(value).startswith(UID_ROOT)
