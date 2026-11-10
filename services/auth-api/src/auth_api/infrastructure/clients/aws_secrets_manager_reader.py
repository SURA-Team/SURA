"""Leitura de segredo no AWS Secrets Manager (HLD 7, ADR-005, TASK-AUTH-014).

So e usado fora do ambiente local: pelo ADR-022, nenhuma estacao de trabalho recebe
credencial da AWS, e o local le os segredos de arquivo nao versionado.
"""

from __future__ import annotations

import logging
from typing import Any

from auth_api.application.signing_keys import SigningKeyError

logger = logging.getLogger(__name__)


class AwsSecretsManagerReader:
    """Le o `SecretString` de um segredo, sem nunca registrar o valor."""

    def __init__(self, client: Any | None = None) -> None:
        # O cliente e criado sob demanda, para o boto3 so ser exigido onde ha AWS.
        self._client = client

    def read_secret_string(self, secret_id: str) -> str:
        client = self._client or self._create_client()

        try:
            response = client.get_secret_value(SecretId=secret_id)
        except Exception as exc:  # noqa: BLE001 - o boto3 levanta varios tipos; o detalhe vai so ao log.
            logger.error(
                "Falha ao ler segredo no AWS Secrets Manager.",
                extra={"error_type": type(exc).__name__},
            )
            raise SigningKeyError(
                "Nao foi possivel ler a chave privada do access token no AWS Secrets Manager."
            ) from None

        secret_value = response.get("SecretString") if isinstance(response, dict) else None

        if not isinstance(secret_value, str) or not secret_value.strip():
            raise SigningKeyError(
                "O segredo do AWS Secrets Manager nao traz a chave privada em SecretString."
            )

        return secret_value

    def _create_client(self) -> Any:
        import boto3

        self._client = boto3.client("secretsmanager")
        return self._client
