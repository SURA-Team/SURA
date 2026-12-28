"""Erros dos casos de uso do users-api."""

from __future__ import annotations


class UserNotFoundError(Exception):
    """O usuario consultado nao existe."""


class UserInvalidStateError(Exception):
    """A situacao do usuario nao permite a operacao."""


class UserAlreadyInactiveError(Exception):
    """O usuario ja esta inativo, com a revogacao das sessoes confirmada."""


class AdminMinimumError(Exception):
    """A operacao deixaria menos de dois usuarios ativos com o `admin` (ADR-030)."""


class SessionRevocationUnavailableError(Exception):
    """A Auth API nao confirmou a revogacao das sessoes; o resultado e desconhecido."""


class RoleIsProtectedError(Exception):
    """A operacao nao e permitida para o `admin` (ADR-030).

    A mensagem muda conforme a operacao: vincular a cargo ou editar as permissoes.
    """

    message: str = "O perfil admin não pode ser vinculado a cargo."


class RolePermissionsProtectedError(RoleIsProtectedError):
    """As permissoes do `admin` nao sao editaveis (`replaceRolePermissions`)."""

    message = "O perfil de administrador não pode ser alterado desta forma."


class RoleDeletionProtectedError(RoleIsProtectedError):
    """O `admin` nao pode ser excluido (`deleteRole`)."""

    message = "O perfil admin não pode ser excluído."


class RoleAlreadyExistsError(Exception):
    """Ja existe um perfil com o codigo informado (`createRole`, `ROLE_ALREADY_EXISTS`)."""


class RoleInUseError(Exception):
    """O perfil esta vinculado a cargo ou atribuido a usuario (`deleteRole`, `ROLE_IN_USE`).

    `job_titles_count` e `users_count` vao em `details` (contrato de Usuarios).
    """

    def __init__(self, job_titles_count: int, users_count: int) -> None:
        super().__init__()
        self.job_titles_count = job_titles_count
        self.users_count = users_count


class RoleNotFoundError(Exception):
    """O perfil consultado nao existe."""


class InvalidFieldError(Exception):
    """Um campo da entrada nao passa na validacao de negocio; responde VALIDATION_ERROR.

    `reason` e o motivo da recusa nos campos da SPEC-021 (`details.reason`); nos demais,
    fica vazio. `fields` e a lista de todos os campos recusados (`details.fields`), so
    nas operacoes que a devolvem, como `completeMyRegistration` (SPEC-017, D3); `field`
    e `reason` continuam se referindo ao primeiro.
    """

    def __init__(
        self,
        field: str,
        reason: str | None = None,
        fields: tuple[str, ...] | None = None,
    ) -> None:
        super().__init__(field)
        self.field = field
        self.reason = reason
        self.fields = fields


class InvalidCatalogError(InvalidFieldError):
    """O catalogo de permissoes recebido e invalido."""


class AuthorizationCacheUnavailableError(Exception):
    """A Auth API nao confirmou a invalidacao do cache de autorizacao."""


class PermissionDeniedError(Exception):
    """Quem chama nao tem a permissao exigida pela operacao (ADR-019)."""

    def __init__(self, required_permission: str) -> None:
        super().__init__(required_permission)
        self.required_permission = required_permission


class InvitationConflictError(Exception):
    """O convite e recusado com HTTP 409 e um codigo de `InvitationConflict` (RN-AUTH-02)."""

    code: str = ""
    message: str = ""


class EmailAlreadyInUseError(InvitationConflictError):
    code = "USER_EMAIL_ALREADY_IN_USE"
    message = "Já existe um usuário com este e-mail."


class InvitationAlreadyPendingError(InvitationConflictError):
    code = "USER_INVITATION_ALREADY_PENDING"
    message = "Já existe um convite pendente para este e-mail. Reenvie o convite."


class EmailBelongsToInactiveUserError(InvitationConflictError):
    code = "USER_EMAIL_BELONGS_TO_INACTIVE_USER"
    message = "Este e-mail pertence a um usuário inativo."


class JobTitleWithoutRolesError(InvitationConflictError):
    code = "JOB_TITLE_WITHOUT_ROLES"
    message = "O cargo não tem perfil de acesso vinculado."


class TemporaryPasswordUnavailableError(Exception):
    """A Auth API nao confirmou a emissao da senha temporaria; o envio fica pendente."""


class TemporaryPasswordRevocationUnavailableError(Exception):
    """A Auth API nao confirmou a revogacao da senha temporaria; o cancelamento fica
    pendente."""


class InvitationChangedDuringCancellationError(Exception):
    """Um convite do lote foi reenviado durante o cancelamento. Nada e cancelado, e a repeticao
    com a mesma chave revoga a senha nova (SPEC-010, D26)."""


class OperationKeyConflictError(Exception):
    """A chave do cancelamento em lote ja foi usada com outro motivo ou outra origem
    (`IDEMPOTENCY_KEY_CONFLICT`, SPEC-010, D5)."""


class AddressNotFoundError(Exception):
    """CEP nao encontrado, ou ViaCEP sem resposta ou com o circuito aberto (ADR-027)."""


class UserWithoutRolesError(Exception):
    """A operacao deixaria o usuario sem perfil (`USER_WITHOUT_ROLES`, RN-AUTH-12)."""


class TransferSameDestinationError(Exception):
    """O destino da transferencia e o vinculo atual (`TRANSFER_SAME_DESTINATION`)."""


class UserLinkChangedError(Exception):
    """O vinculo atual nao e o `expectedLink` da transferencia (`USER_LINK_CHANGED`, SPEC-018)."""


class IdempotencyKeyReusedError(Exception):
    """A `Idempotency-Key` ja foi usada para reativar o usuario com outro vinculo
    (`IDEMPOTENCY_KEY_REUSED`, ADR-056)."""


class ReactivationSupersededError(Exception):
    """A reativacao pendente foi substituida, ou o usuario ja nao esta inativo, antes da
    confirmacao; nada e gravado, e a repeticao mostra a situacao atual (SPEC-016)."""


class CpfAlreadyInUseError(Exception):
    """O CPF do autocadastro ja esta em outro usuario (`USER_CPF_ALREADY_IN_USE`).

    `refusals_in_window` e o numero de recusas contadas na janela do limite, ja com esta
    (ADR-057), para a auditoria; None quando a recusa nao foi contada.
    """

    def __init__(self, refusals_in_window: int | None = None) -> None:
        super().__init__()
        self.refusals_in_window = refusals_in_window


class CpfAttemptsExceededError(Exception):
    """5 recusas por CPF em uso em 24 horas (`USER_CPF_ATTEMPTS_EXCEEDED`, ADR-057).

    `retry_after_seconds` vai no cabecalho `Retry-After`.
    """

    def __init__(self, retry_after_seconds: int) -> None:
        super().__init__(retry_after_seconds)
        self.retry_after_seconds = retry_after_seconds


class CpfRefusalsUnavailableError(Exception):
    """A recusa por CPF em uso nao pode ser contada; a operacao e recusada com
    `SERVICE_UNAVAILABLE` (*fail closed*, ADR-057, item 3)."""


class ProfilePhotoUnavailableError(Exception):
    """O Servico de Arquivos nao confirmou o vinculo da foto de perfil (TASK-USER-021)."""
