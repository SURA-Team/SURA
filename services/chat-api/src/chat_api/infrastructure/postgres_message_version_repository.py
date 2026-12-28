"""Repositorio PostgreSQL das versoes anteriores (`message_versions`) - SPEC-031, T034.

So inclusao (ADR-059, item 6): o adaptador nao tem metodo de leitura. O numero da versao
e o proximo da mensagem, calculado na propria instrucao de gravacao; a linha da mensagem
ja esta travada pelo caso de uso (`FOR UPDATE`), entao duas edicoes simultaneas gravam
1 e 2, em ordem, e o indice unico `(message_id, version)` e a ultima barreira.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import text
from sqlalchemy.orm import Session


class PostgresMessageVersionRepository:
    """Grava versoes na sessao recebida."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def append(
        self, message_id: str, body: str, *, replaced_at: datetime, edited_by_user_id: str
    ) -> None:
        self._session.execute(
            text(
                """
                INSERT INTO message_versions
                    (id, message_id, version, body, replaced_at, edited_by_user_id)
                SELECT :id, :message_id, COALESCE(MAX(v.version), 0) + 1, :body,
                       :replaced_at, :edited_by_user_id
                FROM message_versions AS v
                WHERE v.message_id = :message_id
                """
            ),
            {
                "id": uuid.uuid4(),
                "message_id": uuid.UUID(message_id),
                "body": body,
                "replaced_at": replaced_at,
                "edited_by_user_id": edited_by_user_id,
            },
        )
