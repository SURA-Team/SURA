"""Cache do conjunto de chaves do token de servico em api/dependencies.py (SPEC-004, T008)."""

from __future__ import annotations

from pathlib import Path

from cryptography.hazmat.primitives import serialization

from auth_api.api import dependencies
from auth_api.application.signing_keys import compute_kid, generate_private_key
from auth_api.settings import AuthSettings


def _GravarChave(caminho: Path) -> str:
    chave = generate_private_key()
    caminho.write_bytes(
        chave.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
    )
    return compute_kid(chave.public_key())


def test_MesmaConfiguracaoReaproveitaOConjunto() -> None:
    settings = AuthSettings(sura_env="test")

    primeiro = dependencies._get_or_create_service_signing_key_set(settings)
    segundo = dependencies._get_or_create_service_signing_key_set(settings)

    assert primeiro is segundo
    assert primeiro.kid not in dependencies._get_or_create_signing_key_set(settings).public_kids


def test_ConfiguracaoNovaRefazOConjunto(tmp_path: Path) -> None:
    kid_a = _GravarChave(tmp_path / "a.pem")
    kid_b = _GravarChave(tmp_path / "b.pem")

    conjunto_a = dependencies._get_or_create_service_signing_key_set(
        AuthSettings(sura_env="test", service_token_private_key_file=str(tmp_path / "a.pem"))
    )
    conjunto_b = dependencies._get_or_create_service_signing_key_set(
        AuthSettings(sura_env="test", service_token_private_key_file=str(tmp_path / "b.pem"))
    )

    assert conjunto_a.kid == kid_a
    assert conjunto_b.kid == kid_b


def test_TrocaDaChaveDoAccessTokenRefazOConjuntoDeServico(tmp_path: Path) -> None:
    # A recusa do kid igual (pesquisa, R2) depende do conjunto do access token, que entra na
    # chave do cache.
    _GravarChave(tmp_path / "servico.pem")
    _GravarChave(tmp_path / "access.pem")
    servico = str(tmp_path / "servico.pem")

    primeiro = dependencies._get_or_create_service_signing_key_set(
        AuthSettings(sura_env="test", service_token_private_key_file=servico)
    )
    segundo = dependencies._get_or_create_service_signing_key_set(
        AuthSettings(
            sura_env="test",
            service_token_private_key_file=servico,
            jwt_private_key_file=str(tmp_path / "access.pem"),
        )
    )

    assert primeiro is not segundo
    assert primeiro.kid == segundo.kid
