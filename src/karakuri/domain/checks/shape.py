"""外形の検査（造形範囲・閉じた立体・オーバーハング・接地）と全部の検査。"""

from __future__ import annotations

from typing import Final

import numpy as np
import trimesh
from numpy.typing import NDArray

from karakuri.domain.checks.finding import MICRON, Finding, near, ng, point, undecided
from karakuri.domain.checks.limits import Limits
from karakuri.domain.checks.wall import wall
from karakuri.domain.decision import Open, need

BED: Final = "造形範囲"
CLOSED: Final = "閉じた立体"
OVERHANG: Final = "オーバーハング"
CONTACT: Final = "造形面の接地"


def _on_bed(mesh: trimesh.Trimesh) -> NDArray[np.bool_]:
    z = mesh.triangles[:, :, 2]
    down = mesh.face_normals[:, 2] < 0
    return np.asarray(down & (z.max(axis=1) - z.min() <= MICRON), dtype=np.bool_)


def bed(mesh: trimesh.Trimesh, limits: Limits) -> list[Finding]:
    """外接箱が造形範囲に収まるか。XY の回し置きはしない。"""
    if isinstance(limits.bed, Open):
        return [undecided(BED, limits.bed.why)]
    over = {
        axis: float(e - s)
        for axis, e, s in zip("XYZ", mesh.extents, need(limits.bed), strict=True)
        if e - s > MICRON
    }
    if not over:
        return []
    detail = "・".join(f"{a} が {d:.1f} mm はみ出す" for a, d in over.items())
    return [ng(BED, detail, max(over.values()))]


def closed(mesh: trimesh.Trimesh) -> list[Finding]:
    """穴の無い閉じた立体で、体積が正か。"""
    if not mesh.is_watertight:
        _, counts = np.unique(mesh.edges_sorted, axis=0, return_counts=True)
        rim = int((counts == 1).sum())
        return [ng(CLOSED, f"閉じていない（縁 {rim} 本）", float(rim))]
    if not mesh.is_winding_consistent:
        return [ng(CLOSED, "面の向きが揃っていない")]
    if mesh.volume <= MICRON:
        return [ng(CLOSED, f"体積が正でない（{mesh.volume:.3f} mm³）", float(mesh.volume))]
    return []


def overhang(mesh: trimesh.Trimesh, limits: Limits) -> list[Finding]:
    """造形面に載らない下向きの面で、水平から `overhang` 度より緩いもの。"""
    if isinstance(limits.overhang, Open):
        return [undecided(OVERHANG, limits.overhang.why)]
    limit = need(limits.overhang)
    nz = mesh.face_normals[:, 2]
    tilt = np.degrees(np.arccos(np.clip(-nz, -1.0, 1.0)))
    bad = (nz < 0) & ~_on_bed(mesh) & (tilt < limit)
    if not bad.any():
        return []
    areas = mesh.area_faces[bad]
    worst = point(mesh.triangles_center[bad][int(np.argmax(areas))])
    total = float(areas.sum())
    detail = f"水平から {limit:.0f}° より緩い下向きの面 {total:.1f} mm²（サポートが要る）"
    return [ng(OVERHANG, detail, total, worst)]


def contact(mesh: trimesh.Trimesh, limits: Limits) -> list[Finding]:
    """造形面に接する面積。面で接していなければ NG、広ければ反りを要確認。"""
    area = float(mesh.area_faces[_on_bed(mesh)].sum())
    if area <= MICRON:
        return [ng(CONTACT, "造形面に面で接していない（点か線だけ）", area)]
    if isinstance(limits.warp_area, Open):
        return [undecided(CONTACT, limits.warp_area.why)]
    limit = need(limits.warp_area)
    if area >= limit - MICRON:
        return [near(CONTACT, f"接地 {area:.0f} mm²（{limit:.0f} mm² 以上は反りに注意）", area)]
    return []


def inspect(mesh: trimesh.Trimesh, limits: Limits) -> list[Finding]:
    """全部の検査。"""
    return [
        *closed(mesh),
        *bed(mesh, limits),
        *wall(mesh, limits),
        *overhang(mesh, limits),
        *contact(mesh, limits),
    ]
