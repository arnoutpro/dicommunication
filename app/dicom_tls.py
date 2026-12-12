"""DICOM TLS, optional: the DICOM connection to a node (not DICOMweb, which has its own https settings).

Off by default. A node with ``tls`` ticked is contacted over TLS on its port; a node without it behaves as before.
``client_context`` turns the node's settings into an SSL context, ``probe`` runs the TLS handshake alone and says in
plain words why it failed, which is what a PACS administrator needs to know and what the DICOM library only logs.
"""

from __future__ import annotations

import socket
import ssl
from pathlib import Path

from app.ca_roots import add_bundled_roots
from app.models import LocalAE, RemoteNode


class TlsConfigError(ValueError):
    """The node's TLS settings cannot be used (a file is missing or unreadable)."""


def _readable(path: str, what: str) -> str:
    file = Path(path).expanduser()
    if not file.is_file():
        raise TlsConfigError(f"The {what} file was not found on this computer: {path}")
    return str(file)


def client_context(remote: RemoteNode) -> ssl.SSLContext:
    """The SSL context for connecting to ``remote``. Raises TlsConfigError for a missing file or a bad certificate."""
    cafile = _readable(remote.tls_ca_file, "CA certificate") if remote.tls_ca_file else None
    try:
        context = ssl.create_default_context(ssl.Purpose.SERVER_AUTH, cafile=cafile)
    except (ssl.SSLError, OSError) as exc:
        raise TlsConfigError(f"The CA certificate file could not be read: {exc}") from exc
    if cafile is None:
        add_bundled_roots(context)  # no CA file of its own: the public roots too, as a bundled Python has no store
    # Python 3.13 and newer also demand certificate details (for example an Authority Key Identifier) that many
    # PACS and hospital authority certificates, made years ago, do not have. The chain and the dates are still checked.
    context.verify_flags &= ~ssl.VERIFY_X509_STRICT
    if not remote.tls_verify:
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
    elif not remote.tls_check_hostname:
        context.check_hostname = False
    if remote.tls_client_cert:
        cert = _readable(remote.tls_client_cert, "client certificate")
        key = _readable(remote.tls_client_key, "client key") if remote.tls_client_key else None
        try:
            context.load_cert_chain(cert, key)
        except (ssl.SSLError, OSError) as exc:
            raise TlsConfigError(f"The client certificate and key could not be used (do they belong together, and is the key unencrypted?): {exc}") from exc
    return context


def tls_args(remote: RemoteNode) -> tuple[ssl.SSLContext, str] | None:
    """What ``AE.associate(tls_args=...)`` wants, or None when the node does not use TLS."""
    if not remote.tls:
        return None
    return client_context(remote), remote.connect_host


