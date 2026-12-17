"""Ports do perfil proprio e do autocadastro (TASK-USER-021, FEAT-USER-013)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime
from typing import Protocol

from users_api.domain.registration import PersonalData, ProfileUpdate, Registration


@dataclass(frozen=True, slots=True)
class ProfilePrevious:
    """Valores anteriores usados na auditoria de `updateMyProfile`, sem CPF nem endereco."""

    phone: str | None
    birth_date: date | None
    photo_file_id: str | None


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

        Lanca UserNotFoundError e UserInvalidStateError fora de `registration_pending`.
        Depois, o limite de recusas por CPF em uso (ADR-057): com a janela bloqueada,
        CpfAttemptsExceededError, sem consultar o CPF. CPF em outro usuario conta a
        recusa na mesma transacao que trava o usuario, que confirma so o contador; na
        corrida da confirmacao, conta numa transacao propria. Nos dois casos lanca
        CpfAlreadyInUseError com as recusas na janela; se a recusa nao puder ser contada,
        CpfRefusalsUnavailableError (*fail closed*). `before_commit` roda antes
        da confirmacao; se lancar, nada muda.
        """
        ...

    def update_profile(
        self,
        user_id: str,
        update: ProfileUpdate,
        before_commit: Callable[[], None] | None = None,
    ) -> ProfilePrevious:
        """Aplica so os campos enviados em `updateMyProfile` e devolve os valores anteriores.

        Lanca AccessTokenRejectedError se o usuario nao existe e UserInvalidStateError fora
        de `active`, sem alterar nada. `before_commit`, quando informado, roda antes da
        confirmacao; se lancar, nada muda.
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


# Valores de `ProfilePhotoStatus` no contrato de Usuarios (SPEC-017, data-model, secao 2).
PHOTO_APPROVED = "approved"
PHOTO_VERIFYING = "verifying"
PHOTO_REJECTED = "rejected"


class ProfilePhotoStatuses(Protocol):
    def status(self, file_id: str) -> str | None:
        """Situacao da verificacao da foto (`approved`, `verifying` ou `rejected`).

        Consultada no Servico de Arquivos a cada resposta, sem copia guardada. Devolve
        None quando a situacao nao pode ser conhecida (servico indisponivel, circuito
        aberto ou identificador recusado): o perfil sai sem `photoStatus`.
        """
        ...
