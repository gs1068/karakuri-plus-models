"""FDM の条件を Bambu の設定の名前と値へ写す。"""

from collections.abc import Mapping
from typing import Final

from karakuri.domain.make.fdm import (
    Brim,
    Fdm,
    Infill,
    InfillPattern,
    Rules,
    Sheet,
    Support,
    SupportShape,
)
from karakuri.domain.make.given import settle

SHEETS: Final[Mapping[Sheet, str]] = {
    Sheet.TEXTURED_PEI: "Textured PEI Plate",
    Sheet.SMOOTH_PEI: "High Temp Plate",
}
PATTERNS: Final[Mapping[InfillPattern, str]] = {
    InfillPattern.GRID: "grid",
    InfillPattern.GYROID: "gyroid",
    InfillPattern.CUBIC: "cubic",
}
SUPPORTS: Final[Mapping[SupportShape, str]] = {
    SupportShape.TREE: "tree(auto)",
    SupportShape.GRID: "normal(auto)",
}
BRIMS: Final[Mapping[Brim, str]] = {
    Brim.NONE: "no_brim",
    Brim.OUTER: "outer_only",
    Brim.AUTO: "auto_brim",
}
_ON: Final = "1"
_OFF: Final = "0"
_STANDARD_FLOW: Final = "Standard"


def _number(value: float) -> str:
    return f"{value:g}"


def _infill(infill: Infill) -> dict[str, str]:
    out = {"sparse_infill_density": f"{infill.density}%"}
    if infill.pattern is not None:
        out["sparse_infill_pattern"] = PATTERNS[infill.pattern]
    return out


def _support(support: Support) -> dict[str, str]:
    if support.shape is SupportShape.NONE:
        return {"enable_support": _OFF}
    return {
        "enable_support": _ON,
        "support_type": SUPPORTS[support.shape],
        "support_on_build_plate_only": _ON if support.bed_only else _OFF,
    }


def rules(given: Rules) -> dict[str, str]:
    """全体にも物体ごとにも掛ける設定。決めていないものは書かない。"""
    out: dict[str, str] = {}
    if given.layer is not None:
        out["layer_height"] = _number(settle(given.layer))
    if given.walls is not None:
        out["wall_loops"] = str(settle(given.walls))
    if given.infill is not None:
        out |= _infill(settle(given.infill))
    if given.support is not None:
        out |= _support(settle(given.support))
    if given.brim is not None:
        out["brim_type"] = BRIMS[settle(given.brim)]
    return out


def process(fdm: Fdm) -> dict[str, str]:
    """工程のプリセットに重ねる差。"""
    return {"curr_bed_type": SHEETS[settle(fdm.sheet)]} | rules(fdm.rules)


def machine(fdm: Fdm, nozzles: int) -> dict[str, list[str]]:
    """機械のプリセットに重ねる、ノズルの付け方。無いと CLI はスライスしない。"""
    volume = [_STANDARD_FLOW] * nozzles
    return {
        "extruder_nozzle_count": ["1"] * nozzles,
        "extruder_nozzle_diameter": [_number(settle(fdm.nozzle))] * nozzles,
        "extruder_nozzle_volume_type": volume,
        "extruder_nozzle_slot": [str(i) for i in range(nozzles)],
        "nozzle_volume_type": volume,
        "default_nozzle_volume_type": volume,
    }
