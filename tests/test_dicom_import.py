"""DICOM import: scan a folder, edit, send (app/dicom_import.py)."""

from __future__ import annotations

import io
import socket
import threading
import time
from pathlib import Path

import numpy as np
import pytest
from pydicom import dcmread
from pydicom.dataset import Dataset, FileDataset, FileMetaDataset
from pydicom.fileset import FileSet
from pydicom.sequence import Sequence
from pydicom.uid import (
    CTImageStorage,
    ExplicitVRLittleEndian,
    ImplicitVRLittleEndian,
    RLELossless,
    generate_uid,
)
from pynetdicom import AE, evt

from app import dicom_import as di
from app.models import LocalAE, RemoteNode, WorklistEntry


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def make_file(
    folder: Path,
    name: str,
    *,
    patient_id: str = "P1",
    patient_name: str = "DOE^JANE",
    study_uid: str | None = None,
    series_uid: str | None = None,
    sop_uid: str | None = None,
    number: int = 1,
    modality: str = "CT",
    **extra: str,
) -> tuple[Path, Dataset]:
    folder.mkdir(parents=True, exist_ok=True)
    sop_uid = sop_uid or str(generate_uid())
    meta = FileMetaDataset()
    meta.MediaStorageSOPClassUID = CTImageStorage
    meta.MediaStorageSOPInstanceUID = sop_uid
    meta.TransferSyntaxUID = ExplicitVRLittleEndian
    path = folder / name
    ds = FileDataset(str(path), {}, file_meta=meta, preamble=b"\0" * 128)
    ds.SOPClassUID = CTImageStorage
    ds.SOPInstanceUID = sop_uid
    ds.StudyInstanceUID = study_uid or str(generate_uid())
    ds.SeriesInstanceUID = series_uid or str(generate_uid())
    ds.PatientName = patient_name
    ds.PatientID = patient_id
    ds.PatientBirthDate = "19800101"
    ds.PatientSex = "F"
    ds.StudyDate = "20261101"
    ds.StudyTime = "101500"
    ds.StudyDescription = "CT CHEST"
    ds.AccessionNumber = "ACC1"
    ds.ReferringPhysicianName = "REF^DOC"
    ds.StudyID = "S1"
    ds.Modality = modality
    ds.SeriesNumber = 1
    ds.SeriesDescription = "Axial"
    ds.InstanceNumber = number
    ds.Rows = ds.Columns = 8
    ds.BitsAllocated = ds.BitsStored = 16
    ds.HighBit = 15
    ds.PixelRepresentation = 0
    ds.SamplesPerPixel = 1
    ds.PhotometricInterpretation = "MONOCHROME2"
    for keyword, value in extra.items():
        setattr(ds, keyword, value)
    ds.PixelData = (np.arange(64, dtype=np.uint16)).tobytes()
    ds.save_as(path, enforce_file_format=True)
    return path, ds


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    study_a, series_a = str(generate_uid()), str(generate_uid())
    study_b = str(generate_uid())
    make_file(tmp_path / "a", "IM1", study_uid=study_a, series_uid=series_a, number=1)
    make_file(tmp_path / "a", "IM2", study_uid=study_a, series_uid=series_a, number=2)
    make_file(tmp_path / "b", "IM3", study_uid=study_b, patient_id="P2", patient_name="ROE^RICHARD", modality="MR")
    (tmp_path / "notes.txt").write_text("not dicom")
    return tmp_path


# --- scan ----------------------------------------------------------------------


def test_scan_groups_patients_studies_series_and_instances(folder: Path) -> None:
    scan = di.scan_folder(folder)
    assert sorted(scan.patients) == ["P1", "P2"]
    assert scan.instance_count == 3 and scan.series_count == 2 and len(scan.studies()) == 2
    jane = scan.patients["P1"]
    assert jane.name == "DOE^JANE" and jane.birth_date == "19800101" and jane.sex == "F"
    (study,) = jane.studies.values()
    assert (study.description, study.accession, study.date, study.modalities) == ("CT CHEST", "ACC1", "20261101", ["CT"])
    (series,) = study.series.values()
    assert [i.number for i in series.instances] == [1, 2] and series.modality == "CT"
    assert scan.size > 0


def test_scan_ignores_files_that_are_not_dicom_and_says_so(folder: Path) -> None:
    scan = di.scan_folder(folder)
    assert scan.skipped_files == 1 and scan.skipped_examples == ["notes.txt"]
    assert any(w.level == "info" and "not DICOM" in w.text for w in scan.warnings)


