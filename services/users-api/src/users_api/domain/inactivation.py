"""Inativacao de usuario com revogacao imediata (TASK-USER-002, ADR-016 e ADR-025)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from users_api.domain.user import COLLABORATOR_STATUSES

# Inativa-se quem tem vinculo de colaborador; convite se cancela por `cancelInvitation`.
INACTIVATABLE_STATUSES = COLLABORATOR_STATUSES

# A inativacao nao pode deixar menos de dois usuarios ativos com o `admin` (ADR-030).
ADMIN_MINIMUM = 2


@dataclass(frozen=True, slots=True)
class InactivatedUser:
    """Usuario inativado e a inativacao que o inativou.

    `inactivation_id` e a chave idempotente enviada a Auth API; `resumed` indica que a
    chamada retomou uma inativacao cuja revogacao ainda nao estava confirmada.
    """

    user_id: str
    email: str
    first_name: str | None
    last_name: str | None
    created_at: datetime
    inactivation_id: str
    reason: str
    resumed: bool = False
