"""ディスプレイ裏の MacBook 棚の部品。

横から見た断面は厚みの揃った 1 本の線。ヒンジの丸に掛けるフックから柱の裏に沿って板が下り、
下の端から後ろへ溝が出る。溝は垂直で、前の面は三角を埋めて後ろの板と平行にする。
左右対称の 2 つ割りで、外の端は角張った柱の縁を包む爪にする。真ん中は溝の底を上下半分ずつ重ね、
左のピンを右の穴にはめる。掛けるときは左右を横から滑り込ませ、右は柱に沿って上下に滑らせてピンに下ろす。

座標は x が横（後ろから見て右が +）、y が前（画面の側）、z が上（机から）。左右は後ろから見た向き。
"""

import math
from itertools import combinations
from typing import Final

import shapely
from shapely import LineString
from shapely.geometry.polygon import orient

from catalog import macbook_pro_14, studio_display
from karakuri.domain.checks import fem
from karakuri.domain.checks.beam import Force, Path, Support, sizes
from karakuri.domain.checks.strength import GRAVITY, Hold
from karakuri.domain.decision import need
from karakuri.domain.figure import Figure, Label, Shape, Sight, Tone
from karakuri.domain.solid.outline import bend, ring, thicken
from karakuri.domain.solid.recipe import Datum, Pad, Pocket, Recipe, Side
from karakuri.domain.solid.scene import Allowed, Extrusion, Look, Placed, Scene
from karakuri.domain.solid.sketch import Circle, Polygon, Sketch
from karakuri.domain.solid.space import YZ, Frame, Vec3, X, Y

from .spec import (
    BEND_R,
    CLASP_REACH,
    CLASP_TOP,
    CLEAR,
    COLUMN_THICK,
    COLUMN_TILT,
    COLUMN_TOP,
    COLUMN_WIDTH,
    CRADLE_IN,
    CRADLE_WALL,
    FLOOR_Z,
    HINGE_R,
    HOOK_PAST,
    LAP,
    LEAN,
    LIP_CLEAR,
    PIN_D,
    PIN_FIT,
    PIN_PITCH,
    QUAKE,
    SPAN,
    STRENGTH_LIMITS,
    TOP_GAP,
    WALL,
)

TILT: Final = math.radians(need(COLUMN_TILT))
TOP: Final = need(COLUMN_TOP)
T: Final = need(WALL)
HALF: Final = need(SPAN) / 2
"""折り返しの内側の x（右。左はこの逆）。"""
OUTER: Final = HALF + T
"""押し出しの外の端の面。折り返しの外の面もここにそろえ、段を作らない。"""
ARC_STEP: Final = 5.0
"""°。フックの円弧を刻む角度の上限。中心の半径 11 で弦の内へのずれは 0.05 以下。"""
ROUND: Final = 1.5
"""mm。溝の前の三角を埋めた所の出っ張った角の丸め。"""
INSET: Final = 0.1
"""mm。重ねの舌の押し出しを、底のまっすぐな所の両端から寄せる量。曲げの面と重なると足し算が崩れる。"""
SEAM: Final = 0.3
"""mm。左右の真ん中の端どうし、重ねた上下の半分どうしのすき間。"""
POISSON: Final = 0.35
"""ABS のポアソン比。資料の無い一般的な値（推測）。"""
ON_LINE: Final = 1e-6
"""mm。直線の上にあるとみなす隔たり。"""

type YZPoint = tuple[float, float]


# ── 柱と丸と画面 ────────────────────────────────────────────────────────────


def column_back(z: float) -> float:
    """高さ z での柱の裏の面の y。"""
    return -(TOP - z) * math.tan(TILT)


def hinge_center() -> YZPoint:
    """柱の上の端の丸の中心。丸は柱の裏の面に接し、頂上の高さが COLUMN_TOP。"""
    r = need(HINGE_R)
    z = TOP - r
    return (column_back(z) + r / math.cos(TILT), z)


