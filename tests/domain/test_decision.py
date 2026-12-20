import pytest

from karakuri.domain.decision import (
    LENGTH_STEP,
    OUTLINE_STEP,
    Choice,
    Entry,
    Fact,
    Open,
    Status,
    UndecidedError,
    need,
    problems,
)

URL = "https://example.com/spec"


def _choice(value: float, **kw: object) -> Choice[float]:
    return Choice(value, Status.CONFIRMED, why="根拠", step=LENGTH_STEP, **kw)  # type: ignore[arg-type]


def test_未決の値は取り出せない() -> None:
    with pytest.raises(UndecidedError):
        need(Open("実測待ち"))


def test_決めた値と事実は取り出せる() -> None:
    assert need(_choice(1.2)) == 1.2
    assert need(Fact(312.6, URL)) == 312.6


def test_成り立つ値は問題なし() -> None:
    assert problems("x", _choice(12.3)) == []
    assert problems("x", Choice(80.5, Status.PROVISIONAL, why="根拠", step=OUTLINE_STEP)) == []
    assert problems("x", Fact(0.123, URL)) == []
    assert problems("x", Open("実測待ち")) == []


@pytest.mark.parametrize(
    "entry",
    [
        Fact(1.0, "Apple の仕様ページ"),
        Choice(1.0, Status.CONFIRMED, why=" "),
        Choice(1.0, Status.CONFIRMED, why="根拠", rejected={1.0: "割れた"}),
        Choice(1.23, Status.CONFIRMED, why="根拠", step=LENGTH_STEP),
        Choice("厚い", Status.CONFIRMED, why="根拠", step=LENGTH_STEP),
        Open(""),
    ],
)
def test_成り立たない値を止める(entry: Entry) -> None:
    assert problems("x", entry)
