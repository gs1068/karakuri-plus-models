import sys
import types
from collections.abc import Iterator
from pathlib import Path

import pytest

from karakuri.app import print_model
from karakuri.app.new import create
from karakuri.app.registry import make
from karakuri.domain.make.fdm import Fdm


@pytest.fixture
def model(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[str]:
    package = types.ModuleType("models")
    package.__path__ = [str(tmp_path)]
    monkeypatch.setitem(sys.modules, "models", package)
    create("desk_hook", "机のフック", root=tmp_path)
    yield "desk_hook"
    for name in [n for n in sys.modules if n.startswith("models.desk_hook")]:
        del sys.modules[name]


def test_ひな形は製法を出す(model: str) -> None:
    assert isinstance(make(model), Fdm)


def test_ひな形は未決を並べて作らない(model: str, tmp_path: Path) -> None:
    assert print_model.main([model], build=tmp_path / "build") == 1
    assert len([b for b in print_model.blockers(model) if b.startswith("【TBD】")]) == 3
