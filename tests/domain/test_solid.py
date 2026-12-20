import json

import pytest

from karakuri.domain.solid.dim import Dim, Param
from karakuri.domain.solid.edges import AllOf, Along, MadeBy, Not
from karakuri.domain.solid.recipe import Datum, Fillet, Pad, Pocket, Recipe, recipe_problems
from karakuri.domain.solid.scene import Allowed, Block, Look, Placed, Scene, scene_problems
from karakuri.domain.solid.sketch import (
    ORIGIN,
    Constraint,
    Drawing,
    Line,
    Polygon,
    Rect,
    Ref,
    Rule,
    Sketch,
)
from karakuri.domain.solid.space import XY, Frame, Vec3, X, Y, Z
from karakuri.domain.solid.tagged import to_json

W = Param("width", 40.0, "幅")
H = Param("height", 10.0, "高さ")
BOX = Pad("箱", Sketch(XY, (Rect((0.0, 0.0), (W.dim, 30.0)),)), H.dim)


def test_寸法の計算は値と式を一緒に運ぶ() -> None:
    d = (W.dim - 2) / 2
    assert d == Dim(19.0, "({width} - 2.0) / 2.0")
    assert -H.dim == Dim(-10.0, "-{height}")
    assert 1 + W.dim * H.dim == Dim(401.0, "1.0 + ({width} * {height})")


def test_数だけの計算は式を持たない() -> None:
    assert Dim(3.0) * 2 == Dim(6.0)


def test_成り立つ手順に問題は無い() -> None:
    assert recipe_problems(Recipe("box", (W, H), (BOX,))) == []


@pytest.mark.parametrize(
    ("recipe", "found"),
    [
        (Recipe("Box", (W, H), (BOX,)), "名前は小文字"),
        (Recipe("box", (W,), (BOX,)), "表に無い名前: height"),
        (Recipe("box", (W, H, W), (BOX,)), "表の名前が重なる: width"),
        (Recipe("box", (W, H), (BOX, BOX)), "手の名前が重なる: 箱"),
        (
            Recipe("box", (W, H), (Pocket("穴", Sketch("天面", ()), None),)),
            "データム面 天面 が先に無い",
        ),
        (
            Recipe(
                "box", (W, H), (BOX, Fillet("角", AllOf((Along(Z), Not(MadeBy("穴")))), 1, 4))
            ),
            "手 穴 が先に無い",
        ),
        (Recipe("box", (W, H), (BOX, Fillet("角", Along(Z), 0.0, 4))), "0 以下"),
        (Recipe("box", (W, H), (Datum("斜め", Frame(Vec3(0, 0, 0), X, X)),)), "直交していない"),
    ],
)
def test_成り立たない手順を止める(recipe: Recipe, found: str) -> None:
    assert any(found in p for p in recipe_problems(recipe))


def test_拘束の指す線と値を確かめる() -> None:
    d = Drawing(
        (Line((0, 0), (1, 0)),),
        (
            Constraint(Rule.COINCIDENT, (Ref(5), ORIGIN)),
            Constraint(Rule.HORIZONTAL, (Ref(0),), 1.0),
            Constraint(Rule.DISTANCE, (Ref(0),)),
        ),
    )
    found = recipe_problems(Recipe("box", (), (Pad("板", Sketch(XY, (d,)), 1.0),)))
    assert len(found) == 3


SCENE = Scene(
    "desk",
    (Placed("棚", "box"), Block("机", Vec3(-100, -100, -10), Vec3(100, 100, 0))),
    checked=("棚", "机"),
    allowed=(Allowed("棚", "机", 1.0, "置くだけ"),),
)


def test_成り立つ組み上がりに問題は無い() -> None:
    assert scene_problems(SCENE, ["box"]) == []


@pytest.mark.parametrize(
    ("scene", "found"),
    [
        (Scene("box", ()), "部品と同じ名前"),
        (Scene("desk", (Placed("棚", "shelf"),)), "部品 shelf が無い"),
        (Scene("desk", (Placed("棚", "box"), Placed("棚", "box"))), "名前が重なる: 棚"),
        (Scene("desk", (Placed("棚", "box"),), checked=("机",)), "置いていない: 机"),
        (
            Scene(
                "desk",
                (Placed("a", "box"), Placed("b", "box")),
                allowed=(Allowed("a", "b", 1, " "),),
            ),
            "理由が空",
        ),
    ],
)
def test_成り立たない組み上がりを止める(scene: Scene, found: str) -> None:
    assert any(found in p for p in scene_problems(scene, ["box"]))


def test_JSON_は型の名前つきで決まった形() -> None:
    data = json.loads(to_json(Recipe("box", (W, H), (BOX,))))
    assert data["kind"] == "Recipe"
    pad = data["features"][0]
    assert pad["kind"] == "Pad"
    assert pad["side"] == "front"
    assert pad["length"] == {"kind": "Dim", "value": 10.0, "expr": "{height}"}
    assert pad["sketch"]["on"]["normal"] == {"kind": "Vec3", "x": 0.0, "y": 0.0, "z": 1.0}
    assert to_json(Recipe("box", (W, H), (BOX,))) == to_json(Recipe("box", (W, H), (BOX,)))


def test_面は直交した単位の向き() -> None:
    assert recipe_problems(Recipe("box", (), (Datum("横", Frame(Vec3(0, 0, 0), Y, X)),))) == []


def test_同じスケッチで交わる多角形は止める() -> None:
    a = Polygon(((0.0, 0.0), (10.0, 0.0), (10.0, 10.0), (0.0, 10.0)))
    b = Polygon(((5.0, 5.0), (15.0, 5.0), (15.0, 15.0), (5.0, 15.0)))
    inner = Polygon(((2.0, 2.0), (4.0, 2.0), (4.0, 4.0), (2.0, 4.0)))
    bow = Polygon(((0.0, 0.0), (10.0, 10.0), (10.0, 0.0), (0.0, 10.0)))
    crossed = Recipe("x", (), (Pad("重なり", Sketch(XY, (a, b)), 1.0),))
    holed = Recipe("y", (), (Pad("穴", Sketch(XY, (a, inner)), 1.0),))
    twisted = Recipe("z", (), (Pad("ねじれ", Sketch(XY, (bow,)), 1.0),))
    assert any("交わる" in p for p in recipe_problems(crossed))
    assert recipe_problems(holed) == []
    assert any("自分と交わる" in p for p in recipe_problems(twisted))


def test_多角形に同じ点が続けば止める() -> None:
    twice = Polygon(((0.0, 0.0), (10.0, 0.0), (10.0, 0.0), (0.0, 10.0)))
    r = Recipe("w", (), (Pad("重なる点", Sketch(XY, (twice,)), 1.0),))
    assert any("同じ点が続く" in p for p in recipe_problems(r))


def test_色を付ける名前が組み上がりに無ければ止める() -> None:
    s = Scene(
        "look_test",
        (Block("台", Vec3(0, 0, 0), Vec3(1, 1, 1)),),
        looks=(Look("無い物", (1, 0, 0)),),
    )
    assert any("色を付ける" in p for p in scene_problems(s, []))
