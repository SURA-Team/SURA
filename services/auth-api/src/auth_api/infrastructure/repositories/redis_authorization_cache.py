"""Cache Redis das autorizacoes por usuario (TASK-AUTH-018, ADR-009)."""

from __future__ import annotations

import json
from typing import Any

from auth_api.application.ports.authorization import (
    AuthorizationCacheUnavailableError,
    CachedAuthorization,
    CacheStamp,
    Permission,
    UserAuthorization,
)

DEFAULT_KEY_PREFIX = "auth-api:authorization:"


class RedisAuthorizationCache:
    """Entradas validas ate a invalidacao, sem expiracao (ADR-009).

    Cada entrada guarda as versoes lidas antes da consulta ao Servico de Usuarios: a
    global, que sobe na invalidacao de todos, e a do usuario, que sobe na invalidacao
    dele. A leitura ignora a entrada cujas versoes nao sao mais as atuais. As chaves de um
    usuario usam a mesma hash tag, para ficarem no mesmo slot em um Redis em cluster.
    """

    def __init__(self, redis_client: Any, *, key_prefix: str = DEFAULT_KEY_PREFIX) -> None:
        self._redis_client = redis_client
        self._key_prefix = key_prefix

    @classmethod
    def from_url(cls, redis_url: str) -> RedisAuthorizationCache:
        """Cria o cache usando o cliente oficial redis-py."""

        try:
            from redis import Redis
        except ImportError as exc:  # pragma: no cover - depende do ambiente instalado
            raise RuntimeError(
                "O pacote 'redis' e obrigatorio quando AUTHORIZATION_CACHE_BACKEND=redis."
            ) from exc

        return cls(Redis.from_url(redis_url, decode_responses=True))

    def read(self, user_id: str) -> CachedAuthorization:
        try:
            global_raw = self._redis_client.get(self._global_key())
            entry_raw, user_raw = self._redis_client.mget(
                self._entry_key(user_id),
                self._version_key(user_id),
            )
            stamp = CacheStamp(global_version=_to_version(global_raw), user_version=_to_version(user_raw))
        # Qualquer falha do Redis impede a resolucao (fail closed, ADR-007).
        except Exception as exc:
            raise AuthorizationCacheUnavailableError from exc

        return CachedAuthorization(
            authorization=_decode_entry(entry_raw, stamp, user_id),
            stamp=stamp,
        )

    def write(self, user_id: str, stamp: CacheStamp, authorization: UserAuthorization) -> None:
        try:
            self._redis_client.set(self._entry_key(user_id), _encode_entry(stamp, authorization))
        except Exception as exc:
            raise AuthorizationCacheUnavailableError from exc

    def invalidate_users(self, user_ids: tuple[str, ...]) -> None:
        try:
            pipeline = self._redis_client.pipeline(transaction=False)

            for user_id in user_ids:
                pipeline.incr(self._version_key(user_id))
                pipeline.delete(self._entry_key(user_id))

            pipeline.execute()
        except Exception as exc:
            raise AuthorizationCacheUnavailableError from exc

    def invalidate_all(self) -> None:
        try:
            self._redis_client.incr(self._global_key())
        except Exception as exc:
            raise AuthorizationCacheUnavailableError from exc

    def _global_key(self) -> str:
        return f"{self._key_prefix}global-version"

    def _entry_key(self, user_id: str) -> str:
        return f"{self._key_prefix}{{{user_id}}}:entry"

    def _version_key(self, user_id: str) -> str:
        return f"{self._key_prefix}{{{user_id}}}:version"


def _to_version(raw: Any) -> int:
    """Versao ausente vale 0; um valor que nao e inteiro falha a leitura."""

    return 0 if raw is None else int(raw)


def _encode_entry(stamp: CacheStamp, authorization: UserAuthorization) -> str:
    return json.dumps(
        {
            "globalVersion": stamp.global_version,
            "userVersion": stamp.user_version,
            "roles": list(authorization.roles),
            "permissions": [
                {"code": permission.code, "scope": permission.scope}
                for permission in authorization.permissions
            ],
        },
        separators=(",", ":"),
    )


def _decode_entry(raw: Any, stamp: CacheStamp, user_id: str) -> UserAuthorization | None:
    """Entrada ausente, de outra versao ou ilegivel conta como ausente: a fonte e consultada."""

    if raw is None:
        return None

    try:
        entry = json.loads(raw)

        if (entry["globalVersion"], entry["userVersion"]) != (
            stamp.global_version,
            stamp.user_version,
        ):
            return None

        return UserAuthorization(
            user_id=user_id,
            roles=tuple(entry["roles"]),
            permissions=tuple(
                Permission(code=item["code"], scope=item["scope"]) for item in entry["permissions"]
            ),
        )
    except (ValueError, KeyError, TypeError):
        return None