def screen_back() -> float:
    """画面の背面の y（傾き 0°）。丸の前からすき間だけ前。"""
    return hinge_center()[0] + need(HINGE_R) + need(TOP_GAP)


def column_outline() -> tuple[YZPoint, ...]:
    """柱を横から見た形（机から丸の中心の高さまで）。"""
    top = hinge_center()[1]
    thick = need(COLUMN_THICK)
    return (
        (column_back(0.0), 0.0),
        (column_back(top), top),
        (column_back(top) + thick, top),
        (column_back(0.0) + thick, 0.0),
    )


def screen_outline() -> tuple[YZPoint, ...]:
    """画面を横から見た形（傾き 0°）。下の縁は全高から VESA 版の高さを引いた所。"""
    s = screen_back()
    low = studio_display.HEIGHT.value - studio_display.PANEL_HEIGHT.value
    high = studio_display.HEIGHT.value
    depth = studio_display.PANEL_DEPTH.value
    return ((s, low), (s + depth, low), (s + depth, high), (s, high))


def toward_column() -> YZPoint:
    """柱の面に直交し、前へ向く向き。"""
    return (math.cos(TILT), -math.sin(TILT))


# ── 断面 ────────────────────────────────────────────────────────────────────


def _on_circle(r: float, deg: float) -> YZPoint:
    c = hinge_center()
    return (c[0] + r * math.cos(math.radians(deg)), c[1] + r * math.sin(math.radians(deg)))


def _hook_radius() -> float:
    return need(HINGE_R) + need(CLEAR) + T / 2


def plate_line(z: float) -> YZPoint:
    """高さ z での板の中心線の点（柱の裏の面と平行）。"""
    return (column_back(z) - (need(CLEAR) + T / 2) / math.cos(TILT), z)


def crest() -> YZPoint:
    """フックの中心線の頂上。"""
    return _on_circle(_hook_radius(), 90.0)


def main_line() -> tuple[YZPoint, ...]:
    """フックの前の端 → 頂上 → 柱に沿う板 → 溝の根元。"""
    start = 90.0 - need(HOOK_PAST)
    end = 180.0 - math.degrees(TILT)
    steps = math.ceil((end - start) / ARC_STEP)
    angles = [start + (end - start) * i / steps for i in range(steps + 1)]
    hook = tuple(_on_circle(_hook_radius(), t) for t in angles)
    return (*hook, plate_line(need(FLOOR_Z) - T / 2))


def _cup_axes() -> tuple[YZPoint, YZPoint]:
    """溝の向き。底に沿って前へ（along）と、後ろの板に沿って上へ（up）。"""
    lean = math.radians(need(LEAN))
    return (math.cos(lean), math.sin(lean)), (-math.sin(lean), math.cos(lean))


def cup_line() -> tuple[YZPoint, ...]:
    """溝の中心線。根元 → 底の後ろの角 → 後ろの板の上の端。"""
    along, up = _cup_axes()
    root = main_line()[-1]
    run = T + need(CRADLE_IN)
    back = (root[0] - run * along[0], root[1] - run * along[1])
    tall = need(CRADLE_WALL)
    rim = (back[0] + tall * up[0], back[1] + tall * up[1])
    return (root, back, rim)


def section_line() -> tuple[YZPoint, ...]:
    """断面の中心線。フックの円弧に、板 → 溝の底 → 後ろの板を同じ半径で曲げてつなぐ。"""
    hook = main_line()[:-1]
    rest = bend((hook[-1], *cup_line()), need(BEND_R))
    return (*hook[:-1], *rest)


