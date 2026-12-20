"""Studio Display と傾きを調整できるスタンド。2022 年版と 2026 年版で同じ値。"""

from typing import Final

from karakuri.domain.decision import Fact, Open

_SPEC: Final = "https://support.apple.com/en-us/126324"
_GUIDE: Final = "https://developer.apple.com/accessories/Accessory-Design-Guidelines.pdf"

HEIGHT: Final = Fact(478.0, _SPEC)
WIDTH: Final = Fact(623.0, _SPEC)
DEPTH: Final = Fact(168.0, _SPEC, note="スタンドの奥行きも同じ")
MASS: Final = Fact(6.3, _SPEC, note="kg")
TILT_MIN: Final = Fact(-5.0, _SPEC, note="°")
TILT_MAX: Final = Fact(25.0, _SPEC, note="°")

MOUNT_RULES: Final = Fact(
    "傷を付けない・表示面のガラスに触れない・ディスプレイと機器を挟み込まない・質量を最小にする",
    _GUIDE,
    note="22.4 iMac or Display Mount",
)

PANEL_HEIGHT: Final = Fact(
    362.0, _SPEC, note="VESA マウントアダプタの構成の高さ＝スタンドなしの本体"
)
PANEL_DEPTH: Final = Fact(31.0, _SPEC, note="VESA マウントアダプタの構成の奥行き・アダプタ込み")
PANEL_MASS: Final = Fact(5.4, _SPEC, note="kg・VESA マウントアダプタの構成")

STAND_SECTION: Final = Open(
    "スタンドの板の厚み・幅・脚と柱の角度・曲げの位置は公式の資料に無い"
)
