"""Regras puras da tarefa (SPEC-035, T015; data-model.md e D6/D7)."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, date, datetime, time

import pytest

from tasks_api.domain.task import (
    DESCRIPTION_MAX_LENGTH,
    TITLE_MAX_LENGTH,
    InvalidTaskFieldError,
    Task,
    TaskStatus,
    is_overdue,
    is_reminder,
    new_task,
    normalize_description,
    normalize_title,
    validate_due,
)

TZ = "America/Sao_Paulo"
# 2026-12-08 15:30:20 em Sao Paulo (UTC-3).
NOW = datetime(2026, 12, 8, 18, 30, 20, tzinfo=UTC)
TODAY = date(2026, 12, 8)


def _task(**values: object) -> Task:
    return replace(
        new_task(task_id="t-1", title="Conferir", created_by="u-1", idempotency_key="k", now=NOW),
        **values,
    )


# Titulo (FR-001, FR-002 e cenario 1.3)


def test_titulo_com_espacos_nas_pontas_e_aparado() -> None:
    assert normalize_title("  Conferir o estoque  ") == "Conferir o estoque"


@pytest.mark.parametrize("title", ["", "   ", "\t"])
def test_titulo_vazio_ou_so_espacos_e_recusado_como_obrigatorio(title: str) -> None:
    with pytest.raises(InvalidTaskFieldError) as exc_info:
        normalize_title(title)

    assert (exc_info.value.field, exc_info.value.reason) == ("title", "required")


@pytest.mark.parametrize("title", ["Linha 1\nLinha 2", "Titulo\r", "\nTitulo", "a b"])
def test_titulo_com_quebra_de_linha_e_recusado(title: str) -> None:
    with pytest.raises(InvalidTaskFieldError) as exc_info:
        normalize_title(title)

    assert (exc_info.value.field, exc_info.value.reason) == ("title", "invalid_format")


def test_titulo_no_limite_e_aceito_e_acima_e_recusado() -> None:
    assert normalize_title("a" * TITLE_MAX_LENGTH) == "a" * TITLE_MAX_LENGTH
    with pytest.raises(InvalidTaskFieldError):
        normalize_title("a" * (TITLE_MAX_LENGTH + 1))


# Descricao


def test_descricao_vazia_vira_nula() -> None:
    assert normalize_description("") is None
    assert normalize_description(None) is None
    assert normalize_description("Detalhes") == "Detalhes"


def test_descricao_acima_do_limite_e_recusada() -> None:
    assert normalize_description("a" * DESCRIPTION_MAX_LENGTH)
    with pytest.raises(InvalidTaskFieldError) as exc_info:
        normalize_description("a" * (DESCRIPTION_MAX_LENGTH + 1))

    assert exc_info.value.field == "description"


# Prazo


def test_hora_sem_data_e_recusada() -> None:
    with pytest.raises(InvalidTaskFieldError) as exc_info:
        validate_due(None, time(15, 0))

    assert (exc_info.value.field, exc_info.value.reason) == ("dueTime", "due_time_without_date")


def test_hora_perde_os_segundos() -> None:
    assert validate_due(TODAY, time(15, 0, 42)) == time(15, 0)


# Criacao (FR-003, FR-004 e cenarios 2.5 e 2.6)


def test_tarefa_nasce_a_fazer() -> None:
    assert _task().status is TaskStatus.TODO


def test_sem_responsavel_e_lembrete_de_quem_cria() -> None:
    task = new_task(task_id="t", title="x", created_by="u-1", idempotency_key="k", now=NOW)

    assert task.assignee_id == "u-1"
    assert task.reminder


def test_responsavel_igual_a_quem_cria_e_lembrete() -> None:
    task = new_task(
        task_id="t", title="x", created_by="u-1", assignee_id="u-1", idempotency_key="k", now=NOW
    )

    assert task.reminder
    assert is_reminder("u-1", "u-1")


def test_responsavel_colega_nao_e_lembrete() -> None:
    task = new_task(
        task_id="t", title="x", created_by="u-1", assignee_id="u-2", idempotency_key="k", now=NOW
    )

    assert not task.reminder


# Atraso (D7 e cenario 2.8)


def test_sem_prazo_nao_esta_atrasada() -> None:
    assert not is_overdue(_task(), NOW, TZ)


def test_prazo_de_ontem_esta_atrasado() -> None:
    assert is_overdue(_task(due_date=date(2026, 12, 7)), NOW, TZ)


def test_prazo_de_hoje_sem_hora_nao_esta_atrasado() -> None:
    assert not is_overdue(_task(due_date=TODAY), NOW, TZ)


def test_prazo_de_hoje_com_hora_passada_esta_atrasado() -> None:
    assert is_overdue(_task(due_date=TODAY, due_time=time(15, 29)), NOW, TZ)


def test_prazo_de_hoje_com_hora_futura_nao_esta_atrasado() -> None:
    assert not is_overdue(_task(due_date=TODAY, due_time=time(15, 31)), NOW, TZ)


def test_atraso_comeca_no_minuto_seguinte_ao_da_hora() -> None:
    # 15:30:20: ainda dentro do minuto do prazo.
    assert not is_overdue(_task(due_date=TODAY, due_time=time(15, 30)), NOW, TZ)


def test_dia_vem_do_fuso_e_nao_do_utc() -> None:
    # 01:00 UTC do dia 9 ainda e dia 8 em Sao Paulo: o prazo de hoje nao venceu.
    late_night = datetime(2026, 12, 9, 1, 0, tzinfo=UTC)

    assert not is_overdue(_task(due_date=TODAY), late_night, TZ)


def test_tarefa_concluida_nunca_esta_atrasada() -> None:
    task = _task(due_date=date(2026, 12, 1), status=TaskStatus.DONE)

    assert not is_overdue(task, NOW, TZ)
