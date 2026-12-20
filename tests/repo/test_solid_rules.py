import ast
import re
import sys
from pathlib import Path

import pytest

from karakuri.app.cad import problems
from karakuri.app.registry import models, parts

ROOT = Path(__file__).resolve().parents[2]
DOMAIN = ROOT / "src" / "karakuri" / "domain"
SCRIPTS = ROOT / "src" / "karakuri" / "infra" / "freecad" / "scripts"
FREECAD_PYTHON = (3, 11)
FREECAD_MODULES = {"FreeCAD", "FreeCADGui", "Part", "Sketcher", "MeshPart", "Mesh", "Import"}
TOOL_WORDS = re.compile(
    r"FreeCAD|PartDesign|Sketcher|freecadcmd|FCStd|OpenCascade|OCCT|(?i:bambu)|CadQuery"
)


def _imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            found.add(node.module.split(".")[0])
    return found - {"__future__"}


def test_domain_に道具の名前を書かない() -> None:
    found = [
        f"{p.relative_to(ROOT)}: {m.group()}"
        for p in sorted(DOMAIN.rglob("*.py"))
        for m in TOOL_WORDS.finditer(p.read_text(encoding="utf-8"))
    ]
    assert not found


@pytest.mark.parametrize("path", sorted(SCRIPTS.glob("*.py")), ids=lambda p: p.name)
def test_FreeCAD_の中のスクリプトは_3_11_で読める(path: Path) -> None:
    ast.parse(path.read_text(encoding="utf-8"), feature_version=FREECAD_PYTHON)


@pytest.mark.parametrize("path", sorted(SCRIPTS.glob("*.py")), ids=lambda p: p.name)
def test_FreeCAD_の中のスクリプトは同梱のものだけ読む(path: Path) -> None:
    siblings = {p.stem for p in SCRIPTS.glob("*.py")}
    allowed = set(sys.stdlib_module_names) | FREECAD_MODULES | siblings
    assert _imports(path) - allowed == set()


def test_FreeCAD_の中のスクリプトはパッケージにしない() -> None:
    assert not (SCRIPTS / "__init__.py").exists()


@pytest.mark.parametrize("model", list(models()))
def test_モデルの部品は組める形(model: str) -> None:
    assert problems(parts(model)) == []
