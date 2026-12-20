"""試験の形と閾値。"""

import numpy as np
import trimesh

from karakuri.domain.checks.limits import Limits
from karakuri.domain.decision import Choice, Status

LIMITS = Limits(
    bed=Choice((256.0, 256.0, 256.0), Status.CONFIRMED, why="試験"),
    wall=Choice(0.8, Status.CONFIRMED, why="試験"),
    wall_warn=Choice(1.2, Status.CONFIRMED, why="試験"),
    overhang=Choice(45.0, Status.CONFIRMED, why="試験"),
    warp_area=Choice(5000.0, Status.CONFIRMED, why="試験"),
)


def box(x: float, y: float, z: float) -> trimesh.Trimesh:
    mesh: trimesh.Trimesh = trimesh.creation.box((x, y, z))
    return mesh


type Profile = list[tuple[float, float]]


def standing(
    profile: Profile, center: tuple[float, float], depth: float = 10.0
) -> trimesh.Trimesh:
    """XZ 面の反時計回りの輪郭を Y に押し出す。蓋は `center` から全頂点が見える扇で張る。"""
    n = len(profile)
    ring = [(x, 0.0, z) for x, z in profile]
    verts = [*ring, *((x, depth, z) for x, _, z in ring)]
    verts += [(center[0], 0.0, center[1]), (center[0], depth, center[1])]
    c0, c1 = 2 * n, 2 * n + 1
    faces = []
    for i in range(n):
        j = (i + 1) % n
        faces += [(c0, i, j), (c1, n + j, n + i), (i, n + i, n + j), (i, n + j, j)]
    mesh = trimesh.Trimesh(np.array(verts), np.array(faces))
    mesh.fix_normals()
    return mesh


T_SHAPE: Profile = [(8, 0), (12, 0), (12, 10), (20, 10), (20, 13), (0, 13), (0, 10), (8, 10)]
"""軸の上に横棒。横棒の下面 2 × 8 × 10 mm² が水平な張り出し。"""

T_CENTER = (10.0, 11.0)

FIN: Profile = [(0, 0), (20, 0), (20, 5), (10.2, 5), (10.2, 15), (9.8, 15), (9.8, 5), (0, 5)]
"""台の上に厚さ 0.4 のひれ。"""

FIN_CENTER = (10.0, 4.9)


def leaning(degrees: float, height: float = 10.0) -> trimesh.Trimesh:
    """水平から `degrees` で傾いた幅 5 の柱。"""
    run = float(height / np.tan(np.radians(degrees)))
    return standing(
        [(0, 0), (5, 0), (5 + run, height), (run, height)], (2.5 + run / 2, height / 2)
    )
