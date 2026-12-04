"""Porta do bloqueio do login por tentativas invalidas (SPEC-003, ADR-041, R1 e R2).

`fp` e a impressao digital do e-mail normalizado (`email_fingerprint`). O estado existe
para qualquer e-mail, cadastrado ou nao, para que a resposta seja a mesma nos dois casos
(FR-004). Toda falha do backend vira `LoginLockoutUnavailableError`, e o login e recusado
com 503 (fail closed, FR-006).
"""

from __future__ import annotations

from typing import Protocol

from auth_api.domain.login_lockout import LoginFailureResult, LoginReservation


class LoginLockoutUnavailableError(RuntimeError):
    """O armazenamento do bloqueio nao respondeu; o login e recusado (fail closed)."""


class LoginLockout(Protocol):
    def reserve(self, fp: str) -> LoginReservation:
        """Reserva a tentativa antes da credencial e devolve a marca de desbloqueio vencida."""

    def register_failure(self, fp: str, user_id: str | None) -> LoginFailureResult:
        """Falha de credencial da tentativa reservada; na quinta, grava o bloqueio."""

    def register_success(self, fp: str) -> None:
        """Login bem-sucedido: zera a contagem (FR-005)."""

    def release(self, fp: str) -> None:
        """Devolve a reserva de uma tentativa que nao recusou a credencial (R2, R3)."""

    def clear(self, fp: str) -> bool:
        """Redefinicao concluida: apaga bloqueio, contagem e marca; diz se havia bloqueio."""

    def claim_notice(self, fp: str) -> bool:
        """Toma a trava do e-mail de aviso; `True` so se ninguem a tomou na ultima hora."""
