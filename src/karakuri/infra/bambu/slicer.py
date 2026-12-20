"""プレートを並べて条件入りの 3MF にし、スライスして `.gcode.3mf` も出す。

プリセットに差を重ねる → STL を置き場所へ動かす → 並べ方の JSON で 3MF にする →
物体ごとの設定と標準との差を 3MF に書く → その 3MF をスライスする。
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Final

from karakuri.domain.make.fdm import Fdm, Plate
from karakuri.domain.make.given import settle
from karakuri.infra.bambu import cli, mesh, presets, settings
from karakuri.infra.bambu.presets import Kind, Names
from karakuri.infra.bambu.project import Piece, configure, write_assemble_list

PROJECT: Final = ".3mf"
SLICED: Final = ".gcode.3mf"
WORK: Final = "bambu"


@dataclass(frozen=True, slots=True)
class Sliced:
    """作ったもの。"""

    project: Path
    """条件入りの 3MF（配るもの）。"""
    sliced: Path
    seconds: float
    grams: float
    warning: str


def _nozzles(fdm: Fdm, names: Names) -> int:
    """機械のノズルの数。凍結した標準と径が違えば止める。"""
    want = settle(fdm.nozzle)
    have = presets.read(Kind.MACHINE, names.machine)["nozzle_diameter"]
    if not isinstance(have, list) or any(float(d) != want for d in have):
        msg = f"ノズル {want:g} の標準が無い（凍結した機械は {have}）"
        raise LookupError(msg)
    return len(have)


def _pieces(
    plates: tuple[Plate, ...], models: Path, work: Path, names: Names
) -> list[tuple[str, list[Piece]]]:
    area = presets.area(names)
    listed = []
    for p, plate in enumerate(plates, start=1):
        pieces = []
        for k, placed in enumerate(plate.parts, start=1):
            moved = mesh.place(mesh.read(models / f"{placed.part}.stl"), placed.at, placed.turn)
            mesh.check_on_bed(f"{plate.name} の {placed.part}", moved, area)
            stl = work / f"{p}_{k}_{placed.part}.stl"
            mesh.write(moved, stl)
            object_settings = settings.rules(placed.rules)
            presets.check_known(Kind.PROCESS, names.process, set(object_settings))
            pieces.append(Piece(placed.part, stl, object_settings))
        listed.append((plate.name, pieces))
    return listed


def _summary(result: dict[str, object]) -> tuple[float, float, str]:
    plates = result.get("sliced_plates")
    if not isinstance(plates, list) or not plates:
        msg = f"{cli.RESULT} にスライスしたプレートが無い"
        raise cli.SlicerError(msg)
    seconds = sum(float(p["total_predication"]) for p in plates)
    grams = sum(float(f["total_used_g"]) for p in plates for f in p["filaments"])
    warning = " / ".join(str(w) for p in plates if (w := p.get("warning_message")))
    return seconds, grams, warning


def make(fdm: Fdm, name: str, models: Path, out: Path) -> Sliced:
    """`models/<部品>.stl` を並べ、`out/<name>.3mf` と `out/<name>.gcode.3mf` を出す。"""
    if not fdm.plates or not all(p.parts for p in fdm.plates):
        msg = "部品を置いたプレートが無い"
        raise ValueError(msg)
    names = presets.names(fdm.printer, settle(fdm.material))
    nozzles = _nozzles(fdm, names)
    work = out / WORK
    work.mkdir(parents=True, exist_ok=True)
    diff: dict[Kind, dict[str, object]] = {
        Kind.MACHINE: dict(settings.machine(fdm, nozzles)),
        Kind.PROCESS: dict(settings.process(fdm)),
        Kind.FILAMENT: {},
    }
    files = {kind: work / f"{kind}.json" for kind in Kind}
    for kind in Kind:
        presets.write_json(presets.layered(kind, names.of(kind), diff[kind]), files[kind])
    listed = _pieces(fdm.plates, models, work, names)
    listing = work / "assemble_list.json"
    write_assemble_list(listed, listing)
    project = work / f"{name}{PROJECT}"
    cli.run(
        [
            *("--load-settings", f"{files[Kind.MACHINE]};{files[Kind.PROCESS]}"),
            *("--load-filaments", str(files[Kind.FILAMENT])),
            *("--load-assemble-list", str(listing)),
            *("--export-3mf", project.name),
        ],
        work,
    )
    changed = [
        ";".join(presets.changed(kind, names.of(kind), diff[kind]))
        for kind in (Kind.PROCESS, Kind.FILAMENT, Kind.MACHINE)
    ]
    configure(project, [p for _, row in listed for p in row], changed)
    sliced = work / f"{name}{SLICED}"
    result = cli.run(["--slice", "0", "--export-3mf", sliced.name, str(project)], work)
    final = out / project.name, out / sliced.name
    project.replace(final[0])
    sliced.replace(final[1])
    seconds, grams, warning = _summary(result)
    return Sliced(final[0], final[1], seconds, grams, warning)
