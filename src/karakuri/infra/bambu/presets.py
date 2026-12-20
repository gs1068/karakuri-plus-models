"""Bambu の標準のシステムプリセットを凍結して置き、差だけを重ねる。

`presets/<種類>/<名前>.json` は継承を解決した標準そのもの（`task print:freeze` で書き出す。手で直さない）。
`presets/defaults.json` はどのプリセットにも無く、道具が既定で持つ設定。
"""

import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from enum import StrEnum
from functools import cache
from pathlib import Path
from typing import Final

from karakuri.domain.make.fdm import Material, Printer
from karakuri.infra.bambu.mesh import Area

FROZEN: Final = Path(__file__).resolve().parent / "presets"
DEFAULTS: Final = "defaults.json"


class Kind(StrEnum):
    """プリセットの種類（プロファイルのフォルダの名前）。"""

    MACHINE = "machine"
    PROCESS = "process"
    FILAMENT = "filament"


@dataclass(frozen=True, slots=True)
class Names:
    """1 回の刷りに使う標準のプリセットの名前。"""

    machine: str
    process: str
    filament: str

    def of(self, kind: Kind) -> str:
        """種類の名前。"""
        name: str = getattr(self, kind.value)
        return name


SYSTEM: Final[Mapping[tuple[Printer, Material], Names]] = {
    (Printer.DUAL_NOZZLE, Material.ABS): Names(
        machine="Bambu Lab X2D 0.4 nozzle",
        process="0.20mm Standard @BBL X2D",
        filament="Bambu ABS @BBL X2D 0.4 nozzle",
    ),
}


class UnknownKeyError(KeyError):
    """凍結した標準に無い設定の名前を書いた。"""


def names(printer: Printer, material: Material) -> Names:
    """機械と素材の標準のプリセット。"""
    found = SYSTEM.get((printer, material))
    if found is None:
        msg = f"凍結した標準のプリセットが無い: {printer} / {material}"
        raise LookupError(msg)
    return found


def load(path: Path) -> dict[str, object]:
    """JSON を読む。"""
    loaded: dict[str, object] = json.loads(path.read_text(encoding="utf-8"))
    return loaded


@cache
def read(kind: Kind, name: str) -> Mapping[str, object]:
    """凍結した標準。"""
    return load(FROZEN / kind / f"{name}.json")


@cache
def defaults() -> Mapping[str, object]:
    """どのプリセットにも無い、道具の既定。"""
    return load(FROZEN / DEFAULTS)


def system_value(kind: Kind, name: str, key: str) -> object:
    """標準の値。"""
    frozen = read(kind, name)
    return frozen[key] if key in frozen else defaults().get(key)


def check_known(kind: Kind, name: str, keys: Iterable[str]) -> None:
    """凍結した標準にも道具の既定にも無い名前があれば止める。"""
    unknown = sorted(k for k in keys if k not in read(kind, name) and k not in defaults())
    if unknown:
        msg = f"{kind}「{name}」に無い設定: {unknown}"
        raise UnknownKeyError(msg)


def layered(kind: Kind, name: str, diff: Mapping[str, object]) -> dict[str, object]:
    """標準に差を重ねる。"""
    check_known(kind, name, set(diff))
    return dict(read(kind, name)) | dict(diff)


def changed(kind: Kind, name: str, diff: Mapping[str, object]) -> list[str]:
    """標準と違う設定の名前。"""
    return sorted(k for k, v in diff.items() if system_value(kind, name, k) != v)


def write_json(data: Mapping[str, object], path: Path) -> None:
    """凍結や差を重ねたプリセットの書き方（並びを固定する）。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True)
    path.write_text(text + "\n", encoding="utf-8")


def _index(profiles: Path, kind: Kind) -> dict[str, dict[str, object]]:
    found: dict[str, dict[str, object]] = {}
    for path in sorted((profiles / kind).rglob("*.json")):
        data = load(path)
        if isinstance(data.get("name"), str):
            found[str(data["name"])] = data
    return found


def resolve(profiles: Path, kind: Kind, name: str) -> dict[str, object]:
    """継承を根から順に重ねる。"""
    index = _index(profiles, kind)
    chain: list[dict[str, object]] = []
    at: object = name
    while isinstance(at, str) and at:
        if at not in index:
            msg = f"{profiles / kind} に「{at}」が無い"
            raise LookupError(msg)
        chain.append(index[at])
        at = index[at].get("inherits")
    resolved: dict[str, object] = {}
    for layer in reversed(chain):
        resolved |= layer
    resolved.pop("inherits", None)
    return resolved


def _strings(machine: Mapping[str, object], key: str) -> list[str]:
    value = machine.get(key)
    if not isinstance(value, list):
        msg = f"機械のプリセットの {key} が並びでない: {value!r}"
        raise TypeError(msg)
    return [str(v) for v in value]


def _corners(text: str) -> list[tuple[float, float]]:
    return [(float(x), float(y)) for x, y in (c.strip().split("x") for c in text.split(","))]


def area(names: Names) -> Area:
    """どのノズルも届く範囲（ノズルごとの範囲の重なり）と高さ。"""
    machine = read(Kind.MACHINE, names.machine)
    regions = (
        _strings(machine, "extruder_printable_area")
        if "extruder_printable_area" in machine
        else [",".join(_strings(machine, "printable_area"))]
    )
    boxes = [_corners(r) for r in regions]
    return Area(
        x0=max(min(x for x, _ in b) for b in boxes),
        y0=max(min(y for _, y in b) for b in boxes),
        x1=min(max(x for x, _ in b) for b in boxes),
        y1=min(max(y for _, y in b) for b in boxes),
        height=float(str(machine["printable_height"])),
    )
