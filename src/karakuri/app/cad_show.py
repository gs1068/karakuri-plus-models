"""組み上がりを色を付けて FreeCAD で開く（task cad:show -- <モデル>）。開いている FreeCAD は閉じる。"""

import json
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Final

from karakuri.app.cad import BUILD
from karakuri.app.cad_open import target
from karakuri.app.registry import parts
from karakuri.infra.freecad.jobs import APP
from karakuri.infra.mac_app import relaunch

SHOW: Final = Path(__file__).resolve().parents[1] / "infra" / "freecad" / "scripts" / "show.py"


def main(argv: list[str] | None = None, build: Path = BUILD) -> int:
    """開く。"""
    args = sys.argv[1:] if argv is None else argv
    if not args:
        print("モデルを渡す（task cad:show -- <モデル>）", file=sys.stderr)
        return 1
    scene = parts(args[0]).scene
    if scene is None:
        print(f"{args[0]} に組み上がりが無い", file=sys.stderr)
        return 1
    path = target(args[0], scene.name, build)
    order = path.with_suffix(".show.json")
    looks = [asdict(look) for look in scene.looks]
    order.write_text(json.dumps({"file": str(path), "looks": looks}, ensure_ascii=False))
    relaunch(APP, [str(SHOW)], {"KARAKURI_SHOW": str(order)})
    print(path.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
