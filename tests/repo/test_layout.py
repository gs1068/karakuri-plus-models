from pathlib import Path

from karakuri.app.golden import GOLDEN, names
from karakuri.app.registry import models

ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT / "src" / "models"
BY_MODEL = ROOT / "tests" / "by_model"
GENERIC = ROOT / "tests" / "freecad"
MODEL_FILES = {"__init__.py", "spec.py", "parts.py"}
IGNORED = {"__pycache__"}


def _models() -> list[Path]:
    return sorted(p for p in MODELS.iterdir() if p.is_dir() and p.name not in IGNORED)


def test_モデルのディレクトリは同じ形() -> None:
    wrong = {
        m.name: sorted({p.name for p in m.iterdir() if p.name not in IGNORED} ^ MODEL_FILES)
        for m in _models()
    }
    assert not {k: v for k, v in wrong.items() if v}


def test_モデルの名前は小文字とアンダースコア() -> None:
    assert all(m.name.isidentifier() and m.name == m.name.lower() for m in _models())


def test_models_の直下にファイルを置かない() -> None:
    assert {p.name for p in MODELS.iterdir() if p.is_file()} == {"__init__.py"}


def _owner(test: Path, names: list[str]) -> str | None:
    """検査のファイル `test_<モデル>[_…].py` が属するモデル。無ければ None。"""
    stem = test.stem.removeprefix("test_")
    return next(
        (
            n
            for n in sorted(names, key=len, reverse=True)
            if stem == n or stem.startswith(f"{n}_")
        ),
        None,
    )


def test_モデルごとに検査がある() -> None:
    assert [m.name for m in _models() if not (BY_MODEL / f"test_{m.name}.py").exists()] == []


def test_無いモデルの検査を残さない() -> None:
    names = [m.name for m in _models()]
    assert [p.name for p in BY_MODEL.glob("test_*.py") if _owner(p, names) is None] == []


def test_モデルの検査は_by_model_に置く() -> None:
    names = [m.name for m in _models()]
    assert [p.name for p in GENERIC.glob("test_*.py") if _owner(p, names)] == []


def test_形の基準は部品のあるモデルだけ() -> None:
    assert sorted(p.stem for p in GOLDEN.glob("*.json")) == sorted(
        m for m in models() if names(m)
    )
