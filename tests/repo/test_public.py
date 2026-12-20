import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
HOME = re.compile(r"/(Users|home)/[^/\s]+/")
ALLOWED_EMAILS = {"noreply@anthropic.com"}


def _files() -> list[Path]:
    out = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return [ROOT / p for p in out.splitlines() if (ROOT / p).is_file()]


def _text(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return None


def test_メールアドレスを置かない() -> None:
    found = [
        f"{p.relative_to(ROOT)}: {m}"
        for p in _files()
        if (t := _text(p)) is not None
        for m in EMAIL.findall(t)
        if m not in ALLOWED_EMAILS
    ]
    assert not found


def test_手元のパスを置かない() -> None:
    found = [
        str(p.relative_to(ROOT))
        for p in _files()
        if (t := _text(p)) is not None and HOME.search(t)
    ]
    assert not found


def test_入口は_Taskfile_だけ() -> None:
    assert not [p for p in _files() if p.suffix == ".sh"]
