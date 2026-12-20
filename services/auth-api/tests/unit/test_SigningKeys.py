"""Chaves de assinatura do access token (ADR-005, ADR-022, TASK-AUTH-014)."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec, rsa

from auth_api.application.signing_keys import (
    SigningKeyError,
    SigningKeySet,
    compute_kid,
    generate_private_key,
    load_private_key_pem,
    load_service_signing_key_set,
    load_signing_key_set,
)
from auth_api.infrastructure.clients.aws_secrets_manager_reader import (
    AwsSecretsManagerReader,
)
from auth_api.settings import AuthSettings


def PemPrivado(Chave: Any) -> bytes:
    return Chave.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )


def PemPublico(Chave: Any) -> bytes:
    return Chave.public_key().public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    )


class FakeSecretReader:
    def __init__(self, Valor: str, Anterior: str | None = None) -> None:
        self.Valor = Valor
        self.Anterior = Anterior
        self.SecretIds: list[str] = []

    def read_secret_string(self, secret_id: str) -> str:
        self.SecretIds.append(secret_id)
        return self.Valor

    def read_previous_secret_string(self, secret_id: str) -> str | None:
        return self.Anterior


class ErroDoBoto(Exception):
    """Imita o `ClientError` do botocore, que traz o codigo em `response["Error"]["Code"]`."""

    def __init__(self, Codigo: str) -> None:
        super().__init__(f"detalhe-interno-da-aws {Codigo}")
        self.response = {"Error": {"Code": Codigo}}


class FakeSecretsManagerClient:
    def __init__(self, Resposta: Any = None, Erro: Exception | None = None) -> None:
        self.Resposta = Resposta
        self.Erro = Erro
        self.Chamadas: list[dict[str, str]] = []

    def get_secret_value(self, SecretId: str, **kwargs: str) -> Any:
        self.Chamadas.append({"SecretId": SecretId, **kwargs})

        if self.Erro is not None:
            raise self.Erro

        return self.Resposta


@pytest.fixture(scope="module")
def chave() -> rsa.RSAPrivateKey:
    return generate_private_key()


def test_KidEOThumbprintRfc7638EEstavel(chave: rsa.RSAPrivateKey) -> None:
    kid = compute_kid(chave.public_key())

    assert kid == compute_kid(chave.public_key())
    assert kid == SigningKeySet(chave).kid
    # SHA-256 em base64url sem padding: 43 caracteres.
    assert len(kid) == 43
    assert "=" not in kid


def test_JwksTrazSoDadosPublicos(chave: rsa.RSAPrivateKey) -> None:
    anterior = generate_private_key()
    jwks = SigningKeySet(chave, (anterior.public_key(),)).to_jwks()

    assert [jwk["kid"] for jwk in jwks["keys"]] == [
        compute_kid(chave.public_key()),
        compute_kid(anterior.public_key()),
    ]
    for jwk in jwks["keys"]:
        assert set(jwk) == {"kty", "use", "alg", "kid", "n", "e"}
        assert jwk["kty"] == "RSA"
        assert jwk["alg"] == "RS256"
        assert jwk["use"] == "sig"


def test_ReprNaoExpoeAChavePrivada(chave: rsa.RSAPrivateKey) -> None:
    # Criterio 6 da TASK-AUTH-014: a chave privada nao aparece em log.
    texto = repr(SigningKeySet(chave))
    numeros = chave.private_numbers()

    assert "PRIVATE" not in texto
    assert str(numeros.d) not in texto
    assert str(numeros.p) not in texto


def test_ChaveMenorQue2048BitsERecusada() -> None:
    chave_fraca = rsa.generate_private_key(public_exponent=65537, key_size=1024)

    with pytest.raises(SigningKeyError, match="2048"):
        SigningKeySet(chave_fraca)

    with pytest.raises(SigningKeyError, match="2048"):
        load_private_key_pem(PemPrivado(chave_fraca))

    with pytest.raises(SigningKeyError, match="2048"):
        SigningKeySet(generate_private_key(), (chave_fraca.public_key(),))


def test_ChaveQueNaoERsaERecusada() -> None:
    chave_ec = ec.generate_private_key(ec.SECP256R1())

    with pytest.raises(SigningKeyError, match="RSA"):
        load_private_key_pem(PemPrivado(chave_ec))


def test_PemInvalidoERecusadoSemEcoarOConteudo() -> None:
    conteudo = b"-----BEGIN PRIVATE KEY-----\nconteudo-secreto-qualquer\n-----END PRIVATE KEY-----\n"

    with pytest.raises(SigningKeyError) as erro:
        load_private_key_pem(conteudo)

    assert "conteudo-secreto-qualquer" not in str(erro.value)
    assert erro.value.__cause__ is None


def test_CarregaChavePrivadaEChavesAdicionaisDeArquivo(chave: rsa.RSAPrivateKey, tmp_path: Path) -> None:
    # Ambiente local: segredo em arquivo nao versionado (ADR-022).
    anterior = generate_private_key()
    arquivo_privado = tmp_path / "privada.pem"
    arquivo_anterior = tmp_path / "anterior.pem"
    arquivo_privado.write_bytes(PemPrivado(chave))
    arquivo_anterior.write_bytes(PemPublico(anterior))

    conjunto = load_signing_key_set(
        AuthSettings(
            jwt_private_key_file=str(arquivo_privado),
            jwt_additional_public_key_files=(str(arquivo_anterior),),
        )
    )

    assert conjunto.kid == compute_kid(chave.public_key())
    assert conjunto.public_kids == (compute_kid(chave.public_key()), compute_kid(anterior.public_key()))


def test_ArquivoAusenteGeraErroQueCitaSoAConfiguracao(tmp_path: Path) -> None:
    caminho = tmp_path / "nao-existe.pem"

    with pytest.raises(SigningKeyError, match="JWT_PRIVATE_KEY_FILE") as erro:
        load_signing_key_set(AuthSettings(jwt_private_key_file=str(caminho)))

    assert str(caminho) not in str(erro.value)


def test_SecretsManagerTemPrioridadeSobreOArquivo(chave: rsa.RSAPrivateKey, tmp_path: Path) -> None:
    arquivo = tmp_path / "privada.pem"
    arquivo.write_bytes(PemPrivado(generate_private_key()))
    leitor = FakeSecretReader(PemPrivado(chave).decode("utf-8"))

    conjunto = load_signing_key_set(
        AuthSettings(jwt_private_key_secret_id="sura/auth/jwt", jwt_private_key_file=str(arquivo)),
        secret_reader=leitor,
    )

    assert conjunto.kid == compute_kid(chave.public_key())
    assert leitor.SecretIds == ["sura/auth/jwt"]


def test_SecretIdSemLeitorFalha() -> None:
    with pytest.raises(SigningKeyError, match="Secrets Manager"):
        load_signing_key_set(AuthSettings(jwt_private_key_secret_id="sura/auth/jwt"))


def test_ProducaoSemChaveConfiguradaNaoUsaChaveTemporaria() -> None:
    with pytest.raises(SigningKeyError, match="JWT_PRIVATE_KEY_SECRET_ID"):
        load_signing_key_set(AuthSettings(sura_env="production"))


@pytest.mark.parametrize("ambiente", ["local", "test"])
def test_LocalETestSemChaveUsamAChaveTemporariaDoProcesso(ambiente: str) -> None:
    primeiro = load_signing_key_set(AuthSettings(sura_env=ambiente))
    segundo = load_signing_key_set(AuthSettings(sura_env=ambiente))

    assert primeiro.kid == segundo.kid


def test_DevelopmentSemChaveConfiguradaNaoUsaChaveTemporaria() -> None:
    # Decisao de Henrique Gravi de 2026-11-10: a chave temporaria so vale em local e test.
    with pytest.raises(SigningKeyError, match="JWT_PRIVATE_KEY_FILE"):
        load_signing_key_set(AuthSettings(sura_env="development"))


def test_DevelopmentComArquivoUsaAChaveDoArquivo(chave: rsa.RSAPrivateKey, tmp_path: Path) -> None:
    arquivo = tmp_path / "privada.pem"
    arquivo.write_bytes(PemPrivado(chave))

    conjunto = load_signing_key_set(
        AuthSettings(sura_env="development", jwt_private_key_file=str(arquivo))
    )

    assert conjunto.kid == compute_kid(chave.public_key())


def test_VersaoAnteriorDoSegredoContinuaAceitaNaVerificacao(chave: rsa.RSAPrivateKey) -> None:
    anterior = generate_private_key()
    leitor = FakeSecretReader(
        PemPrivado(chave).decode("utf-8"),
        Anterior=PemPrivado(anterior).decode("utf-8"),
    )

    conjunto = load_signing_key_set(
        AuthSettings(sura_env="production", jwt_private_key_secret_id="sura/auth/jwt"),
        secret_reader=leitor,
    )

    assert conjunto.kid == compute_kid(chave.public_key())
    assert set(conjunto.public_kids) == {
        compute_kid(chave.public_key()),
        compute_kid(anterior.public_key()),
    }
    assert len(conjunto.to_jwks()["keys"]) == 2
    assert all("d" not in jwk for jwk in conjunto.to_jwks()["keys"])


def test_SemVersaoAnteriorSoAChaveVigenteEAceita(chave: rsa.RSAPrivateKey) -> None:
    leitor = FakeSecretReader(PemPrivado(chave).decode("utf-8"))

    conjunto = load_signing_key_set(
        AuthSettings(sura_env="production", jwt_private_key_secret_id="sura/auth/jwt"),
        secret_reader=leitor,
    )

    assert conjunto.public_kids == (compute_kid(chave.public_key()),)


def test_LeitorPedeAVersaoAWSPREVIOUS(chave: rsa.RSAPrivateKey) -> None:
    pem = PemPrivado(chave).decode("utf-8")
    cliente = FakeSecretsManagerClient(Resposta={"SecretString": pem})
    leitor = AwsSecretsManagerReader(client=cliente)

    assert leitor.read_previous_secret_string("sura/auth/jwt") == pem
    assert cliente.Chamadas == [{"SecretId": "sura/auth/jwt", "VersionStage": "AWSPREVIOUS"}]


def test_SemVersaoAnteriorOLeitorDevolveNone() -> None:
    cliente = FakeSecretsManagerClient(Erro=ErroDoBoto("ResourceNotFoundException"))
    leitor = AwsSecretsManagerReader(client=cliente)

    assert leitor.read_previous_secret_string("sura/auth/jwt") is None


def test_FalhaAoLerAVersaoAnteriorNaoVazaDetalhe(caplog: pytest.LogCaptureFixture) -> None:
    leitor = AwsSecretsManagerReader(
        client=FakeSecretsManagerClient(Erro=ErroDoBoto("AccessDeniedException"))
    )

    with caplog.at_level(logging.ERROR), pytest.raises(SigningKeyError) as erro:
        leitor.read_previous_secret_string("sura/auth/jwt")

    assert "detalhe-interno-da-aws" not in str(erro.value)
    assert erro.value.__cause__ is None
    assert "detalhe-interno-da-aws" not in caplog.text


def test_LeitorDoSecretsManagerDevolveOSecretString(chave: rsa.RSAPrivateKey) -> None:
    pem = PemPrivado(chave).decode("utf-8")
    leitor = AwsSecretsManagerReader(client=FakeSecretsManagerClient(Resposta={"SecretString": pem}))

    assert leitor.read_secret_string("sura/auth/jwt") == pem


@pytest.mark.parametrize("resposta", [{}, {"SecretString": "  "}, {"SecretBinary": b"x"}, None])
def test_LeitorDoSecretsManagerRecusaSegredoSemTexto(resposta: Any) -> None:
    leitor = AwsSecretsManagerReader(client=FakeSecretsManagerClient(Resposta=resposta))

    with pytest.raises(SigningKeyError, match="SecretString"):
        leitor.read_secret_string("sura/auth/jwt")


def test_FalhaNoSecretsManagerNaoVazaDetalheNaMensagem(caplog: pytest.LogCaptureFixture) -> None:
    erro_original = RuntimeError("detalhe-interno-da-aws")
    leitor = AwsSecretsManagerReader(client=FakeSecretsManagerClient(Erro=erro_original))

    with caplog.at_level(logging.ERROR), pytest.raises(SigningKeyError) as erro:
        leitor.read_secret_string("sura/auth/jwt")

    assert "detalhe-interno-da-aws" not in str(erro.value)
    assert erro.value.__cause__ is None
    assert "detalhe-interno-da-aws" not in caplog.text
    assert any(getattr(r, "error_type", None) == "RuntimeError" for r in caplog.records)


# --- Token de servico (SPEC-004, ADR-031; data-model.md, `Par de chaves de servico`) ---


def _ChavesDoAccessToken() -> SigningKeySet:
    return SigningKeySet(generate_private_key())


def test_ServicoCarregaChavePrivadaEChavesAdicionaisDeArquivo(
    chave: rsa.RSAPrivateKey, tmp_path: Path
) -> None:
    anterior = generate_private_key()
    arquivo_privado = tmp_path / "servico.pem"
    arquivo_anterior = tmp_path / "servico-anterior.pem"
    arquivo_privado.write_bytes(PemPrivado(chave))
    arquivo_anterior.write_bytes(PemPublico(anterior))

    conjunto = load_service_signing_key_set(
        AuthSettings(
            sura_env="development",
            service_token_private_key_file=str(arquivo_privado),
            service_token_additional_public_key_files=(str(arquivo_anterior),),
        ),
        access_token_keys=_ChavesDoAccessToken(),
    )

    assert conjunto.kid == compute_kid(chave.public_key())
    assert conjunto.public_kids == (compute_kid(chave.public_key()), compute_kid(anterior.public_key()))


def test_ServicoNaoUsaAConfiguracaoDoAccessToken(chave: rsa.RSAPrivateKey, tmp_path: Path) -> None:
    # So JWT_PRIVATE_KEY_FILE configurado: o token de servico nao herda a chave do access token.
    arquivo = tmp_path / "access.pem"
    arquivo.write_bytes(PemPrivado(chave))

    with pytest.raises(SigningKeyError, match="SERVICE_TOKEN_PRIVATE_KEY_FILE"):
        load_service_signing_key_set(
            AuthSettings(sura_env="development", jwt_private_key_file=str(arquivo)),
            access_token_keys=_ChavesDoAccessToken(),
        )


def test_ServicoSecretsManagerTemPrioridadeEUsaAWSPREVIOUS(chave: rsa.RSAPrivateKey, tmp_path: Path) -> None:
    anterior = generate_private_key()
    arquivo = tmp_path / "servico.pem"
    arquivo.write_bytes(PemPrivado(generate_private_key()))
    leitor = FakeSecretReader(
        PemPrivado(chave).decode("utf-8"),
        Anterior=PemPrivado(anterior).decode("utf-8"),
    )

    conjunto = load_service_signing_key_set(
        AuthSettings(
            sura_env="development",
            service_token_private_key_secret_id="sura/auth/service-token",
            service_token_private_key_file=str(arquivo),
        ),
        access_token_keys=_ChavesDoAccessToken(),
        secret_reader=leitor,
    )

    assert leitor.SecretIds == ["sura/auth/service-token"]
    assert conjunto.kid == compute_kid(chave.public_key())
    assert set(conjunto.public_kids) == {
        compute_kid(chave.public_key()),
        compute_kid(anterior.public_key()),
    }


def test_ServicoSecretIdSemLeitorFalhaCitandoOTokenDeServico() -> None:
    with pytest.raises(SigningKeyError, match="SERVICE_TOKEN_PRIVATE_KEY_SECRET_ID"):
        load_service_signing_key_set(
            AuthSettings(service_token_private_key_secret_id="sura/auth/service-token"),
            access_token_keys=_ChavesDoAccessToken(),
        )


def test_ServicoProducaoSemChaveFalha() -> None:
    with pytest.raises(SigningKeyError, match="SERVICE_TOKEN_PRIVATE_KEY_SECRET_ID"):
        load_service_signing_key_set(
            AuthSettings(sura_env="production"),
            access_token_keys=_ChavesDoAccessToken(),
        )


def test_ServicoDevelopmentSemChaveNaoUsaChaveTemporaria() -> None:
    with pytest.raises(SigningKeyError, match="SERVICE_TOKEN_PRIVATE_KEY_FILE") as erro:
        load_service_signing_key_set(
            AuthSettings(sura_env="development"),
            access_token_keys=_ChavesDoAccessToken(),
        )

    assert "token de servico" in str(erro.value)


@pytest.mark.parametrize("ambiente", ["local", "test"])
def test_ServicoLocalETestUsamChaveTemporariaPropriaDoProcesso(ambiente: str) -> None:
    access = load_signing_key_set(AuthSettings(sura_env=ambiente))
    primeiro = load_service_signing_key_set(AuthSettings(sura_env=ambiente), access_token_keys=access)
    segundo = load_service_signing_key_set(AuthSettings(sura_env=ambiente), access_token_keys=access)

    # Estavel no processo e diferente da chave temporaria do access token (FR-004).
    assert primeiro.kid == segundo.kid
    assert primeiro.kid != access.kid


def test_ServicoComAMesmaChaveDoAccessTokenERecusado(chave: rsa.RSAPrivateKey, tmp_path: Path) -> None:
    arquivo = tmp_path / "mesma.pem"
    arquivo.write_bytes(PemPrivado(chave))

    with pytest.raises(SigningKeyError, match="kid") as erro:
        load_service_signing_key_set(
            AuthSettings(sura_env="development", service_token_private_key_file=str(arquivo)),
            access_token_keys=SigningKeySet(chave),
        )

    assert str(arquivo) not in str(erro.value)


def test_ServicoComKidIgualAUmaChaveAdicionalDoAccessTokenERecusado(
    chave: rsa.RSAPrivateKey, tmp_path: Path
) -> None:
    arquivo = tmp_path / "servico.pem"
    arquivo.write_bytes(PemPrivado(chave))
    access = SigningKeySet(generate_private_key(), (chave.public_key(),))

    with pytest.raises(SigningKeyError, match="kid"):
        load_service_signing_key_set(
            AuthSettings(sura_env="development", service_token_private_key_file=str(arquivo)),
            access_token_keys=access,
        )


def test_ServicoArquivoAusenteCitaSoAConfiguracao(tmp_path: Path) -> None:
    caminho = tmp_path / "nao-existe.pem"

    with pytest.raises(SigningKeyError, match="SERVICE_TOKEN_PRIVATE_KEY_FILE") as erro:
        load_service_signing_key_set(
            AuthSettings(sura_env="development", service_token_private_key_file=str(caminho)),
            access_token_keys=_ChavesDoAccessToken(),
        )

    assert str(caminho) not in str(erro.value)


def test_ServicoChaveAdicionalAusenteCitaSoAConfiguracao(chave: rsa.RSAPrivateKey, tmp_path: Path) -> None:
    arquivo = tmp_path / "servico.pem"
    arquivo.write_bytes(PemPrivado(chave))
    caminho = tmp_path / "nao-existe.pem"

    with pytest.raises(SigningKeyError, match="SERVICE_TOKEN_ADDITIONAL_PUBLIC_KEY_FILES") as erro:
        load_service_signing_key_set(
            AuthSettings(
                sura_env="development",
                service_token_private_key_file=str(arquivo),
                service_token_additional_public_key_files=(str(caminho),),
            ),
            access_token_keys=_ChavesDoAccessToken(),
        )

    assert str(caminho) not in str(erro.value)


def test_ServicoPemInvalidoNaoEcoaOConteudoECitaOTokenDeServico(tmp_path: Path) -> None:
    arquivo = tmp_path / "servico.pem"
    arquivo.write_bytes(b"-----BEGIN PRIVATE KEY-----\nconteudo-secreto\n-----END PRIVATE KEY-----\n")

    with pytest.raises(SigningKeyError) as erro:
        load_service_signing_key_set(
            AuthSettings(sura_env="development", service_token_private_key_file=str(arquivo)),
            access_token_keys=_ChavesDoAccessToken(),
        )

    assert "conteudo-secreto" not in str(erro.value)
    assert "token de servico" in str(erro.value)
    assert "access token" not in str(erro.value)
    assert erro.value.__cause__ is None


def test_ServicoChaveFracaERecusadaCitandoOTokenDeServico(tmp_path: Path) -> None:
    arquivo = tmp_path / "fraca.pem"
    arquivo.write_bytes(PemPrivado(rsa.generate_private_key(public_exponent=65537, key_size=1024)))

    with pytest.raises(SigningKeyError, match="2048") as erro:
        load_service_signing_key_set(
            AuthSettings(sura_env="development", service_token_private_key_file=str(arquivo)),
            access_token_keys=_ChavesDoAccessToken(),
        )

    assert "token de servico" in str(erro.value)


def test_ServicoMensagensDeErroNaoTrazemMaterialDaChave(
    chave: rsa.RSAPrivateKey, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    arquivo = tmp_path / "mesma.pem"
    pem = PemPrivado(chave)
    arquivo.write_bytes(pem)
    numeros = chave.private_numbers()

    with caplog.at_level(logging.DEBUG), pytest.raises(SigningKeyError) as erro:
        load_service_signing_key_set(
            AuthSettings(sura_env="development", service_token_private_key_file=str(arquivo)),
            access_token_keys=SigningKeySet(chave),
        )

    for texto in (str(erro.value), caplog.text):
        assert "BEGIN PRIVATE KEY" not in texto
        assert str(numeros.d) not in texto
        assert pem.decode("ascii").splitlines()[1] not in texto