def test_scan_leaves_out_files_without_uids_and_duplicates(tmp_path: Path) -> None:
    study = str(generate_uid())
    make_file(tmp_path, "ok", study_uid=study, sop_uid="1.2.3.4")
    make_file(tmp_path, "dup", study_uid=study, sop_uid="1.2.3.4")  # the same SOP Instance UID again
    path, ds = make_file(tmp_path, "nouid")
    del ds.StudyInstanceUID
    ds.save_as(path, enforce_file_format=True)
    scan = di.scan_folder(tmp_path)
    assert scan.instance_count == 1
    levels = {(w.level, w.text.split()[0]) for w in scan.warnings}
    assert ("error", "1") in levels and ("warn", "1") in levels


def test_scan_warns_when_one_patient_id_has_two_names(tmp_path: Path) -> None:
    make_file(tmp_path, "a", patient_name="DOE^JANE")
    make_file(tmp_path, "b", patient_name="DOE^JANET")
    scan = di.scan_folder(tmp_path)
    assert scan.patients["P1"].names == ["DOE^JANE", "DOE^JANET"]
    assert any("different names" in w.text for w in scan.warnings)


def test_empty_folder_and_missing_folder(tmp_path: Path) -> None:
    scan = di.scan_folder(tmp_path)
    assert scan.instance_count == 0 and any(w.level == "error" for w in scan.warnings)
    with pytest.raises(di.ImportProblem):
        di.scan_folder(tmp_path / "nope")


def test_scan_reports_progress_and_can_be_cancelled(folder: Path) -> None:
    seen: list[int] = []
    di.scan_folder(folder, progress=lambda p: seen.append(p.files_seen))
    stop = threading.Event()
    stop.set()
    scan = di.scan_folder(folder, cancel=stop)
    assert scan.cancelled and scan.instance_count == 0
    assert any("stopped" in w.text for w in scan.warnings)


def test_scan_reads_a_dicomdir_and_checks_it_against_the_folder(tmp_path: Path) -> None:
    study = str(generate_uid())
    paths = [make_file(tmp_path / "src", f"IM{n}", study_uid=study, number=n)[0] for n in (1, 2)]
    media = tmp_path / "media"
    file_set = FileSet()
    for path in paths:
        file_set.add(str(path))
    file_set.write(str(media))
    scan = di.scan_folder(media)
    assert scan.dicomdirs == ["DICOMDIR"]
    assert scan.instance_count == 2
    assert all(i.in_dicomdir for s in scan.studies() for se in s.series.values() for i in se.instances)
    # A file the DICOMDIR lists is missing, and a stray one is not listed.
    victim = next((media).rglob("IM1")) if list(media.rglob("IM1")) else sorted(p for p in media.rglob("*") if p.is_file() and p.name != "DICOMDIR")[0]
    victim.unlink()
    make_file(media, "STRAY", study_uid=study, number=9)
    scan = di.scan_folder(media)
    texts = " ".join(w.text for w in scan.warnings)
    assert "not on disk" in texts and "not in the DICOMDIR" in texts


def test_a_broken_dicomdir_falls_back_to_the_files(tmp_path: Path) -> None:
    make_file(tmp_path, "IM1")
    # Looks like a DICOMDIR (right name and marker) but is not a usable one.
    meta = FileMetaDataset()
    meta.MediaStorageSOPClassUID = di.DICOMDIR_SOP_CLASS
    meta.MediaStorageSOPInstanceUID = str(generate_uid())
    meta.TransferSyntaxUID = ExplicitVRLittleEndian
    bad = FileDataset(str(tmp_path / "DICOMDIR"), {}, file_meta=meta, preamble=b"\0" * 128)
    bad.save_as(tmp_path / "DICOMDIR", enforce_file_format=True)
    scan = di.scan_folder(tmp_path)
    assert scan.instance_count == 1 and scan.dicomdirs == ["DICOMDIR"]
    assert any("could not be read" in w.text for w in scan.warnings)


# --- edits ---------------------------------------------------------------------


@pytest.mark.parametrize(
    ("kind", "name", "typed", "expected"),
    [
        ("patient", "birth_date", "1980-02-03", "19800203"),
        ("patient", "birth_date", "19800203", "19800203"),
        ("patient", "birth_date", "", ""),
        ("patient", "sex", "f", "F"),
        ("study", "date", "2026-11-19", "20261119"),
        ("study", "time", "14:30", "143000"),
        ("study", "time", "143005", "143005"),
        ("study", "accession", " ACC9 ", "ACC9"),
    ],
)
def test_normalise_value_accepts(kind, name, typed, expected) -> None:
    assert di.normalise_value(kind, name, typed) == expected


@pytest.mark.parametrize(
    ("kind", "name", "typed"),
    [
        ("patient", "birth_date", "19801301"),
        ("patient", "birth_date", "yesterday"),
        ("patient", "sex", "X"),
        ("study", "time", "25:00"),
        ("study", "accession", "A" * 17),
        ("patient", "name", "DOE\\JANE"),
        ("patient", "patient_id", "P\x001"),
    ],
)
def test_normalise_value_rejects(kind, name, typed) -> None:
    with pytest.raises(di.ImportProblem):
        di.normalise_value(kind, name, typed)


