"""Lista de Solicitacoes com busca e filtro (SPEC-023, T049), com repositorio em memoria.

Os mesmos cenarios rodam contra o banco em
`tests/integration/test_conversation_request_search.py`.
"""

from __future__ import annotations

from collections.abc import Sequence
from contextlib import contextmanager
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from chat_api.application.conversation_queries import decode_cursor
from chat_api.application.conversation_request_queries import (
    ConversationRequestQueries,
    PropertyType,
    RequestFolder,
    excerpt_of,
)
from chat_api.application.errors import DependencyUnavailableError
from chat_api.application.ports.directory import DirectoryEntry, StructureRef
from chat_api.application.ports.repositories import CurrentParticipation
from chat_api.application.profile_resolver import ProfileResolver
from chat_api.domain.conversation import (
    Conversation,
    ConversationShape,
    ConversationType,
    ParticipantRole,
)
from chat_api.domain.conversation_request import RequestStatus
from chat_api.domain.message import DeletionReason, Message
from chat_api.domain.participation import Participation
from chat_api.domain.permissions import Principal

T0 = datetime(2026, 12, 13, 12, tzinfo=UTC)
SENDERS = {
    # conversa: (remetente, nome, propriedade, minutos atras)
    "00000000-0000-0000-0000-000000000001": ("marina", "Marina Souza", "sede", 1),
    "00000000-0000-0000-0000-000000000002": ("joao", "João Ávila", "hotel", 2),
    "00000000-0000-0000-0000-000000000003": ("admin", "Administrador", None, 3),
}


def _row(conversation_id: str, minutes_ago: int) -> CurrentParticipation:
    at = T0 - timedelta(minutes=minutes_ago)
    return CurrentParticipation(
        conversation=Conversation(
            id=conversation_id,
            shape=ConversationShape(ConversationType.DIRECT, direct_key=f"k-{conversation_id}"),
            created_by="x",
            created_at=at,
            last_activity_at=at,
            last_message_at=at,
        ),
        participation=Participation(
            user_id="eu",
            role=ParticipantRole.MEMBER,
            can_publish=False,
            joined_at=at,
            request_status=RequestStatus.PENDING,
            request_first_seq=1,
        ),
    )


ROWS = [_row(cid, minutes) for cid, (_, _, _, minutes) in SENDERS.items()]


class Conversations:
    def list_request_folder(self, user_id: str, status: RequestStatus) -> list[Any]:
        return list(ROWS)

    def list_request_page(self, *args: Any) -> list[Any]:
        raise AssertionError("com busca ou filtro, a pasta e lida inteira")

    def current_participations_for(self, ids: list[str]) -> dict[str, list[Participation]]:
        return {
            cid: [
                Participation(
                    user_id=SENDERS[cid][0],
                    role=ParticipantRole.MEMBER,
                    can_publish=False,
                    joined_at=T0,
                )
            ]
            for cid in ids
        }


class Messages:
    def get_many_by_seq(self, keys: Sequence[tuple[str, int]]) -> dict[tuple[str, int], Message]:
        return {
            (cid, seq): Message(
                id=f"m-{cid}",
                conversation_id=cid,
                seq=seq,
                author_user_id=SENDERS[cid][0],
                client_message_id="c",
                body="Oi!",
                created_at=T0,
            )
            for cid, seq in keys
        }


class Users:
    def lookup(self, ids: Sequence[str], cid: str | None) -> list[DirectoryEntry]:
        by_user = {s[0]: s for s in SENDERS.values()}
        return [
            DirectoryEntry(id=i, status="active", name=by_user[i][1], property_id=by_user[i][2])
            for i in ids
            if i in by_user
        ]


class Structure:
    down = False

    def lookup_properties(self, ids: Sequence[str], cid: str | None) -> list[StructureRef]:
        if self.down:
            raise DependencyUnavailableError("org-api")
        types = {"sede": "headquarters", "hotel": "hotel"}
        return [StructureRef(i, i, "active", type=types[i]) for i in ids]

    def lookup_job_titles(self, ids: Sequence[str], cid: str | None) -> list[StructureRef]:
        return []


