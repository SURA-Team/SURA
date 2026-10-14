"""Port de resolucao da URL de leitura da foto da propriedade (ADR-015)."""

from __future__ import annotations

from typing import Protocol


class PhotoUrlUnavailableError(Exception):
    """O Servico de Arquivos nao respondeu a resolucao da URL de leitura."""


class PhotoUrlResolver(Protocol):
    """Consulta ao Servico de Arquivos, dono do arquivo da foto (ADR-015)."""

    def resolve_read_url(self, file_id: str) -> str | None:
        """Devolve a URL assinada de leitura do arquivo, valida por 15 minutos.

        Devolve None quando o arquivo nao tem conteudo a servir (inexistente, removido
        ou em quarentena). Lanca PhotoUrlUnavailableError quando o Servico de Arquivos
        nao responde.
        """
        ...
