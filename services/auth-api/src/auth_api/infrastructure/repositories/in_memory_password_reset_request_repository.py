"""Repositorio in-memory das solicitacoes de recuperacao de senha."""

from __future__ import annotations

from copy import deepcopy
from datetime import datetime
from threading import RLock

from auth_api.application.ports.password_reset_request_repository import (
    CodeVerification,
    ResetTokenConsumption,
)
from auth_api.domain.password_reset_request import (
    PasswordResetRequest,
    ResetTokenOutcome,
    supersede_previous,
    verify_latest_code,
)


class InMemoryPasswordResetRequestRepository:
    """Persistencia em memoria para desenvolvimento e testes; o lock faz o papel da transacao."""

    def __init__(self) -> None:
        self._requests_by_id: dict[str, PasswordResetRequest] = {}
        self._lock = RLock()

    def add(self, reset_request: PasswordResetRequest) -> None:
        with self._lock:
            self._requests_by_id[reset_request.request_id] = deepcopy(reset_request)

    def revoke_previous(
        self,
        reset_request: PasswordResetRequest,
        *,
        revoked_at: datetime,
        reason: str,
    ) -> int:
        with self._lock:
            return len(
                supersede_previous(
                    self._user_requests(reset_request.user_id),
                    reset_request,
                    revoked_at=revoked_at,
                    reason=reason,
                )
            )

    def find_by_reset_token(self, reset_token_hash: str) -> PasswordResetRequest | None:
        with self._lock:
            for request in self._requests_by_id.values():
                if request.reset_token_hash == reset_token_hash:
                    return deepcopy(request)

            return None

    def verify_code(
        self,
        user_id: str,
        code_hash: str,
        *,
        current_time: datetime,
        reset_token_hash: str,
        reset_token_ttl_seconds: int,
    ) -> CodeVerification:
        with self._lock:
            outcome, request = verify_latest_code(
                self._user_requests(user_id),
                code_hash,
                current_time=current_time,
                reset_token_hash=reset_token_hash,
                reset_token_ttl_seconds=reset_token_ttl_seconds,
            )

            return CodeVerification(outcome, deepcopy(request))

    def consume_reset_token(
        self,
        reset_token_hash: str,
        *,
        current_time: datetime,
    ) -> ResetTokenConsumption:
        with self._lock:
            for request in self._requests_by_id.values():
                if request.reset_token_hash == reset_token_hash:
                    outcome = request.consume_reset_token(current_time=current_time)

                    return ResetTokenConsumption(outcome, deepcopy(request))

            return ResetTokenConsumption(ResetTokenOutcome.INVALID)

    def revoke(self, request_id: str, *, revoked_at: datetime, reason: str) -> bool:
        with self._lock:
            request = self._requests_by_id.get(request_id)

            if request is None:
                return False

            return request.revoke(revoked_at=revoked_at, reason=reason)

    def revoke_active_by_user(self, user_id: str, *, revoked_at: datetime, reason: str) -> int:
        with self._lock:
            return sum(
                1
                for request in self._user_requests(user_id)
                if request.revoke(revoked_at=revoked_at, reason=reason)
            )

    def list_by_user(self, user_id: str) -> list[PasswordResetRequest]:
        with self._lock:
            return [deepcopy(request) for request in self._user_requests(user_id)]

    def _user_requests(self, user_id: str) -> list[PasswordResetRequest]:
        """Solicitacoes do usuario, as originais, para serem alteradas sob o lock."""

        return [
            request for request in self._requests_by_id.values() if request.user_id == user_id
        ]
