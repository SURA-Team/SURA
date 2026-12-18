"""Caso de uso `getTeamAccess`: se quem pede e gestor de alguma equipe (SPEC-038, T018; D7).

O aplicativo o usa so para mostrar a entrada do Painel da equipe (TAR 38.07). Quem nao e
gestor recebe `False`, e nao erro. Consulta so Estrutura Organizacional, a cada chamada.
"""

from __future__ import annotations

from tasks_api.application.team_scope import TeamScope
from tasks_api.domain.permissions import Principal


class GetTeamAccess:
    def __init__(self, team: TeamScope) -> None:
        self._team = team

    def __call__(self, principal: Principal, *, correlation_id: str | None) -> bool:
        assert principal.user_id is not None, "get_principal recusa o token sem usuario"
        return bool(self._team.units_of(principal.user_id, correlation_id))
