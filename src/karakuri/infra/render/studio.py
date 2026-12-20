"""物を灰色の床の上で撮る（Mitsuba 3 のパストレース）。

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
    """撮る物。`frame` の物が画面に収まるように撮る。"""

    mesh: trimesh.Trimesh
    frame: bool = True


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
    margin: float = MARGIN,
) -> None:
    """物を床（いちばん低い所）に置き、`toward` の向きから撮って JPEG に書く。"""
    _variant()
    lo, hi = trimesh.util.concatenate([p.mesh for p in pieces if p.frame]).bounds
    floor = min(float(p.mesh.bounds[0][2]) for p in pieces)
    target = (lo + hi) / 2
    radius = float(np.linalg.norm(hi - lo) / 2)
    look = np.array(toward) / np.linalg.norm(toward)
    reach = radius * margin / math.sin(math.radians(FOV / 2))
    eye = target + look * reach
    move = mi.ScalarTransform4f
    with TemporaryDirectory() as tmp:
        shapes = {}
        for i, p in enumerate(pieces):
            m = p.mesh.copy()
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
            "key": _light(target, _toward(look, -0.6, 1.4) * reach, reach * 0.35, 5.0),
            "rim": _light(target, _toward(-look, 0.9, 0.8) * reach, reach * 0.25, 3.0),
            "floor": {
                "type": "rectangle",
                "to_world": move()
                .translate([0, 0, floor])
                .scale([radius * 40, radius * 40, 1]),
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


def _toward(look: np.ndarray, side: float, up: float) -> np.ndarray:
    """カメラの向き look から、横へ side・上へ up 振った単位の向き。光を絵の外に置く。"""
    across = np.cross([0.0, 0.0, 1.0], look)
    v = look + side * across / np.linalg.norm(across) + np.array([0.0, 0.0, up])
    unit: np.ndarray = v / np.linalg.norm(v)
    return unit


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
