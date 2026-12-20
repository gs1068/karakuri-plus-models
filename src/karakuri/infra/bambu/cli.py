"""Bambu Studio の CLI を回す。"""

import json
import os
import subprocess
from collections.abc import Sequence
from pathlib import Path
from typing import Final

APP: Final = Path(os.environ.get("BAMBU_STUDIO_APP", "/Applications/BambuStudio.app"))
EXE: Final = APP / "Contents" / "MacOS" / "BambuStudio"
PROFILES: Final = APP / "Contents" / "Resources" / "profiles" / "BBL"
RESULT: Final = "result.json"
LOG: Final = "bambu.log"


class SlicerError(RuntimeError):
    """CLI が止まった。"""


def run(args: Sequence[str], work: Path) -> dict[str, object]:
    """`work` で CLI を回し、`result.json` を返す。"""
    work.mkdir(parents=True, exist_ok=True)
    result = work / RESULT
    result.unlink(missing_ok=True)
    with (work / LOG).open("a", encoding="utf-8") as log:
        done = subprocess.run(
            [str(EXE), *args, "--outputdir", str(work)],
            cwd=work,
            stdout=log,
            stderr=subprocess.STDOUT,
            check=False,
        )
    found: dict[str, object] = (
        json.loads(result.read_text(encoding="utf-8")) if result.exists() else {}
    )
    # 止まっても終了コード 0 を返すことがある
    code = found.get("return_code", None if done.returncode else "result.json が無い")
    if done.returncode or code:
        msg = (
            f"CLI が止まった（終了 {done.returncode}・結果 {code}）: "
            f"{found.get('error_string')}（{work / LOG}）"
        )
        raise SlicerError(msg)
    return found
