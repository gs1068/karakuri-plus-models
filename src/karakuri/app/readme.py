"""README の台帳を書く（task readme）。モデルごとに絵を撮り、刷る時間と重さを `docs/models/` に写す。

README は `docs/models/` と値から作る。手で直さない（`tests/repo/test_readme.py` が止める）。
"""

from __future__ import annotations

import hashlib
import json
import math
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Final

import numpy as np
import trimesh
from scipy.spatial.transform import Rotation

from karakuri.app.cad import BUILD
from karakuri.app.print_model import SUMMARY
from karakuri.app.registry import make, models, opens, parts
from karakuri.domain.make.fdm import Fdm
from karakuri.domain.make.given import settle
from karakuri.domain.solid.scene import Placed
from karakuri.infra.render.studio import Piece, shoot

ROOT: Final = Path(__file__).resolve().parents[3]
README: Final = ROOT / "README.md"
DOCS: Final = ROOT / "docs" / "models"
GAP: Final = 20.0
"""mm。組み上がりの無いモデルの部品を並べて撮るときの間。"""
COLUMNS: Final = 2
"""台帳の 1 行に並べるモデルの数。"""
PRESETS: Final = "src/karakuri/infra/bambu/presets"
LICENSES: Final = "".join(
    f"- {line}\n"
    for line in (
        "道具（下の 2 つ以外）: [MIT](LICENSE)",
        "モデル（`src/models/`・`docs/models/` と、そこから作る STL・STEP・3MF）: "
        "[CC BY-NC-SA 4.0](LICENSE-MODELS)。個人での利用と改造は自由、商用は不可",
        f"Bambu Studio の標準プリセット（`{PRESETS}/`）: [AGPL-3.0]({PRESETS}/NOTICE)",
    )
)


@dataclass(frozen=True, slots=True)
class Card:
    """台帳の 1 枚。"""

    model: str
    title: str
    summary: str
    material: str
    seconds: float
    grams: float
    pieces: int
    open: int
    """未決（【TBD】）の数。"""


def _stamp(stls: list[Path]) -> str:
    h = hashlib.sha256()
    for p in stls:
        h.update(p.name.encode() + b"\0" + p.read_bytes())
    return h.hexdigest()


def _matrix(placed: Placed) -> tuple[tuple[float, ...], ...]:
    m = np.eye(4)
    if placed.rotation is not None:
        r = placed.rotation
        axis = np.array([r.axis.x, r.axis.y, r.axis.z])
        turn = axis / np.linalg.norm(axis) * math.radians(r.degrees)
        m[:3, :3] = Rotation.from_rotvec(turn).as_matrix()
    m[:3, 3] = [placed.at.x, placed.at.y, placed.at.z]
    return tuple(tuple(float(v) for v in row) for row in m)


def pieces(model: str, build: Path = BUILD) -> list[Piece]:
    """撮る部品。組み上がりがあればその置き方で、無ければ横に並べる。"""
    p = parts(model)
    if p.scene is not None:
        placed = [t for t in p.scene.things if isinstance(t, Placed)]
        return [Piece(build / model / f"{t.part}.stl", _matrix(t)) for t in placed]
    found, x = [], 0.0
    for r in p.recipes:
        stl = build / model / f"{r.name}.stl"
        lo, hi = trimesh.load_mesh(stl).bounds
        move = np.eye(4)
        move[0, 3] = x - lo[0]
        found.append(Piece(stl, tuple(tuple(float(v) for v in row) for row in move)))
        x += hi[0] - lo[0] + GAP
    return found


def collect(model: str, build: Path = BUILD, docs: Path = DOCS) -> None:
    """`build/` から絵と刷る時間・重さを `docs/models/` に写す。部品が変わったときだけ撮り直す。"""
    shots = pieces(model, build)
    stamp = _stamp([s.stl for s in shots])
    record = docs / f"{model}.json"
    image = docs / f"{model}.jpg"
    old = json.loads(record.read_text(encoding="utf-8")) if record.exists() else {}
    if old.get("stamp") != stamp or not image.exists():
        shoot(shots, image)
    printed = json.loads((build / model / SUMMARY).read_text(encoding="utf-8"))
    data = {"stamp": stamp, **printed}
    record.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def card(model: str, docs: Path = DOCS) -> Card:
    """値と `docs/models/` からの 1 枚。"""
    m = models()[model]
    method = make(model)
    material = str(settle(method.material)).upper() if isinstance(method, Fdm) else "—"
    printed = json.loads((docs / f"{model}.json").read_text(encoding="utf-8"))
    return Card(
        model,
        m.title,
        m.summary,
        material,
        float(printed["seconds"]),
        float(printed["grams"]),
        len(parts(model).recipes),
        len(opens(model)),
    )


def listed() -> list[str]:
    """台帳に載せるモデル（部品のあるもの）。"""
    return [m for m in models() if parts(m).recipes]


def _cell(c: Card) -> str:
    hours, minutes = divmod(round(c.seconds / 60), 60)
    state = "設計中" if c.open else "刷れる"
    return (
        f'<td width="50%" valign="top">\n'
        f'<img src="docs/models/{c.model}.jpg" alt="{c.title}">\n\n'
        f"**{c.title}**<br>\n"
        f"<sub>{c.summary}</sub>\n\n"
        f"`{c.material}` `{hours} h {minutes:02d} m` `{c.grams:.0f} g` `部品 {c.pieces}` `{state}`\n"
        f"</td>"
    )


def text(cards: list[Card]) -> str:
    """README の全文。"""
    rows = []
    for i in range(0, len(cards), COLUMNS):
        cells = [_cell(c) for c in cards[i : i + COLUMNS]]
        rows.append("<tr>\n" + "\n".join(cells) + "\n</tr>")
    table = "<table>\n" + "\n".join(rows) + "\n</table>" if rows else "まだ無い。"
    return f"""<div align="center">

# KARAKURI + models

寸法と判断をコードに置き、形・強度の検査・刷る条件までを生成する 3D モデルの棚

</div>

## モデル

{table}

<sub>時間と重さは Bambu Studio のスライスの見積もり。絵は形のデータから撮ったもので、写真ではない。</sub>

## 作り方

```bash
task setup                  # 依存を入れる
task cad -- <モデル>        # FreeCAD で形を組む（build/<モデル>/ に STL・STEP・FCStd）
task strength -- <モデル>   # 掛けて使う部品の強度
task print -- <モデル>      # 刷る条件の入った 3MF と .gcode.3mf
task readme                 # この台帳を書き直す
```

1 モデルは `src/models/<名前>/` の `spec.py`（値と判断）と `parts.py`（形）。
共通の道具は `src/karakuri/`、外の物の公式寸法は `src/catalog/` にある。

## ライセンス

{LICENSES}"""


def main() -> None:
    """全部のモデルを写して README を書く。"""
    DOCS.mkdir(parents=True, exist_ok=True)
    names = listed()
    for model in names:
        collect(model)
    for stale in DOCS.glob("*"):
        if stale.stem not in names:
            stale.unlink() if stale.is_file() else shutil.rmtree(stale)
    README.write_text(text([card(m) for m in names]), encoding="utf-8")
    print(README.relative_to(ROOT))


if __name__ == "__main__":
    main()
