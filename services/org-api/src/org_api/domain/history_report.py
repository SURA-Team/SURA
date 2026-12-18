"""Linhas do CSV do historico do setor na propriedade (SPEC-012, D9; ADR-018).

Cada campo alterado ocupa uma linha, com as colunas do item repetidas; o item sem campos
ocupa uma linha so. Os nomes sao os gravados no item: nada e consultado aqui (FR-014). A
formatacao do arquivo, inclusive a protecao contra formula, e de `csv_report.py`.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Iterator, Sequence
from datetime import datetime, timedelta, timezone
from typing import Any

from org_api.domain.csv_report import format_date_br
from org_api.domain.history import (
    JOB_TITLES_FIELD,
    MANAGERS_FIELD,
    PROPERTY_TYPES_FIELD,
    FieldChange,
    HistoryAction,
    HistoryEntry,
    HistoryReference,
)
from org_api.domain.property import PropertyType
from org_api.domain.search_text import normalize_search_text
from org_api.domain.sector import SECTOR_TYPE_LABELS

HISTORY_REPORT_HEADER = (
    "Data e hora",
    "Ação",
    "Quem alterou",
    "Campo",
    "Valor anterior",
    "Novo valor",
    "Motivo",
)
# Nome que nao foi possivel obter na gravacao: o mesmo texto do aplicativo.
NAME_UNAVAILABLE = "Nome indisponível no momento"
# Horario de Brasilia. O Brasil nao tem horario de verao desde 2019, entao o deslocamento e
# fixo, sem depender da base de fusos do sistema.
BRASILIA = timezone(timedelta(hours=-3))

# Rotulos da secao 4.6 da Especificacao de UX/UI de Estrutura Organizacional.
_ACTION_LABELS = {
    HistoryAction.CREATED: "Cadastro",
    HistoryAction.UPDATED: "Edição",
    HistoryAction.INACTIVATED: "Inativação",
    HistoryAction.ACTIVATED: "Reativação",
    HistoryAction.MANAGERS_CHANGED: "Troca de responsáveis",
    HistoryAction.LINKS_CHANGED: "Vínculos",
}
# Rotulos do cadastro do setor. Sao os campos que o historico do setor e o do setor na
# propriedade podem ter (D5 e D6).
_TYPE_FIELD = "type"
_FIELD_LABELS = {
    "name": "Nome do setor",
    _TYPE_FIELD: "Tipo do setor",
    MANAGERS_FIELD: "Responsáveis",
    JOB_TITLES_FIELD: "Cargos",
    PROPERTY_TYPES_FIELD: "Tipos de propriedade",
}
# O codigo sem rotulo sai como foi gravado: um erro aqui cortaria o arquivo no meio.
_SECTOR_TYPES = {item.value: label for item, label in SECTOR_TYPE_LABELS.items()}
_PROPERTY_TYPES = {
    PropertyType.HOTEL.value: "Hotéis",
    PropertyType.HEADQUARTERS.value: "Sedes",
}
_FILE_NAME_SECTOR_MAX_LENGTH = 60


def history_report_rows(entries: Iterable[HistoryEntry]) -> Iterator[tuple[str, ...]]:
    """As linhas do arquivo, na ordem dos itens e, em cada um, na ordem dos campos."""

    for entry in entries:
        item = (
            _format_instant(entry.occurred_at),
            _ACTION_LABELS[entry.action],
            entry.actor.name or NAME_UNAVAILABLE,
        )
        reason = entry.reason or ""
        if not entry.changes:
            yield (*item, "", "", "", reason)
        for change in entry.changes:
            yield (*item, *_change_cells(change), reason)


def history_report_file_name(sector_name: str, now: datetime) -> str:
    """`historico-setor-recepcao-2026-11-17.csv`, com a data de Brasilia.

    Do nome do setor ficam so letras sem acento, numeros e hifens: o resto poderia quebrar
    o cabecalho `Content-Disposition` ou virar caminho na maquina de quem baixa.
    """

    slug = re.sub(r"[^a-z0-9]+", "-", normalize_search_text(sector_name))
    slug = slug[:_FILE_NAME_SECTOR_MAX_LENGTH].strip("-")
    day = now.astimezone(BRASILIA).date().isoformat()

    return "-".join(part for part in ("historico-setor", slug, day) if part) + ".csv"


def _format_instant(value: datetime) -> str:
    local = value.astimezone(BRASILIA)

    return f"{format_date_br(local)} {local:%H:%M}"


def _change_cells(change: FieldChange) -> tuple[str, str, str]:
    return (
        _FIELD_LABELS.get(change.field, change.field),
        _value_cell(change.field, change.previous_value, change.previous_references),
        _value_cell(change.field, change.new_value, change.new_references),
    )


def _value_cell(field: str, value: Any, references: Sequence[HistoryReference] | None) -> str:
    """Nomes das referencias, rotulos dos codigos ou o proprio valor; vazio sem valor."""

    if references is not None:
        return ", ".join(reference.name or NAME_UNAVAILABLE for reference in references)
    if value is None:
        return ""
    if field == PROPERTY_TYPES_FIELD:
        return ", ".join(_PROPERTY_TYPES.get(code, code) for code in value)
    if field == _TYPE_FIELD:
        return _SECTOR_TYPES.get(value, value)

    return str(value)
