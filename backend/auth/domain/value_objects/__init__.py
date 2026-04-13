"""Value objects for the auth module.

Reexporta os contratos de resposta para manter o domínio fácil de consumir sem
expor caminhos internos mais longos do que o necessário.
"""

from backend.auth.domain.value_objects.api_response import ErrorContent, ErrorResponse, SuccessResponse

__all__ = ["ErrorContent", "ErrorResponse", "SuccessResponse"]
