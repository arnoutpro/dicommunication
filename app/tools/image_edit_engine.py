"""Pixel and geometry edits for Dicom Image Edit: rotate, flip, invert, crop, grayscale and a baked-in window.

``apply_ops(ds, ops)`` changes one dataset in place and returns an ``EditReport``. It is a pure function of the
dataset (no network, no disk), so it is tested on its own.

The operations always run in one fixed order, whatever order the person ticked them in:

    crop -> rotate -> flip horizontal -> flip vertical -> grayscale -> window -> invert

Every geometry edit also moves the tags that describe the geometry, because a rotated image with the old tags is
wrong in a viewer that uses them: Rows/Columns, Pixel Spacing, Imager Pixel Spacing, Pixel Aspect Ratio, Image
Position/Orientation (Patient) and Patient Orientation. Enhanced multi-frame objects keep that geometry in
functional-group sequences; those are refused for crop/rotate/flip instead of being half-updated.

The result is marked as a derived image (Image Type DERIVED\\SECONDARY, Source Image Sequence, Derivation Description).
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from pydicom.dataset import Dataset
from pydicom.sequence import Sequence

ROTATIONS = (0, 90, 180, 270)


class EditError(Exception):
    """An instance could not be edited. The message is shown to the person, per instance."""


@dataclass(frozen=True)
class CropBox:
    x: int
    y: int
    width: int  # 0 = to the right edge
    height: int  # 0 = to the bottom edge


@dataclass(frozen=True)
class EditOps:
    rotate: int = 0  # degrees clockwise
    flip_h: bool = False  # mirror left <-> right
    flip_v: bool = False  # mirror top <-> bottom
    invert: str = ""  # "" | "pixels" | "photometric"
    grayscale: bool = False
    crop: CropBox | None = None
    window: tuple[float, float] | None = None  # (center, width) baked into the pixels
    window_from_image: bool = False  # bake the image's own first window

    def is_empty(self) -> bool:
        return not (
            self.rotate or self.flip_h or self.flip_v or self.invert or self.grayscale or self.crop
            or self.window or self.window_from_image
        )

    @property
    def changes_geometry(self) -> bool:
        return bool(self.rotate or self.flip_h or self.flip_v or self.crop)

    def describe(self) -> str:
        parts: list[str] = []
        if self.crop:
            c = self.crop
            parts.append(f"cropped to x={c.x} y={c.y} w={c.width or 'edge'} h={c.height or 'edge'}")
        if self.rotate:
            parts.append(f"rotated {self.rotate} degrees clockwise")
        if self.flip_h:
            parts.append("flipped horizontally")
        if self.flip_v:
            parts.append("flipped vertically")
        if self.grayscale:
            parts.append("converted to grayscale")
        if self.window_from_image:
            parts.append("window of the image baked in")
        elif self.window:
            parts.append(f"window {self.window[0]:g}/{self.window[1]:g} baked in")
        if self.invert == "pixels":
            parts.append("pixel values inverted")
        elif self.invert == "photometric":
            parts.append("polarity inverted (Photometric Interpretation)")
        return ", ".join(parts)


@dataclass
class EditReport:
    description: str = ""
    warnings: list[str] = field(default_factory=list)
    expected: np.ndarray | None = None  # what verify_edit compares the written bytes to


def parse_ops(values: dict[str, object]) -> EditOps:
    """EditOps from loose form values. Raises ValueError with a message fit to show."""

    def number(key: str, default: int = 0) -> int:
        raw = str(values.get(key) or "").strip()
        if not raw:
            return default
        try:
            return int(float(raw))
        except ValueError as exc:
            raise ValueError(f"{key.replace('_', ' ').capitalize()} must be a number.") from exc

    rotate = number("rotate") % 360
    if rotate not in ROTATIONS:
        raise ValueError("Rotate must be 0, 90, 180 or 270 degrees.")
    invert = str(values.get("invert") or "").strip()
    if invert not in ("", "pixels", "photometric"):
        raise ValueError("Invert must be pixels or photometric.")
    crop = None
    if any(str(values.get(k) or "").strip() for k in ("crop_width", "crop_height")):
        crop = CropBox(max(0, number("crop_x")), max(0, number("crop_y")), max(0, number("crop_width")), max(0, number("crop_height")))
    window = None
    window_from_image = False
    mode = str(values.get("window_mode") or "").strip()
    if mode == "image":
        window_from_image = True
    elif mode == "custom":
        try:
            center = float(str(values.get("window_center") or "").strip())
            width = float(str(values.get("window_width") or "").strip())
        except ValueError as exc:
            raise ValueError("Window centre and width must be numbers.") from exc
        if width < 1:
            raise ValueError("Window width must be at least 1.")
        window = (center, width)
    return EditOps(
        rotate=rotate, flip_h=bool(values.get("flip_h")), flip_v=bool(values.get("flip_v")), invert=invert,
        grayscale=bool(values.get("grayscale")), crop=crop, window=window, window_from_image=window_from_image,
    )


# --- tag helpers -----------------------------------------------------------------------------------------

_OPPOSITE = {"L": "R", "R": "L", "A": "P", "P": "A", "H": "F", "F": "H"}


def _opposite(direction: str) -> str:
    return "".join(_OPPOSITE.get(letter, letter) for letter in direction)


def _floats(ds: Dataset, keyword: str, count: int) -> list[float] | None:
    if keyword not in ds:
        return None
    try:
        values = [float(v) for v in ds.get(keyword)]
    except (TypeError, ValueError):
        return None
    return values if len(values) == count else None


def _set_floats(ds: Dataset, keyword: str, values: list[float]) -> None:
    setattr(ds, keyword, [float(f"{v:.10g}") for v in values])


def _tags_flip_h(ds: Dataset, cols: int) -> None:
    ipp, iop, spacing = _floats(ds, "ImagePositionPatient", 3), _floats(ds, "ImageOrientationPatient", 6), _floats(ds, "PixelSpacing", 2)
    if ipp and iop and spacing:
        row_dir = iop[:3]
        _set_floats(ds, "ImagePositionPatient", [p + d * spacing[1] * (cols - 1) for p, d in zip(ipp, row_dir)])
        _set_floats(ds, "ImageOrientationPatient", [-d for d in row_dir] + iop[3:])
    _patient_orientation(ds, flip_row=True)


def _tags_flip_v(ds: Dataset, rows: int) -> None:
    ipp, iop, spacing = _floats(ds, "ImagePositionPatient", 3), _floats(ds, "ImageOrientationPatient", 6), _floats(ds, "PixelSpacing", 2)
    if ipp and iop and spacing:
        col_dir = iop[3:]
        _set_floats(ds, "ImagePositionPatient", [p + d * spacing[0] * (rows - 1) for p, d in zip(ipp, col_dir)])
        _set_floats(ds, "ImageOrientationPatient", iop[:3] + [-d for d in col_dir])
    _patient_orientation(ds, flip_col=True)


def _tags_rotate_cw(ds: Dataset, rows: int) -> None:
    """One quarter turn clockwise. ``rows`` is the row count before the turn."""
    ipp, iop, spacing = _floats(ds, "ImagePositionPatient", 3), _floats(ds, "ImageOrientationPatient", 6), _floats(ds, "PixelSpacing", 2)
    if ipp and iop and spacing:
        row_dir, col_dir = iop[:3], iop[3:]
        # The new top-left pixel is the old bottom-left one; new rows run along the old columns' reverse.
        _set_floats(ds, "ImagePositionPatient", [p + d * spacing[0] * (rows - 1) for p, d in zip(ipp, col_dir)])
        _set_floats(ds, "ImageOrientationPatient", [-d for d in col_dir] + row_dir)
    if spacing:
        _set_floats(ds, "PixelSpacing", [spacing[1], spacing[0]])
    imager = _floats(ds, "ImagerPixelSpacing", 2)
    if imager:
        _set_floats(ds, "ImagerPixelSpacing", [imager[1], imager[0]])
    ratio = _floats(ds, "PixelAspectRatio", 2)
    if ratio:
        ds.PixelAspectRatio = [int(ratio[1]), int(ratio[0])]
    _patient_orientation(ds, rotate=True)


def _patient_orientation(ds: Dataset, flip_row: bool = False, flip_col: bool = False, rotate: bool = False) -> None:
    if "PatientOrientation" not in ds:
        return
    try:
        row_dir, col_dir = (str(v) for v in ds.PatientOrientation)
    except (TypeError, ValueError):
        return
    if flip_row:
        row_dir = _opposite(row_dir)
    if flip_col:
        col_dir = _opposite(col_dir)
    if rotate:
        row_dir, col_dir = _opposite(col_dir), row_dir
    ds.PatientOrientation = [row_dir, col_dir]


def _has_enhanced_geometry(ds: Dataset) -> bool:
    for name in ("SharedFunctionalGroupsSequence", "PerFrameFunctionalGroupsSequence"):
        for item in ds.get(name) or []:
            for inner in ("PlanePositionSequence", "PlaneOrientationSequence", "PixelMeasuresSequence"):
                if inner in item:
                    return True
    return False


# --- pixel helpers ---------------------------------------------------------------------------------------


def _decode(ds: Dataset) -> np.ndarray:
    if "PixelData" not in ds:
        raise EditError("No Pixel Data element — not an image instance.")
    syntax = getattr(getattr(ds, "file_meta", None), "TransferSyntaxUID", None)
    if syntax is not None and syntax.is_compressed:
        try:
            ds.decompress(generate_instance_uid=False)
        except Exception as exc:  # noqa: BLE001
            raise EditError(
                f"Could not decode compressed pixel data ({exc}). "
                "This program cannot decode this Transfer Syntax (12-bit JPEG Extended is not supported)."
            ) from exc
    if int(getattr(ds, "BitsAllocated", 0) or 0) not in (8, 16):
        raise EditError(f"{getattr(ds, 'BitsAllocated', '?')}-bit allocated pixel data is not supported (8 or 16 only).")
    try:
        array = ds.pixel_array
    except Exception as exc:  # noqa: BLE001
        raise EditError(f"Could not read pixel data: {exc}") from exc
    frames = int(getattr(ds, "NumberOfFrames", 1) or 1)
    color = int(getattr(ds, "SamplesPerPixel", 1) or 1) > 1
    expected = 2 + (1 if frames > 1 else 0) + (1 if color else 0)
    if array.ndim != expected:
        raise EditError(f"Unexpected pixel array shape {array.shape} for {frames} frame(s).")
    if array.dtype.kind not in "iu":
        raise EditError("Floating point pixel data is not supported.")
    return np.array(array)  # a writable copy: pydicom may hand back a read-only view


def _axes(array: np.ndarray, color: bool) -> tuple[int, int]:
    """(row axis, column axis) of a decoded array."""
    return (array.ndim - 3, array.ndim - 2) if color else (array.ndim - 2, array.ndim - 1)


def _stored_mask(ds: Dataset) -> int:
    """Largest unsigned stored value, or -1 for signed data (where ``-1 - v`` mirrors the range)."""
    if int(getattr(ds, "PixelRepresentation", 0) or 0) == 1:
        return -1
    return (1 << int(getattr(ds, "BitsStored", 8) or 8)) - 1


def _to_rgb(ds: Dataset, array: np.ndarray) -> np.ndarray:
    photometric = str(getattr(ds, "PhotometricInterpretation", ""))
    if photometric == "RGB":
        return array
    if photometric == "YBR_FULL":
        from pydicom.pixels import convert_color_space

        ds.PhotometricInterpretation = "RGB"
        return np.array(convert_color_space(array, "YBR_FULL", "RGB"))
    raise EditError(f"{photometric or 'This colour model'} is not supported for this edit (RGB and YBR_FULL are).")


def _remove(ds: Dataset, *keywords: str) -> None:
    for keyword in keywords:
        if keyword in ds:
            del ds[keyword]


def _mirror_windows(ds: Dataset, mask: int) -> None:
    """After v -> mask - v on the stored values, a window (centre c, width w) shows the same picture at c' = m*mask + 2b - c."""
    centers = _floats_any(ds, "WindowCenter")
    if centers is None:
        return
    slope = float(getattr(ds, "RescaleSlope", 1) or 1)
    intercept = float(getattr(ds, "RescaleIntercept", 0) or 0)
    _set_any(ds, "WindowCenter", [slope * mask + 2 * intercept - c for c in centers])


