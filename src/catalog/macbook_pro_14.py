"""MacBook Pro 14 インチ。M1 Pro から M6 までの筐体と、PROLED XDR の筐体。"""

from typing import Final

from karakuri.domain.decision import Fact

_M1_TO_M6: Final = "https://support.apple.com/en-us/121553"
_XDR: Final = "https://support.apple.com/en-us/148301"
_XDR_DRAWING: Final = (
    "https://developer.apple.com/download/files/accessories/dimensional-drawings/"
    "macbook-pro-14-inch.pdf"
)

WIDTH: Final = Fact(312.6, _M1_TO_M6, note="M1 Pro〜M6 で同じ")
DEPTH: Final = Fact(221.2, _M1_TO_M6, note="M1 Pro〜M6 で同じ")
THICKNESS: Final = Fact(15.5, _M1_TO_M6, note="M1 Pro〜M6 で同じ・足を含むかは書かれていない")
MASS_MAX: Final = Fact(
    1.63, "https://support.apple.com/en-us/111340", note="kg・M2 Max・M1 Pro〜M6 で最も重い"
)

XDR_WIDTH: Final = Fact(310.84, _XDR_DRAWING, note="寸法図・仕様の 31.08 cm と一致")
XDR_DEPTH: Final = Fact(216.30, _XDR_DRAWING)
XDR_THICKNESS: Final = Fact(14.95, _XDR_DRAWING, note="足なし")
XDR_THICKNESS_WITH_FEET: Final = Fact(16.56, _XDR_DRAWING)
XDR_FOOT_DIAMETER: Final = Fact(21.20, _XDR_DRAWING, note="4 個")
XDR_FOOT_INSET: Final = Fact(26.50, _XDR_DRAWING, note="外形の角から足の中心まで・両方向")
XDR_MASS_MAX: Final = Fact(1.40, _XDR, note="kg")
