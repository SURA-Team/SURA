"""Portas do Servico de Arquivos para os anexos do Chat (SPEC-029; pesquisa R2 a R6).

As chamadas sao internas, com o token de servico do Chat (ADR-031). A indisponibilidade
do Servico de Arquivos (rede, timeout, 5xx, circuito aberto) vira
`DependencyUnavailableError`, e a operacao responde HTTP 503 (R2, passo 7). O access
token de quem pediu, quando ha, vai junto (`X-Forwarded-Authorization`); as rotinas
chamam sem ele, so com o token de servico.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from chat_api.domain.attachment import FileSummary, ReadUrlOutcome


@dataclass(frozen=True, slots=True)
class ReadUrlResult:
    """Resultado de `issueFileReadUrl`: a URL e a validade so quando `released`."""

    outcome: ReadUrlOutcome
    url: str | None = None
    expires_at: datetime | None = None


class FileSummaries(Protocol):
    """`getFileSummary` e `issueFileReadUrl`, so leitura."""

    def get_summary(
        self,
        file_id: str,
        correlation_id: str | None,
        *,
        access_token: str | None = None,
    ) -> FileSummary | None:
        """O resumo do arquivo, ou `None` quando ele nao existe (HTTP 404)."""
        ...

    def read_url(
        self,
        file_id: str,
        correlation_id: str | None,
        *,
        access_token: str | None = None,
    ) -> ReadUrlResult:
        """A URL assinada de leitura (200), ou so a situacao (409 em verificacao, 404)."""
        ...


class FileLinks(Protocol):
    """`linkFile` e `unlinkFile` com `resourceType: chatMessage`; os dois idempotentes."""

    def link(
        self,
        file_id: str,
        message_id: str,
        author_user_id: str,
        correlation_id: str | None,
        *,
        access_token: str | None = None,
    ) -> bool:
        """Vincula o arquivo a mensagem. `False` quando o Servico de Arquivos responde 404:
        arquivo inexistente, de outra finalidade ou de outra pessoa (ADR-054, item 11)."""
        ...

    def unlink(
        self,
        file_id: str,
        message_id: str,
        correlation_id: str | None,
        *,
        access_token: str | None = None,
    ) -> None:
        """Desfaz o vinculo; o vinculo ou o arquivo que ja nao existem contam como feito."""
        ...
