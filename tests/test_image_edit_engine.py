from __future__ import annotations

import numpy as np
import pytest
from pydicom.dataset import Dataset, FileMetaDataset
from pydicom.uid import ExplicitVRLittleEndian, SecondaryCaptureImageStorage

from app.tools.image_edit_engine import (
    CropBox, EditError, EditOps, apply_ops, parse_ops, verify_edit,
)


def make(rows=3, cols=4, *, bits=16, signed=False, color=False, frames=1, geometry=True) -> Dataset:
    ds = Dataset()
    ds.SOPClassUID = SecondaryCaptureImageStorage
    ds.SOPInstanceUID = "1.2.3.4"
    ds.Rows, ds.Columns = rows, cols
    ds.BitsAllocated = 16 if bits > 8 else 8
    ds.BitsStored = bits
    ds.HighBit = bits - 1
    ds.PixelRepresentation = 1 if signed else 0
    ds.SamplesPerPixel = 3 if color else 1
    ds.PhotometricInterpretation = "RGB" if color else "MONOCHROME2"
    if color:
        ds.PlanarConfiguration = 0
    if frames > 1:
        ds.NumberOfFrames = frames
    shape = ([frames] if frames > 1 else []) + [rows, cols] + ([3] if color else [])
    dtype = (np.int16 if signed else np.uint16) if bits > 8 else np.uint8
    array = (np.arange(int(np.prod(shape))) % 200 + 1).astype(dtype).reshape(shape)
    ds.PixelData = array.tobytes()
    if geometry:
        ds.PixelSpacing = [0.5, 2.0]  # row spacing, column spacing
        ds.ImagePositionPatient = [10.0, 20.0, 30.0]
        ds.ImageOrientationPatient = [1, 0, 0, 0, 1, 0]
    ds.file_meta = FileMetaDataset()
    ds.file_meta.TransferSyntaxUID = ExplicitVRLittleEndian
    return ds


def pixels(ds):
    return ds.pixel_array.copy()


def test_rotate_90_swaps_dimensions_and_spacing_and_moves_geometry():
    ds = make()
    before = pixels(ds)
    report = apply_ops(ds, EditOps(rotate=90))
    assert (ds.Rows, ds.Columns) == (4, 3)
    assert np.array_equal(pixels(ds), np.rot90(before, k=-1))
    assert list(ds.PixelSpacing) == [2.0, 0.5]
    # new row direction is the old column direction reversed; new column direction is the old row direction
    assert list(ds.ImageOrientationPatient) == [0, -1, 0, 1, 0, 0]
    # the new top-left pixel is the old bottom-left one: y + 0.5 * (3 - 1)
    assert list(ds.ImagePositionPatient) == [10.0, 21.0, 30.0]
    assert verify_edit(ds, report) == ""


def test_geometry_tags_agree_with_pixels_for_every_rotation_and_flip():
    """A patient-space point must stay at the same pixel: pos(r, c) = P + row_dir * dc * c + col_dir * dr * r."""
    def position(ds, r, c):
        p = np.array(ds.ImagePositionPatient, float)
        iop = np.array(ds.ImageOrientationPatient, float)
        dr, dc = (float(v) for v in ds.PixelSpacing)
        return p + iop[:3] * dc * c + iop[3:] * dr * r

    for ops in (
        EditOps(rotate=90), EditOps(rotate=180), EditOps(rotate=270), EditOps(flip_h=True), EditOps(flip_v=True),
        EditOps(rotate=90, flip_h=True), EditOps(crop=CropBox(1, 1, 2, 2)),
    ):
        ds = make()
        # tag every pixel with a unique value, remember where each lives in patient space
        unique = np.arange(12, dtype=np.uint16).reshape(3, 4) + 100
        ds.PixelData = unique.tobytes()
        where = {int(unique[r, c]): position(ds, r, c) for r in range(3) for c in range(4)}
        apply_ops(ds, ops)
        after = ds.pixel_array
        for r in range(after.shape[0]):
            for c in range(after.shape[1]):
                assert np.allclose(position(ds, r, c), where[int(after[r, c])]), ops


