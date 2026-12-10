"""The Help page links to the PDF manual: the bundled copy when the build ships it, else the hosted one."""

from __future__ import annotations

import app.routes.misc as misc


def test_help_links_to_the_hosted_manual_when_none_is_bundled(client, monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(misc, "manual_path", lambda: tmp_path / "missing.pdf")
    page = client.get("/help").text
    assert f'href="{misc.MANUAL_ONLINE_URL}"' in page
    assert 'rel="noopener noreferrer"' in page  # the hosted site must not learn this workstation's address
    assert client.get("/manual.pdf").status_code == 404


def test_help_links_to_the_bundled_manual_and_serves_it(client, monkeypatch, tmp_path) -> None:
    pdf = tmp_path / "manual.pdf"
    pdf.write_bytes(b"%PDF-1.4\n%test\n")
    monkeypatch.setattr(misc, "manual_path", lambda: pdf)
    page = client.get("/help").text
    assert 'href="/manual.pdf"' in page and misc.MANUAL_ONLINE_URL not in page
    response = client.get("/manual.pdf")
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.headers["content-disposition"].startswith("inline")
    assert response.content.startswith(b"%PDF")
