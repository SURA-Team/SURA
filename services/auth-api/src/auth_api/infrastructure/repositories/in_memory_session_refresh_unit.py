"""Unidade transacional em memoria do refresh de sessao (TASK-AUTH-015)."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime

from auth_api.application.ports.device_repository import DeviceRepository
from auth_api.application.ports.session_refresh_unit import (
    RefreshArtifacts,
    RefreshTarget,
    SessionRefreshOutcome,
    SessionRefreshRequest,
)
from auth_api.domain.session import Session, SessionStatus
from auth_api.infrastructure.repositories.in_memory_refresh_token_repository import (
    InMemoryRefreshTokenRepository,
)
from auth_api.infrastructure.repositories.in_memory_session_repository import (
    InMemorySessionRepository,
)


class _RefreshAborted(Exception):
    """Aborta a unidade depois de mutacoes, para acionar o rollback local."""

    def __init__(self, outcome: SessionRefreshOutcome) -> None:
        super().__init__("refresh abortado")
        self.outcome = outcome


class InMemorySessionRefreshUnit:
    """Mesma semantica publica da unidade PostgreSQL, sobre os repositorios em memoria.

    Os dois repositorios passam a compartilhar UM unico `RLock`, e a unidade o segura
    durante toda a decisao. Todos os metodos publicos dos repositorios tomam esse lock,
    que e reentrante, entao a unidade reaproveita a API publica sem que nenhum leitor
    concorrente observe estado parcial.

    Ordem de locks: lock compartilhado (sessao/refresh) e, dentro dele, o lock
    interno do repositorio de dispositivos para ler a revogacao. `revoke_device` so toma
    o lock do dispositivo (que e solto) e DEPOIS o lock compartilhado nas varreduras,
    entao nao existe ordem invertida.

    Nenhuma mutacao acontece antes de todas as condicoes que podem fazer o refresh
    perder terem sido verificadas, e a fabrica de material so e chamada pelo vencedor.
    Para o que ainda possa falhar depois de mutar — por exemplo a propria fabrica no
    ramo da sessao sucessora —, o estado dos dois repositorios e copiado antes e
    restaurado, para que o resultado seja equivalente ao rollback do PostgreSQL.
    """

    def __init__(
        self,
        session_repository: InMemorySessionRepository,
        refresh_token_repository: InMemoryRefreshTokenRepository,
        *,
        clock: Callable[[], datetime],
        device_repository: DeviceRepository | None = None,
    ) -> None:
        self._sessions = session_repository
        self._refresh_tokens = refresh_token_repository
        self._devices = device_repository
        self._clock = clock
        # Lock unico sobre sessoes e refresh tokens. Idempotente.
        self._refresh_tokens.adopt_lock(self._sessions.lock)
        self._lock = self._sessions.lock

    def refresh(self, request: SessionRefreshRequest) -> SessionRefreshOutcome:
        with self._lock:
            sessions_before = self._sessions.snapshot_state()
            refresh_tokens_before = self._refresh_tokens.snapshot_state()

            try:
                # Primeiro TODAS as protecoes (lock compartilhado, ja seguro, e a leitura
                # do dispositivo, que pode esperar o lock proprio do repositorio de
                # dispositivos). So depois o instante normativo da decisao e lido: uma
                # requisicao que ficou bloqueada nao decide sobre um instante antigo.
                denial_reason = self._device_denial_reason(request)
                decision_now = self._clock()

                return self._decide_and_apply(request, decision_now, denial_reason)
            except _RefreshAborted as aborted:
                self._sessions.restore_state(sessions_before)
                self._refresh_tokens.restore_state(refresh_tokens_before)

                return aborted.outcome
            except BaseException:
                self._sessions.restore_state(sessions_before)
                self._refresh_tokens.restore_state(refresh_tokens_before)

                raise

    def _device_denial_reason(self, request: SessionRefreshRequest) -> str | None:
        if self._devices is None or request.device_id is None:
            return None

        device = self._devices.get_by_id(request.device_id)

        if device is None:
            return "device_not_found"

        if device.user_id != request.user_id:
            return "device_user_mismatch"

        if device.is_revoked():
            return "device_revoked"

        return None

    @staticmethod
    def _build_artifacts(
        request: SessionRefreshRequest,
        target: RefreshTarget,
        decision_now: datetime,
    ) -> RefreshArtifacts:
        """Chama a fabrica local e confere que o material usa o instante da decisao."""

        artifacts = request.artifacts_factory(target, decision_now)
        replacement = artifacts.replacement

        if (
            replacement.session_id != target.session_id
            or replacement.issued_at != decision_now
        ):
            raise ValueError("O material do refresh nao corresponde a sessao e ao instante da decisao.")

        return artifacts

    def _decide_and_apply(
        self,
        request: SessionRefreshRequest,
        decision_now: datetime,
        denial_reason: str | None,
    ) -> SessionRefreshOutcome:
        if denial_reason is not None:
            return SessionRefreshOutcome("denied", decision_now, None, denial_reason=denial_reason)

        current_session = self._sessions.get_by_id(request.session_id)

        if current_session is None:
            return SessionRefreshOutcome("denied", decision_now, None)

        if current_session.status not in {SessionStatus.ACTIVE, SessionStatus.EXPIRED}:
            return SessionRefreshOutcome("denied", decision_now, current_session)

        refresh_token = self._refresh_tokens.find_by_hash(request.token_hash)

        # Toda condicao que faz o refresh perder e verificada antes de qualquer mutacao.
        if (
            refresh_token is None
            or refresh_token.session_id != request.session_id
            or not refresh_token.is_active(decision_now)
        ):
            return SessionRefreshOutcome("conflict", decision_now, current_session)

        session_ended_by_time = (
            current_session.status == SessionStatus.EXPIRED
            or current_session.is_expired(decision_now)
        )

        if not session_ended_by_time:
            artifacts = self._build_artifacts(
                request,
                RefreshTarget(current_session.session_id, request.user_id, request.device_id),
                decision_now,
            )
            rotated = self._refresh_tokens.rotate_active_by_hash(
                request.token_hash,
                artifacts.replacement,
                decision_now,
            )

            if rotated is None:
                raise _RefreshAborted(
                    SessionRefreshOutcome("conflict", decision_now, current_session)
                )

            self._sessions.update_last_activity(current_session.session_id, decision_now)
            current_session.update_last_activity(decision_now)

            return SessionRefreshOutcome("same_session", decision_now, current_session, artifacts)

        session_expired_now = False

        if current_session.status == SessionStatus.ACTIVE:
            session_expired_now = self._sessions.mark_expired_if_due(
                current_session.session_id,
                decision_now,
            )

        successor_session = Session.create(
            session_id=request.successor_session_id,
            user_id=request.user_id,
            started_at=decision_now,
            inactivity_timeout_seconds=current_session.inactivity_timeout_seconds,
            absolute_timeout_seconds=current_session.absolute_timeout_seconds,
            device_id=request.device_id,
        )
        self._sessions.save(successor_session)
        artifacts = self._build_artifacts(
            request,
            RefreshTarget(successor_session.session_id, request.user_id, request.device_id),
            decision_now,
        )
        rotated = self._refresh_tokens.rotate_active_by_hash(
            request.token_hash,
            artifacts.replacement,
            decision_now,
        )

        if rotated is None:
            raise _RefreshAborted(SessionRefreshOutcome("conflict", decision_now, current_session))

        return SessionRefreshOutcome(
            "new_session",
            decision_now,
            successor_session,
            artifacts,
            session_expired_now=session_expired_now,
        )
