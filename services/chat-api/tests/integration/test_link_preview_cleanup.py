"""Limpeza e restricoes de `link_previews` (SPEC-032, T044; N13; modelo de dados).

- a rotina `chat-member-reconciliation` apaga as previas vencidas sem mensagem e mantem as
  ligadas e as que ainda valem, mesmo com o Servico de Usuarios fora do ar, e as imagens
  buscadas fora da janela do limite da rota da imagem;
- apagar a mensagem apaga a previa (`ON DELETE CASCADE`);
- as restricoes recusam a indisponivel com dados ou com mensagem, a pronta sem dados e
  duas previas na mesma mensagem.

Roda com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import dataclasses
import uuid
from datetime import datetime, timedelta

import pytest
from chat_app import FakeUsers
from chat_database import requires_postgres
from chat_realtime import create_group, now, unit_of_work
from link_preview_fakes import PAGE_WITH_DATA
from sqlalchemy import Engine, text
from sqlalchemy.exc import IntegrityError

from chat_api.application.errors import DependencyUnavailableError
from chat_api.application.member_reconciliation import MemberReconciliation
from chat_api.application.member_sync_service import MemberSyncService
from chat_api.domain.link_preview import LinkPreview

pytestmark = requires_postgres


def _message(engine: Engine) -> str:
    conversation_id = create_group(engine, "u-1", "u-2")
    with unit_of_work(engine)() as repos:
        message, _ = repos.messages.append(
            conversation_id, "u-1", str(uuid.uuid4()), PAGE_WITH_DATA.title or "oi"
        )
    return message.id


def _add(
    engine: Engine,
    *,
    created_at: datetime,
    message_id: str | None = None,
    ready: bool = True,
) -> str:
    preview_id = str(uuid.uuid4())
    if ready:
        preview = LinkPreview.ready(
            id=preview_id,
            requested_by_user_id="u-1",
            url="https://exemplo.com.br/escala",
            metadata=PAGE_WITH_DATA,
            created_at=created_at,
            ttl_seconds=3600,
        )
        if message_id is not None:
            preview = dataclasses.replace(preview, message_id=message_id)
    else:
        preview = LinkPreview.unavailable(
            id=preview_id,
            requested_by_user_id="u-1",
            url="https://exemplo.com.br/escala",
            created_at=created_at,
            ttl_seconds=3600,
        )
    with unit_of_work(engine)() as repos:
        repos.link_previews.add(preview)
    return preview_id


def _ids(engine: Engine) -> set[str]:
    with engine.connect() as connection:
        return {str(v) for v in connection.execute(text("SELECT id FROM link_previews")).scalars()}


def _reconciliation(engine: Engine, users: FakeUsers) -> MemberReconciliation:
    return MemberReconciliation(users, unit_of_work(engine), MemberSyncService(unit_of_work(engine)))


def test_rotina_apaga_so_as_vencidas_sem_mensagem(clean_engine: Engine) -> None:
    old = now() - timedelta(hours=2)
    message_id = _message(clean_engine)
    expired_ready = _add(clean_engine, created_at=old)
    expired_unavailable = _add(clean_engine, created_at=old, ready=False)
    expired_attached = _add(clean_engine, created_at=old, message_id=message_id)
    still_valid = _add(clean_engine, created_at=now())

    report = _reconciliation(clean_engine, FakeUsers()).run_pass("corr-1")

    assert report.expired_link_previews_deleted == 2
    remaining = _ids(clean_engine)
    assert expired_ready not in remaining
    assert expired_unavailable not in remaining
    assert {expired_attached, still_valid} <= remaining


def test_limpeza_acontece_mesmo_sem_o_servico_de_usuarios(clean_engine: Engine) -> None:
    expired = _add(clean_engine, created_at=now() - timedelta(hours=2))

    with pytest.raises(DependencyUnavailableError):
        _reconciliation(clean_engine, FakeUsers(down=True)).run_pass("corr-1")

    assert expired not in _ids(clean_engine)


def test_rotina_apaga_as_imagens_buscadas_fora_da_janela_do_limite(
    clean_engine: Engine,
) -> None:
    # Limite da rota da imagem (decisao da Tech Lead de 2026-12-14).
    current = now()
    with unit_of_work(clean_engine)() as repos:
        repos.link_previews.lock_requester("u-1")
        for fetched_at in (current - timedelta(minutes=5), current, current):
            repos.link_previews.add_image_fetch(
                id=str(uuid.uuid4()), user_id="u-1", fetched_at=fetched_at
            )
        repos.link_previews.add_image_fetch(
            id=str(uuid.uuid4()), user_id="u-2", fetched_at=current
        )
    with unit_of_work(clean_engine)() as repos:
        since = current - timedelta(minutes=1)
        assert repos.link_previews.count_image_fetches_since("u-1", since) == 2
        assert repos.link_previews.count_image_fetches_since("u-2", since) == 1

    _reconciliation(clean_engine, FakeUsers()).run_pass("corr-1")

    with clean_engine.connect() as connection:
        remaining = connection.execute(
            text("SELECT count(*) FROM link_preview_image_fetches")
        ).scalar_one()
    assert remaining == 3


def test_apagar_a_mensagem_apaga_a_previa(clean_engine: Engine) -> None:
    message_id = _message(clean_engine)
    preview_id = _add(clean_engine, created_at=now(), message_id=message_id)

    with clean_engine.begin() as connection:
        connection.execute(text("DELETE FROM messages WHERE id = :id"), {"id": uuid.UUID(message_id)})

    assert preview_id not in _ids(clean_engine)


_INSERT = text(
    """
    INSERT INTO link_previews
        (id, requested_by_user_id, url, status, title, description, site_name,
         image_source_url, created_at, expires_at, message_id)
    VALUES
        (:id, 'u-1', 'https://exemplo.com.br/', :status, :title, NULL, NULL,
         NULL, now(), now() + interval '1 hour', :message_id)
    """
)


@pytest.mark.parametrize(
    ("status", "title", "with_message"),
    [
        ("unavailable", "Titulo", False),
        ("unavailable", None, True),
        ("ready", None, False),
        ("pending", "Titulo", False),
    ],
    ids=["indisponivel-com-dados", "indisponivel-com-mensagem", "pronta-sem-dados", "status"],
)
def test_restricoes_recusam_linha_invalida(
    clean_engine: Engine, status: str, title: str | None, with_message: bool
) -> None:
    message_id = uuid.UUID(_message(clean_engine)) if with_message else None

    with pytest.raises(IntegrityError), clean_engine.begin() as connection:
        connection.execute(
            _INSERT,
            {"id": uuid.uuid4(), "status": status, "title": title, "message_id": message_id},
        )


def test_duas_previas_na_mesma_mensagem_sao_recusadas(clean_engine: Engine) -> None:
    message_id = uuid.UUID(_message(clean_engine))
    with clean_engine.begin() as connection:
        connection.execute(
            _INSERT, {"id": uuid.uuid4(), "status": "ready", "title": "A", "message_id": message_id}
        )

    with pytest.raises(IntegrityError), clean_engine.begin() as connection:
        connection.execute(
            _INSERT, {"id": uuid.uuid4(), "status": "ready", "title": "B", "message_id": message_id}
        )


def test_varias_previas_sem_mensagem_convivem(clean_engine: Engine) -> None:
    # O indice unico e parcial: `message_id` nulo nao conflita com outro nulo.
    for _ in range(3):
        _add(clean_engine, created_at=now())

    assert len(_ids(clean_engine)) == 3