def _floats_any(ds: Dataset, keyword: str) -> list[float] | None:
    if keyword not in ds:
        return None
    value = ds.get(keyword)
    try:
        if isinstance(value, (list, tuple)) or hasattr(value, "__iter__") and not isinstance(value, (str, bytes)):
            return [float(v) for v in value]
        return [float(value)]
    except (TypeError, ValueError):
        return None


def _set_any(ds: Dataset, keyword: str, values: list[float]) -> None:
    values = [float(f"{v:.10g}") for v in values]
    setattr(ds, keyword, values if len(values) > 1 else values[0])


def _image_window(ds: Dataset) -> tuple[float, float]:
    centers, widths = _floats_any(ds, "WindowCenter"), _floats_any(ds, "WindowWidth")
    if not centers or not widths:
        raise EditError("The image has no Window Center / Width of its own to bake in.")
    return centers[0], widths[0]


def _bake_window(ds: Dataset, array: np.ndarray, center: float, width: float) -> np.ndarray:
    if int(getattr(ds, "SamplesPerPixel", 1) or 1) != 1 or str(getattr(ds, "PhotometricInterpretation", "")) not in (
        "MONOCHROME1", "MONOCHROME2"
    ):
        raise EditError("A window can only be baked into a grayscale (MONOCHROME) image.")
    slope = float(getattr(ds, "RescaleSlope", 1) or 1)
    intercept = float(getattr(ds, "RescaleIntercept", 0) or 0)
    values = array.astype(np.float64) * slope + intercept
    # DICOM linear window (PS3.3 C.11.2.1.2): the output spans the full stored range.
    top = (1 << int(getattr(ds, "BitsStored", 8) or 8)) - 1
    scaled = ((values - (center - 0.5)) / (width - 1.0) + 0.5) * top
    out = np.clip(np.rint(scaled), 0, top).astype(np.uint16 if int(ds.BitsAllocated) == 16 else np.uint8)
    ds.PixelRepresentation = 0
    _remove(
        ds, "RescaleSlope", "RescaleIntercept", "RescaleType", "WindowCenter", "WindowWidth", "WindowCenterWidthExplanation",
        "VOILUTSequence", "VOILUTFunction", "ModalityLUTSequence", "SmallestImagePixelValue", "LargestImagePixelValue",
    )
    return out


