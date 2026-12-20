"""MakerWorld に載せる一式を出す（task makerworld -- <モデル>）。

印刷条件入りの 3MF・STL・STEP・英語の説明・4:3 に切り抜いた実物の写真を
`build/<モデル>/makerworld/` にそろえる。
投稿は MakerWorld のフォームから手で行う（公式の API が無い）。
"""

from __future__ import annotations

import importlib
import shutil
import subprocess
import sys
from html import escape
from pathlib import Path
from typing import Final

from PIL import Image, ImageOps

from karakuri.app.cad import BUILD
from karakuri.app.readme import DOCS, Card, card
from karakuri.app.registry import make, parts
from karakuri.domain.listing import Listing
from karakuri.domain.make.fdm import Fdm, Support
from karakuri.domain.make.given import settle

KIT: Final = "makerworld"
PHOTOS: Final = "photos"
"""`docs/models/<モデル>/photos/` に置く実物の写真。名前の順に並べ、最初の 1 枚をカバーにする。"""
IMAGES: Final = {".jpg", ".jpeg", ".png"}
PHOTOS_MIN: Final = 4
"""カバーと、別の角度の 3 枚。"""
COVER: Final = (1600, 1200)
"""px。4:3（Web とアプリのカバー・画像）。"""
TALL: Final = (1200, 1600)
"""px。3:4（アプリで大きく出るカバー）。"""
SIZE_MAX: Final = 200 * 1024 * 1024
"""B。印刷条件入りの 3MF の上限。"""
REPO: Final = "https://github.com/gs1068/karakuri-plus-models"
LICENSE: Final = "CC BY-NC-SA 4.0"


def listing(model: str, package: str = "models") -> Listing:
    """`spec.py` の `LISTING`。"""
    found = getattr(importlib.import_module(f"{package}.{model}.spec"), "LISTING", None)
    if not isinstance(found, Listing):
        msg = f"{package}.{model}.spec に LISTING が無い"
        raise LookupError(msg)
    return found


SHEETS: Final = {"textured_pei": "Textured PEI"}
SUPPORTS: Final = {"tree": "Tree", "grid": "Grid", "none": "None"}


def _settings(model: str) -> list[str]:
    method = make(model)
    if not isinstance(method, Fdm):
        return []
    sheet = str(settle(method.sheet))
    return [
        f"Material: {str(settle(method.material)).upper()}",
        f"Nozzle: {settle(method.nozzle):g} mm",
        f"Build plate: {SHEETS.get(sheet, sheet)}",
        f"Supports: {_support_text(model)}",
        "Orientation and placement are set in the 3MF. Keep them as they are.",
    ]


WARPS: Final = {"abs"}
"""囲いの無いプリンターでは反りやすい素材。"""
OPEN_FRAME: Final = ("A1 mini", "A1", "P1P")
"""囲いの無い機種。名前の知らない新しい機種は、手順書で確かめるよう促す。"""


def _supports(model: str) -> set[Support]:
    method = make(model)
    if not isinstance(method, Fdm):
        return set()
    return {
        settle(p.rules.support)
        for plate in method.plates
        for p in plate.parts
        if p.rules.support is not None
    }


def _support_text(model: str) -> str:
    """サポートの説明（例: Tree (on the build plate only)）。"""
    found = sorted(
        SUPPORTS[str(x.shape)] + (" (on the build plate only)" if x.bed_only else "")
        for x in _supports(model)
    )
    return ", ".join(found) or "None"


def profile_name(model: str) -> str:
    """印刷プロファイルの名前（50 字以内・機種名と fast / best / official を入れない）。"""
    method = make(model)
    if not isinstance(method, Fdm):
        return model
    material = str(settle(method.material)).upper()
    shapes = "/".join(sorted(SUPPORTS[str(x.shape)].lower() for x in _supports(model))) or "no"
    return f"{material} {settle(method.nozzle):g} nozzle, {shapes} supports"


def profile_note(model: str) -> str:
    """印刷プロファイルの説明に足す 1 行。"""
    method = make(model)
    if not isinstance(method, Fdm):
        return ""
    material = str(settle(method.material))
    note = f"Supports: {_support_text(model)}."
    if material in WARPS:
        note += f" {material.upper()}: use an enclosed printer."
    return note


