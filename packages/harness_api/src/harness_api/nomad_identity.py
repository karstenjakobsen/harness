"""Shared validation for explicit Nomad destinations and job handles."""

import re
from urllib.parse import urlsplit


def nomad_job_path(handle: str) -> str:
    # Unreserved characters cannot introduce a path, query or fragment.
    if not isinstance(handle, str) or not re.fullmatch(
        r"[A-Za-z0-9][A-Za-z0-9_.-]*", handle
    ):
        raise ValueError("Invalid Nomad workload handle.")
    return f"job/{handle}"


def normalize_nomad_address(address: str) -> str:
    if not isinstance(address, str) or any(c.isspace() or ord(c) < 32 for c in address):
        raise ValueError(
            "Supply an explicit Nomad HTTP(S) address without credentials."
        )
    try:
        url = urlsplit(address)
        valid = (
            url.scheme in ("http", "https")
            and bool(url.hostname)
            and url.username is None
            and url.password is None
            and "?" not in address
            and "#" not in address
            and url.port != 0
        )
    except ValueError:
        # urllib's parser errors can include arbitrary configuration values.
        valid = False
    if not valid:
        raise ValueError(
            "Supply an explicit Nomad HTTP(S) address without credentials."
        )
    # Preserve hostname spelling, port and path; infer no cluster aliases.
    return address.rstrip("/")
