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
from typing import TYPE_CHECKING, Final

import numpy as np
import trimesh
from PIL import Image
from scipy.spatial.transform import Rotation

from karakuri.app.cad import BUILD
from karakuri.app.print_model import SUMMARY
from karakuri.app.registry import make, models, opens, parts
from karakuri.domain.make.fdm import Fdm
from karakuri.domain.make.given import settle
from karakuri.domain.solid.scene import Placed
from karakuri.domain.solid.space import Vec3
from karakuri.infra.render.figure import draw

if TYPE_CHECKING:
    from karakuri.infra.render.studio import Piece

ROOT: Final = Path(__file__).resolve().parents[3]
README: Final = ROOT / "README.md"
DOCS: Final = ROOT / "docs" / "models"
USAGE: Final = "usage.jpg"
"""使い方の図（無ければ部品の絵の写し）。"""
PARTS: Final = "parts.jpg"
THUMB: Final = "thumb.jpg"
"""台帳の小さな絵（部品の絵を縮めたもの。使い方の図は縮めると読めない）。"""
RECORD: Final = "print.json"
PAGE: Final = "README.md"
THUMB_WIDTH: Final = 240
"""px。"""
GAP: Final = 20.0
"""mm。組み上がりの無いモデルの部品を並べて撮るときの間。"""
OTHER: Final = "その他"
"""分類の無いモデルの見出し。"""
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
    """台帳の 1 行とモデルのページ。"""

    model: str
    title: str
    summary: str
    category: str
    fits: tuple[str, ...]
    material: str
    seconds: float
    grams: float
    pieces: int
    open: int
    """未決（【TBD】）の数。"""

    @property
    def time(self) -> str:
        """刷る時間。"""
        hours, minutes = divmod(round(self.seconds / 60), 60)
        return f"{hours}&nbsp;h&nbsp;{minutes:02d}&nbsp;m"

    @property
    def state(self) -> str:
        """印刷できるか。"""
        return "設計中" if self.open else "印刷できる"


def _stamp(stls: list[Path], extra: str) -> str:
    h = hashlib.sha256(extra.encode())
    for p in stls:
        h.update(p.name.encode() + b"\0" + p.read_bytes())
    return h.hexdigest()


def _vec(v: Vec3) -> np.ndarray:
    return np.array([v.x, v.y, v.z])


def _placed(t: Placed, build: Path) -> trimesh.Trimesh:
    m = trimesh.load_mesh(build / f"{t.part}.stl")
    move = np.eye(4)
    if t.rotation is not None:
        axis = _vec(t.rotation.axis)
        turn = axis / np.linalg.norm(axis) * math.radians(t.rotation.degrees)
        move[:3, :3] = Rotation.from_rotvec(turn).as_matrix()
    move[:3, 3] = _vec(t.at)
    m.apply_transform(move)
    return m


def shots(model: str, build: Path = BUILD) -> list[Piece]:
    """部品の写真風の絵に撮る物。組み上がりがあればその置き方で、無ければ横に並べる。"""
    from karakuri.infra.render.studio import Piece  # noqa: PLC0415  Mitsuba は読むだけで LLVM の初期化を出力する

    p = parts(model)
    out = build / model
    if p.scene is None:
        found, x = [], 0.0
        for r in p.recipes:
            m = trimesh.load_mesh(out / f"{r.name}.stl")
            m.apply_translation([x - m.bounds[0][0], 0.0, 0.0])
            found.append(Piece(m))
            x += m.extents[0] + GAP
        return found
    return [Piece(_placed(t, out)) for t in p.scene.things if isinstance(t, Placed)]


def collect(model: str, build: Path = BUILD, docs: Path = DOCS) -> None:
    """`build/` から絵と刷る時間・重さを `docs/models/<モデル>/` に写す。形が変わったときだけ撮り直す。"""
    p = parts(model)
    stls = [build / model / f"{r.name}.stl" for r in p.recipes]
    stamp = _stamp(stls, repr(p.usage))
    here = docs / model
    here.mkdir(parents=True, exist_ok=True)
    record = here / RECORD
    old = json.loads(record.read_text(encoding="utf-8")) if record.exists() else {}
    if old.get("stamp") != stamp or not all((here / n).exists() for n in (USAGE, PARTS, THUMB)):
        from karakuri.infra.render.studio import shoot  # noqa: PLC0415  撮るときだけ Mitsuba を読む

        shoot(shots(model, build), here / PARTS)
        if p.usage is not None:
            draw(p.usage, here / USAGE)
        else:
            shutil.copyfile(here / PARTS, here / USAGE)
        with Image.open(here / PARTS) as image:
            image.thumbnail((THUMB_WIDTH, THUMB_WIDTH * 2))
            image.save(here / THUMB, quality=85)
    printed = json.loads((build / model / SUMMARY).read_text(encoding="utf-8"))
    data = {"stamp": stamp, **printed}
    record.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def card(model: str, docs: Path = DOCS) -> Card:
    """値と `docs/models/<モデル>/` からの 1 枚。"""
    m = models()[model]
    method = make(model)
    material = str(settle(method.material)).upper() if isinstance(method, Fdm) else "—"
    printed = json.loads((docs / model / RECORD).read_text(encoding="utf-8"))
    return Card(
        model,
        m.title,
        m.summary,
        m.category or OTHER,
        m.fits,
        material,
        float(printed["seconds"]),
        float(printed["grams"]),
        len(parts(model).recipes),
        len(opens(model)),
    )


