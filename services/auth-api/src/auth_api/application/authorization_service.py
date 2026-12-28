"""Resolucao de permissoes com cache e fail closed (TASK-AUTH-018, ADR-007, ADR-009)."""

from __future__ import annotations

import logging

from auth_api.application.ports.authorization import (
    AuthorizationCache,
    AuthorizationCacheUnavailableError,
    AuthorizationSource,
    AuthorizationSourceUnavailableError,
    AuthorizationUnavailableError,
    UserAuthorization,
)

logger = logging.getLogger(__name__)


class AuthorizationService:
    """Resolve perfis e permissoes de um usuario e invalida o cache a pedido.

    O cache e consultado primeiro; sem entrada valida, o Servico de Usuarios e consultado
    e o resultado e gravado. Se a permissao nao puder ser resolvida, a operacao e recusada:
    nunca ha autorizacao concedida por omissao (ADR-007).
    """

    def __init__(self, source: AuthorizationSource, cache: AuthorizationCache) -> None:
        self._source = source
        self._cache = cache

    def resolve(
        self,
        user_id: str,
        *,
        correlation_id: str | None = None,
        access_token: str | None = None,
    ) -> UserAuthorization:
        """Devolve a autorizacao do usuario ou lanca AuthorizationUnavailableError.

        UserNotAuthorizableError passa adiante: o usuario nao existe ou nao tem acesso.
        """

        try:
            cached = self._cache.read(user_id)
        except AuthorizationCacheUnavailableError as exc:
            raise AuthorizationUnavailableError from exc

        if cached.authorization is not None:
            return cached.authorization

        try:
            authorization = self._source.get_authorization(
                user_id,
                correlation_id=correlation_id,
                access_token=access_token,
            )
        except AuthorizationSourceUnavailableError as exc:
            raise AuthorizationUnavailableError from exc

        try:
            self._cache.write(user_id, cached.stamp, authorization)
        except AuthorizationCacheUnavailableError:
            # A resposta da fonte e atual; so a gravacao falhou, e a proxima leitura consulta de novo.
            logger.warning(
                "Falha ao gravar a autorizacao no cache: event=authorization_cache_write correlation_id=%s",
                correlation_id,
            )

        return authorization

    def invalidate_users(self, user_ids: tuple[str, ...]) -> None:
        """Remove do cache os usuarios informados; lanca AuthorizationCacheUnavailableError."""

        self._cache.invalidate_users(user_ids)

    def invalidate_all(self) -> None:
        """Invalida o cache de todos os usuarios; lanca AuthorizationCacheUnavailableError."""

        self._cache.invalidate_all()
