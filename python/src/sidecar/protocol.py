"""Rust との通信（JSON の要求 1 件に応答 1 件）を扱う。

形は contracts/ の JSON で Rust・TypeScript と揃える。
"""

import json
from collections.abc import Callable, Mapping
from dataclasses import asdict

from sidecar.text_stats import analyze_text

type Payload = Mapping[str, object]
type Handler = Callable[[Payload], dict[str, object]]


class RequestError(Exception):
    """要求の内容に問題がある。code は Rust 側に渡す識別子。"""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def _handle_analyze_text(payload: Payload) -> dict[str, object]:
    text = payload.get("text")
    if not isinstance(text, str):
        raise RequestError("invalid_payload", "text must be a string")
    return asdict(analyze_text(text))


# コマンドを増やすときはここに登録する
HANDLERS: Mapping[str, Handler] = {
    "analyze_text": _handle_analyze_text,
}


def _dispatch(raw: bytes) -> dict[str, object]:
    try:
        request: object = json.loads(raw)
    except ValueError as err:
        raise RequestError("invalid_request", "request must be valid JSON") from err
    if not isinstance(request, dict):
        raise RequestError("invalid_request", "request must be an object")

    command = request.get("command")
    payload = request.get("payload")
    if not isinstance(command, str) or not isinstance(payload, dict):
        raise RequestError("invalid_request", "command and payload are required")

    handler = HANDLERS.get(command)
    if handler is None:
        raise RequestError("unknown_command", f"unknown command: {command}")
    return handler(payload)


def handle(raw: bytes) -> bytes:
    """要求の JSON を処理し、応答の JSON を返す。

    想定外の例外は捕まえない。プロセスが 0 以外で終了し、Rust 側が失敗として扱う。

    Args:
        raw: 要求の JSON（UTF-8）。

    Returns:
        応答の JSON。非 ASCII 文字はエスケープするため、OS の文字コードに影響されない。
    """
    response: dict[str, object]
    try:
        response = {"status": "ok", "data": _dispatch(raw)}
    except RequestError as err:
        response = {
            "status": "error",
            "error": {"code": err.code, "message": str(err)},
        }
    return json.dumps(response).encode("ascii")
