from karakuri.app.registry import Found
from karakuri.app.values import line
from karakuri.domain.decision import Choice, Fact, Open, Status


def test_判断の強さと根拠が読める() -> None:
    c = Choice(
        3.0,
        Status.PROVISIONAL,
        why="たわみ 0.5 以下",
        sources=("計算",),
        caveat="ABS のクリープ",
    )
    assert line(Found("models.x.spec", "WALL", c)) == (
        "【暫定】models.x.spec.WALL = 3.0  たわみ 0.5 以下  計算  弱み: ABS のクリープ"
    )


def test_公式値は出典を添える() -> None:
    f = Fact(15.5, "https://example.com", note="M4")
    assert (
        line(Found("catalog.mbp", "T", f))
        == "【公式】catalog.mbp.T = 15.5（M4）  https://example.com"
    )


def test_未決は理由を添える() -> None:
    assert line(Found("m", "X", Open("実測待ち"))) == "【TBD】m.X  実測待ち"
