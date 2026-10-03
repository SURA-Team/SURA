"""Unidade transacional PostgreSQL do refresh de sessao (TASK-AUTH-015)."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session as OrmSession
from sqlalchemy.orm import sessionmaker

from auth_api.application.ports.session_refresh_unit import (
    RefreshArtifacts,
    RefreshTarget,
    SessionRefreshOutcome,
    SessionRefreshRequest,
)
from auth_api.domain.refresh_token import RefreshTokenStatus
from auth_api.domain.session import Session, SessionStatus
from auth_api.infrastructure.database.models import (
    DeviceModel,
    RefreshTokenModel,
    SessionModel,
)


class PostgresSessionRefreshUnit:
    """Decide e aplica um refresh em UMA transacao sobre dispositivo, sessao e token.

    Ordem de locks: dispositivo -> sessao -> refresh token.
    - dispositivo: `FOR SHARE`. Conflita com o UPDATE de `devices.revoked_at`, que e o
      ponto de linearizacao de `revoke_device`. A FK `sessions.device_id` so toma `KEY
      SHARE`, compativel com esse UPDATE, e por isso nao serializa nada sozinha;
    - sessao: `FOR NO KEY UPDATE`, que nao conflita com o `KEY SHARE` das FKs de
      `refresh_tokens.session_id`;
    - refresh token: o UPDATE condicional trava a linha e reavalia o WHERE.

    Garantias que dependem do PostgreSQL em READ COMMITTED, e nao de isolamento forte:
    cada statement ve a versao mais recente, e toda decisao e tomada DEPOIS de todos os
    locks, sobre linhas ja travadas. `decision_now` e lido somente nesse ponto.

    O material da resposta (tokens) e produzido por uma fabrica estritamente local ainda
    dentro da transacao: se ela falhar, tudo e desfeito. Nada que possa falhar localmente
    acontece depois do commit.
    """

    def __init__(
        self,
        session_factory: sessionmaker[OrmSession],
        *,
        clock: Callable[[], datetime],
        inactivity_timeout_seconds: int,
        absolute_timeout_seconds: int,
    ) -> None:
        self._session_factory = session_factory
        self._clock = clock
        self._inactivity_timeout_seconds = inactivity_timeout_seconds
        self._absolute_timeout_seconds = absolute_timeout_seconds

    def refresh(self, request: SessionRefreshRequest) -> SessionRefreshOutcome:
        with self._session_factory.begin() as db_session:
            denial_reason = self._lock_device(db_session, request)
            session_model = (
                None
                if denial_reason is not None
                else db_session.scalar(
                    select(SessionModel)
                    .where(SessionModel.session_id == request.session_id)
                    .with_for_update(key_share=True)
                )
            )
            # O instante normativo da decisao e lido SOMENTE depois de TODOS os locks
            # estarem adquiridos: uma requisicao que ficou bloqueada nao decide sobre um
            # instante antigo.
            decision_now = self._clock()

            if denial_reason is not None:
                return SessionRefreshOutcome("denied", decision_now, None, denial_reason=denial_reason)

            if session_model is None:
                return SessionRefreshOutcome("denied", decision_now, None)

            current_session = session_model.to_domain(
                inactivity_timeout_seconds=self._inactivity_timeout_seconds,
                absolute_timeout_seconds=self._absolute_timeout_seconds,
            )

            # Status de encerramento por decisao antes do tempo: a leitura protegida e
            # a autoridade final, e nao a pre-leitura feita pelo servico.
            if current_session.status not in {SessionStatus.ACTIVE, SessionStatus.EXPIRED}:
                return SessionRefreshOutcome("denied", decision_now, current_session)

            session_ended_by_time = (
                current_session.status == SessionStatus.EXPIRED
                or current_session.is_expired(decision_now)
            )

            # Eleicao do vencedor. Se perder, nada mais e escrito e a fabrica de
            # material nem e chamada: sem atividade, sem expiracao, sem sessao nova.
            if not self._rotate_refresh_token(db_session, request, decision_now):
                return SessionRefreshOutcome("conflict", decision_now, current_session)

            if not session_ended_by_time:
                target = RefreshTarget(
                    session_id=current_session.session_id,
                    user_id=request.user_id,
                    device_id=request.device_id,
                )
                artifacts = self._build_artifacts(request, target, decision_now)
                self._renew_activity(db_session, current_session.session_id, decision_now)
                current_session.update_last_activity(decision_now)
                self._insert_replacement(db_session, request.token_hash, artifacts, decision_now)

                return SessionRefreshOutcome(
                    "same_session",
                    decision_now,
                    current_session,
                    artifacts,
                )

            session_expired_now = False

            if current_session.status == SessionStatus.ACTIVE:
                session_expired_now = self._expire_session(
                    db_session,
                    current_session.session_id,
                    decision_now,
                )

            successor_session = Session.create(
                session_id=request.successor_session_id,
                user_id=request.user_id,
                started_at=decision_now,
                inactivity_timeout_seconds=self._inactivity_timeout_seconds,
                absolute_timeout_seconds=self._absolute_timeout_seconds,
                device_id=request.device_id,
            )
            # A sessao sucessora precisa existir antes do refresh token que a referencia.
            db_session.add(SessionModel.create(successor_session))
            db_session.flush()
            artifacts = self._build_artifacts(
                request,
                RefreshTarget(
                    session_id=successor_session.session_id,
                    user_id=request.user_id,
                    device_id=request.device_id,
                ),
                decision_now,
            )
            self._insert_replacement(db_session, request.token_hash, artifacts, decision_now)

            return SessionRefreshOutcome(
                "new_session",
                decision_now,
                successor_session,
                artifacts,
                session_expired_now=session_expired_now,
            )

    @staticmethod
    def _lock_device(db_session: OrmSession, request: SessionRefreshRequest) -> str | None:
        """Trava o dispositivo e devolve o motivo da negacao, se houver.

        A releitura sob lock impede que uma sessao sucessora criada aqui escape de um
        `revoke_device` concorrente (TASK-AUTH-016).
        """

        # Token sem dispositivo: a politica de dispositivo pertence ao servico.
        if request.device_id is None:
            return None

        device = db_session.scalar(
            select(DeviceModel)
            .where(DeviceModel.device_id == request.device_id)
            .with_for_update(read=True)
        )

        if device is None:
            return "device_not_found"

        if device.user_id != request.user_id:
            return "device_user_mismatch"

        if device.revoked_at is not None:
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

    @staticmethod
    def _rotate_refresh_token(
        db_session: OrmSession,
        request: SessionRefreshRequest,
        decision_now: datetime,
    ) -> bool:
        """Marca o refresh token como ROTATED, sem preencher `replaced_by_token_id`.

        O ponteiro so pode ser gravado depois que a linha do sucessor existe, por causa
        da FK auto-referente.
        """

        result = db_session.execute(
            update(RefreshTokenModel)
            .where(
                RefreshTokenModel.token_hash == request.token_hash,
                RefreshTokenModel.session_id == request.session_id,
                RefreshTokenModel.status == RefreshTokenStatus.ACTIVE.value,
                RefreshTokenModel.expires_at > decision_now,
            )
            .values(
                status=RefreshTokenStatus.ROTATED.value,
                revoked_at=decision_now,
                updated_at=decision_now,
            )
            # O SQLite devolve datetime naive no atributo ORM, e o sincronizador "evaluate"
            # compara em Python. O UPDATE roda inteiro no banco.
            .execution_options(synchronize_session=False)
        )

        return result.rowcount == 1

    @staticmethod
    def _renew_activity(db_session: OrmSession, session_id: str, decision_now: datetime) -> None:
        """Avanca `last_activity_at` sem retroceder. `updated_at` so muda quando avanca."""

        db_session.execute(
            update(SessionModel)
            .where(
                SessionModel.session_id == session_id,
                SessionModel.status == SessionStatus.ACTIVE.value,
                SessionModel.last_activity_at < decision_now,
            )
            .values(last_activity_at=decision_now, updated_at=decision_now)
            .execution_options(synchronize_session=False)
        )

    @staticmethod
    def _expire_session(db_session: OrmSession, session_id: str, decision_now: datetime) -> bool:
        result = db_session.execute(
            update(SessionModel)
            .where(
                SessionModel.session_id == session_id,
                SessionModel.status == SessionStatus.ACTIVE.value,
            )
            .values(
                status=SessionStatus.EXPIRED.value,
                ended_at=decision_now,
                end_reason="expired",
                updated_at=decision_now,
            )
            .execution_options(synchronize_session=False)
        )

        return result.rowcount == 1

    @staticmethod
    def _insert_replacement(
        db_session: OrmSession,
        token_hash: str,
        artifacts: RefreshArtifacts,
        decision_now: datetime,
    ) -> None:
        """Persiste o sucessor e so depois liga `replaced_by_token_id`.

        A sessionmaker do projeto usa `autoflush=False`, entao o `flush()` e explicito:
        o INSERT precisa ser emitido antes do UPDATE do ponteiro para a FK valer.
        """

        replacement = artifacts.replacement
        db_session.add(RefreshTokenModel.create(replacement))
        db_session.flush()
        db_session.execute(
            update(RefreshTokenModel)
            .where(RefreshTokenModel.token_hash == token_hash)
            .values(
                replaced_by_token_id=replacement.refresh_token_id,
                updated_at=decision_now,
            )
            .execution_options(synchronize_session=False)
        )
