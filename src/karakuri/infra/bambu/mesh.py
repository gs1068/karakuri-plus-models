"""部品の STL を造形面の置き場所へ動かす。"""

import math
import struct
from dataclasses import dataclass
from pathlib import Path
from typing import Final

import numpy as np
import trimesh

_HEADER: Final = 80
_COUNT: Final = struct.Struct("<I")
_FACET: Final = 50


@dataclass(frozen=True, slots=True)
class Area:
    """造形面の上で刷れる範囲（mm）。"""

    x0: float
    y0: float
    x1: float
    y1: float
    height: float


class OffBedError(ValueError):
    """刷れる範囲からはみ出す。"""


def read(path: Path) -> trimesh.Trimesh:
    """バイナリの STL を読む。テキストの STL は止める。"""
    if not path.exists():
        msg = f"STL が無い: {path}"
        raise FileNotFoundError(msg)
    data = path.read_bytes()
    count = _COUNT.unpack_from(data, _HEADER)[0] if len(data) >= _HEADER + _COUNT.size else -1
    if len(data) != _HEADER + _COUNT.size + count * _FACET:
        msg = f"バイナリの STL でない（テキストの STL は読まない）: {path}"
        raise ValueError(msg)
    mesh = trimesh.load_mesh(path, file_type="stl")
    if not isinstance(mesh, trimesh.Trimesh):
        msg = f"メッシュ 1 つでない: {path}"
        raise TypeError(msg)
    return mesh


def _axis(axis: int, degrees: float) -> np.ndarray:
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    i, j = [k for k in range(3) if k != axis]
    m = np.eye(4)
    m[i, i], m[i, j], m[j, i], m[j, j] = c, -s, s, c
    return m


def _turn(turn: tuple[float, float, float]) -> np.ndarray:
    """x・y・z 軸（動かない軸）の順に回す。"""
    x, y, z = (_axis(k, a) for k, a in enumerate(turn))
    out: np.ndarray = z @ y @ x
    return out


def place(
    mesh: trimesh.Trimesh, at: tuple[float, float], turn: tuple[float, float, float]
) -> trimesh.Trimesh:
    """x・y・z 軸の順に回し、外接箱の中心を `at`・底を z = 0 に置いた写し。"""
    out = mesh.copy()
    out.apply_transform(_turn(turn))
    low, high = out.bounds
    middle = (low + high) / 2
    out.apply_translation(np.array([at[0] - middle[0], at[1] - middle[1], -low[2]]))
    return out


def check_on_bed(name: str, mesh: trimesh.Trimesh, area: Area) -> None:
    """刷れる範囲からはみ出したら止める。"""
    (x0, y0, _), (x1, y1, z1) = mesh.bounds
    if x0 < area.x0 or y0 < area.y0 or x1 > area.x1 or y1 > area.y1 or z1 > area.height:
        msg = (
            f"{name} がはみ出す: x {x0:.1f}〜{x1:.1f}・y {y0:.1f}〜{y1:.1f}・高さ {z1:.1f}"
            f"（刷れる範囲 x {area.x0:g}〜{area.x1:g}・y {area.y0:g}〜{area.y1:g}"
            f"・高さ {area.height:g}）"
        )
        raise OffBedError(msg)


def write(mesh: trimesh.Trimesh, path: Path) -> None:
    """バイナリの STL を書く。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    data = mesh.export(file_type="stl")
    if not isinstance(data, bytes):
        msg = f"バイナリの STL を書けない: {path}"
        raise TypeError(msg)
    path.write_bytes(data)
