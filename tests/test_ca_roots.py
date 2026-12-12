"""The bundled public root certificates: a bundled Python (the macOS installer) has no store of its own."""

from __future__ import annotations

import json
import ssl
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import certifi
import pytest

from app import dicom_tls, dicomweb_client
from app.ca_roots import add_bundled_roots, web_context
from app.update_check import fetch_latest
from tests.test_dicom_tls import _node, _server, pki  # noqa: F401  (pki is a fixture)


@pytest.fixture()
def https_server(pki):  # noqa: F811
    """A small HTTPS server whose certificate comes from the test authority (not a public one)."""

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            body = json.dumps({"tag_name": "v1.2.3"}).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(pki["server"], pki["server_key"])
    httpd.socket = context.wrap_socket(httpd.socket, server_side=True)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"https://127.0.0.1:{httpd.server_address[1]}/latest"
    httpd.shutdown()
    httpd.server_close()


def test_the_bundled_roots_fill_an_empty_context_and_a_missing_bundle_is_not_an_error(monkeypatch) -> None:
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    assert context.get_ca_certs() == []
    add_bundled_roots(context)
    assert len(context.get_ca_certs()) > 50

    monkeypatch.setattr(certifi, "where", lambda: "/nowhere/cacert.pem")
    empty = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    add_bundled_roots(empty)  # the system store alone, no exception
    assert empty.get_ca_certs() == []
    assert web_context().verify_mode == ssl.CERT_REQUIRED


def test_https_is_checked_against_the_bundled_roots(https_server, pki, monkeypatch) -> None:  # noqa: F811
    headers = {"User-Agent": "Dicommunication"}
    refused = dicomweb_client.request(https_server, headers=headers, timeout=5, verify_tls=True)
    assert refused.status == 0 and "not trusted" in refused.error  # an authority nobody has heard of

    monkeypatch.setattr(certifi, "where", lambda: pki["ca"])  # now the authority is in the bundle
    accepted = dicomweb_client.request(https_server, headers=headers, timeout=5, verify_tls=True)
    assert accepted.status == 200 and accepted.error == ""
    unchecked = dicomweb_client.request(https_server, headers=headers, timeout=5, verify_tls=False)
    assert unchecked.status == 200


def test_the_update_check_explains_a_certificate_it_cannot_trust(https_server) -> None:
    state, reason = fetch_latest(https_server)
    assert state is None and "does not trust GitHub's certificate" in reason and "untick" not in reason


def test_dicom_tls_without_a_ca_file_uses_the_bundled_roots_too(pki, monkeypatch) -> None:  # noqa: F811
    server, port = _server(pki["server"], pki["server_key"])
    try:
        before = dicom_tls.probe(_node(port, tls=True))
        assert before and "not issued by an authority this computer trusts" in before
        monkeypatch.setattr(certifi, "where", lambda: pki["ca"])
        assert dicom_tls.probe(_node(port, tls=True)) is None
    finally:
        server.shutdown()
