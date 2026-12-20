"""macOS のアプリで 1 つだけ開く（窓は 1 つまで）。開いていれば終わらせてから開く。"""

import os
import subprocess
import time
from pathlib import Path
from typing import Final

QUIT_WAIT: Final = 5.0
"""quit で終わるのを待つ秒数。過ぎたら保存の確かめを出していると見る。"""
QUIT_SEND: Final = 3
"""quit の返事を待つ秒数。確かめを出したアプリは返事をせず、既定では 2 分待たされる。"""
POLL: Final = 0.5


class StillRunningError(RuntimeError):
    """アプリが終わらない。"""


def _running(app: Path) -> bool:
    out = subprocess.run(
        ["osascript", "-e", f'application "{app.stem}" is running'],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return out.strip() == "true"


def _wait_gone(app: Path, seconds: float) -> bool:
    deadline = time.monotonic() + seconds
    while _running(app):
        if time.monotonic() > deadline:
            return False
        time.sleep(POLL)
    return True


def _quit(app: Path, *, discard: bool) -> None:
    subprocess.run(
        [
            "osascript",
            *("-e", f"with timeout of {QUIT_SEND} seconds"),
            *("-e", f'quit app "{app.stem}"'),
            *("-e", "end timeout"),
        ],
        capture_output=True,
        check=False,
    )
    if _wait_gone(app, QUIT_WAIT):
        return
    if not discard:
        msg = f"{app.stem} が終わらない。保存の確かめに答えてから、もう一度開く"
        raise StillRunningError(msg)
    # 作り直せるファイルしか開かないアプリは、確かめに答えず止める
    subprocess.run(["pkill", "-KILL", "-f", str(app / "Contents" / "MacOS")], check=False)
    if not _wait_gone(app, QUIT_WAIT):
        msg = f"{app.stem} を止められない"
        raise StillRunningError(msg)


def reopen(app: Path, file: Path, *, discard: bool = False) -> None:
    """`app` を終わらせてから `file` だけを開く。開いたら待たずに戻る。"""
    if _running(app):
        _quit(app, discard=discard)
    subprocess.run(["open", "-a", str(app), str(file)], check=True)


def relaunch(app: Path, args: list[str], env: dict[str, str]) -> None:
    """`app` を終わらせてから、本体を引数つきで起動する。待たずに戻る。"""
    if _running(app):
        _quit(app, discard=True)
    subprocess.Popen(
        [str(app / "Contents" / "MacOS" / app.stem), *args],
        env={**os.environ, **env},
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
