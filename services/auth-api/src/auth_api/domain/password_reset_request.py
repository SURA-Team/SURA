"""Solicitacao de recuperacao de senha em tres etapas (ADR-014, TASK-AUTH-027).

Uma solicitacao guarda duas credenciais distintas, cada uma com hash, validade e
situacao de uso proprios: o codigo de seis digitos enviado por e-mail e o
`resetToken` emitido quando o codigo e validado. Nenhum valor bruto e guardado.
"""

from __future__ import annotations

import hmac
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from enum import Enum

CODE_LENGTH = 6
CODE_MAX_ATTEMPTS = 5
CODE_RESEND_INTERVAL_SECONDS = 60
DEFAULT_CODE_TTL_SECONDS = 600
DEFAULT_RESET_TOKEN_TTL_SECONDS = 600
# Motivo da revogacao quando o e-mail nao sai; essa solicitacao nao conta para o reenvio.
EMAIL_SEND_FAILED_REASON = "email_send_failed"


class PasswordResetCodeStatus(str, Enum):
    """Situacao do codigo de seis digitos. A expiracao e calculada pelo horario."""

    ACTIVE = "ACTIVE"
    USED = "USED"
    REVOKED = "REVOKED"
    ATTEMPTS_EXCEEDED = "ATTEMPTS_EXCEEDED"


class PasswordResetTokenStatus(str, Enum):
    """Situacao do `resetToken`. A expiracao e calculada pelo horario."""

    ACTIVE = "ACTIVE"
    USED = "USED"
    REVOKED = "REVOKED"


class CodeVerificationOutcome(str, Enum):
    """Resultado da validacao do codigo, um para cada erro do contrato."""

    VERIFIED = "VERIFIED"
    INVALID = "INVALID"
    EXPIRED = "EXPIRED"
    ALREADY_USED = "ALREADY_USED"
    ATTEMPTS_EXCEEDED = "ATTEMPTS_EXCEEDED"


class ResetTokenOutcome(str, Enum):
    """Resultado do consumo do `resetToken`, um para cada erro do contrato."""

    ACCEPTED = "ACCEPTED"
    INVALID = "INVALID"
    EXPIRED = "EXPIRED"
    ALREADY_USED = "ALREADY_USED"


