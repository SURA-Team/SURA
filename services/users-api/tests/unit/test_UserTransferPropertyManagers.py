"""Transferencia de quem e responsavel de propriedade (SPEC-013, T048; ADR-040).

`check` depois do alcance e das travas; na gravacao, invalidacao do cache da Auth API,
`apply` com a chave da transferencia e commit (pesquisa D5). A troca so de cargo, no mesmo
setor, nao chama nem `check` nem `apply` (pesquisa D6, FR-014). A troca de setor na mesma
propriedade chama os dois, com o setor de destino e sem `primaryManagers`, para a saida das
listas de responsaveis do setor (SPEC-009, T048, pesquisa D3).
"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime

import pytest

from users_api.application.errors import (
    AuthorizationCacheUnavailableError,
    InvalidFieldError,
    PermissionDeniedError,
    TransferSameDestinationError,
    UserLinkChangedError,
)
from users_api.application.ports.invitation import StructureUnavailableError
from users_api.application.ports.property_managers import (
    LastPropertyManagerError,
    PrimaryPropertyManagerError,
    PropertyManagersUnavailableError,
)
from users_api.application.user_transfer_service import UserTransferService
from users_api.domain.invitation import LinkNames, NamedRef, OfficialLinkNames
from users_api.domain.permissions import USERS_TRANSFER, GrantedPermission, Principal
from users_api.domain.property_managers import (
    ManagerChangeKind,
    PrimaryManagerBlock,
    PrimaryManagerChoice,
    PropertyManagerChange,
    PropertyManagerChangeResult,
    PropertyManagerEffect,
    PropertyManagerWarning,
    RemainingManager,
)
from users_api.domain.transfer import (
    Requester,
    TransferRequest,
    TransferResult,
    TransferSubject,
)
from users_api.domain.user import UserStatus
from users_api.domain.user_query import OfficialLinkIds, UserRecord
from users_api.infrastructure.audit_trail import InMemoryAuditTrail

NOW = datetime(2026, 12, 3, 12, 0, tzinfo=UTC)
ORIGIN = OfficialLinkIds("property-1", "sector-reception", "jt-recep")
REQUESTER_LINK = OfficialLinkIds("property-1", "sector-reception", "jt-gerente")
# Transferencia para outra propriedade, com o mesmo cargo (sem troca de perfis).
OTHER_PROPERTY = TransferRequest("property-2", "sector-reception", "jt-recep", None)
# Troca de setor e de cargo na mesma propriedade.
SAME_PROPERTY = TransferRequest("property-1", "sector-kitchen", "jt-cozinheiro", ("cozinha",))
# Troca so de cargo, no mesmo setor e na mesma propriedade.
SAME_SECTOR = TransferRequest("property-1", "sector-reception", "jt-cozinheiro", ("cozinha",))
ANCESTORS = {"jt-recep": ("jt-gerente",), "jt-cozinheiro": ("jt-gerente",)}


@dataclass
class Fakes:
    events: list[str] = field(default_factory=list)
    subject_link: OfficialLinkIds | None = ORIGIN
    requester_found: Requester = field(default_factory=lambda: Requester(REQUESTER_LINK, is_admin=False))
    commit_error: Exception | None = None
    invalidator_error: Exception | None = None
    structure_error: Exception | None = None
    ancestors: dict[str, tuple[str, ...]] = field(default_factory=lambda: dict(ANCESTORS))
    check_error: Exception | None = None
    apply_error: Exception | None = None
    apply_result: PropertyManagerChangeResult = field(default_factory=PropertyManagerChangeResult)
    changes: list[tuple[str, str | None, PropertyManagerChange]] = field(default_factory=list)
    user_names: dict[str, str | None] = field(default_factory=dict)
    committed: bool = False

    # TransferRepository
    def subject(self, user_id: str) -> TransferSubject | None:
        return TransferSubject("recep", UserStatus.ACTIVE, self.subject_link, frozenset({"recepcao"}))

    def requester(self, user_id: str | None) -> Requester:
        return self.requester_found

    def unknown_roles(self, codes) -> frozenset[str]:
        return frozenset()

    def transfer(self, subject, target, roles, actor_id, now, before_commit: Callable) -> TransferResult:
        self.events.append("gravacao")
        result = TransferResult(subject.link, subject.roles, roles or subject.roles, now)
        before_commit(result)
        if self.commit_error is not None:
            raise self.commit_error
        self.events.append("commit")
        self.committed = True
        return result

    # UserDirectory
    def get(self, user_id: str) -> UserRecord:
        return UserRecord(
            "recep", "recep@exemplo.com", UserStatus.ACTIVE, NOW, "Rita", "Recepção", None,
            OfficialLinkIds("property-2", "sector-reception", "jt-recep"), None, None, None,
        )

    # StructureDirectory
    def resolve_link(self, property_id, sector_id, job_title_id, access_token, correlation_id):
        self.events.append("destino")
        if self.structure_error is not None:
            raise self.structure_error
        return OfficialLinkNames(
            NamedRef(property_id, "Propriedade"), NamedRef(sector_id, "Setor"), NamedRef(job_title_id, "Cargo")
        )

    def names(self, property_ids, sector_ids, job_title_ids, access_token, correlation_id):
        self.events.append("gestor")
        return LinkNames({}, {}, {}, managers={"property-2": NamedRef("user-20", "Bruno Costa")})

    # JobTitleHierarchy
    def ancestors_of(self, job_title_id, access_token, correlation_id):
        self.events.append("arvore")
        return self.ancestors.get(job_title_id, ())

    # AuthorizationCacheInvalidator
    def invalidate_users(self, user_ids, correlation_id) -> None:
        self.events.append("invalidacao")
        if self.invalidator_error is not None and not self.committed:
            raise self.invalidator_error

    def invalidate_all(self, correlation_id) -> None:  # pragma: no cover - nao usado
        raise AssertionError

    # PropertyManagers
    def check(self, change, correlation_id) -> PropertyManagerChangeResult:
        self.events.append("check")
        self.changes.append(("check", None, change))
        if self.check_error is not None:
            raise self.check_error
        return PropertyManagerChangeResult()

    def apply(self, operation_id, change, correlation_id) -> PropertyManagerChangeResult:
        self.events.append("apply")
        self.changes.append(("apply", operation_id, change))
        if self.apply_error is not None:
            raise self.apply_error
        return self.apply_result

    # UserRepository (nomes dos responsaveis que ficam, pesquisa D9)
    def names_by_ids(self, user_ids) -> dict[str, str | None]:
        return {user_id: self.user_names[user_id] for user_id in user_ids if user_id in self.user_names}


class NoChat:
    """Chat de mentira: o aviso de `syncChatMember` (SPEC-022) nao e o assunto aqui."""

    def sync(self, state, correlation_id: str | None) -> None:
        pass


class Hierarchy:
    def __init__(self, fakes: Fakes) -> None:
        self._fakes = fakes

    def ancestors(self, job_title_id, access_token, correlation_id):
        return self._fakes.ancestors_of(job_title_id, access_token, correlation_id)


class ListHandler(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.messages: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.messages.append(record.getMessage())


@pytest.fixture
def fakes() -> Fakes:
    return Fakes()


def _service(fakes: Fakes, logger: logging.Logger | None = None) -> tuple[UserTransferService, InMemoryAuditTrail]:
    audit = InMemoryAuditTrail()
    service = UserTransferService(
        fakes,
        fakes,
        fakes,
        Hierarchy(fakes),
        fakes,
        audit,
        NoChat(),
        clock=lambda: NOW,
        property_managers=fakes,
        names=fakes,
        env="test",
        logger=logger,
    )
    return service, audit


def _principal(user_id: str = "gerente") -> Principal:
    return Principal((GrantedPermission(USERS_TRANSFER),), user_id=user_id)


def _transfer(fakes: Fakes, request: TransferRequest = OTHER_PROPERTY, **kwargs):
    service, _ = _service(fakes, **kwargs)
    return service.transfer(_principal(), "recep", request, "token-1", "corr-1")


# check depois do alcance e das travas -----------------------------------------------------


def test_CheckDepoisDoDestinoDoAlcanceEDasTravasEAntesDaGravacao(fakes: Fakes) -> None:
    _transfer(fakes)

    assert fakes.events.index("check") > fakes.events.index("destino")
    assert fakes.events.index("check") > max(i for i, e in enumerate(fakes.events) if e == "arvore")
    assert fakes.events.index("check") < fakes.events.index("gravacao")
    [(first, _, change), (second, _, applied)] = fakes.changes
    assert (first, second) == ("check", "apply")
    assert change == PropertyManagerChange(
        user_id="recep",
        kind=ManagerChangeKind.TRANSFER,
        requested_by="gerente",
        origin_property_id="property-1",
        destination_property_id="property-2",
        primary_managers=None,
        destination_sector_id="sector-reception",
    )
    assert applied == change


def test_TravaRecusadaNaoChamaCheck(fakes: Fakes) -> None:
    # O cargo atual do transferido nao esta abaixo do cargo de quem transfere (ADR-030).
    fakes.ancestors["jt-recep"] = ()

    with pytest.raises(PermissionDeniedError):
        _transfer(fakes)

    assert "check" not in fakes.events
    assert "apply" not in fakes.events


def test_EstruturaIndisponivelNaoChamaCheck(fakes: Fakes) -> None:
    fakes.structure_error = StructureUnavailableError()

    with pytest.raises(StructureUnavailableError):
        _transfer(fakes)

    assert "check" not in fakes.events


@pytest.mark.parametrize(
    "error",
    [
        LastPropertyManagerError(("property-1",)),
        InvalidFieldError("primaryManagers"),
        PropertyManagersUnavailableError(),
    ],
    ids=["cenario-5-3-ultimo-responsavel", "cenario-5-8-primary-managers", "org-api-fora"],
)
def test_RecusaDoCheckNaoGravaNemInvalidaNemAplica(fakes: Fakes, error: Exception) -> None:
    fakes.check_error = error

    with pytest.raises(type(error)):
        _transfer(fakes)

    assert fakes.events[-1] == "check"
    assert "gravacao" not in fakes.events
    assert not fakes.committed


def test_Cenario5_6_PrincipalSemSubstitutoTrazOsNomesDosQueFicam(fakes: Fakes) -> None:
    fakes.check_error = PrimaryPropertyManagerError(
        (
            PrimaryManagerBlock(
                "property-1",
                "Hotel Rede Andrade Lapa",
                (RemainingManager("user-14"), RemainingManager("user-15"), RemainingManager("user-16")),
            ),
        )
    )
    # user-15 ainda nao tem nome; user-16 nao esta na base do users-api.
    fakes.user_names = {"user-14": "Bruna Souza", "user-15": None}

    with pytest.raises(PrimaryPropertyManagerError) as error:
        _transfer(fakes)

    assert error.value.properties == (
        PrimaryManagerBlock(
            "property-1",
            "Hotel Rede Andrade Lapa",
            (
                RemainingManager("user-14", "Bruna Souza"),
                RemainingManager("user-15"),
                RemainingManager("user-16"),
            ),
        ),
    )
    assert not fakes.committed


def test_Cenario5_5_PrimaryManagersVaiNoCheckENoApply(fakes: Fakes) -> None:
    choice = (PrimaryManagerChoice("property-1", "user-14"),)
    request = TransferRequest("property-2", "sector-reception", "jt-recep", None, primary_managers=choice)

    _transfer(fakes, request)

    assert [change.primary_managers for _, _, change in fakes.changes] == [choice, choice]


# Ordem da gravacao: invalidacao da Auth API, apply e commit ------------------------------


def test_OrdemInvalidacaoApplyCommitComAChaveDaTransferencia(fakes: Fakes) -> None:
    service, audit = _service(fakes)

    service.transfer(_principal(), "recep", OTHER_PROPERTY, "token-1", "corr-1")

    position = fakes.events.index("gravacao")
    assert fakes.events[position:] == ["gravacao", "invalidacao", "apply", "commit", "invalidacao"]
    [(_, operation_id, _)] = [call for call in fakes.changes if call[0] == "apply"]
    [event] = audit.events
    # A chave do `apply` e o identificador da transferencia da auditoria (ADR-008).
    assert operation_id == event.metadata["transferId"]


def test_FalhaNaAuthApiNaoChamaApply(fakes: Fakes) -> None:
    fakes.invalidator_error = AuthorizationCacheUnavailableError()

    with pytest.raises(AuthorizationCacheUnavailableError):
        _transfer(fakes)

    assert "apply" not in fakes.events
    assert not fakes.committed


@pytest.mark.parametrize(
    "error",
    [
        PropertyManagersUnavailableError(),
        LastPropertyManagerError(("property-1",)),
        InvalidFieldError("primaryManagers"),
    ],
    ids=["org-api-fora", "bloqueio-entre-check-e-apply", "primary-managers"],
)
def test_FalhaNoApplyNaoConfirmaNadaNoUsersApi(fakes: Fakes, error: Exception) -> None:
    fakes.apply_error = error
    service, audit = _service(fakes)

    with pytest.raises(type(error)):
        service.transfer(_principal(), "recep", OTHER_PROPERTY, "token-1", "corr-1")

    assert not fakes.committed
    [event] = audit.events
    assert event.success is False


def test_ApplyComBloqueioDoPrincipalTambemTrazOsNomes(fakes: Fakes) -> None:
    fakes.apply_error = PrimaryPropertyManagerError(
        (PrimaryManagerBlock("property-1", "Hotel Lapa", (RemainingManager("user-14"),)),)
    )
    fakes.user_names = {"user-14": "Bruna Souza"}

    with pytest.raises(PrimaryPropertyManagerError) as error:
        _transfer(fakes)

    assert error.value.properties[0].remaining_managers == (RemainingManager("user-14", "Bruna Souza"),)
    assert not fakes.committed


def test_CommitQueFalhaDepoisDoApplyFicaNoLogComAChave(fakes: Fakes) -> None:
    # Risco residual aceito no ADR-040 (pesquisa D5): a responsabilidade ja mudou no org-api.
    fakes.commit_error = RuntimeError("banco fora")
    logger = logging.getLogger("test.transfer.d5")
    logger.propagate = False
    handler = ListHandler()
    logger.addHandler(handler)
    try:
        service, _ = _service(fakes, logger=logger)
        with pytest.raises(RuntimeError):
            service.transfer(_principal(), "recep", OTHER_PROPERTY, "token-1", "corr-1")
    finally:
        logger.removeHandler(handler)

    [(_, operation_id, _)] = [call for call in fakes.changes if call[0] == "apply"]
    [message] = handler.messages
    record = json.loads(message)
    assert record["level"] == "ERROR"
    assert record["eventType"] == "property_managers_applied_without_commit"
    assert record["operationId"] == operation_id
    assert record["correlationId"] == "corr-1"


def test_CommitQueFalhaSemApplyNaoRegistraOLogDoRiscoResidual(fakes: Fakes) -> None:
    fakes.commit_error = RuntimeError("banco fora")
    logger = logging.getLogger("test.transfer.d5.sem-apply")
    logger.propagate = False
    handler = ListHandler()
    logger.addHandler(handler)
    try:
        with pytest.raises(RuntimeError):
            _transfer(fakes, SAME_SECTOR, logger=logger)
    finally:
        logger.removeHandler(handler)

    assert handler.messages == []


# Mesma propriedade e usuario sem vinculo -------------------------------------------------


def test_TrocaSoDeCargoNoMesmoSetorNaoChamaCheckNemApply(fakes: Fakes) -> None:
    outcome = _transfer(fakes, SAME_SECTOR)

    assert "check" not in fakes.events
    assert "apply" not in fakes.events
    assert fakes.committed
    assert outcome.warnings == ()


def test_TrocaDeSetorNaMesmaPropriedadeChamaCheckEApplyComOSetor(fakes: Fakes) -> None:
    # SPEC-009, caso 9 da historia 2: quem sai do setor deixa de ser responsavel por ele.
    outcome = _transfer(fakes, SAME_PROPERTY)

    expected = PropertyManagerChange(
        user_id="recep",
        kind=ManagerChangeKind.TRANSFER,
        requested_by="gerente",
        origin_property_id="property-1",
        destination_property_id="property-1",
        primary_managers=None,
        destination_sector_id="sector-kitchen",
    )
    assert [(operation, change) for operation, _, change in fakes.changes] == [
        ("check", expected),
        ("apply", expected),
    ]
    assert fakes.committed
    assert outcome.warnings == ()


def test_UsuarioSemVinculoDeOrigemNaoChamaCheckNemApply(fakes: Fakes) -> None:
    fakes.subject_link = None
    fakes.requester_found = Requester(None, is_admin=True)

    _transfer(fakes, TransferRequest("property-2", "sector-reception", "jt-recep", ("recepcao",)))

    assert "check" not in fakes.events
    assert "apply" not in fakes.events
    assert fakes.committed


@pytest.mark.parametrize("subject_link", [ORIGIN, None], ids=["mesma-propriedade", "sem-vinculo"])
def test_PrimaryManagersSemPropriedadeDeOrigemAfetadaE400(fakes: Fakes, subject_link) -> None:
    # Nenhuma responsabilidade e encerrada: todo item e uma propriedade em que o usuario nao
    # e o principal encerrado (contrato de Usuarios, 400 de `transferUser`).
    fakes.subject_link = subject_link
    fakes.requester_found = Requester(None, is_admin=True)
    request = TransferRequest(
        "property-1",
        "sector-kitchen",
        "jt-cozinheiro",
        ("cozinha",),
        primary_managers=(PrimaryManagerChoice("property-1", "user-14"),),
    )

    with pytest.raises(InvalidFieldError) as error:
        _transfer(fakes, request)

    assert error.value.field == "primaryManagers"
    assert "destino" not in fakes.events
    assert not fakes.committed


def test_PrimaryManagersVazioNaMesmaPropriedadeEAceito(fakes: Fakes) -> None:
    request = TransferRequest("property-1", "sector-kitchen", "jt-cozinheiro", ("cozinha",), primary_managers=())

    _transfer(fakes, request)

    assert fakes.committed
    # Na mesma propriedade, `primaryManagers` nao vai ao org-api.
    assert {change.primary_managers for _, _, change in fakes.changes} == {None}


# Vinculo esperado (SPEC-018, pesquisa D2) ------------------------------------------------


@pytest.mark.parametrize(
    "subject_link",
    [
        OfficialLinkIds("property-3", "sector-reception", "jt-recep"),
        OfficialLinkIds("property-1", "sector-kitchen", "jt-recep"),
        OfficialLinkIds("property-1", "sector-reception", "jt-gerente"),
        None,
    ],
    ids=["propriedade", "setor", "cargo", "sem-vinculo"],
)
def test_VinculoDiferenteDoEsperadoERecusadoAntesDeQualquerChamada(fakes: Fakes, subject_link) -> None:
    fakes.subject_link = subject_link
    service, audit = _service(fakes)

    with pytest.raises(UserLinkChangedError):
        service.transfer(
            _principal(), "recep", replace(OTHER_PROPERTY, expected_link=ORIGIN), "token-1", "corr-1"
        )

    assert fakes.events == []
    assert audit.events == []


def test_VinculoEsperadoIgualAoAtualTransfere(fakes: Fakes) -> None:
    _transfer(fakes, replace(OTHER_PROPERTY, expected_link=ORIGIN))

    assert fakes.committed


def test_DestinoIgualAoAtualRespondeAntesDoVinculoEsperado(fakes: Fakes) -> None:
    fakes.subject_link = OTHER_PROPERTY.target

    with pytest.raises(TransferSameDestinationError):
        _transfer(fakes, replace(OTHER_PROPERTY, expected_link=ORIGIN))

    assert fakes.events == []


# Avisos ---------------------------------------------------------------------------------


def test_Cenario5_7_AvisoDeLimiteDoApplyVaiNaResposta(fakes: Fakes) -> None:
    warning = PropertyManagerWarning("PROPERTY_MANAGERS_LIMIT_REACHED", "property-2", "Hotel Cinco")
    fakes.apply_result = PropertyManagerChangeResult(
        effects=(PropertyManagerEffect("property-1", "Hotel Lapa", "ended"),),
        warnings=(warning,),
    )

    outcome = _transfer(fakes)

    assert outcome.warnings == (warning,)
    assert outcome.view.record.user_id == "recep"
    assert outcome.view.manager == NamedRef("user-20", "Bruno Costa")


def test_SemAvisoAListaVemVazia(fakes: Fakes) -> None:
    assert _transfer(fakes).warnings == ()