def test_edits_from_form_keeps_only_what_changed_and_reports_bad_values(folder: Path) -> None:
    scan = di.scan_folder(folder)
    study0 = scan.studies()[0]
    form = {
        "p0_name": "DOE^JANE",  # unchanged
        "p0_patient_id": "NEW1",
        "p0_birth_date": "1981-05-06",
        "p0_sex": "X",  # invalid
        "s0_description": study0.description,  # unchanged
        "s0_accession": "ACC9",
        "s0_time": "9:99",  # invalid
    }
    edits, errors = di.edits_from_form(scan, form, new_uids=True)
    assert edits.patients == {"P1": {"patient_id": "NEW1", "birth_date": "19810506"}}
    assert edits.studies == {study0.uid: {"accession": "ACC9"}}
    assert set(errors) == {"p0_sex", "s0_time"}
    assert edits.new_uids and edits.changed_count() == 3 and not edits.is_empty()
    assert di.ImportEdits().is_empty()


def test_apply_edits_changes_fields_and_remaps_uids_everywhere() -> None:
    sop, series, study, other = "1.1.1", "1.1.2", "1.1.3", "9.9.9"
    ds = Dataset()
    ds.file_meta = FileMetaDataset()
    ds.file_meta.MediaStorageSOPInstanceUID = sop
    ds.SOPInstanceUID, ds.SeriesInstanceUID, ds.StudyInstanceUID = sop, series, study
    ds.PatientName, ds.PatientID, ds.AccessionNumber = "A^B", "P1", "OLD"
    item = Dataset()
    item.ReferencedSOPInstanceUID = sop  # points at one of the import's own images
    keep = Dataset()
    keep.ReferencedSOPInstanceUID = other  # points elsewhere: must stay
    ds.ReferencedImageSequence = Sequence([item, keep])
    edits = di.ImportEdits(patients={"P1": {"name": "X^Y"}}, studies={study: {"accession": "NEW"}}, new_uids=True)
    study_obj = di.ImportedStudy(uid=study, patient_key="P1")
    series_obj = di.ImportedSeries(uid=series)
    series_obj.instances.append(di.ImportedInstance("p", 1, str(CTImageStorage), sop, str(ExplicitVRLittleEndian)))
    study_obj.series[series] = series_obj
    uids = di.build_uid_map([study_obj])
    di.apply_edits(ds, "P1", study, edits, uids)
    assert (ds.PatientName, ds.PatientID, ds.AccessionNumber) == ("X^Y", "P1", "NEW")
    new_sop = uids.old_to_new[sop]
    assert ds.SOPInstanceUID == new_sop != sop and ds.file_meta.MediaStorageSOPInstanceUID == new_sop
    assert ds.StudyInstanceUID == uids.old_to_new[study] and ds.SeriesInstanceUID == uids.old_to_new[series]
    assert ds.ReferencedImageSequence[0].ReferencedSOPInstanceUID == new_sop
    assert ds.ReferencedImageSequence[1].ReferencedSOPInstanceUID == other


# --- sending -------------------------------------------------------------------


class Pacs:
    """A storage SCP that records what it receives."""

    def __init__(self, syntaxes=None, status=0x0000, fail_for: set[str] | None = None, drop_after: int | None = None) -> None:
        self.received: list[Dataset] = []
        self.port = _free_port()
        self.status = status
        self.fail_for = fail_for or set()
        self.syntaxes = syntaxes or [ImplicitVRLittleEndian, ExplicitVRLittleEndian]
        self.contexts: list[int] = []
        ae = AE(ae_title="PACS")
        ae.add_supported_context(CTImageStorage, self.syntaxes)
        ae.add_supported_context("1.2.840.10008.5.1.4.1.1.4", self.syntaxes)  # MR
        self.server = ae.start_server(("127.0.0.1", self.port), block=False, evt_handlers=[(evt.EVT_C_STORE, self._store)])
        time.sleep(0.05)

    def _store(self, event):
        ds = event.dataset
        ds.file_meta = event.file_meta
        if str(ds.SOPInstanceUID) in self.fail_for:
            return 0xA700
        self.received.append(ds)
        return self.status

    def node(self) -> RemoteNode:
        return RemoteNode(name="pacs", ae_title="PACS", host="127.0.0.1", port=self.port)

    def stop(self) -> None:
        self.server.shutdown()


@pytest.fixture
def pacs():
    server = Pacs()
    yield server
    server.stop()


LOCAL = LocalAE(ae_title="IMPORTER")


def _send(scan, edits, remote, **options):
    return di.send_import(scan, edits, LOCAL, remote, di.SendOptions(**options), di.SendProgress())


