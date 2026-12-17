"""Consulta `lookupUsersByIds` (SPEC-013, T004; TASK-DOC-084).

`managerCandidate` reaproveita o criterio de `listPropertyManagerCandidates`, inclusive o
escopo por `propertyId` (SPEC-020); a ordem, a repeticao e os inexistentes sao da consulta.
`status` e `sectorCollaborator` vem da SPEC-009 (D4); `propertyId` e `jobTitleId`, da SPEC-013
(research D10).
"""

from __future__ import annotations

import json
import logging
from collections.abc import Sequence

from users_api.application.property_manager_candidate_queries import (
    PROPERTY_MANAGER_PERMISSION,
    PropertyManagerCandidateQueries,
)
from users_api.application.user_lookup_queries import UserLookupQueries
from users_api.domain.user import (
    PropertyManagerCandidate,
    UserLookupItem,
    UserLookupRecord,
    UserStatus,
)

UNSCOPED = "gerente"
SCOPED = "gerente-com-escopo"


class FakeUsers:
    """Todos os usuarios, em qualquer situacao; `None` no nome para quem nao tem nome."""

    def __init__(self, records: dict[str, UserLookupRecord]) -> None:
        self.records = records
        self.requested: list[list[str]] = []

    def find_by_ids(self, user_ids: Sequence[str]) -> dict[str, UserLookupRecord]:
        self.requested.append(list(user_ids))
        return {user_id: self.records[user_id] for user_id in user_ids if user_id in self.records}


class FakeAuthorization:
    """Candidatos ativos: `UNSCOPED` sem escopo e `SCOPED` so na propriedade do vinculo."""

    def __init__(
        self,
        unscoped: list[PropertyManagerCandidate],
        scoped: list[PropertyManagerCandidate] | None = None,
        property_of: dict[str, str] | None = None,
        active_codes: tuple[str, ...] = (PROPERTY_MANAGER_PERMISSION,),
    ) -> None:
        self.unscoped = unscoped
        self.scoped = scoped or []
        self.property_of = property_of or {}
        self.active_codes = active_codes
        self.calls = 0

    def list_active_permission_codes(self) -> tuple[str, ...]:
        return self.active_codes

    def list_roles_granting(
        self, permission_code: str, with_scope: bool | None = None
    ) -> tuple[str, ...]:
        assert permission_code == PROPERTY_MANAGER_PERMISSION
        return (SCOPED,) if with_scope else (UNSCOPED,)

    def list_active_users_with_roles(
        self, role_codes: Sequence[str], property_id: str | None = None
    ) -> list[PropertyManagerCandidate]:
        self.calls += 1
        users = []
        if UNSCOPED in role_codes:
            users += self.unscoped
        if SCOPED in role_codes:
            users += [
                user
                for user in self.scoped
                if property_id is not None and self.property_of.get(user.user_id) == property_id
            ]
        return users


