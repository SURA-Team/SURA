"""Cliente de `countStructureUserLinks` e os inspetores que o usam (SPEC-010, T016)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import httpx
import pytest
from users_api_sector_stub import UsersApiSectorStub

from org_api.application.errors import DependencyForbiddenError
from org_api.application.history_recorder import NO_HISTORY
from org_api.application.ports.job_title_usage_inspector import JobTitleUsage
from org_api.application.ports.sector_link_inspector import SectorBlockingLinks
from org_api.application.ports.structure_link_counter import (
    StructureLinkCount,
    StructureLinkCountUnavailableError,
)
from org_api.domain.property import PropertyType
from org_api.infrastructure.clients import (
    CircuitBreaker,
    UsersApiLinkCountClient,
    UsersApiStructureLinkCounter,
)
from org_api.infrastructure.repositories import (
    InMemoryPropertyTypeSectorRepository,
    InMemorySectorJobTitleRepository,
    PropertyTypeSectorLinkInspector,
    SectorListJobTitleUsageInspector,
)


def _counter(client: UsersApiLinkCountClient) -> UsersApiStructureLinkCounter:
    return UsersApiStructureLinkCounter(client, "token-usuario", "corr-1")


def _answering(
    handler: Callable[[httpx.Request], httpx.Response], max_retries: int = 1
) -> UsersApiStructureLinkCounter:
    return _counter(
        UsersApiLinkCountClient(
            client=httpx.Client(
                base_url="http://users-api/api/v1", transport=httpx.MockTransport(handler)
            ),
            circuit_breaker=CircuitBreaker(failure_threshold=5, reset_timeout_seconds=30),
            max_retries=max_retries,
        )
    )


def _item(**changes: Any) -> dict[str, Any]:
    return {
        "sectorId": "s-1",
        "jobTitleId": None,
        "linkedUsersCount": 2,
        "pendingInvitationsCount": 1,
    } | changes


def test_ContaOSetorComTokenECorrelacao() -> None:
    stub = UsersApiSectorStub()
    stub.structure_counts[("s-1", None)] = (7, 3)

    count = _counter(stub.client()).count_sector("s-1")

    assert count == StructureLinkCount(linked_users_count=7, pending_invitations_count=3)
    [request] = stub.requests
    assert request.url.path == "/api/v1/users/structure-link-counts"
    assert list(request.url.params.multi_items()) == [("sectorId", "s-1")]
    assert request.headers["Authorization"] == "Bearer token-usuario"
    assert request.headers["X-Correlation-ID"] == "corr-1"


def test_ContaOsCargosEmTodosOsSetoresSemRepetir() -> None:
    stub = UsersApiSectorStub()
    stub.structure_counts[(None, "c-1")] = (4, 0)

    counts = _counter(stub.client()).count_job_titles(["c-1", "c-2", "c-1"])

    assert counts == {"c-1": StructureLinkCount(4, 0), "c-2": StructureLinkCount(0, 0)}
    [request] = stub.requests
    assert list(request.url.params.multi_items()) == [("jobTitleId", "c-1"), ("jobTitleId", "c-2")]


def test_ContaOsCargosDentroDoSetor() -> None:
    stub = UsersApiSectorStub()
    stub.structure_counts[(None, "c-1")] = (9, 9)
    stub.structure_counts[("s-1", "c-1")] = (1, 2)

    counts = _counter(stub.client()).count_job_titles(["c-1"], sector_id="s-1")

    assert counts == {"c-1": StructureLinkCount(1, 2)}


def test_PedeOsCargosEmBlocosDeCem() -> None:
    stub = UsersApiSectorStub()
    ids = [f"c-{index}" for index in range(201)]
    stub.structure_counts[(None, "c-200")] = (5, 1)

    counts = _counter(stub.client()).count_job_titles(ids)

    assert list(counts) == ids
    assert counts["c-200"] == StructureLinkCount(5, 1)
    assert [len(r.url.params.get_list("jobTitleId")) for r in stub.requests] == [100, 100, 1]


def test_SemCargosNaoConsulta() -> None:
    stub = UsersApiSectorStub()

    assert _counter(stub.client()).count_job_titles([]) == {}
    assert stub.requests == []


def test_RepeteUmaVezAntesDeDesistir() -> None:
    stub = UsersApiSectorStub()
    stub.down = True

    with pytest.raises(StructureLinkCountUnavailableError):
        _counter(stub.client()).count_sector("s-1")

    assert len(stub.requests) == 2


def test_ARepeticaoQueRespondeDevolveAContagem() -> None:
    answers = iter(
        [
            httpx.Response(503),
            httpx.Response(200, json={"success": True, "data": {"items": [_item()]}}),
        ]
    )

    assert _answering(lambda request: next(answers)).count_sector("s-1") == StructureLinkCount(2, 1)


def test_O403VemComoCausaComAPermissaoExigida() -> None:
    def recusar(request: httpx.Request) -> httpx.Response:
        del request
        return httpx.Response(
            403,
            json={
                "success": False,
                "error": {
                    "code": "FORBIDDEN",
                    "message": "x",
                    "details": {"requiredPermission": "users.links.read"},
                },
            },
        )

    with pytest.raises(StructureLinkCountUnavailableError) as error:
        _answering(recusar).count_sector("s-1")

    assert isinstance(error.value.__cause__, DependencyForbiddenError)
    assert error.value.__cause__.required_permission == "users.links.read"


@pytest.mark.parametrize(
    "items",
    [
        [],
        None,
        [_item(sectorId="s-2")],
        [_item(jobTitleId="c-1")],
        [_item(linkedUsersCount=-1)],
        [_item(linkedUsersCount=True)],
        [_item(pendingInvitationsCount="1")],
        [{"sectorId": "s-1", "jobTitleId": None, "linkedUsersCount": 1}],
    ],
)
def test_RespostaForaDoContratoEIndisponibilidade(items: object) -> None:
    def responder(request: httpx.Request) -> httpx.Response:
        del request
        return httpx.Response(200, json={"success": True, "data": {"items": items}})

    with pytest.raises(StructureLinkCountUnavailableError):
        _answering(responder).count_sector("s-1")


def test_OInspetorDoSetorTrazAsContagensReais() -> None:
    stub = UsersApiSectorStub()
    stub.structure_counts[("s-1", None)] = (7, 3)
    types = InMemoryPropertyTypeSectorRepository()
    types.replace(PropertyType.HOTEL, ("s-1",), expected_version=1, history=NO_HISTORY)
    lists = InMemorySectorJobTitleRepository()
    lists.replace("s-1", ("c-1", "c-2"), expected_version=1, history=NO_HISTORY)
    lists.replace("s-2", ("c-3",), expected_version=1, history=NO_HISTORY)

    links = PropertyTypeSectorLinkInspector(
        types, _counter(stub.client()), lists
    ).find_blocking_links("s-1")

    assert links == SectorBlockingLinks(
        property_types=("hotel",),
        linked_users_count=7,
        pending_invitations_count=3,
        job_titles_count=2,
    )


def test_OInspetorDoCargoTrazAsContagensReais() -> None:
    stub = UsersApiSectorStub()
    stub.structure_counts[(None, "c-1")] = (4, 2)
    lists = InMemorySectorJobTitleRepository()
    lists.replace("s-1", ("c-1",), expected_version=1, history=NO_HISTORY)

    usage = SectorListJobTitleUsageInspector(lists, _counter(stub.client())).inspect("c-1")

    assert usage == JobTitleUsage(
        sectors_count=1, linked_users_count=4, pending_invitations_count=2
    )