@dataclass(slots=True)
class PasswordResetRequest:
    """Solicitacao de recuperacao com o codigo e, depois de validado, o `resetToken`."""

    request_id: str
    user_id: str
    code_hash: str = field(repr=False)
    code_expires_at: datetime
    requested_at: datetime
    created_at: datetime
    updated_at: datetime
    code_status: PasswordResetCodeStatus = PasswordResetCodeStatus.ACTIVE
    code_attempt_count: int = 0
    code_verified_at: datetime | None = None
    reset_token_hash: str | None = field(default=None, repr=False)
    reset_token_status: PasswordResetTokenStatus | None = None
    reset_token_expires_at: datetime | None = None
    reset_token_used_at: datetime | None = None
    revoked_at: datetime | None = None
    revoked_reason: str | None = None

    @classmethod
    def create(
        cls,
        *,
        request_id: str,
        user_id: str,
        code_hash: str,
        requested_at: datetime | None = None,
        code_ttl_seconds: int = DEFAULT_CODE_TTL_SECONDS,
    ) -> PasswordResetRequest:
        """Cria a solicitacao com o hash do codigo, sem receber o codigo bruto."""

        current_time = requested_at or datetime.now(UTC)

        return cls(
            request_id=request_id,
            user_id=user_id,
            code_hash=code_hash,
            code_expires_at=current_time + timedelta(seconds=code_ttl_seconds),
            requested_at=current_time,
            created_at=current_time,
            updated_at=current_time,
        )

    def matches_code(self, code_hash: str) -> bool:
        """Compara o hash do codigo em tempo constante."""

        return hmac.compare_digest(self.code_hash, code_hash)

    def is_code_expired(self, current_time: datetime) -> bool:
        return current_time >= self.code_expires_at

    def has_active_credential(self, current_time: datetime) -> bool:
        """Indica se o codigo ou o `resetToken` ainda podem ser usados."""

        code_active = (
            self.code_status == PasswordResetCodeStatus.ACTIVE
            and not self.is_code_expired(current_time)
        )
        token_active = (
            self.reset_token_status == PasswordResetTokenStatus.ACTIVE
            and self.reset_token_expires_at is not None
            and current_time < self.reset_token_expires_at
        )

        return code_active or token_active

    def counts_for_resend_interval(self) -> bool:
        """A solicitacao cujo e-mail nao saiu nao impede um novo pedido."""

        return self.revoked_reason != EMAIL_SEND_FAILED_REASON

    def verify_code(
        self,
        code_hash: str,
        *,
        current_time: datetime,
        reset_token_hash: str,
        reset_token_ttl_seconds: int = DEFAULT_RESET_TOKEN_TTL_SECONDS,
    ) -> CodeVerificationOutcome:
        """Valida o codigo e, no sucesso, emite o `resetToken` desta solicitacao.

        Cada codigo errado enquanto o codigo esta ativo conta uma tentativa; a quinta
        invalida o codigo, e a sexta ja recebe `ATTEMPTS_EXCEEDED` (ADR-014).
        """

        if self.code_status == PasswordResetCodeStatus.ATTEMPTS_EXCEEDED:
            return CodeVerificationOutcome.ATTEMPTS_EXCEEDED

        if not self.matches_code(code_hash):
            if (
                self.code_status == PasswordResetCodeStatus.ACTIVE
                and not self.is_code_expired(current_time)
            ):
                self.code_attempt_count += 1
                self.updated_at = current_time

                if self.code_attempt_count >= CODE_MAX_ATTEMPTS:
                    self.code_status = PasswordResetCodeStatus.ATTEMPTS_EXCEEDED

            return CodeVerificationOutcome.INVALID

        if self.code_status != PasswordResetCodeStatus.ACTIVE:
            return CodeVerificationOutcome.ALREADY_USED

        if self.is_code_expired(current_time):
            return CodeVerificationOutcome.EXPIRED

        self.code_status = PasswordResetCodeStatus.USED
        self.code_verified_at = current_time
        self.reset_token_hash = reset_token_hash
        self.reset_token_status = PasswordResetTokenStatus.ACTIVE
        self.reset_token_expires_at = current_time + timedelta(seconds=reset_token_ttl_seconds)
        self.updated_at = current_time

        return CodeVerificationOutcome.VERIFIED

    def consume_reset_token(self, *, current_time: datetime) -> ResetTokenOutcome:
        """Consome o `resetToken` uma unica vez."""

        if self.reset_token_status is None or self.reset_token_expires_at is None:
            return ResetTokenOutcome.INVALID

        if self.reset_token_status != PasswordResetTokenStatus.ACTIVE:
            return ResetTokenOutcome.ALREADY_USED

        if current_time >= self.reset_token_expires_at:
            return ResetTokenOutcome.EXPIRED

        self.reset_token_status = PasswordResetTokenStatus.USED
        self.reset_token_used_at = current_time
        self.updated_at = current_time

        return ResetTokenOutcome.ACCEPTED

    def revoke(self, *, revoked_at: datetime, reason: str) -> bool:
        """Revoga o codigo e o `resetToken` ainda ativos. Retorna se algo foi revogado."""

        revoked = False

        if self.code_status == PasswordResetCodeStatus.ACTIVE and not self.is_code_expired(
            revoked_at
        ):
            self.code_status = PasswordResetCodeStatus.REVOKED
            revoked = True

        if (
            self.reset_token_status == PasswordResetTokenStatus.ACTIVE
            and self.reset_token_expires_at is not None
            and revoked_at < self.reset_token_expires_at
        ):
            self.reset_token_status = PasswordResetTokenStatus.REVOKED
            revoked = True

        if revoked:
            self.revoked_at = revoked_at
            self.revoked_reason = reason
            self.updated_at = revoked_at

        return revoked


def resend_allowed(
    requests: Sequence[PasswordResetRequest],
    *,
    current_time: datetime,
    resend_interval_seconds: int = CODE_RESEND_INTERVAL_SECONDS,
) -> bool:
    """Novo codigo so depois do intervalo de reenvio desde o ultimo pedido valido."""

    interval = timedelta(seconds=resend_interval_seconds)

    return all(
        current_time - request.requested_at >= interval
        for request in requests
        if request.counts_for_resend_interval()
    )


def verify_latest_code(
    requests: Sequence[PasswordResetRequest],
    code_hash: str,
    *,
    current_time: datetime,
    reset_token_hash: str,
    reset_token_ttl_seconds: int = DEFAULT_RESET_TOKEN_TTL_SECONDS,
) -> tuple[CodeVerificationOutcome, PasswordResetRequest | None]:
    """Valida o codigo contra a solicitacao mais recente do usuario.

    Um codigo de solicitacao anterior foi invalidado pelo novo pedido e responde
    `ALREADY_USED`, sem contar tentativa contra o codigo atual. Devolve tambem a
    solicitacao alterada, que o repositorio grava.
    """

    if not requests:
        return CodeVerificationOutcome.INVALID, None

    ordered = sorted(requests, key=lambda request: request.requested_at, reverse=True)
    latest, previous = ordered[0], ordered[1:]

    if (
        latest.code_status != PasswordResetCodeStatus.ATTEMPTS_EXCEEDED
        and not latest.matches_code(code_hash)
        and any(request.matches_code(code_hash) for request in previous)
    ):
        return CodeVerificationOutcome.ALREADY_USED, None

    outcome = latest.verify_code(
        code_hash,
        current_time=current_time,
        reset_token_hash=reset_token_hash,
        reset_token_ttl_seconds=reset_token_ttl_seconds,
    )

    return outcome, latest
