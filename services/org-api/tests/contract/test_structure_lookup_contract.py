"""Contrato de `lookupPropertiesByIds` e `lookupJobTitlesByIds` (SPEC-022, T026; SPEC-002, T033).

Operacoes internas consumidas pelo Servico de Chat, com o token de servico do ADR-031. O
Servico de Arquivos tambem consome `lookupPropertiesByIds` (SPEC-002).
Os campos, os limites e a lista de consumidores sao copias do contrato de Estrutura
Organizacional (`PropertyLookupItem`, `JobTitleLookupItem`, `LookupIds` e
`x-sura-consumidor`), conferidas aqui.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient
from property_contract_support import ContractContext
from sura_common.service_auth import ServiceTokenVerifier
from sura_common.service_auth.testing import ServiceTokenIssuer

from org_api.api.dependencies import get_org_settings
from org_api.api.internal_auth import (
    INTERNAL_OPERATION_CONSUMERS,
    SERVICE_IDENTIFIER,
    get_service_token_verifier,
)
from org_api.application.history_recorder import NO_HISTORY
from org_api.domain.job_title import JobTitle, JobTitleData
from org_api.domain.property import Property, PropertyData, PropertyStatus, PropertyType
from org_api.domain.property_managers import PropertyManagerAssignment
from org_api.main import app
from org_api.settings import load_org_settings

PROPERTIES_PATH = "/api/v1/properties/lookup"
JOB_TITLES_PATH = "/api/v1/job-titles/lookup"
PATHS = {
    "lookupPropertiesByIds": PROPERTIES_PATH,
    "lookupJobTitlesByIds": JOB_TITLES_PATH,
}
OPERATIONS = sorted(PATHS)
# Campos de `PropertyLookupItem` e `JobTitleLookupItem` (`additionalProperties: false`).
PROPERTY_LOOKUP_ITEM_FIELDS = {"id", "name", "type", "status"}
JOB_TITLE_LOOKUP_ITEM_FIELDS = {"id", "name", "status"}
# `PropertyType`, `PropertyStatus` e `JobTitleStatus` do contrato.
PROPERTY_TYPES = {"hotel", "headquarters"}
STATUSES = {"active", "inactive"}
CHAT = "chat"
FILES = "arquivos"
TASKS = "gerenciamento-de-tarefas"
USERS = "usuarios"
# O `org-api` nao tem um SURA_ENV proprio de homologacao: ela roda como `production`.
PROTECTED_ENVS = ["development", "production"]
ISSUER = ServiceTokenIssuer()
NOW = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)


@pytest.fixture
def seeded(api: ContractContext) -> ContractContext:
    """Uma propriedade e um cargo em cada situacao."""

    api.repository.save(_property("property-1", "Hotel Centro", PropertyType.HOTEL), NO_HISTORY)
    api.repository.save(
        _property("property-2", "Sede", PropertyType.HEADQUARTERS).inactivate(NOW), NO_HISTORY
    )
    api.job_titles.save(_job_title("job-title-1", "Recepcionista"), NO_HISTORY)
    api.job_titles.save(_job_title("job-title-2", "Camareira").inactivate(NOW), NO_HISTORY)

    return api


def _property(property_id: str, name: str, property_type: PropertyType) -> Property:
    return Property(
        property_id=property_id,
        code=f"PRO-{property_id[-1].zfill(4)}",
        data=PropertyData(
            name=name,
            document=f"4690519300012{property_id[-1]}",
            type=property_type,
            status=PropertyStatus.ACTIVE,
            state_code="PR",
            city="Curitiba",
            zip_code="80000100",
            address_line="Avenida Central, 120 — Centro",
            managers=(PropertyManagerAssignment("user-10", primary=True, started_at=NOW),),
        ),
        created_at=NOW,
        updated_at=NOW,
    )


def _job_title(job_title_id: str, name: str) -> JobTitle:
    return JobTitle.new(
        job_title_id=job_title_id,
        code=f"CAR-{job_title_id[-1].zfill(4)}",
        data=JobTitleData(name=name),
        created_at=NOW,
    )


def _ids(*values: str) -> list[tuple[str, str]]:
    return [("id", value) for value in values]


def _items(response: Any) -> list[dict[str, Any]]:
    assert response.status_code == 200, response.text
    body = response.json()
    assert set(body) == {"success", "data"}
    assert body["success"] is True
    assert set(body["data"]) == {"items"}

    return body["data"]["items"]


def _error(response: Any) -> dict[str, Any]:
    body = response.json()
    assert body["success"] is False

    return body["error"]


# --- Campos e situacao ------------------------------------------------------------------


def test_ConsumidoresSaoOsDoContrato() -> None:
    # `x-sura-consumidor` das operacoes (SPEC-013, research D10; SPEC-002; SPEC-035, ADR-047).
    assert INTERNAL_OPERATION_CONSUMERS["lookupPropertiesByIds"] == {CHAT, USERS, FILES}
    assert INTERNAL_OPERATION_CONSUMERS["lookupJobTitlesByIds"] == {CHAT, USERS, TASKS}
    # SPEC-035, T072: conferida em `test_organizational_manager_contract.py`.
    assert INTERNAL_OPERATION_CONSUMERS["resolveOrganizationalManager"] == {TASKS}
    # SPEC-019, T009: conferida em `test_active_structure_tree_contract.py`.
    assert INTERNAL_OPERATION_CONSUMERS["getActiveStructureTree"] == {USERS}
    assert SERVICE_IDENTIFIER == "estrutura-organizacional"


def test_PropriedadeTemSoOsCamposDePropertyLookupItemEmQualquerSituacao(
    seeded: ContractContext,
) -> None:
    items = _items(
        seeded.client.get(PROPERTIES_PATH, params=_ids("property-1", "property-2"))
    )

    assert items == [
        {
            "id": "property-1",
            "name": "Hotel Centro",
            "type": "hotel",
            "status": "active",
        },
        {
            "id": "property-2",
            "name": "Sede",
            "type": "headquarters",
            "status": "inactive",
        },
    ]
    for item in items:
        assert set(item) == PROPERTY_LOOKUP_ITEM_FIELDS
        assert item["type"] in PROPERTY_TYPES
        assert item["status"] in STATUSES


def test_CargoTemSoOsCamposDeJobTitleLookupItemEmQualquerSituacao(
    seeded: ContractContext,
) -> None:
    items = _items(
        seeded.client.get(JOB_TITLES_PATH, params=_ids("job-title-1", "job-title-2"))
    )

    assert items == [
        {"id": "job-title-1", "name": "Recepcionista", "status": "active"},
        {"id": "job-title-2", "name": "Camareira", "status": "inactive"},
    ]
    for item in items:
        assert set(item) == JOB_TITLE_LOOKUP_ITEM_FIELDS
        assert item["status"] in STATUSES


def test_NaoExigeTokenDeUsuarioNemConsultaPermissoes(seeded: ContractContext) -> None:
    # Sem `x-sura-permissao` de usuario: a Auth API nao e consultada.
    _items(seeded.raw_client.get(PROPERTIES_PATH, params=_ids("property-1")))
    _items(seeded.raw_client.get(JOB_TITLES_PATH, params=_ids("job-title-1")))

    assert seeded.resolver.calls == []


# --- Ordem, repeticao e identificador inexistente --------------------------------------


@pytest.mark.parametrize(
    ("path", "ids", "expected"),
    [
        (
            PROPERTIES_PATH,
            ("property-2", "property-1", "property-2", "nao-existe", "property-1"),
            ["property-2", "property-1"],
        ),
        (
            JOB_TITLES_PATH,
            ("job-title-2", "nao-existe", "job-title-1", "job-title-2"),
            ["job-title-2", "job-title-1"],
        ),
    ],
    ids=["propriedades", "cargos"],
)
def test_SegueAOrdemInformadaRepetidoVoltaUmaVezEInexistenteFicaDeFora(
    seeded: ContractContext, path: str, ids: tuple[str, ...], expected: list[str]
) -> None:
    items = _items(seeded.client.get(path, params=_ids(*ids)))

    assert [item["id"] for item in items] == expected


@pytest.mark.parametrize("path", [PROPERTIES_PATH, JOB_TITLES_PATH])
def test_SoInexistentesDevolveListaVazia(seeded: ContractContext, path: str) -> None:
    assert _items(seeded.client.get(path, params=_ids("nao-existe"))) == []


def test_RotaNaoETratadaComoIdentificador(seeded: ContractContext) -> None:
    # `/lookup` declarada antes de `/{id}`: sem `id`, e 400 da consulta, e nao 404 ou 401.
    for path in (PROPERTIES_PATH, JOB_TITLES_PATH):
        response = seeded.client.get(path)

        assert response.status_code == 400
        assert _error(response)["code"] == "VALIDATION_ERROR"


# --- Limites dos identificadores (ADR-011) ----------------------------------------------


@pytest.mark.parametrize("path", [PROPERTIES_PATH, JOB_TITLES_PATH])
def test_Aceita100Identificadores(seeded: ContractContext, path: str) -> None:
    prefix = "property" if path == PROPERTIES_PATH else "job-title"
    ids = [f"{prefix}-1", *(f"nao-existe-{n}" for n in range(98)), f"{prefix}-2"]

    items = _items(seeded.client.get(path, params=_ids(*ids)))

    assert [item["id"] for item in items] == [f"{prefix}-1", f"{prefix}-2"]


@pytest.mark.parametrize("path", [PROPERTIES_PATH, JOB_TITLES_PATH])
@pytest.mark.parametrize(
    ("params", "field"),
    [
        ([], "id"),
        (_ids(*(f"id-{n}" for n in range(101))), "id"),
        (_ids(""), "id"),
        (_ids("x" * 65), "id"),
        ([*_ids("property-1"), ("status", "active")], "status"),
    ],
    ids=["sem-id", "101-ids", "id-vazio", "id-com-65", "parametro-desconhecido"],
)
def test_ForaDosLimitesRetorna400SemEcoarOValor(
    seeded: ContractContext, path: str, params: list[tuple[str, str]], field: str
) -> None:
    response = seeded.client.get(path, params=params)

    assert response.status_code == 400
    error = _error(response)
    assert error["code"] == "VALIDATION_ERROR"
    assert error["details"] == {"field": field}
    assert "x" * 65 not in response.text


@pytest.mark.parametrize("path", [PROPERTIES_PATH, JOB_TITLES_PATH])
def test_IdentificadorCom64CaracteresEAceito(
    seeded: ContractContext, path: str
) -> None:
    assert _items(seeded.client.get(path, params=_ids("x" * 64))) == []


# --- Token de servico fora de `local` e `test` (ADR-031) --------------------------------


def _use_environment(env: str) -> None:
    settings = load_org_settings({"SURA_ENV": env, "SERVICE_CLIENT_SECRET": "segredo-de-teste"})
    verifier = ServiceTokenVerifier(
        fetch_jwks=ISSUER.jwks, issuer=settings.jwt_issuer, audience=SERVICE_IDENTIFIER
    )
    app.dependency_overrides[get_org_settings] = lambda: settings
    app.dependency_overrides[get_service_token_verifier] = lambda: verifier


def _call(client: TestClient, operation: str, service_token: str | None = None) -> Any:
    headers = (
        {} if service_token is None else {"Authorization": f"Bearer {service_token}"}
    )
    ids = ("property-1",) if operation == "lookupPropertiesByIds" else ("job-title-1",)

    return client.get(PATHS[operation], params=_ids(*ids), headers=headers)


@pytest.mark.parametrize("env", ["local", "test"])
@pytest.mark.parametrize("operation", OPERATIONS)
def test_EmLocalETestDispensaOTokenDeServico(
    seeded: ContractContext, env: str, operation: str
) -> None:
    _use_environment(env)

    assert len(_items(_call(seeded.raw_client, operation))) == 1


@pytest.mark.parametrize("env", PROTECTED_ENVS)
@pytest.mark.parametrize("operation", OPERATIONS)
def test_ConsumidorChatComTokenDeServicoEAtendido(
    seeded: ContractContext, env: str, operation: str
) -> None:
    _use_environment(env)
    token = ISSUER.issue(caller=CHAT, audience=SERVICE_IDENTIFIER)

    assert len(_items(_call(seeded.raw_client, operation, token))) == 1


@pytest.mark.parametrize("env", PROTECTED_ENVS)
def test_ConsumidorArquivosComTokenDeServicoEAtendidoNaConsultaDePropriedades(
    seeded: ContractContext, env: str
) -> None:
    # SPEC-002: o Servico de Arquivos le o tipo da propriedade (ADR-054, item 2).
    _use_environment(env)
    token = ISSUER.issue(caller=FILES, audience=SERVICE_IDENTIFIER)

    [item] = _items(_call(seeded.raw_client, "lookupPropertiesByIds", token))

    assert item["id"] == "property-1"
    assert item["type"] == "hotel"


@pytest.mark.parametrize("env", PROTECTED_ENVS)
def test_ConsumidorTarefasComTokenDeServicoEAtendidoNosCargos(
    seeded: ContractContext, env: str
) -> None:
    # SPEC-035, T049: so `lookupJobTitlesByIds`; `lookupPropertiesByIds` continua so do Chat.
    _use_environment(env)
    token = ISSUER.issue(caller=TASKS, audience=SERVICE_IDENTIFIER)

    assert len(_items(_call(seeded.raw_client, "lookupJobTitlesByIds", token))) == 1
    response = _call(seeded.raw_client, "lookupPropertiesByIds", token)
    assert response.status_code == 403
    assert _error(response)["code"] == "FORBIDDEN"


@pytest.mark.parametrize("env", PROTECTED_ENVS)
@pytest.mark.parametrize("operation", OPERATIONS)
def test_ConsumidorUsuariosComTokenDeServicoEAtendido(
    seeded: ContractContext, env: str, operation: str
) -> None:
    # O Servico de Usuarios mostra o cargo e a propriedade de quem fica no 409
    # `USER_IS_PRIMARY_PROPERTY_MANAGER` (SPEC-013, research D10).
    _use_environment(env)
    token = ISSUER.issue(caller=USERS, audience=SERVICE_IDENTIFIER)

    assert len(_items(_call(seeded.raw_client, operation, token))) == 1


# Cada operacao com os servicos fora do `x-sura-consumidor` dela.
OUTSIDERS = [
    (operation, caller)
    for operation in OPERATIONS
    for caller in [FILES, "autenticacao-e-acessos"]
    if caller not in INTERNAL_OPERATION_CONSUMERS[operation]
]


@pytest.mark.parametrize("env", PROTECTED_ENVS)
@pytest.mark.parametrize(("operation", "caller"), OUTSIDERS)
def test_OutroConsumidorERecusadoCom403(
    seeded: ContractContext, env: str, operation: str, caller: str
) -> None:
    _use_environment(env)
    token = ISSUER.issue(caller=caller, audience=SERVICE_IDENTIFIER)

    response = _call(seeded.raw_client, operation, token)

    assert response.status_code == 403
    assert _error(response)["code"] == "FORBIDDEN"
    assert "items" not in response.text


@pytest.mark.parametrize("env", PROTECTED_ENVS)
@pytest.mark.parametrize("operation", OPERATIONS)
def test_SemTokenDeServicoRetorna401(
    seeded: ContractContext, env: str, operation: str
) -> None:
    _use_environment(env)

    response = _call(seeded.raw_client, operation)

    assert response.status_code == 401
    assert _error(response)["code"] == "AUTH_ACCESS_TOKEN_FAILED"


@pytest.mark.parametrize(
    "invalid_token",
    [
        "nao-e-um-jwt",
        ISSUER.issue(caller=CHAT, audience="usuarios"),
        ISSUER.issue(caller=CHAT, audience=SERVICE_IDENTIFIER, exp=1),
        ISSUER.issue(caller=CHAT, audience=SERVICE_IDENTIFIER, iss="outro-emissor"),
        ServiceTokenIssuer().issue(caller=CHAT, audience=SERVICE_IDENTIFIER),
    ],
    ids=[
        "malformado",
        "aud-de-outro-servico",
        "expirado",
        "outro-emissor",
        "outra-chave",
    ],
)
@pytest.mark.parametrize("operation", OPERATIONS)
def test_TokenDeServicoInvalidoRetorna401(
    seeded: ContractContext, operation: str, invalid_token: str
) -> None:
    _use_environment("production")

    response = _call(seeded.raw_client, operation, invalid_token)

    assert response.status_code == 401
    assert _error(response)["code"] == "AUTH_ACCESS_TOKEN_FAILED"


@pytest.mark.parametrize("operation", OPERATIONS)
def test_TokenDeServicoEConferidoAntesDaValidacao(
    seeded: ContractContext, operation: str
) -> None:
    _use_environment("production")

    response = seeded.raw_client.get(PATHS[operation])

    assert response.status_code == 401
