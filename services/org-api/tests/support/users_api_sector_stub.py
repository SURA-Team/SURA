"""Servico de Usuarios simulado no transporte HTTP para `countSectorUserLinks` (TASK-USER-012),
`countStructureUserLinks` e `countPropertyUserLinks` (SPEC-010).

Segue o contrato de Usuarios: um item por par setor e propriedade pedido, sem repeticao, na
ordem dos setores e, em cada setor, na das propriedades; par sem contagem vale zero. Pelo
ADR-021, o resultado nao demonstra sozinho a integracao com o servico real.
"""

from __future__ import annotations

from collections.abc import Iterable

import httpx

from org_api.infrastructure.clients import CircuitBreaker, UsersApiLinkCountClient


class UsersApiSectorStub:
    def __init__(self) -> None:
        # (setor, propriedade) -> (usuarios com vinculo, convites pendentes)
        self.counts: dict[tuple[str, str], tuple[int, int]] = {}
        # (setor ou None, cargo ou None) -> (usuarios com vinculo, convites pendentes)
        self.structure_counts: dict[tuple[str | None, str | None], tuple[int, int]] = {}
        # propriedade -> (colaboradores com vinculo, convites pendentes)
        self.property_counts: dict[str, tuple[int, int]] = {}
        self.down = False
        self.status_code = 200
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.down:
            raise httpx.ConnectError("Servico de Usuarios fora do ar", request=request)
        if self.status_code != 200:
            return httpx.Response(self.status_code, json={"success": False})

        if request.url.path.endswith("/users/structure-link-counts"):
            return self._structure_counts(request)
        if request.url.path.endswith("/users/link-counts"):
            return self._property_counts(request)
        if request.url.path.endswith("/users/property-job-titles"):
            return _items(
                {"propertyId": property_id, "jobTitleIds": []}
                for property_id in request.url.params.get_list("propertyId")
            )

        sectors = list(dict.fromkeys(request.url.params.get_list("sectorId")))
        properties = list(dict.fromkeys(request.url.params.get_list("propertyId")))
        items = []
        for sector_id in sectors:
            for property_id in properties:
                linked, pending = self.counts.get((sector_id, property_id), (0, 0))
                items.append(
                    {
                        "sectorId": sector_id,
                        "propertyId": property_id,
                        "linkedUsersCount": linked,
                        "pendingInvitationsCount": pending,
                    }
                )

        return httpx.Response(200, json={"success": True, "data": {"items": items}})

    def _property_counts(self, request: httpx.Request) -> httpx.Response:
        return _items(
            {
                "propertyId": property_id,
                "collaboratorsCount": self.property_counts.get(property_id, (0, 0))[0],
                "pendingInvitationsCount": self.property_counts.get(property_id, (0, 0))[1],
            }
            for property_id in request.url.params.get_list("propertyId")
        )

    def _structure_counts(self, request: httpx.Request) -> httpx.Response:
        sector_id = request.url.params.get("sectorId")
        job_titles = list(dict.fromkeys(request.url.params.get_list("jobTitleId"))) or [None]
        items = []
        for job_title_id in job_titles:
            linked, pending = self.structure_counts.get((sector_id, job_title_id), (0, 0))
            items.append(
                {
                    "sectorId": sector_id,
                    "jobTitleId": job_title_id,
                    "linkedUsersCount": linked,
                    "pendingInvitationsCount": pending,
                }
            )

        return httpx.Response(200, json={"success": True, "data": {"items": items}})

    def client(self) -> UsersApiLinkCountClient:
        return UsersApiLinkCountClient(
            client=httpx.Client(
                base_url="http://users-api/api/v1", transport=httpx.MockTransport(self)
            ),
            circuit_breaker=CircuitBreaker(failure_threshold=2, reset_timeout_seconds=30),
        )


def _items(items: Iterable[dict[str, object]]) -> httpx.Response:
    return httpx.Response(200, json={"success": True, "data": {"items": list(items)}})
