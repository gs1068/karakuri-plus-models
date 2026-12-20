"""手順の JSON を FreeCAD で組む入口（freecadcmd で動かす・`task cad`）。

`KARAKURI_JOBS` は組むディレクトリを 1 行ずつ並べたファイル。ディレクトリごとに `job/*.json` を読み、
FCStd・STL・STEP・`build.log`・`fingerprint.json` を同じディレクトリに書く。
FreeCAD は失敗しても終了コードを返さない。判定は `build.log`（止まった・干渉・終わり）で。
"""

from __future__ import annotations

import json
import os
import sys
import traceback
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

import fc_recipe
import fc_scene
from fc_body import all_view, body_view, export, save
from fc_data import Data, read
from fc_fingerprint import fingerprint

import FreeCAD as App


def _recipe(out: Path, data: Data, parts: dict[str, Any]) -> list[str]:
    name = data["name"]
    doc = App.newDocument(name)
    try:
        b = fc_recipe.build(doc, data)
        shape = b.body.Shape
        save(doc, out / f"{name}.FCStd", lambda: body_view(doc, b))
        export(shape, out / name, stl=True)
        parts[name] = shape.copy()
        return [f"{name}: 体積 {shape.Volume:.2f} mm³"]
    finally:
        App.closeDocument(doc.Name)


def _scene(out: Path, data: Data, parts: dict[str, Any]) -> list[str]:
    name = data["name"]
    missing = sorted({t["part"] for t in data["things"] if t["kind"] == "Placed"} - set(parts))
    if missing:
        return [f"{name}: 止まった（組めていない部品: {', '.join(missing)}）"]
    doc = App.newDocument(name)
    try:
        shape, notes = fc_scene.build(doc, data, parts)
        save(doc, out / f"{name}.FCStd", lambda: all_view(doc, shape.BoundBox))
        export(shape, out / name, stl=False)
        return [f"{name}: 組み上がり {len(data['things'])} 個", *(f"  {n}" for n in notes)]
    finally:
        App.closeDocument(doc.Name)


def _one(out: Path, path: Path, parts: dict[str, Any]) -> list[str]:
    try:
        data = read(path)
        run = _recipe if data["kind"] == "Recipe" else _scene
        return run(out, data, parts)
    except Exception:
        return [f"{path.stem}: 止まった", traceback.format_exc()]


def build(out: Path) -> list[str]:
    """ディレクトリ 1 つ分を組んで `build.log` に書き、その行を返す。"""
    log = out / "build.log"
    jobs = sorted((out / "job").glob("*.json"))
    recipes = [p for p in jobs if read(p)["kind"] == "Recipe"]
    for p in jobs:
        for suffix in (".FCStd", ".stl", ".step"):
            (out / f"{p.stem}{suffix}").unlink(missing_ok=True)
    parts: dict[str, Any] = {}
    lines: list[str] = []
    for path in [*recipes, *(p for p in jobs if p not in recipes)]:
        lines += _one(out, path, parts)
    prints = {
        p.stem: fingerprint(out / f"{p.stem}.FCStd")
        for p in jobs
        if (out / f"{p.stem}.FCStd").exists()
    }
    text = json.dumps(prints, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    (out / "fingerprint.json").write_text(text, encoding="utf-8")
    lines.append("終わり")
    log.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return lines


def main() -> None:
    """`KARAKURI_JOBS` に並んだディレクトリを全部組み、全体の記録を隣の `.log` に書く。"""
    jobs = Path(os.environ["KARAKURI_JOBS"])
    lines: list[str] = []
    for line in jobs.read_text(encoding="utf-8").splitlines():
        if line.strip():
            out = Path(line.strip())
            lines += [f"# {out.name}", *build(out)[:-1]]
    lines.append("終わり")
    jobs.with_suffix(".log").write_text("\n".join(lines) + "\n", encoding="utf-8")


if "KARAKURI_JOBS" in os.environ:
    main()
