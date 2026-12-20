"""確かめ用の小さな部品（箱に穴・角の丸め・穴の面取り）と、わざと壊した手順。"""

import math
from dataclasses import replace
from typing import Final

from karakuri.domain.solid.dim import Param
from karakuri.domain.solid.edges import AllOf, Along, At, Axis, MadeBy, Not, Rim
from karakuri.domain.solid.recipe import (
    Chamfer,
    Datum,
    Fillet,
    Groove,
    Pad,
    Pocket,
    Recipe,
    Revolution,
    Side,
    Turn,
)
from karakuri.domain.solid.scene import Allowed, Block, Extrusion, Placed, Rotation, Scene
from karakuri.domain.solid.sketch import (
    H_AXIS,
    ORIGIN,
    V_AXIS,
    Arc,
    Circle,
    Constraint,
    Drawing,
    Line,
    Polygon,
    Pos,
    Rect,
    Ref,
    Rule,
    Sketch,
)
from karakuri.domain.solid.space import XY, XZ, YZ, Frame, Vec3, X, Y, Z

W: Final = Param("width", 40.0, "幅")
D: Final = Param("depth", 30.0, "奥行き")
H: Final = Param("height", 10.0, "高さ")
HOLE: Final = Param("hole_d", 10.0, "穴の径")
R: Final = 2.0
C: Final = 0.5

BOX: Final = Pad("箱", Sketch(XY, (Rect((0.0, 0.0), (W.dim, D.dim), tag="box"),)), H.dim)
HOLE_CUT: Final = Pocket(
    "穴", Sketch(XY, (Circle((W.dim / 2, D.dim / 2), HOLE.dim),), offset=H.dim), None
)
CORNERS: Final = Fillet("角", AllOf((Along(Z), Not(MadeBy("穴")))), R, count=4)
RIM: Final = Chamfer("穴の縁", AllOf((MadeBy("穴"), At(Axis.Z, H.value))), C, count=1)

PROBE: Final = Recipe("probe", (W, D, H, HOLE), (BOX, HOLE_CUT, CORNERS, RIM))


def expected_volume() -> float:
    """式で出した体積。"""
    w, d, h, hole = W.value, D.value, H.value, HOLE.value
    corners = 4 * R * R * (1 - math.pi / 4) * h
    ring = 0.5 * C * C * 2 * math.pi * (hole / 2 + C / 3)
    return w * d * h - math.pi * (hole / 2) ** 2 * h - corners - ring


SCENE: Final = Scene(
    "probe_scene",
    (
        Placed("下", "probe"),
        Placed("上", "probe", Vec3(0.0, 0.0, H.value)),
        Placed("横", "probe", Vec3(100.0, 0.0, 0.0), Rotation(Z, 90.0)),
        Block("台", Vec3(-10.0, -10.0, -5.0), Vec3(150.0, 60.0, 0.0)),
        Extrusion(
            "壁",
            Frame(Vec3(0.0, 40.0, 0.0), X, Y),
            ((-10.0, 0.0), (50.0, 0.0), (50.0, -20.0), (-10.0, -20.0)),
            5.0,
        ),
    ),
)

CLASH: Final = Scene(
    "probe_clash",
    (
        Placed("部品", "probe"),
        Block("外の物", Vec3(-5.0, -5.0, 8.0), Vec3(5.0, 5.0, 20.0)),
        Block("許す物", Vec3(30.0, 20.0, 9.0), Vec3(50.0, 40.0, 20.0)),
    ),
    allowed=(Allowed("部品", "許す物", 100.0, "確かめ"),),
)

BROKEN: Final = {
    "count": replace(PROBE, features=(BOX, HOLE_CUT, replace(CORNERS, count=3))),
    "none": replace(PROBE, features=(BOX, replace(CORNERS, edges=At(Axis.Z, 99.0), count=1))),
    "too_big": replace(PROBE, features=(BOX, HOLE_CUT, replace(CORNERS, radius=20.0))),
    "miss": replace(
        PROBE,
        features=(
            BOX,
            replace(HOLE_CUT, sketch=Sketch(XY, (Circle((100.0, 100.0), 5.0),), offset=H.dim)),
        ),
    ),
}
"""止まるべき手順。キーは確かめの名前。"""

TOP: Final = Recipe("probe_top", (W, D, H), (BOX, Fillet("上の縁", Rim(Z), 1.0, count=4)))
"""上を向くいちばん外の面の縁だけを丸める。"""


RADIUS: Final = Param("radius", 5.0, "円柱の半径")
TALL: Final = Param("tall", 8.0, "円柱の高さ")


