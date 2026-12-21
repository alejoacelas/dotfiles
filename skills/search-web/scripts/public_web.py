"""Reject obvious private hosts and credentials before sending URLs to readers."""
import ipaddress
import re
import urllib.parse


def check_url(value):
    url = urllib.parse.urlsplit(value)
    host = (url.hostname or "").rstrip(".").encode("idna").decode().lower()
    if (url.scheme not in ("http", "https") or url.username is not None or not host
            or url.port not in (80, 443, None) or "\\" in value
            or any(ord(c) <= 32 for c in value)):
        raise ValueError("Expected a public HTTP(S) URL")
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        if ("." not in host or host.endswith((".internal", ".local", ".localhost", ".ts.net",
                                             ".onion", ".home.arpa", ".lan", ".corp", ".test"))
                or not re.fullmatch(r"[a-z0-9.-]+\.[a-z][a-z0-9-]+", host)):
            raise ValueError("Private or ambiguous hostname")
    else:
        if not address.is_global or address.is_multicast:
            raise ValueError("Non-public address")
    for part in (url.query, url.fragment):
        for name, _ in urllib.parse.parse_qsl(part, keep_blank_values=True):
            if re.search(r"token|auth|signature|credential|secret|passw|session|key|^sig$|^code$",
                         name, re.I):
                raise ValueError("Possible credential in URL")
