"""標準入力から要求を 1 行読み、標準出力に応答を 1 行書いて終了する。"""

import sys

from sidecar.protocol import handle


def main() -> int:
    """sidecar を実行する。

    Returns:
        終了コード。
    """
    # Windows の既定の文字コード（cp932 など）を避けるため、バイト列で読み書きする
    response = handle(sys.stdin.buffer.readline())
    sys.stdout.buffer.write(response + b"\n")
    sys.stdout.buffer.flush()
    return 0
