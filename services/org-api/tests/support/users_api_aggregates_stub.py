"""Duble HTTP das contagens e previas do Servico de Usuarios (SPEC-011; limite do ADR-021).

Passa pelo cliente de verdade, para os testes cobrirem a traducao de cada falha.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import httpx

from org_api.infrastructure.clients.circuit_breaker import CircuitBreaker
from org_api.infrastructure.clients.users_api_collaborator_counter import (
    UsersApiCollaboratorAggregates,
    UsersApiLinkCountClient,
)

COUNTS_PATH = "/api/v1/users/job-title-link-counts"
PREVIEWS_PATH = "/api/v1/users/job-title-user-previews"


@dataclass
class UsersAggregatesStub:
    """`mode`: `ok`, `down` (503), `old` (404), `timeout` ou `scoped` (quem consulta so tem
    escopo `property`)."""

    mode: str = "ok"
    # cargo -> (colaboradores, propriedades)
    counts: dict[str, tuple[int, int]] = field(default_factory=dict)
    # cargo -> [(id, nome, propriedade)]
    users: dict[str, list[tuple[str, str, str]]] = field(default_factory=dict)
    # Sem `users.users.read`.
    cannot_read_users: bool = False
    requests: list[httpx.Request] = field(default_factory=list)

    def aggregates(self) -> UsersApiCollaboratorAggregates:
        client = UsersApiLinkCountClient(
            client=httpx.Client(
                transport=httpx.MockTransport(self._handle), base_url="http://users/api/v1/"
            ),
            circuit_breaker=CircuitBreaker(failure_threshold=1000, reset_timeout_seconds=1),
            max_retries=0,
        )

        return client.aggregates_for_request("token", "correlacao")

    def _handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.mode == "timeout":
            raise httpx.ConnectTimeout("lento", request=request)
        if self.mode == "down":
            return httpx.Response(503)
        if self.mode == "old":
            return httpx.Response(404)

        ids = request.url.params.get_list("jobTitleId")
        if request.url.path == COUNTS_PATH:
            if self.mode == "scoped":
                return _forbidden("users.links.read")
            items = [
                {
                    "jobTitleId": job_title_id,
                    "linkedUsersCount": self.counts.get(job_title_id, (0, 0))[0],
                    "propertiesCount": self.counts.get(job_title_id, (0, 0))[1],
                }
                for job_title_id in ids
            ]
            return httpx.Response(200, json={"success": True, "data": {"items": items}})

        assert request.url.path == PREVIEWS_PATH, request.url.path
        if self.cannot_read_users:
            return _forbidden("users.users.read")
        people = self.users.get(ids[0], [])
        data: dict[str, object] = {
            "items": [
                {"id": user_id, "name": name, "propertyId": property_id}
                for user_id, name, property_id in people[:3]
            ]
        }
        if self.mode != "scoped":
            data["totalCount"] = len(people)

        return httpx.Response(200, json={"success": True, "data": data})


def _forbidden(permission: str) -> httpx.Response:
    error = {"code": "FORBIDDEN", "details": {"requiredPermission": permission}}

    return httpx.Response(403, json={"success": False, "error": error})
