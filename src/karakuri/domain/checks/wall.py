"""最小肉厚。面の点から内向きの法線方向に光線を飛ばし、反対側の面までを測る。"""

from __future__ import annotations

from typing import Final

import numpy as np
import trimesh
from numpy.typing import NDArray

from karakuri.domain.checks.finding import MICRON, Finding, near, ng, point, undecided
from karakuri.domain.checks.limits import Limits
from karakuri.domain.checks.rays import first_hits
from karakuri.domain.decision import Open, need

WALL: Final = "最小肉厚"

SAMPLE_SPACING: Final = 0.5
"""mm。面の上の測る点の間隔の目安。各面の重心は必ず測る。"""

MAX_SAMPLES: Final = 100_000


type Array = NDArray[np.float64]


def _samples(mesh: trimesh.Trimesh, spacing: float) -> tuple[Array, Array]:
    count = min(MAX_SAMPLES, int(mesh.area / spacing**2))
    spread, faces = trimesh.sample.sample_surface(mesh, count, seed=0)
    points = np.vstack([mesh.triangles_center, spread])
    normals = mesh.face_normals[np.concatenate([np.arange(len(mesh.faces)), faces])]
    return points, normals


def wall(
    mesh: trimesh.Trimesh, limits: Limits, spacing: float = SAMPLE_SPACING
) -> list[Finding]:
    """`wall` 未満は NG、`wall_warn` 未満は要確認。点の数と最小値と位置を出す。"""
    for v in (limits.wall, limits.wall_warn):
        if isinstance(v, Open):
            return [undecided(WALL, v.why)]
    lo, warn = need(limits.wall), need(limits.wall_warn)
    points, normals = _samples(mesh, spacing)
    depth = first_hits(points, -normals, mesh.triangles, max(lo, warn))
    i = int(np.argmin(depth))
    for limit, make in ((lo, ng), (warn, near)):
        n = int((depth < limit - MICRON).sum())
        if n:
            detail = f"{limit:.2f} mm 未満が {n} 点・最小 {depth[i]:.2f} mm"
            return [make(WALL, detail, float(depth[i]), point(points[i]))]
    return []
