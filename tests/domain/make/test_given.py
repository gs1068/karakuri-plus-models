import pytest

from karakuri.domain.decision import Choice, Open, Status, UndecidedError
from karakuri.domain.make.fdm import Fdm, Material, Placed, Plate, Printer, Rules
from karakuri.domain.make.given import entries_in, settle


def test_生の値も値の型も取り出せる() -> None:
    assert settle(0.2) == 0.2
    layer: Choice[float] = Choice(0.2, Status.CONFIRMED, "理由")
    assert settle(layer) == 0.2


def test_未決は取り出せない() -> None:
    with pytest.raises(UndecidedError):
        settle(Open("未定"))


def test_入れ子の値の型を全部見つける() -> None:
    walls = Choice(3, Status.PROVISIONAL, "理由")
    fdm = Fdm(
        Printer.DUAL_NOZZLE,
        0.4,
        Material.ABS,
        Open("シート"),
        plates=(Plate("p", (Placed("a", (0, 0), rules=Rules(walls=walls)),)),),
    )
    found = dict(entries_in(fdm, "MAKE"))
    assert found == {"MAKE.sheet": Open("シート"), "MAKE.plates[0].parts[0].rules.walls": walls}
