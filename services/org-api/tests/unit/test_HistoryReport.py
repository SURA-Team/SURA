"""Linhas e nome do arquivo do CSV do historico (SPEC-012, T033, D9; ADR-018)."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import pytest

from org_api.domain.csv_report import build_csv, csv_head, csv_rows
from org_api.domain.history import (
    FieldChange,
    HistoryAction,
    HistoryActor,
    HistoryEntry,
    HistoryOrigin,
    HistoryReference,
)
from org_api.domain.history_report import (
    HISTORY_REPORT_HEADER,
    NAME_UNAVAILABLE,
    history_report_file_name,
    history_report_rows,
)
from org_api.domain.scope import HistoryTarget

MARINA = HistoryReference("user-010", "Marina Souza")
PAULO = HistoryReference("user-021", "Paulo Lima")
NAMELESS = HistoryReference("user-099", None)


def _entry(*changes: FieldChange, **values: Any) -> HistoryEntry:
    defaults: dict[str, Any] = {
        "action": HistoryAction.UPDATED,
        "occurred_at": datetime(2026, 11, 17, 13, 42, 59, tzinfo=UTC),
        "actor": HistoryActor("user-010", "Marina Souza"),
    }

    return HistoryEntry(
        entry_id="item", target=HistoryTarget.SECTOR, changes=changes, **{**defaults, **values}
    )


def _row(*changes: FieldChange, **values: Any) -> tuple[str, ...]:
    [row] = history_report_rows([_entry(*changes, **values)])

    return row


def test_LinhaDoExemploDoContrato() -> None:
    change = FieldChange(
        "managers", ["user-021"], ["user-010", "user-021"], (PAULO,), (MARINA, PAULO)
    )

    assert _row(change, action=HistoryAction.MANAGERS_CHANGED) == (
        "17/11/2026 10:42",
        "Troca de responsáveis",
        "Marina Souza",
        "Responsáveis",
        "Paulo Lima",
        "Marina Souza, Paulo Lima",
        "",
    )
    assert len(HISTORY_REPORT_HEADER) == 7


def test_UmaLinhaPorCampoComAsColunasDoItemRepetidas() -> None:
    rows = list(
        history_report_rows(
            [
                _entry(
                    FieldChange("name", "Recepção", "Recepção Central"),
                    FieldChange("type", "operational", "administrative"),
                    reason="Nova estrutura",
                ),
                _entry(action=HistoryAction.INACTIVATED, reason="Fim da obra"),
            ]
        )
    )

    item = ("17/11/2026 10:42", "Edição", "Marina Souza")
    assert rows == [
        (*item, "Nome do setor", "Recepção", "Recepção Central", "Nova estrutura"),
        (*item, "Tipo do setor", "Operacional", "Administrativo", "Nova estrutura"),
        ("17/11/2026 10:42", "Inativação", "Marina Souza", "", "", "", "Fim da obra"),
    ]


def test_NomeNaoObtidoNaGravacaoSaiComOTextoDoAplicativo() -> None:
    change = FieldChange("managers", [], ["user-010", "user-099"], (), (MARINA, NAMELESS))

    row = _row(change, actor=HistoryActor("user-099", None))

    assert row[2] == NAME_UNAVAILABLE
    assert row[4:6] == ("", f"Marina Souza, {NAME_UNAVAILABLE}")
    assert "user-099" not in str(row)


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        (
            FieldChange("jobTitles", [], ["jt-1"], (), (HistoryReference("jt-1", "Guia"),)),
            ("Cargos", "", "Guia"),
        ),
        (
            FieldChange("propertyTypes", ["hotel"], ["hotel", "headquarters"]),
            ("Tipos de propriedade", "Hotéis", "Hotéis, Sedes"),
        ),
        (FieldChange("name", None, "Recepção"), ("Nome do setor", "", "Recepção")),
        # Um campo ou codigo sem rotulo nao corta o arquivo: sai como foi gravado.
        (FieldChange("type", "extinto", None), ("Tipo do setor", "extinto", "")),
        (FieldChange("novo", 1, 2), ("novo", "1", "2")),
    ],
)
def test_RotulosDosCamposEDosValores(change: FieldChange, expected: tuple[str, ...]) -> None:
    assert _row(change)[3:6] == expected


def test_TodaAcaoTemRotulo() -> None:
    labels = {_row(action=action)[1] for action in HistoryAction}

    assert labels == {
        "Cadastro",
        "Edição",
        "Inativação",
        "Reativação",
        "Troca de responsáveis",
        "Vínculos",
    }


def test_OrigemDoEfeitoAutomaticoNaoEntraEmMotivo() -> None:
    assert _row(origin=HistoryOrigin.USER_TRANSFERRED)[6] == ""


def test_HoraEDeBrasiliaInclusiveNaViradaDoDia() -> None:
    assert _row(occurred_at=datetime(2026, 12, 1, 2, 30, tzinfo=UTC))[0] == "30/11/2026 23:30"


@pytest.mark.parametrize("value", ["=1+1", "+55", "-1", "@SUM(A1)", "\t=1", "\r=1"])
def test_FormulaENeutralizadaEmTodaColunaComTextoDigitado(value: str) -> None:
    rows = history_report_rows(
        [
            _entry(
                FieldChange("name", value, value),
                FieldChange(
                    "managers", [], ["u"], (), (HistoryReference("u", value),)
                ),
                actor=HistoryActor("u", value),
                reason=value,
            )
        ]
    )

    content = csv_rows(rows).decode("utf-8")

    assert content.count(f"'{value}") == 7
    assert content.count(value) == 7


def test_BlocosSeguidosFormamOMesmoArquivoDeUmaVez() -> None:
    rows = [("a", "b;c"), ("=1", 'd "e"'), ("ç", "")]

    blocks = csv_head(("X", "Y")) + csv_rows(rows[:1]) + csv_rows(rows[1:]) + csv_rows([])

    assert blocks == build_csv(("X", "Y"), rows)


@pytest.mark.parametrize(
    ("sector_name", "expected"),
    [
        ("Recepção", "historico-setor-recepcao-2026-11-17.csv"),
        ("  Alimentos & Bebidas / A&B ", "historico-setor-alimentos-bebidas-a-b-2026-11-17.csv"),
        ('x"; filename=../../a.exe\r\nSet-Cookie: a', None),
        ("客房部", "historico-setor-2026-11-17.csv"),
        ("=1+1", "historico-setor-1-1-2026-11-17.csv"),
        ("a" * 200, f"historico-setor-{'a' * 60}-2026-11-17.csv"),
    ],
)
def test_NomeDoArquivoSoTemLetrasNumerosEHifens(sector_name: str, expected: str | None) -> None:
    name = history_report_file_name(sector_name, datetime(2026, 11, 18, 2, 0, tzinfo=UTC))

    assert expected is None or name == expected
    assert name.endswith("-2026-11-17.csv")
    assert name.isascii()
    assert name.removesuffix(".csv").replace("-", "").isalnum()