def test_flip_and_rotate_180_equivalence():
    a, b = make(), make()
    apply_ops(a, EditOps(rotate=180))
    apply_ops(b, EditOps(flip_h=True, flip_v=True))
    assert np.array_equal(pixels(a), pixels(b))
    assert list(a.ImageOrientationPatient) == list(b.ImageOrientationPatient)
    assert list(a.ImagePositionPatient) == list(b.ImagePositionPatient)


def test_patient_orientation_follows_the_flip():
    ds = make(geometry=False)
    ds.PatientOrientation = ["L", "F"]
    apply_ops(ds, EditOps(flip_h=True))
    assert list(ds.PatientOrientation) == ["R", "F"]
    apply_ops(ds, EditOps(rotate=90))
    assert list(ds.PatientOrientation) == ["H", "R"]


def test_invert_pixels_unsigned_uses_bits_stored_and_mirrors_window():
    ds = make(bits=12)
    ds.WindowCenter, ds.WindowWidth = 1000, 400
    before = pixels(ds)
    report = apply_ops(ds, EditOps(invert="pixels"))
    assert np.array_equal(pixels(ds), 4095 - before)
    assert float(ds.WindowCenter) == 4095 - 1000 and float(ds.WindowWidth) == 400
    assert verify_edit(ds, report) == ""


def test_invert_pixels_signed():
    ds = make(signed=True)
    before = pixels(ds)
    apply_ops(ds, EditOps(invert="pixels"))
    assert np.array_equal(pixels(ds), -1 - before)


def test_invert_photometric_only_touches_the_header():
    ds = make()
    raw = bytes(ds.PixelData)
    report = apply_ops(ds, EditOps(invert="photometric"))
    assert ds.PhotometricInterpretation == "MONOCHROME1" and bytes(ds.PixelData) == raw
    assert report.expected is None


def test_invert_color_and_multiframe():
    ds = make(color=True, bits=8, frames=2)
    before = pixels(ds)
    apply_ops(ds, EditOps(invert="pixels", rotate=90))
    assert np.array_equal(pixels(ds), np.rot90(255 - before, k=-1, axes=(1, 2)))
    assert (ds.Rows, ds.Columns) == (4, 3)


def test_crop_clamps_and_rejects_outside():
    ds = make()
    apply_ops(ds, EditOps(crop=CropBox(1, 1, 0, 0)))
    assert (ds.Rows, ds.Columns) == (2, 3)
    assert list(ds.ImagePositionPatient) == [12.0, 20.5, 30.0]
    with pytest.raises(EditError):
        apply_ops(make(), EditOps(crop=CropBox(10, 10, 5, 5)))


def test_grayscale_and_window():
    ds = make(color=True, bits=8)
    apply_ops(ds, EditOps(grayscale=True))
    assert ds.SamplesPerPixel == 1 and ds.PhotometricInterpretation == "MONOCHROME2" and "PlanarConfiguration" not in ds
    with pytest.raises(EditError):
        apply_ops(make(), EditOps(grayscale=True))

    ds = make(bits=12)
    ds.RescaleSlope, ds.RescaleIntercept = 1, -1024
    ds.WindowCenter, ds.WindowWidth = 40, 400
    report = apply_ops(ds, EditOps(window_from_image=True))
    assert "RescaleSlope" not in ds and "WindowCenter" not in ds
    assert report.warnings and pixels(ds).max() <= 4095
    with pytest.raises(EditError):
        apply_ops(make(), EditOps(window_from_image=True))


def test_marked_as_derived_and_references_the_source():
    ds = make()
    ds.ImageType = ["ORIGINAL", "PRIMARY", "AXIAL"]
    apply_ops(ds, EditOps(flip_h=True))
    assert list(ds.ImageType) == ["DERIVED", "SECONDARY", "AXIAL"]
    assert ds.SourceImageSequence[0].ReferencedSOPInstanceUID == "1.2.3.4"
    assert "flipped horizontally" in ds.DerivationDescription


