"""Figurinhas do pacote fixo do SURA (SPEC-030, historia 4; pesquisa R6; plano, N8).

Sem banco nem HTTP.

- **Lista fechada (DEC-008 q3, DEC-089 q2).** 8 figurinhas num grupo so. Os ids sao
  provisorios (`sura-01` a `sura-08`) ate a UX/UI exportar os PNG; o PNG e ativo do
  aplicativo, e o servidor nao guarda nem serve imagem. Acrescentar uma figurinha e
  acrescentar um id aqui, no contrato (`StickerId`) e o PNG no aplicativo.
- **Mensagem.** `kind: sticker` leva so o id, sem `body`, mencao nem previa de link; nao
  e editavel (`EDITABLE_KINDS`, em `domain/message.py`).
"""

from __future__ import annotations

STICKER_IDS: tuple[str, ...] = (
    "sura-01",
    "sura-02",
    "sura-03",
    "sura-04",
    "sura-05",
    "sura-06",
    "sura-07",
    "sura-08",
)


class InvalidStickerError(ValueError):
    """Figurinha fora da lista, ausente em `kind: sticker` ou fora dele (HTTP 400 no campo
    `stickerId`). Sem o valor recebido, que poderia ir a um log (ADR-011)."""


def validate_sticker_id(sticker_id: str | None) -> str:
    """O id da figurinha, ou `InvalidStickerError` quando falta ou nao e da lista."""

    if sticker_id is None or sticker_id not in STICKER_IDS:
        raise InvalidStickerError("stickerId")
    return sticker_id
