"""Servico de Usuarios simulado no transporte HTTP para `countSectorUserLinks` (TASK-USER-012),
`countStructureUserLinks`, `countPropertyUserLinks` e `cancelPendingInvitations` (SPEC-010).

As leituras consultam tambem os numeros da SPEC-011, aqui respondidos vazios: sem resposta
valida, o circuit breaker abre e bloqueia as operacoes seguintes.

Segue o contrato de Usuarios: um item por par setor e propriedade pedido, sem repeticao, na
ordem dos setores e, em cada setor, na das propriedades; par sem contagem vale zero. Pelo
ADR-021, o resultado nao demonstra sozinho a integracao com o servico real.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Iterable
from typing import Any

import httpx

from org_api.infrastructure.clients import (
    CircuitBreaker,
    UsersApiInvitationCancellationClient,
    UsersApiLinkCountClient,
)

CANCELLATIONS_PATH = "/users/invitations/pending-cancellations"


class UsersApiSectorStub:
    def __init__(self) -> None:
        # (setor, propriedade) -> (usuarios com vinculo, convites pendentes)
        self.counts: dict[tuple[str, str], tuple[int, int]] = {}
        # (setor ou None, cargo ou None) -> (usuarios com vinculo, convites pendentes)
        self.structure_counts: dict[tuple[str | None, str | None], tuple[int, int]] = {}
        # propriedade -> (colaboradores com vinculo, convites pendentes)
        self.property_counts: dict[str, tuple[int, int]] = {}
        # Convites que cada chamada de cancelamento encontra; a mesma chave repete a quantidade.
        self.pending_invitations = 0
        self.cancelled_by_key: dict[str, int] = {}
        # Roda no lugar da resposta padrao do cancelamento, com a requisicao recebida.
        self.on_cancel: Callable[[httpx.Request], httpx.Response] | None = None
        self.down = False
        self.status_code = 200
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.down:
            raise httpx.ConnectError("Servico de Usuarios fora do ar", request=request)
        if self.status_code != 200:
            return httpx.Response(self.status_code, json={"success": False})

        if request.url.path.endswith(CANCELLATIONS_PATH):
            return self.on_cancel(request) if self.on_cancel else self.cancel(request)
        if request.url.path.endswith("/users/structure-link-counts"):
            return self._structure_counts(request)
        if request.url.path.endswith("/users/link-counts"):
            return self._property_counts(request)
        if request.url.path.endswith("/users/property-job-titles"):
            return _items(
                {"propertyId": property_id, "jobTitleIds": []}
                for property_id in request.url.params.get_list("propertyId")
            )

        if request.url.path.endswith("/users/job-title-link-counts"):
            return _items(
                {"jobTitleId": job_title_id, "linkedUsersCount": 0, "propertiesCount": 0}
                for job_title_id in dict.fromkeys(request.url.params.get_list("jobTitleId"))
            )
        if request.url.path.endswith("/users/job-title-user-previews"):
            return httpx.Response(
                200, json={"success": True, "data": {"items": [], "totalCount": 0}}
            )
        if request.url.path.endswith("/users/property-user-previews"):
            return _items(
                {"propertyId": property_id, "users": []}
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

    @property
    def cancellations(self) -> list[dict[str, Any]]:
        """Corpos recebidos em `cancelPendingInvitations`, na ordem."""

        return [
            json.loads(request.content)
            for request in self.requests
            if request.url.path.endswith(CANCELLATIONS_PATH)
        ]

    def cancel(self, request: httpx.Request) -> httpx.Response:
        """Cancela uma vez: os convites ja cancelados nao contam na chave seguinte."""

        key = json.loads(request.content)["operationKey"]
        if key not in self.cancelled_by_key:
            self.cancelled_by_key[key] = self.pending_invitations
            self.pending_invitations = 0

        return httpx.Response(
            200,
            json={
                "success": True,
                "data": {"operationKey": key, "cancelledCount": self.cancelled_by_key[key]},
            },
        )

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

    def cancellation_client(self) -> UsersApiInvitationCancellationClient:
        return UsersApiInvitationCancellationClient(
            client=httpx.Client(
                base_url="http://users-api/api/v1", transport=httpx.MockTransport(self)
            ),
            circuit_breaker=CircuitBreaker(failure_threshold=5, reset_timeout_seconds=30),
        )


def _items(items: Iterable[dict[str, object]]) -> httpx.Response:
    return httpx.Response(200, json={"success": True, "data": {"items": list(items)}})
