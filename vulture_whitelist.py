"""vulture が使われていないと誤判定する名前。"""

_.CUT  # 金属の加工。型の枠だけ
_.filament  # presets.Names。種類の名前で getattr する
pytestmark  # pytest が読む
STRENGTH  # parts.py の強度の形。どのモデルでも同じ名前で app.strength が getattr で読む
FEM  # parts.py の FEM の問題。どのモデルでも同じ名前で app.fem が getattr で読む
_.color  # Look の色。asdict で FreeCAD の画面に渡す
_.clear  # Look の透け。asdict で FreeCAD の画面に渡す
_.ShapeColor  # FreeCAD の見た目の属性
_.Transparency  # FreeCAD の見た目の属性
