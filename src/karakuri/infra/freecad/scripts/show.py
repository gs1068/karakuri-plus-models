"""組み上がりの FCStd を開き、部品ごとに色を塗って斜めから映す（画面ありの FreeCAD の中で動く）。

`KARAKURI_SHOW` が指す JSON に、開くファイルと色がある。FreeCAD の Python は 3.11。
"""

import json
import os
from pathlib import Path

import FreeCADGui as Gui

import FreeCAD as App

order = json.loads(Path(os.environ["KARAKURI_SHOW"]).read_text(encoding="utf-8"))
doc = App.openDocument(order["file"])
looks = {look["label"]: look for look in order["looks"]}
for o in doc.Objects:
    look = looks.get(o.Label)
    if look is None or not hasattr(o, "ViewObject"):
        continue
    o.ViewObject.ShapeColor = tuple(look["color"])
    o.ViewObject.Transparency = int(look["clear"])
view = Gui.activeDocument().activeView()
view.viewIsometric()
view.fitAll()
