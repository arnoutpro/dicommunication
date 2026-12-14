from __future__ import annotations

from pydicom.dataset import Dataset

from app.tools.anon_engine import AnonBatch
from app.tools.anon_verify import Fingerprint, describe, verify_files
from tests.test_anonymize import _make_instance


def _write(tmp_path, ds: Dataset, name: str = "a.dcm"):
    path = tmp_path / name
    ds.save_as(path, enforce_file_format=True)
    return [path]


def _instance() -> Dataset:
    return _make_instance("1.2.3.1", "1.2.3.1.1", "1.2.3.1.1.1")


def _anonymized(mode: str, **kwargs) -> tuple[Dataset, Fingerprint]:
    ds = _instance()
    fp = Fingerprint()
    fp.add(ds)
    return AnonBatch().anonymize(ds, mode, **kwargs), fp


def test_nuke_leaves_nothing_to_find(tmp_path) -> None:
    ds, fp = _anonymized("nuke")
    report = verify_files(_write(tmp_path, ds), fp)
    assert report.clean and report.files == 1
    assert describe(report, "nuke")[0] is True


def test_unchanged_files_are_flagged_without_echoing_values(tmp_path) -> None:
    ds = _instance()
    fp = Fingerprint()
    fp.add(ds)
    report = verify_files(_write(tmp_path, ds), fp)
    ok, message = describe(report, "nuke")
    assert not ok
    assert "PatientName" in message and "PatientID" in message and "StudyInstanceUID" in message
    assert "DOE" not in message and "12345" not in message


def test_remove_patient_misses_a_name_inside_a_sequence_and_a_private_tag(tmp_path) -> None:
    ds = _instance()
    ds.ProtocolName = "Called by Jane DOE^JANE at home"
    item = Dataset()
    item.PatientName = "DOE^JANE"
    ds.OtherPatientIDsSequence = [item]
    ds.add_new(0x00111001, "LO", "id 12345 private")
    fp = Fingerprint()
    fp.add(ds)
    out = AnonBatch().anonymize(ds, "remove_patient", remove_patient_erase=True)
    report = verify_files(_write(tmp_path, out), fp)
    ok, message = describe(report, "remove_patient")
    assert not ok
    assert "(0018,1030) ProtocolName" in message
    assert "(0010,0010) PatientName" in message  # the one inside the sequence
    assert "(0011,1001) private" in message


def test_custom_mode_reports_what_it_kept_but_does_not_fail(tmp_path) -> None:
    ds, fp = _anonymized("custom", custom_actions={"PatientName": {"action": "erase"}})
    ok, message = describe(verify_files(_write(tmp_path, ds), fp), "custom")
    assert ok
    assert "PatientID" in message and "Custom mode" in message


def test_short_values_only_match_as_a_whole_value(tmp_path) -> None:
    ds = _instance()
    ds.PatientID = "7"
    ds.StudyDescription = "Series 7 of 17"
    fp = Fingerprint()
    fp.add(ds)
    out = AnonBatch().anonymize(ds, "remove_patient", remove_patient_erase=True)
    report = verify_files(_write(tmp_path, out), fp)
    assert "(0008,1030) StudyDescription" not in report.leaks


def test_burned_in_originals_are_mentioned(tmp_path) -> None:
    ds = _instance()
    ds.BurnedInAnnotation = "YES"
    fp = Fingerprint()
    fp.add(ds)
    out = AnonBatch().anonymize(ds, "nuke")
    ok, message = describe(verify_files(_write(tmp_path, out), fp), "nuke")
    assert ok and "Dicom Pixel Redact" in message


def test_an_unreadable_file_fails_the_check(tmp_path) -> None:
    bad = tmp_path / "bad.dcm"
    bad.write_bytes(b"")
    report = verify_files([bad], Fingerprint())
    assert not report.clean and describe(report, "nuke")[0] is False
