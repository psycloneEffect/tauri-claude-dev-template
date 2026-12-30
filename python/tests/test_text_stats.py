import pytest

from sidecar.text_stats import TextStats, analyze_text


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("", TextStats(characters=0, words=0, lines=0)),
        ("hello world", TextStats(characters=11, words=2, lines=1)),
        ("一行目\n二行目", TextStats(characters=7, words=2, lines=2)),
    ],
)
def test_counts_characters_words_and_lines(text: str, expected: TextStats) -> None:
    assert analyze_text(text) == expected
