"""刷る条件の入った 3MF と `.gcode.3mf` を作る（task print -- <モデル>）。

`build/<モデル>/*.stl` を `spec.py` の `MAKE` のとおりに並べ、`build/<モデル>/` に出す。
"""

import json
import sys
from pathlib import Path
from typing import Final

from karakuri.app import fem, strength
from karakuri.app.registry import make
from karakuri.domain.decision import Open, problems
from karakuri.domain.make.fdm import Fdm
from karakuri.domain.make.given import entries_in
from karakuri.infra.bambu.slicer import make as slice_fdm

BUILD: Final = Path(__file__).resolve().parents[3] / "build"
SUMMARY: Final = "print.json"
"""スライスで出た刷る時間（秒）と重さ（g）。README の台帳が読む。"""


def blockers(model: str) -> list[str]:
    """作る条件を出せない理由（未決と、値として成り立たない所）。"""
    found = entries_in(make(model), f"models.{model}.spec.MAKE")
    return (
        [f"【TBD】{name}: {e.why}" for name, e in found if isinstance(e, Open)]
        + [p for name, e in found for p in problems(name, e)]
        + [
            f"[{f.level}] {f.check}: {f.detail}"
            for f in strength.failed(model) + fem.failed(model)
        ]
    )


def main(argv: list[str] | None = None, build: Path = BUILD) -> int:
    """1 モデル作る。"""
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("task print -- <モデル>", file=sys.stderr)
        return 2
    model = args[0]
    method = make(model)
    if not isinstance(method, Fdm):
        print(f"{model}: この製法の条件を出す道具はまだ無い", file=sys.stderr)
        return 1
    stop = blockers(model)
    if stop:
        print(*stop, sep="\n", file=sys.stderr)
        return 1
    out = build / model
    done = slice_fdm(method, model, out, out)
    print(f"  {done.project.relative_to(build.parent)}")
    print(f"  {done.sliced.relative_to(build.parent)}")
    print(f"  {done.seconds / 3600:.1f} 時間・{done.grams:.0f} g")
    summary = {"seconds": round(done.seconds), "grams": round(done.grams, 1)}
    (out / SUMMARY).write_text(json.dumps(summary) + "\n", encoding="utf-8")
    if done.warning:
        print(f"  警告: {done.warning}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