def guide(model: str, c: Card, text: Listing) -> str:
    """そのモデルの値を埋めた投稿の手順書（日本語・Markdown）。"""
    method = make(model)
    material = str(settle(method.material)) if isinstance(method, Fdm) else ""
    stls = [f"`{r.name}.stl`・`{r.name}.step`" for r in parts(model).recipes]
    printers = (
        f"囲いの無い機種（{'・'.join(f'`{x}`' for x in OPEN_FRAME)}）を × で外す。"
        "知らない機種名があれば、囲いがあるか製品ページで確かめ、無ければ外す"
        "（A の付く機種は囲いが無いことが多い）"
        if material in WARPS
        else "そのまま"
    )
    tags = " ⏎ ".join(f"`{t}`" for t in text.tags)
    lines = [
        f"# MakerWorld への投稿：{c.title}",
        "",
        "https://makerworld.com/ にログインし、右上の「Upload」を開く。ファイルはこのフォルダから入れる。",
        "",
        "## ① Upload file",
        "",
        f"- Model files (print profiles)：`{model}.3mf`。スライスが終わるまで待つ",
        f"- Source Files：{'・'.join(stls)}",
        "- CyberBrick：オフ",
        "- オレンジの注意（Bambu Handy から刷ると設定が標準に戻る）は、そのまま進めてよい",
        "",
        "## ② Model Information",
        "",
        "- ウェブ/アプリカバー 4:3：`cover.jpg`",
        "- アプリ 3:4：`cover_3x4.jpg`",
        "- Real photos：`photos/` の全部（3 枚以上が要る）",
        f"- Model name：`{text.title}`",
        "- Category：日本語で探す（「ガジェット」「オフィス」「ホルダー」など）。"
        "「生成型 3D モデル」の分類は選ばない",
        "- Description：`description.html` をブラウザで開き、⌘A → ⌘C → 欄に ⌘V"
        "（見出しと箇条書きの形のまま入る）",
        f"- Tags：1 つずつ打って Enter。{tags}",
        "- Share step-by-step instructions：オフ（手順は説明文にある）",
        "",
        "## ③ Profiles & Materials",
        "",
        "- プロファイルの「Edit」を開く",
        f"  - Print profile name：`{profile_name(model)}`",
        "  - Profile images：「Add」から `cover.jpg`（実物の写真が 1 枚要る）",
        f"  - Print profile description：自動で入る 1 行の後ろに `{profile_note(model)}`",
        f"  - Printers：{printers}",
        "  - Bill of materials：オフ",
        "  - 保存",
        "- General bill of materials：オフ",
        "",
        "## ④ Publish Model",
        "",
        "- Upload Source：`Original`",
        "- Model license：「Edit」で 3 つに答える",
        "  1. ファイルの公開範囲 → `Open sharing`（GitHub でも公開しているため）",
        "  2. 商用利用 → `商用利用不可`",
        "  3. リミックス → `Yes, same license required`",
        "  - ライセンス → `Creative Commons-Attribution-Noncommercial-Share Alike`（CC BY-NC-SA 4.0）",
        "- Visibility：`Public`",
        "- Join the Exclusive Model Program：開かない"
        "（MakerWorld 限定が条件で、GitHub での公開と両立しない）",
        "- Link a community post：オフ",
        "- Publish time：`Publish now`（レビューのあと、だいたい 24 時間以内に公開）",
        "- 中国版との同期：`CCライセンスのモデルのみを同期する`",
        "",
    ]
    return "\n".join(lines)


def description(model: str, c: Card, text: Listing) -> str:
    """英語の説明（Markdown）。数字は台帳と同じ値から入れる。"""
    hours, minutes = divmod(round(c.seconds / 60), 60)
    lines = [
        f"# {text.title}",
        "",
        text.summary,
        "",
        "## Fits",
        "",
        *(f"- {f}" for f in text.fits),
        "",
        "## Print",
        "",
        f"- Parts: {c.pieces} on one plate, about {hours} h {minutes:02d} m and {c.grams:.0f} g",
        *(f"- {s}" for s in _settings(model)),
        *(f"- {n}" for n in text.notes),
        "",
        "## Install",
        "",
        *(f"{i}. {s}" for i, s in enumerate(text.steps, start=1)),
        "",
        "## Source",
        "",
        f"Designed in code. Values, checks and shapes: {REPO}/tree/main/src/models/{model}",
        "",
        f"License: {LICENSE}. Free for personal use and remixes. Not for commercial use.",
    ]
    if text.tags:
        lines += ["", f"Tags: {', '.join(text.tags)}"]
    return "\n".join(lines) + "\n"


def _crop(src: Path, out: Path, size: tuple[int, int] = COVER) -> None:
    with Image.open(src) as image:
        fitted = ImageOps.fit(ImageOps.exif_transpose(image).convert("RGB"), size)
        fitted.save(out, quality=90)


