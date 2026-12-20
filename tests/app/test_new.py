import ast
from pathlib import Path

import pytest

from karakuri.app.new import create
from repo.test_layout import MODEL_FILES


def test_ひな形はモデルの形に揃っている(tmp_path: Path) -> None:
    target = create("desk_hook", "机のフック", root=tmp_path)
    assert {p.name for p in target.iterdir()} == MODEL_FILES
    assert 'title="机のフック"' in (target / "spec.py").read_text(encoding="utf-8")
    for f in target.glob("*.py"):
        ast.parse(f.read_text(encoding="utf-8"))


@pytest.mark.parametrize("name", ["Desk", "desk-hook", "1st"])
def test_名前の形を止める(tmp_path: Path, name: str) -> None:
    with pytest.raises(ValueError, match="小文字"):
        create(name, "x", root=tmp_path)


def test_あるものを上書きしない(tmp_path: Path) -> None:
    create("desk_hook", "x", root=tmp_path)
    with pytest.raises(FileExistsError):
        create("desk_hook", "x", root=tmp_path)
