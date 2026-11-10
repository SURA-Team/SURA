"""Port de leitura de segredo gerenciado."""

from __future__ import annotations

from typing import Protocol


class SecretReader(Protocol):
    """Le o valor textual de um segredo gerenciado, como o AWS Secrets Manager (HLD 7).

    A implementacao nunca registra o valor lido em log nem o devolve em mensagem de erro.
    """

    def read_secret_string(self, secret_id: str) -> str: ...

    def read_previous_secret_string(self, secret_id: str) -> str | None:
        """Valor da versao anterior do segredo (`AWSPREVIOUS`), ou `None` se nao houver."""
        ...
