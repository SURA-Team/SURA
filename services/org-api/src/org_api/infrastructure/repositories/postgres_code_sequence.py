"""Sequencia de codigos sobre uma SEQUENCE do PostgreSQL."""

from __future__ import annotations

from sqlalchemy import Sequence, select
from sqlalchemy.orm import Session, sessionmaker


class PostgresCodeSequence:
    """Le o proximo valor de uma sequence do PostgreSQL.

    `nextval` nao e desfeito por rollback: um numero consumido nunca e reutilizado. O
    SQLite dos testes unitarios nao tem sequence; la, use `InMemoryCodeSequence`.
    """

    def __init__(self, session_factory: sessionmaker[Session], sequence_name: str) -> None:
        self._session_factory = session_factory
        self._sequence = Sequence(sequence_name)

    def next_value(self) -> int:
        with self._session_factory() as session:
            return int(session.scalar(select(self._sequence.next_value())))