def explain(exc: BaseException, remote: RemoteNode) -> str:
    """A TLS or connection error in plain words, with what to change."""
    where = f"{remote.connect_host}:{remote.port}"
    if isinstance(exc, ssl.SSLCertVerificationError):
        code = getattr(exc, "verify_code", 0)
        if code in (18, 19):
            return (
                f"The node at {where} uses a self-signed certificate that is not trusted. Put its certificate (or its "
                "authority's) in the CA certificate file of this node, or untick Verify certificate for a lab node."
            )
        if code in (2, 20, 21):
            return (
                f"The certificate of {where} was not issued by an authority this computer trusts. Set the CA certificate file "
                "to the authority that issued it."
            )
        if code == 10:
            return f"The certificate of {where} has expired. The node's administrator has to renew it."
        if code == 9:
            return f"The certificate of {where} is not valid yet; check the clock of this computer and of the node."
        if code in (62, 64):
            return (
                f"The certificate of {where} is not made out for the address used ({remote.connect_host}). Use the name "
                "the certificate has, or untick Check host name for this node."
            )
        return f"The certificate of {where} was refused: {getattr(exc, 'verify_message', exc)}."
    text = str(exc).upper()
    if isinstance(exc, ssl.SSLError):
        if "WRONG_VERSION_NUMBER" in text or "UNKNOWN_PROTOCOL" in text or "HTTP_REQUEST" in text:
            return f"{where} did not answer with TLS. The node probably listens for plain DICOM on this port; untick Use TLS, or use the node's TLS port."
        if "CERTIFICATE_REQUIRED" in text or "BAD_CERTIFICATE" in text or "UNKNOWN_CA" in text or "CERTIFICATE_UNKNOWN" in text:
            return f"The node at {where} did not accept this side's certificate, or needs one. Set the client certificate and key of this node."
        if "PROTOCOL_VERSION" in text or "NO_PROTOCOLS" in text or "HANDSHAKE_FAILURE" in text or "NO_SHARED_CIPHER" in text:
            return f"The TLS handshake with {where} failed: no common TLS version or cipher (this side needs TLS 1.2 or newer). {exc}"
        return f"The TLS handshake with {where} failed: {exc}"
    if isinstance(exc, (ConnectionResetError, EOFError)) or "EOF" in text:
        return f"{where} closed the connection during the TLS handshake. It may not speak TLS on this port, or it refused this side's certificate."
    if isinstance(exc, socket.timeout | TimeoutError):
        return f"{where} did not answer in time."
    if isinstance(exc, ConnectionRefusedError):
        return f"{where} refused the connection: nothing listens on that port, or a firewall blocks it."
    return f"{type(exc).__name__}: {exc}"


def probe(remote: RemoteNode, timeout: float = 5.0) -> str | None:
    """Run the TLS handshake alone. None when it works, or the reason in plain words. Never raises."""
    try:
        context = client_context(remote)
    except TlsConfigError as exc:
        return str(exc)
    try:
        with socket.create_connection((remote.connect_host, remote.port), timeout=timeout) as raw:
            with context.wrap_socket(raw, server_hostname=remote.connect_host) as secured:
                # With TLS 1.3 a refusal of this side's certificate arrives after the handshake looks finished,
                # as an alert on the first read. A server that accepts says nothing, so the wait ends in a timeout.
                secured.settimeout(0.5)
                try:
                    if secured.recv(1) == b"":
                        # The node closed the connection right after the handshake, with no alert we could read (some
                        # systems, Windows among them, drop it). A node that accepts waits for the DICOM request.
                        return explain(ConnectionResetError(), remote)
                except (TimeoutError, socket.timeout):
                    pass
                return None
    except Exception as exc:  # noqa: BLE001
        return explain(exc, remote)


def server_context(local: LocalAE, data_dir: Path | str) -> ssl.SSLContext:
    """The SSL context for this workstation's DICOM listener. Without a certificate file of its own it serves the
    app's self-signed certificate (``app.tls``), which a PACS has to be told to trust. Raises TlsConfigError."""
    if local.tls_cert_file:
        cert = _readable(local.tls_cert_file, "certificate")
        key = _readable(local.tls_key_file, "key") if local.tls_key_file else None
    else:
        from app.tls import ensure_certificate

        files = ensure_certificate(data_dir)
        cert, key = str(files.cert), str(files.key)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    try:
        context.load_cert_chain(cert, key)
    except (ssl.SSLError, OSError) as exc:
        raise TlsConfigError(f"The certificate and key could not be used (do they belong together, and is the key unencrypted?): {exc}") from exc
    if local.tls_ca_file:
        try:
            context.load_verify_locations(_readable(local.tls_ca_file, "CA certificate"))
        except (ssl.SSLError, OSError) as exc:
            raise TlsConfigError(f"The CA certificate file could not be read: {exc}") from exc
        context.verify_mode = ssl.CERT_REQUIRED if local.tls_require_client_cert else ssl.CERT_OPTIONAL
    context.verify_flags &= ~ssl.VERIFY_X509_STRICT
    return context
