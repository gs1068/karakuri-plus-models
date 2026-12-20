"""手元の工房の道具。全モデルで同じ。"""

from karakuri.domain.decision import Choice, Status
from karakuri.domain.make.fdm import Fdm, Material, Plate, Printer, Sheet

NOZZLE = Choice(
    0.4, Status.CONFIRMED, why="手元のプリンターの標準のノズル。凍結した標準の条件がこれ"
)
SHEET = Choice(Sheet.TEXTURED_PEI, Status.CONFIRMED, why="手元で使っている造形面")


def fdm(material: Choice[Material], plates: tuple[Plate, ...] = ()) -> Fdm:
    """手元のプリンターで刷る。"""
    return Fdm(
        printer=Printer.DUAL_NOZZLE,
        nozzle=NOZZLE,
        material=material,
        sheet=SHEET,
        plates=plates,
    )
