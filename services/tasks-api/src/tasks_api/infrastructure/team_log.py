"""Log tecnico do Painel da equipe: uma linha JSON por pedido (SPEC-038, D12).

Leva o numero de unidades e de pessoas, a latencia de cada dependencia e a correlacao.
Nunca nomes de pessoas nem titulos de tarefas (principios IV e V da constituicao).
"""

from __future__ import annotations

import json
import logging

from sura_common.logging import build_log_record

from tasks_api.application.ports.team_log import TeamLogEntry
from tasks_api.infrastructure.json_logging import json_stdout_logger

TEAM_LOGGER_NAME = "tasks_api.team"
SERVICE_NAME = "tasks-api"
TEAM_EVENT_TYPE = "tasks_team_panel"


class StructuredTeamLog:
    def __init__(self, env: str, logger: logging.Logger | None = None) -> None:
        self._env = env
        self._logger = logger or json_stdout_logger(TEAM_LOGGER_NAME)

    def record(self, entry: TeamLogEntry) -> None:
        record = build_log_record(
            level="INFO",
            service=SERVICE_NAME,
            env=self._env,
            message="Painel da equipe",
            eventType=TEAM_EVENT_TYPE,
            operation=entry.operation,
            units=entry.units,
            members=entry.members,
            latencyMs=dict(entry.latencies_ms),
            correlationId=entry.correlation_id,
        )
        self._logger.info(json.dumps(record, ensure_ascii=False))
