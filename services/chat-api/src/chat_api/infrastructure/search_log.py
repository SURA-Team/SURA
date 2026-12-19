"""Log tecnico da busca no historico (SPEC-033, T011; pesquisa R8; plano, N7).

Uma linha JSON por chamada, com a correlacao: a operacao, se houve texto, quais filtros
vieram (so verdadeiro ou falso), quantos resultados e quanto tempo. **Nunca** o texto
buscado, o trecho, o nome da categoria, o identificador da pessoa filtrada nem o da
conversa filtrada: o texto pode ser sensivel, e o log tem retencao propria (constituicao,
principio IV; ADR-059, item 7). Sem evento de auditoria: buscar e ler o que a pessoa ja
podia ler (ADR-008).
"""

from __future__ import annotations

import json
import logging

from sura_common.logging import build_log_record

from chat_api.infrastructure.json_logging import json_stdout_logger

SEARCH_LOGGER_NAME = "chat_api.search"
SERVICE_NAME = "chat-api"


class SearchLog:
    """Implementa a porta `SearchLogPort` de `message_search_service`."""

    def __init__(self, env: str = "local", logger: logging.Logger | None = None) -> None:
        self._env = env
        self._logger = logger or json_stdout_logger(SEARCH_LOGGER_NAME)

    def search_finished(
        self,
        *,
        correlation_id: str | None,
        action: str,
        has_text: bool,
        filters: dict[str, bool],
        result_count: int,
        elapsed_ms: int,
    ) -> None:
        record = build_log_record(
            level="INFO",
            service=SERVICE_NAME,
            env=self._env,
            message="Busca no historico do Chat",
            eventType="chat_search",
            correlationId=correlation_id,
            action=action,
            hasText=has_text,
            filters=filters,
            resultCount=result_count,
            elapsedMs=elapsed_ms,
        )
        self._logger.info(json.dumps(record, ensure_ascii=False))
