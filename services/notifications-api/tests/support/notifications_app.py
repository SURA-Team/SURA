"""App do notifications-api para os testes de contrato e de integracao (SPEC-040, T025).

O banco e o PostgreSQL de `NOTIFICATIONS_TEST_POSTGRES_URL`. A Auth API e o Servico de
Usuarios sao dubles em memoria (`stubs.py`), e o catalogo traz os dois tipos de teste.

O app roda como fora de `local` e `test` (`homologacao`), para a operacao interna exigir o
token de servico do ADR-031: `service_headers("usuarios")` monta o token de um
consumidor, assinado por uma chave de teste cujo JWK Set o verificador le.

O push vai ao emissor simulado (`push`). O despacho imediato depois do 202 so roda com
`dispatch=True`: os testes da publicacao conferem o evento ainda pendente, e os do
despacho e da central o ligam (no `TestClient`, a tarefa em segundo plano termina antes
de a resposta voltar).
"""

from __future__ import annotations

from dataclasses import dataclass

from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.orm import sessionmaker
from stubs import TEST_CATALOG, FakeIdentity, FakeUsers, FixedClock
from sura_common.service_auth import ServiceTokenVerifier
from sura_common.service_auth.testing import ServiceTokenIssuer

from notifications_api.api.dependencies import (
    get_catalog,
    get_clock,
    get_dispatcher,
    get_identity,
    get_notifications_settings,
    get_push_sender,
    get_session_factory,
    get_user_directory,
)
from notifications_api.api.internal_auth import (
    SERVICE_IDENTIFIER,
    get_service_token_verifier,
)
from notifications_api.infrastructure.database import create_session_factory
from notifications_api.infrastructure.push.fake_sender import FakePushSender
from notifications_api.main import create_app
from notifications_api.settings import NotificationsSettings

ISSUER = ServiceTokenIssuer()
PROTECTED_SETTINGS = NotificationsSettings(
    sura_env="homologacao", service_client_secret="segredo-de-teste"
)


def service_headers(caller: str, audience: str = SERVICE_IDENTIFIER) -> dict[str, str]:
    """Cabecalho `Authorization` com o token de servico de `caller` (ADR-031)."""

    return {"Authorization": f"Bearer {ISSUER.issue(caller=caller, audience=audience)}"}


def build_verifier() -> ServiceTokenVerifier:
    return ServiceTokenVerifier(
        fetch_jwks=ISSUER.jwks, issuer=ISSUER.issuer, audience=SERVICE_IDENTIFIER
    )


@dataclass
class NotificationsTestApp:
    client: TestClient
    identity: FakeIdentity
    users: FakeUsers
    clock: FixedClock
    session_factory: sessionmaker
    push: FakePushSender


class _NoDispatch:
    """Despacho desligado: o evento fica pendente, como logo depois do 202."""

    def run_pass(self, *args: object, **kwargs: object) -> None:
        return None


def build_notifications_app(
    engine: Engine,
    settings: NotificationsSettings = PROTECTED_SETTINGS,
    *,
    dispatch: bool = False,
) -> NotificationsTestApp:
    identity, users, clock = FakeIdentity(), FakeUsers(), FixedClock()
    push = FakePushSender(env="test")
    session_factory = create_session_factory(engine)
    verifier = build_verifier()
    app = create_app()
    app.dependency_overrides[get_session_factory] = lambda: session_factory
    app.dependency_overrides[get_notifications_settings] = lambda: settings
    app.dependency_overrides[get_service_token_verifier] = lambda: verifier
    app.dependency_overrides[get_identity] = lambda: identity
    app.dependency_overrides[get_user_directory] = lambda: users
    app.dependency_overrides[get_catalog] = lambda: TEST_CATALOG
    app.dependency_overrides[get_clock] = lambda: clock
    app.dependency_overrides[get_push_sender] = lambda: push
    if not dispatch:
        app.dependency_overrides[get_dispatcher] = _NoDispatch
    return NotificationsTestApp(
        client=TestClient(app),
        identity=identity,
        users=users,
        clock=clock,
        session_factory=session_factory,
        push=push,
    )
