"""断面の平面応力を gmsh でメッシュにし、CalculiX で解く。どちらも FreeCAD に入っているものを使う。

幅 1 mm あたりで解く。CalculiX は平面の要素を幅の向きへ広げて 3 次元で解くので、
幅が厚みより広いと平面応力から外れて応力が 1 割低く出た（三点曲げで確かめた）。
"""

from __future__ import annotations

import math
import os
import subprocess
from pathlib import Path
from typing import Final

from karakuri.domain.checks.fem import Answer, Plane

APP: Final = Path(os.environ.get("FREECAD_APP", "/Applications/FreeCAD.app"))
BIN: Final = APP / "Contents" / "Resources" / "bin"

AXIS: Final = 1e-12
"""向きの成分がこれより小さければ、軸に沿った向きとみなす。"""


class FemError(RuntimeError):
    """メッシュか解析が止まった。"""


def available() -> bool:
    """Gmsh と CalculiX があるか。"""
    return (BIN / "gmsh").exists() and (BIN / "ccx").exists()


def _geo(p: Plane) -> str:
    pts = "".join(
        f"Point({i + 1})={{{x},{y},0,{p.mesh}}};\n" for i, (x, y) in enumerate(p.outline)
    )
    n = len(p.outline)
    lines = "".join(f"Line({i + 1})={{{i + 1},{(i + 1) % n + 1}}};\n" for i in range(n))
    loop = ",".join(str(i + 1) for i in range(n))
    return (
        pts
        + lines
        + f"Curve Loop(1)={{{loop}}};\nPlane Surface(1)={{1}};\n"
        + f"Mesh.ElementOrder=2;\nMesh.CharacteristicLengthMax={p.mesh};\n"
    )


def _mesh(inp: str) -> tuple[dict[int, tuple[float, float]], dict[int, list[int]]]:
    nodes: dict[int, tuple[float, float]] = {}
    elems: dict[int, list[int]] = {}
    mode = ""
    for raw in inp.splitlines():
        line = raw.strip()
        if line.startswith("*"):
            head = line.upper()
            mode = "node" if head.startswith("*NODE") else "tri" if "CPS6" in head else ""
            continue
        if not line:
            continue
        cols = [c for c in line.split(",") if c.strip()]
        if mode == "node":
            nodes[int(cols[0])] = (float(cols[1]), float(cols[2]))
        elif mode == "tri":
            elems[int(cols[0])] = [int(c) for c in cols[1:]]
    if not nodes or not elems:
        msg = "メッシュが空"
        raise FemError(msg)
    return nodes, elems


def _near(
    nodes: dict[int, tuple[float, float]], at: tuple[float, float], reach: float
) -> list[int]:
    found = [n for n, q in nodes.items() if math.dist(q, at) <= reach]
    if not found:
        msg = f"{at} の近く {reach} mm に節点が無い"
        raise FemError(msg)
    return found


def _deck(p: Plane, nodes: dict[int, tuple[float, float]], elems: dict[int, list[int]]) -> str:
    out = ["*NODE"] + [f"{n},{x},{y}" for n, (x, y) in nodes.items()]
    out += ["*ELEMENT,TYPE=CPS6,ELSET=EALL"] + [
        ",".join(map(str, [i, *e])) for i, e in elems.items()
    ]
    out += [
        "*MATERIAL,NAME=M",
        "*ELASTIC",
        f"{p.modulus},{p.poisson}",
        "*SOLID SECTION,ELSET=EALL,MATERIAL=M",
        "1.0",
    ]
    for h in p.holds:
        k = math.hypot(*h.push)
        ux, uy = h.push[0] / k, h.push[1] / k
        for n in _near(nodes, h.at, h.reach):
            if abs(uy) < AXIS:
                out += ["*BOUNDARY", f"{n},1,1"]
            elif abs(ux) < AXIS:
                out += ["*BOUNDARY", f"{n},2,2"]
            else:
                out += ["*EQUATION", "2", f"{n},1,{ux},{n},2,{uy}"]
    out += ["*STEP", "*STATIC"]
    for ld in p.loads:
        ns = _near(nodes, ld.at, ld.reach)
        out.append("*CLOAD")
        for n in ns:
            fx, fy = (f / p.width / len(ns) for f in ld.force)
            out += [f"{n},1,{fx:.12f}", f"{n},2,{fy:.12f}"]
    out += ["*EL PRINT,ELSET=EALL", "S", "*END STEP"]
    return "\n".join(out) + "\n"


def _mises(s: list[float]) -> float:
    sx, sy, sz, txy, txz, tyz = s
    return math.sqrt(
        0.5 * ((sx - sy) ** 2 + (sy - sz) ** 2 + (sz - sx) ** 2)
        + 3 * (txy**2 + txz**2 + tyz**2)
    )


def solve(p: Plane, work: Path) -> Answer:
    """解いて、最大のミーゼス応力の位置を返す。"""
    work.mkdir(parents=True, exist_ok=True)
    (work / "plane.geo").write_text(_geo(p), encoding="utf-8")
    run = subprocess.run(
        [str(BIN / "gmsh"), "plane.geo", "-2", "-format", "inp", "-o", "mesh.inp", "-v", "1"],
        cwd=work,
        capture_output=True,
        text=True,
        check=False,
    )
    if run.returncode != 0 or not (work / "mesh.inp").exists():
        raise FemError(run.stderr or run.stdout)
    nodes, elems = _mesh((work / "mesh.inp").read_text(encoding="utf-8"))
    (work / "plane.inp").write_text(_deck(p, nodes, elems), encoding="utf-8")
    run = subprocess.run(
        [str(BIN / "ccx"), "plane"], cwd=work, capture_output=True, text=True, check=False
    )
    dat = work / "plane.dat"
    if run.returncode != 0 or "ERROR" in run.stdout or not dat.exists():
        raise FemError(run.stdout[-2000:])
    spots = [h.at for h in p.holds] + [ld.at for ld in p.loads]
    best = Answer(0.0, (0.0, 0.0))
    for line in dat.read_text(encoding="utf-8").splitlines():
        cols = line.split()
        if len(cols) == 8 and cols[0].isdigit():  # noqa: PLR2004  要素・積分点・応力 6 成分
            e = elems[int(cols[0])]
            c = (sum(nodes[n][0] for n in e[:3]) / 3, sum(nodes[n][1] for n in e[:3]) / 3)
            if any(math.dist(c, q) < p.aside for q in spots):
                continue
            m = _mises([float(v) for v in cols[2:]])
            if m > best.mises:
                best = Answer(m, c)
    if best.mises == 0.0:
        msg = "応力が読めない"
        raise FemError(msg)
    return best