def make_enhanced(frames=3, rows=3, cols=4) -> Dataset:
    """An enhanced multi-frame object: orientation and spacing shared by all frames, one position per frame."""
    ds = make(rows=rows, cols=cols, frames=frames, geometry=False)
    shared = Dataset()
    orientation = Dataset()
    orientation.ImageOrientationPatient = [1, 0, 0, 0, 1, 0]
    measures = Dataset()
    measures.PixelSpacing = [0.5, 2.0]
    measures.SliceThickness = 3
    shared.PlaneOrientationSequence = [orientation]
    shared.PixelMeasuresSequence = [measures]
    ds.SharedFunctionalGroupsSequence = [shared]
    per_frame = []
    for index in range(frames):
        item, position = Dataset(), Dataset()
        position.ImagePositionPatient = [10.0, 20.0, 30.0 + 3 * index]
        item.PlanePositionSequence = [position]
        per_frame.append(item)
    ds.PerFrameFunctionalGroupsSequence = per_frame
    return ds


def _enhanced_position(ds, frame, r, c):
    shared = ds.SharedFunctionalGroupsSequence[0]
    iop = np.array(shared.PlaneOrientationSequence[0].ImageOrientationPatient, float)
    dr, dc = (float(v) for v in shared.PixelMeasuresSequence[0].PixelSpacing)
    p = np.array(ds.PerFrameFunctionalGroupsSequence[frame].PlanePositionSequence[0].ImagePositionPatient, float)
    return p + iop[:3] * dc * c + iop[3:] * dr * r


def test_enhanced_multiframe_geometry_follows_every_frame():
    for ops in (
        EditOps(rotate=90), EditOps(rotate=180), EditOps(rotate=270), EditOps(flip_h=True), EditOps(flip_v=True),
        EditOps(rotate=90, flip_v=True), EditOps(crop=CropBox(1, 1, 2, 2)),
    ):
        ds = make_enhanced()
        unique = (np.arange(36, dtype=np.uint16) + 100).reshape(3, 3, 4)
        ds.PixelData = unique.tobytes()
        where = {int(unique[f, r, c]): _enhanced_position(ds, f, r, c) for f in range(3) for r in range(3) for c in range(4)}
        apply_ops(ds, ops)
        after = ds.pixel_array
        for f in range(after.shape[0]):
            for r in range(after.shape[1]):
                for c in range(after.shape[2]):
                    assert np.allclose(_enhanced_position(ds, f, r, c), where[int(after[f, r, c])]), (ops, f, r, c)


def test_enhanced_shared_groups_are_changed_once_and_spacing_swaps_on_a_quarter_turn():
    ds = make_enhanced()
    apply_ops(ds, EditOps(rotate=90))
    shared = ds.SharedFunctionalGroupsSequence[0]
    assert list(shared.PixelMeasuresSequence[0].PixelSpacing) == [2.0, 0.5]
    assert list(shared.PlaneOrientationSequence[0].ImageOrientationPatient) == [0, -1, 0, 1, 0, 0]
    assert (ds.Rows, ds.Columns) == (4, 3)


def test_tags_only_changes_the_tags_and_not_the_pixels():
    ds = make()
    raw = bytes(ds.PixelData)
    flipped = make()
    apply_ops(flipped, EditOps(flip_h=True))
    report = apply_ops(ds, EditOps(flip_h=True, tags_only=True))
    assert bytes(ds.PixelData) == raw and (ds.Rows, ds.Columns) == (3, 4)
    assert list(ds.ImageOrientationPatient) == list(flipped.ImageOrientationPatient)
    assert list(ds.ImagePositionPatient) == list(flipped.ImagePositionPatient)
    assert report.expected is None and any("Only the orientation tags" in w for w in report.warnings)
    assert "ImageType" not in ds and "orientation tags" in ds.DerivationDescription.lower()
    turned = make()
    apply_ops(turned, EditOps(rotate=180, tags_only=True))
    both = make()
    apply_ops(both, EditOps(flip_h=True, flip_v=True))
    assert list(turned.ImageOrientationPatient) == list(both.ImageOrientationPatient)
    assert list(turned.ImagePositionPatient) == list(both.ImagePositionPatient)


