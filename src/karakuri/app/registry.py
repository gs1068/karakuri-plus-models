"""リポジトリにあるモデルと値を集める。"""

import ast
import importlib
import inspect
import pkgutil
from collections.abc import Iterator
from dataclasses import dataclass
from types import ModuleType
from typing import Final

from karakuri.domain.decision import Choice, Entry, Fact, Open
from karakuri.domain.figure import Figure
from karakuri.domain.make.fdm import Fdm
from karakuri.domain.make.given import entries_in
from karakuri.domain.make.metal import Metal
from karakuri.domain.make.method import Make
from karakuri.domain.model import Model
from karakuri.domain.solid.recipe import Recipe
from karakuri.domain.solid.scene import Scene

PACKAGES: Final = ("catalog", "models")


@dataclass(frozen=True, slots=True)
class Found:
    """見つけた値。"""

    module: str
    name: str
    entry: Entry

    @property
    def where(self) -> str:
        """モジュールと名前。"""
        return f"{self.module}.{self.name}"


def _walk(package: str) -> Iterator[ModuleType]:
    root = importlib.import_module(package)
    yield root
    for info in pkgutil.walk_packages(root.__path__, f"{package}."):
        yield importlib.import_module(info.name)


def _imported(m: ModuleType) -> set[str]:
    """モジュールが外から読み込んだ名前。値はそれを置いたモジュールで数える。"""
    try:
        source = inspect.getsource(m)
    except OSError, TypeError:
        return set()
    return {
        alias.asname or alias.name
        for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.ImportFrom)
        for alias in node.names
    }


def in_module(m: ModuleType) -> list[Found]:
    """1 モジュールの値。外に置いた値は名前で、中に直に書いた値は道で。読み込んだ値は数えない。"""
    imported = _imported(m)
    top = {
        name: v
        for name, v in vars(m).items()
        if isinstance(v, Fact | Choice | Open) and name not in imported
    }
    seen = {id(v) for v in top.values()}
    nested = [
        Found(m.__name__, where, e)
        for name, v in sorted(vars(m).items())
        if name not in top and name not in imported and not name.startswith("_")
        for where, e in entries_in(v, name)
        if id(e) not in seen
    ]
    return [Found(m.__name__, n, v) for n, v in sorted(top.items())] + nested


def entries(packages: tuple[str, ...] = PACKAGES) -> list[Found]:
    """値の型で置かれた名前を全部。条件や部品の中に直に書いたものも辿る。

    外に置いた値を中に持つ条件（`MAKE.nozzle` が `workshop.NOZZLE` など）は、置いた所で一度だけ数える。
    """
    found = [f for p in packages for m in _walk(p) for f in in_module(m)]
    placed = {id(f.entry) for f in found if "." not in f.name}
    seen: set[int] = set()
    once = []
    for f in found:
        if "." in f.name and (id(f.entry) in placed or id(f.entry) in seen):
            continue
        seen.add(id(f.entry))
        once.append(f)
    return once


def models(package: str = "models") -> dict[str, Model]:
    """モデルの名前と名札。"""
    root = importlib.import_module(package)
    found: dict[str, Model] = {}
    for info in pkgutil.iter_modules(root.__path__):
        spec = importlib.import_module(f"{package}.{info.name}.spec")
        model = getattr(spec, "MODEL", None)
        if not isinstance(model, Model):
            msg = f"{package}.{info.name}.spec に MODEL が無い"
            raise TypeError(msg)
        found[info.name] = model
    return found


def opens(model: str | None = None) -> list[Found]:
    """未決。`model` を渡せばそのモデルの分だけ。"""
    prefix = "" if model is None else f"models.{model}."
    return [f for f in entries() if isinstance(f.entry, Open) and f.module.startswith(prefix)]


MAKE: Final = "MAKE"
"""`models.<名前>.spec` に置く製法の名前。"""


def make(model: str, package: str = "models") -> Make:
    """モデルの製法と作る条件。"""
    spec = importlib.import_module(f"{package}.{model}.spec")
    found = getattr(spec, MAKE, None)
    if not isinstance(found, Fdm | Metal):
        msg = f"{package}.{model}.spec に {MAKE} が無い"
        raise LookupError(msg)
    return found


@dataclass(frozen=True, slots=True)
class Parts:
    """モデルの `parts.py` の中身。"""

    recipes: tuple[Recipe, ...]
    scene: Scene | None
    usage: Figure | None = None


def parts(model: str, package: str = "models") -> Parts:
    """`PARTS`（Recipe の並び）と `SCENE`（任意）と `USAGE`（使い方の図・任意）。"""
    mod = importlib.import_module(f"{package}.{model}.parts")
    if not hasattr(mod, "PARTS"):
        msg = f"{package}.{model}.parts に PARTS が無い"
        raise TypeError(msg)
    recipes = tuple(mod.PARTS)
    scene = mod.SCENE if hasattr(mod, "SCENE") else None
    usage = getattr(mod, "USAGE", None)
    if (
        not all(isinstance(r, Recipe) for r in recipes)
        or not isinstance(scene, Scene | None)
        or not isinstance(usage, Figure | None)
    ):
        msg = f"{package}.{model}.parts の PARTS は Recipe の並び、SCENE は Scene、USAGE は Figure"
        raise TypeError(msg)
    return Parts(recipes, scene, usage)
