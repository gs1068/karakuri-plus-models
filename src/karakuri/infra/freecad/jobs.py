"""組む手順を `build/<モデル>/job/` に書き、freecadcmd に渡す。"""

import hashlib
import os
import subprocess
from collections.abc import Iterable
from pathlib import Path
from typing import Final

from karakuri.domain.solid.recipe import Recipe
from karakuri.domain.solid.scene import Scene
from karakuri.domain.solid.tagged import to_json

SCRIPT: Final = Path(__file__).resolve().parent / "scripts" / "main.py"
APP: Final = Path(os.environ.get("FREECAD_APP", "/Applications/FreeCAD.app"))
FREECADCMD: Final = APP / "Contents" / "Resources" / "bin" / "freecadcmd"
RESULTS: Final = ("build.log", "fingerprint.json")
"""FreeCAD が書く記録。組む前に消す（前の記録で通ったと読まない）。"""


STAMP: Final = "inputs.sha256"
"""組んだときの入力（手順・FreeCAD 側のスクリプト・FreeCAD の版）の指紋。同じなら組み直さない。"""


def _stamp(texts: dict[str, str]) -> str:
    h = hashlib.sha256()
    for name, text in sorted(texts.items()):
        h.update(name.encode() + b"\0" + text.encode() + b"\0")
    for path in sorted(SCRIPT.parent.glob("*.py")):
        h.update(path.name.encode() + b"\0" + path.read_bytes() + b"\0")
    plist = APP / "Contents" / "Info.plist"
    h.update(plist.read_bytes() if plist.exists() else b"")
    return h.hexdigest()


def _passed(out: Path) -> bool:
    """前に組んで通ったか（記録が終わりまであり、止まった・干渉が無く、指紋がある）。"""
    log = out / "build.log"
    if not log.exists() or not (out / "fingerprint.json").exists():
        return False
    lines = log.read_text(encoding="utf-8").splitlines()
    return (
        bool(lines)
        and lines[-1] == "終わり"
        and not any("止まった" in x or "干渉" in x for x in lines)
    )


def write(out: Path, recipes: Iterable[Recipe], scene: Scene | None) -> bool:
    """`out/job/` を手順だけにする。入力が前に通ったときと同じなら何もせず False。"""
    items: list[Recipe | Scene] = [*recipes, *([scene] if scene else [])]
    texts = {f"{data.name}.json": to_json(data) for data in items}
    stamp = _stamp(texts)
    previous = out / STAMP
    if previous.exists() and previous.read_text(encoding="utf-8") == stamp and _passed(out):
        return False
    job = out / "job"
    job.mkdir(parents=True, exist_ok=True)
    for old in job.glob("*.json"):
        old.unlink()
    for name in RESULTS:
        (out / name).unlink(missing_ok=True)
    for name, text in texts.items():
        (job / name).write_text(text, encoding="utf-8")
    previous.write_text(stamp, encoding="utf-8")
    return True


def write_list(path: Path, outs: Iterable[Path]) -> None:
    """組むディレクトリの並び（`KARAKURI_JOBS`）。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.with_suffix(".log").unlink(missing_ok=True)
    path.write_text("".join(f"{o.resolve()}\n" for o in outs), encoding="utf-8")


def run(jobs: Path) -> None:
    """Freecadcmd で組む。結果は各ディレクトリの `build.log`。"""
    subprocess.run(
        [str(FREECADCMD), str(SCRIPT)],
        env={**os.environ, "KARAKURI_JOBS": str(jobs.resolve())},
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )
