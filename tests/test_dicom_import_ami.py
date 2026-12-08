"""Dicom Import reads .ami files: many DICOM files, each zlib-packed, behind one header (see ``ami_blocks``)."""

from __future__ import annotations

import struct
import zipfile
import zlib
from pathlib import Path

from pydicom import dcmread
from pydicom.uid import generate_uid

from app import dicom_import as di
from tests.test_dicom_import import LOCAL, Pacs, make_file, pacs  # noqa: F401  (pacs is a fixture)


def pack(parts: list[bytes]) -> bytes:
    """An .ami file as a viewer writes it: sizes, then the zlib-packed DICOM files back to back."""
    packed = [zlib.compress(part) for part in parts]
    count = len(parts)
    start = 12 * count + 8
    total = start + sum(len(p) for p in packed)
    head = struct.pack("<3I", total, count, start)
    offset = start
    for number, (part, blob) in enumerate(zip(parts, packed)):
        head += struct.pack("<2I", len(part), len(blob))
        offset += len(blob)
        if number < count - 1:
            head += struct.pack("<I", offset)
    assert len(head) == start
    return head + b"".join(packed)


def make_ami(folder: Path, name: str = "series.ami", count: int = 3, **kwargs) -> tuple[Path, list[Path]]:
    study, series = str(generate_uid()), str(generate_uid())
    originals = [
        make_file(folder / "plain", f"IM{n}", study_uid=study, series_uid=series, number=n + 1, **kwargs)[0]
        for n in range(count)
    ]
    target = folder / name
    target.write_bytes(pack([p.read_bytes() for p in originals]))
    return target, originals


def instances(scan):
    return [i for p in scan.patients.values() for s in p.studies.values() for se in s.series.values() for i in se.instances]


def test_the_header_numbers_of_real_files_are_recognised() -> None:
    """Sizes from three files of a Weasis export (numbers only, no patient data): the header is 12 bytes per block plus 8."""
    for total, count, start in ((314564, 2, 32), (11895317, 48, 584), (100523782, 388, 4664)):
        head = struct.pack("<3I", total, count, start)
        assert di.ami_header_size(head, total) == start
        assert di.ami_header_size(head, total + 1) is None  # the file size must match


def test_every_dicom_file_in_an_ami_file_is_found_and_read(tmp_path: Path) -> None:
    ami, originals = make_ami(tmp_path / "ami", count=4)
    scan = di.scan_folder(ami.parent)
    assert scan.instance_count == 4 and scan.skipped_files == 0
    assert [i.number for i in instances(scan)] == [1, 2, 3, 4]
    for number, found in enumerate(instances(scan)):
        assert found.path.endswith(f"{di.AMI_SEP}{number}")
        ds = di.read_dataset(found.path)
        expected = dcmread(originals[number])
        assert ds.SOPInstanceUID == expected.SOPInstanceUID and ds.PixelData == expected.PixelData


def test_an_ami_file_is_found_by_its_content_whatever_its_name(tmp_path: Path) -> None:
    ami, _ = make_ami(tmp_path / "ami", name="IM0001", count=2)
    assert di.scan_folder(ami.parent).instance_count == 2


def test_ami_files_inside_a_zip_are_read_in_place(tmp_path: Path) -> None:
    ami, originals = make_ami(tmp_path / "src", count=3)
    archive = tmp_path / "export.zip"
    with zipfile.ZipFile(archive, "w") as handle:
        handle.write(ami, "study/series.ami")
    scan = di.scan_folder(archive)
    assert scan.instance_count == 3
    for number, found in enumerate(instances(scan)):
        assert di.read_dataset(found.path).SOPInstanceUID == dcmread(originals[number]).SOPInstanceUID
    di.close_sources()


def test_a_block_that_is_not_dicom_is_left_out_and_the_others_are_kept(tmp_path: Path) -> None:
    _, originals = make_ami(tmp_path / "plain_src", count=2)
    parts = [originals[0].read_bytes(), b"this is not a DICOM file" * 20, originals[1].read_bytes()]
    folder = tmp_path / "ami"
    folder.mkdir()
    (folder / "mixed.ami").write_bytes(pack(parts))
    scan = di.scan_folder(folder)
    assert scan.instance_count == 2 and scan.skipped_files == 1


def test_damaged_and_foreign_files_are_left_out_not_a_crash(tmp_path: Path) -> None:
    ami, _ = make_ami(tmp_path / "ami", count=2)
    data = ami.read_bytes()
    (ami.parent / "cut.ami").write_bytes(data[:-40])  # the file size no longer matches
    (ami.parent / "junk.ami").write_bytes(b"hello world, this is no wrapper at all" * 3)
    forged = bytearray(data)
    struct.pack_into("<I", forged, 20, 12345)  # the place of the second block does not add up
    (ami.parent / "forged.ami").write_bytes(bytes(forged))
    scan = di.scan_folder(ami.parent)
    assert scan.instance_count == 2  # only the intact file


def test_a_block_cannot_unpack_to_more_than_the_header_says() -> None:
    blob = zlib.compress(b"\0" * 128 + b"DICM" + b"x" * 100000)
    assert di.ami_unpack_block(blob, di.AmiBlock(0, len(blob), 500)) is None


def test_ami_files_are_sent_as_the_dicom_files_inside(tmp_path: Path, pacs: Pacs) -> None:  # noqa: F811
    ami, originals = make_ami(tmp_path / "ami", count=3)
    scan = di.scan_folder(ami.parent)
    progress = di.send_import(scan, di.ImportEdits(), LOCAL, pacs.node(), di.SendOptions(), di.SendProgress())
    assert progress.ok and (progress.total, progress.stored, progress.failed) == (3, 3, 0)
    assert {str(d.SOPInstanceUID) for d in pacs.received} == {str(dcmread(p).SOPInstanceUID) for p in originals}