def test_send_stores_every_file_unchanged(folder: Path, pacs: Pacs) -> None:
    scan = di.scan_folder(folder)
    progress = _send(scan, di.ImportEdits(), pacs.node())
    assert progress.ok and (progress.total, progress.stored, progress.failed) == (3, 3, 0)
    assert progress.bytes_sent == scan.size and progress.done
    assert {str(d.PatientID) for d in pacs.received} == {"P1", "P2"}
    assert {str(d.SOPInstanceUID) for d in pacs.received} == {
        i.sop_instance_uid for s in scan.studies() for se in s.series.values() for i in se.instances
    }


def test_send_applies_the_edits_without_touching_the_files(folder: Path, pacs: Pacs) -> None:
    scan = di.scan_folder(folder)
    before = {p: p.read_bytes() for p in folder.rglob("IM*")}
    study = scan.patients["P1"].studies
    (study_uid,) = study
    edits = di.ImportEdits(
        patients={"P1": {"name": "NEW^NAME", "patient_id": "NEW1"}},
        studies={study_uid: {"accession": "ACC77", "description": "RENAMED"}},
    )
    progress = _send(scan, edits, pacs.node())
    assert progress.ok
    jane = [d for d in pacs.received if str(d.PatientID) == "NEW1"]
    assert len(jane) == 2 and all(str(d.PatientName) == "NEW^NAME" and d.AccessionNumber == "ACC77" and d.StudyDescription == "RENAMED" for d in jane)
    roe = [d for d in pacs.received if str(d.PatientID) == "P2"]
    assert len(roe) == 1 and str(roe[0].PatientName) == "ROE^RICHARD" and roe[0].AccessionNumber == "ACC1"
    assert {p: p.read_bytes() for p in folder.rglob("IM*")} == before  # the source files are never modified


def test_send_can_give_everything_new_uids_consistently(folder: Path, pacs: Pacs) -> None:
    scan = di.scan_folder(folder)
    old = {i.sop_instance_uid for s in scan.studies() for se in s.series.values() for i in se.instances}
    progress = _send(scan, di.ImportEdits(new_uids=True), pacs.node())
    assert progress.ok and len(pacs.received) == 3
    assert not {str(d.SOPInstanceUID) for d in pacs.received} & old
    jane = [d for d in pacs.received if str(d.PatientID) == "P1"]
    assert len({str(d.StudyInstanceUID) for d in jane}) == 1 and len({str(d.SeriesInstanceUID) for d in jane}) == 1
    assert str(jane[0].StudyInstanceUID) not in {s.uid for s in scan.studies()}


def test_send_only_the_chosen_studies(folder: Path, pacs: Pacs) -> None:
    scan = di.scan_folder(folder)
    (jane_study,) = scan.patients["P1"].studies
    progress = _send(scan, di.ImportEdits(), pacs.node(), study_uids={jane_study})
    assert progress.total == 2 and {str(d.PatientID) for d in pacs.received} == {"P1"}


def test_a_compressed_image_is_decompressed_when_the_pacs_will_not_take_it(tmp_path: Path, pacs: Pacs) -> None:
    path, ds = make_file(tmp_path, "RLE")
    ds.compress(RLELossless)
    ds.save_as(path, enforce_file_format=True)
    scan = di.scan_folder(tmp_path)
    assert any("compressed" in w.text for w in scan.warnings)
    progress = _send(scan, di.ImportEdits(), pacs.node())
    assert progress.ok and progress.decompressed == 1
    assert str(pacs.received[0].file_meta.TransferSyntaxUID) in (str(ExplicitVRLittleEndian), str(ImplicitVRLittleEndian))
    assert pacs.received[0].pixel_array.shape == (8, 8)


def test_a_compressed_image_fails_clearly_when_decompressing_is_off(tmp_path: Path, pacs: Pacs) -> None:
    path, ds = make_file(tmp_path, "RLE")
    ds.compress(RLELossless)
    ds.save_as(path, enforce_file_format=True)
    progress = _send(di.scan_folder(tmp_path), di.ImportEdits(), pacs.node(), decompress=False)
    assert progress.failed == 1 and not progress.ok and "presentation context" in progress.failures[0].reason.lower()


def test_a_compressed_image_goes_as_it_is_when_the_pacs_takes_it(tmp_path: Path) -> None:
    server = Pacs(syntaxes=[RLELossless, ExplicitVRLittleEndian])
    try:
        path, ds = make_file(tmp_path, "RLE")
        ds.compress(RLELossless)
        ds.save_as(path, enforce_file_format=True)
        progress = _send(di.scan_folder(tmp_path), di.ImportEdits(), server.node())
        assert progress.ok and progress.decompressed == 0
        assert str(server.received[0].file_meta.TransferSyntaxUID) == str(RLELossless)
    finally:
        server.stop()