class ListHandler(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.messages: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.messages.append(record.getMessage())


def _candidate(user_id: str, name: str | None) -> PropertyManagerCandidate:
    return PropertyManagerCandidate(user_id, name, f"{user_id}@exemplo.com")


def _record(
    user_id: str,
    name: str | None,
    status: UserStatus = UserStatus.ACTIVE,
    link: tuple[str, str, str] | None = None,
) -> UserLookupRecord:
    # Vinculo oficial: propriedade, setor e cargo (SPEC-009, D4; SPEC-013, research D10).
    property_id, sector_id, job_title_id = link or (None, None, None)
    return UserLookupRecord(user_id, name, status, property_id, sector_id, job_title_id)


RECORDS = {
    record.user_id: record
    for record in (
        _record("user-ana", "Ana Prado", link=("property-1", "sector-a", "jt-gerente")),
        _record("user-bruna", "Bruna Souza", link=("property-1", "sector-b", "jt-recepcao")),
        _record("user-mariana", "Mariana Lopes"),
        _record(
            "user-sem-nome",
            None,
            UserStatus.REGISTRATION_PENDING,
            ("property-1", "sector-a", "jt-recepcao"),
        ),
        _record(
            "user-inativo",
            "Ivo Inativo",
            UserStatus.INACTIVE,
            ("property-1", "sector-a", "jt-recepcao"),
        ),
    )
}


def _queries(
    authorization: FakeAuthorization | None = None,
    users: FakeUsers | None = None,
    logger: logging.Logger | None = None,
) -> UserLookupQueries:
    authorization = authorization or FakeAuthorization(
        unscoped=[_candidate("user-ana", "Ana Prado"), _candidate("user-sem-nome", None)],
        scoped=[_candidate("user-bruna", "Bruna Souza")],
        property_of={"user-bruna": "property-1"},
    )
    return UserLookupQueries(
        users or FakeUsers(RECORDS),
        PropertyManagerCandidateQueries(authorization, env="test", logger=logging.getLogger("x")),
        env="test",
        logger=logger or logging.getLogger("test.user_lookup.unit"),
    )


def test_DevolveOsEncontradosNaOrdemInformadaSemOsInexistentes() -> None:
    items = _queries().lookup(["user-mariana", "user-999", "user-ana"], None, "corr-1")

    assert items == (
        UserLookupItem(
            "user-mariana", "Mariana Lopes", manager_candidate=False, status=UserStatus.ACTIVE
        ),
        UserLookupItem(
            "user-ana",
            "Ana Prado",
            manager_candidate=True,
            status=UserStatus.ACTIVE,
            property_id="property-1",
            job_title_id="jt-gerente",
        ),
    )


def test_RepetidoVoltaUmaVezNaPosicaoDaPrimeiraOcorrenciaEConsultaUmaVez() -> None:
    users = FakeUsers(RECORDS)

    items = _queries(users=users).lookup(
        ["user-ana", "user-mariana", "user-ana"], None, "corr-1"
    )

    assert [item.user_id for item in items] == ["user-ana", "user-mariana"]
    assert users.requested == [["user-ana", "user-mariana"]]


def test_UsuarioSemNomeNaoECandidatoMesmoComAPermissao() -> None:
    [item] = _queries().lookup(["user-sem-nome"], None, "corr-1")

    assert item == UserLookupItem(
        "user-sem-nome",
        None,
        manager_candidate=False,
        status=UserStatus.REGISTRATION_PENDING,
        property_id="property-1",
        job_title_id="jt-recepcao",
    )


def test_QuemNaoEstaEntreOsAtivosComAPermissaoNaoECandidato() -> None:
    # O inativo nao vem em `list_active_users_with_roles`, como na busca de candidatos.
    [item] = _queries().lookup(["user-inativo"], None, "corr-1")

    assert item == UserLookupItem(
        "user-inativo",
        "Ivo Inativo",
        manager_candidate=False,
        status=UserStatus.INACTIVE,
        property_id="property-1",
        job_title_id="jt-recepcao",
    )


def test_EscopoPropertySoContaNaPropriedadeDoVinculo() -> None:
    queries = _queries()

    def candidate(property_id: str | None) -> bool:
        [item] = queries.lookup(["user-bruna"], property_id, "corr-1")
        return item.manager_candidate

    assert candidate(None) is False
    assert candidate("property-1") is True
    assert candidate("property-2") is False


def test_NenhumEncontradoNaoCalculaOsCandidatos() -> None:
    authorization = FakeAuthorization(unscoped=[_candidate("user-ana", "Ana Prado")])

    assert _queries(authorization).lookup(["user-999"], None, "corr-1") == ()
    assert authorization.calls == 0


def test_LogTemACorrelacaoEAsContagensSemOsIdentificadores() -> None:
    logger = logging.getLogger("test.user_lookup.log")
    logger.setLevel(logging.INFO)
    logger.propagate = False
    handler = ListHandler()
    logger.addHandler(handler)
    try:
        _queries(logger=logger).lookup(["user-ana", "user-999", "user-ana"], None, "corr-9")
    finally:
        logger.removeHandler(handler)

    [message] = handler.messages
    record = json.loads(message)
    assert record["correlationId"] == "corr-9"
    assert record["eventType"] == "users_lookup"
    assert (record["idsCount"], record["itemsCount"]) == (3, 1)
    assert "user-ana" not in message


def test_SemSetorOsItensNaoTrazemSectorCollaborator() -> None:
    items = _queries().lookup(["user-ana", "user-bruna"], "property-1", "corr-1")

    assert [item.sector_collaborator for item in items] == [None, None]


def test_ColaboradorDoSetorPeloVinculoNoParEPelaSituacao() -> None:
    ids = ["user-ana", "user-bruna", "user-mariana", "user-sem-nome", "user-inativo"]

    items = _queries().lookup(ids, "property-1", "corr-1", sector_id="sector-a")

    assert {item.user_id: item.sector_collaborator for item in items} == {
        "user-ana": True,
        # Outro setor; sem vinculo; e inativo no par.
        "user-bruna": False,
        "user-mariana": False,
        # `registration_pending` e situacao de colaborador, como em `listPropertyUserLinks`.
        "user-sem-nome": True,
        "user-inativo": False,
    }


def test_MesmoSetorEmOutraPropriedadeNaoEColaborador() -> None:
    [item] = _queries().lookup(["user-ana"], "property-2", "corr-1", sector_id="sector-a")

    assert item.sector_collaborator is False


# Propriedade e cargo do vinculo oficial vigente (SPEC-013, research D10), lidos no mesmo
# registro da SPEC-009, sem outra consulta.


def test_TrazPropriedadeECargoDoVinculoSoDeQuemTemVinculo() -> None:
    items = _queries().lookup(["user-ana", "user-mariana"], None, "corr-1")

    assert [(item.property_id, item.job_title_id) for item in items] == [
        ("property-1", "jt-gerente"),
        (None, None),
    ]


def test_VinculoVemTambemNaConsultaComSetor() -> None:
    [item] = _queries().lookup(["user-bruna"], "property-1", "corr-1", sector_id="sector-a")

    assert (item.property_id, item.job_title_id, item.sector_collaborator) == (
        "property-1",
        "jt-recepcao",
        False,
    )
