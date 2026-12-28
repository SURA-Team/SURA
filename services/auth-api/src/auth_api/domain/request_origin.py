"""Endereco IP de origem da requisicao em andamento (TASK-AUTH-021, ADR-008).

Os eventos de seguranca gravam o endereco IP de quem fez a requisicao. Ele e dado
pessoal: fica so no evento de auditoria, que tem acesso restrito, e nunca vai para o log
tecnico. O valor e guardado por requisicao, para que todo ponto que emite evento o
receba sem repassa-lo por parametro.
"""

from __future__ import annotations

from contextvars import ContextVar, Token

_client_ip: ContextVar[str | None] = ContextVar("auth_api_client_ip", default=None)


def set_client_ip(ip_address: str | None) -> Token[str | None]:
    """Guarda o IP da requisicao em andamento; devolve o token para `reset_client_ip`."""

    return _client_ip.set(ip_address or None)


def reset_client_ip(token: Token[str | None]) -> None:
    _client_ip.reset(token)


def current_client_ip() -> str | None:
    """IP da requisicao em andamento, ou None fora de uma requisicao."""

    return _client_ip.get()
