"""値と判断の一覧（task values -- [モデル]）。"""

import sys

from karakuri.app.registry import Found, entries, models
from karakuri.domain.decision import Choice, Fact, Open


def line(f: Found) -> str:
    """1 行で。"""
    match f.entry:
        case Fact(value=v, source=src, note=note):
            tail = f"（{note}）" if note else ""
            return f"【公式】{f.where} = {v}{tail}  {src}"
        case Choice(value=v, status=st, why=why, sources=srcs, caveat=caveat):
            extra = "".join(f"  {s}" for s in srcs) + (f"  弱み: {caveat}" if caveat else "")
            return f"【{st}】{f.where} = {v}  {why}{extra}"
        case Open(why=why):
            return f"【TBD】{f.where}  {why}"


def main() -> None:
    """モデルを渡せばそのモデルと外の物、渡さなければ全部。"""
    only = sys.argv[1] if len(sys.argv) > 1 else None
    for name, m in models().items():
        if only in {None, name}:
            print(f"# {name}: {m.title}  {m.summary}")
    for f in entries():
        if only is None or f.module.startswith(("catalog", f"models.{only}.")):
            print(line(f))


if __name__ == "__main__":
    main()
