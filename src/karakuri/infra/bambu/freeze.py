"""標準のシステムプリセットを凍結する（task print:freeze）。"""

import tempfile
from pathlib import Path

from karakuri.infra.bambu import cli
from karakuri.infra.bambu.presets import (
    DEFAULTS,
    FROZEN,
    SYSTEM,
    Kind,
    load,
    resolve,
    write_json,
)

_EXPORTED = "exported.json"


def _defaults(frozen: dict[Kind, dict[str, object]], work: Path) -> dict[str, object]:
    """道具に読ませて書き出させた全部の設定から、プリセットに無いものだけ。"""
    paths = {kind: work / f"{kind}.json" for kind in Kind}
    for kind, data in frozen.items():
        write_json(data, paths[kind])
    cli.run(
        [
            *("--load-settings", f"{paths[Kind.MACHINE]};{paths[Kind.PROCESS]}"),
            *("--load-filaments", str(paths[Kind.FILAMENT])),
            *("--export-settings", _EXPORTED),
        ],
        work,
    )
    everything = load(work / _EXPORTED)
    have = {k for data in frozen.values() for k in data}
    return {k: v for k, v in everything.items() if k not in have}


def freeze(profiles: Path = cli.PROFILES, out: Path = FROZEN) -> list[Path]:
    """`SYSTEM` の全部を凍結し、書いたファイルを返す。"""
    written: list[Path] = []
    defaults: dict[str, object] = {}
    for names in SYSTEM.values():
        frozen = {kind: resolve(profiles, kind, names.of(kind)) for kind in Kind}
        for kind, data in frozen.items():
            path = out / kind / f"{names.of(kind)}.json"
            write_json(data, path)
            written.append(path)
        with tempfile.TemporaryDirectory() as work:
            defaults |= _defaults(frozen, Path(work))
    write_json(defaults, out / DEFAULTS)
    written.append(out / DEFAULTS)
    return written
