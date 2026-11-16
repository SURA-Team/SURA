"""Verificacao do token de servico (ADR-031, TASK-USER-034)."""

from __future__ import annotations

import base64
import json

import pytest

from sura_common.service_auth import (
    ServiceKeysUnavailableError,
    ServiceTokenError,
    ServiceTokenVerifier,
)
from sura_common.service_auth.testing import ServiceTokenIssuer

AUDIENCE = "usuarios"
CALLER = "estrutura-organizacional"


@pytest.fixture(scope="module")
def issuer() -> ServiceTokenIssuer:
    return ServiceTokenIssuer()


def _verifier(issuer: ServiceTokenIssuer) -> ServiceTokenVerifier:
    return ServiceTokenVerifier(fetch_jwks=issuer.jwks, issuer=issuer.issuer, audience=AUDIENCE)


def test_TokenValidoDevolveOServicoChamador(issuer: ServiceTokenIssuer) -> None:
    token = issuer.issue(caller=CALLER, audience=AUDIENCE)

    assert _verifier(issuer).verify(token) == CALLER


def test_AudComoListaEAceitoQuandoContemODestino(issuer: ServiceTokenIssuer) -> None:
    token = issuer.issue(caller=CALLER, audience=AUDIENCE, aud=["arquivos", AUDIENCE])

    assert _verifier(issuer).verify(token) == CALLER


@pytest.mark.parametrize(
    "overrides",
    [
        {"aud": "arquivos"},
        {"aud": None},
        {"iss": "outro-emissor"},
        {"exp": 1},
        {"exp": None},
        {"exp": True},
        {"tokenUse": None},
        {"tokenUse": "access"},
        {"sub": None},
        {"sub": ""},
    ],
)
def test_ClaimInvalidaERecusada(issuer: ServiceTokenIssuer, overrides: dict) -> None:
    token = issuer.issue(caller=CALLER, audience=AUDIENCE, **overrides)

    with pytest.raises(ServiceTokenError):
        _verifier(issuer).verify(token)


@pytest.mark.parametrize("token", ["", "abc", "a.b", "a.b.c", "a..c", "....", "é.é.é"])
def test_TokenMalformadoERecusado(issuer: ServiceTokenIssuer, token: str) -> None:
    with pytest.raises(ServiceTokenError):
        _verifier(issuer).verify(token)


def test_TokenComCaractereNaoAsciiERecusado(issuer: ServiceTokenIssuer) -> None:
    # `kid` valido no cabecalho e caractere nao ASCII no payload.
    header, _, signature = issuer.issue(caller=CALLER, audience=AUDIENCE).split(".")

    with pytest.raises(ServiceTokenError):
        _verifier(issuer).verify(f"{header}.payloadé.{signature}")


def test_AssinaturaDeOutraChaveERecusada(issuer: ServiceTokenIssuer) -> None:
    other = ServiceTokenIssuer()
    forged = other.issue(caller=CALLER, audience=AUDIENCE)
    # Mesmo `kid` da chave publicada, mas com a assinatura de outra chave.
    header, payload, _ = issuer.issue(caller=CALLER, audience=AUDIENCE).split(".")
    tampered = f"{header}.{payload}.{forged.split('.')[2]}"

    with pytest.raises(ServiceTokenError):
        _verifier(issuer).verify(forged)
    with pytest.raises(ServiceTokenError):
        _verifier(issuer).verify(tampered)


def test_AlgoritmoDiferenteDeRs256ERecusado(issuer: ServiceTokenIssuer) -> None:
    _, payload, signature = issuer.issue(caller=CALLER, audience=AUDIENCE).split(".")
    header = base64.urlsafe_b64encode(
        json.dumps({"alg": "none", "kid": issuer.kid}).encode()
    ).rstrip(b"=")

    with pytest.raises(ServiceTokenError):
        _verifier(issuer).verify(f"{header.decode()}.{payload}.{signature}")


def test_ChaveNovaEAceitaDepoisDaRotacaoSemEsperarOCache() -> None:
    old, new = ServiceTokenIssuer(), ServiceTokenIssuer()
    published = [old.jwks()]
    now = [1_000.0]
    verifier = ServiceTokenVerifier(
        fetch_jwks=lambda: published[0],
        issuer=old.issuer,
        audience=AUDIENCE,
        clock=lambda: now[0],
    )

    assert verifier.verify(old.issue(caller=CALLER, audience=AUDIENCE, exp=10_000)) == CALLER

    published[0] = {"keys": old.jwks()["keys"] + new.jwks()["keys"]}
    new_token = new.issue(caller=CALLER, audience=AUDIENCE, exp=10_000)

    # Dentro do intervalo minimo, o `kid` desconhecido nao gera nova leitura.
    with pytest.raises(ServiceTokenError):
        verifier.verify(new_token)

    now[0] += 11
    assert verifier.verify(new_token) == CALLER


def test_SemChavesEComAAuthApiForaLevantaIndisponibilidade(issuer: ServiceTokenIssuer) -> None:
    def failing() -> dict:
        raise RuntimeError("auth-api fora")

    verifier = ServiceTokenVerifier(fetch_jwks=failing, issuer=issuer.issuer, audience=AUDIENCE)

    with pytest.raises(ServiceKeysUnavailableError):
        verifier.verify(issuer.issue(caller=CALLER, audience=AUDIENCE))


def test_ComChavesJaLidasAFalhaDaAuthApiNaoDerrubaAVerificacao(
    issuer: ServiceTokenIssuer,
) -> None:
    fail = [False]
    now = [1_000.0]

    def fetch() -> dict:
        if fail[0]:
            raise RuntimeError("auth-api fora")
        return issuer.jwks()

    verifier = ServiceTokenVerifier(
        fetch_jwks=fetch, issuer=issuer.issuer, audience=AUDIENCE, clock=lambda: now[0]
    )
    token = issuer.issue(caller=CALLER, audience=AUDIENCE, exp=10_000)
    assert verifier.verify(token) == CALLER

    fail[0] = True
    now[0] += 301
    assert verifier.verify(token) == CALLER


def test_ChaveRsaFracaDoJwkSetEIgnorada(issuer: ServiceTokenIssuer) -> None:
    jwks = {"keys": [{"kty": "RSA", "kid": "fraca", "n": "AQAB", "e": "AQAB"}, {"kty": "EC"}, 1]}
    verifier = ServiceTokenVerifier(
        fetch_jwks=lambda: jwks, issuer=issuer.issuer, audience=AUDIENCE
    )

    with pytest.raises(ServiceTokenError):
        verifier.verify(issuer.issue(caller=CALLER, audience=AUDIENCE))
