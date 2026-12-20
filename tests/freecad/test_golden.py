import json

import pytest

from karakuri.app.cad import BUILD
from karakuri.app.golden import GOLDEN, names
from karakuri.app.registry import models
from karakuri.infra.freecad.jobs import FREECADCMD

pytestmark = [
    pytest.mark.freecad,
    pytest.mark.skipif(not FREECADCMD.exists(), reason="FreeCAD が無い"),
]

BUILT = [m for m in models() if names(m)]


@pytest.mark.parametrize("model", BUILT)
def test_形と組み方が基準と同じ(model: str) -> None:
    built = json.loads((BUILD / model / "fingerprint.json").read_text(encoding="utf-8"))
    golden = json.loads((GOLDEN / f"{model}.json").read_text(encoding="utf-8"))
    assert built == golden, "形が変わった。認めるなら task golden:update"
