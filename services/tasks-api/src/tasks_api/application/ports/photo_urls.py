"""Porta da URL de leitura da foto no Servico de Arquivos (`issueFileReadUrl`, ADR-015)."""

from __future__ import annotations

from typing import Protocol


class PhotoUrls(Protocol):
    """Indisponivel: `DependencyUnavailableError`; quem chama tira so o campo (D5)."""

    def issue_read_url(
        self, file_id: str, access_token: str | None, correlation_id: str | None
    ) -> str | None:
        """None quando o arquivo nao tem conteudo a servir (404 ou 409 no contrato)."""
        ...