def test_failures_are_counted_and_listed_while_the_rest_goes_on(folder: Path) -> None:
    scan = di.scan_folder(folder)
    bad = next(iter(scan.patients["P1"].studies.values())).series
    bad_uid = next(iter(bad.values())).instances[0].sop_instance_uid
    server = Pacs(fail_for={bad_uid})
    try:
        progress = _send(scan, di.ImportEdits(), server.node())
        assert (progress.stored, progress.failed) == (2, 1) and not progress.ok
        assert progress.failures[0].reason == "C-STORE status 0xA700" and progress.failures[0].path.endswith("IM1")
        assert "New UIDs" in progress.hints()[0]  # a refusal with 0xA700 comes with what to try
    finally:
        server.stop()


def test_a_warning_status_counts_as_stored(folder: Path) -> None:
    server = Pacs(status=0xB000)
    try:
        progress = _send(di.scan_folder(folder), di.ImportEdits(), server.node())
        assert (progress.stored, progress.warnings, progress.failed) == (3, 3, 0)
    finally:
        server.stop()


def test_an_unreachable_pacs_is_reported_not_raised(folder: Path) -> None:
    node = RemoteNode(name="nobody", ae_title="NOBODY", host="127.0.0.1", port=_free_port())
    progress = _send(di.scan_folder(folder), di.ImportEdits(), node)
    assert progress.done and progress.not_attempted == 3 and "did not accept" in progress.message and not progress.ok


def test_send_can_be_cancelled(folder: Path, pacs: Pacs) -> None:
    stop = threading.Event()
    stop.set()
    progress = di.send_import(di.scan_folder(folder), di.ImportEdits(), LOCAL, pacs.node(), di.SendOptions(), di.SendProgress(), stop)
    assert progress.cancelled and progress.stored == 0 and progress.not_attempted == 3 and not progress.ok


def test_nothing_selected_is_a_clear_message(folder: Path, pacs: Pacs) -> None:
    progress = _send(di.scan_folder(folder), di.ImportEdits(), pacs.node(), study_uids=set())
    assert progress.message == "Nothing is selected to send." and progress.done


def test_a_file_that_vanished_after_the_scan_is_one_failure(folder: Path, pacs: Pacs) -> None:
    scan = di.scan_folder(folder)
    next(folder.rglob("IM3")).unlink()
    progress = _send(scan, di.ImportEdits(), pacs.node())
    assert (progress.stored, progress.failed) == (2, 1) and "Could not read" in progress.failures[0].reason


# --- ZIP files, read in place -----------------------------------------------------


def _zip_of(source: Path, target: Path, *, extra: dict[str, bytes] | None = None) -> Path:
    import zipfile

    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(source.rglob("*")):
            if path.is_file():
                archive.writestr(str(path.relative_to(source)).replace("\\", "/"), path.read_bytes())
        for name, data in (extra or {}).items():
            archive.writestr(name, data)
    return target


def _holder(tmp_path: Path) -> Path:
    """A fresh folder next to (not inside) the test's own folder."""
    holder = tmp_path.parent / f"{tmp_path.name}-holder"
    holder.mkdir()
    return holder


def _only_the_zip(folder: Path, tmp_path: Path, name: str = "export.zip", **kwargs) -> tuple[Path, Path]:
    """The folder fixture packed into a ZIP in a fresh folder that holds nothing else."""
    holder = _holder(tmp_path)
    return holder, _zip_of(folder, holder / name, **kwargs)


def test_a_zip_in_a_folder_is_scanned_without_unpacking_it(folder: Path, tmp_path: Path) -> None:
    holder, archive = _only_the_zip(folder, tmp_path)
    before = sorted(p.name for p in holder.iterdir())
    scan = di.scan_folder(holder)
    assert scan.instance_count == 3 and sorted(scan.patients) == ["P1", "P2"]
    assert all(di.ARCHIVE_SEP in i.path for s in scan.studies() for se in s.series.values() for i in se.instances)
    assert sorted(p.name for p in holder.iterdir()) == before  # nothing was written
    assert any("read in place" in w.text for w in scan.warnings)


def test_a_zip_file_can_be_the_thing_to_scan(folder: Path, tmp_path: Path) -> None:
    _holder, archive = _only_the_zip(folder, tmp_path)
    scan = di.scan_folder(archive)
    assert scan.instance_count == 3 and scan.root == str(archive.parent)


def test_files_inside_a_zip_are_sent_with_their_edits(folder: Path, tmp_path: Path, pacs: Pacs) -> None:
    _holder, archive = _only_the_zip(folder, tmp_path)
    scan = di.scan_folder(archive)
    edits = di.ImportEdits(patients={"P1": {"name": "NEW^NAME"}})
    progress = _send(scan, edits, pacs.node())
    assert progress.ok and progress.stored == 3 and progress.bytes_sent == scan.size
    assert {str(d.PatientName) for d in pacs.received if str(d.PatientID) == "P1"} == {"NEW^NAME"}
    assert {str(d.SOPInstanceUID) for d in pacs.received} == {
        i.sop_instance_uid for s in scan.studies() for se in s.series.values() for i in se.instances
    }


