"""The image decoders the program relies on, and the licence rule behind them.

pydicom decodes compressed pixel data with whatever plugins are installed. The installers cannot add one later, so the
requirements must name every decoder the tools need, and this test fails if one is missing. It uses the compressed
files that ship inside pydicom, so it needs no network.

The JPEG decoder is GDCM and Pillow rather than pylibjpeg-libjpeg, which is GPL-3.0 and cannot ship inside this program.
"""

from __future__ import annotations

from pathlib import Path

import pydicom
import pytest
from pydicom.data import get_testdata_file

ROOT = Path(__file__).resolve().parent.parent

# (file inside pydicom's own test data, what it is)
FILES = [
    ("SC_rgb_jpeg_lossy_gdcm.dcm", "JPEG Baseline"),
    ("SC_rgb_jpeg_gdcm.dcm", "JPEG Lossless"),
    ("MR_small_jpeg_ls_lossless.dcm", "JPEG-LS Lossless"),
    ("JPEGLSNearLossless_08.dcm", "JPEG-LS Near-lossless"),
    ("MR_small_jp2klossless.dcm", "JPEG 2000 Lossless"),
    ("MR_small_RLE.dcm", "RLE"),
]


@pytest.mark.parametrize(("name", "label"), FILES, ids=[label for _name, label in FILES])
def test_compressed_pixel_data_decodes(name: str, label: str) -> None:
    path = get_testdata_file(name, download=False)
    if path is None:
        pytest.skip(f"{name} is not part of this pydicom")
    ds = pydicom.dcmread(path)
    assert ds.file_meta.TransferSyntaxUID.is_compressed, label
    pixels = ds.pixel_array
    assert pixels.shape[0] == ds.Rows and pixels.shape[1] == ds.Columns, label
    assert pixels.size > 0 and pixels.max() >= 0


def test_decompress_makes_the_object_uncompressed() -> None:
    """The Pixel Redact, the quick viewer and Dicom Import call Dataset.decompress()."""
    path = get_testdata_file("SC_rgb_jpeg_gdcm.dcm", download=False)
    if path is None:
        pytest.skip("SC_rgb_jpeg_gdcm.dcm is not part of this pydicom")
    ds = pydicom.dcmread(path)
    ds.decompress()
    assert not ds.file_meta.TransferSyntaxUID.is_compressed


def test_no_gpl_decoder_in_the_requirements() -> None:
    names = {
        line.split(">")[0].split("=")[0].split("<")[0].strip().lower()
        for line in (ROOT / "requirements.txt").read_text().splitlines()
        if line.strip() and not line.startswith("#")
    }
    assert "pylibjpeg-libjpeg" not in names, "pylibjpeg-libjpeg is GPL-3.0 and may not ship in this program"
    assert {"python-gdcm", "pillow", "pylibjpeg-openjpeg"} <= names
