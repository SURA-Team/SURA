"""Port da unidade transacional do refresh de sessao (TASK-AUTH-015)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Protocol

from auth_api.domain.refresh_token import RefreshToken
from auth_api.domain.session import Session

SessionRefreshOutcomeKind = Literal["same_session", "new_session", "conflict", "denied"]


@dataclass(frozen=True, slots=True)
class RefreshTarget:
    """Sessao que recebera o refresh token sucessor, ja decidida pela unidade."""

    session_id: str
    user_id: str
    device_id: str | None


@dataclass(frozen=True, slots=True)
class RefreshArtifacts:
    """Material da renovacao vencedora; `refresh_token` e o valor bruto, nunca persistido."""

    access_token: str
    refresh_token: str
    replacement: RefreshToken


class RefreshArtifactsFactory(Protocol):
    """Gera o material da resposta sob os locks da unidade; nao acessa rede, banco nem auditoria."""

    def __call__(self, target: RefreshTarget, decision_now: datetime) -> RefreshArtifacts: ...


@dataclass(frozen=True, slots=True)
class SessionRefreshRequest:
    """Pedido de renovacao; a escolha entre manter a sessao ou criar a sucessora fica na unidade."""

    token_hash: str
    session_id: str
    user_id: str
    device_id: str | None
    # Identificador da sessao sucessora, usado somente se a sessao atual terminou por tempo.
    successor_session_id: str
    artifacts_factory: RefreshArtifactsFactory


@dataclass(frozen=True, slots=True)
class SessionRefreshOutcome:
    """Resultado da unidade; `decision_now` e o instante usado em todas as decisoes temporais."""

    kind: SessionRefreshOutcomeKind
    decision_now: datetime
    # A sessao renovada ou criada; em negacao ou conflito, a sessao lida (None se nao existe).
    session: Session | None
    artifacts: RefreshArtifacts | None = None
    # True somente quando esta renovacao expirou a sessao, para auditar uma unica vez.
    session_expired_now: bool = False

    @property
    def replacement(self) -> RefreshToken | None:
        return self.artifacts.replacement if self.artifacts is not None else None


@dataclass(frozen=True, slots=True)
class UserRevocationOutcome:
    """Resultado da revogacao por usuario, aplicada em uma unica transacao (TASK-AUTH-031)."""

    revoked_at: datetime
    sessions_revoked: int
    refresh_tokens_revoked: int


class SessionRefreshUnit(Protocol):
    """Decide e aplica uma renovacao de forma atomica: uma falha nao deixa estado parcial.

    A revogacao por usuario usa a mesma unidade, para que nenhuma renovacao concorrente
    fique entre a revogacao das sessoes e a dos refresh tokens (TASK-AUTH-031).
    """

    def refresh(self, request: SessionRefreshRequest) -> SessionRefreshOutcome: ...

    def revoke_user(self, user_id: str, reason: str) -> UserRevocationOutcome: ...
