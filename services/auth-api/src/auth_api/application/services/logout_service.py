"""Caso de uso de logout com invalidacao de sessao."""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Callable, Mapping, TypeAlias

from auth_api.application.ports.audit_event import AuditEventPort
from auth_api.application.ports.refresh_token_repository import RefreshTokenRepositoryPort
from sura_common.responses import (
    ErrorResponse,
    SuccessResponse,
    build_error_response,
    build_success_response,
)

if TYPE_CHECKING:
    from auth_api.domain.entities.refresh_token_session import RefreshTokenSession

RefreshTokenPayload: TypeAlias = Mapping[str, str]
RefreshTokenValidator: TypeAlias = Callable[[str], RefreshTokenPayload | None]
RefreshTokenHasher: TypeAlias = Callable[[str], str]

LOGOUT_FAILED_CODE = "LOGOUT_FAILED"
LOGOUT_FAILED_MESSAGE = "Nao foi possivel encerrar a sessao com o token informado."
LOGOUT_SUCCESS_MESSAGE = "Logout realizado com sucesso."


def validate_refresh_token(refresh_token: str) -> RefreshTokenPayload | None:
    """Mock temporario para validacao de refresh token.

    Este ponto sera substituido pela implementacao real de JWT quando a
    geracao e validacao de refresh tokens estiver pronta. Por enquanto, tokens
    nao vazios com tamanho minimo simulam claims suficientes para logout.
    """

    normalized_refresh_token = refresh_token.strip()
    if len(normalized_refresh_token) <= 10:
        return None

    return {
        "user_id": "mock_user_id",
        "session_id": "mock_session_id",
    }


def hash_refresh_token(refresh_token: str) -> str:
    """Gera hash estavel do refresh token para consulta segura da sessao."""

    normalized_refresh_token = refresh_token.strip()
    return hashlib.sha256(normalized_refresh_token.encode("utf-8")).hexdigest()


class LogoutService:
    """Orquestra logout e invalidacao permanente da sessao de refresh token."""

    def __init__(
        self,
        refresh_token_repository: RefreshTokenRepositoryPort,
        audit_event: AuditEventPort,
        refresh_token_validator: RefreshTokenValidator | None = None,
        refresh_token_hasher: RefreshTokenHasher | None = None,
    ) -> None:
        self._refresh_token_repository = refresh_token_repository
        self._audit_event = audit_event
        self._refresh_token_validator = refresh_token_validator or validate_refresh_token
        self._refresh_token_hasher = refresh_token_hasher or hash_refresh_token

    def logout(self, refresh_token: str) -> SuccessResponse | ErrorResponse:
        """Executa logout invalidando a sessao associada ao refresh token."""

        normalized_refresh_token = refresh_token.strip()
        if not normalized_refresh_token:
            return self._build_logout_failed_response()

        try:
            token_payload = self._refresh_token_validator(normalized_refresh_token)
        except ValueError:
            return self._build_logout_failed_response()

        if token_payload is None:
            return self._build_logout_failed_response()

        user_id = token_payload.get("user_id")
        session_id = token_payload.get("session_id")
        if not user_id or not session_id:
            return self._build_logout_failed_response()

        token_hash = self._refresh_token_hasher(normalized_refresh_token)
        session = self._refresh_token_repository.get_by_token_hash(token_hash)
        if session is None:
            return self._build_logout_failed_response()

        if not self._session_matches_payload(session, user_id, session_id):
            return self._build_logout_failed_response()

        revoked_at = datetime.now(UTC)
        if not self._is_session_valid(session, revoked_at):
            return self._build_logout_failed_response()

        if not self._refresh_token_repository.revoke(session.session_id, revoked_at):
            return self._build_logout_failed_response()

        self._audit_event.record_logout(
            user_id=session.user_id,
            session_id=session.session_id,
            occurred_at=revoked_at,
            metadata=self._build_audit_metadata(session),
        )

        return build_success_response({"message": LOGOUT_SUCCESS_MESSAGE})

    def _session_matches_payload(
        self,
        session: RefreshTokenSession,
        user_id: str,
        session_id: str,
    ) -> bool:
        """Confere se a sessao persistida corresponde as claims validadas."""

        return session.user_id == user_id and session.session_id == session_id

    def _is_session_valid(self, session: RefreshTokenSession, at: datetime) -> bool:
        """Valida status/expiracao preservando compatibilidade com a entidade."""

        is_valid = getattr(session, "is_valid", None)
        if callable(is_valid):
            return bool(is_valid(at))

        return getattr(session, "revoked_at", None) is None

    def _build_audit_metadata(self, session: RefreshTokenSession) -> dict[str, object]:
        """Monta metadados de auditoria sem incluir token ou hash do token."""

        return {
            "ip_address": getattr(session, "ip_address", None),
            "user_agent": getattr(session, "user_agent", None),
            "token_validation": "mock",
        }

    def _build_logout_failed_response(self) -> ErrorResponse:
        """Centraliza a resposta padronizada de erro do logout."""

        return build_error_response(
            code=LOGOUT_FAILED_CODE,
            message=LOGOUT_FAILED_MESSAGE,
        )
