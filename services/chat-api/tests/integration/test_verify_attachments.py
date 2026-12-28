"""Rotina `verify_attachments` (SPEC-029, T019; cenarios 1.5 e 2.3; pesquisa R4). Rodam
com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import json
import logging

import pytest
from chat_app import ChatTestApp
from chat_attachments import (
    age_attachments,
    attachment_statuses,
    files,
    group,
    message_of,
    rows,
    send,
    verifier,
)
from chat_database import requires_postgres
from chat_threads import sent
from sqlalchemy import Engine

from chat_api.domain.attachment import FileStatus, ReadUrlOutcome
from chat_api.infrastructure.attachment_log import AttachmentLog
from chat_api.jobs import verify_attachments as job
from chat_api.settings import load_chat_settings

pytestmark = requires_postgres


def _verifying_message(
    chat_app: ChatTestApp, engine: Engine, *file_ids: str
) -> tuple[str, str]:
    group_id = group(chat_app, engine)
    for file_id in file_ids:
        chat_app.files.put(
            file_id, status=FileStatus.QUARANTINED, content_type="image/heic"
        )
    message = sent(send(chat_app, group_id, "dono", "image", files(*file_ids)))
    assert {item["status"] for item in message["attachments"]} == {"verifying"}
    return group_id, message["id"]


def test_liberado_vira_disponivel_com_o_tipo_novo_e_avisa(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, message_id = _verifying_message(chat_app, clean_engine, "f-1")
    # A HEIC vira JPEG na verificacao do Servico de Arquivos (ADR-023).
    chat_app.files.put("f-1", content_type="image/jpeg", size_bytes=800)

    report = verifier(clean_engine, chat_app.files).run()

    assert (report.checked, report.available, report.rejected) == (1, 1, 0)
    assert attachment_statuses(clean_engine, message_id) == ["available"]
    [attachment] = message_of(chat_app, group_id, message_id, "u-ana")["attachments"]
    assert (
        attachment["status"],
        attachment["contentType"],
        attachment["sizeBytes"],
    ) == (
        "available",
        "image/jpeg",
        800,
    )


def test_cenario_1_5_reprovado_some_para_os_outros_e_fica_para_o_autor(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, message_id = _verifying_message(chat_app, clean_engine, "f-1")
    chat_app.files.summaries.pop("f-1")

    report = verifier(clean_engine, chat_app.files).run()

    assert report.rejected == 1
    assert attachment_statuses(clean_engine, message_id) == ["rejected"]
    assert "attachments" not in message_of(chat_app, group_id, message_id, "u-ana")
    [own] = message_of(chat_app, group_id, message_id, "dono")["attachments"]
    assert own["status"] == "rejected"


def test_em_verificacao_continua_ate_o_prazo_e_depois_e_reprovado(
    chat_app: ChatTestApp, clean_engine: Engine, caplog: pytest.LogCaptureFixture
) -> None:
    # Um id que nao cabe num UUID: `f-1` aparecia por acaso nos ids do log.
    _, message_id = _verifying_message(chat_app, clean_engine, "arquivo-1")

    verifier(clean_engine, chat_app.files).run()
    assert attachment_statuses(clean_engine, message_id) == ["verifying"]

    age_attachments(clean_engine, message_id, 31)
    logger = logging.getLogger("teste.anexos")
    with caplog.at_level(logging.INFO, logger="teste.anexos"):
        report = verifier(
            clean_engine, chat_app.files, log=AttachmentLog(logger=logger)
        ).run()

    assert report.rejected == 1
    assert attachment_statuses(clean_engine, message_id) == ["rejected"]
    [line] = [
        json.loads(r.getMessage())
        for r in caplog.records
        if r.name.startswith("teste.")
    ]
    assert line["level"] == "WARNING"
    assert line["expired"] is True
    assert "arquivo-1" not in json.dumps(line)


def test_files_api_fora_do_ar_nao_muda_nada(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    _, message_id = _verifying_message(chat_app, clean_engine, "f-1")
    chat_app.files.down = True

    report = verifier(clean_engine, chat_app.files).run()

    assert (report.checked, report.unavailable, report.failed) == (1, 1, False)
    assert attachment_statuses(clean_engine, message_id) == ["verifying"]


def test_album_em_lotes_menores_que_ele(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    _, message_id = _verifying_message(
        chat_app, clean_engine, *(f"f-{i}" for i in range(5))
    )
    chat_app.files.outcomes.update(
        {"f-0": ReadUrlOutcome.RELEASED, "f-1": ReadUrlOutcome.NOT_FOUND}
    )

    report = verifier(clean_engine, chat_app.files, batch_size=2).run()

    assert report.checked == 5
    assert sorted(attachment_statuses(clean_engine, message_id)) == [
        "available",
        "rejected",
        "verifying",
        "verifying",
        "verifying",
    ]


def test_a_mudanca_avisa_message_updated(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    _, message_id = _verifying_message(chat_app, clean_engine, "f-1")
    chat_app.files.outcomes["f-1"] = ReadUrlOutcome.RELEASED
    sent_notices: list[tuple[str, str]] = []

    class Spy:
        def __init__(self, inner):  # type: ignore[no-untyped-def]
            self._inner = inner

        def __call__(self):  # type: ignore[no-untyped-def]
            return _SpyContext(self._inner(), sent_notices)

    from chat_realtime import unit_of_work

    from chat_api.application.attachment_service import AttachmentVerifier

    AttachmentVerifier(Spy(unit_of_work(clean_engine)), chat_app.files).run()

    assert sent_notices == [message_id]


class _SpyContext:
    def __init__(self, context, notices):  # type: ignore[no-untyped-def]
        self._context = context
        self._notices = notices

    def __enter__(self):  # type: ignore[no-untyped-def]
        repos = self._context.__enter__()
        original = repos.notifier.notify_message_updated

        def notify(conversation_id, message_id, correlation_id):  # type: ignore[no-untyped-def]
            self._notices.append(message_id)
            original(conversation_id, message_id, correlation_id)

        repos.notifier.notify_message_updated = notify
        return repos

    def __exit__(self, *args):  # type: ignore[no-untyped-def]
        return self._context.__exit__(*args)


def test_rotina_com_configuracao_invalida_nao_comeca(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setenv("CHAT_ATTACHMENT_VERIFY_TIMEOUT_SECONDS", "0")
    logger = logging.getLogger("teste.rotina")

    with caplog.at_level(logging.INFO, logger="teste.rotina"):
        code = job.main(logger=logger, load_settings=load_chat_settings)

    assert code == 1
    [line] = [
        json.loads(r.getMessage())
        for r in caplog.records
        if r.name.startswith("teste.")
    ]
    assert line["eventType"] == "chat_attachment_verify_failed"


def test_rotina_registra_as_quantidades(
    chat_app: ChatTestApp, clean_engine: Engine, caplog: pytest.LogCaptureFixture
) -> None:
    _verifying_message(chat_app, clean_engine, "f-1")
    chat_app.files.outcomes["f-1"] = ReadUrlOutcome.RELEASED
    logger = logging.getLogger("teste.rotina2")

    with caplog.at_level(logging.INFO, logger="teste.rotina2"):
        code = job.main(
            verifier=verifier(clean_engine, chat_app.files),
            logger=logger,
            load_settings=load_chat_settings,
        )

    assert code == 0
    [line] = [
        json.loads(r.getMessage())
        for r in caplog.records
        if r.name.startswith("teste.")
    ]
    assert (line["checked"], line["available"]) == (1, 1)
    assert rows(clean_engine, "SELECT status FROM message_attachments") == [
        ("available",)
    ]
