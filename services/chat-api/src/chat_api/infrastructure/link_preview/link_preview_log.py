"""Log tecnico da previa de link, em JSON, com o identificador de correlacao.

SPEC-032; pesquisa R13. `chat_link_preview_fetch` leva o resultado, a categoria da falha,
o motivo do bloqueio, a duracao e os redirecionamentos; `chat_link_preview_image`, se a
imagem foi servida, a categoria da recusa e se veio da memoria. Nenhum dos dois recebe o
endereco pedido, o endereco da imagem, o titulo, a descricao nem o texto da mensagem.
"""

from __future__ import annotations

import json
import logging

from sura_common.logging import build_log_record

from chat_api.domain.link_preview import FetchFailureCategory, LinkPreviewStatus
from chat_api.domain.outbound_address import BlockReason
from chat_api.infrastructure.json_logging import json_stdout_logger

LINK_PREVIEW_LOGGER_NAME = "chat_api.link_preview"
SERVICE_NAME = "chat-api"
FETCH_EVENT = "chat_link_preview_fetch"
IMAGE_EVENT = "chat_link_preview_image"
# Em INFO, o `httpx` registra o endereco de cada pedido (`HTTP Request: GET ...`), com a
# consulta, e o `httpcore` detalha a conexao em DEBUG (SPEC-032, T078; pesquisa R13).
HTTP_CLIENT_LOGGER_NAMES = ("httpx", "httpcore")


def silence_http_client_logs() -> None:
    """Deixa os loggers do `httpx` e do `httpcore` em WARNING no processo.

    Decisao da Tech Lead (2026-12-14): vale para qualquer nivel do logger raiz.
    """

    for name in HTTP_CLIENT_LOGGER_NAMES:
        logging.getLogger(name).setLevel(logging.WARNING)


class LinkPreviewLog:
    """`LinkPreviewLogPort` que escreve uma linha JSON por evento."""

    def __init__(self, env: str = "local", logger: logging.Logger | None = None) -> None:
        self._env = env
        self._logger = logger or json_stdout_logger(LINK_PREVIEW_LOGGER_NAME)

    def fetch(
        self,
        *,
        result: LinkPreviewStatus,
        category: FetchFailureCategory | None,
        block_reason: BlockReason | None,
        duration_ms: int,
        redirects: int,
        correlation_id: str | None,
    ) -> None:
        # O limite de pedidos atingido sai como aviso (pesquisa, R5).
        level = "WARNING" if category is FetchFailureCategory.RATE_LIMITED else "INFO"
        fields: dict[str, object] = {
            "result": result.value,
            "durationMs": duration_ms,
            "redirects": redirects,
        }
        if category is not None:
            fields["category"] = category.value
        if block_reason is not None:
            fields["blockReason"] = block_reason.value
        self._write(level, "Busca da previa de link", FETCH_EVENT, correlation_id, fields)

    def image(
        self,
        *,
        served: bool,
        category: str | None,
        from_cache: bool,
        duration_ms: int,
        correlation_id: str | None,
    ) -> None:
        fields: dict[str, object] = {
            "served": served,
            "fromCache": from_cache,
            "durationMs": duration_ms,
        }
        if category is not None:
            fields["category"] = category
        self._write("INFO", "Imagem da previa de link", IMAGE_EVENT, correlation_id, fields)

    def _write(
        self,
        level: str,
        message: str,
        event_type: str,
        correlation_id: str | None,
        fields: dict[str, object],
    ) -> None:
        record = build_log_record(
            level=level,
            service=SERVICE_NAME,
            env=self._env,
            message=message,
            eventType=event_type,
            correlationId=correlation_id,
            **fields,
        )
        line = json.dumps(record, ensure_ascii=False)
        if level == "WARNING":
            self._logger.warning(line)
        else:
            self._logger.info(line)