def html(markdown: str) -> str:
    """説明の Markdown を、投稿の欄に形のまま貼れる HTML にする（見出し・箇条書き・番号・段落だけ）。

    入れ子の箇条書きは 1 段に平らにする。
    """
    out: list[str] = []
    open_list = ""
    for raw in markdown.splitlines():
        line = raw.strip()
        kind = (
            "ul"
            if line.startswith("- ")
            else "ol"
            if line[:1].isdigit() and ". " in line
            else ""
        )
        if open_list and kind != open_list:
            out.append(f"</{open_list}>")
            open_list = ""
        if kind:
            if not open_list:
                out.append(f"<{kind}>")
                open_list = kind
            out.append(f"<li>{escape(line.split(' ', 1)[1])}</li>")
        elif line.startswith("#"):
            level = len(line) - len(line.lstrip("#"))
            out.append(f"<h{level}>{escape(line.lstrip('# '))}</h{level}>")
        elif line:
            out.append(f"<p>{escape(line)}</p>")
    if open_list:
        out.append(f"</{open_list}>")
    body = "\n".join(out)
    return f'<!doctype html><html><head><meta charset="utf-8"></head><body>\n{body}\n</body></html>\n'


def _files(model: str, here: Path, kit: Path) -> list[str]:
    """印刷条件入りの 3MF と STL・STEP を写し、無い物を返す。"""
    missing = []
    project = here / f"{model}.3mf"
    if not project.exists():
        missing.append(f"{project.name}（task print -- {model}）")
    elif project.stat().st_size > SIZE_MAX:
        missing.append(f"{project.name} が 200 MB を超える")
    else:
        shutil.copy2(project, kit)
    for r in parts(model).recipes:
        for suffix in (".stl", ".step"):
            src = here / f"{r.name}{suffix}"
            if src.exists():
                shutil.copy2(src, kit)
            else:
                missing.append(f"{src.name}（task cad -- {model}）")
    return missing


def _photos(model: str, docs: Path, kit: Path) -> list[str]:
    """実物の写真を 4:3 に切り抜き、足りなければその旨を返す。"""
    photos = sorted(p for p in (docs / model / PHOTOS).glob("*") if p.suffix.lower() in IMAGES)
    for i, src in enumerate(photos):
        _crop(src, kit / ("cover.jpg" if i == 0 else f"{PHOTOS}/{i:02d}.jpg"))
    if photos:
        _crop(photos[0], kit / "cover_3x4.jpg", TALL)
    if len(photos) >= PHOTOS_MIN:
        return []
    return [
        f"実物の写真が {len(photos)} 枚（カバーと別の角度 3 枚の計 {PHOTOS_MIN} 枚以上を "
        f"docs/models/{model}/{PHOTOS}/ に置く）"
    ]


def build(model: str, build_root: Path = BUILD, docs: Path = DOCS) -> list[str]:
    """一式を書き、まだ足りない物を返す。"""
    here = build_root / model
    kit = here / KIT
    shutil.rmtree(kit, ignore_errors=True)
    (kit / PHOTOS).mkdir(parents=True)
    missing = _files(model, here, kit) + _photos(model, docs, kit)
    text = description(model, card(model, docs), listing(model))
    (kit / "description.md").write_text(text, encoding="utf-8")
    (kit / "description.html").write_text(html(text), encoding="utf-8")
    steps = guide(model, card(model, docs), listing(model))
    (kit / "UPLOAD.md").write_text(steps, encoding="utf-8")
    (kit / "UPLOAD.html").write_text(html(steps), encoding="utf-8")
    return missing


def open_on_desktop(model: str, build_root: Path = BUILD) -> Path:
    """一式をデスクトップに写し、フォルダと手順書と説明文を開く。"""
    target = Path.home() / "Desktop" / f"{model}_{KIT}"
    shutil.rmtree(target, ignore_errors=True)
    shutil.copytree(build_root / model / KIT, target)
    for item in (target, target / "UPLOAD.html", target / "description.html"):
        subprocess.run(["open", str(item)], check=False)
    return target


def main(argv: list[str] | None = None) -> int:
    """1 モデル分の一式を出す。足りない物があれば並べて失敗する。"""
    args = sys.argv[1:] if argv is None else argv
    if not args or len(args) > len(("<モデル>", "--open")):
        print("task makerworld -- <モデル> [--open]", file=sys.stderr)
        return 2
    model, *rest = args
    missing = build(model)
    print(f"build/{model}/{KIT}/")
    if "--open" in rest:
        print(open_on_desktop(model))
    if missing:
        print("まだ足りない:", *missing, sep="\n  ", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
