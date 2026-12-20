from karakuri.app.registry import models
from karakuri.app.strength import findings
from karakuri.domain.checks.finding import Level


def test_強度で_NG_のモデルを置かない() -> None:
    bad = {
        name: [f.detail for f in found if f.level is Level.NG]
        for name in models()
        if (found := findings(name))
    }
    assert not {k: v for k, v in bad.items() if v}