def listed() -> list[str]:
    """台帳に載せるモデル（部品のあるもの）。"""
    return [m for m in models() if parts(m).recipes]


def _row(c: Card) -> str:
    link = f"docs/models/{c.model}/"
    thumb = f'<a href="{link}"><img src="{link}{THUMB}" width="120" alt="{c.title}"></a>'
    fits = "<br>".join(c.fits) or "—"
    made = "<br>".join((c.material, c.time, f"{c.grams:.0f}&nbsp;g"))
    return (
        f"| {thumb} | **[{c.title}]({link})** `{c.state}`<br><sub>{c.summary}</sub> "
        f"| {fits} | {made} |"
    )


def ledger(cards: list[Card]) -> str:
    """README の全文。分類ごとに 1 行 1 モデルの表。"""
    sections = []
    for category in dict.fromkeys(c.category for c in sorted(cards, key=lambda c: c.category)):
        rows = "\n".join(_row(c) for c in cards if c.category == category)
        sections.append(
            f"### {category}\n\n| | モデル | 対応機種 | 印刷 |\n|:-:|---|---|:-:|\n{rows}\n"
        )
    body = "\n".join(sections) or "まだ無い。\n"
    return f"""<div align="center">

# KARAKURI + models

寸法と判断をコードに置き、形・強度の検査・刷る条件までを生成する 3D モデルの棚

</div>

## 台帳

名前を押すと、使い方の図・部品の絵・印刷の条件が見られる。

{body}
<sub>印刷の時間と重さは Bambu Studio のスライスの見積もり。
図と絵は形のデータから描いたもので、写真ではない。</sub>

## 作り方

```bash
task setup                  # 依存を入れる
task cad -- <モデル>        # FreeCAD で形を組む（build/<モデル>/ に STL・STEP・FCStd）
task strength -- <モデル>   # 掛けて使う部品の強度
task print -- <モデル>      # 刷る条件の入った 3MF と .gcode.3mf
task readme                 # この台帳とモデルのページを書き直す
```

1 モデルは `src/models/<名前>/` の `spec.py`（値と判断）と `parts.py`（形）。
共通の道具は `src/karakuri/`、外の物の公式寸法は `src/catalog/` にある。

## ライセンス

{LICENSES}"""


def page(c: Card) -> str:
    """モデルのページの全文。"""
    fits = "".join(f"- {f}\n" for f in c.fits) or "- —\n"
    return f"""[← 台帳](../../../README.md)

# {c.title}

{c.summary}

<img src="{USAGE}" alt="{c.title}の使い方">

## 対応機種

{fits}
## 部品

<img src="{PARTS}" alt="{c.title}の部品">

| 素材 | 時間 | 重さ | 部品 | 状態 |
|:-:|:-:|:-:|:-:|:-:|
| {c.material} | {c.time} | {c.grams:.0f}&nbsp;g | {c.pieces} | {c.state} |

## 作り方

```bash
task cad -- {c.model}
task print -- {c.model}
```

形と値は [`src/models/{c.model}/`](../../../src/models/{c.model}/)。

<sub>モデルは [CC BY-NC-SA 4.0](../../../LICENSE-MODELS)。個人での利用と改造は自由、商用は不可。</sub>
"""


def main() -> None:
    """全部のモデルを写して、README とモデルのページを書く。"""
    DOCS.mkdir(parents=True, exist_ok=True)
    names = listed()
    for model in names:
        collect(model)
    for stale in DOCS.iterdir():
        if stale.name not in names:
            stale.unlink() if stale.is_file() else shutil.rmtree(stale)
    cards = [card(m) for m in names]
    for c in cards:
        (DOCS / c.model / PAGE).write_text(page(c), encoding="utf-8")
    README.write_text(ledger(cards), encoding="utf-8")
    print(README.relative_to(ROOT))


if __name__ == "__main__":
    main()