PROFILE: Final = Drawing(
    (
        Line((0.0, 0.0), (5.0, 0.0)),
        Line((5.0, 0.0), (5.0, 8.0)),
        Line((5.0, 8.0), (0.0, 8.0)),
        Line((0.0, 8.0), (0.0, 0.0)),
    ),
    (
        *(
            Constraint(Rule.COINCIDENT, (Ref(i, Pos.END), Ref((i + 1) % 4, Pos.START)))
            for i in range(4)
        ),
        Constraint(Rule.HORIZONTAL, (Ref(0),)),
        Constraint(Rule.HORIZONTAL, (Ref(2),)),
        Constraint(Rule.VERTICAL, (Ref(1),)),
        Constraint(Rule.VERTICAL, (Ref(3),)),
        Constraint(Rule.COINCIDENT, (Ref(0, Pos.START), ORIGIN)),
        Constraint(Rule.DISTANCE_U, (Ref(0, Pos.START), Ref(0, Pos.END)), RADIUS.dim),
        Constraint(Rule.DISTANCE_V, (Ref(1, Pos.START), Ref(1, Pos.END)), TALL.dim),
    ),
)

TURNED: Final = Recipe(
    "probe_turned",
    (RADIUS, TALL),
    (
        Revolution("円柱", Sketch(XZ, (PROFILE,)), Turn.V),
        Datum("天面", Frame(Vec3(0.0, 0.0, TALL.value), X, Z)),
        Pocket("角穴", Sketch("天面", (Rect((-1.0, -1.0), (1.0, 1.0)),)), 3.0),
        Groove(
            "溝",
            Sketch(
                XZ,
                (
                    Polygon(
                        (
                            (RADIUS.dim - 1, 0.0),
                            (RADIUS.dim, 0.0),
                            (RADIUS.dim, 1.0),
                            (RADIUS.dim - 1, 1.0),
                        )
                    ),
                ),
            ),
            Turn.V,
        ),
    ),
)
"""線と拘束の形を回し、データム面から削り、溝を回して削る。"""


def turned_volume() -> float:
    """式で出した体積。"""
    r, h = RADIUS.value, TALL.value
    return math.pi * r * r * h - 2 * 2 * 3 - math.pi * (r * r - (r - 1) ** 2) * 1


ARCH: Final = Drawing(
    (
        Line((0.0, 0.0), (10.0, 0.0)),
        Line((10.0, 0.0), (10.0, 5.0)),
        Arc((10.0, 5.0), (5.0, 10.0), (0.0, 5.0)),
        Line((0.0, 5.0), (0.0, 0.0)),
    ),
    (
        Constraint(Rule.POINT_ON, (Ref(0, Pos.START), Ref(H_AXIS))),
        Constraint(Rule.POINT_ON, (Ref(0, Pos.START), Ref(V_AXIS))),
        Constraint(Rule.HORIZONTAL, (Ref(0),)),
        Constraint(Rule.DISTANCE_U, (Ref(0, Pos.START), Ref(0, Pos.END)), 10.0),
        Constraint(Rule.COINCIDENT, (Ref(0, Pos.END), Ref(1, Pos.START))),
        Constraint(Rule.PERPENDICULAR, (Ref(0), Ref(1))),
        Constraint(Rule.DISTANCE_V, (Ref(1, Pos.START), Ref(1, Pos.END)), 5.0),
        Constraint(Rule.TANGENT, (Ref(1, Pos.END), Ref(2, Pos.START))),
        Constraint(Rule.TANGENT, (Ref(2, Pos.END), Ref(3, Pos.START))),
        Constraint(Rule.EQUAL, (Ref(1), Ref(3))),
        Constraint(Rule.COINCIDENT, (Ref(3, Pos.END), Ref(0, Pos.START))),
    ),
)
"""四角に半円を載せた形（線・弧・接する・等しい・直交・軸の上）。"""

DRAWN: Final = Recipe(
    "probe_drawn",
    (),
    (
        Pad("アーチ", Sketch(YZ, (ARCH,)), 6.0, Side.BOTH),
        Revolution("軸", Sketch(YZ, (Rect((8.0, 0.0), (14.0, 2.0)),)), Turn.U),
    ),
)
"""横の面に描き、両側へ押し出し、横の軸のまわりに回して足す。"""


def drawn_volume() -> float:
    """式で出した体積。軸は板に 2 mm 埋まり、埋まった所の下半分だけが外に出る。"""
    arch = (10 * 5 + math.pi * 5 * 5 / 2) * 6
    return arch + math.pi * 2 * 2 * 6 - math.pi * 2 * 2 / 2 * 2
