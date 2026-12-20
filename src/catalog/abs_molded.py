"""射出成形の汎用 ABS（INEOS Styrolution Terluran GP-22）と、樹脂の設計ガイド。"""

from typing import Final

from karakuri.domain.decision import Fact

_GP22: Final = (
    "https://www.albis.com/en/products/download/doc/en/si/styrolution/terlurangp-22.pdf"
)
_GUIDE: Final = "https://kompozit.org.tr/wp-content/uploads/2021/11/A_Design_Guide_Part_and_Mold_Design_Engi.pdf"

YIELD: Final = Fact(45.0, _GP22, note="MPa・降伏応力")
TENSILE_MODULUS: Final = Fact(2300.0, _GP22, note="MPa")
STRESS_1PCT_100KH: Final = Fact(
    7.4, _GP22, note="MPa・23 °C・100000 h でひずみ 1 % になる応力。等時応力ひずみ曲線から読む"
)
STRAIN_5MPA_100KH: Final = Fact(
    0.0063, _GP22, note="23 °C・100000 h・5 MPa でのひずみ。等時応力ひずみ曲線から読む"
)
SAFETY_MIN: Final = Fact(
    2.0,
    _GUIDE,
    note="Bayer の設計ガイド p.59。長期の荷重は等時曲線で上限を決め、安全率は 2 以上",
)
