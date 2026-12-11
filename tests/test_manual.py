"""Help is the PDF manual: the bundled copy when the build ships it, else the hosted one."""

from __future__ import annotations

import app.routes.misc as misc


def test_help_button_opens_the_manual_in_a_new_tab(client) -> None:
    page = client.get("/").text
    assert 'href="/manual.pdf"' in page and 'target="_blank"' in page and 'rel="noopener noreferrer"' in page


def test_old_help_links_redirect_to_the_manual(client) -> None:
    response = client.get("/help", follow_redirects=False)
    assert response.status_code == 307 and response.headers["location"] == "/manual.pdf"


def test_manual_redirects_to_the_hosted_copy_when_none_is_bundled(client, monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(misc, "manual_path", lambda: tmp_path / "missing.pdf")
    response = client.get("/manual.pdf", follow_redirects=False)
    assert response.status_code == 307 and response.headers["location"] == misc.MANUAL_ONLINE_URL


def test_the_bundled_manual_is_served_inline(client, monkeypatch, tmp_path) -> None:
    pdf = tmp_path / "manual.pdf"
    pdf.write_bytes(b"%PDF-1.4\n%test\n")
    monkeypatch.setattr(misc, "manual_path", lambda: pdf)
    response = client.get("/manual.pdf")
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.headers["content-disposition"].startswith("inline")
    assert response.content.startswith(b"%PDF")
