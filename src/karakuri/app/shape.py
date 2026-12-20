"""刷る前の形の検査（task shape -- [モデル]）。`build/<モデル>/*.stl` を刷る向きのまま測る。"""

import importlib
import sys
from pathlib import Path
from typing import Final

from karakuri.app.registry import models
from karakuri.domain.checks.finding import Finding, Level, report, undecided
from karakuri.domain.checks.limits import Limits
from karakuri.domain.checks.shape import inspect
from karakuri.infra.stl import load

BUILD: Final = Path(__file__).resolve().parents[3] / "build"

LIMITS: Final = "SHAPE_LIMITS"
"""`models.<名前>.spec` に置く `Limits` の名前。"""


def limits_of(model: str) -> Limits:
    """モデルの閾値。置かれていなければ全部未決。"""
    spec = importlib.import_module(f"models.{model}.spec")
    found = getattr(spec, LIMITS, None)
    if isinstance(found, Limits):
        return found
    return Limits.unknown(f"models.{model}.spec に {LIMITS} が無い")


def findings(model: str, build: Path = BUILD) -> dict[str, list[Finding]]:
    """STL ごとの検査の結果。STL が無ければ未定。"""
    stls = sorted((build / model).glob("*.stl"))
    if not stls:
        return {"STL": [undecided("STL", f"{build.name}/{model}/*.stl が無い")]}
    limits = limits_of(model)
    return {stl.name: inspect(load(stl), limits) for stl in stls}


def passed(found: dict[str, list[Finding]]) -> bool:
    """NG も未定も無いか。要確認は止めない。"""
    return all(f.level is Level.NEAR for fs in found.values() for f in fs)


def main() -> None:
    """モデルを渡せばそれだけ、渡さなければ全部。NG か未定があれば 1 で終わる。"""
    only = sys.argv[1] if len(sys.argv) > 1 else None
    ok = True
    for name in models():
        if only in {None, name}:
            found = findings(name)
            for stl, fs in found.items():
                print(f"## {name}/{stl}", *report(fs), sep="\n")
            ok &= passed(found)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
