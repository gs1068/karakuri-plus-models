import types

from karakuri.app.registry import entries, in_module, models
from karakuri.domain.decision import Open, problems
from karakuri.domain.make.fdm import Fdm, Printer


def test_リポジトリの値は全部成り立つ() -> None:
    assert [p for f in entries() for p in problems(f.where, f.entry)] == []


def test_モデルは全部名札を持つ() -> None:
    assert all(m.title for m in models().values())


def test_条件の中に直に書いた未決も拾う() -> None:
    shared = Open("外に置いた未決")
    m = types.ModuleType("models.fake.spec")
    m.__dict__["NOZZLE"] = shared
    m.__dict__["MAKE"] = Fdm(
        printer=Printer.DUAL_NOZZLE,
        nozzle=shared,
        material=Open("中の未決"),
        sheet=shared,
        plates=(),
    )
    found = [(f.name, f.entry.why) for f in in_module(m) if isinstance(f.entry, Open)]
    assert found == [("NOZZLE", "外に置いた未決"), ("MAKE.material", "中の未決")]


def test_値はそれを置いたモジュールで一度だけ数える() -> None:
    found = entries()
    assert len({id(f.entry) for f in found}) == len(found)