# --- the edit ---------------------------------------------------------------------------------------------


def apply_ops(ds: Dataset, ops: EditOps) -> EditReport:
    """Apply ``ops`` to ``ds`` in place. Raises EditError when it cannot be done; ``ds`` is then not fit to send."""
    if ops.is_empty():
        raise EditError("No edit selected.")
    if ops.changes_geometry and _has_enhanced_geometry(ds):
        raise EditError(
            "Enhanced multi-frame objects keep their geometry per frame; crop, rotate and flip are not supported for them "
            "(invert, grayscale and window are)."
        )
    if ops.invert == "photometric":
        if str(getattr(ds, "PhotometricInterpretation", "")) not in ("MONOCHROME1", "MONOCHROME2"):
            raise EditError("Inverting the polarity needs a grayscale image (MONOCHROME1 or MONOCHROME2).")
    if ops.invert == "photometric" and not (
        ops.changes_geometry or ops.grayscale or ops.window or ops.window_from_image
    ):
        return _photometric_only(ds, ops)

    return _apply(ds, ops)  # on EditError ds may be partly changed: the caller drops it, it is never sent


def _photometric_only(ds: Dataset, ops: EditOps) -> EditReport:
    ds.PhotometricInterpretation = "MONOCHROME1" if ds.PhotometricInterpretation == "MONOCHROME2" else "MONOCHROME2"
    report = EditReport(description=ops.describe())
    _mark_derived(ds, report.description)
    return report


