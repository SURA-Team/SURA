"""Restricoes do banco `sura_chat` (T017; modelo de dados da SPEC-022).

Rodam so com `CHAT_TEST_POSTGRES_URL` (veja `tests/support/chat_database.py`).
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from chat_database import requires_postgres
from sqlalchemy import Engine, text
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session

from chat_api.domain.conversation import (
    ChannelKind,
    ConversationShape,
    ConversationType,
    ParticipantRole,
)
from chat_api.domain.history import HistoryAction, HistoryEntry
from chat_api.domain.member import MemberState, MemberStatus
from chat_api.domain.participation import LeftReason, open_period
from chat_api.infrastructure.database.models import GENERAL_CHANNEL_ID
from chat_api.infrastructure.postgres_conversation_repository import (
    PostgresConversationRepository,
)
from chat_api.infrastructure.postgres_history_repository import (
    PostgresHistoryRepository,
)
from chat_api.infrastructure.postgres_member_repository import PostgresMemberRepository

pytestmark = requires_postgres

T0 = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)


def _insert_conversation(session: Session, **values: object) -> None:
    columns = {
        "id": uuid.uuid4(),
        "created_at": T0,
        "last_activity_at": T0,
        **values,
    }
    names = ", ".join(columns)
    params = ", ".join(f":{name}" for name in columns)
    session.execute(text(f"INSERT INTO conversations ({names}) VALUES ({params})"), columns)
    session.flush()


# Canal geral


def test_migracao_cria_o_canal_geral(session: Session) -> None:
    general = PostgresConversationRepository(session).get_general_channel()
    assert general.id == str(GENERAL_CHANNEL_ID)
    assert general.shape.channel_kind is ChannelKind.GENERAL


def test_um_canal_geral_so(session: Session) -> None:
    with pytest.raises(IntegrityError):
        _insert_conversation(session, type="channel", channel_kind="general")


# Canal da propriedade


def test_um_canal_por_propriedade(session: Session) -> None:
    _insert_conversation(session, type="channel", channel_kind="property", property_id="p-1")
    with pytest.raises(IntegrityError):
        _insert_conversation(session, type="channel", channel_kind="property", property_id="p-1")


def test_criar_o_canal_da_propriedade_de_novo_devolve_o_mesmo(session: Session) -> None:
    repository = PostgresConversationRepository(session)
    first = repository.get_or_create_property_channel("p-1", T0)
    second = repository.get_or_create_property_channel("p-1", T0 + timedelta(minutes=1))
    assert first.id == second.id
    assert repository.get_property_channel("p-2") is None


# Conversa 1 pra 1


def test_uma_conversa_por_par(session: Session) -> None:
    _insert_conversation(session, type="direct", direct_key="u-1:u-2")
    with pytest.raises(IntegrityError):
        _insert_conversation(session, type="direct", direct_key="u-1:u-2")


def test_forma_incoerente_e_recusada_pelo_banco(session: Session) -> None:
    with pytest.raises(IntegrityError):
        _insert_conversation(session, type="direct", direct_key="u-1:u-2", name="x")


def test_nome_com_espacos_nas_pontas_e_recusado_pelo_banco(session: Session) -> None:
    with pytest.raises(IntegrityError):
        _insert_conversation(session, type="group", name=" Turno ")


# Participacao


def test_um_periodo_vigente_por_pessoa_e_conversa(session: Session) -> None:
    repository = PostgresConversationRepository(session)
    general = repository.get_general_channel()
    assert repository.open_participation(general.id, open_period("u-1", T0)) is True
    # Inclusao repetida nao cria outro periodo vigente.
    assert repository.open_participation(general.id, open_period("u-1", T0)) is False

    assert repository.close_participation(
        general.id, "u-1", T0 + timedelta(hours=1), LeftReason.INACTIVATED
    )
    # Encerrado o periodo, a volta abre uma linha nova.
    assert repository.open_participation(
        general.id, open_period("u-1", T0 + timedelta(hours=2))
    )
    periods = repository.list_participations(general.id)
    assert [(p.user_id, p.is_current) for p in periods] == [("u-1", False), ("u-1", True)]


def test_indice_recusa_dois_periodos_vigentes(session: Session) -> None:
    general_id = GENERAL_CHANNEL_ID
    insert = text(
        "INSERT INTO conversation_participants"
        " (id, conversation_id, user_id, role, can_publish, joined_at)"
        " VALUES (:id, :conversation_id, 'u-1', 'member', false, :joined_at)"
    )
    session.execute(insert, {"id": uuid.uuid4(), "conversation_id": general_id, "joined_at": T0})
    with pytest.raises(IntegrityError):
        session.execute(
            insert, {"id": uuid.uuid4(), "conversation_id": general_id, "joined_at": T0}
        )


def test_um_dono_vigente_por_conversa(session: Session) -> None:
    repository = PostgresConversationRepository(session)
    group = repository.create(
        ConversationShape(ConversationType.GROUP, name="Turno"), created_by="u-1", at=T0
    )
    repository.open_participation(group.id, open_period("u-1", T0, role=ParticipantRole.OWNER))
    repository.open_participation(group.id, open_period("u-2", T0))
    session.flush()

    with pytest.raises(IntegrityError):
        repository.update_current_participation(group.id, "u-2", role=ParticipantRole.OWNER)
        session.flush()


def test_troca_de_dono_e_permitida_depois_da_saida(session: Session) -> None:
    repository = PostgresConversationRepository(session)
    group = repository.create(
        ConversationShape(ConversationType.GROUP, name="Turno"), created_by="u-1", at=T0
    )
    repository.open_participation(group.id, open_period("u-1", T0, role=ParticipantRole.OWNER))
    repository.open_participation(group.id, open_period("u-2", T0))
    repository.close_participation(group.id, "u-1", T0, LeftReason.LEFT)
    assert repository.update_current_participation(group.id, "u-2", role=ParticipantRole.OWNER)
    [current] = repository.list_current_participations(group.id)
    assert current.user_id == "u-2" and current.role is ParticipantRole.OWNER


def test_participacoes_vigentes_do_colaborador(session: Session) -> None:
    repository = PostgresConversationRepository(session)
    general = repository.get_general_channel()
    channel = repository.get_or_create_property_channel("p-1", T0)
    repository.open_participation(general.id, open_period("u-1", T0))
    repository.open_participation(channel.id, open_period("u-1", T0))
    repository.close_participation(channel.id, "u-1", T0, LeftReason.TRANSFERRED)

    current = repository.list_current_for_user("u-1")
    assert [item.conversation.id for item in current] == [general.id]


def test_conversa_com_identificador_que_nao_e_uuid_nao_existe(session: Session) -> None:
    repository = PostgresConversationRepository(session)
    assert repository.get("nao-e-uuid") is None
    assert repository.get_current_participation("nao-e-uuid", "u-1") is None


# Membros


def test_membro_e_gravado_e_atualizado(session: Session) -> None:
    repository = PostgresMemberRepository(session)
    repository.save("u-1", MemberState(MemberStatus.ACTIVE, "p-1", T0), T0)
    repository.save(
        "u-1", MemberState(MemberStatus.INACTIVE, None, T0 + timedelta(minutes=1)), T0
    )
    assert repository.get("u-1") == MemberState(
        MemberStatus.INACTIVE, None, T0 + timedelta(minutes=1)
    )
    assert repository.get("u-2") is None
    assert repository.list_active_user_ids() == []


def test_membro_inativo_com_propriedade_e_recusado_pelo_banco(session: Session) -> None:
    with pytest.raises(IntegrityError):
        session.execute(
            text(
                "INSERT INTO chat_members (user_id, status, property_id, effective_at, updated_at)"
                " VALUES ('u-1', 'inactive', 'p-1', now(), now())"
            )
        )


# Historico (ADR-029)


def _history_with_one_entry(engine: Engine) -> None:
    with Session(engine) as session, session.begin():
        PostgresHistoryRepository(session).append(
            str(GENERAL_CHANNEL_ID),
            HistoryEntry(HistoryAction.CONVERSATION_CREATED, T0, correlation_id="corr-1"),
        )


def test_historico_aceita_inclusao_e_leitura(clean_engine: Engine) -> None:
    _history_with_one_entry(clean_engine)
    with Session(clean_engine) as session:
        [entry] = PostgresHistoryRepository(session).list_for_conversation(
            str(GENERAL_CHANNEL_ID)
        )
    assert entry.action is HistoryAction.CONVERSATION_CREATED
    assert entry.correlation_id == "corr-1"


@pytest.mark.parametrize(
    "statement",
    [
        "UPDATE conversation_history SET correlation_id = 'outro'",
        "DELETE FROM conversation_history",
        "TRUNCATE conversation_history",
    ],
)
def test_historico_recusa_alteracao_e_exclusao(clean_engine: Engine, statement: str) -> None:
    _history_with_one_entry(clean_engine)
    with clean_engine.connect() as connection:
        with pytest.raises(DBAPIError):
            connection.execute(text(statement))
        connection.rollback()
        count = connection.execute(text("SELECT count(*) FROM conversation_history")).scalar()
    assert count == 1


def test_usuario_da_aplicacao_so_tem_inclusao_e_leitura_no_historico(
    clean_engine: Engine,
) -> None:
    with clean_engine.connect() as connection:
        is_superuser = connection.execute(
            text("SELECT rolsuper FROM pg_roles WHERE rolname = current_user")
        ).scalar()
        if is_superuser:
            pytest.skip("Superusuario tem todos os privilegios; use o usuario da aplicacao.")
        privileges = {
            privilege: connection.execute(
                text("SELECT has_table_privilege('conversation_history', :privilege)"),
                {"privilege": privilege},
            ).scalar()
            for privilege in ("SELECT", "INSERT", "UPDATE", "DELETE", "TRUNCATE")
        }
    assert privileges == {
        "SELECT": True,
        "INSERT": True,
        "UPDATE": False,
        "DELETE": False,
        "TRUNCATE": False,
    }
