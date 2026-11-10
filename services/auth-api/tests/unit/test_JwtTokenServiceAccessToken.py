"""Access token em RS256 (ADR-005, TASK-AUTH-014)."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from auth_api.application.signing_keys import SigningKeySet, generate_private_key
from auth_api.application.token_service import JwtTokenService
from auth_api.domain.user import User
from auth_api.settings import AuthSettings

# Claims do access token definidas no ADR-005; permissoes nao entram no token (ADR-007).
CLAIMS_DO_ADR_005 = {"sub", "sessionId", "roles", "iat", "exp", "iss", "aud"}


def CriarUsuario(
    *,
    UserId: str = "user-001",
    Email: str = "alice@example.com",
) -> User:
    return User(
        user_id=UserId,
        email=Email,
        password_hash="hashed-password",
        roles=("operador",),
    )


def CriarServico(
    *,
    ChavePrivada: Any = None,
    ChavesPublicasAdicionais: tuple[Any, ...] = (),
    Settings: AuthSettings | None = None,
) -> JwtTokenService:
    chave = ChavePrivada or generate_private_key()

    return JwtTokenService(
        settings=Settings or AuthSettings(),
        signing_keys=SigningKeySet(chave, ChavesPublicasAdicionais),
    )


def DecodificarSegmento(Segmento: str) -> dict[str, Any]:
    padded = Segmento + "=" * (-len(Segmento) % 4)
    valor = json.loads(base64.urlsafe_b64decode(padded.encode("utf-8")).decode("utf-8"))

    assert isinstance(valor, dict)

    return valor


def CodificarSegmento(Valor: dict[str, Any]) -> str:
    raw = json.dumps(Valor, separators=(",", ":"), sort_keys=True).encode("utf-8")
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("utf-8")


def DecodificarCabecalhoJwt(Token: str) -> dict[str, Any]:
    return DecodificarSegmento(Token.split(".")[0])


def DecodificarPayloadJwt(Token: str) -> dict[str, Any]:
    return DecodificarSegmento(Token.split(".")[1])


def test_GenerateAccessTokenUsaExpiracaoDeQuinzeMinutos() -> None:
    usuario = CriarUsuario()
    instante_de_emissao = datetime(2026, 5, 9, 15, 0, tzinfo=UTC)
    token_service = CriarServico()

    access_token = token_service.generate_access_token(
        usuario,
        session_id="session-001",
        issued_at=instante_de_emissao,
    )

    payload = DecodificarPayloadJwt(access_token)

    assert payload["exp"] - payload["iat"] == 900


def test_AccessTokenTemAlgRs256EKidNoCabecalho() -> None:
    # Criterio 1 da TASK-AUTH-014.
    token_service = CriarServico()

    access_token = token_service.generate_access_token(CriarUsuario(), session_id="session-001")
    cabecalho = DecodificarCabecalhoJwt(access_token)

    assert cabecalho["alg"] == "RS256"
    assert cabecalho["typ"] == "JWT"
    assert cabecalho["kid"] == token_service.signing_keys.kid
    assert cabecalho["kid"]


def test_PayloadTemSoAsClaimsDoAdr005ESemPermissoes() -> None:
    # Criterio 5 da TASK-AUTH-014.
    usuario = CriarUsuario()
    settings = AuthSettings(jwt_issuer="emissor-teste", jwt_audience="publico-teste")
    token_service = CriarServico(Settings=settings)

    access_token = token_service.generate_access_token(usuario, session_id="session-001")
    payload = DecodificarPayloadJwt(access_token)

    assert set(payload) == CLAIMS_DO_ADR_005
    assert payload["sub"] == usuario.user_id
    assert payload["sessionId"] == "session-001"
    assert payload["roles"] == ["operador"]
    assert payload["iss"] == "emissor-teste"
    assert payload["aud"] == "publico-teste"
    assert not any("permission" in claim.lower() for claim in payload)


def test_TokenAssinadoComAChaveVigenteEAceito() -> None:
    # Criterio 2 da TASK-AUTH-014 (a requisicao protegida esta nos testes de contrato).
    token_service = CriarServico()
    access_token = token_service.generate_access_token(CriarUsuario(), session_id="session-001")

    payload = token_service.validate_access_token(access_token)

    assert payload is not None
    assert payload["sub"] == "user-001"


def test_TokenAssinadoComChaveNaoPublicadaERecusado() -> None:
    # Criterio 3 da TASK-AUTH-014: outra chave, mesmo com o `kid` da chave vigente.
    token_service = CriarServico()
    outro_servico = CriarServico()
    token_de_outra_chave = outro_servico.generate_access_token(CriarUsuario(), session_id="session-001")

    cabecalho, payload, assinatura = token_de_outra_chave.split(".")
    cabecalho_com_kid_vigente = CodificarSegmento(
        {**DecodificarSegmento(cabecalho), "kid": token_service.signing_keys.kid}
    )
    token_com_kid_trocado = f"{cabecalho_com_kid_vigente}.{payload}.{assinatura}"

    assert token_service.validate_access_token(token_de_outra_chave) is None
    assert token_service.validate_access_token(token_com_kid_trocado) is None


def test_ComDuasChavesPublicadasTokensDeQualquerUmaSaoAceitos() -> None:
    # Criterio 4 da TASK-AUTH-014: a chave anterior vale durante a janela de rotacao.
    chave_anterior = generate_private_key()
    servico_anterior = CriarServico(ChavePrivada=chave_anterior)
    servico_vigente = CriarServico(ChavesPublicasAdicionais=(chave_anterior.public_key(),))

    token_anterior = servico_anterior.generate_access_token(CriarUsuario(), session_id="session-001")
    token_vigente = servico_vigente.generate_access_token(CriarUsuario(), session_id="session-002")

    assert servico_vigente.validate_access_token(token_anterior) is not None
    assert servico_vigente.validate_access_token(token_vigente) is not None
    assert len(servico_vigente.signing_keys.public_kids) == 2
    # Tokens novos sempre saem com a chave vigente.
    assert DecodificarCabecalhoJwt(token_vigente)["kid"] == servico_vigente.signing_keys.kid


@pytest.mark.parametrize("algoritmo", ["none", "HS256", "RS512"])
def test_TokenComOutroAlgoritmoERecusado(algoritmo: str) -> None:
    token_service = CriarServico()
    access_token = token_service.generate_access_token(CriarUsuario(), session_id="session-001")
    cabecalho, payload, _ = access_token.split(".")
    cabecalho_trocado = CodificarSegmento({**DecodificarSegmento(cabecalho), "alg": algoritmo})
    signing_input = f"{cabecalho_trocado}.{payload}"
    # Assinatura HMAC com a chave publica como segredo: o ataque classico de confusao de algoritmo.
    assinatura = base64.urlsafe_b64encode(
        hmac.new(token_service.signing_keys.kid.encode(), signing_input.encode(), hashlib.sha256).digest()
    ).rstrip(b"=").decode()

    assert token_service.validate_access_token(f"{signing_input}.{assinatura}") is None
    assert token_service.validate_access_token(f"{signing_input}.") is None


def test_TokenSemKidOuComKidDesconhecidoERecusado() -> None:
    token_service = CriarServico()
    access_token = token_service.generate_access_token(CriarUsuario(), session_id="session-001")
    cabecalho, payload, assinatura = access_token.split(".")
    cabecalho_original = DecodificarSegmento(cabecalho)

    sem_kid = CodificarSegmento({k: v for k, v in cabecalho_original.items() if k != "kid"})
    kid_desconhecido = CodificarSegmento({**cabecalho_original, "kid": "kid-desconhecido"})

    assert token_service.validate_access_token(f"{sem_kid}.{payload}.{assinatura}") is None
    assert token_service.validate_access_token(f"{kid_desconhecido}.{payload}.{assinatura}") is None


def test_TokenDeOutroEmissorOuPublicoERecusado() -> None:
    chave = generate_private_key()
    servico = CriarServico(ChavePrivada=chave)
    servico_outro_emissor = CriarServico(ChavePrivada=chave, Settings=AuthSettings(jwt_issuer="outro"))
    servico_outro_publico = CriarServico(ChavePrivada=chave, Settings=AuthSettings(jwt_audience="outro"))

    assert servico.validate_access_token(
        servico_outro_emissor.generate_access_token(CriarUsuario(), session_id="session-001")
    ) is None
    assert servico.validate_access_token(
        servico_outro_publico.generate_access_token(CriarUsuario(), session_id="session-001")
    ) is None


def test_PayloadAdulteradoERecusado() -> None:
    token_service = CriarServico()
    access_token = token_service.generate_access_token(CriarUsuario(), session_id="session-001")
    cabecalho, payload, assinatura = access_token.split(".")
    payload_adulterado = CodificarSegmento({**DecodificarSegmento(payload), "roles": ["admin"]})

    assert token_service.validate_access_token(f"{cabecalho}.{payload_adulterado}.{assinatura}") is None


@pytest.mark.parametrize("token", ["", "a.b", "a.b.c.d", "!!!.###.$$$", "e30.e30.e30"])
def test_TokenMalformadoERecusadoSemExcecao(token: str) -> None:
    assert CriarServico().validate_access_token(token) is None


def test_ValidateAccessTokenRejeitaTokenExpirado() -> None:
    usuario = CriarUsuario()
    instante_de_emissao = datetime(2026, 5, 9, 15, 0, tzinfo=UTC)
    token_service = CriarServico()
    access_token = token_service.generate_access_token(
        usuario,
        session_id="session-001",
        issued_at=instante_de_emissao,
    )

    payload = token_service.validate_access_token(
        access_token,
        current_time=instante_de_emissao + timedelta(seconds=901),
    )

    assert payload is None


def test_ValidateAccessTokenRejeitaRefreshToken() -> None:
    usuario = CriarUsuario()
    token_service = CriarServico()
    refresh_token = token_service.generate_refresh_token(usuario, session_id="session-001")

    assert token_service.validate_access_token(refresh_token) is None


def test_ValidateAccessTokenRejeitaUsuarioOuSessaoDivergente() -> None:
    usuario = CriarUsuario()
    token_service = CriarServico()
    access_token = token_service.generate_access_token(usuario, session_id="session-001")

    assert token_service.validate_access_token(access_token, user_id="user-002") is None
    assert token_service.validate_access_token(access_token, session_id="session-002") is None
    assert (
        token_service.validate_access_token(
            access_token,
            user_id=usuario.user_id,
            session_id="session-001",
        )
        is not None
    )


def test_ServicosDoMesmoProcessoSemChaveConfiguradaConcordam() -> None:
    # Sem chave configurada no local e no teste, a chave temporaria e unica por processo.
    emissor = JwtTokenService(settings=AuthSettings())
    verificador = JwtTokenService(settings=AuthSettings())

    access_token = emissor.generate_access_token(CriarUsuario(), session_id="session-001")

    assert verificador.validate_access_token(access_token) is not None
