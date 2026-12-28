"""Sincronizacao da participacao com a lotacao (T033; historia 2, ADR-042).

Rodam com `CHAT_TEST_POSTGRES_URL` (veja `tests/support/chat_database.py`).
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

from chat_database import requires_postgres
from sqlalchemy import Engine, text
from sqlalchemy.orm import Session

from chat_api.application.member_sync_service import MemberSyncService
from chat_api.domain.conversation import ConversationShape, ConversationType, direct_key
from chat_api.domain.member import MemberState, MemberStatus
from chat_api.domain.participation import open_period
from chat_api.infrastructure.database import create_session_factory
from chat_api.infrastructure.postgres_conversation_repository import (
    PostgresConversationRepository,
)
from chat_api.infrastructure.postgres_unit_of_work import PostgresUnitOfWork

pytestmark = requires_postgres

T0 = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)
ACTIVE = MemberStatus.ACTIVE
INACTIVE = MemberStatus.INACTIVE


def _service(engine: Engine) -> MemberSyncService:
    return MemberSyncService(PostgresUnitOfWork(create_session_factory(engine)))


def _state(status: MemberStatus, property_id: str | None, minutes: int = 0) -> MemberState:
    return MemberState(status, property_id, T0 + timedelta(minutes=minutes))


def _current(engine: Engine, user_id: str) -> list[tuple[str | None, str | None, str]]:
    with engine.connect() as connection:
        rows = connection.execute(
            text(
                "SELECT c.channel_kind, c.property_id, c.type FROM conversation_participants p"
                " JOIN conversations c ON c.id = p.conversation_id"
                " WHERE p.user_id = :u AND p.left_at IS NULL"
                " ORDER BY c.type, c.channel_kind"
            ),
            {"u": user_id},
        ).all()
    return [(row[0], row[1], row[2]) for row in rows]


def _history(engine: Engine, user_id: str) -> list[tuple[str, str | None]]:
    with engine.connect() as connection:
        rows = connection.execute(
            text(
                "SELECT action, reason FROM conversation_history"
                " WHERE subject_user_id = :u ORDER BY occurred_at, action"
            ),
            {"u": user_id},
        ).all()
    return [(row[0], row[1]) for row in rows]


def _periods(engine: Engine, user_id: str) -> list[tuple[str | None, str | None]]:
    with engine.connect() as connection:
        rows = connection.execute(
            text(
                "SELECT c.property_id, p.left_reason FROM conversation_participants p"
                " JOIN conversations c ON c.id = p.conversation_id"
                " WHERE p.user_id = :u AND c.channel_kind = 'property'"
                " ORDER BY p.joined_at, p.left_at NULLS LAST"
            ),
            {"u": user_id},
        ).all()
    return [(row[0], row[1]) for row in rows]


def test_cenario_2_1_ativo_lotado_participa_do_geral_e_da_propriedade(
    clean_engine: Engine,
) -> None:
    _service(clean_engine).apply("u-1", _state(ACTIVE, "p-1"), "corr-1")

    assert _current(clean_engine, "u-1") == [
        ("general", None, "channel"),
        ("property", "p-1", "channel"),
    ]
    assert _history(clean_engine, "u-1") == [
        ("participantJoined", "activation"),
        ("participantJoined", "activation"),
    ]


def test_cenario_2_2_primeiro_lotado_cria_o_canal_da_propriedade(clean_engine: Engine) -> None:
    service = _service(clean_engine)
    service.apply("u-1", _state(ACTIVE, "p-1"), None)
    service.apply("u-2", _state(ACTIVE, "p-1"), None)

    with clean_engine.connect() as connection:
        channels = connection.execute(
            text("SELECT count(*) FROM conversations WHERE channel_kind = 'property'")
        ).scalar()
    assert channels == 1
    assert ("property", "p-1", "channel") in _current(clean_engine, "u-2")


def test_cenario_2_2_avisos_simultaneos_criam_um_canal_so(clean_engine: Engine) -> None:
    service = _service(clean_engine)
    users = [f"u-{i}" for i in range(8)]
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(lambda u: service.apply(u, _state(ACTIVE, "p-nova"), None), users))

    with clean_engine.connect() as connection:
        channels = connection.execute(
            text("SELECT count(*) FROM conversations WHERE property_id = 'p-nova'")
        ).scalar()
        members = connection.execute(
            text(
                "SELECT count(*) FROM conversation_participants p"
                " JOIN conversations c ON c.id = p.conversation_id"
                " WHERE c.property_id = 'p-nova' AND p.left_at IS NULL"
            )
        ).scalar()
    assert channels == 1
    assert members == 8


def test_avisos_simultaneos_do_mesmo_colaborador_nao_duplicam(clean_engine: Engine) -> None:
    service = _service(clean_engine)
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(lambda _: service.apply("u-1", _state(ACTIVE, "p-1"), None), range(6)))
    assert _current(clean_engine, "u-1") == [
        ("general", None, "channel"),
        ("property", "p-1", "channel"),
    ]
    assert len(_history(clean_engine, "u-1")) == 2


def test_cenario_2_3_transferencia_troca_o_canal_da_propriedade(clean_engine: Engine) -> None:
    service = _service(clean_engine)
    service.apply("u-1", _state(ACTIVE, "p-1"), None)
    service.apply("u-1", _state(ACTIVE, "p-2", minutes=10), None)

    assert _current(clean_engine, "u-1") == [
        ("general", None, "channel"),
        ("property", "p-2", "channel"),
    ]
    assert _periods(clean_engine, "u-1") == [("p-1", "transferred"), ("p-2", None)]
    assert _history(clean_engine, "u-1")[2:] == [
        ("participantDeparted", "transfer"),
        ("participantJoined", "transfer"),
    ]


def test_cenario_2_4_inativacao_sai_de_grupos_e_canais_e_mantem_o_1_pra_1(
    clean_engine: Engine,
) -> None:
    service = _service(clean_engine)
    service.apply("u-1", _state(ACTIVE, "p-1"), None)
    service.apply("u-2", _state(ACTIVE, "p-1"), None)
    with Session(clean_engine) as session, session.begin():
        repository = PostgresConversationRepository(session)
        direct = repository.create(
            ConversationShape(ConversationType.DIRECT, direct_key=direct_key("u-1", "u-2")),
            created_by="u-1",
            at=T0,
        )
        repository.open_participation(direct.id, open_period("u-1", T0))
        repository.open_participation(direct.id, open_period("u-2", T0))
        group = repository.create(
            ConversationShape(ConversationType.GROUP, name="Turno"), created_by="u-2", at=T0
        )
        repository.open_participation(group.id, open_period("u-1", T0))
        repository.open_participation(group.id, open_period("u-2", T0))

    service.apply("u-1", _state(INACTIVE, None, minutes=5), None)

    assert _current(clean_engine, "u-1") == [(None, None, "direct")]
    with clean_engine.connect() as connection:
        reasons = connection.execute(
            text(
                "SELECT DISTINCT left_reason FROM conversation_participants"
                " WHERE user_id = 'u-1' AND left_at IS NOT NULL"
            )
        ).scalars().all()
    assert reasons == ["inactivated"]
    assert set(_history(clean_engine, "u-1")[2:]) == {("participantDeparted", "inactivation")}


def test_cenario_2_5_reativacao_volta_so_aos_canais_automaticos(clean_engine: Engine) -> None:
    service = _service(clean_engine)
    service.apply("u-1", _state(ACTIVE, "p-1"), None)
    with Session(clean_engine) as session, session.begin():
        repository = PostgresConversationRepository(session)
        group = repository.create(
            ConversationShape(ConversationType.GROUP, name="Turno"), created_by="u-9", at=T0
        )
        repository.open_participation(group.id, open_period("u-1", T0))
    service.apply("u-1", _state(INACTIVE, None, minutes=5), None)

    service.apply("u-1", _state(ACTIVE, "p-1", minutes=10), None)

    assert _current(clean_engine, "u-1") == [
        ("general", None, "channel"),
        ("property", "p-1", "channel"),
    ]
    assert _history(clean_engine, "u-1")[-2:] == [
        ("participantJoined", "reactivation"),
        ("participantJoined", "reactivation"),
    ]


def test_caso_de_borda_sem_lotacao_so_o_canal_geral(clean_engine: Engine) -> None:
    _service(clean_engine).apply("admin", _state(ACTIVE, None), None)
    assert _current(clean_engine, "admin") == [("general", None, "channel")]


def test_fr_006_nenhum_canal_por_setor(clean_engine: Engine) -> None:
    service = _service(clean_engine)
    service.apply("u-1", _state(ACTIVE, "p-1"), None)
    service.apply("u-2", _state(ACTIVE, "p-2"), None)
    service.apply("u-1", _state(ACTIVE, "p-2", minutes=1), None)
    service.apply("u-2", _state(INACTIVE, None, minutes=2), None)
    service.apply("u-2", _state(ACTIVE, "p-3", minutes=3), None)

    with clean_engine.connect() as connection:
        channels = connection.execute(
            text("SELECT channel_kind, property_id FROM conversations WHERE type = 'channel'")
        ).all()
    assert all(kind in ("general", "property") for kind, _ in channels)
    assert sorted(p for kind, p in channels if kind == "property") == ["p-1", "p-2", "p-3"]


def test_aviso_mais_antigo_nao_desfaz_transferencia(clean_engine: Engine) -> None:
    service = _service(clean_engine)
    service.apply("u-1", _state(ACTIVE, "p-2", minutes=10), None)
    result = service.apply("u-1", _state(ACTIVE, "p-1", minutes=5), None)
    assert result.ignored
    assert ("property", "p-2", "channel") in _current(clean_engine, "u-1")


def test_correcao_sem_diferenca_nao_grava_nada(clean_engine: Engine) -> None:
    service = _service(clean_engine)
    service.apply("u-1", _state(ACTIVE, "p-1"), None)
    with clean_engine.connect() as connection:
        before = connection.execute(
            text("SELECT updated_at FROM chat_members WHERE user_id = 'u-1'")
        ).scalar()

    result = service.apply_if_changed("u-1", ACTIVE, "p-1", None, T0 + timedelta(minutes=1))

    with clean_engine.connect() as connection:
        after = connection.execute(
            text("SELECT updated_at FROM chat_members WHERE user_id = 'u-1'")
        ).scalar()
    assert not result.changed
    assert before == after


def test_leitura_anterior_a_um_aviso_aplicado_nao_desfaz_o_aviso(clean_engine: Engine) -> None:
    """Regressao: um cadastro lido antes da transferencia (cache de 60 s) nao a desfaz."""

    service = _service(clean_engine)
    service.apply("u-1", _state(ACTIVE, "p-1"), None)
    service.apply("u-1", _state(ACTIVE, "p-2", minutes=10), None)

    # Leitura feita aos 5 minutos, ainda com a propriedade antiga.
    result = service.apply_if_changed("u-1", ACTIVE, "p-1", None, T0 + timedelta(minutes=5))

    assert result.ignored
    assert ("property", "p-2", "channel") in _current(clean_engine, "u-1")


def test_leitura_anterior_a_uma_inativacao_nao_reativa(clean_engine: Engine) -> None:
    service = _service(clean_engine)
    service.apply("u-1", _state(ACTIVE, "p-1"), None)
    service.apply("u-1", _state(INACTIVE, None, minutes=10), None)

    service.apply_if_changed("u-1", ACTIVE, "p-1", None, T0 + timedelta(minutes=5))

    assert _current(clean_engine, "u-1") == []
