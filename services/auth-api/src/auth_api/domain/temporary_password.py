"""Senha temporaria do convite e da reativacao, guardada so por hash (ADR-026, ADR-056)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum

# Validade fixa, definida pela Auth API (`RN-AUTH-39`, decisao de 2026-10-19).
TEMPORARY_PASSWORD_TTL = timedelta(hours=24)

# Motivos de invalidacao gravados no registro.
REISSUED_REASON = "reissued"
INVITATION_CANCELLED_REASON = "invitation_cancelled"
# Troca concluida no primeiro acesso; tambem e o motivo das sessoes revogadas (TASK-AUTH-039).
PASSWORD_CHANGED_REASON = "password_changed"
# Redefinicao concluida: desliga a troca obrigatoria (ADR-056, item 4).
PASSWORD_RESET_REASON = "password_reset"


class TemporaryPasswordPurpose(str, Enum):
    """Finalidade da emissao, com os valores de `TemporaryPasswordIssueInput` (ADR-056, item 3)."""

    INVITATION = "invitation"
    # Tambem apaga a senha definitiva e revoga as sessoes do usuario inativo.
    REACTIVATION = "reactivation"


@dataclass(frozen=True, slots=True)
class TemporaryPassword:
    """Uma emissao da senha temporaria. So a mais recente nao invalidada vale.

    A chave idempotente identifica a emissao: repetir a mesma chave devolve esta emissao,
    sem gerar outra senha.
    """

    temporary_password_id: str
    user_id: str
    password_hash: str = field(repr=False)
    idempotency_key: str
    issued_at: datetime
    expires_at: datetime
    invalidated_at: datetime | None = None
    invalidation_reason: str | None = None

    @classmethod
    def issue(
        cls,
        *,
        temporary_password_id: str,
        user_id: str,
        password_hash: str,
        idempotency_key: str,
        issued_at: datetime,
    ) -> TemporaryPassword:
        return cls(
            temporary_password_id=temporary_password_id,
            user_id=user_id,
            password_hash=password_hash,
            idempotency_key=idempotency_key,
            issued_at=issued_at,
            expires_at=issued_at + TEMPORARY_PASSWORD_TTL,
        )

    def is_expired(self, current_time: datetime) -> bool:
        return current_time >= self.expires_at
