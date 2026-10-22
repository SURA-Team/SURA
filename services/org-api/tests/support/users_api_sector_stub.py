"""Servico de Usuarios simulado no transporte HTTP para `countSectorUserLinks` (TASK-USER-012).

Segue o contrato de Usuarios: um item por par setor e propriedade pedido, sem repeticao, na
ordem dos setores e, em cada setor, na das propriedades; par sem contagem vale zero. Pelo
ADR-021, o resultado nao demonstra sozinho a integracao com o servico real.
"""

from __future__ import annotations

import httpx

from org_api.infrastructure.clients import CircuitBreaker, UsersApiLinkCountClient


class UsersApiSectorStub:
    def __init__(self) -> None:
        # (setor, propriedade) -> (usuarios com vinculo, convites pendentes)
        self.counts: dict[tuple[str, str], tuple[int, int]] = {}
        self.down = False
        self.status_code = 200
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.down:
            raise httpx.ConnectError("Servico de Usuarios fora do ar", request=request)
        if self.status_code != 200:
            return httpx.Response(self.status_code, json={"success": False})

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

    def client(self) -> UsersApiLinkCountClient:
        return UsersApiLinkCountClient(
            client=httpx.Client(
                base_url="http://users-api/api/v1", transport=httpx.MockTransport(self)
            ),
            circuit_breaker=CircuitBreaker(failure_threshold=2, reset_timeout_seconds=30),
        )
