"""Root certificates for the app's own HTTPS connections (DICOMweb nodes, webhooks, the update check).

A bundled Python on macOS has no root certificate store of its own, so every HTTPS connection to a server with a
public certificate failed with "unable to get local issuer certificate". The certificates of the public authorities
that come with the ``certifi`` package are therefore added to what the system provides. A private hospital authority
still comes from the system store or from a CA certificate file set on the node.
"""

from __future__ import annotations

import ssl


def add_bundled_roots(context: ssl.SSLContext) -> ssl.SSLContext:
    try:
        import certifi

        context.load_verify_locations(cafile=certifi.where())
    except (ImportError, OSError, ssl.SSLError):
        pass  # the system store alone, as before
    return context


def web_context() -> ssl.SSLContext:
    """A client context that checks certificates against the system store and the bundled public roots.

    Python 3.13 and newer also demand certificate details (for example an Authority Key Identifier) that many hospital
    authority certificates, made years ago, do not have; the chain, the host name and the dates are still checked."""
    context = add_bundled_roots(ssl.create_default_context())
    context.verify_flags &= ~ssl.VERIFY_X509_STRICT
    return context