def test_a_zip_and_loose_files_together_and_a_repeat_is_counted_once(folder: Path, tmp_path: Path) -> None:
    holder, _archive = _only_the_zip(folder, tmp_path)
    make_file(holder / "loose", "LOOSE1", patient_id="P9", patient_name="LOOSE^ONE")
    scan = di.scan_folder(holder)
    assert sorted(scan.patients) == ["P1", "P2", "P9"] and scan.instance_count == 4
    _zip_of(folder, holder / "copy.zip")  # the same files again
    again = di.scan_folder(holder)
    assert again.instance_count == 4 and any("repeat" in w.text for w in again.warnings)


def test_bad_unsafe_encrypted_and_nested_zips_are_reported_not_fatal(folder: Path, tmp_path: Path) -> None:
    import zipfile

    holder = _holder(tmp_path)
    (holder / "broken.zip").write_bytes(b"this is not a zip")
    inner = _zip_of(folder, holder.parent / f"{holder.name}-inner.zip")
    _zip_of(folder, holder / "ok.zip", extra={"../escape.dcm": b"x", "sub/inner.zip": inner.read_bytes(), "readme.txt": b"hi"})
    scan = di.scan_folder(holder)
    texts = " ".join(w.text for w in scan.warnings)
    assert scan.instance_count == 3
    assert "could not be opened" in texts and "inside a ZIP were not opened" in texts
    assert "escape" not in " ".join(i.path for s in scan.studies() for se in s.series.values() for i in se.instances)
    assert zipfile.is_zipfile(holder / "ok.zip")


def test_a_member_that_is_gone_when_sending_is_one_failure(folder: Path, tmp_path: Path, pacs: Pacs) -> None:
    holder, archive = _only_the_zip(folder, tmp_path)
    scan = di.scan_folder(holder)
    archive.write_bytes(b"gone")  # the ZIP is replaced after the scan
    progress = _send(scan, di.ImportEdits(), pacs.node())
    assert progress.failed == 3 and progress.stored == 0 and progress.done


# --- 7z files: unpacked to a temporary folder -------------------------------------


def _sevenz_of(source: Path, target: Path) -> Path:
    py7zr = pytest.importorskip("py7zr")
    with py7zr.SevenZipFile(target, "w") as archive:
        for path in sorted(source.rglob("*")):
            if path.is_file():
                archive.write(path, str(path.relative_to(source)))
    return target


def test_a_7z_is_unpacked_to_a_temporary_folder_scanned_and_sent(folder: Path, tmp_path: Path, pacs: Pacs) -> None:
    holder = _holder(tmp_path)
    _sevenz_of(folder, holder / "export.7z")
    work = tmp_path.parent / f"{tmp_path.name}-work"
    scan = di.scan_folder(holder, workdir=work)
    assert scan.instance_count == 3 and sorted(scan.patients) == ["P1", "P2"]
    assert any("temporary folder" in w.text for w in scan.warnings)
    shown = {scan.display(i.path) for s in scan.studies() for se in s.series.values() for i in se.instances}
    assert all(name.startswith("export.7z" + di.ARCHIVE_SEP) for name in shown)
    progress = _send(scan, di.ImportEdits(), pacs.node())
    assert progress.ok and progress.stored == 3
    assert work.exists()
    di.discard_unpacked(scan)
    assert not work.exists() and scan.workdir == ""
    assert [p.name for p in holder.iterdir()] == ["export.7z"]  # the source folder is untouched


def test_a_7z_that_cannot_be_read_or_has_no_room_to_unpack_is_reported(folder: Path, tmp_path: Path) -> None:
    holder = _holder(tmp_path)
    (holder / "broken.7z").write_bytes(b"this is not a 7z")
    scan = di.scan_folder(holder, workdir=tmp_path.parent / f"{tmp_path.name}-work")
    assert scan.instance_count == 0 and any("could not be unpacked" in w.text for w in scan.warnings)
    _sevenz_of(folder, holder / "ok.7z")
    nowhere = di.scan_folder(holder)  # no temporary folder given
    assert any("could not be unpacked" in w.text for w in nowhere.warnings)


def test_a_symbolic_link_inside_a_7z_is_never_followed(folder: Path, tmp_path: Path) -> None:
    py7zr = pytest.importorskip("py7zr")
    outside, _ = make_file(tmp_path.parent / f"{tmp_path.name}-outside", "SECRET", patient_id="LEAK")
    holder = _holder(tmp_path)
    link = tmp_path.parent / f"{tmp_path.name}-linkdir"
    link.mkdir()
    (link / "x.dcm").symlink_to(outside)
    with py7zr.SevenZipFile(holder / "link.7z", "w") as archive:
        archive.write(link / "x.dcm", "x.dcm")
    scan = di.scan_folder(holder, workdir=tmp_path.parent / f"{tmp_path.name}-work")
    assert "LEAK" not in scan.patients
    di.discard_unpacked(scan)


