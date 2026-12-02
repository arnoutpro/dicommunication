"""Draw an ECG (or other) waveform object as a picture for the quick viewer.

Each waveform item of the object (one group of channels sampled together, for
example the 12 leads of a resting ECG) becomes one page. The channels are
stacked on a light grid, one band each, with a common vertical scale so their
sizes can be compared. A quick look, not a measurement: no calipers, no
filters, no rhythm analysis. Drawn with numpy and the stroke font already used
for image labels, so no new dependency.
"""

from __future__ import annotations

import numpy as np
from pydicom.dataset import Dataset

from app.tools.dicom_preview import PreviewError, _encode_png
from app.tools.stroke_font import _draw_polyline, draw_text

WIDTH = 1100
BAND_HEIGHT = 70
LABEL_WIDTH = 64
MARGIN = 6
MAX_CHANNELS = 24
BACKGROUND = (255, 255, 255)
GRID_FINE = (250, 232, 232)
GRID_BOLD = (240, 190, 190)
TRACE = (20, 20, 20)
LABEL = (90, 90, 90)


def waveform_items(ds: Dataset) -> int:
    """How many waveform items (channel groups) the object holds; 0 when it holds none."""
    sequence = getattr(ds, "WaveformSequence", None)
    return len(sequence) if sequence else 0


def _channel_names(item: Dataset, count: int) -> list[str]:
    names: list[str] = []
    for channel in getattr(item, "ChannelDefinitionSequence", []) or []:
        source = (getattr(channel, "ChannelSourceSequence", None) or [None])[0]
        name = str(getattr(source, "CodeMeaning", "") or "").strip()
        for prefix in ("Lead ", "lead "):
            name = name.removeprefix(prefix)
        names.append(name)
    names += [""] * (count - len(names))
    return [name or str(index + 1) for index, name in enumerate(names[:count])]


def _samples(ds: Dataset, index: int) -> np.ndarray:
    try:
        array = ds.waveform_array(index)
    except Exception as exc:  # noqa: BLE001
        raise PreviewError(f"Could not read the waveform data: {exc}") from exc
    array = np.asarray(array, dtype=np.float64)
    if array.ndim == 1:
        array = array[:, None]
    if array.ndim != 2 or array.shape[0] < 2:
        raise PreviewError("This waveform holds no samples to draw.")
    return array


def render_waveform_png(ds: Dataset, index: int = 0) -> bytes:
    """PNG of waveform item ``index``."""
    items = waveform_items(ds)
    if not 0 <= index < items:
        raise PreviewError(f"Waveform {index + 1} is out of range (1 to {items}).")
    data = _samples(ds, index)
    channels = min(data.shape[1], MAX_CHANNELS)
    data = data[:, :channels]
    item = ds.WaveformSequence[index]
    names = _channel_names(item, channels)
    frequency = float(getattr(item, "SamplingFrequency", 0) or 0)

    plot_width = WIDTH - LABEL_WIDTH - MARGIN
    height = channels * BAND_HEIGHT + 2 * MARGIN
    image = np.empty((height, WIDTH, 3), dtype=np.uint8)
    image[:] = BACKGROUND

    # Grid: a line per 0.2 s, bolder per second, when the sampling rate is known (else tenths of the width).
    seconds = data.shape[0] / frequency if frequency > 0 else 0.0
    if seconds > 0:
        step = 0.2
        ticks = [(k * step / seconds, k % 5 == 0) for k in range(int(seconds / step) + 1)]
    else:
        ticks = [(k / 10, k % 5 == 0) for k in range(11)]
    for fraction, bold in ticks:
        x = LABEL_WIDTH + int(round(fraction * (plot_width - 1)))
        image[MARGIN : height - MARGIN, x : x + 1, :] = GRID_BOLD if bold else GRID_FINE

    # One vertical scale for every channel: the 99.5th percentile of what is drawn after taking out each baseline.
    centred = data - np.median(data, axis=0)
    reach = float(np.percentile(np.abs(centred), 99.5)) or 1.0
    half_band = BAND_HEIGHT / 2 - 4
    columns = np.array_split(np.arange(data.shape[0]), min(plot_width, data.shape[0]))
    for channel in range(channels):
        middle = MARGIN + channel * BAND_HEIGHT + BAND_HEIGHT / 2
        image[int(middle) : int(middle) + 1, LABEL_WIDTH : WIDTH - MARGIN, :] = GRID_FINE
        points: list[tuple[float, float]] = []
        for column, rows in enumerate(columns):
            x = LABEL_WIDTH + column * (plot_width - 1) / max(1, len(columns) - 1)
            low, high = centred[rows, channel].min(), centred[rows, channel].max()
            for value in (low, high) if len(columns) < data.shape[0] else (centred[rows[0], channel],):
                y = middle - float(np.clip(value / reach, -1.2, 1.2)) * half_band
                points.append((x, y))
        _draw_polyline(image, points, 1.2, TRACE, True)
        draw_text(
            image, names[channel][:6], 2, int(middle) - 10, LABEL_WIDTH - 4, int(middle) + 10, LABEL, True
        )
    return _encode_png(image)
