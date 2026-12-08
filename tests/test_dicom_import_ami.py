"""Dicom Import reads .ami files: a DICOM file packed in a small wrapper (see ``ami_start`` in app/dicom_import.py)."""

from __future__ import annotations

import struct
import zipfile
import zlib
from pathlib import Path

from pydicom import dcmread

from app import dicom_import as di
from tests.test_dicom_import import make_file


def wrap(dicom: bytes, *, extra: bytes = b"") -> bytes:
    """An .ami file as the viewer writes it: 32 bytes of numbers, the packed DICOM file, then a second packed block."""
    first = zlib.compress(dicom)
    second = zlib.compress(extra or dicom[:100])
    start = 32
    total = start + len(first) + len(second)
    head = struct.pack("<8I", total, 2, start, len(dicom), len(first), start + len(first), 106, len(second))
    return head + first + second


def make_ami(folder: Path, name: str = "1.2.3.ami", **kwargs) -> tuple[Path, Path]:
    original, _ = make_file(folder / "plain", "IM1", **kwargs)
    target = folder / name
    target.write_bytes(wrap(original.read_bytes()))
    return original, target


def test_an_ami_file_is_found_and_read_like_the_dicom_file_inside(tmp_path: Path) -> None:
    original, ami = make_ami(tmp_path / "ami")
    scan = di.scan_folder(ami.parent)
    assert scan.instance_count == 1 and scan.skipped_files == 0
    (patient,) = scan.patients.values()
    assert patient.name == "DOE^JANE"
    (study,) = patient.studies.values()
    (series,) = study.series.values()
    (instance,) = series.instances
    ds = di.read_dataset(instance.path)
    expected = dcmread(original)
    assert ds.SOPInstanceUID == expected.SOPInstanceUID and ds.PixelData == expected.PixelData


def test_ami_files_are_found_without_the_headerless_option_whatever_their_name(tmp_path: Path) -> None:
    _, ami = make_ami(tmp_path / "ami", name="IM0001")
    assert di.scan_folder(ami.parent, include_headerless=False).instance_count == 1


def test_an_ami_file_inside_a_zip_is_read_in_place(tmp_path: Path) -> None:
    original, ami = make_ami(tmp_path / "src")
    archive = tmp_path / "export.zip"
    with zipfile.ZipFile(archive, "w") as handle:
        handle.write(ami, "study/1.2.3.ami")
    scan = di.scan_folder(archive)
    assert scan.instance_count == 1
    (instance,) = [i for p in scan.patients.values() for s in p.studies.values() for se in s.series.values() for i in se.instances]
    assert di.read_dataset(instance.path).SOPInstanceUID == dcmread(original).SOPInstanceUID


def test_a_damaged_or_foreign_wrapper_is_left_out_not_a_crash(tmp_path: Path) -> None:
    _, ami = make_ami(tmp_path / "ami")
    data = ami.read_bytes()
    (ami.parent / "cut.ami").write_bytes(data[:60])  # packed data cut short
    (ami.parent / "junk.ami").write_bytes(b"hello world, this is no wrapper at all" * 3)
    (ami.parent / "bomb.ami").write_bytes(struct.pack("<4I", 0, 1, 32, 2**31) + b"\0" * 16 + b"\x78\x9c")
    scan = di.scan_folder(ami.parent)
    assert scan.instance_count == 1
    assert scan.skipped_files >= 2


def test_ami_unpack_refuses_what_is_not_dicom_inside() -> None:
    text = zlib.compress(b"x" * 500)
    head = struct.pack("<8I", 32 + len(text), 1, 32, 500, len(text), 0, 0, 0)
    assert di.ami_unpack(head + text) is None
    assert di.ami_start(b"short") is None


def test_a_sent_ami_file_goes_out_as_the_dicom_file_inside(tmp_path: Path) -> None:
    original, ami = make_ami(tmp_path / "ami")
    scan = di.scan_folder(ami.parent)
    ds = di.read_dataset(next(i.path for p in scan.patients.values() for s in p.studies.values() for se in s.series.values() for i in se.instances))
    assert ds.file_meta.TransferSyntaxUID == dcmread(original).file_meta.TransferSyntaxUID


def test_the_start_of_a_real_ami_file_is_recognised() -> None:
    """The first 34 bytes of a file from a Weasis export (numbers only, no patient data)."""
    real = bytes.fromhex("c4cc0400" "02000000" "20000000" "48c30400" "5ba60200" "7ba60200" "4ec30400" "49260200" "789c")
    assert di.ami_start(real + b"\0" * 30) == 32
