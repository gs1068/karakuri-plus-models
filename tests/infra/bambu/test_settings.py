import itertools

import pytest

from karakuri.domain.make.fdm import (
    Brim,
    Fdm,
    Infill,
    InfillPattern,
    Material,
    Printer,
    Rules,
    Sheet,
    Support,
    SupportShape,
)
from karakuri.infra.bambu import presets, settings
from karakuri.infra.bambu.presets import Kind, UnknownKeyError


def _every_rules() -> list[Rules]:
    return [
        Rules(
            layer=0.16,
            walls=3,
            infill=Infill(20, pattern),
            support=Support(shape, bed_only=bed_only),
            brim=brim,
        )
        for pattern, shape, bed_only, brim in itertools.product(
            InfillPattern, SupportShape, (True, False), Brim
        )
    ]


@pytest.mark.parametrize(("printer", "material"), list(presets.SYSTEM))
def test_写した設定の名前は全部凍結した標準にある(printer: Printer, material: Material) -> None:
    names = presets.names(printer, material)
    for sheet, rules in itertools.product(Sheet, _every_rules()):
        fdm = Fdm(printer, 0.4, material, sheet, plates=(), rules=rules)
        presets.check_known(Kind.PROCESS, names.process, set(settings.process(fdm)))
        presets.check_known(Kind.MACHINE, names.machine, set(settings.machine(fdm, 2)))


def test_凍結した標準に無い鍵を書いたら止まる() -> None:
    names = next(iter(presets.SYSTEM.values()))
    with pytest.raises(UnknownKeyError, match="wall_loop"):
        presets.layered(Kind.PROCESS, names.process, {"wall_loop": "3"})


def test_決めていない条件は書かない() -> None:
    assert settings.rules(Rules()) == {}


def test_サポート無しは立てる形を書かない() -> None:
    assert settings.rules(Rules(support=Support(SupportShape.NONE))) == {"enable_support": "0"}


def test_標準と同じ値は差に数えない() -> None:
    names = next(iter(presets.SYSTEM.values()))
    standard = presets.read(Kind.PROCESS, names.process)["wall_loops"]
    diff = {"wall_loops": standard, "layer_height": "0.16"}
    assert presets.changed(Kind.PROCESS, names.process, diff) == ["layer_height"]


def test_凍結した標準はどれも小さい() -> None:
    sizes = {p.name: p.stat().st_size for p in presets.FROZEN.rglob("*.json")}
    assert sizes
    assert max(sizes.values()) < 128 * 1024


def test_全部の組み合わせの標準が凍結してある() -> None:
    for names in presets.SYSTEM.values():
        for kind in Kind:
            assert (presets.FROZEN / kind / f"{names.of(kind)}.json").is_file()