def wedge() -> shapely.Polygon:
    """溝の前の板と、後ろの板に平行な溝の前の面の間の三角。

    埋めると溝の前後の面が平行になり、MacBook が前後に振られない。上の端は後ろの板の上の端とそろえる。
    """
    _, back, _ = cup_line()
    along, up = _cup_axes()

    def at(a: float, u: float) -> YZPoint:
        return (back[0] + a * along[0] + u * up[0], back[1] + a * along[1] + u * up[1])

    front, far = T / 2 + need(CRADLE_IN), T + need(CRADLE_IN) + 40.0
    low, high = T / 2 - 1.0, need(CRADLE_WALL)
    slab = shapely.Polygon([at(front, low), at(far, low), at(far, high), at(front, high)])
    lo, hi = plate_line(back[1] - 20.0), plate_line(back[1] + high + 20.0)
    behind = shapely.Polygon([lo, hi, (hi[0] - 100.0, hi[1]), (lo[0] - 100.0, lo[1])])
    cut = slab.intersection(behind)
    if not isinstance(cut, shapely.Polygon):
        msg = "溝の前の三角が 1 つの形にならない"
        raise TypeError(msg)
    return cut


def outline() -> tuple[YZPoint, ...]:
    """断面の輪郭。1 本の線に厚みを付け、溝の前の三角を埋めて角を丸める。"""
    fill = wedge().buffer(-ROUND, quad_segs=8).buffer(ROUND, quad_segs=8)
    body = thicken([section_line()], T, 0.5).union(fill)
    return ring(orient(body.buffer(0.5, quad_segs=8).buffer(-0.5, quad_segs=8)))


# ── 折り返しと継ぎ目 ───────────────────────────────────────────────────────


def clasp_low() -> float:
    """折り返しの下の端の高さ（溝の底の中心線）。"""
    return need(FLOOR_Z) - T / 2


def clasp_frame() -> Frame:
    """折り返しを描く面。柱に直交し、原点は下の端の高さの柱の裏の面の上。"""
    z = clasp_low()
    return Frame(Vec3(0.0, column_back(z), z), X, Vec3(0.0, math.sin(TILT), math.cos(TILT)))


def clasp_length() -> float:
    """折り返しの柱に沿う長さ。"""
    return (need(CLASP_TOP) - clasp_low()) / math.cos(TILT)


def lip_v() -> float:
    """柱の裏の面から、折り返しの柱の前を通る所の中心まで（柱に直交して）。"""
    return need(COLUMN_THICK) + need(LIP_CLEAR) + T / 2


def clasp_outline(side: int = 1) -> tuple[tuple[float, float], ...]:
    """折り返しの断面（u = x、v = 柱の裏の面から前へ）。side は右が +1、左が −1。

    外の端の面から前へ立つ壁と、柱の前へ回る所の L 字。角張った柱の縁に合わせ、内も外も角は直角。
    壁の後ろは板の裏の面に、外の面は端の面にそろえる。
    """
    back = -(need(CLEAR) + T)
    front, inner = lip_v() + T / 2, lip_v() - T / 2
    tip = HALF - need(CLASP_REACH)
    corners = (
        (HALF, back),
        (OUTER, back),
        (OUTER, front),
        (tip, front),
        (tip, inner),
        (HALF, inner),
    )
    return tuple((side * u, v) for u, v in corners)


def half_width() -> float:
    """左右の半分の押し出しの長さ（外の端の面から真ん中の端まで）。"""
    return OUTER - SEAM / 2


def floor_straight() -> tuple[YZPoint, YZPoint]:
    """溝の底の中心線のうち、曲げを除いたまっすぐな所（根元の側 → 後ろの板の側）。"""
    line = section_line()
    root, back, _ = cup_line()
    run = math.dist(root, back)
    f = ((back[0] - root[0]) / run, (back[1] - root[1]) / run)
    on_floor = [
        p for p in line if abs((p[0] - root[0]) * f[1] - (p[1] - root[1]) * f[0]) < ON_LINE
    ]
    ts = sorted((p[0] - root[0]) * f[0] + (p[1] - root[1]) * f[1] for p in on_floor)
    near = [t for t in ts if 0 < t < run]
    lo, hi = min(near), max(near)
    return (
        (root[0] + f[0] * lo, root[1] + f[1] * lo),
        (root[0] + f[0] * hi, root[1] + f[1] * hi),
    )


