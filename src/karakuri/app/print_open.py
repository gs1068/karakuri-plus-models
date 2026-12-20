"""刷るファイルを Bambu Studio で 1 つだけ開く（task print:open -- <モデル>）。"""

import sys

from karakuri.app.print_model import BUILD
from karakuri.infra.bambu.cli import APP
from karakuri.infra.bambu.slicer import SLICED
from karakuri.infra.mac_app import StillRunningError, reopen


def main(argv: list[str] | None = None) -> int:
    """開いていれば閉じてから開く。"""
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("task print:open -- <モデル>", file=sys.stderr)
        return 2
    path = BUILD / args[0] / f"{args[0]}{SLICED}"
    if not path.exists():
        print(f"{path.name} が無い（task print -- {args[0]}）", file=sys.stderr)
        return 1
    try:
        # 開くのは作り直せるファイルだけなので、保存の確かめには答えずに閉じる
        reopen(APP, path, discard=True)
    except StillRunningError as e:
        print(e, file=sys.stderr)
        return 1
    print(f"  {path.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
