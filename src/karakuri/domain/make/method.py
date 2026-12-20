"""製法。モデルの `spec.py` は `MAKE` にどれか 1 つを置く。"""

from karakuri.domain.make.fdm import Fdm
from karakuri.domain.make.metal import Metal

type Make = Fdm | Metal
