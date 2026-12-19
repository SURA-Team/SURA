"""O catalogo e o contrato de Notificacoes tem os mesmos tipos, modulos, telas e
parametros (SPEC-040, T019; FR-003 e SC-003).

O contrato e lido do YAML oficial, sem copia no teste: um tipo novo que entre so de um
lado quebra este teste. Os `params` de cada tipo vem da tabela da descricao de
`NotificationType`.
"""

from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

from notifications_api.api.internal_auth import INTERNAL_OPERATION_CONSUMERS
from notifications_api.domain.catalog import (
    CATALOG,
    CONSUMER_MODULES,
    GROUPED_TARGET,
    INVITATION_CANCELLED,
    INVITATION_REASONS,
    MODULES,
)

CONTRACT = (
    Path(__file__).resolve().parents[4]
    / "docs/04-contratos/openapi/notificacoes.openapi.yaml"
)
ITEM_ID = "item-1"


@lru_cache
def _contract() -> dict[str, Any]:
    return yaml.safe_load(CONTRACT.read_text(encoding="utf-8"))


def _schema(name: str) -> dict[str, Any]:
    return _contract()["components"]["schemas"][name]


def _params_table() -> dict[str, tuple[set[str], set[str]]]:
    """Tipo -> (`params` obrigatorios, opcionais), da tabela de `NotificationType`."""

    table: dict[str, tuple[set[str], set[str]]] = {}
    for line in _schema("NotificationType")["description"].splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) < 4 or not cells[0].startswith("`"):
            continue
        notification_type = cells[0].strip("`")
        table[notification_type] = (_names(cells[2]), _names(cells[3]))
    return table


def _names(cell: str) -> set[str]:
    return set(re.findall(r"`([^`]+)`", cell))


def test_tipos_iguais_aos_do_contrato() -> None:
    assert CATALOG.types == set(_schema("NotificationType")["enum"])


def test_modulos_iguais_aos_do_contrato() -> None:
    assert set(MODULES) == set(_schema("NotificationModule")["enum"])
    for entry in CATALOG:
        assert entry.type.split(".")[0] == entry.module


def test_params_de_cada_tipo_iguais_aos_da_tabela_do_contrato() -> None:
    table = _params_table()

    assert set(table) == CATALOG.types
    for entry in CATALOG:
        required, optional = table[entry.type]
        assert entry.required_params == required, entry.type
        assert entry.optional_params == optional, entry.type


def test_motivos_do_convite_iguais_aos_do_contrato() -> None:
    description = _schema("NotificationType")["description"]
    reasons_paragraph = description.split("`reason` é o motivo", 1)[1].split("\n\n", 1)[0]

    assert _names(reasons_paragraph) - {"reason"} == INVITATION_REASONS
    assert "reason" in CATALOG.get(INVITATION_CANCELLED).required_params


def test_telas_do_catalogo_estao_no_contrato() -> None:
    screens = set(_schema("NotificationScreen")["enum"])
    used = {entry.target(ITEM_ID, {}).screen for entry in CATALOG} | {GROUPED_TARGET.screen}

    assert used == screens


def test_destino_respeita_o_esquema_do_contrato() -> None:
    target_schema = _schema("NotificationTarget")["properties"]["params"]
    max_length = target_schema["additionalProperties"]["maxLength"]

    for entry in CATALOG:
        params = entry.target("x" * 64, {}).params
        assert len(params) <= target_schema["maxProperties"]
        assert all(len(value) <= max_length for value in params.values())


def test_consumidores_e_modulos_iguais_aos_do_contrato() -> None:
    operation = _contract()["paths"]["/notifications/events"]["post"]

    assert set(operation["x-sura-consumidor"]) == set(CONSUMER_MODULES)
    assert INTERNAL_OPERATION_CONSUMERS["publishNotifications"] == set(
        operation["x-sura-consumidor"]
    )
    description = operation["description"]
    for consumer, modules in CONSUMER_MODULES.items():
        sentence = re.split(r";|\.\s", description.split(f"`{consumer}`", 1)[1], maxsplit=1)[0]
        assert {name.rstrip(".*") for name in _names(sentence)} == modules, consumer
