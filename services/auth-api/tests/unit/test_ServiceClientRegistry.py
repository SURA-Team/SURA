"""Cadastro dos servicos e conferencia do segredo (SPEC-004, T012; pesquisa, R3)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from auth_api.application.service_client_registry import (
    ServiceAuthenticationResult,
    ServiceClientRegistry,
    ServiceClientRegistryError,
    load_service_client_registry,
)
from auth_api.settings import AuthSettings

SEGREDO_USUARIOS = "segredo-do-usuarios-com-mais-de-32-caracteres"
SEGREDO_NOVO = "segredo-novo-do-usuarios-com-mais-de-32-caracteres"
SEGREDO_ARQUIVOS = "segredo-do-arquivos-com-mais-de-32-caracteres"


def _hash(segredo: str) -> str:
    return hashlib.sha256(segredo.encode("utf-8")).hexdigest()


class FakeSecretReader:
    def __init__(self, Valor: str) -> None:
        self.Valor = Valor
        self.SecretIds: list[str] = []

    def read_secret_string(self, secret_id: str) -> str:
        self.SecretIds.append(secret_id)
        return self.Valor

    def read_previous_secret_string(self, secret_id: str) -> str | None:
        return None


@pytest.fixture
def cadastro() -> ServiceClientRegistry:
    return ServiceClientRegistry(
        {
            "usuarios": [_hash(SEGREDO_USUARIOS)],
            "arquivos": [_hash(SEGREDO_ARQUIVOS)],
        }
    )


def test_SegredoCertoEAceito(cadastro: ServiceClientRegistry) -> None:
    assert cadastro.authenticate("usuarios", SEGREDO_USUARIOS) is ServiceAuthenticationResult.ACCEPTED


def test_SegredoErradoERecusado(cadastro: ServiceClientRegistry) -> None:
    assert (
        cadastro.authenticate("usuarios", SEGREDO_ARQUIVOS)
        is ServiceAuthenticationResult.INVALID_SECRET
    )


def test_ServicoNaoCadastradoERecusado(cadastro: ServiceClientRegistry) -> None:
    assert (
        cadastro.authenticate("servico-desconhecido", SEGREDO_USUARIOS)
        is ServiceAuthenticationResult.UNKNOWN_SERVICE
    )
    # `sura` e o `aud` do access token, nunca um servico cadastrado.
    assert cadastro.authenticate("sura", SEGREDO_USUARIOS) is ServiceAuthenticationResult.UNKNOWN_SERVICE


def test_ServicoCadastradoSemHashESempreRecusado(cadastro: ServiceClientRegistry) -> None:
    # `estrutura-organizacional` esta em REGISTERED_SERVICES, mas nao tem hash.
    assert (
        cadastro.authenticate("estrutura-organizacional", SEGREDO_USUARIOS)
        is ServiceAuthenticationResult.INVALID_SECRET
    )
    assert ServiceClientRegistry({}).authenticate("usuarios", SEGREDO_USUARIOS) is (
        ServiceAuthenticationResult.INVALID_SECRET
    )


def test_DoisHashesDuranteATrocaAceitamOsDoisSegredos() -> None:
    cadastro = ServiceClientRegistry({"usuarios": [_hash(SEGREDO_USUARIOS), _hash(SEGREDO_NOVO)]})

    assert cadastro.authenticate("usuarios", SEGREDO_USUARIOS) is ServiceAuthenticationResult.ACCEPTED
    assert cadastro.authenticate("usuarios", SEGREDO_NOVO) is ServiceAuthenticationResult.ACCEPTED


def test_ServicoNaoCadastradoEConferidoContraOHashFixo(
    cadastro: ServiceClientRegistry, monkeypatch: pytest.MonkeyPatch
) -> None:
    # O tempo nao revela se o servico existe: ha sempre uma comparacao (pesquisa, R3).
    from auth_api.application import service_client_registry as modulo

    comparacoes: list[tuple[str, str]] = []
    original = modulo.hmac.compare_digest

    def espiao(a: str, b: str) -> bool:
        comparacoes.append((a, b))
        return original(a, b)

    monkeypatch.setattr(modulo.hmac, "compare_digest", espiao)

    cadastro.authenticate("servico-desconhecido", SEGREDO_USUARIOS)
    cadastro.authenticate("estrutura-organizacional", SEGREDO_USUARIOS)

    assert len(comparacoes) == 2
    assert all(b == modulo.UNKNOWN_SERVICE_SECRET_HASH for _, b in comparacoes)


def test_ConfereContraTodosOsHashesSemPararNoPrimeiro(monkeypatch: pytest.MonkeyPatch) -> None:
    from auth_api.application import service_client_registry as modulo

    comparacoes: list[str] = []
    original = modulo.hmac.compare_digest

    def espiao(a: str, b: str) -> bool:
        comparacoes.append(b)
        return original(a, b)

    monkeypatch.setattr(modulo.hmac, "compare_digest", espiao)
    cadastro = ServiceClientRegistry({"usuarios": [_hash(SEGREDO_USUARIOS), _hash(SEGREDO_NOVO)]})

    cadastro.authenticate("usuarios", SEGREDO_USUARIOS)

    assert comparacoes == [_hash(SEGREDO_USUARIOS), _hash(SEGREDO_NOVO)]


@pytest.mark.parametrize(
    "hashes",
    [
        {"servico-desconhecido": [_hash(SEGREDO_USUARIOS)]},
        {"sura": [_hash(SEGREDO_USUARIOS)]},
        {"usuarios": [_hash("a"), _hash("b"), _hash("c")]},
        {"usuarios": ["nao-e-hash"]},
        {"usuarios": [_hash(SEGREDO_USUARIOS).upper()]},
        {"usuarios": _hash(SEGREDO_USUARIOS)},
        {"usuarios": [_hash(SEGREDO_USUARIOS), _hash(SEGREDO_USUARIOS)]},
    ],
)
def test_CadastroInvalidoERecusadoNaCarga(hashes: object) -> None:
    with pytest.raises(ServiceClientRegistryError) as erro:
        ServiceClientRegistry(hashes)  # type: ignore[arg-type]

    # A mensagem cita o servico, nunca o hash.
    assert _hash(SEGREDO_USUARIOS) not in str(erro.value)
    assert erro.value.__cause__ is None


def test_LeOJsonDoArquivo(tmp_path: Path) -> None:
    arquivo = tmp_path / "hashes.json"
    arquivo.write_text(json.dumps({"usuarios": [_hash(SEGREDO_USUARIOS)]}), encoding="utf-8")

    cadastro = load_service_client_registry(
        AuthSettings(sura_env="development", service_client_secret_hashes_file=str(arquivo))
    )

    assert cadastro.authenticate("usuarios", SEGREDO_USUARIOS) is ServiceAuthenticationResult.ACCEPTED


def test_LeOJsonDoSecretsManagerComPrioridadeSobreOArquivo(tmp_path: Path) -> None:
    arquivo = tmp_path / "hashes.json"
    arquivo.write_text(json.dumps({"arquivos": [_hash(SEGREDO_ARQUIVOS)]}), encoding="utf-8")
    leitor = FakeSecretReader(json.dumps({"usuarios": [_hash(SEGREDO_USUARIOS)]}))

    cadastro = load_service_client_registry(
        AuthSettings(
            sura_env="development",
            service_client_secret_hashes_secret_id="sura/auth/service-clients",
            service_client_secret_hashes_file=str(arquivo),
        ),
        secret_reader=leitor,
    )

    assert leitor.SecretIds == ["sura/auth/service-clients"]
    assert cadastro.authenticate("usuarios", SEGREDO_USUARIOS) is ServiceAuthenticationResult.ACCEPTED
    assert (
        cadastro.authenticate("arquivos", SEGREDO_ARQUIVOS)
        is ServiceAuthenticationResult.INVALID_SECRET
    )


def test_SecretIdSemLeitorFalha() -> None:
    with pytest.raises(ServiceClientRegistryError, match="SERVICE_CLIENT_SECRET_HASHES_SECRET_ID"):
        load_service_client_registry(
            AuthSettings(service_client_secret_hashes_secret_id="sura/auth/service-clients")
        )


def test_SemConfiguracaoNenhumServicoObtemToken() -> None:
    cadastro = load_service_client_registry(AuthSettings(sura_env="test"))

    assert cadastro.authenticate("usuarios", SEGREDO_USUARIOS) is ServiceAuthenticationResult.INVALID_SECRET


@pytest.mark.parametrize("conteudo", ["nao e json", "[]", '{"usuarios": "x"}', "null"])
def test_JsonInvalidoERecusadoSemEcoarOConteudo(tmp_path: Path, conteudo: str) -> None:
    arquivo = tmp_path / "hashes.json"
    arquivo.write_text(conteudo, encoding="utf-8")

    with pytest.raises(ServiceClientRegistryError) as erro:
        load_service_client_registry(
            AuthSettings(sura_env="development", service_client_secret_hashes_file=str(arquivo))
        )

    assert conteudo not in str(erro.value) or conteudo in {"null", "[]"}
    assert erro.value.__cause__ is None


def test_ArquivoAusenteCitaSoAConfiguracao(tmp_path: Path) -> None:
    caminho = tmp_path / "nao-existe.json"

    with pytest.raises(ServiceClientRegistryError, match="SERVICE_CLIENT_SECRET_HASHES_FILE") as erro:
        load_service_client_registry(
            AuthSettings(sura_env="development", service_client_secret_hashes_file=str(caminho))
        )

    assert str(caminho) not in str(erro.value)


def test_ReprNaoExpoeOsHashes(cadastro: ServiceClientRegistry) -> None:
    texto = repr(cadastro)

    assert _hash(SEGREDO_USUARIOS) not in texto
    assert "usuarios" in texto
