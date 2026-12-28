"""Busca, ordem e corte dos candidatos a responsavel de propriedade (TASK-USER-011)."""

from __future__ import annotations

import logging
from collections.abc import Sequence

import pytest

from users_api.application.property_manager_candidate_queries import (
    PROPERTY_MANAGER_PERMISSION,
    PropertyManagerCandidateQueries,
    normalize_search_text,
)
from users_api.domain.user import PropertyManagerCandidate


class FakeAuthorization:
    """Perfis que concedem a permissao e usuarios ativos por perfil."""

    def __init__(
        self,
        active_codes: tuple[str, ...],
        granting: tuple[str, ...],
        users_by_role: dict[str, list[PropertyManagerCandidate]],
        scoped_granting: tuple[str, ...] = (),
        property_of: dict[str, str] | None = None,
    ) -> None:
        self.active_codes = active_codes
        self.granting = granting
        self.scoped_granting = scoped_granting
        self.users_by_role = users_by_role
        self.property_of = property_of or {}
        self.requested_roles: list[str] | None = None

    def list_active_permission_codes(self) -> tuple[str, ...]:
        return self.active_codes

    def list_roles_granting(
        self, permission_code: str, with_scope: bool | None = None
    ) -> tuple[str, ...]:
        assert permission_code == PROPERTY_MANAGER_PERMISSION
        return self.scoped_granting if with_scope else self.granting

    def list_active_users_with_roles(
        self, role_codes: Sequence[str], property_id: str | None = None
    ) -> list[PropertyManagerCandidate]:
        if property_id is None:
            self.requested_roles = list(role_codes)
        found = {
            user.user_id: user
            for role in role_codes
            for user in self.users_by_role.get(role, [])
            if property_id is None or self.property_of.get(user.user_id) == property_id
        }
        return list(found.values())


def _user(user_id: str, name: str | None, email: str | None = None) -> PropertyManagerCandidate:
    return PropertyManagerCandidate(user_id, name, email or f"{user_id}@exemplo.com")


def _queries(authorization: FakeAuthorization) -> PropertyManagerCandidateQueries:
    return PropertyManagerCandidateQueries(
        authorization, env="test", logger=logging.getLogger("test.candidatos")
    )


@pytest.mark.parametrize(
    ("text", "expected"),
    [("Âna", "ana"), ("ANA", "ana"), ("Zélia Ávila", "zelia avila"), ("Straße", "strasse")],
)
def test_NormalizaSemAcentoESemCaixa(text: str, expected: str) -> None:
    assert normalize_search_text(text) == expected


def test_AdminSoEntraComAPermissaoAtiva() -> None:
    admin = _user("user-admin", "Zélia Moura")
    authorization = FakeAuthorization(
        active_codes=("users.users.read",), granting=(), users_by_role={"admin": [admin]}
    )

    # Nao registrada: ninguem a recebe, nem o `admin`, como em `getUserAuthorization`.
    assert _queries(authorization).search(None, 8, "corr") == ()

    authorization.active_codes = (PROPERTY_MANAGER_PERMISSION,)
    assert _queries(authorization).search(None, 8, "corr") == (admin,)
    assert authorization.requested_roles == ["admin"]


def test_PerfisQueConcedemEAdminEntramNaConsulta() -> None:
    authorization = FakeAuthorization(
        active_codes=(PROPERTY_MANAGER_PERMISSION,),
        granting=("gerente-de-propriedade",),
        users_by_role={},
    )

    _queries(authorization).search(None, 8, "corr")

    assert authorization.requested_roles == ["admin", "gerente-de-propriedade"]


def test_SemNomeFicaDeFora() -> None:
    users = [_user("user-1", None, "ana@exemplo.com"), _user("user-2", "Ana Prado")]
    authorization = FakeAuthorization(
        (PROPERTY_MANAGER_PERMISSION,), ("gerente",), {"gerente": users}
    )

    assert _queries(authorization).search("ana", 8, "corr") == (users[1],)


def test_OrdenaPeloNomeSemAcentoEDesempataPorIdAntesDoCorte() -> None:
    users = [
        _user("user-3", "Zélia Moura"),
        _user("user-2", "Ana Prado"),
        _user("user-1", "Âna Prado"),
        _user("user-4", "Álvaro Reis"),
    ]
    authorization = FakeAuthorization(
        (PROPERTY_MANAGER_PERMISSION,), ("gerente",), {"gerente": users}
    )

    result = _queries(authorization).search("", 3, "corr")

    assert [user.user_id for user in result] == ["user-4", "user-1", "user-2"]


def test_ConcessaoComEscopoSoContaNaPropriedadeDoVinculo() -> None:
    # SPEC-020, D7; DEC-016, q4.
    gerente = _user("user-gerente", "Gil Souza")
    local = _user("user-local", "Lia Prado")
    authorization = FakeAuthorization(
        active_codes=(PROPERTY_MANAGER_PERMISSION,),
        granting=("gerente",),
        scoped_granting=("gerente-local",),
        users_by_role={"gerente": [gerente], "gerente-local": [local]},
        property_of={"user-local": "property-1"},
    )
    queries = _queries(authorization)

    assert [c.user_id for c in queries.search(None, 50, "corr")] == ["user-gerente"]
    assert [c.user_id for c in queries.search(None, 50, "corr", "property-1")] == [
        "user-gerente",
        "user-local",
    ]
    assert [c.user_id for c in queries.search(None, 50, "corr", "property-2")] == ["user-gerente"]
