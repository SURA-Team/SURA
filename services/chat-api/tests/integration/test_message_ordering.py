"""Ordem das mensagens (SPEC-024, T030; cenario 1.3, FR-005; pesquisa R3).

20 envios simultaneos de autores diferentes na mesma conversa recebem `seq` de 1 a 20,
sem lacuna, e `createdAt` acompanha o `seq` (caso de borda das mensagens no mesmo
instante). Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import uuid
from concurrent.futures import ThreadPoolExecutor

from chat_app import FakeFiles, FakeStructure, FakeUsers
from chat_database import requires_postgres
from chat_realtime import create_group, unit_of_work
from sqlalchemy import Engine, text

from chat_api.application.message_service import MessageService
from chat_api.application.profile_resolver import FreshUserLookup, ProfileResolver
from chat_api.domain.permissions import Principal

pytestmark = requires_postgres

AUTHORS = [f"u-{index:02d}" for index in range(20)]


def test_envios_simultaneos_recebem_seq_sem_lacuna(clean_engine: Engine) -> None:
    users = FakeUsers()
    for user_id in AUTHORS:
        users.put(user_id)
    profiles = ProfileResolver(users=users, structure=FakeStructure(), files=FakeFiles())
    service = MessageService(unit_of_work(clean_engine), FreshUserLookup(users, profiles), profiles)
    conversation_id = create_group(clean_engine, AUTHORS[0], *AUTHORS[1:])

    def send(author: str) -> int:
        result = service.send_message(
            Principal(user_id=author, permissions=()),
            conversation_id,
            str(uuid.uuid4()),
            f"mensagem de {author}",
            access_token=None,
            correlation_id=None,
        )
        assert result.created
        return result.view.message.seq

    with ThreadPoolExecutor(max_workers=len(AUTHORS)) as pool:
        seqs = list(pool.map(send, AUTHORS))

    assert sorted(seqs) == list(range(1, 21))
    with clean_engine.connect() as connection:
        rows = connection.execute(
            text(
                "SELECT seq, created_at FROM messages WHERE conversation_id = :id ORDER BY seq"
            ),
            {"id": conversation_id},
        ).all()
        last_seq = connection.execute(
            text("SELECT last_seq FROM conversations WHERE id = :id"), {"id": conversation_id}
        ).scalar_one()
    assert [row.seq for row in rows] == list(range(1, 21))
    created = [row.created_at for row in rows]
    assert created == sorted(created)
    assert last_seq == 20
