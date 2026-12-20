import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOMAIN = ROOT / "src" / "karakuri" / "domain"

TOOL_NAMES = re.compile(
    r"bambu|\bbbl\b|\b(x1c|x1e|x2d|h2d|h2s|p1s|p1p|a1)\b|orca|prusa|\bcura\b|gcode",
    re.IGNORECASE,
)


def test_domain_に道具の名前を書かない() -> None:
    found = [
        f"{p.relative_to(ROOT)}: {m.group()}"
        for p in sorted(DOMAIN.rglob("*.py"))
        for m in TOOL_NAMES.finditer(p.read_text(encoding="utf-8"))
    ]
    assert not found