def _apply(ds: Dataset, ops: EditOps) -> EditReport:
    report = EditReport(description=ops.describe())
    array = _decode(ds)
    color = int(getattr(ds, "SamplesPerPixel", 1) or 1) > 1
    rows_axis, cols_axis = _axes(array, color)

    def index(y0: int, y1: int, x0: int, x1: int):
        selector = [slice(None)] * array.ndim
        selector[rows_axis] = slice(y0, y1)
        selector[cols_axis] = slice(x0, x1)
        return tuple(selector)

    if ops.crop:
        rows, cols = array.shape[rows_axis], array.shape[cols_axis]
        c = ops.crop
        x0, y0 = min(c.x, cols), min(c.y, rows)
        x1 = cols if not c.width else min(cols, x0 + c.width)
        y1 = rows if not c.height else min(rows, y0 + c.height)
        if x1 <= x0 or y1 <= y0:
            raise EditError("The crop box lies outside the image.")
        ipp, iop, spacing = _floats(ds, "ImagePositionPatient", 3), _floats(ds, "ImageOrientationPatient", 6), _floats(ds, "PixelSpacing", 2)
        if ipp and iop and spacing:
            _set_floats(
                ds, "ImagePositionPatient",
                [p + r * spacing[1] * x0 + k * spacing[0] * y0 for p, r, k in zip(ipp, iop[:3], iop[3:])],
            )
        array = array[index(y0, y1, x0, x1)]

    for _ in range(ops.rotate // 90):
        _tags_rotate_cw(ds, array.shape[rows_axis])
        array = np.rot90(array, k=-1, axes=(rows_axis, cols_axis))
    if ops.flip_h:
        _tags_flip_h(ds, array.shape[cols_axis])
        array = np.flip(array, axis=cols_axis)
    if ops.flip_v:
        _tags_flip_v(ds, array.shape[rows_axis])
        array = np.flip(array, axis=rows_axis)

    if ops.grayscale:
        if not color:
            raise EditError("Grayscale needs a colour image; this one is already grayscale.")
        rgb = _to_rgb(ds, array).astype(np.float64)
        luma = rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114
        array = np.clip(np.rint(luma), 0, np.iinfo(array.dtype).max).astype(array.dtype)
        color = False
        ds.SamplesPerPixel = 1
        ds.PhotometricInterpretation = "MONOCHROME2"
        _remove(ds, "PlanarConfiguration", "RedPaletteColorLookupTableDescriptor")

    if ops.window or ops.window_from_image:
        center, width = _image_window(ds) if ops.window_from_image else ops.window  # type: ignore[misc]
        array = _bake_window(ds, array, center, width)
        report.warnings.append("The window is part of the pixels now; Hounsfield / rescaled values can no longer be measured.")

    if ops.invert == "pixels":
        photometric = str(getattr(ds, "PhotometricInterpretation", ""))
        if color:
            array = _to_rgb(ds, array)
            array = (_stored_mask(ds) - array.astype(np.int64)).astype(array.dtype)
        elif photometric in ("MONOCHROME1", "MONOCHROME2"):
            mask = _stored_mask(ds)
            array = (mask - array.astype(np.int64)).astype(array.dtype)
            _mirror_windows(ds, mask)
        else:
            raise EditError(f"Inverting pixel values is not supported for {photometric or 'this'} images.")
    elif ops.invert == "photometric":
        ds.PhotometricInterpretation = "MONOCHROME1" if ds.PhotometricInterpretation == "MONOCHROME2" else "MONOCHROME2"

    array = np.ascontiguousarray(array)
    ds.Rows = int(array.shape[_axes(array, color)[0]])
    ds.Columns = int(array.shape[_axes(array, color)[1]])
    ds.PixelData = array.tobytes()
    if "PlanarConfiguration" in ds:
        ds.PlanarConfiguration = 0
    if ds["PixelData"].VR != ("OW" if int(ds.BitsAllocated) == 16 else "OB"):
        ds["PixelData"].VR = "OW" if int(ds.BitsAllocated) == 16 else "OB"
    report.expected = array

    if (ops.flip_h or ops.flip_v or ops.rotate) and any(k in ds for k in ("ImageLaterality", "Laterality", "PatientOrientation")):
        report.warnings.append(
            "The image carries laterality information; check that flipping or rotating it is clinically what you intend."
        )
    if ops.changes_geometry:
        overlay_tags = [e.tag for e in ds if (e.tag.group & 0xFF00) == 0x6000]
        if overlay_tags:
            for tag in overlay_tags:
                del ds[tag]
            report.warnings.append("Overlay planes were removed: they no longer line up with the edited image.")
    _mark_derived(ds, report.description)
    return report


def _mark_derived(ds: Dataset, description: str) -> None:
    image_type = [str(v) for v in ds.get("ImageType", [])]
    image_type = (["DERIVED", "SECONDARY"] + image_type[2:]) if len(image_type) >= 2 else ["DERIVED", "SECONDARY"]
    ds.ImageType = image_type
    source = Dataset()
    source.ReferencedSOPClassUID = str(getattr(ds, "SOPClassUID", ""))
    source.ReferencedSOPInstanceUID = str(getattr(ds, "SOPInstanceUID", ""))
    existing = list(ds.get("SourceImageSequence") or [])
    ds.SourceImageSequence = Sequence(existing + [source])
    ds.DerivationDescription = (f"Edited with Dicommunication: {description}"[:1024]) if description else "Edited with Dicommunication"
    # The edit is not a lossy re-compression: pixel data is stored uncompressed, so no Lossy flag is set.


def verify_edit(ds: Dataset, report: EditReport) -> str:
    """Re-read ``ds``'s pixel data as it will be sent and compare it with what the edit produced. "" when it matches."""
    if report.expected is None:  # a header-only edit
        return ""
    try:
        written = ds.pixel_array
    except Exception as exc:  # noqa: BLE001
        return f"Could not re-read pixel data: {exc}"
    expected = report.expected
    if int(ds.Rows) != _rows_of(expected, ds) or int(ds.Columns) != _cols_of(expected, ds):
        return "Rows/Columns do not match the written pixels."
    if written.shape != expected.shape:
        return f"Written pixel array has shape {written.shape}, expected {expected.shape}."
    if not np.array_equal(written, expected):
        return f"{int(np.count_nonzero(written != expected))} pixel value(s) differ from the edit result."
    return ""


def _rows_of(array: np.ndarray, ds: Dataset) -> int:
    return array.shape[_axes(array, int(getattr(ds, "SamplesPerPixel", 1) or 1) > 1)[0]]


def _cols_of(array: np.ndarray, ds: Dataset) -> int:
    return array.shape[_axes(array, int(getattr(ds, "SamplesPerPixel", 1) or 1) > 1)[1]]
