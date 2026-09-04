"""Tests for protocol helpers that do not require Home Assistant."""

import importlib.util
from pathlib import Path

MODULE_PATH = (
    Path(__file__).parents[1] / "custom_components" / "tmt_gate" / "protocol.py"
)
SPEC = importlib.util.spec_from_file_location("tmt_gate_protocol", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
protocol = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(protocol)

compute_key = protocol.compute_key
decode_text = protocol.decode_text
extract_challenge = protocol.extract_challenge
parse_rs_position = protocol.parse_rs_position
parse_tag_string = protocol.parse_tag_string


def test_decode_and_challenge() -> None:
    assert decode_text(b" M=0;C=abc123;X=1\x00 ") == "M=0;C=abc123;X=1\x00"
    assert extract_challenge("M=0;C=abc123;X=1") == "abc123"


def test_compute_key_is_stable() -> None:
    assert compute_key("WBT01-123456", "1234", "abc") == "gf6Qk5h17OMfbYBb"


def test_parse_rs_position() -> None:
    assert parse_rs_position("C=ACK RS:00,80,A2,00,40") == 0
    assert parse_rs_position("C=ACK RS:00,80,A2,02,40") == 0
    assert parse_rs_position("C=ACK RS:00,80,A2,05,40") == 0
    assert parse_rs_position("C=ACK RS:00,80,A2,06,40") == 3
    assert parse_rs_position("C=ACK RS:00,80,A2,DE,40") == 97
    assert parse_rs_position("C=ACK RS:00,80,A2,DF,40") == 100
    assert parse_rs_position("C=ACK RS:00,80,A2,E4,40") == 100
    assert parse_rs_position("invalid") is None


def test_parse_tag_string() -> None:
    assert parse_tag_string("I=Home;A=10.0.0.2;broken;F=1.2") == {
        "I": "Home",
        "A": "10.0.0.2",
        "F": "1.2",
    }
