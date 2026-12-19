"""Usuario: identidade consultada pela Auth API (ADR-025) e vinculo oficial (ADR-016)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class UserStatus(StrEnum):
    """`UserStatus` do contrato de Usuarios."""

    INVITED = "invited"
    REGISTRATION_PENDING = "registration_pending"
    ACTIVE = "active"
    INVITATION_EXPIRED = "invitation_expired"
    INVITATION_CANCELLED = "invitation_cancelled"
    INACTIVE = "inactive"
    BLOCKED = "blocked"


# Contam como colaborador da propriedade (listPropertyUserLinks e countPropertyUserLinks).
# Convite ainda nao e colaborador, e a inativacao encerra o vinculo (RN-USER-82 e
# RN-USER-84). Decisao de Eduardo Kipper de 2026-10-15.
COLLABORATOR_STATUSES = frozenset(
    {UserStatus.ACTIVE, UserStatus.REGISTRATION_PENDING, UserStatus.BLOCKED}
)


@dataclass(frozen=True, slots=True)
class UserLink:
    """Vinculo oficial vigente de um colaborador na propriedade (`UserLink`)."""

    user_id: str
    # Ausente enquanto o autocadastro nao e concluido (`registration_pending`).
    name: str | None
    email: str
    sector_id: str
    job_title_id: str


@dataclass(frozen=True, slots=True)
class UserIdentity:
    """Identificador, e-mail e situacao. Nunca inclui senha ou hash (ADR-025)."""

    user_id: str
    email: str
    status: UserStatus


@dataclass(frozen=True, slots=True)
class PropertyManagerCandidate:
    """Usuario ativo que pode ser responsavel de propriedade (TASK-USER-011).

    Sem telefone: o servico nao o guarda, e `phone` sai sempre omitido.
    """

    user_id: str
    # Ausente enquanto o autocadastro nao e concluido.
    name: str | None
    email: str
    # Propriedade e cargo do vinculo oficial vigente; ausentes sem vinculo. Estrutura
    # Organizacional os troca pelos nomes (SPEC-013, research D10).
    property_id: str | None = None
    job_title_id: str | None = None


@dataclass(frozen=True, slots=True)
class UserLookupItem:
    """Usuario devolvido por `lookupUsersByIds`, em qualquer situacao (`UserLookupItem`).

    `manager_candidate` segue o criterio de `listPropertyManagerCandidates` (SPEC-013, T005).
    `status` vem sempre, e `sector_collaborator` so quando o setor e informado (SPEC-009, D4).
    """

    user_id: str
    # Ausente enquanto o autocadastro nao e concluido; nesse caso nao e candidato.
    name: str | None
    manager_candidate: bool
    status: UserStatus
    sector_collaborator: bool | None = None
    # Propriedade e cargo do vinculo oficial vigente; ausentes sem vinculo (SPEC-013,
    # research D10).
    property_id: str | None = None
    job_title_id: str | None = None


@dataclass(frozen=True, slots=True)
class UserLookupRecord:
    """O que `lookupUsersByIds` le de um usuario: nome, situacao e o vinculo oficial vigente,
    ausente para quem nao tem vinculo (SPEC-009, D4), com o cargo do vinculo (SPEC-013,
    research D10)."""

    user_id: str
    name: str | None
    status: UserStatus
    property_id: str | None
    sector_id: str | None
    job_title_id: str | None = None

    def is_sector_collaborator(self, property_id: str, sector_id: str) -> bool:
        """Colaborador do setor na propriedade, pelo criterio de `listPropertyUserLinks`:
        vinculo oficial vigente no par e situacao em `COLLABORATOR_STATUSES`."""

        return (
            self.property_id == property_id
            and self.sector_id == sector_id
            and self.status in COLLABORATOR_STATUSES
        )


@dataclass(frozen=True, slots=True)
class JobTitleLinkCount:
    """Colaboradores de um cargo e propriedades distintas em que ele e ocupado (SPEC-011)."""

    linked_users_count: int
    properties_count: int


@dataclass(frozen=True, slots=True)
class UserPreview:
    """Colaborador mostrado como avatar; sem dado pessoal alem do nome (SPEC-011)."""

    user_id: str
    name: str
    property_id: str


@dataclass(frozen=True, slots=True)
class SectorLinkCount:
    """Contagem de um par setor e propriedade (`SectorUserLinkCount`, TASK-USER-012).

    `linked_users_count` usa `COLLABORATOR_STATUSES`; `pending_invitations_count`, as
    situacoes de convite pendente (`invited` e `invitation_expired`).
    """

    sector_id: str
    property_id: str
    linked_users_count: int
    pending_invitations_count: int


# Prefixo das permissoes do Chat lidas no diretorio (SPEC-023, ADR-045).
CHAT_PERMISSION_PREFIX = "chat."


@dataclass(frozen=True, slots=True)
class PropertyLinkCount:
    """Contagem de uma propriedade (`PropertyUserLinkCount`; SPEC-010, FR-010)."""

    property_id: str
    collaborators_count: int
    pending_invitations_count: int


@dataclass(frozen=True, slots=True)
class StructureLinkCount:
    """Contagem por setor, por cargo ou por setor e cargo (`StructureUserLinkCount`,
    SPEC-010, FR-011). O campo que a consulta nao informou fica nulo."""

    sector_id: str | None
    job_title_id: str | None
    linked_users_count: int
    pending_invitations_count: int


@dataclass(frozen=True, slots=True)
class UserDirectoryEntry:
    """Colaborador do diretorio do Chat e de Tarefas (`UserDirectoryEntry`, SPEC-022 e
    SPEC-035, DEC-003 q3).

    So o que o Chat mostra e usa para a participacao: nunca e-mail, telefone, CPF ou
    endereco. Propriedade e cargo sao os do vinculo oficial vigente; o inativo nao tem
    vinculo (RN-USER-82) e sai sem eles.
    """

    user_id: str
    # Ausente enquanto o autocadastro nao e concluido.
    name: str | None
    status: UserStatus
    photo_file_id: str | None
    property_id: str | None
    job_title_id: str | None
    # Setor do vinculo oficial vigente, para o gestor organizacional (SPEC-035, ADR-046).
    sector_id: str | None = None
    # Codigos `chat.*` concedidos sem escopo pela uniao dos perfis, com a regra de
    # `getUserAuthorization` (SPEC-023, ADR-045): o `admin` recebe todos os ativos.
    chat_permissions: tuple[str, ...] = ()
