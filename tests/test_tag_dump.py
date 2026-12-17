"""The All tags panel of the quick viewer (app/tag_dump.py, GET .../view/{token}/tags)."""

from __future__ import annotations

import re

import pytest
from fastapi.testclient import TestClient
from pydicom.dataset import Dataset

from app import tag_dump, viewer
from test_viewer import SERIES, STUDY, _app, _inst


@pytest.fixture(autouse=True)
def _empty_store():
    viewer.VIEWS.clear()
    yield
    viewer.VIEWS.clear()


def _with_extras(number: int, *, private: bool = False, protocol: str = "A") -> Dataset:
    ds = _inst(number)
    ds.ProtocolName = protocol
    if private:
        block = ds.private_block(0x0019, "ACME_TEST", create=True)
        block.add_new(0x10, "LO", "secret setting")
    item = Dataset()
    item.CodeValue = "T-1"
    ds.AnatomicRegionSequence = [item]
    return ds


def test_tags_missing_from_the_presets_are_listed_and_counted_over_all_instances() -> None:
    report = tag_dump.collect([_with_extras(1, private=True), _with_extras(2)])
    by_tag = {row.tag: row for row in report.rows}
    assert report.instances == 2
    private = [row for row in report.rows if row.private and row.vr == "LO" and row.first == "secret setting"]
    assert len(private) == 1 and private[0].instances == 1 and private[0].instances < report.instances
    assert by_tag["(0018,1030)"].instances == 2  # Protocol Name
    assert any(row.depth == 1 and row.name == "Code Value" for row in report.rows)  # a sequence's items are listed


def test_a_tag_that_differs_between_images_is_flagged() -> None:
    report = tag_dump.collect([_with_extras(1, protocol="A"), _with_extras(2, protocol="B")])
    protocol = next(row for row in report.rows if row.tag == "(0018,1030)")
    assert protocol.varies and protocol.distinct_count == 2
    assert not next(row for row in report.rows if row.tag == "(0020,000D)").varies  # same study UID
    assert next(row for row in report.rows if row.tag == "(0020,0013)").varies  # instance number
    assert report.varying_count >= 2


def test_the_dump_is_in_the_pydicom_layout_and_hides_patient_values_on_request() -> None:
    ds = _with_extras(1)
    ds.PatientName = "DOE^JANE"
    plain = tag_dump.dump(ds, mask=False)
    assert "(0010, 0010) Patient's Name" in plain and "'DOE^JANE'" in plain
    assert "(0008, 0060) Modality" in plain and "CS: " in plain
    assert "Array of" in plain  # pixel data is a size, never the bytes
    masked = tag_dump.dump(ds, mask=True)
    assert "DOE^JANE" not in masked and tag_dump.MASK in masked
    assert "SQ: 1 item(s)" in plain and "---------" in plain


def test_the_panel_loads_for_a_held_series_and_is_gone_afterwards(tmp_path) -> None:
    server, app, remote = _app(tmp_path)
    try:
        with TestClient(app) as client:
            opened = client.post("/tools/c-find-advanced/view", data={"remote_id": remote.id, "study_uid": STUDY}).text
            assert "All tags of this series" in opened and "Load all tags" in opened
            token = re.search(r'data-viewer-src="[^"]*/view/([A-Za-z0-9_-]+)/"', opened).group(1)
            panel = client.get(f"/tools/c-find-advanced/view/{token}/tags")
            assert panel.status_code == 200 and panel.headers["cache-control"] == "no-store"
            assert "Modality" in panel.text and "data-tags-copy" in panel.text and "data-tags-dump" in panel.text
            assert "DOE^JANE" not in panel.text  # masked by default
            shown = client.get(f"/tools/c-find-advanced/view/{token}/tags?mask=0")
            assert "DOE^JANE" in shown.text
            assert client.get(f"/tools/c-find-advanced/view/{token}/tags?instance=99").status_code == 200

            client.post("/tools/c-find-advanced/view/release", data={"token": token})
            assert client.get(f"/tools/c-find-advanced/view/{token}/tags").status_code == 410
    finally:
        server.shutdown()


def test_the_panel_offers_send_to_tag_compare_with_a_link_to_the_page(tmp_path) -> None:
    server, app, remote = _app(tmp_path)
    try:
        with TestClient(app) as client:
            opened = client.post("/tools/c-find-advanced/view", data={"remote_id": remote.id, "study_uid": STUDY}).text
            token = re.search(r'data-viewer-src="[^"]*/view/([A-Za-z0-9_-]+)/"', opened).group(1)
            panel = client.get(f"/tools/c-find-advanced/view/{token}/tags").text
            assert "data-tags-send" in panel and 'data-compare-url="/tools/dicom-compare"' in panel
            assert "Send to Tag Compare" in panel
    finally:
        server.shutdown()
