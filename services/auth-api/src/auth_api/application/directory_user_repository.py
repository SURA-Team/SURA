"""Usuario autenticavel montado a partir do Servico de Usuarios e da credencial local.

E-mail e situacao vem do Servico de Usuarios a cada consulta, sem copia local e sem cache;
hash e papeis vem da credencial guardada na Auth API (ADR-025, TASK-AUTH-030). Os papeis
locais nao vao para o token: o `AuthService` os troca pelos de `getUserAuthorization`
(TASK-AUTH-018). Quando o Servico de Usuarios nao responde, `UserDirectoryUnavailableError`
sobe ate a rota, que responde HTTP 503.
"""

from __future__ import annotations

from auth_api.application.ports.credential_repository import CredentialRepository
from auth_api.application.ports.user_directory import UserDirectory, UserIdentity
from auth_api.domain.user import User, UserCredential, UserStatus

# `RN-AUTH-01`: so estas situacoes permitem iniciar e renovar a sessao.
SESSION_STATUSES = frozenset({"active", "invited", "registration_pending"})


class DirectoryUserRepository:
    """Implementa o `UserRepository` do `AuthService` sobre as duas fontes."""

    def __init__(self, directory: UserDirectory, credentials: CredentialRepository) -> None:
        self._directory = directory
        self._credentials = credentials

    @property
    def directory(self) -> UserDirectory:
        """O mesmo cliente do Servico de Usuarios, para um so circuit breaker (HLD 5.4)."""

        return self._directory

    @property
    def credentials(self) -> CredentialRepository:
        return self._credentials

    def get_by_email(self, email: str, *, correlation_id: str | None = None) -> User | None:
        normalized_email = email.strip().lower()

        if not normalized_email:
            return None

        return self._compose(
            self._directory.find_by_email(normalized_email, correlation_id=correlation_id)
        )

    def get_by_id(self, user_id: str, *, correlation_id: str | None = None) -> User | None:
        if not user_id:
            return None

        return self._compose(self._directory.get_by_id(user_id, correlation_id=correlation_id))

    def save(self, user: User) -> None:
        """Grava somente a credencial: e-mail e situacao pertencem ao Servico de Usuarios."""

        self._credentials.save(
            UserCredential(
                user_id=user.user_id,
                password_hash=user.password_hash,
                roles=tuple(user.roles),
            )
        )

    def _compose(self, identity: UserIdentity | None) -> User | None:
        if identity is None:
            return None

        credential = self._credentials.get_by_id(identity.user_id)

        if credential is None:
            return None

        return User(
            user_id=identity.user_id,
            email=identity.email,
            password_hash=credential.password_hash,
            status=to_auth_status(identity.status),
            roles=credential.roles,
            directory_status=identity.status,
        )


def to_auth_status(status: str) -> UserStatus:
    """Traduz a situacao do Servico de Usuarios; situacao desconhecida nao autentica."""

    if status in SESSION_STATUSES:
        return UserStatus.ACTIVE

    if status == "inactive":
        return UserStatus.INACTIVE

    return UserStatus.BLOCKED
