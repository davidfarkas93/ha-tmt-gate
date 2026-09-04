"""Pure helpers for the TMT WBT01 Bluetooth protocol."""

from __future__ import annotations

import base64
import hashlib
import re


def decode_text(data: bytes | bytearray) -> str:
    """Decode a null-tolerant protocol payload."""
    return bytes(data).decode("utf-8", errors="ignore").strip()


def extract_challenge(value: str) -> str:
    """Extract the authentication challenge from B001."""
    match = re.search(r"(?:^|;)C=([^;]+)", value)
    if not match:
        raise ValueError("Authentication challenge is missing")
    return match.group(1)


def compute_key(device_name: str, pin: str, challenge: str) -> str:
    """Compute the protocol-defined challenge response."""
    name_part = (
        device_name[:10]
        if len(device_name) > 10 and "wbt" in device_name.lower()
        else device_name
    )
    raw = (name_part + pin + challenge).encode()
    # MD5 is mandated by the device protocol, not used for data protection.
    digest = hashlib.md5(raw, usedforsecurity=False).digest()
    return base64.b64encode(digest).decode("ascii")[:16]


def parse_rs_position(text: str) -> int | None:
    """Convert the observed RS position byte into a percentage."""
    if "ACK RS:" not in text:
        return None
    payload = text.split("ACK RS:", 1)[1].strip().splitlines()[0]
    parts = [part.strip() for part in payload.split(",")]
    if len(parts) < 4:
        return None
    try:
        raw_position = int(parts[3], 16)
    except ValueError:
        return None

    # The controller jitters by a few raw counts at both mechanical endpoints.
    # Treat that noise as the endpoint instead of exposing a false 1-2% opening.
    if raw_position <= 0x05:
        return 0
    if raw_position >= 0xDF:
        return 100

    return max(0, min(100, round(raw_position / 0xE4 * 100)))


def parse_tag_string(text: str) -> dict[str, str]:
    """Parse semicolon-separated key/value telemetry."""
    result: dict[str, str] = {}
    for part in text.split(";"):
        if "=" not in part:
            continue
        key, value = part.split("=", 1)
        result[key.strip()] = value.strip()
    return result
