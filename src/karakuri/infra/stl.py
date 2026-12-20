"""STL を読む。"""

from pathlib import Path

import trimesh


def load(path: Path) -> trimesh.Trimesh:
    """頂点を束ねて 1 つのメッシュにする（STL は三角形の寄せ集めで、束ねないと閉じない）。"""
    mesh = trimesh.load_mesh(path, process=True)
    if not isinstance(mesh, trimesh.Trimesh):
        msg = f"メッシュ 1 つではない: {path}"
        raise TypeError(msg)
    return mesh
