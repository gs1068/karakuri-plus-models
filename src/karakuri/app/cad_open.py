"""組んだ FCStd を FreeCAD で 1 つだけ開く（task cad:open -- <モデル> [部品]）。

部品を省くと組み上がり、無ければただ 1 つの部品。開いている FreeCAD は閉じてから開く。
"""

import sys
from pathlib import Path

from karakuri.app.cad import BUILD
from karakuri.app.registry import parts
from karakuri.infra.freecad.jobs import APP
from karakuri.infra.mac_app import StillRunningError, reopen


def target(model: str, name: str | None, build: Path = BUILD) -> Path:
    """開くファイル。決まらなければ止める。"""
    p = parts(model)
    names = [r.name for r in p.recipes] + ([p.scene.name] if p.scene else [])
    if name is None:
        name = p.scene.name if p.scene else (names[0] if len(names) == 1 else None)
    if name is None or name not in names:
        msg = (
            f"1 つに絞る（task cad:open -- {model} <名前>）。ある: {', '.join(names) or '無い'}"
        )
        raise LookupError(msg)
    path = build / model / f"{name}.FCStd"
    if not path.exists():
        msg = f"{path.name} が無い（task cad -- {model} で組む）"
        raise FileNotFoundError(msg)
    return path


def main(argv: list[str] | None = None) -> int:
    """開く。"""
    args = sys.argv[1:] if argv is None else argv
    if not args:
        print("モデルを渡す（task cad:open -- <モデル> [部品]）", file=sys.stderr)
        return 1
    try:
        path = target(args[0], args[1] if len(args) > 1 else None)
        reopen(APP, path)
    except (LookupError, FileNotFoundError, StillRunningError) as e:
        print(e, file=sys.stderr)
        return 1
    print(path.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
