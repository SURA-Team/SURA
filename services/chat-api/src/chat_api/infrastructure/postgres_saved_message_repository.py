"""Repositorio PostgreSQL das marcacoes pessoais - SPEC-034.

Favoritas (`favorite_messages`), categorias (`message_categories`) e marcacoes de
categoria (`message_category_marks`), sempre de uma pessoa so. Ligado ao `UnitOfWork` na
Base (T008). As consultas das portas `SavedMessageRepository` e `MarksReader` entram com
as historias 2 e 3 (T043 em diante).
"""

from __future__ import annotations

from sqlalchemy.orm import Session


class PostgresSavedMessageRepository:
    """Le e grava as marcacoes pessoais na sessao recebida."""

    def __init__(self, session: Session) -> None:
        self._session = session