def test_tags_only_keeps_a_compressed_image_compressed_and_rejects_other_edits():
    ds = make(rows=16, cols=20)
    ds.compress("1.2.840.10008.1.2.5", generate_instance_uid=False)
    apply_ops(ds, EditOps(flip_v=True, tags_only=True))
    assert ds.file_meta.TransferSyntaxUID.is_compressed
    for bad in ({"tags_only": "on", "rotate": "90"}, {"tags_only": "on", "crop_width": "3", "crop_height": "3"},
                {"tags_only": "on", "invert": "pixels"}, {"tags_only": "on", "grayscale": "on"}, {"tags_only": "on", "output": "rle"}):
        with pytest.raises(ValueError):
            parse_ops(bad)
    with pytest.raises(EditError):
        apply_ops(make(), EditOps(tags_only=True))


def test_store_as_rle_and_jpeg2000_are_lossless_and_verified():
    for kind, uid in (("rle", "1.2.840.10008.1.2.5"), ("j2k", "1.2.840.10008.1.2.4.90")):
        ds = make(rows=64, cols=64, bits=12)
        before = pixels(ds)
        report = apply_ops(ds, EditOps(rotate=90, output=kind))
        assert str(ds.file_meta.TransferSyntaxUID) == uid
        assert report.warnings == []
        assert np.array_equal(ds.pixel_array, np.rot90(before, k=-1))
        assert verify_edit(ds, report) == ""


def test_store_as_alone_only_re_encodes():
    ds = make(rows=64, cols=64)
    before = pixels(ds)
    apply_ops(ds, EditOps(output="rle"))
    assert np.array_equal(ds.pixel_array, before) and "ImageType" not in ds and "SourceImageSequence" not in ds


def test_an_image_too_small_for_jpeg2000_is_stored_uncompressed_with_a_note():
    ds = make(rows=8, cols=6)
    report = apply_ops(ds, EditOps(flip_h=True, output="j2k"))
    assert not ds.file_meta.TransferSyntaxUID.is_compressed
    assert any("stored uncompressed" in w for w in report.warnings)
    assert verify_edit(ds, report) == ""


def test_laterality_warning_and_overlay_removal():
    ds = make()
    ds.ImageLaterality = "L"
    ds.add_new(0x60003000, "OW", b"\x00\x00")
    report = apply_ops(ds, EditOps(flip_h=True))
    assert any("laterality" in w for w in report.warnings)
    assert any("Overlay" in w for w in report.warnings)
    assert (0x6000, 0x3000) not in ds


def test_verify_catches_a_pixel_that_did_not_take():
    ds = make()
    report = apply_ops(ds, EditOps(rotate=90))
    ds.PixelData = bytes(len(ds.PixelData))
    assert verify_edit(ds, report)


def test_empty_edit_and_parse():
    with pytest.raises(EditError):
        apply_ops(make(), EditOps())
    ops = parse_ops({"rotate": "270", "flip_h": "on", "invert": "pixels", "crop_width": "5", "crop_height": "6", "window_mode": "custom", "window_center": "40", "window_width": "400"})
    assert ops.rotate == 270 and ops.flip_h and ops.crop == CropBox(0, 0, 5, 6) and ops.window == (40.0, 400.0)
    for bad in ({"rotate": "45"}, {"invert": "x"}, {"window_mode": "custom", "window_center": "a", "window_width": "1"}):
        with pytest.raises(ValueError):
            parse_ops(bad)


