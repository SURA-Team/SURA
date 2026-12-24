"""O catalogo e o contrato de Notificacoes tem os mesmos tipos, modulos, telas e
parametros (SPEC-040, T019; FR-003 e SC-003).

O contrato e lido do YAML oficial, sem copia no teste: um tipo novo que entre so de um
lado quebra este teste, a nao ser com o esquema marcado como em ajuste
(`sura_common.contract_testing`). Os `params` de cada tipo vem da tabela da descricao de
`NotificationType`.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from sura_common.contract_testing import assert_matches_contract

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


def _assert_same_values(code: Iterable[str], schema_name: str) -> None:
    schema = _schema(schema_name)
    assert_matches_contract(code, schema["enum"], schema, schema_name)


def _names(cell: str) -> set[str]:
    return set(re.findall(r"`([^`]+)`", cell))


def test_tipos_iguais_aos_do_contrato() -> None:
    _assert_same_values(CATALOG.types, "NotificationType")


def test_modulos_iguais_aos_do_contrato() -> None:
    _assert_same_values(MODULES, "NotificationModule")
    for entry in CATALOG:
        assert entry.type.split(".")[0] == entry.module


def test_params_de_cada_tipo_iguais_aos_da_tabela_do_contrato() -> None:
    table = _params_table()

    assert_matches_contract(CATALOG.types, table, _schema("NotificationType"))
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
    used = {entry.target(ITEM_ID, {}).screen for entry in CATALOG} | {GROUPED_TARGET.screen}

    _assert_same_values(used, "NotificationScreen")


def test_destino_respeita_o_esquema_do_contrato() -> None:
    target_schema = _schema("NotificationTarget")["properties"]["params"]
    max_length = target_schema["additionalProperties"]["maxLength"]

    for entry in CATALOG:
        params = entry.target("x" * 64, {}).params
        assert len(params) <= target_schema["maxProperties"]
        assert all(len(value) <= max_length for value in params.values())


def test_consumidores_e_modulos_iguais_aos_do_contrato() -> None:
    operation = _contract()["paths"]["/notifications/events"]["post"]

    allowed = INTERNAL_OPERATION_CONSUMERS["publishNotifications"]
    assert allowed == set(CONSUMER_MODULES)
    assert_matches_contract(allowed, operation["x-sura-consumidor"], operation)
    description = operation["description"]
    for consumer, modules in CONSUMER_MODULES.items():
        sentence = re.split(r";|\.\s", description.split(f"`{consumer}`", 1)[1], maxsplit=1)[0]
        listed = {name.rstrip(".*") for name in _names(sentence)}
        assert_matches_contract(modules, listed, operation, consumer)


def _push_titles_table() -> dict[str, str]:
    """Tipo -> coluna "Push" da tabela de `NotificationType`."""

    titles: dict[str, str] = {}
    for line in _schema("NotificationType")["description"].splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) >= 6 and cells[0].startswith("`"):
            titles[cells[0].strip("`")] = cells[4]
    return titles


def test_tipos_de_tarefa_sem_params_e_com_o_titulo_do_contrato() -> None:
    # SPEC-037, T011 (FR-007, FR-009 e SC-003): os oito tipos `tasks.*` nao aceitam
    # `params`, abrem `taskDetail` com `taskId` e tem o titulo da tabela do contrato.
    table = _params_table()
    titles = _push_titles_table()
    task_types = {entry.type for entry in CATALOG if entry.module == "tasks"}

    assert len(task_types) == 8
    for notification_type in task_types:
        entry = CATALOG.get(notification_type)
        assert table[notification_type] == (set(), set())
        assert entry.title == titles[notification_type]
        target = entry.target(ITEM_ID, {})
        assert (target.screen, dict(target.params)) == ("taskDetail", {"taskId": ITEM_ID})
