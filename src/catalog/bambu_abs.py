"""Bambu ABS（TDS V3.0）。80 °C・12 h でアニールした試験片の値。MPa。"""

from typing import Final

from karakuri.domain.decision import Fact

_TDS: Final = (
    "https://store.bblcdn.com/s6/default/49606bd647224a42a7f4e699602c5ced/"
    "Bambu_ABS_Technical_Data_Sheet_V3.pdf"
)

TENSILE_XY: Final = Fact(33.0, _TDS, note="ISO 527")
TENSILE_Z: Final = Fact(28.0, _TDS, note="ISO 527")
FLEXURAL_XY: Final = Fact(62.0, _TDS, note="ISO 178")
TENSILE_MODULUS_XY: Final = Fact(2200.0, _TDS, note="ISO 527")
FLEXURAL_Z: Final = Fact(39.0, _TDS, note="ISO 178")
FLEX_MODULUS_XY: Final = Fact(1880.0, _TDS, note="ISO 178")
HDT: Final = Fact(84.0, _TDS, note="°C・1.8 MPa")