def test_store_as_htj2k_is_lossless_for_every_pixel_layout():
    pytest.importorskip("imagecodecs")
    for kw in (dict(bits=16), dict(bits=12), dict(bits=16, signed=True), dict(bits=8, color=True), dict(bits=8, frames=3)):
        for rows, cols in ((64, 64), (8, 6), (33, 17)):
            ds = make(rows=rows, cols=cols, **kw)
            before = pixels(ds)
            report = apply_ops(ds, EditOps(flip_h=True, output="htj2k"))
            assert str(ds.file_meta.TransferSyntaxUID) == "1.2.840.10008.1.2.4.201", (kw, rows, cols, report.warnings)
            assert report.warnings == []
            assert np.array_equal(ds.pixel_array, np.flip(before, axis=-2 if kw.get("color") else -1))
            assert verify_edit(ds, report) == ""


def test_htj2k_choice_needs_the_package(monkeypatch):
    import app.tools.image_edit_engine as engine

    monkeypatch.setattr(engine, "htj2k_available", lambda: False)
    with pytest.raises(ValueError, match="not available"):
        parse_ops({"flip_h": "on", "output": "htj2k"})


def test_store_as_jpegls_is_lossless_for_every_pixel_layout_including_signed_extremes():
    pytest.importorskip("imagecodecs")
    for kw in (dict(bits=16), dict(bits=12), dict(bits=16, signed=True), dict(bits=12, signed=True), dict(bits=8, color=True), dict(bits=8, frames=3)):
        for rows, cols in ((64, 64), (8, 6), (33, 17)):
            ds = make(rows=rows, cols=cols, **kw)
            if kw.get("signed"):
                low = -(1 << (kw["bits"] - 1))
                raw = ds.pixel_array.copy()
                raw.flat[:4] = [-1, low, (1 << (kw["bits"] - 1)) - 1, -1000 if kw["bits"] == 16 else -1000]
                ds.PixelData = raw.tobytes()
            before = pixels(ds)
            report = apply_ops(ds, EditOps(flip_h=True, output="jls"))
            assert str(ds.file_meta.TransferSyntaxUID) == "1.2.840.10008.1.2.4.80", (kw, rows, cols, report.warnings)
            assert report.warnings == []
            assert np.array_equal(ds.pixel_array, np.flip(before, axis=-2 if kw.get("color") else -1))
            assert verify_edit(ds, report) == ""


def test_jpegls_choice_needs_the_package(monkeypatch):
    import app.tools.image_edit_engine as engine

    monkeypatch.setattr(engine, "jpegls_available", lambda: False)
    with pytest.raises(ValueError, match="not available"):
        parse_ops({"flip_h": "on", "output": "jls"})


def test_edit_record_is_a_valid_basic_text_sr_that_survives_a_file_round_trip():
    import io

    from pydicom import dcmread, dcmwrite

    from app.tools.image_edit_record import build_edit_record, referenced_sop_uids

    image = make()
    image.StudyInstanceUID, image.SeriesInstanceUID, image.SOPInstanceUID = "1.2.3", "1.2.3.4", "1.2.3.4.99"
    image.PatientName, image.PatientID, image.StudyDate = "X^Y", "P1", "20260101"
    record = build_edit_record("rotated 90 degrees clockwise", [(image, "1.2.3.4.1")])
    buffer = io.BytesIO()
    dcmwrite(buffer, record, enforce_file_format=True)
    buffer.seek(0)
    back = dcmread(buffer)
    assert str(back.SOPClassUID) == "1.2.840.10008.5.1.4.1.1.88.11" and back.Modality == "SR"
    assert back.StudyInstanceUID == "1.2.3" and back.SeriesInstanceUID != "1.2.3.4" and back.PatientID == "P1"
    assert back.ValueType == "CONTAINER" and back.ConceptNameCodeSequence[0].CodingSchemeDesignator == "99DICOMM"
    assert "1.2.3.4.1 -> 1.2.3.4.99" in back.ContentSequence[1].TextValue
    assert referenced_sop_uids(back) == {"1.2.3.4.99"}
    with pytest.raises(ValueError):
        build_edit_record("x", [])
