"""Impressao digital do e-mail para chaves de contador, sem o e-mail em claro.

O `fp` do data-model da SPEC-003: SHA-256 em hexadecimal do e-mail normalizado com
`strip().lower()`, para que variacoes de caixa e espacos nas pontas contem como a mesma
identidade (`RNF-LGPD-01`, FR-007).
"""

from __future__ import annotations

import hashlib


def email_fingerprint(email: str) -> str:
    """Devolve o SHA-256 em hexadecimal do e-mail normalizado."""

    return hashlib.sha256(email.strip().lower().encode("utf-8")).hexdigest()