def _floor_back() -> YZPoint:
    """溝の底のまっすぐな所に沿って後ろへ向く単位の向き。"""
    a, b = floor_straight()
    n = math.dist(a, b)
    return ((b[0] - a[0]) / n, (b[1] - a[1]) / n)


def floor_frame() -> Frame:
    """継ぎ目の重ねを描く面。溝の底に直交し（法線は底に沿って後ろへ）、原点はまっすぐな所の始まり。"""
    a, _ = floor_straight()
    f = _floor_back()
    return Frame(Vec3(0.0, a[0], a[1]), X, Vec3(0.0, f[0], f[1]))


def pin_frame() -> Frame:
    """ピンを描く面。溝の底の中心線の高さで底に沿い、法線は底に直交して上へ。原点はまっすぐな所の真ん中。"""
    a, b = floor_straight()
    f = _floor_back()
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    return Frame(Vec3(0.0, mid[0], mid[1]), X, Vec3(0.0, f[1], -f[0]))


def floor_length() -> float:
    """溝の底のまっすぐな所の長さ。"""
    return math.dist(*floor_straight())


def pins() -> tuple[float, float]:
    """2 本のピンの x。"""
    half = need(PIN_PITCH) / 2
    return (-half, half)


def half_recipe(side: int) -> Recipe:
    """左（side = −1）か右（+1）の半分。左は重ねの下半分にピンを立て、右は上半分に穴を開ける。"""
    name = "右" if side > 0 else "左"
    end = side * SEAM / 2
    lo, hi = sorted((end, side * OUTER))
    lap = need(LAP) / 2
    joint: Pad | Pocket
    if side < 0:
        cut = ((-lap, 0.0), (end, 0.0), (end, T), (-lap, T))
        tongue = ((end, -T / 2), (lap - SEAM, -T / 2), (lap - SEAM, 0.0), (end, 0.0))
        pegs = tuple(Circle((x, 0.0), need(PIN_D)) for x in pins())
        joint = Pad("ピン", Sketch("ピンの面", pegs), T / 2 - SEAM)
    else:
        cut = ((end, -T), (lap, -T), (lap, SEAM), (end, SEAM))
        tongue = ((-lap + SEAM, SEAM), (end, SEAM), (end, T / 2), (-lap + SEAM, T / 2))
        holes = tuple(Circle((x, 0.0), need(PIN_D) + 2 * need(PIN_FIT)) for x in pins())
        joint = Pocket("穴", Sketch("ピンの面", holes), T, Side.FRONT)
    return Recipe(
        f"shelf_{'right' if side > 0 else 'left'}",
        (),
        (
            Pad("断面", Sketch(YZ, (Polygon(outline()),), offset=lo), hi - lo),
            Datum("重ねの面", floor_frame()),
            Pocket(
                "重ねの削り", Sketch("重ねの面", (Polygon(cut),)), floor_length(), Side.FRONT
            ),
            Pad(
                "重ねの舌",
                Sketch("重ねの面", (Polygon(tongue),), offset=2 * INSET),
                floor_length() - 4 * INSET,
            ),
            Datum("ピンの面", pin_frame()),
            joint,
            Datum("折り返しの面", clasp_frame()),
            Pad(
                f"{name}の折り返し",
                Sketch("折り返しの面", (Polygon(clasp_outline(side)),)),
                clasp_length(),
            ),
        ),
    )


LEFT: Final = half_recipe(-1)
RIGHT: Final = half_recipe(1)

PARTS: tuple[Recipe, ...] = (LEFT, RIGHT)


# ── 釣り合い ────────────────────────────────────────────────────────────────


