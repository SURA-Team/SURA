"""Deixa `tests/support` importavel pelas tres camadas de teste (SPEC-002, pesquisa R4)."""

from __future__ import annotations

import sys
from pathlib import Path

SUPPORT = Path(__file__).resolve().parent / "support"
if str(SUPPORT) not in sys.path:
    sys.path.append(str(SUPPORT))
