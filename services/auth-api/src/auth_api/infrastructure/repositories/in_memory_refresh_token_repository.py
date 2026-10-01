"""Repositorio in-memory de refresh tokens."""

from __future__ import annotations

from copy import deepcopy
from datetime import UTC, datetime
from threading import RLock

from auth_api.domain.refresh_token import RefreshToken


class InMemoryRefreshTokenRepository:
    """Persistencia em memoria de refresh tokens para desenvolvimento e testes."""

    def __init__(self) -> None:
        self._tokens_by_id: dict[str, RefreshToken] = {}
        self._lock = RLock()

    def save(self, refresh_token: RefreshToken) -> None:
        """Salva ou substitui um registro de refresh token por id."""

        with self._lock:
            self._tokens_by_id[refresh_token.refresh_token_id] = deepcopy(refresh_token)

    def find_by_hash(self, token_hash: str) -> RefreshToken | None:
        """Busca um refresh token pelo hash persistido."""

        with self._lock:
            for refresh_token in self._tokens_by_id.values():
                if refresh_token.token_hash == token_hash:
                    return deepcopy(refresh_token)

            return None

    def find_active_by_hash(self, token_hash: str) -> RefreshToken | None:
        """Busca um refresh token ativo pelo hash persistido."""

        with self._lock:
            for refresh_token in self._tokens_by_id.values():
                if refresh_token.token_hash == token_hash and refresh_token.is_active(datetime.now(UTC)):
                    return deepcopy(refresh_token)

            return None

    def consume_active_by_hash(
        self,
        token_hash: str,
        replaced_by_token_id: str,
        consumed_at: datetime,
    ) -> RefreshToken | None:
        """Consome atomicamente um refresh token ativo, rotacionando-o em uma unica operacao."""

        with self._lock:
            for refresh_token in self._tokens_by_id.values():
                if refresh_token.token_hash != token_hash:
                    continue

                if not refresh_token.is_active(consumed_at):
                    return None

                refresh_token.mark_rotated(
                    replaced_by_token_id=replaced_by_token_id,
                    rotated_at=consumed_at,
                )
                refresh_token.revoked_at = consumed_at

                return deepcopy(refresh_token)

            return None

    def mark_rotated(
        self,
        refresh_token_id: str,
        replaced_by_token_id: str,
        rotated_at: datetime,
    ) -> bool:
        """Marca um refresh token como rotacionado sem apagar o registro antigo."""

        with self._lock:
            refresh_token = self._tokens_by_id.get(refresh_token_id)

            if refresh_token is None:
                return False

            refresh_token.mark_rotated(
                replaced_by_token_id=replaced_by_token_id,
                rotated_at=rotated_at,
            )
            refresh_token.revoked_at = rotated_at

            return True

    def mark_revoked(self, refresh_token_id: str, revoked_at: datetime, reason: str) -> bool:
        """Marca um refresh token como revogado."""

        del reason

        with self._lock:
            refresh_token = self._tokens_by_id.get(refresh_token_id)

            if refresh_token is None:
                return False

            refresh_token.mark_revoked(revoked_at=revoked_at)

            return True

    def mark_reused(self, refresh_token_id: str, reused_at: datetime) -> bool:
        """Marca um refresh token como reutilizado."""

        with self._lock:
            refresh_token = self._tokens_by_id.get(refresh_token_id)

            if refresh_token is None:
                return False

            refresh_token.mark_reused(reused_at=reused_at)

            return True

    def find_active_by_session(self, session_id: str) -> list[RefreshToken]:
        """Lista refresh tokens ativos vinculados a uma sessao."""

        with self._lock:
            now = datetime.now(UTC)

            return [
                deepcopy(refresh_token)
                for refresh_token in self._tokens_by_id.values()
                if refresh_token.session_id == session_id and refresh_token.is_active(now)
            ]

    def revoke_all_by_session(self, session_id: str, revoked_at: datetime, reason: str) -> int:
        """Revoga todos os refresh tokens ativos de uma sessao."""

        del reason

        with self._lock:
            revoked_count = 0

            for refresh_token in self._tokens_by_id.values():
                if refresh_token.session_id != session_id or not refresh_token.is_active(revoked_at):
                    continue

                refresh_token.mark_revoked(revoked_at=revoked_at)
                revoked_count += 1

            return revoked_count

    def revoke_active_by_user(self, user_id: str, revoked_at: datetime, reason: str) -> int:
        """Revoga todos os refresh tokens ativos de um usuario."""

        del reason

        with self._lock:
            revoked_count = 0

            for refresh_token in self._tokens_by_id.values():
                if refresh_token.user_id != user_id or not refresh_token.is_active(revoked_at):
                    continue

                refresh_token.mark_revoked(revoked_at=revoked_at)
                revoked_count += 1

            return revoked_count

    def revoke_active_by_device(self, device_id: str, revoked_at: datetime, reason: str) -> int:
        """Revoga todos os refresh tokens ativos de um dispositivo."""

        del reason

        with self._lock:
            revoked_count = 0

            for refresh_token in self._tokens_by_id.values():
                if refresh_token.device_id != device_id or not refresh_token.is_active(revoked_at):
                    continue

                refresh_token.mark_revoked(revoked_at=revoked_at)
                revoked_count += 1

            return revoked_count