def _macbook_corner() -> YZPoint:
    """溝の底と後ろの板の内の角。MacBook の底の後ろの角がここに来る。"""
    _, back, _ = cup_line()
    along, up = _cup_axes()
    return (back[0] + T / 2 * (along[0] + up[0]), back[1] + T / 2 * (along[1] + up[1]))


def macbook_center() -> YZPoint:
    """溝に立てた MacBook の重心。"""
    along, up = _cup_axes()
    corner = _macbook_corner()
    half = macbook_pro_14.THICKNESS.value / 2
    half_tall = macbook_pro_14.DEPTH.value / 2
    return (
        corner[0] + half * along[0] + half_tall * up[0],
        corner[1] + half * along[1] + half_tall * up[1],
    )


def macbook_outline() -> tuple[YZPoint, ...]:
    """溝に立てた MacBook を横から見た形。"""
    along, up = _cup_axes()
    corner = _macbook_corner()
    thick = macbook_pro_14.XDR_THICKNESS_WITH_FEET.value
    tall = macbook_pro_14.DEPTH.value
    a = corner
    b = (a[0] + thick * along[0], a[1] + thick * along[1])
    c = (b[0] + tall * up[0], b[1] + tall * up[1])
    d = (a[0] + tall * up[0], a[1] + tall * up[1])
    return (a, b, c, d)


def clasp_point() -> YZPoint:
    """折り返しが柱の前の面に当たる所（上の端）を、断面の板の上に写した点。"""
    return plate_line(need(CLASP_TOP))


def bear() -> YZPoint:
    """板の下の端。柱の裏を押す。"""
    return main_line()[-1]


def supports() -> tuple[Support, Support, Support]:
    """丸の頂上で上向き・爪で前向き・板の下の端で後ろ向き。"""
    f = toward_column()
    return (
        Support(crest(), (0.0, 1.0)),
        Support(clasp_point(), f),
        Support(bear(), (-f[0], -f[1])),
    )


def top_bear() -> YZPoint:
    """フックが板につながる所。前へ振られたとき柱の裏を押す。"""
    return main_line()[-2]


def holding(ax: float, az: float = 1.0) -> tuple[float, float, float] | None:
    """揺れ（前へ ax g、下へ az g）でも離れない受けの組の力。どの組でも離れるなら None。

    受けの候補は、丸の頂上（上向き）・板の上の方と下の端（柱の裏が後ろへ押す）・爪（前へ押す）。
    そのうち 3 つで、どれも押す向きに釣り合えば掛かっていられる。
    """
    f = toward_column()
    back = (-f[0], -f[1])
    load = macbook_center()
    candidates = (
        Support(crest(), (0.0, 1.0)),
        Support(top_bear(), back),
        Support(bear(), back),
        Support(clasp_point(), f),
    )
    path = Path((crest(), top_bear(), clasp_point(), bear(), load))
    for trio in combinations(candidates, 3):
        try:
            found = sizes(path, trio, Force(load, (ax, -az)))
        except ValueError:
            continue
        if min(found) >= 0:
            return found
    return None


def reactions(ax: float, az: float = 1.0) -> tuple[float, float, float]:
    """揺れ（前へ ax g、下へ az g）のときの 3 つの受けの力。重さ 1 あたり。負なら離れる。"""
    load = macbook_center()
    path = Path((crest(), clasp_point(), bear(), load))
    return sizes(path, supports(), Force(load, (ax, -az)))


# ── 強度（梁の式）と FEM ─────────────────────────────────────────────────────


def _floor_under_macbook() -> YZPoint:
    root, back, _ = cup_line()
    x = macbook_center()[0]
    k = (x - back[0]) / (root[0] - back[0])
    return (x, back[1] + k * (root[1] - back[1]))


