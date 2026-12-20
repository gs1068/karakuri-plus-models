"""組む手順を書く（task cad -- [モデル…]）。組むのは Taskfile が呼ぶ freecadcmd。"""

import sys
from pathlib import Path
from typing import Final

from karakuri.app.registry import Parts, models, parts
from karakuri.domain.solid.recipe import recipe_problems
from karakuri.domain.solid.scene import scene_problems
from karakuri.infra.freecad.jobs import write, write_list

BUILD: Final = Path(__file__).resolve().parents[3] / "build"
JOBS: Final = BUILD / "cad.jobs"
"""組むディレクトリの並び。FreeCAD が全体の記録を `cad.log` に書く。"""


def problems(p: Parts) -> list[str]:
    """組めない所（手順・名前の重なり・組み上がり）。"""
    names = [r.name for r in p.recipes]
    found = [f"{r.name}: {x}" for r in p.recipes for x in recipe_problems(r)]
    found += [f"部品の名前が重なる: {n}" for n in sorted(set(names)) if names.count(n) > 1]
    if p.scene is not None:
        found += [f"{p.scene.name}: {x}" for x in scene_problems(p.scene, names)]
    return found


def main(argv: list[str] | None = None) -> int:
    """モデルを渡せばそれだけ、渡さなければ全部の手順を書く。"""
    known = models()
    wanted = (sys.argv[1:] if argv is None else argv) or list(known)
    if unknown := [w for w in wanted if w not in known]:
        print(f"無いモデル: {', '.join(unknown)}（ある: {', '.join(known)}）", file=sys.stderr)
        return 1
    outs: list[Path] = []
    ng = False
    for name in wanted:
        p = parts(name)
        if not p.recipes:
            print(f"{name}: 部品が無い（parts.py の PARTS が空）")
            continue
        if found := problems(p):
            print("\n".join(f"{name}: {x}" for x in found), file=sys.stderr)
            ng = True
            continue
        if write(BUILD / name, p.recipes, p.scene):
            outs.append(BUILD / name)
        else:
            print(f"{name}: 前に組んだときと入力が同じ（組み直さない）")
    write_list(JOBS, outs)
    return 1 if ng else 0


if __name__ == "__main__":
    raise SystemExit(main())
