"""Cache de autorizacao por usuario, valido ate a invalidacao (TASK-AUTH-018, ADR-009).

Os mesmos casos valem para o cache em memoria e para o cache Redis, este sobre um Redis
simulado com os comandos usados.
"""

from __future__ import annotations

from collections.abc import Callable

import pytest

from auth_api.application.ports.authorization import (
    AuthorizationCache,
    AuthorizationCacheUnavailableError,
    Permission,
    UserAuthorization,
)
from auth_api.infrastructure.repositories import (
    InMemoryAuthorizationCache,
    RedisAuthorizationCache,
)


class FakeRedis:
    """Os comandos de string usados pelo cache, com falha simulada."""

    def __init__(self) -> None:
        self.values: dict[str, str] = {}
        self.fail = False

    def _check(self) -> None:
        if self.fail:
            raise ConnectionError("Redis indisponivel")

    def get(self, key: str) -> str | None:
        self._check()
        return self.values.get(key)

    def mget(self, *keys: str) -> list[str | None]:
        self._check()
        return [self.values.get(key) for key in keys]

    def set(self, key: str, value: str) -> None:
        self._check()
        self.values[key] = value

    def incr(self, key: str) -> int:
        self._check()
        self.values[key] = str(int(self.values.get(key, "0")) + 1)
        return int(self.values[key])

    def delete(self, key: str) -> None:
        self._check()
        self.values.pop(key, None)

    def pipeline(self, transaction: bool = True) -> FakePipeline:
        del transaction
        return FakePipeline(self)


class FakePipeline:
    def __init__(self, redis: FakeRedis) -> None:
        self._redis = redis
        self._commands: list[Callable[[], object]] = []

    def incr(self, key: str) -> None:
        self._commands.append(lambda: self._redis.incr(key))

    def delete(self, key: str) -> None:
        self._commands.append(lambda: self._redis.delete(key))

    def execute(self) -> list[object]:
        return [command() for command in self._commands]


def _authorization(user_id: str = "user-1", code: str = "users.users.read") -> UserAuthorization:
    return UserAuthorization(
        user_id=user_id,
        roles=("gerente-de-hotel",),
        permissions=(Permission(code=code, scope="property"), Permission(code="auth.audit.read")),
    )


@pytest.fixture(params=["memoria", "redis"])
def cache(request: pytest.FixtureRequest) -> AuthorizationCache:
    if request.param == "memoria":
        return InMemoryAuthorizationCache()

    return RedisAuthorizationCache(FakeRedis())


def _write_fresh(cache: AuthorizationCache, authorization: UserAuthorization) -> None:
    stamp = cache.read(authorization.user_id).stamp
    cache.write(authorization.user_id, stamp, authorization)


def test_LeituraSemEntradaDevolveAusente(cache: AuthorizationCache) -> None:
    assert cache.read("user-1").authorization is None


def test_EntradaGravadaEhDevolvidaNaLeituraSeguinte(cache: AuthorizationCache) -> None:
    _write_fresh(cache, _authorization())

    assert cache.read("user-1").authorization == _authorization()


def test_InvalidarUsuarioAlcancaSoEle(cache: AuthorizationCache) -> None:
    _write_fresh(cache, _authorization("user-1"))
    _write_fresh(cache, _authorization("user-2"))

    cache.invalidate_users(("user-1",))

    assert cache.read("user-1").authorization is None
    assert cache.read("user-2").authorization == _authorization("user-2")


def test_InvalidarTodosAlcancaTodosOsUsuarios(cache: AuthorizationCache) -> None:
    _write_fresh(cache, _authorization("user-1"))
    _write_fresh(cache, _authorization("user-2"))

    cache.invalidate_all()

    assert cache.read("user-1").authorization is None
    assert cache.read("user-2").authorization is None


def test_InvalidarUsuarioSemCacheNaoEhErro(cache: AuthorizationCache) -> None:
    cache.invalidate_users(("sem-cache",))
    cache.invalidate_users(("sem-cache",))

    assert cache.read("sem-cache").authorization is None


@pytest.mark.parametrize("invalidar", ["usuario", "todos"])
def test_GravacaoDepoisDeInvalidacaoConcorrenteEhIgnorada(
    cache: AuthorizationCache,
    invalidar: str,
) -> None:
    """A fonte foi consultada antes da mudanca; a resposta antiga nao pode ficar no cache."""

    stamp_antes_da_consulta = cache.read("user-1").stamp

    if invalidar == "usuario":
        cache.invalidate_users(("user-1",))
    else:
        cache.invalidate_all()

    cache.write("user-1", stamp_antes_da_consulta, _authorization(code="permissao.revogada"))

    assert cache.read("user-1").authorization is None


def test_RedisIndisponivelNaLeituraENaInvalidacao() -> None:
    redis = FakeRedis()
    cache = RedisAuthorizationCache(redis)
    redis.fail = True

    with pytest.raises(AuthorizationCacheUnavailableError):
        cache.read("user-1")

    with pytest.raises(AuthorizationCacheUnavailableError):
        cache.invalidate_users(("user-1",))

    with pytest.raises(AuthorizationCacheUnavailableError):
        cache.invalidate_all()


def test_EntradaIlegivelNoRedisContaComoAusente() -> None:
    redis = FakeRedis()
    cache = RedisAuthorizationCache(redis)
    redis.values["auth-api:authorization:{user-1}:entry"] = "nao-e-json"

    assert cache.read("user-1").authorization is None


def test_ChavesDoUsuarioUsamAMesmaHashTag() -> None:
    redis = FakeRedis()
    cache = RedisAuthorizationCache(redis)

    _write_fresh(cache, _authorization())
    cache.invalidate_users(("user-1",))

    assert set(redis.values) == {"auth-api:authorization:{user-1}:version"}
