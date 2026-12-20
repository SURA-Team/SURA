"""Expurgo das mensagens aos 5 anos (SPEC-026, T049; pesquisa R7; ADR-059, itens 1, 2 e 7).

Leitura de `CHAT_MESSAGE_RETENTION_MONTHS` e de `CHAT_MESSAGE_PURGE_BATCH_SIZE`, e o caso
de uso com um repositorio falso: lotes, extensoes antes do `DELETE`, resumo e codigo de
saida da rotina quando um lote falha.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from chat_api.application.attachment_purge import AttachmentPurgeExtension
from chat_api.application.message_purge import MessagePurge, PurgeReport
from chat_api.jobs import purge_expired_messages as job
from chat_api.settings import ChatSettings, load_chat_settings

CUTOFF = datetime(2021, 12, 14, 3, 0, tzinfo=UTC)


# --- Configuracao -----------------------------------------------------------------------


def test_prazo_e_lote_ausentes_usam_60_meses_e_500() -> None:
    settings = load_chat_settings({})

    assert settings.message_retention_months == 60
    assert settings.message_purge_batch_size == 500


def test_prazo_e_lote_informados_sao_lidos() -> None:
    settings = load_chat_settings(
        {"CHAT_MESSAGE_RETENTION_MONTHS": "72", "CHAT_MESSAGE_PURGE_BATCH_SIZE": "100"}
    )

    assert settings.message_retention_months == 72
    assert settings.message_purge_batch_size == 100


def test_prazo_vazio_usa_o_padrao() -> None:
    assert load_chat_settings({"CHAT_MESSAGE_RETENTION_MONTHS": " "}).message_retention_months == 60


@pytest.mark.parametrize("value", ["0", "-1", "cinco anos", "1.5"])
def test_prazo_invalido_impede_a_carga(value: str) -> None:
    with pytest.raises(ValueError, match="CHAT_MESSAGE_RETENTION_MONTHS"):
        load_chat_settings({"CHAT_MESSAGE_RETENTION_MONTHS": value})


@pytest.mark.parametrize("value", ["0", "-5", "muitos"])
def test_lote_invalido_impede_a_carga(value: str) -> None:
    with pytest.raises(ValueError, match="CHAT_MESSAGE_PURGE_BATCH_SIZE"):
        load_chat_settings({"CHAT_MESSAGE_PURGE_BATCH_SIZE": value})


@pytest.mark.parametrize(("months", "batch"), [(0, 500), (60, 0)])
def test_caso_de_uso_recusa_prazo_ou_lote_menor_que_1(months: int, batch: int) -> None:
    with pytest.raises(ValueError):
        MessagePurge(FakeUnitOfWork(FakeStore([])), retention_months=months, batch_size=batch)


# --- Repositorio falso ------------------------------------------------------------------


class FakeStore:
    """Mensagens `(id, created_at)` com transacao: a falha desfaz o que o lote apagou."""

    def __init__(self, messages: list[tuple[str, datetime]]) -> None:
        self.messages = dict(messages)
        self.cutoff_months: list[int] = []
        self.fail_on_delete_call: int | None = None
        self.delete_calls = 0

    def retention_cutoff(self, retention_months: int) -> datetime:
        self.cutoff_months.append(retention_months)
        return CUTOFF

    def lock_expired_batch(self, cutoff: datetime, limit: int) -> list[str]:
        expired = sorted(
            (created_at, message_id)
            for message_id, created_at in self.messages.items()
            if created_at < cutoff
        )
        return [message_id for _, message_id in expired[:limit]]

    def delete_messages(self, message_ids: Sequence[str]) -> int:
        self.delete_calls += 1
        if self.delete_calls == self.fail_on_delete_call:
            raise RuntimeError("banco fora do ar")
        removed = [message_id for message_id in message_ids if message_id in self.messages]
        for message_id in removed:
            del self.messages[message_id]
        return len(removed)


class FakeRepos:
    def __init__(self, store: FakeStore) -> None:
        self.messages = store


class FakeUnitOfWork:
    def __init__(self, store: FakeStore) -> None:
        self.store = store
        self.transactions = 0

    @contextmanager
    def __call__(self) -> Iterator[FakeRepos]:
        self.transactions += 1
        snapshot = dict(self.store.messages)
        try:
            yield FakeRepos(self.store)
        except BaseException:
            self.store.messages = snapshot
            raise


class RecordingExtension:
    def __init__(self, store: FakeStore, fail_on_call: int | None = None) -> None:
        self.store = store
        self.calls: list[tuple[list[str], bool]] = []
        self.fail_on_call = fail_on_call

    def before_delete(self, repos: Any, message_ids: Sequence[str]) -> None:
        # Registra se as mensagens do lote ainda existiam: a extensao vem antes do DELETE.
        still_there = all(message_id in self.store.messages for message_id in message_ids)
        self.calls.append((list(message_ids), still_there))
        assert repos.messages is self.store
        if len(self.calls) == self.fail_on_call:
            raise RuntimeError("extensao falhou")


def _messages(old: int, recent: int) -> list[tuple[str, datetime]]:
    items = [(f"old-{i:03d}", CUTOFF - timedelta(days=old - i)) for i in range(old)]
    items += [(f"new-{i:03d}", CUTOFF + timedelta(days=i + 1)) for i in range(recent)]
    return items


def _clock(*values: float) -> Any:
    iterator = iter(values)
    return lambda: next(iterator)


# --- Caso de uso ------------------------------------------------------------------------


def test_apaga_em_lotes_so_as_anteriores_ao_corte_e_resume() -> None:
    store = FakeStore(_messages(old=7, recent=3))
    extension = RecordingExtension(store)
    purge = MessagePurge(
        FakeUnitOfWork(store),
        retention_months=60,
        batch_size=3,
        extensions=[extension],
        monotonic=_clock(10.0, 12.5),
    )

    report = purge.run()

    assert report == PurgeReport(
        retention_months=60, cutoff=CUTOFF, deleted=7, batches=3, duration_seconds=2.5
    )
    assert not report.failed
    assert store.cutoff_months == [60], "o corte e lido uma vez so"
    assert sorted(store.messages) == ["new-000", "new-001", "new-002"]
    # Lotes de 3, das mais antigas, e a extensao vem antes do DELETE de cada lote.
    assert [ids for ids, _ in extension.calls] == [
        ["old-000", "old-001", "old-002"],
        ["old-003", "old-004", "old-005"],
        ["old-006"],
    ]
    assert all(still_there for _, still_there in extension.calls)


def test_sem_mensagem_vencida_nao_apaga_nem_chama_extensao() -> None:
    store = FakeStore(_messages(old=0, recent=2))
    extension = RecordingExtension(store)

    report = MessagePurge(
        FakeUnitOfWork(store), retention_months=60, batch_size=500, extensions=[extension]
    ).run()

    assert (report.deleted, report.batches, report.failed) == (0, 0, False)
    assert extension.calls == []
    assert len(store.messages) == 2


def test_falha_num_lote_desfaz_so_ele_e_encerra_com_falha() -> None:
    store = FakeStore(_messages(old=5, recent=1))
    store.fail_on_delete_call = 2

    report = MessagePurge(FakeUnitOfWork(store), retention_months=60, batch_size=2).run()

    assert report.failed and report.failure == "RuntimeError"
    assert (report.deleted, report.batches) == (2, 1)
    # O primeiro lote ficou apagado; o segundo foi desfeito e sai na execucao seguinte.
    assert sorted(store.messages) == ["new-000", "old-002", "old-003", "old-004"]


def test_falha_da_extensao_desfaz_o_lote() -> None:
    store = FakeStore(_messages(old=4, recent=0))
    extension = RecordingExtension(store, fail_on_call=1)

    report = MessagePurge(
        FakeUnitOfWork(store), retention_months=60, batch_size=2, extensions=[extension]
    ).run()

    assert report.failed and (report.deleted, report.batches) == (0, 0)
    assert len(store.messages) == 4
    assert store.delete_calls == 0, "o DELETE nao roda depois da falha da extensao"


def test_falha_ao_ler_o_corte_encerra_sem_apagar() -> None:
    store = FakeStore(_messages(old=2, recent=0))

    def broken(_: int) -> datetime:
        raise ConnectionError("sem banco")

    store.retention_cutoff = broken  # type: ignore[method-assign]

    report = MessagePurge(FakeUnitOfWork(store), retention_months=60, batch_size=10).run()

    assert report.failure == "ConnectionError" and report.cutoff is None
    assert len(store.messages) == 2


# --- Rotina -----------------------------------------------------------------------------


class _Capture(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.records: list[logging.LogRecord] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.records.append(record)


def _logger(name: str) -> tuple[logging.Logger, _Capture]:
    logger = logging.getLogger(f"test.purge.{name}")
    logger.handlers.clear()
    logger.propagate = False
    logger.setLevel(logging.INFO)
    capture = _Capture()
    logger.addHandler(capture)
    return logger, capture


def _lines(capture: _Capture) -> list[dict[str, Any]]:
    return [json.loads(record.getMessage()) for record in capture.records]


def test_rotina_escreve_uma_linha_json_sem_ids_e_sai_com_zero() -> None:
    store = FakeStore(_messages(old=3, recent=1))
    purge = MessagePurge(
        FakeUnitOfWork(store), retention_months=60, batch_size=2, monotonic=_clock(1.0, 1.25)
    )
    logger, capture = _logger("ok")

    code = job.main(purge=purge, logger=logger, load_settings=ChatSettings)

    assert code == 0
    [line] = _lines(capture)
    assert line["eventType"] == "chat_message_purge_finished"
    assert line["level"] == "INFO"
    assert line["cutoff"] == CUTOFF.isoformat()
    assert (line["retentionMonths"], line["deleted"], line["batches"]) == (60, 3, 2)
    assert line["durationMs"] == 250
    assert line["correlationId"]
    assert "failure" not in line
    text = json.dumps(line)
    assert "old-" not in text and "new-" not in text


def test_rotina_sai_com_1_quando_um_lote_falha() -> None:
    store = FakeStore(_messages(old=3, recent=0))
    store.fail_on_delete_call = 1
    logger, capture = _logger("falha")

    code = job.main(
        purge=MessagePurge(FakeUnitOfWork(store), retention_months=60, batch_size=2),
        logger=logger,
        load_settings=ChatSettings,
    )

    assert code == 1
    [line] = _lines(capture)
    assert line["level"] == "WARNING" and line["failure"] == "RuntimeError"
    assert line["deleted"] == 0


def test_rotina_com_prazo_invalido_nao_comeca_e_sai_com_1(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("CHAT_MESSAGE_RETENTION_MONTHS", "0")
    store = FakeStore(_messages(old=2, recent=0))
    uow = FakeUnitOfWork(store)
    logger, capture = _logger("invalido")

    code = job.main(
        purge=MessagePurge(uow, retention_months=60, batch_size=10),
        logger=logger,
        load_settings=load_chat_settings,
    )

    assert code == 1
    assert uow.transactions == 0 and len(store.messages) == 2, "nada e apagado"
    [line] = _lines(capture)
    assert line["eventType"] == "chat_message_purge_failed"
    assert "CHAT_MESSAGE_RETENTION_MONTHS" in line["reason"]


def test_rotina_monta_o_caso_de_uso_com_a_extensao_dos_anexos() -> None:
    # Vazia na SPEC-026; a SPEC-029 (T027) registra o desvinculo dos anexos.
    assert [type(item) for item in job.EXTENSIONS] == [AttachmentPurgeExtension]
