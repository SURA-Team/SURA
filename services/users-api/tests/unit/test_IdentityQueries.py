from __future__ import annotations

import pytest

from users_api.application.errors import UserNotFoundError
from users_api.application.identity_queries import IdentityQueries
from users_api.domain.user import UserIdentity, UserStatus

ADRIANA = UserIdentity("user-1", "adriana.almeida@exemplo.com", UserStatus.ACTIVE)


class OneUserRepository:
    def find_by_email(self, email: str) -> UserIdentity | None:
        return ADRIANA if email == ADRIANA.email else None

    def get_by_id(self, user_id: str) -> UserIdentity | None:
        return ADRIANA if user_id == ADRIANA.user_id else None


def test_DevolveAIdentidadeEncontrada() -> None:
    queries = IdentityQueries(OneUserRepository())

    assert queries.find_by_email(ADRIANA.email) == ADRIANA
    assert queries.get_by_id("user-1") == ADRIANA


@pytest.mark.parametrize("call", ["find_by_email", "get_by_id"])
def test_UsuarioAusenteLevantaUserNotFound(call: str) -> None:
    with pytest.raises(UserNotFoundError):
        getattr(IdentityQueries(OneUserRepository()), call)("desconhecido")
