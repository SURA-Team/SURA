"""Ports do perfil proprio e do autocadastro (TASK-USER-021, FEAT-USER-013)."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import Protocol

from users_api.domain.registration import PersonalData, Registration


class SelfProfileRepository(Protocol):
    def start_registration(self, user_id: str) -> bool:
        """Passa o usuario de `invited` a `registration_pending` (ADR-026).

        Devolve True so quando a situacao mudou; em outra situacao, nada muda.
        """
        ...

    def personal_data(self, user_id: str) -> PersonalData | None:
        """CPF, telefone, endereco e foto do usuario; None se ele nao existe."""
        ...

    def complete(
        self,
        user_id: str,
        registration: Registration,
        now: datetime,
        before_commit: Callable[[], None],
    ) -> None:
        """Grava o autocadastro e passa o usuario a `active`, numa so transacao.

        Lanca UserNotFoundError, UserInvalidStateError fora de `registration_pending` e
        CpfAlreadyInUseError. `before_commit` roda antes da confirmacao; se lancar, nada
        muda.
        """
        ...


class ProfilePhotoLinks(Protocol):
    def link(self, file_id: str, user_id: str) -> None:
        """Registra que o perfil usa o arquivo (`linkFile` com `userProfile`, idempotente).

        Lanca InvalidFieldError(`photoFileId`) quando o arquivo nao existe ou o
        identificador e recusado, e ProfilePhotoUnavailableError quando o servico nao
        responde.
        """
        ...
