"""Repositorio PostgreSQL de refresh tokens persistidos por hash."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session, sessionmaker

from auth_api.domain.refresh_token import RefreshToken, RefreshTokenStatus
from auth_api.infrastructure.database.models import RefreshTokenModel


class PostgresRefreshTokenRepository:
    """Persistencia SQLAlchemy sincrona para refresh tokens."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    @property
    def session_factory(self) -> sessionmaker[Session]:
        """Fabrica de sessoes SQLAlchemy, compartilhada com a unidade de refresh."""

        return self._session_factory

    def save(self, refresh_token: RefreshToken) -> None:
        with self._session_factory.begin() as session:
            refresh_token_model = session.get(RefreshTokenModel, refresh_token.refresh_token_id)

            if refresh_token_model is None:
                session.add(RefreshTokenModel.create(refresh_token))
                return

            refresh_token_model.update_from_domain(refresh_token)

    def find_by_hash(self, token_hash: str) -> RefreshToken | None:
        if not token_hash:
            return None

        with self._session_factory() as session:
            refresh_token_model = session.scalar(
                select(RefreshTokenModel).where(RefreshTokenModel.token_hash == token_hash)
            )

            if refresh_token_model is None:
                return None

            return refresh_token_model.to_domain()

    def find_active_by_hash(self, token_hash: str) -> RefreshToken | None:
        refresh_token = self.find_by_hash(token_hash)

        if refresh_token is None or not refresh_token.is_active(datetime.now(UTC)):
            return None

        return refresh_token

    def mark_reused_and_revoke_chain(
        self,
        refresh_token_id: str,
        reused_at: datetime,
    ) -> tuple[str, ...]:
        """Contem a cadeia de substituicao atingida por um reuse, em uma transacao.

        Cada no e travado com `SELECT ... FOR UPDATE`: uma rotacao concorrente do
        rabo da cadeia fica bloqueada ate o commit e depois perde a disputa, e uma
        rotacao que tenha concluido antes deixa o `replaced_by_token_id` atualizado,
        de modo que a caminhada alcanca o filho novo. Nenhum descendente escapa.
        """

        if not refresh_token_id:
            return ()

        with self._session_factory.begin() as session:
            presented_model = session.scalar(
                select(RefreshTokenModel)
                .where(RefreshTokenModel.refresh_token_id == refresh_token_id)
                .with_for_update()
            )

            if presented_model is None:
                return ()

            presented_model.status = RefreshTokenStatus.REUSED.value
            presented_model.reuse_detected_at = reused_at
            presented_model.updated_at = reused_at

            session_ids: list[str] = [presented_model.session_id]
            visited = {presented_model.refresh_token_id}
            next_token_id = presented_model.replaced_by_token_id

            # A cadeia e linear: cada token tem no maximo um sucessor, porque
            # `replaced_by_token_id` e escrito uma unica vez pela rotacao atomica.
            # `visited` existe apenas como protecao contra ciclo acidental.
            while next_token_id is not None and next_token_id not in visited:
                descendant_model = session.scalar(
                    select(RefreshTokenModel)
                    .where(RefreshTokenModel.refresh_token_id == next_token_id)
                    .with_for_update()
                )

                if descendant_model is None:
                    break

                visited.add(descendant_model.refresh_token_id)

                if descendant_model.session_id not in session_ids:
                    session_ids.append(descendant_model.session_id)

                # So os descendentes que ainda concedem renovacao mudam de estado. Um
                # descendente ja ROTATED ou REVOKED guarda o historico da cadeia, e
                # quem ainda concede acesso e o proximo no, alcancado pela caminhada.
                if descendant_model.status == RefreshTokenStatus.ACTIVE.value:
                    descendant_model.status = RefreshTokenStatus.REVOKED.value
                    descendant_model.revoked_at = reused_at
                    descendant_model.updated_at = reused_at

                next_token_id = descendant_model.replaced_by_token_id

            return tuple(session_ids)

    def mark_revoked(self, refresh_token_id: str, revoked_at: datetime, reason: str) -> bool:
        del reason

        with self._session_factory.begin() as session:
            refresh_token_model = session.get(RefreshTokenModel, refresh_token_id)

            if refresh_token_model is None:
                return False

            refresh_token_model.status = RefreshTokenStatus.REVOKED.value
            refresh_token_model.revoked_at = revoked_at
            refresh_token_model.updated_at = revoked_at

            return True

    def find_active_by_session(self, session_id: str) -> list[RefreshToken]:
        if not session_id:
            return []

        now = datetime.now(UTC)

        with self._session_factory() as session:
            refresh_token_models = session.scalars(
                select(RefreshTokenModel).where(RefreshTokenModel.session_id == session_id)
            ).all()

            return [
                refresh_token
                for refresh_token in (
                    refresh_token_model.to_domain() for refresh_token_model in refresh_token_models
                )
                if refresh_token.is_active(now)
            ]

    def revoke_all_by_session(self, session_id: str, revoked_at: datetime, reason: str) -> int:
        del reason

        with self._session_factory.begin() as session:
            refresh_token_models = session.scalars(
                select(RefreshTokenModel).where(RefreshTokenModel.session_id == session_id)
            ).all()
            revoked_count = 0

            for refresh_token_model in refresh_token_models:
                if not refresh_token_model.to_domain().is_active(revoked_at):
                    continue

                refresh_token_model.status = RefreshTokenStatus.REVOKED.value
                refresh_token_model.revoked_at = revoked_at
                refresh_token_model.updated_at = revoked_at
                revoked_count += 1

            return revoked_count

    def revoke_active_by_user(self, user_id: str, revoked_at: datetime, reason: str) -> int:
        """Revoga via UPDATE direto os refresh tokens ativos e nao expirados de um usuario."""

        del reason

        with self._session_factory.begin() as session:
            result = session.execute(
                update(RefreshTokenModel)
                .where(
                    RefreshTokenModel.user_id == user_id,
                    RefreshTokenModel.status == RefreshTokenStatus.ACTIVE.value,
                    RefreshTokenModel.expires_at > revoked_at,
                )
                .values(
                    status=RefreshTokenStatus.REVOKED.value,
                    revoked_at=revoked_at,
                    updated_at=revoked_at,
                )
                .execution_options(synchronize_session=False)
            )

            return result.rowcount

    def revoke_active_by_device(self, device_id: str, revoked_at: datetime, reason: str) -> int:
        """Revoga via UPDATE direto os refresh tokens ativos e nao expirados de um dispositivo."""

        del reason

        with self._session_factory.begin() as session:
            result = session.execute(
                update(RefreshTokenModel)
                .where(
                    RefreshTokenModel.device_id == device_id,
                    RefreshTokenModel.status == RefreshTokenStatus.ACTIVE.value,
                    RefreshTokenModel.expires_at > revoked_at,
                )
                .values(
                    status=RefreshTokenStatus.REVOKED.value,
                    revoked_at=revoked_at,
                    updated_at=revoked_at,
                )
                .execution_options(synchronize_session=False)
            )

            return result.rowcount
