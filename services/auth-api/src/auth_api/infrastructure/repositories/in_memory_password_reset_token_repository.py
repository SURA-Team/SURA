"""Repositorio in-memory de tokens de reset de senha."""

from __future__ import annotations

from copy import deepcopy
from datetime import UTC, datetime
from threading import RLock

from auth_api.domain.password_reset_token import FINAL_STATUSES, PasswordResetToken


class InMemoryPasswordResetTokenRepository:
    """Persistencia em memoria de reset tokens para desenvolvimento e testes."""

    def __init__(self) -> None:
        self._tokens_by_id: dict[str, PasswordResetToken] = {}
        self._lock = RLock()

    def save(self, reset_token: PasswordResetToken) -> None:
        """Salva ou substitui um reset token por id."""

        with self._lock:
            self._tokens_by_id[reset_token.reset_token_id] = deepcopy(reset_token)

    def find_by_hash(self, token_hash: str) -> PasswordResetToken | None:
        """Busca um reset token pelo hash persistido."""

        with self._lock:
            for reset_token in self._tokens_by_id.values():
                if reset_token.token_hash == token_hash:
                    return deepcopy(reset_token)

            return None

    def find_active_by_hash(self, token_hash: str) -> PasswordResetToken | None:
        """Busca um reset token ativo pelo hash persistido."""

        with self._lock:
            now = datetime.now(UTC)

            for reset_token in self._tokens_by_id.values():
                if reset_token.token_hash == token_hash and reset_token.is_active(now):
                    return deepcopy(reset_token)

            return None

    def consume_active_by_hash(self, token_hash: str, used_at: datetime) -> PasswordResetToken | None:
        """Consome atomicamente um token ativo marcando-o como USED."""

        with self._lock:
            for reset_token in self._tokens_by_id.values():
                if reset_token.token_hash != token_hash:
                    continue

                if not reset_token.is_active(used_at):
                    return None

                reset_token.mark_used(used_at=used_at)

                return deepcopy(reset_token)

            return None

    def find_active_by_user(self, user_id: str) -> list[PasswordResetToken]:
        """Lista reset tokens ativos vinculados a um usuario."""

        with self._lock:
            now = datetime.now(UTC)

            return [
                deepcopy(reset_token)
                for reset_token in self._tokens_by_id.values()
                if reset_token.user_id == user_id and reset_token.is_active(now)
            ]

    def mark_used(self, reset_token_id: str, used_at: datetime) -> bool:
        """Marca um reset token como usado. Retorna False para estados finais."""

        with self._lock:
            reset_token = self._tokens_by_id.get(reset_token_id)

            if reset_token is None:
                return False

            if reset_token.status in FINAL_STATUSES:
                return False

            reset_token.mark_used(used_at=used_at)

            return True

    def mark_expired(self, reset_token_id: str, expired_at: datetime) -> bool:
        """Marca um reset token como expirado. Retorna False para estados finais."""

        with self._lock:
            reset_token = self._tokens_by_id.get(reset_token_id)

            if reset_token is None:
                return False

            if reset_token.status in FINAL_STATUSES:
                return False

            reset_token.mark_expired(expired_at=expired_at)

            return True

    def mark_revoked(self, reset_token_id: str, revoked_at: datetime, reason: str) -> bool:
        """Marca um reset token como revogado. Retorna False para estados finais."""

        with self._lock:
            reset_token = self._tokens_by_id.get(reset_token_id)

            if reset_token is None:
                return False

            if reset_token.status in FINAL_STATUSES:
                return False

            reset_token.mark_revoked(revoked_at=revoked_at, reason=reason)

            return True

    def revoke_active_by_user(self, user_id: str, revoked_at: datetime, reason: str) -> int:
        """Revoga todos os reset tokens ativos de um usuario."""

        with self._lock:
            revoked_count = 0

            for reset_token in self._tokens_by_id.values():
                if reset_token.user_id != user_id or not reset_token.is_active(revoked_at):
                    continue

                reset_token.mark_revoked(revoked_at=revoked_at, reason=reason)
                revoked_count += 1

            return revoked_count

    def increment_attempt_count(self, reset_token_id: str, attempted_at: datetime) -> bool:
        """Incrementa tentativas de uso de um reset token."""

        with self._lock:
            reset_token = self._tokens_by_id.get(reset_token_id)

            if reset_token is None:
                return False

            reset_token.increment_attempt_count(attempted_at=attempted_at)

            return True
