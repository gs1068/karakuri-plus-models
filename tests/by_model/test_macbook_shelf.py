import math

from shapely import Point, Polygon, box
from shapely.affinity import translate
from shapely.geometry.base import BaseGeometry

from catalog import macbook_pro_14
from karakuri.domain.checks.strength import solve
from karakuri.domain.make.given import settle
from models.macbook_shelf.parts import (
    SEAM,
    TOP,
    T,
    clasp_case,
    clasp_frame,
    clasp_length,
    clasp_outline,
    column_outline,
    cup_line,
    far_end_drift,
    floor_length,
    hinge_center,
    holding,
    lip_v,
    macbook_outline,
    outline,
    pins,
    quake_clasp_share,
    screen_back,
    screen_outline,
)
from models.macbook_shelf.spec import (
    CLASP_REACH,
    COLUMN_THICK,
    COLUMN_TILT,
    COLUMN_WIDTH,
    CRADLE_IN,
    HIDE_ABOVE,
    HINGE_R,
    LAP,
    LIFT,
    LIP_CLEAR,
    MAKE,
    PIN_D,
    PIN_FIT,
    QUAKE,
    QUAKE_STRESS,
    SPAN,
    STRENGTH_LIMITS,
    UNHOOK_LIFT,
)

SCREEN_MARGIN = 2.0
OVERLAP = 5.0
FIT = 0.3
"""mm。別々に刷る 2 つの部品のはめあいの余裕の下限（片側）。"""
LOOSE = 0.5
"""mm。横のガタの上限（片側）。"""
LINES = 4
"""ピンの直径に要るノズルの線の本数。"""


def _stand() -> BaseGeometry:
    return Polygon(column_outline()).union(Point(hinge_center()).buffer(HINGE_R.value, 64))


def _lip_yz() -> Polygon:
    """右の折り返しのうち柱の前を通る所を、横から見た形。"""
    f = clasp_frame()
    tilt = math.atan2(f.normal.y, f.normal.z)
    v_dir = (math.cos(tilt), -math.sin(tilt))
    w_dir = (math.sin(tilt), math.cos(tilt))

    def at(v: float, w: float) -> tuple[float, float]:
        return (
            f.origin.y + v * v_dir[0] + w * w_dir[0],
            f.origin.z + v * v_dir[1] + w * w_dir[1],
        )

    lo, hi, top = lip_v() - T / 2, lip_v() + T / 2, clasp_length()
    return Polygon([at(lo, 0.0), at(hi, 0.0), at(hi, top), at(lo, top)])


def test_掛けた形は柱と丸と画面に食い込まない() -> None:
    for shape in (Polygon(outline()), _lip_yz()):
        assert shape.intersection(_stand()).area < 0.01
        assert shape.intersection(Polygon(screen_outline())).area < 0.01


def _along_column(lift: float) -> tuple[float, float]:
    """柱に沿って上へ lift 滑らせたときの (y, z) の動き。"""
    tilt = math.radians(COLUMN_TILT.value)
    return (lift * math.sin(tilt), lift * math.cos(tilt))


def test_柱に沿って上へ滑らせても当たらない() -> None:
    dy, dz = _along_column(LIFT.value)
    for shape in (Polygon(outline()), _lip_yz()):
        assert translate(shape, dy, dz).distance(_stand()) >= LIP_CLEAR.value - 1e-6


def test_柱に沿って上へ滑らせても画面に当たらない() -> None:
    dy, _ = _along_column(LIFT.value)
    tip_y = max(y for y, z in outline() if z > TOP) + dy
    front = _lip_yz().bounds[2] + dy
    assert screen_back() - max(tip_y, front) >= FIT


def test_折り返しは柱の前に十分回り込む() -> None:
    assert CLASP_REACH.value >= OVERLAP + 2 * T


def test_フックの先と爪は画面の背面から余裕がある() -> None:
    tip_y = max(y for y, z in outline() if z > TOP)
    front = _lip_yz().bounds[2]
    assert screen_back() - max(tip_y, front) >= SCREEN_MARGIN


