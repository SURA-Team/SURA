"""Repositorio PostgreSQL das mensagens fixadas (`pinned_messages`) - SPEC-034.

Ligado ao `UnitOfWork` na Base (T008). As consultas da porta `PinnedMessageRepository`
entram com a historia 1 (T025).
"""

from __future__ import annotations

from sqlalchemy.orm import Session


class PostgresPinnedMessageRepository:
    """Le e grava as fixadas na sessao recebida."""

    def __init__(self, session: Session) -> None:
        self._session = session
