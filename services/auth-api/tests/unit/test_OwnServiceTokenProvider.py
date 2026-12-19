"""Token de servico da propria Auth API para o Servico de Usuarios (DEC-118 q1; TASK-USER-034).

O provedor guarda o token ate pouco antes de vencer, como o `ServiceTokenProvider` do
sura-common que os outros servicos usam, mas assina com a chave da propria Auth API em vez
de pedir o token por client credentials.
"""

from __future__ import annotations

import pytest
from sura_common.service_auth import ServiceTokenUnavailableError

from auth_api.application.service_token_service import IssuedServiceToken
from auth_api.infrastructure.clients.own_service_token import OwnServiceTokenProvider


class Assinador:
    def __init__(self, expires_in: int = 900, falha: Exception | None = None) -> None:
        self.chamadas: list[tuple[str, str | None]] = []
        self.expires_in = expires_in
        self.falha = falha

    def issue_own(self, audience: str, *, correlation_id: str | None = None) -> IssuedServiceToken:
        if self.falha is not None:
            raise self.falha
        self.chamadas.append((audience, correlation_id))
        return IssuedServiceToken(
            token=f"token-{len(self.chamadas)}-{audience}", expires_in=self.expires_in
        )


class Relogio:
    def __init__(self) -> None:
        self.agora = 1000.0

    def __call__(self) -> float:
        return self.agora


def test_GuardaOTokenAtePertoDeVencer() -> None:
    assinador, relogio = Assinador(), Relogio()
    provedor = OwnServiceTokenProvider(assinador, clock=relogio, refresh_margin_seconds=60)

    assert provedor.token_for("usuarios", "corr-1") == "token-1-usuarios"
    relogio.agora += 839
    assert provedor.token_for("usuarios") == "token-1-usuarios"
    relogio.agora += 1  # 840 s: 900 de validade menos 60 de margem
    assert provedor.token_for("usuarios") == "token-2-usuarios"
    assert assinador.chamadas == [("usuarios", "corr-1"), ("usuarios", None)]


def test_InvalidarFazAssinarDeNovo() -> None:
    assinador = Assinador()
    provedor = OwnServiceTokenProvider(assinador, clock=Relogio())

    provedor.token_for("usuarios")
    provedor.invalidate("usuarios")

    assert provedor.token_for("usuarios") == "token-2-usuarios"


def test_CadaDestinoTemOProprioToken() -> None:
    provedor = OwnServiceTokenProvider(Assinador(), clock=Relogio())

    assert provedor.token_for("usuarios") == "token-1-usuarios"
    assert provedor.token_for("estrutura-organizacional") == "token-2-estrutura-organizacional"
    assert provedor.token_for("usuarios") == "token-1-usuarios"


def test_FalhaNaAssinaturaViraTokenIndisponivel() -> None:
    provedor = OwnServiceTokenProvider(Assinador(falha=RuntimeError("chave fora")), clock=Relogio())

    with pytest.raises(ServiceTokenUnavailableError) as erro:
        provedor.token_for("usuarios")

    assert erro.value.error_type == "RuntimeError"
    assert "chave fora" not in str(erro.value)
