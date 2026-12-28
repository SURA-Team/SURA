"""Cache em memoria das autorizacoes, para testes e um unico processo local."""

from __future__ import annotations

from threading import Lock

from auth_api.application.ports.authorization import (
    CachedAuthorization,
    CacheStamp,
    UserAuthorization,
)


class InMemoryAuthorizationCache:
    """Mesmo comportamento de versoes do cache Redis, sem compartilhar entre processos."""

    def __init__(self) -> None:
        self._entries: dict[str, tuple[CacheStamp, UserAuthorization]] = {}
        self._user_versions: dict[str, int] = {}
        self._global_version = 0
        self._lock = Lock()

    def read(self, user_id: str) -> CachedAuthorization:
        with self._lock:
            stamp = CacheStamp(
                global_version=self._global_version,
                user_version=self._user_versions.get(user_id, 0),
            )
            entry = self._entries.get(user_id)

        if entry is None or entry[0] != stamp:
            return CachedAuthorization(authorization=None, stamp=stamp)

        return CachedAuthorization(authorization=entry[1], stamp=stamp)

    def write(self, user_id: str, stamp: CacheStamp, authorization: UserAuthorization) -> None:
        with self._lock:
            self._entries[user_id] = (stamp, authorization)

    def invalidate_users(self, user_ids: tuple[str, ...]) -> None:
        with self._lock:
            for user_id in user_ids:
                self._user_versions[user_id] = self._user_versions.get(user_id, 0) + 1
                self._entries.pop(user_id, None)

    def invalidate_all(self) -> None:
        with self._lock:
            self._global_version += 1
