"""掛けて使う部品の強度。重さを吊り、3 つの押し当てで受ける形。"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Final

from karakuri.domain.checks.beam import (
    Force,
    Path,
    Section,
    Support,
    Vec,
    deflection,
    react,
    solve3,
    stresses,
)
from karakuri.domain.checks.finding import Finding, ng, undecided
from karakuri.domain.decision import Open, Value, need

GRAVITY: Final = 9.81
"""m/s²。"""

CHECK: Final = "強度"


@dataclass(frozen=True, slots=True)
class Hold:
    """断面の中心線と、受ける所と、荷重の点。座標は mm・y が上。"""

    path: Path
    supports: tuple[Support, Support, Support]
    load_at: Vec
    width: float
    thickness: float
    share: float = 1.0
    """この断面が受ける重さの割合（左右に 2 つある爪なら、片方が受ける分）。"""
    name: str = ""


@dataclass(frozen=True, slots=True)
class Limits:
    """荷重と、素材で決まる上限。"""

    mass: Value[float]
    """kg。"""
    factor: Value[float]
    """置くときの衝撃などを見込む倍率。"""
    stress: Value[float]
    """MPa。荷重をかけ続けてよい応力。"""
    creep_modulus: Value[float]
    """MPa。かけ続けたときの見かけの弾性率。"""
    swing: Value[float]
    """mm。荷重の点が動いてよい量。"""


@dataclass(frozen=True, slots=True)
class Result:
    """最大の応力（MPa）と、荷重の点の動き（mm）。"""

    stress: float
    swing: float


def _settled(case: Hold, forces: list[Force], section: Section, modulus: float) -> float:
    """荷重の点の動き。曲げのたわみから、押し当ての向きに動かない剛体の動きを差し引く。"""
    path = case.path
    raw = [deflection(path, forces, section, modulus, i) for i in range(len(path.points))]

    def rigid(p: Vec, m: tuple[float, float, float]) -> Vec:
        return (m[0] - m[2] * p[1], m[1] + m[2] * p[0])

    rows, rhs = [], []
    for s in case.supports:
        n = math.hypot(*s.push)
        u = (s.push[0] / n, s.push[1] / n)
        rows.append([u[0], u[1], -s.at[1] * u[0] + s.at[0] * u[1]])
        d = raw[path.index(s.at)]
        rhs.append(-(d[0] * u[0] + d[1] * u[1]))
    move = solve3(rows, rhs)
    end = path.index(case.load_at)
    r = rigid(case.load_at, move)
    return math.hypot(raw[end][0] + r[0], raw[end][1] + r[1])


def solve(case: Hold, limits: Limits) -> Result:
    """応力とたわみ。未決の値があれば止める。"""
    weight = need(limits.mass) * GRAVITY * need(limits.factor) * case.share
    load = Force(case.load_at, (0.0, -weight))
    forces = [load, *react(case.path, case.supports, load)]
    section = Section(case.width, case.thickness)
    return Result(
        max(stresses(case.path, forces, section)),
        _settled(case, forces, section, need(limits.creep_modulus)),
    )


def inspect(case: Hold | Open, limits: Limits) -> list[Finding]:
    """上限と比べる。決まっていない値があれば未定。"""
    if isinstance(case, Open):
        return [undecided(CHECK, case.why)]
    values = (limits.mass, limits.factor, limits.stress, limits.creep_modulus, limits.swing)
    missing = [undecided(CHECK, v.why) for v in values if isinstance(v, Open)]
    if missing:
        return missing
    where = f"{case.name}: " if case.name else ""
    try:
        r = solve(case, limits)
    except ValueError as e:
        return [ng(CHECK, f"{where}{e}")]
    allowed, room = need(limits.stress), need(limits.swing)
    found = []
    if r.stress > allowed:
        found.append(
            ng(CHECK, f"{where}応力 {r.stress:.1f} MPa が上限 {allowed} を超える", r.stress)
        )
    if r.swing > room:
        found.append(
            ng(CHECK, f"{where}荷重の点が {r.swing:.2f} mm 動き、上限 {room} を超える", r.swing)
        )
    return found
