"""Resolucao de permissoes com cache e fail closed (TASK-AUTH-018, ADR-007)."""

from __future__ import annotations

import pytest

from auth_api.application.authorization_service import AuthorizationService
from auth_api.application.ports.authorization import (
    AuthorizationCacheUnavailableError,
    AuthorizationSourceUnavailableError,
    AuthorizationUnavailableError,
    CachedAuthorization,
    CacheStamp,
    Permission,
    UserAuthorization,
    UserNotAuthorizableError,
)
from auth_api.infrastructure.repositories import InMemoryAuthorizationCache


class FakeSource:
    def __init__(self, *, error: Exception | None = None) -> None:
        self.calls: list[tuple[str, str | None, str | None]] = []
        self.error = error
        self.code = "users.users.read"

    def get_authorization(
        self,
        user_id: str,
        correlation_id: str | None = None,
        access_token: str | None = None,
    ) -> UserAuthorization:
        self.calls.append((user_id, correlation_id, access_token))

        if self.error is not None:
            raise self.error

        return UserAuthorization(
            user_id=user_id,
            roles=("gerente-de-hotel",),
            permissions=(Permission(code=self.code, scope="property"),),
        )


class BrokenCache(InMemoryAuthorizationCache):
    def __init__(self, *, read_fails: bool = False, write_fails: bool = False) -> None:
        super().__init__()
        self.read_fails = read_fails
        self.write_fails = write_fails

    def read(self, user_id: str) -> CachedAuthorization:
        if self.read_fails:
            raise AuthorizationCacheUnavailableError
        return super().read(user_id)

    def write(self, user_id: str, stamp: CacheStamp, authorization: UserAuthorization) -> None:
        if self.write_fails:
            raise AuthorizationCacheUnavailableError
        super().write(user_id, stamp, authorization)


def test_SegundaResolucaoNaoConsultaOServicoDeUsuarios() -> None:
    source = FakeSource()
    service = AuthorizationService(source, InMemoryAuthorizationCache())

    primeira = service.resolve("user-1", correlation_id="corr-1", access_token="token")
    segunda = service.resolve("user-1")

    assert primeira == segunda
    assert source.calls == [("user-1", "corr-1", "token")]


def test_InvalidacaoFazAProximaResolucaoConsultarDeNovo() -> None:
    source = FakeSource()
    service = AuthorizationService(source, InMemoryAuthorizationCache())
    service.resolve("user-1")
    source.code = "users.users.update"

    service.invalidate_users(("user-1",))

    assert service.resolve("user-1").permissions == (
        Permission(code="users.users.update", scope="property"),
    )
    assert len(source.calls) == 2


def test_ServicoDeUsuariosIndisponivelRecusaAResolucao() -> None:
    service = AuthorizationService(
        FakeSource(error=AuthorizationSourceUnavailableError()),
        InMemoryAuthorizationCache(),
    )

    with pytest.raises(AuthorizationUnavailableError):
        service.resolve("user-1")


def test_CacheIndisponivelRecusaAResolucaoSemConsultarAFonte() -> None:
    source = FakeSource()
    service = AuthorizationService(source, BrokenCache(read_fails=True))

    with pytest.raises(AuthorizationUnavailableError):
        service.resolve("user-1")

    assert source.calls == []


def test_FalhaSoNaGravacaoDevolveARespostaAtualDaFonte() -> None:
    source = FakeSource()
    service = AuthorizationService(source, BrokenCache(write_fails=True))

    assert service.resolve("user-1").user_id == "user-1"
    service.resolve("user-1")
    assert len(source.calls) == 2


def test_UsuarioSemAcessoNaoEhGuardadoNoCache() -> None:
    source = FakeSource(error=UserNotAuthorizableError())
    service = AuthorizationService(source, InMemoryAuthorizationCache())

    for _ in range(2):
        with pytest.raises(UserNotAuthorizableError):
            service.resolve("user-1")

    assert len(source.calls) == 2
