"""Compatibility wrapper for auth response contracts.

Mantém compatibilidade com imports antigos enquanto o contrato real de resposta
padronizada passa a pertencer ao domínio do módulo `auth`.
"""

from backend.auth.domain.value_objects.api_response import ErrorContent, ErrorResponse, SuccessResponse

__all__ = ["ErrorContent", "ErrorResponse", "SuccessResponse"]
