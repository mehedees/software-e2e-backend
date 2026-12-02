"""Masking of sensitive values in log records (see `RedactionFilter`).

A key is sensitive when its normalized form (lower case, `-` as `_`) is in
`_SENSITIVE_NAMES` or contains one of `_SENSITIVE_PARTS`. The value of a
sensitive key is replaced with `REDACTED` wherever the key appears:

- an `extra=` field, or a key in a dict nested inside one;
- a `key=value` pair in a string, such as a query string
  (`token=abc&page=2` -> `token=[REDACTED]&page=2`) or the message.

Tracebacks are not redacted, so don't put secrets in exception messages.
Extend the two sets below when a new kind of secret shows up.
"""

import re
from collections.abc import Mapping
from typing import Any

REDACTED = "[REDACTED]"

# Sensitive when the key contains one of these (`access_token`, `db_password`).
_SENSITIVE_PARTS = frozenset(
    {
        "password",
        "passwd",
        "secret",
        "token",
        "api_key",
        "apikey",
        "authorization",
        "cookie",
        "credential",
        "private_key",
        "signature",
        "session",
    }
)
# Sensitive only as the whole key; as a part they match too much (`status_code`).
_SENSITIVE_NAMES = frozenset({"auth", "code", "key", "otp", "pin", "ssn", "sig"})

# `key=value` pairs, where the value runs to the next separator.
_PAIR = re.compile(r"(?P<key>[\w.\-\[\]]+)=(?P<value>[^&\s;,\"']*)")


def is_sensitive(key: str) -> bool:
    """Return whether a value stored under `key` must not be logged."""
    normalized = key.lower().replace("-", "_")
    return normalized in _SENSITIVE_NAMES or any(
        part in normalized for part in _SENSITIVE_PARTS
    )


def _redact_pair(match: re.Match[str]) -> str:
    key = match["key"]
    return f"{key}={REDACTED}" if is_sensitive(key) else match[0]


def redact_text(text: str) -> str:
    """Mask the value of every sensitive `key=value` pair in `text`."""
    return _PAIR.sub(_redact_pair, text) if "=" in text else text


def redact_value(value: Any) -> Any:
    """Return `value` with sensitive parts masked. Builds new containers and
    never changes the caller's objects."""
    if isinstance(value, str):
        return redact_text(value)
    if isinstance(value, Mapping):
        return {
            k: REDACTED if is_sensitive(str(k)) else redact_value(v)
            for k, v in value.items()
        }
    if isinstance(value, list | tuple | set | frozenset):
        return [redact_value(v) for v in value]
    return value
