"""組んだ形の指紋を基準にする（task golden:update）。使用者が形の変化を認めたときだけ打つ。"""

import json
from pathlib import Path
from typing import Final

from karakuri.app.cad import BUILD
from karakuri.app.registry import models, parts

GOLDEN: Final = Path(__file__).resolve().parents[3] / "tests" / "golden"


def names(model: str) -> set[str]:
    """指紋が揃うべき名前（部品と組み上がり）。"""
    p = parts(model)
    return {r.name for r in p.recipes} | ({p.scene.name} if p.scene else set())


def update(build: Path = BUILD, golden: Path = GOLDEN) -> list[Path]:
    """部品のあるモデルの指紋を写す。揃っていなければ止める。"""
    written = []
    for model in models():
        if not (want := names(model)):
            continue
        prints = json.loads((build / model / "fingerprint.json").read_text(encoding="utf-8"))
        if set(prints) != want:
            msg = f"{model}: 指紋が揃っていない（{sorted(want - set(prints))}）"
            raise RuntimeError(msg)
        golden.mkdir(parents=True, exist_ok=True)
        path = golden / f"{model}.json"
        path.write_text(
            json.dumps(prints, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        written.append(path)
    return written


if __name__ == "__main__":
    for written_path in update():
        print(written_path.name)
