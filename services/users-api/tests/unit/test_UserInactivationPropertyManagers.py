"""Inativacao de quem e responsavel de propriedade (SPEC-013, T049; ADR-040).

`check` antes de iniciar: o bloqueio responde 409 sem alterar a situacao nem revogar as
sessoes. Depois de iniciar, `apply` com o `inactivationId`, antes da revogacao; a retomada
de uma inativacao pendente repete o `apply` com a mesma chave (pesquisa D5, `RN-ORG-111` e
`RN-USER-85`).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime

import pytest

from users_api.application.errors import (
    AdminMinimumError,
    InvalidFieldError,
    PermissionDeniedError,
    SessionRevocationUnavailableError,
    UserAlreadyInactiveError,
    UserNotFoundError,
)
from users_api.application.ports.property_managers import (
    LastPropertyManagerError,
    PrimaryPropertyManagerError,
    PropertyManagersUnavailableError,
)
from users_api.application.user_inactivation_service import UserInactivationService
from users_api.domain.audit import AuditAction
from users_api.domain.inactivation import InactivatedUser
from users_api.domain.permissions import USERS_INACTIVATE, GrantedPermission, Principal
from users_api.domain.property_managers import (
    ManagerChangeKind,
    PrimaryManagerBlock,
    PrimaryManagerChoice,
    PropertyManagerChange,
    PropertyManagerChangeResult,
    RemainingManager,
)
from users_api.domain.transfer import Requester
from users_api.infrastructure.audit_trail import InMemoryAuditTrail

NOW = datetime(2026, 12, 3, 12, 0, tzinfo=UTC)
REASON = "Pedido de desligamento do colaborador."
INACTIVATION_ID = "inativacao-1"


@dataclass
class Fakes:
    events: list[str] = field(default_factory=list)
    pending: bool = False
    local_error: Exception | None = None
    check_error: Exception | None = None
    apply_errors: list[Exception | None] = field(default_factory=list)
    revoke_errors: list[Exception | None] = field(default_factory=list)
    changes: list[tuple[str, str | None, PropertyManagerChange]] = field(default_factory=list)
    user_names: dict[str, str | None] = field(default_factory=dict)

    # InactivationRepository
    def check(self, user_id: str) -> bool:
        if self.local_error is not None:
            raise self.local_error
        return self.pending

    def start(self, user_id: str, reason: str, now: datetime) -> InactivatedUser:
        self.events.append("inicio")
        resumed = self.pending
        self.pending = True
        return InactivatedUser(
            user_id, f"{user_id}@exemplo.com", "Bruno", "Carvalho", NOW, INACTIVATION_ID, reason, resumed
        )

    def confirm_revocation(self, inactivation_id: str, now: datetime) -> None:
        self.events.append("confirmacao")
        self.pending = False

    # SessionRevoker
    def revoke_all(self, user_id: str, idempotency_key: str, correlation_id: str | None) -> None:
        self.events.append("revogacao")
        if self.revoke_errors and (error := self.revoke_errors.pop(0)) is not None:
            raise error

    # UserRepository (nomes dos responsaveis que ficam, pesquisa D9)
    def names_by_ids(self, user_ids) -> dict[str, str | None]:
        return {user_id: self.user_names[user_id] for user_id in user_ids if user_id in self.user_names}


class NoChat:
    """Chat de mentira: o aviso de `syncChatMember` (SPEC-022) nao e o assunto aqui."""

    def sync(self, state, correlation_id: str | None) -> None:
        pass


class Managers:
    """`PropertyManagers`; separado de `Fakes`, porque o repositorio tambem tem `check`."""

    def __init__(self, fakes: Fakes) -> None:
        self._fakes = fakes

    def check(self, change, correlation_id) -> PropertyManagerChangeResult:
        self._fakes.events.append("check")
        self._fakes.changes.append(("check", None, change))
        if self._fakes.check_error is not None:
            raise self._fakes.check_error
        return PropertyManagerChangeResult()

    def apply(self, operation_id, change, correlation_id) -> PropertyManagerChangeResult:
        self._fakes.events.append("apply")
        self._fakes.changes.append(("apply", operation_id, change))
        if self._fakes.apply_errors and (error := self._fakes.apply_errors.pop(0)) is not None:
            raise error
        return PropertyManagerChangeResult()


class AdminRequester:
    """Quem inativa tem o `admin`: as travas do ADR-030 nao entram nestes testes."""

    def subject(self, user_id: str):
        return None

    def requester(self, user_id: str | None) -> Requester:
        return Requester(None, True)

    def ancestors(self, job_title_id: str, access_token: str, correlation_id: str | None):
        return ()


@pytest.fixture
def fakes() -> Fakes:
    return Fakes()


def _service(fakes: Fakes) -> tuple[UserInactivationService, InMemoryAuditTrail]:
    audit = InMemoryAuditTrail()
    service = UserInactivationService(
        fakes,
        fakes,
        audit,
        NoChat(),
        clock=lambda: NOW,
        property_managers=Managers(fakes),
        names=fakes,
        transfers=AdminRequester(),
        hierarchy=AdminRequester(),
    )
    return service, audit


def _principal(user_id: str | None = "gestor-1") -> Principal:
    return Principal((GrantedPermission(USERS_INACTIVATE),), user_id=user_id)


def _inactivate(fakes: Fakes, primary_managers=None, principal: Principal | None = None):
    service, _ = _service(fakes)
    return service.inactivate(
        principal or _principal(), "user-10", REASON, "corr-1", primary_managers=primary_managers
    )


# check antes de iniciar ----------------------------------------------------------------


def test_CheckAntesDeIniciarEApplyComOInactivationIdAntesDaRevogacao(fakes: Fakes) -> None:
    choice = (PrimaryManagerChoice("property-1", "user-14"),)

    _inactivate(fakes, primary_managers=choice)

    assert fakes.events == ["check", "inicio", "apply", "revogacao", "confirmacao"]
    expected = PropertyManagerChange(
        user_id="user-10",
        kind=ManagerChangeKind.INACTIVATION,
        requested_by="gestor-1",
        primary_managers=choice,
    )
    assert fakes.changes == [("check", None, expected), ("apply", INACTIVATION_ID, expected)]


@pytest.mark.parametrize(
    "error",
    [
        LastPropertyManagerError(("property-1",)),
        InvalidFieldError("primaryManagers"),
        PropertyManagersUnavailableError(),
    ],
    ids=["cenario-5-1-ultimo-responsavel", "cenario-5-8-primary-managers", "org-api-fora"],
)
def test_RecusaDoCheckNaoAlteraASituacaoNemRevoga(fakes: Fakes, error: Exception) -> None:
    fakes.check_error = error

    with pytest.raises(type(error)):
        _inactivate(fakes)

    assert fakes.events == ["check"]
    assert fakes.pending is False


def test_Cenario5_6_PrincipalSemSubstitutoTrazOsNomesSemAlterarASituacao(fakes: Fakes) -> None:
    fakes.check_error = PrimaryPropertyManagerError(
        (
            PrimaryManagerBlock("property-1", "Hotel Lapa", (RemainingManager("user-14"),)),
            PrimaryManagerBlock(
                "property-3", "Hotel Batel", (RemainingManager("user-15"), RemainingManager("user-14"))
            ),
        )
    )
    fakes.user_names = {"user-14": "Bruna Souza", "user-15": None}

    with pytest.raises(PrimaryPropertyManagerError) as error:
        _inactivate(fakes)

    assert error.value.properties == (
        PrimaryManagerBlock("property-1", "Hotel Lapa", (RemainingManager("user-14", "Bruna Souza"),)),
        PrimaryManagerBlock(
            "property-3",
            "Hotel Batel",
            (RemainingManager("user-15"), RemainingManager("user-14", "Bruna Souza")),
        ),
    )
    assert fakes.events == ["check"]


@pytest.mark.parametrize(
    "error",
    [UserNotFoundError(), UserAlreadyInactiveError(), AdminMinimumError()],
    ids=["inexistente", "ja-inativo", "minimo-de-admin"],
)
def test_RecusaLocalVemAntesDoCheck(fakes: Fakes, error: Exception) -> None:
    fakes.local_error = error

    with pytest.raises(type(error)):
        _inactivate(fakes)

    assert fakes.events == []


def test_SemAPermissaoNaoChamaNada(fakes: Fakes) -> None:
    with pytest.raises(PermissionDeniedError):
        _inactivate(fakes, principal=Principal(permissions=(), user_id="gestor-1"))

    assert fakes.events == []


def test_SemQuemPedeNaoHaAutorParaOHistoricoERecusa(fakes: Fakes) -> None:
    # `requestedBy` e obrigatorio em `UserPropertyManagerChangeInput` (pesquisa D8).
    with pytest.raises(PermissionDeniedError):
        _inactivate(fakes, principal=_principal(user_id=None))

    assert fakes.events == []


# apply depois de iniciar e retomada -----------------------------------------------------


def test_FalhaNoApplyDeixaAInativacaoPendenteSemRevogar(fakes: Fakes) -> None:
    fakes.apply_errors = [PropertyManagersUnavailableError()]

    with pytest.raises(PropertyManagersUnavailableError):
        _inactivate(fakes)

    assert fakes.events == ["check", "inicio", "apply"]
    assert fakes.pending is True


def test_RetomadaDepoisDeFalhaNoApplyRepeteComAMesmaChaveSemNovoCheck(fakes: Fakes) -> None:
    fakes.apply_errors = [PropertyManagersUnavailableError(), None]
    service, audit = _service(fakes)

    with pytest.raises(PropertyManagersUnavailableError):
        service.inactivate(_principal(), "user-10", REASON, "corr-1")
    user = service.inactivate(_principal(), "user-10", REASON, "corr-2")

    assert user.resumed is True
    assert fakes.events == ["check", "inicio", "apply", "inicio", "apply", "revogacao", "confirmacao"]
    assert [key for operation, key, _ in fakes.changes if operation == "apply"] == [
        INACTIVATION_ID,
        INACTIVATION_ID,
    ]
    # A inativacao e auditada uma vez, como antes.
    assert [event.action for event in audit.events].count(AuditAction.USER_INACTIVATED) == 1


def test_RetomadaDepoisDeFalhaNaRevogacaoRepeteOApplyComAMesmaChave(fakes: Fakes) -> None:
    # O `apply` repetido com a mesma chave devolve o resultado gravado no org-api (D5).
    fakes.revoke_errors = [SessionRevocationUnavailableError(), None]
    service, _ = _service(fakes)

    with pytest.raises(SessionRevocationUnavailableError):
        service.inactivate(_principal(), "user-10", REASON, "corr-1")
    service.inactivate(_principal(), "user-10", REASON, "corr-1")

    assert fakes.events == [
        "check",
        "inicio",
        "apply",
        "revogacao",
        "inicio",
        "apply",
        "revogacao",
        "confirmacao",
    ]


@pytest.mark.parametrize(
    ("principal", "primary_managers"),
    [
        (_principal("gestor-2"), (PrimaryManagerChoice("property-1", "user-14"),)),
        (_principal(), None),
        (_principal("gestor-2"), None),
    ],
    ids=["outra-pessoa", "sem-primary-managers", "outra-pessoa-sem-primary-managers"],
)
def test_RetomadaPorOutraPessoaOuSemPrimaryManagersConcluiERevoga(
    fakes: Fakes, principal: Principal, primary_managers
) -> None:
    # Revisao do QA no #150: quem retoma pode ser outra pessoa, e o corpo pode vir sem a
    # escolha do novo principal. O `apply` vai com a mesma chave, o org-api devolve o
    # resultado gravado (a mesma operacao, research D5), e a inativacao termina.
    choice = (PrimaryManagerChoice("property-1", "user-14"),)
    fakes.revoke_errors = [SessionRevocationUnavailableError(), None]
    service, audit = _service(fakes)

    with pytest.raises(SessionRevocationUnavailableError):
        service.inactivate(_principal(), "user-10", REASON, "corr-1", primary_managers=choice)
    user = service.inactivate(principal, "user-10", REASON, "corr-2", primary_managers=primary_managers)

    assert user.resumed is True
    assert fakes.events[-3:] == ["apply", "revogacao", "confirmacao"]
    assert fakes.pending is False
    assert [key for operation, key, _ in fakes.changes if operation == "apply"] == [
        INACTIVATION_ID,
        INACTIVATION_ID,
    ]
    # Sem novo `check` na retomada: o usuario ja saiu da lista de responsaveis.
    assert [operation for operation, _, _ in fakes.changes].count("check") == 1
    revoked = [e for e in audit.events if e.action == AuditAction.USER_SESSIONS_REVOKED]
    assert [e.success for e in revoked] == [False, True]


# Bloqueio no `apply` depois de iniciar (revisao do Tech Lead no #150, 2026-12-09) ------


@pytest.mark.parametrize(
    "error",
    [
        LastPropertyManagerError(("property-1",)),
        PrimaryPropertyManagerError((PrimaryManagerBlock("property-1", "Sede", ()),)),
        InvalidFieldError("primaryManagers"),
    ],
    ids=["ultimo-responsavel", "principal", "primary-managers"],
)
def test_BloqueioNaPrimeiraChamadaEntreOCheckEOApplyRevogaEDeixaPendente(
    fakes: Fakes, error: Exception
) -> None:
    # Outra mudanca entre o `check` e o `apply` bloqueou: a situacao inativa ja foi
    # gravada, entao as sessoes sao revogadas, e a inativacao fica pendente; o 409 segue.
    fakes.apply_errors = [error]
    service, audit = _service(fakes)

    with pytest.raises(type(error)):
        service.inactivate(_principal(), "user-10", REASON, "corr-1")

    assert fakes.events == ["check", "inicio", "apply", "revogacao"]
    assert fakes.pending is True
    revoked = [e for e in audit.events if e.action == AuditAction.USER_SESSIONS_REVOKED]
    assert [e.success for e in revoked] == [True]


def test_BloqueioNaRetomadaRevogaEDeixaPendente(fakes: Fakes) -> None:
    # O `apply` caiu em 503; antes da retomada, alguem retirou o outro responsavel.
    fakes.apply_errors = [PropertyManagersUnavailableError(), LastPropertyManagerError(("property-1",))]
    service, _ = _service(fakes)

    with pytest.raises(PropertyManagersUnavailableError):
        service.inactivate(_principal(), "user-10", REASON, "corr-1")
    with pytest.raises(LastPropertyManagerError):
        service.inactivate(_principal(), "user-10", REASON, "corr-2")

    assert fakes.events == ["check", "inicio", "apply", "inicio", "apply", "revogacao"]
    assert fakes.pending is True


def test_RetomadaDepoisDeDefinidoOutroResponsavelConclui(fakes: Fakes) -> None:
    fakes.apply_errors = [LastPropertyManagerError(("property-1",)), None]
    service, audit = _service(fakes)

    with pytest.raises(LastPropertyManagerError):
        service.inactivate(_principal(), "user-10", REASON, "corr-1")
    user = service.inactivate(_principal(), "user-10", REASON, "corr-2")

    assert user.resumed is True
    assert fakes.events[-4:] == ["inicio", "apply", "revogacao", "confirmacao"]
    assert fakes.pending is False
    assert [key for operation, key, _ in fakes.changes if operation == "apply"] == [
        INACTIVATION_ID,
        INACTIVATION_ID,
    ]
    revoked = [e for e in audit.events if e.action == AuditAction.USER_SESSIONS_REVOKED]
    assert [e.success for e in revoked] == [True, True]
