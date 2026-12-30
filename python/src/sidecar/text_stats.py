"""サンプルのドメインロジック。テンプレートから作成したら置き換える。"""

from dataclasses import dataclass


@dataclass(frozen=True)
class TextStats:
    """テキストの集計結果。"""

    characters: int
    words: int
    lines: int


def analyze_text(text: str) -> TextStats:
    """テキストの文字数・単語数・行数を数える。

    Args:
        text: 集計するテキスト。

    Returns:
        集計結果。文字数は改行を含むコードポイント数、単語は空白区切り。
    """
    return TextStats(
        characters=len(text),
        words=len(text.split()),
        lines=len(text.splitlines()),
    )
