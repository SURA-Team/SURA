"""Deixa os testes importarem os módulos de `scripts/`, em qualquer ordem de import."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
