"""Repositorio in-memory de refresh tokens."""

from __future__ import annotations

from copy import deepcopy
from datetime import UTC, datetime
from threading import RLock

from auth_api.domain.refresh_token import RefreshToken, RefreshTokenStatus


class InMemoryRefreshTokenRepository:
    """Persistencia em memoria de refresh tokens para desenvolvimento e testes."""

    def __init__(self) -> None:
        self._tokens_by_id: dict[str, RefreshToken] = {}
        self._lock = RLock()

    @property
    def lock(self) -> RLock:
        """Lock que protege este repositorio."""

        return self._lock

    def adopt_lock(self, lock: RLock) -> None:
        """Passa a usar o lock informado, para ser atomico junto de outro repositorio.

        A unidade de refresh precisa de UM unico lock sobre sessoes e refresh tokens.
        Chamado na montagem, antes do uso concorrente; e idempotente.
        """

        self._lock = lock

    def snapshot_state(self) -> dict[str, RefreshToken]:
        """Copia o estado, para o rollback local da unidade de refresh."""

        with self._lock:
            return {key: deepcopy(value) for key, value in self._tokens_by_id.items()}

    def restore_state(self, state: dict[str, RefreshToken]) -> None:
        """Restaura o estado copiado por `snapshot_state`."""

        with self._lock:
            self._tokens_by_id = state

    def save(self, refresh_token: RefreshToken) -> None:
        """Salva ou substitui um registro de refresh token por id."""

        with self._lock:
            self._tokens_by_id[refresh_token.refresh_token_id] = deepcopy(refresh_token)

    def find_by_hash(self, token_hash: str) -> RefreshToken | None:
        """Busca um refresh token pelo hash persistido."""

        with self._lock:
            refresh_token = self._find_by_hash_unlocked(token_hash)

            return deepcopy(refresh_token) if refresh_token is not None else None

    def _find_by_hash_unlocked(self, token_hash: str) -> RefreshToken | None:
        """Localiza o registro vivo por hash. Exige o lock ja adquirido."""

        for refresh_token in self._tokens_by_id.values():
            if refresh_token.token_hash == token_hash:
                return refresh_token

        return None

    def find_active_by_hash(self, token_hash: str) -> RefreshToken | None:
        """Busca um refresh token ativo pelo hash persistido."""

        with self._lock:
            for refresh_token in self._tokens_by_id.values():
                if refresh_token.token_hash == token_hash and refresh_token.is_active(datetime.now(UTC)):
                    return deepcopy(refresh_token)

            return None

    def rotate_active_by_hash(
        self,
        token_hash: str,
        replacement: RefreshToken,
        rotated_at: datetime,
    ) -> RefreshToken | None:
        """Rotaciona um refresh token ativo sob um unico lock (TASK-AUTH-015).

        Todos os leitores deste repositorio tomam o mesmo `RLock`, entao nenhum
        observa o filho sem o pai rotacionado nem o contrario. Quando o token antigo
        nao esta mais ativo, nada e alterado e `replacement` nao e inserido.
        """

        if not token_hash:
            return None

        with self._lock:
            refresh_token = self._find_by_hash_unlocked(token_hash)

            if refresh_token is None or not refresh_token.is_active(rotated_at):
                return None

            self._tokens_by_id[replacement.refresh_token_id] = deepcopy(replacement)
            refresh_token.mark_rotated(
                replaced_by_token_id=replacement.refresh_token_id,
                rotated_at=rotated_at,
            )
            refresh_token.revoked_at = rotated_at

            return deepcopy(refresh_token)

    def mark_reused_and_revoke_chain(
        self,
        refresh_token_id: str,
        reused_at: datetime,
    ) -> tuple[str, ...]:
        """Contem a cadeia de substituicao atingida por um reuse, sob um unico lock."""

        with self._lock:
            presented_token = self._tokens_by_id.get(refresh_token_id)

            if presented_token is None:
                return ()

            presented_token.mark_reused(reused_at=reused_at)
            session_ids = [presented_token.session_id]
            visited = {presented_token.refresh_token_id}
            next_token_id = presented_token.replaced_by_token_id

            while next_token_id is not None and next_token_id not in visited:
                descendant = self._tokens_by_id.get(next_token_id)

                if descendant is None:
                    break

                visited.add(descendant.refresh_token_id)

                if descendant.session_id not in session_ids:
                    session_ids.append(descendant.session_id)

                # So os descendentes que ainda concedem renovacao mudam de estado. Um
                # descendente ja ROTATED ou REVOKED guarda o historico da cadeia, e
                # quem ainda concede acesso e o proximo no, alcancado pela caminhada.
                if descendant.status == RefreshTokenStatus.ACTIVE:
                    descendant.mark_revoked(revoked_at=reused_at)

                next_token_id = descendant.replaced_by_token_id

            return tuple(session_ids)

    def mark_revoked(self, refresh_token_id: str, revoked_at: datetime, reason: str) -> bool:
        """Marca um refresh token como revogado."""

        del reason

        with self._lock:
            refresh_token = self._tokens_by_id.get(refresh_token_id)

            if refresh_token is None:
                return False

            refresh_token.mark_revoked(revoked_at=revoked_at)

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
