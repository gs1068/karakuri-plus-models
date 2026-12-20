"""部品を灰色の背景の上で撮る（Mitsuba 3 のパストレース）。

製品写真のように、上の斜めの光と後ろの光で照らす。
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Final

import mitsuba as mi
import numpy as np
import trimesh

VARIANTS: Final = ("metal_ad_rgb", "llvm_ad_rgb", "scalar_rgb")
"""使える中で速い順。"""
PRINTED: Final = (0.86, 0.85, 0.82)
"""刷った部品の色（白い ABS）。"""
BACKDROP: Final = (0.62, 0.63, 0.65)
QUALITY: Final = 85
"""JPEG の質。1600 × 1000 で 200 KB ほど。"""
FOV: Final = 22.0
"""°。"""
MARGIN: Final = 1.2
"""部品を囲む球の何倍まで写すか。"""


@dataclass(frozen=True, slots=True)
class Piece:
    """撮る部品。STL を `matrix`（4×4）で動かして置く。"""

    stl: Path
    matrix: tuple[tuple[float, ...], ...]


def _variant() -> None:
    have = mi.variants()
    mi.set_variant(next(v for v in VARIANTS if v in have))


def shoot(
    pieces: Sequence[Piece],
    out: Path,
    *,
    toward: tuple[float, float, float] = (-1.0, -1.6, 0.9),
    size: tuple[int, int] = (1600, 1000),
    samples: int = 256,
) -> None:
    """部品を床に置き、`toward` の向きから撮って JPEG に書く。"""
    _variant()
    meshes = []
    for p in pieces:
        m = trimesh.load_mesh(p.stl)
        m.apply_transform(np.array(p.matrix))
        meshes.append(m)
    lo, hi = trimesh.util.concatenate(meshes).bounds
    center = (lo + hi) / 2
    lift = np.array([0.0, 0.0, (hi[2] - lo[2]) / 2])
    radius = float(np.linalg.norm(hi - lo) / 2)
    look = np.array(toward) / np.linalg.norm(toward)
    target = lift
    eye = target + look * radius * MARGIN / math.sin(math.radians(FOV / 2))
    move = mi.ScalarTransform4f
    with TemporaryDirectory() as tmp:
        shapes = {}
        for i, m in enumerate(meshes):
            m.apply_translation(lift - center)
            m.metadata.clear()
            path = Path(tmp) / f"{i}.ply"
            m.export(path)
            shapes[f"piece{i}"] = {
                "type": "ply",
                "filename": str(path),
                "face_normals": True,
                "bsdf": {
                    "type": "principled",
                    "base_color": {"type": "rgb", "value": PRINTED},
                    "roughness": 0.55,
                },
            }
        scene = {
            "type": "scene",
            "integrator": {"type": "path", "max_depth": 10},
            "sensor": {
                "type": "perspective",
                "fov": FOV,
                "to_world": move().look_at(
                    origin=eye.tolist(), target=target.tolist(), up=[0, 0, 1]
                ),
                "film": {
                    "type": "hdrfilm",
                    "width": size[0],
                    "height": size[1],
                    "rfilter": {"type": "gaussian"},
                },
                "sampler": {"type": "independent", "sample_count": samples},
            },
            "sky": {"type": "constant", "radiance": {"type": "rgb", "value": 0.45}},
            "key": _light(target, np.array([-2.5, -1.5, 3.0]) * radius, radius * 0.9, 5.0),
            "rim": _light(target, np.array([2.5, 2.0, 1.5]) * radius, radius * 0.6, 3.0),
            "floor": {
                "type": "rectangle",
                "to_world": move().scale([radius * 40, radius * 40, 1]),
                "bsdf": {
                    "type": "principled",
                    "base_color": {"type": "rgb", "value": BACKDROP},
                    "roughness": 0.9,
                },
            },
            **shapes,
        }
        image = mi.render(mi.load_dict(scene))
    out.parent.mkdir(parents=True, exist_ok=True)
    bitmap = mi.Bitmap(image).convert(
        mi.Bitmap.PixelFormat.RGB, mi.Struct.Type.UInt8, srgb_gamma=True
    )
    bitmap.write(str(out), quality=QUALITY)


def _light(
    target: np.ndarray, offset: np.ndarray, half: float, power: float
) -> dict[str, object]:
    return {
        "type": "rectangle",
        "to_world": mi.ScalarTransform4f()
        .look_at(origin=(target + offset).tolist(), target=target.tolist(), up=[0, 0, 1])
        .scale([half, half, 1]),
        "emitter": {"type": "area", "radiance": {"type": "rgb", "value": power}},
    }
