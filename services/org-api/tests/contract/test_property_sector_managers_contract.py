"""Contrato de `getPropertySectorManagers` e `replacePropertySectorManagers` (SPEC-009,
T034): casos US2-1 a US2-8, o 428 sem `If-Match`, a ordem das respostas da pesquisa (D8),
"Troca sem mudanca", "Troca sem quem entra" e o 503 sem o Servico de Usuarios."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from property_contract_support import (
    ADMIN_TOKEN,
    READER_TOKEN,
    SECTOR_MANAGERS_TOKEN,
    ContractContext,
)
from property_sector_contract_support import (
    ASSIGNED_AT,
    ScopedSectors,
    SectorSetup,
    make_collaborators,
    put_managers,
    scoped_sectors,
    seed_managers,
    setup_sector,
)

from org_api.domain.audit import AuditAction
from org_api.domain.permissions import PROPERTY_SECTOR_MANAGERS_UPDATE

INVALID_BODY = {"managers": [{"userId": "user-21", "extra": True}]}


@pytest.fixture
def setup(api: ContractContext) -> SectorSetup:
    """Setor com cinco colaboradores, `user-21` a `user-25`, e lista vazia na versao 1."""

    created = setup_sector(api)
    make_collaborators(api, created, "user-21", "user-22", "user-23", "user-24", "user-25")

    return created


def _version(api: ContractContext, setup: SectorSetup) -> int:
    return api.sector_managers.get(*setup.pair).version


def _replaced_events(api: ContractContext) -> list:  # type: ignore[type-arg]
    return [
        event
        for event in api.audit.list_events()
        if event.action is AuditAction.PROPERTY_SECTOR_MANAGERS_REPLACED
    ]


def _assert_validation(response, field: str) -> None:  # type: ignore[no-untyped-def]
    assert response.status_code == 400, response.text
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert error["details"] == {"field": field}


# getPropertySectorManagers


def test_ConsultaTrazAListaAReferenciaEOMesmoETagDoDetalhe(
    api: ContractContext, setup: SectorSetup
) -> None:
    seed_managers(api, setup, ("user-21", True), ("user-22", False))

    response = api.raw_client.get(setup.managers_url, headers=api.headers(READER_TOKEN))
    detail = api.raw_client.get(setup.detail_url, headers=api.headers(READER_TOKEN))

    assert response.status_code == 200
    assert response.headers["ETag"] == detail.headers["ETag"] == '"v2"'
    assert response.json() == {
        "success": True,
        "data": {
            "propertyId": setup.property_id,
            "sectorId": setup.sector_id,
            "managers": [
                {"id": "user-21", "name": "Responsável user-21", "primary": True},
                {"id": "user-22", "name": "Responsável user-22", "primary": False},
            ],
            "reference": {
                "source": "sector",
                "manager": {"id": "user-21", "name": "Responsável user-21"},
            },
        },
    }


def test_ConsultaDeSetorForaDoTipoE404(api: ContractContext, setup: SectorSetup) -> None:
    response = api.raw_client.get(
        SectorSetup(setup.property_id, "sector-inexistente").managers_url,
        headers=api.headers(READER_TOKEN),
    )

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "SECTOR_NOT_FOUND"


# replacePropertySectorManagers


def test_TrocaValidaComPrincipalGravaEDevolveONovoETag(
    api: ContractContext, setup: SectorSetup
) -> None:
    """US2-1, com o evento so com identificadores (research D10)."""

    response = put_managers(
        api,
        setup,
        [{"userId": "user-22", "primary": False}, {"userId": "user-21", "primary": True}],
    )

    assert response.status_code == 200, response.text
    assert response.headers["ETag"] == '"v2"'
    assert response.json()["data"] == {
        "propertyId": setup.property_id,
        "sectorId": setup.sector_id,
        "managers": [
            {"id": "user-21", "name": "Responsável user-21", "primary": True},
            {"id": "user-22", "name": "Responsável user-22", "primary": False},
        ],
        "reference": {
            "source": "sector",
            "manager": {"id": "user-21", "name": "Responsável user-21"},
        },
    }
    # Uma conferencia, so com quem entra, com a propriedade e o setor (research D4).
    assert api.managers.sector_lookup_calls == [
        (("user-22", "user-21"), setup.property_id, setup.sector_id)
    ]
    [event] = _replaced_events(api)
    assert event.resource_type == "propertySector"
    assert event.resource_id == f"{setup.property_id}/{setup.sector_id}"
    assert event.user_id == "admin-setor-1"
    assert event.metadata == {
        "propertyId": setup.property_id,
        "sectorId": setup.sector_id,
        "addedUserIds": ["user-21", "user-22"],
        "removedUserIds": [],
        "previousPrimaryUserId": None,
        "newPrimaryUserId": "user-21",
        "version": 2,
    }


@pytest.mark.parametrize("item", [{"userId": "user-21", "primary": False}, {"userId": "user-21"}])
def test_UmUnicoItemViraOPrincipal(api: ContractContext, setup: SectorSetup, item) -> None:  # type: ignore[no-untyped-def]
    """US2-2: `primary` falso ou omitido."""

    response = put_managers(api, setup, [item])

    assert response.json()["data"]["managers"] == [
        {"id": "user-21", "name": "Responsável user-21", "primary": True}
    ]


@pytest.mark.parametrize(
    "managers",
    [
        [{"userId": "user-21"}, {"userId": "user-22"}],
        [{"userId": "user-21", "primary": True}, {"userId": "user-22", "primary": True}],
    ],
    ids=["sem-principal", "dois-principais"],
)
def test_DoisOuMaisSemUmPrincipalSaoRecusadosNaLista(
    api: ContractContext, setup: SectorSetup, managers
) -> None:  # type: ignore[no-untyped-def]
    """US2-3 e `RN-ORG-43`: o servidor nunca promove um adicional por conta propria."""

    response = put_managers(api, setup, managers)

    _assert_validation(response, "managers")
    assert _version(api, setup) == 1


def test_ListaVaziaEAceitaEAReferenciaVoltaAPropriedade(
    api: ContractContext, setup: SectorSetup
) -> None:
    """US2-4 (`RN-ORG-48`)."""

    seed_managers(api, setup, ("user-21", True))

    response = put_managers(api, setup, [], etag='"v2"')

    assert response.status_code == 200
    assert response.headers["ETag"] == '"v3"'
    assert response.json()["data"]["managers"] == []
    assert response.json()["data"]["reference"] == {
        "source": "property",
        "manager": {"id": "user-10", "name": "Responsável user-10"},
    }
    assert _replaced_events(api)[0].metadata["removedUserIds"] == ["user-21"]


def test_MaisDeCincoERecusadoNaLista(api: ContractContext, setup: SectorSetup) -> None:
    managers = [{"userId": f"user-2{i}", "primary": i == 1} for i in range(1, 7)]

    response = put_managers(api, setup, managers)

    _assert_validation(response, "managers")
    assert api.managers.sector_lookup_calls == []


def test_UsuarioRepetidoERecusadoNaPosicaoDaRepeticao(
    api: ContractContext, setup: SectorSetup
) -> None:
    managers = [
        {"userId": "user-21", "primary": True},
        {"userId": "user-22"},
        {"userId": "user-21"},
    ]

    response = put_managers(api, setup, managers)

    _assert_validation(response, "managers[2].userId")
    # O valor nao aparece na resposta.
    assert "user-21" not in response.text


@pytest.mark.parametrize("who", ["user-90", "user-inativo", "user-desconhecido"])
def test_QuemNaoEColaboradorAtivoDoSetorERecusadoNoItem(
    api: ContractContext, setup: SectorSetup, who: str
) -> None:
    """US2-5: sem vinculo no par, inativo ou inexistente, e nada e gravado."""

    api.managers.inactive_ids.add("user-inativo")
    make_collaborators(api, setup, "user-inativo")

    response = put_managers(
        api, setup, [{"userId": "user-21", "primary": True}, {"userId": who}]
    )

    _assert_validation(response, "managers[1].userId")
    assert who not in response.text
    assert _version(api, setup) == 1
    assert _replaced_events(api) == []


def test_ETagAntigoE412ESemIfMatchE428(api: ContractContext, setup: SectorSetup) -> None:
    """US2-6."""

    seed_managers(api, setup, ("user-21", True))
    body = [{"userId": "user-22"}]

    stale = put_managers(api, setup, body, etag='"v1"')
    malformed = put_managers(api, setup, body, etag="v2")
    missing = put_managers(api, setup, body, etag=None)

    assert stale.status_code == 412
    assert stale.json()["error"]["code"] == "PRECONDITION_FAILED"
    assert malformed.status_code == 412
    assert missing.status_code == 428
    assert missing.json()["error"]["code"] == "PRECONDITION_REQUIRED"
    assert _version(api, setup) == 2


def test_SemAPermissaoPropriaE403(api: ContractContext, setup: SectorSetup) -> None:
    """US2-7: `structures.properties.read` e `structures.properties.update` nao bastam."""

    for token in (READER_TOKEN, ADMIN_TOKEN):
        response = put_managers(api, setup, [{"userId": "user-21"}], token=token)

        assert response.status_code == 403
        assert response.json()["error"]["details"] == {
            "requiredPermission": PROPERTY_SECTOR_MANAGERS_UPDATE
        }


def test_PropriedadeInativaE409(api: ContractContext, setup: SectorSetup) -> None:
    """US2-8."""

    inactivated = api.client.post(
        f"/api/v1/properties/{setup.property_id}/inactivate", headers=api.headers()
    )
    assert inactivated.status_code == 200, inactivated.text

    response = put_managers(api, setup, [{"userId": "user-21"}])

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "PROPERTY_ALREADY_INACTIVE"


def test_UsersApiIndisponivelE503ENadaEGravado(api: ContractContext, setup: SectorSetup) -> None:
    api.managers.lookup_available = False

    response = put_managers(api, setup, [{"userId": "user-21"}])

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
    assert _version(api, setup) == 1


def test_TrocaSemMudancaNaoGeraEventoNemNovaVersao(
    api: ContractContext, setup: SectorSetup
) -> None:
    seed_managers(api, setup, ("user-21", True), ("user-22", False))

    response = put_managers(
        api,
        setup,
        [{"userId": "user-22"}, {"userId": "user-21", "primary": True}],
        etag='"v2"',
    )

    assert response.status_code == 200
    assert response.headers["ETag"] == '"v2"'
    assert _replaced_events(api) == []
    # Uma so chamada, com o setor e todos da lista, so para os nomes (DEC-058, q2).
    assert [set(ids) for ids, *_ in api.managers.sector_lookup_calls] == [{"user-21", "user-22"}]


def test_TrocaSemQuemEntraNaoDependeDoUsersApi(api: ContractContext, setup: SectorSetup) -> None:
    """Retirar um adicional e manter o principal nao confere ninguem: com o Servico de
    Usuarios fora, a troca passa, e os nomes saem omitidos."""

    seed_managers(api, setup, ("user-21", True), ("user-22", False))
    api.managers.lookup_available = False

    response = put_managers(api, setup, [{"userId": "user-21", "primary": True}], etag='"v2"')

    assert response.status_code == 200, response.text
    assert response.json()["data"]["managers"] == [{"id": "user-21", "primary": True}]
    # A chamada unica (DEC-058, q2) falhou, mas ninguem entra: a troca segue sem os nomes.
    assert [ids for ids, *_ in api.managers.sector_lookup_calls] == [("user-21",)]
    assert _version(api, setup) == 3


def test_QuemFicaMantemInicioEAutoria(api: ContractContext, setup: SectorSetup) -> None:
    """`RN-ORG-54`: o inicio e o autor de quem continua nao mudam na troca."""

    seed_managers(api, setup, ("user-21", True))

    put_managers(
        api, setup, [{"userId": "user-21"}, {"userId": "user-22", "primary": True}], etag='"v2"'
    )

    stored = {manager.user_id: manager for manager in api.sector_managers.get(*setup.pair).managers}
    assert (stored["user-21"].assigned_at, stored["user-21"].assigned_by) == (
        ASSIGNED_AT,
        "admin-antigo",
    )
    assert stored["user-22"].assigned_by == "admin-setor-1"
    assert stored["user-22"].primary is True


@pytest.mark.parametrize(
    "body",
    [
        INVALID_BODY,
        {"managers": [{"userId": ""}]},
        {"managers": "user-21"},
        {},
        {"managers": [], "outro": 1},
    ],
    ids=["campo-desconhecido-no-item", "userId-vazio", "nao-e-lista", "sem-managers", "campo-extra"],
)
def test_CorpoInvalidoE400(api: ContractContext, setup: SectorSetup, body) -> None:  # type: ignore[no-untyped-def]
    response = put_managers(api, setup, None, body=body)

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_JsonInvalidoE400(api: ContractContext, setup: SectorSetup) -> None:
    response = api.raw_client.put(
        setup.managers_url,
        content=b"{managers",
        headers={**api.headers(SECTOR_MANAGERS_TOKEN), "If-Match": '"v1"'},
    )

    assert response.status_code == 400


# Ordem das respostas na troca (research D8): 401, 403, 404, 428, 400 do corpo, 409, 412,
# 400 do responsavel conferido e 503.


def test_OrdemSemTokenVem401AntesDeTudo(api: ContractContext, setup: SectorSetup) -> None:
    response = api.raw_client.put(setup.managers_url, json=INVALID_BODY)

    assert response.status_code == 401


def test_Ordem403AntesDe404(api: ContractContext, setup: SectorSetup) -> None:
    missing = SectorSetup("property-inexistente", setup.sector_id)

    response = put_managers(api, missing, None, etag=None, token=READER_TOKEN, body=INVALID_BODY)

    assert response.status_code == 403


def test_Ordem404AntesDe428EDoCorpo(api: ContractContext, setup: SectorSetup) -> None:
    missing = SectorSetup(setup.property_id, "sector-inexistente")

    response = put_managers(api, missing, None, etag=None, body=INVALID_BODY)

    assert response.status_code == 404


def test_Ordem428AntesDoCorpo(api: ContractContext, setup: SectorSetup) -> None:
    response = put_managers(api, setup, None, etag=None, body=INVALID_BODY)

    assert response.status_code == 428


def test_OrdemCorpoAntesDe409EDe412(api: ContractContext, setup: SectorSetup) -> None:
    api.client.post(f"/api/v1/properties/{setup.property_id}/inactivate", headers=api.headers())

    invalid = put_managers(api, setup, None, etag='"v9"', body=INVALID_BODY)
    without_primary = put_managers(
        api, setup, [{"userId": "user-21"}, {"userId": "user-22"}], etag='"v9"'
    )

    assert invalid.status_code == 400
    _assert_validation(without_primary, "managers")


def test_Ordem409AntesDe412(api: ContractContext, setup: SectorSetup) -> None:
    api.client.post(f"/api/v1/properties/{setup.property_id}/inactivate", headers=api.headers())

    response = put_managers(api, setup, [{"userId": "user-21"}], etag='"v9"')

    assert response.status_code == 409


def test_Ordem412AntesDaConferenciaDoResponsavel(
    api: ContractContext, setup: SectorSetup
) -> None:
    api.managers.lookup_available = False

    response = put_managers(api, setup, [{"userId": "user-90"}], etag='"v9"')

    assert response.status_code == 412
    assert api.managers.sector_lookup_calls == []


# Escopo `property` de `structures.propertySectorManagers.update` (ADR-036; research D8)


@pytest.fixture
def scope() -> Iterator[ScopedSectors]:
    yield from scoped_sectors(PROPERTY_SECTOR_MANAGERS_UPDATE)


def test_ComEscopoTrocaNaPropriaPropriedade(scope: ScopedSectors) -> None:
    make_collaborators(scope.ctx, scope.own, "user-21")

    response = put_managers(scope.ctx, scope.own, [{"userId": "user-21"}], token="PR")

    assert response.status_code == 200, response.text


@pytest.mark.parametrize("profile", ["PR", "SV"])
def test_ComEscopoOutraPropriedadeOuSemVinculoE403(scope: ScopedSectors, profile: str) -> None:
    target = scope.other if profile == "PR" else scope.own

    response = put_managers(scope.ctx, target, [{"userId": "user-21"}], token=profile)

    assert response.status_code == 403