def test_正面から見えない() -> None:
    heights = [z for _, z in outline()]
    lowest = min(*heights, _lip_yz().bounds[1])
    _, back, _ = cup_line()
    assert lowest >= HIDE_ABOVE.value
    assert back[1] + T / 2 >= HIDE_ABOVE.value


def test_前後の揺れでも離れない() -> None:
    for ax in (QUAKE.value, -QUAKE.value, 0.0):
        assert holding(ax) is not None, f"{ax} g で外れる"


def test_揺れの一瞬の爪の応力は上限の内() -> None:
    quake = clasp_case(quake_clasp_share())
    assert solve(quake, STRENGTH_LIMITS).stress <= QUAKE_STRESS.value


def test_MacBook_の底は画面の陰() -> None:
    assert min(z for _, z in macbook_outline()) >= HIDE_ABOVE.value


def _unhook_lift() -> float:
    """持ち上げてから後ろへずらして外せる、いちばん浅い持ち上げ（mm）。"""
    part = Polygon(outline())
    stand = _stand()
    for k in range(0, 101):
        lift = k * 0.05
        raised = translate(part, 0.0, lift)
        if all(
            translate(raised, -j * 0.25, 0.0).intersection(stand).area < 1e-6 for j in range(81)
        ):
            return lift
    return float("inf")


def test_持ち上げずに後ろへずらしても外れない() -> None:
    assert _unhook_lift() >= UNHOOK_LIFT.value


def test_真ん中の端もねじれで外れない() -> None:
    assert far_end_drift() <= _unhook_lift() / 2


def test_折り返しは柱の縁にすき間少なくはまる() -> None:
    side = (SPAN.value - COLUMN_WIDTH.value) / 2
    assert FIT <= side <= LOOSE
    assert CLASP_REACH.value - 2 * side >= OVERLAP


def test_ピンは刷れる太さとすき間() -> None:
    assert PIN_D.value >= LINES * settle(MAKE.nozzle)
    assert PIN_FIT.value >= FIT


def _lap_top() -> tuple[BaseGeometry, BaseGeometry]:
    """重ねを上から見た形（x と底に沿う向き）。左のピンと、右の穴の周りの板。"""
    length = floor_length()
    peg = [Point(x, 0.0).buffer(PIN_D.value / 2, 64) for x in pins()]
    holes = [Point(x, 0.0).buffer(PIN_D.value / 2 + PIN_FIT.value, 64) for x in pins()]
    left = peg[0].union(peg[1])
    plate = box(-LAP.value / 2, -length / 2, LAP.value / 2, length / 2)
    right = plate.difference(holes[0]).difference(holes[1])
    return left, right


def test_ピンは穴にすき間をもって入る() -> None:
    left, right = _lap_top()
    assert left.intersection(right).area < 1e-9
    assert left.distance(right) >= PIN_FIT.value - 1e-3


def test_ピンがはまると左右に開かない() -> None:
    left, right = _lap_top()
    for dx in (PIN_FIT.value + 0.2, -(PIN_FIT.value + 0.2)):
        assert translate(right, dx, 0.0).intersection(left).area > 0.0


def test_右はピンの高さより持ち上げれば外せる() -> None:
    assert LIFT.value >= T / 2 - SEAM + 0.5


def test_爪は角張った柱の縁に当たらない() -> None:
    half = COLUMN_WIDTH.value / 2
    edge = Polygon(
        [
            (half - 30, 0.0),
            (half, 0.0),
            (half, COLUMN_THICK.value),
            (half - 30, COLUMN_THICK.value),
        ]
    )
    assert Polygon(clasp_outline(1)).intersection(edge).area < 1e-9


SNUG = 0.1
"""mm。溝の中で MacBook が前後に遊んでよい上限。"""


def test_溝は_MacBook_に遊ばずに入る() -> None:
    gap = CRADLE_IN.value - macbook_pro_14.XDR_THICKNESS_WITH_FEET.value
    assert 0.0 <= gap <= SNUG
