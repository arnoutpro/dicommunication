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


def test_enhanced_geometry_refused_for_geometry_edits_only():
    ds = make()
    item = Dataset()
    item.PlanePositionSequence = [Dataset()]
    ds.PerFrameFunctionalGroupsSequence = [item]
    with pytest.raises(EditError):
        apply_ops(ds, EditOps(rotate=90))
    apply_ops(ds, EditOps(invert="pixels"))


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
