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
    url = urlsplit(address)
    if (
        url.scheme not in ("http", "https")
        or not url.hostname
        or url.username is not None
        or url.password is not None
        or "?" in address
        or "#" in address
        or url.port == 0
    ):
        raise ValueError(
            "Supply an explicit Nomad HTTP(S) address without credentials."
        )
    # Preserve hostname spelling, port and path; infer no cluster aliases.
    return address.rstrip("/")
