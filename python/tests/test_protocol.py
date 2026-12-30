import json
from pathlib import Path

import pytest

from sidecar.protocol import handle

CONTRACTS = sorted((Path(__file__).parents[2] / "contracts").glob("*.json"))


@pytest.mark.parametrize("path", CONTRACTS, ids=lambda path: path.stem)
def test_response_matches_contract(path: Path) -> None:
    contract = json.loads(path.read_text(encoding="utf-8"))
    raw = json.dumps(contract["request"], ensure_ascii=False).encode()
    assert json.loads(handle(raw)) == contract["response"]


@pytest.mark.parametrize(
    ("raw", "code"),
    [
        (b"", "invalid_request"),
        (b"\xff", "invalid_request"),
        (b"[]", "invalid_request"),
        (b'{"command": "analyze_text"}', "invalid_request"),
        (b'{"command": "analyze_text", "payload": {"text": 1}}', "invalid_payload"),
    ],
)
def test_malformed_request_returns_error(raw: bytes, code: str) -> None:
    response = json.loads(handle(raw))
    assert response["status"] == "error"
    assert response["error"]["code"] == code