def test_sessions_remove_the_unpacked_folder_when_a_session_is_discarded(folder: Path, tmp_path: Path) -> None:
    import time as _time

    from app.import_session import READY, ImportSessions

    holder = _holder(tmp_path)
    _sevenz_of(folder, holder / "export.7z")
    work = tmp_path.parent / f"{tmp_path.name}-sessions"
    sessions = ImportSessions(workdir=work)
    session = sessions.start_scan(str(holder))
    for _ in range(100):
        if session.state != "scanning":
            break
        _time.sleep(0.1)
    assert session.state == READY and session.scan.instance_count == 3
    assert (work / session.id).exists()
    sessions.discard(session.id)
    assert not (work / session.id).exists()
    left = work / "stale"
    left.mkdir(parents=True, exist_ok=True)
    ImportSessions(workdir=work)  # a new start removes what an earlier run left
    assert not left.exists()


def _strip_marker(path: Path) -> None:
    """Rewrite a file without its 128-byte preamble and DICM marker, as some old exports are."""
    raw = path.read_bytes()
    assert raw[128:132] == b"DICM"
    path.write_bytes(raw[132:])


def test_a_dcm_file_without_the_dicom_marker_is_imported_but_other_names_need_the_option(tmp_path: Path) -> None:
    study = str(generate_uid())
    for name in ("IM0001.DCM", "IM0002.bin", "IM0003"):
        path, _ = make_file(tmp_path, name, study_uid=study)
        _strip_marker(path)
    scan = di.scan_folder(tmp_path)
    assert scan.instance_count == 1 and scan.skipped_files == 2  # only the .DCM one is tried by name
    assert any("ends in .dcm" in w.text for w in scan.warnings)
    assert di.scan_folder(tmp_path, include_headerless=True).instance_count == 3


def test_a_dcm_member_of_a_zip_without_the_dicom_marker_is_imported(tmp_path: Path) -> None:
    import zipfile

    src = tmp_path / "src"
    path, _ = make_file(src, "a.dcm")
    _strip_marker(path)
    other, _ = make_file(src, "b.dat")
    _strip_marker(other)
    archive = tmp_path / "export.zip"
    with zipfile.ZipFile(archive, "w") as handle:
        handle.write(path, "study/a.dcm")
        handle.write(other, "study/b.dat")
    scan = di.scan_folder(archive)
    assert scan.instance_count == 1 and scan.skipped_files == 1


def _strip_marker_in_place(path: Path, *, explicit: bool) -> None:
    """A file with no preamble and no file meta, only the data set, as some old exports are."""
    ds = dcmread(str(path))
    ds.preamble = None
    ds.file_meta = FileMetaDataset()
    out = io.BytesIO()
    ds.save_as(out, implicit_vr=not explicit, little_endian=True, enforce_file_format=False)
    path.write_bytes(out.getvalue())
    assert path.read_bytes()[128:132] != b"DICM"


@pytest.mark.parametrize("explicit", [False, True])
def test_a_headerless_dcm_file_is_scanned_and_sent(tmp_path: Path, pacs: Pacs, explicit: bool) -> None:
    path, _ = make_file(tmp_path, "FILE6.DCM")
    _strip_marker_in_place(path, explicit=explicit)
    scan = di.scan_folder(tmp_path)
    assert scan.instance_count == 1
    (instance,) = [i for s in scan.studies() for se in s.series.values() for i in se.instances]
    assert instance.transfer_syntax_uid == str(ExplicitVRLittleEndian if explicit else ImplicitVRLittleEndian)
    progress = _send(scan, di.ImportEdits(), pacs.node())
    assert (progress.stored, progress.failed) == (1, 0), progress.failures
    assert str(pacs.received[0].PatientID) == "P1"
    assert str(pacs.received[0].StudyDescription) == "CT CHEST"


def test_the_files_that_were_not_sent_are_named_and_a_failure_says_which_image_it_is(folder: Path) -> None:
    scan = di.scan_folder(folder)
    refused = _send(scan, di.ImportEdits(), RemoteNode(name="none", ae_title="NONE", host="127.0.0.1", port=_free_port()))
    assert refused.not_attempted == 3 and len(refused.unsent) == 3 and refused.message
    assert all(f.reason == refused.message and f.detail and f.path for f in refused.unsent)
    assert any("DOE^JANE" in f.detail or "P1" in f.detail for f in refused.unsent)