class Files:
    def issue_read_url(self, *args: Any) -> None:
        return None


def _queries(structure: Structure | None = None) -> ConversationRequestQueries:
    repos = type("Repos", (), {"conversations": Conversations(), "messages": Messages()})()

    @contextmanager
    def unit_of_work():  # type: ignore[no-untyped-def]
        yield repos

    return ConversationRequestQueries(
        unit_of_work, ProfileResolver(Users(), structure or Structure(), Files())
    )


def _list(queries: ConversationRequestQueries, **kwargs: Any) -> Any:
    params = {"cursor": None, "limit": 30, **kwargs}
    return queries.list_requests(
        Principal(user_id="eu", permissions=()),
        folder=RequestFolder.INBOX,
        access_token=None,
        correlation_id=None,
        **params,
    )


def _senders(page: Any) -> list[str]:
    return [item.sender.id for item in page.items]


def test_filtro_por_tipo_de_propriedade() -> None:
    assert _senders(_list(_queries(), property_type=PropertyType.HEADQUARTERS)) == ["marina"]
    assert _senders(_list(_queries(), property_type=PropertyType.HOTEL)) == ["joao"]


@pytest.mark.parametrize("search", ["avila", "ÁVILA", "joão á"])
def test_busca_sem_acento_e_sem_caixa(search: str) -> None:
    assert _senders(_list(_queries(), search=search)) == ["joao"]


def test_busca_e_filtro_sem_resultado() -> None:
    page = _list(_queries(), search="marina", property_type=PropertyType.HOTEL)
    assert page.items == () and page.next_cursor is None


def test_sem_lotacao_fora_de_qualquer_filtro() -> None:
    for property_type in PropertyType:
        assert "admin" not in _senders(_list(_queries(), property_type=property_type))


def test_estrutura_fora_do_ar_com_filtro_e_indisponivel_sem_filtro_responde() -> None:
    structure = Structure()
    structure.down = True

    with pytest.raises(DependencyUnavailableError):
        _list(_queries(structure), property_type=PropertyType.HOTEL)
    assert _senders(_list(_queries(structure), search="marina")) == ["marina"]


def test_cursor_estavel_com_busca() -> None:
    queries = _queries()
    first = _list(queries, search="a", limit=2)
    assert _senders(first) == ["marina", "joao"]
    assert first.next_cursor is not None
    decode_cursor(first.next_cursor, 2)

    second = _list(queries, search="a", limit=2, cursor=first.next_cursor)

    assert _senders(second) == ["admin"]
    assert second.next_cursor is None


def test_trecho_sai_sem_os_simbolos_da_formatacao() -> None:
    # SPEC-032: como na previa da lista de conversas; o corte vem depois de tirar a marcacao.
    message = Message(
        id="m-1",
        conversation_id="c-1",
        seq=1,
        author_user_id="marina",
        client_message_id="x",
        body="**Bom dia!** " + "a" * 200,
        created_at=T0,
    )

    excerpt = excerpt_of(message)
    assert excerpt.startswith("Bom dia! aaa")
    assert len(excerpt) == 120


def test_mensagem_apagada_nao_mostra_o_texto_no_trecho() -> None:
    # SPEC-031 (ADR-059, item 5): o texto continua no banco, mas nenhuma leitura o devolve.
    message = Message(
        id="m-1",
        conversation_id="c-1",
        seq=1,
        author_user_id="marina",
        client_message_id="x",
        body="Texto apagado",
        created_at=T0,
    )

    assert excerpt_of(message) == "Texto apagado"
    for reason in DeletionReason:
        deleted = replace(message, deleted_at=T0, deletion_reason=reason)
        assert excerpt_of(deleted) == ""
    assert excerpt_of(None) == ""