def cup_case() -> Hold:
    """溝を板から出た片持ちとして見る。根元は板に固い。"""
    root, back, rim = cup_line()
    above = plate_line(need(FLOOR_Z) + 10.0)
    on_floor = _floor_under_macbook()
    sup = (
        Support(root, (0.0, 1.0)),
        Support(root, (-1.0, 0.0)),
        Support(above, (1.0, 0.0)),
    )
    return Hold(
        Path((above, root, on_floor, back, rim)), sup, on_floor, half_width(), T, name="溝"
    )


def clasp_case(share: float | None = None) -> Hold:
    """爪を上から見た片持ち。柱の縁で押され、横の壁の付け根で受ける。

    `share` を省くと、止まっているときの爪の力（重さ 1 あたり）。
    """
    reach = need(CLASP_REACH)
    tip = (HALF - reach / 2, 0.0)
    corner = (HALF + T / 2, 0.0)
    wall = (HALF + T / 2, 10.0)
    sup = (
        Support(corner, (0.0, 1.0)),
        Support(corner, (-1.0, 0.0)),
        Support(wall, (1.0, 0.0)),
    )
    path = Path((tip, corner, wall))
    load = reactions(0.0)[1] / 2 if share is None else share
    return Hold(path, sup, tip, clasp_length(), T, share=load, name="折り返し")


def quake_clasp_share() -> float:
    """後ろへ QUAKE で振られたときの、片方の折り返しの力。重さ 1 あたり。"""
    found = holding(-need(QUAKE))
    if found is None:
        msg = "揺れで外れる"
        raise ValueError(msg)
    return max(found) / 2


def far_end_drift() -> float:
    """真ん中の端が、ねじれでフックの所を後ろへ動く量（mm）。開いた断面・クリープ込み。

    左右の半分は、それぞれ外の端の折り返しだけで後ろへ倒れる力を受ける。重さは底に一様に掛かるとみて、
    半分の長さ L に一様なねじりモーメントが掛かった片持ちの、先のねじれ角 q L² / (2 G J)。
    """
    j = LineString(section_line()).length * T**3 / 3
    g = need(STRENGTH_LIMITS.creep_modulus) / (2 * (1 + POISSON))
    weight = need(STRENGTH_LIMITS.mass) * GRAVITY
    torque = reactions(0.0)[1] * weight * (clasp_point()[1] - bear()[1])
    length = half_width()
    per_length = torque / (2 * length)
    twist = per_length * length**2 / (2 * g * j)
    return twist * (crest()[1] - bear()[1])


STRENGTH = (cup_case(), clasp_case())


def section_plane() -> fem.Plane:
    """断面の平面応力。丸の頂上・爪の高さ・板の下の端で受け、溝の底に重さを掛ける。"""
    c = hinge_center()
    touch = (c[0], c[1] + need(HINGE_R) + need(CLEAR))
    f = toward_column()
    low = bear()
    inner_low = (low[0] + T / 2 * f[0], low[1] + T / 2 * f[1])
    weight = need(STRENGTH_LIMITS.mass) * GRAVITY * need(STRENGTH_LIMITS.factor)
    return fem.Plane(
        name="断面",
        outline=outline(),
        width=half_width(),
        holds=(
            fem.Hold(touch, (0.0, 1.0), 1.0),
            fem.Hold(clasp_point(), f, 2.0),
            fem.Hold(inner_low, (-f[0], -f[1]), 1.0),
        ),
        loads=(fem.Load(_floor_under_macbook(), (0.0, -weight), 3.0),),
        modulus=need(STRENGTH_LIMITS.creep_modulus),
        poisson=POISSON,
        mesh=0.5,
        aside=2 * T,
    )


FEM = (section_plane(),)


# ── 組み上がり ──────────────────────────────────────────────────────────────


def _slab(label: str, outline_yz: tuple[YZPoint, ...], lo: float, hi: float) -> Extrusion:
    return Extrusion(label, Frame(Vec3(lo, 0.0, 0.0), Y, X), outline_yz, hi - lo)