def test_a_failed_file_has_its_patient_study_and_image_in_the_row(folder: Path) -> None:
    pacs = Pacs(fail_for=set())
    try:
        scan = di.scan_folder(folder)
        victim = next(i.sop_instance_uid for s in scan.studies() for se in s.series.values() for i in se.instances)
        pacs.fail_for = {victim}
        progress = _send(scan, di.ImportEdits(), pacs.node())
    finally:
        pacs.stop()
    (failure,) = progress.failures
    assert "0xA700" in failure.reason and "CT CHEST" in failure.detail and "image" in failure.detail


# --- attaching a study to a worklist order -------------------------------------


def _order(**kwargs) -> WorklistEntry:
    base = dict(
        patient_name="ROE^ROBERT", patient_id="ORD1", patient_birth_date="1975-05-05", patient_sex="M", accession_number="ORDACC",
        requested_procedure_id="RP7", requested_procedure_description="CT HEAD", modality="CT", scheduled_procedure_step_id="SPS7",
        study_instance_uid="1.2.826.0.1.3680043.8.498.555",
    )
    base.update(kwargs)
    return WorklistEntry(**base)


def test_an_attached_study_carries_the_orders_patient_accession_and_study_uid(folder: Path, pacs: Pacs) -> None:
    scan = di.scan_folder(folder)
    (study_uid,) = scan.patients["P1"].studies
    old_series = {s.uid for s in scan.patients["P1"].studies[study_uid].series.values()}
    edits = di.ImportEdits(orders={study_uid: _order()}, studies={study_uid: {"accession": "TYPED"}})
    assert not edits.is_empty()
    progress = _send(scan, edits, pacs.node())
    assert progress.ok
    attached = [d for d in pacs.received if str(d.PatientID) == "ORD1"]
    assert len(attached) == 2
    for ds in attached:
        assert str(ds.PatientName) == "ROE^ROBERT" and ds.PatientBirthDate == "19750505" and ds.PatientSex == "M"
        assert ds.AccessionNumber == "ORDACC"  # the order wins over a typed value
        assert ds.StudyInstanceUID == "1.2.826.0.1.3680043.8.498.555"
        assert ds.StudyDescription == "CT CHEST"  # the images' own description is kept
        item = ds.RequestAttributesSequence[0]
        assert item.RequestedProcedureID == "RP7" and item.ScheduledProcedureStepID == "SPS7" and item.AccessionNumber == "ORDACC"
        assert item.StudyInstanceUID == "1.2.826.0.1.3680043.8.498.555"
        assert str(ds.SeriesInstanceUID) in old_series  # without new UIDs only the study UID moves
    other = [d for d in pacs.received if str(d.PatientID) == "P2"]
    assert len(other) == 1 and other[0].AccessionNumber == "ACC1" and "RequestAttributesSequence" not in other[0]


def test_an_attached_study_keeps_the_orders_uid_when_everything_gets_new_uids(folder: Path, pacs: Pacs) -> None:
    scan = di.scan_folder(folder)
    (study_uid,) = scan.patients["P1"].studies
    old = {i.sop_instance_uid for s in scan.studies() for se in s.series.values() for i in se.instances}
    progress = _send(scan, di.ImportEdits(orders={study_uid: _order()}, new_uids=True), pacs.node())
    assert progress.ok and not {str(d.SOPInstanceUID) for d in pacs.received} & old
    attached = [d for d in pacs.received if str(d.PatientID) == "ORD1"]
    assert {str(d.StudyInstanceUID) for d in attached} == {"1.2.826.0.1.3680043.8.498.555"}
    assert len({str(d.SeriesInstanceUID) for d in attached}) == 1
    assert str(attached[0].SeriesInstanceUID) not in {se.uid for s in scan.studies() for se in s.series.values()}


def test_an_order_without_a_study_uid_leaves_the_images_study_uid_alone(folder: Path, pacs: Pacs) -> None:
    scan = di.scan_folder(folder)
    (study_uid,) = scan.patients["P1"].studies
    progress = _send(scan, di.ImportEdits(orders={study_uid: _order(study_instance_uid="", patient_birth_date="", patient_sex="")}), pacs.node())
    assert progress.ok
    attached = [d for d in pacs.received if str(d.PatientID) == "ORD1"]
    assert {str(d.StudyInstanceUID) for d in attached} == {study_uid}
    assert attached[0].PatientBirthDate == "19800101" and attached[0].PatientSex == "F"  # empty order fields change nothing
    assert attached[0].RequestAttributesSequence[0].StudyInstanceUID == study_uid


def test_edits_from_form_reads_the_attached_order_by_token_and_rejects_an_unknown_one(folder: Path) -> None:
    scan = di.scan_folder(folder)
    order = _order()
    edits, errors = di.edits_from_form(scan, {"s0_order": "tok1", "s1_order": ""}, False, {"tok1": order})
    assert not errors and list(edits.orders.values()) == [order]
    _edits, errors = di.edits_from_form(scan, {"s0_order": "gone"}, False, {})
    assert "s0_order" in errors and "no longer available" in errors["s0_order"]
