"""Os testes de integracao reaproveitam as amostras de `tests/unit`."""

from __future__ import annotations

import sys
from pathlib import Path

UNIT_TESTS = Path(__file__).resolve().parents[1] / "unit"
if str(UNIT_TESTS) not in sys.path:
    sys.path.append(str(UNIT_TESTS))