def _scene() -> Scene:
    c = hinge_center()
    r = need(HINGE_R)
    disc = tuple(
        (c[0] + r * math.cos(2 * math.pi * k / 48), c[1] + r * math.sin(2 * math.pi * k / 48))
        for k in range(48)
    )
    mac_half = macbook_pro_14.WIDTH.value / 2
    screen_half = studio_display.WIDTH.value / 2
    width = need(COLUMN_WIDTH)
    return Scene(
        "macbook_shelf_assembly",
        (
            Placed("左の棚", "shelf_left"),
            Placed("右の棚", "shelf_right"),
            _slab("柱", column_outline(), -width / 2, width / 2),
            _slab("ヒンジの丸", disc, -width / 2, width / 2),
            _slab("画面", screen_outline(), -screen_half, screen_half),
            _slab("MacBook", macbook_outline(), -mac_half, mac_half),
        ),
        looks=(
            Look("左の棚", (0.15, 0.65, 0.35)),
            Look("右の棚", (0.2, 0.45, 0.85)),
            Look("柱", (0.78, 0.78, 0.8)),
            Look("ヒンジの丸", (0.6, 0.6, 0.62)),
            Look("画面", (0.9, 0.9, 0.92), 70),
            Look("MacBook", (0.3, 0.3, 0.33), 40),
        ),
        allowed=(
            Allowed("柱", "ヒンジの丸", 5000.0, "柱の上の端はヒンジの丸と 1 つの物"),
            Allowed("左の棚", "MacBook", 150.0, "MacBook の角と溝の内の丸め。実物の角は丸い"),
            Allowed("右の棚", "MacBook", 150.0, "MacBook の角と溝の内の丸め。実物の角は丸い"),
        ),
    )


SCENE: Final = _scene()


# ── 使い方の図 ──────────────────────────────────────────────────────────────


def _usage() -> Figure:
    c = hinge_center()
    r = need(HINGE_R)
    ring_points = tuple(
        (c[0] + r * math.cos(2 * math.pi * k / 64), c[1] + r * math.sin(2 * math.pi * k / 64))
        for k in range(64)
    )
    screen = screen_outline()
    face = screen[1][0]
    high = screen[2][1]
    mac = macbook_outline()
    mac_top = ((mac[2][0] + mac[3][0]) / 2, (mac[2][1] + mac[3][1]) / 2)
    _, cup_back, _ = cup_line()
    left, right = -380.0, 210.0
    return Figure(
        caption="横から見たところ（左が壁の側）",
        shapes=(
            Shape(((left, -30.0), (right, -30.0), (right, 0.0), (left, 0.0)), Tone.GROUND),
            Shape(column_outline(), Tone.STAND),
            Shape(ring_points, Tone.HINGE),
            Shape(screen, Tone.SCREEN),
            Shape(mac, Tone.DEVICE),
            Shape(outline(), Tone.PART),
        ),
        labels=(
            Label("Studio Display", (screen[0][0] + 15, 330.0), (screen[0][0] + 60, 370.0)),
            Label(
                "スタンドの柱\n（傾き調整・高さ調整なし）",
                (column_back(60.0) + 3, 60.0),
                (-260.0, 40.0),
            ),
            Label(
                "ヒンジの丸に掛ける",
                (c[0] - 3, c[1] + r + 4),
                (8.0, 445.0),
                "right",
                (0.97, 0.0),
            ),
            Label("閉じた MacBook Pro 14", (mac_top[0], mac_top[1] - 40), (-330.0, 330.0)),
            Label("この棚（ABS・2 つ割り）", (cup_back[0], cup_back[1] - 3), (-330.0, 110.0)),
        ),
        sight=Sight(
            tuple(((face + 135, z), (face + 2, z)) for z in (135.0, 165.0, 195.0)),
            "正面から見ても\n棚も MacBook も見えない",
            (face + 75, 85.0),
        ),
        bounds=(left, right, -30.0, max(high, mac_top[1]) - 8),
    )


USAGE: Final = _usage()
