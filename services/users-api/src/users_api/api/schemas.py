"""Parametros e corpos aceitos, estritos conforme o ADR-011."""

from __future__ import annotations

from datetime import date
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StrictBool,
    StringConstraints,
    TypeAdapter,
    ValidationError,
    ValidationInfo,
    field_validator,
    model_validator,
)

from users_api.domain.address import POSTAL_CODE_PATTERN
from users_api.domain.authorization import PermissionScope
from users_api.domain.invitation import CancellationReason
from users_api.domain.invitation_target import MAX_TARGET_PROPERTY_IDS
from users_api.domain.user_query import UserStatusFilter

EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
SERVICE_PREFIX_PATTERN = r"^[a-z][a-zA-Z]*$"
PERMISSION_CODE_PATTERN = r"^[a-z][a-zA-Z]*\.[a-z][a-zA-Z]*\.[a-z][a-zA-Z]*$"
# `excludeChatPermission` de `listUserDirectory`: so codigos com o prefixo `chat` (SPEC-023).
CHAT_PERMISSION_CODE_PATTERN = r"^chat\.[a-z][a-zA-Z]*\.[a-z][a-zA-Z]*$"
# `RoleCode` do contrato de Usuarios (ADR-013).
ROLE_CODE_PATTERN = r"^[a-z][a-z0-9-]{1,49}$"
# Limites do contrato de Usuarios (`Page` e `PageSize` int32, `countPropertyUserLinks`,
# `countSectorUserLinks`, `countStructureUserLinks` e `listPropertyJobTitles`).
MAX_PAGE = 2_147_483_647
MAX_PAGE_SIZE = 100
MAX_PROPERTY_IDS = 100
MAX_SECTOR_IDS = 100
MAX_JOB_TITLE_IDS = 100
# `cancelPendingInvitations` (SPEC-010).
MAX_CANCELLATION_TARGETS = 100
# Previas da SPEC-011.
DEFAULT_PREVIEW_LIMIT = 3
MAX_PREVIEW_LIMIT = 5
# `listPropertyManagerCandidates`.
MAX_CANDIDATES_LIMIT = 50
DEFAULT_CANDIDATES_LIMIT = 8
MAX_CANDIDATES_QUERY_LENGTH = 254
# `lookupUsersByIds` (TASK-DOC-084; SPEC-013).
MAX_LOOKUP_IDS = 100
MAX_LOOKUP_ID_LENGTH = 64
# `listUserDirectory` e `lookupUserDirectory` (SPEC-022).
MIN_DIRECTORY_SEARCH_LENGTH = 2
MAX_DIRECTORY_SEARCH_LENGTH = 100
MAX_DIRECTORY_LOOKUP_IDS = 100
MAX_USER_ID_LENGTH = 64

# Sem caracteres de controle: o PostgreSQL recusa NUL em texto.
PropertyId = Annotated[str, StringConstraints(min_length=1, pattern=r"^[^\x00-\x1f\x7f]+$")]
SectorId = PropertyId
JobTitleId = PropertyId
# Texto de busca e identificadores dos filtros de `listUsers`, com a mesma restricao.
FilterText = PropertyId
# `listPropertyUserLinks` (SPEC-009, D5): setor do vinculo e texto procurado no nome, com os
# limites do contrato de Usuarios.
LinkSectorId = Annotated[
    str, StringConstraints(min_length=1, max_length=64, pattern=r"^[^\x00-\x1f\x7f]+$")
]
LinkSearchText = Annotated[
    str, StringConstraints(min_length=1, max_length=100, pattern=r"^[^\x00-\x1f\x7f]+$")
]


class UserLinksQuery(BaseModel):
    """`listPropertyUserLinks`: propriedade obrigatoria, setor e busca opcionais (SPEC-009) e
    paginacao padrao 20."""

    model_config = ConfigDict(extra="forbid")

    propertyId: PropertyId
    sectorId: LinkSectorId | None = None
    search: LinkSearchText | None = None
    page: Annotated[int, Field(ge=1, le=MAX_PAGE)] = 1
    pageSize: Annotated[int, Field(ge=1, le=MAX_PAGE_SIZE)] = 20


class InvitationListQuery(BaseModel):
    """`listInvitations`: paginacao padrao 20 e filtro opcional de situacao."""

    model_config = ConfigDict(extra="forbid")

    page: Annotated[int, Field(ge=1, le=MAX_PAGE)] = 1
    pageSize: Annotated[int, Field(ge=1, le=MAX_PAGE_SIZE)] = 20
    status: Literal["invited", "invitation_expired"] | None = None


class UserListQuery(BaseModel):
    """`listUsers`: busca, filtros, ordenacao (padrao `name asc`) e paginacao padrao 20."""

    model_config = ConfigDict(extra="forbid")

    page: Annotated[int, Field(ge=1, le=MAX_PAGE)] = 1
    pageSize: Annotated[int, Field(ge=1, le=MAX_PAGE_SIZE)] = 20
    search: FilterText | None = None
    status: UserStatusFilter | None = None
    role: Annotated[str, StringConstraints(pattern=ROLE_CODE_PATTERN)] | None = None
    propertyId: FilterText | None = None
    sectorId: FilterText | None = None
    jobTitleId: FilterText | None = None
    # `createdTo` vem antes, para a validacao de `createdFrom` ja o conhecer.
    createdTo: date | None = None
    createdFrom: date | None = None
    sortBy: Literal["name", "createdAt"] = "name"
    sortOrder: Literal["asc", "desc"] = "asc"

    @field_validator("createdFrom")
    @classmethod
    def _not_after_created_to(cls, value: date | None, info: ValidationInfo) -> date | None:
        created_to = info.data.get("createdTo")
        if value is not None and created_to is not None and value > created_to:
            raise ValueError("createdFrom posterior a createdTo.")
        return value


class UserLinkCountsQuery(BaseModel):
    """`countPropertyUserLinks`: `propertyId` repetido, de 1 a 100 vezes."""

    model_config = ConfigDict(extra="forbid")

    propertyId: Annotated[list[PropertyId], Field(min_length=1, max_length=MAX_PROPERTY_IDS)]


class SectorLinkCountsQuery(BaseModel):
    """`countSectorUserLinks`: `sectorId` e `propertyId` repetidos, de 1 a 100 vezes cada."""

    model_config = ConfigDict(extra="forbid")

    sectorId: Annotated[list[SectorId], Field(min_length=1, max_length=MAX_SECTOR_IDS)]
    propertyId: Annotated[list[PropertyId], Field(min_length=1, max_length=MAX_PROPERTY_IDS)]


class StructureLinkCountsQuery(BaseModel):
    """`countStructureUserLinks`: um `sectorId` e ate 100 `jobTitleId`, com pelo menos um
    dos dois. Cada parametro chega como lista, e o setor repetido e recusado."""

    model_config = ConfigDict(extra="forbid")

    # `jobTitleId` vem antes, para a validacao de `sectorId` ja o conhecer.
    jobTitleId: Annotated[
        list[JobTitleId] | None, Field(min_length=1, max_length=MAX_JOB_TITLE_IDS)
    ] = None
    sectorId: Annotated[
        list[SectorId] | None, Field(min_length=1, max_length=1, validate_default=True)
    ] = None

    @field_validator("sectorId")
    @classmethod
    def _required_without_job_title(
        cls, value: list[str] | None, info: ValidationInfo
    ) -> list[str] | None:
        if value is None and "jobTitleId" in info.data and info.data["jobTitleId"] is None:
            raise ValueError("Informe sectorId ou jobTitleId.")
        return value


class PropertyJobTitlesQuery(BaseModel):
    """`listPropertyJobTitles`: `propertyId` repetido, de 1 a 100 vezes."""

    model_config = ConfigDict(extra="forbid")

    propertyId: Annotated[list[PropertyId], Field(min_length=1, max_length=MAX_PROPERTY_IDS)]


PreviewLimit = Annotated[int, Field(ge=1, le=MAX_PREVIEW_LIMIT)]


class JobTitleLinkCountsQuery(BaseModel):
    """`countJobTitleUserLinks`: `jobTitleId` de 1 a 100 vezes e `sectorId` uma vez."""

    model_config = ConfigDict(extra="forbid")

    jobTitleId: Annotated[list[FilterText], Field(min_length=1, max_length=MAX_JOB_TITLE_IDS)]
    sectorId: Annotated[list[SectorId], Field(max_length=1)] = []


class JobTitleUserPreviewsQuery(BaseModel):
    """`listJobTitleUserPreviews`: um cargo e `limit` de 1 a 5, padrao 3."""

    model_config = ConfigDict(extra="forbid")

    jobTitleId: FilterText
    limit: PreviewLimit = DEFAULT_PREVIEW_LIMIT


class PropertyUserPreviewsQuery(BaseModel):
    """`listPropertyUserPreviews`: `propertyId` de 1 a 100 vezes e `limit` uma vez."""

    model_config = ConfigDict(extra="forbid")

    propertyId: Annotated[list[PropertyId], Field(min_length=1, max_length=MAX_PROPERTY_IDS)]
    limit: Annotated[list[PreviewLimit], Field(max_length=1)] = []


class PropertyManagerCandidatesQuery(BaseModel):
    """`listPropertyManagerCandidates`: `query` opcional e `limit` de 1 a 50, padrao 8."""

    model_config = ConfigDict(extra="forbid")

    query: Annotated[str, StringConstraints(max_length=MAX_CANDIDATES_QUERY_LENGTH)] = ""
    limit: Annotated[int, Field(ge=1, le=MAX_CANDIDATES_LIMIT)] = DEFAULT_CANDIDATES_LIMIT
    # Propriedade da edicao e da reativacao; omitida no cadastro (SPEC-020, D7).
    propertyId: Annotated[str, StringConstraints(min_length=1, max_length=64)] | None = None


class UserLookupQuery(BaseModel):
    """`lookupUsersByIds` (SPEC-013, T006): `id` repetido de 1 a 100 vezes, contados com os
    repetidos, cada um com ate 64 caracteres, e `propertyId` e `sectorId` opcionais, uma vez
    so cada (SPEC-009).

    Validado por `_validate_list_query`, que entrega cada parametro como lista.
    """

    model_config = ConfigDict(extra="forbid")

    id: Annotated[
        list[Annotated[str, StringConstraints(min_length=1, max_length=MAX_LOOKUP_ID_LENGTH)]],
        Field(min_length=1, max_length=MAX_LOOKUP_IDS),
    ]
    propertyId: Annotated[str, StringConstraints(min_length=1, max_length=64)] | None = None
    # SPEC-009, D4: exige `propertyId`, conferido na rota para o erro apontar esse campo.
    sectorId: Annotated[str, StringConstraints(min_length=1, max_length=64)] | None = None

    @field_validator("propertyId", "sectorId", mode="before")
    @classmethod
    def _uma_vez(cls, value: object) -> object:
        # Parametro repetido e recusado, em vez de valer so o ultimo valor (ADR-011).
        if isinstance(value, list):
            if len(value) != 1:
                raise ValueError("Parametro repetido.")
            return value[0]
        return value


# `sectorId` de `listUserDirectory`: ate 50 setores, so com `propertyId` (SPEC-038, D3).
MAX_DIRECTORY_SECTOR_IDS = 50


class UserDirectoryQuery(BaseModel):
    """`listUserDirectory`: `propertyId` opcional, de 1 a 64 caracteres (SPEC-035), `search`
    opcional, de 2 a 100 caracteres, paginacao padrao 20, `excludeChatPermission` opcional,
    so com o prefixo `chat` (SPEC-023), e `sectorId` repetido, de 1 a 50, so com
    `propertyId` (SPEC-038).

    Validado por `_validate_list_query`, que entrega cada parametro como lista: so
    `sectorId` pode repetir.
    """

    model_config = ConfigDict(extra="forbid")

    sectorId: (
        Annotated[
            list[Annotated[str, StringConstraints(min_length=1, max_length=64)]],
            Field(min_length=1, max_length=MAX_DIRECTORY_SECTOR_IDS),
        ]
        | None
    ) = None

    @field_validator("propertyId", "search", "page", "pageSize", "excludeChatPermission", mode="before")
    @classmethod
    def _uma_vez(cls, value: object) -> object:
        # Parametro repetido e recusado, em vez de valer so o ultimo valor (ADR-011).
        if isinstance(value, list):
            if len(value) != 1:
                raise ValueError("Parametro repetido.")
            return value[0]
        return value

    propertyId: Annotated[PropertyId, StringConstraints(max_length=64)] | None = None
    search: (
        Annotated[
            str,
            StringConstraints(
                min_length=MIN_DIRECTORY_SEARCH_LENGTH, max_length=MAX_DIRECTORY_SEARCH_LENGTH
            ),
        ]
        | None
    ) = None
    page: Annotated[int, Field(ge=1, le=MAX_PAGE)] = 1
    pageSize: Annotated[int, Field(ge=1, le=MAX_PAGE_SIZE)] = 20
    # Tira da busca, antes da paginacao, quem tem o codigo sem escopo (SPEC-023, R9).
    excludeChatPermission: (
        Annotated[str, StringConstraints(max_length=150, pattern=CHAT_PERMISSION_CODE_PATTERN)]
        | None
    ) = None


class UserDirectoryLookupQuery(BaseModel):
    """`lookupUserDirectory`: `id` repetido, de 1 a 100 vezes contadas com os repetidos,
    cada um com ate 64 caracteres e sem caracteres de controle."""

    model_config = ConfigDict(extra="forbid")

    id: Annotated[
        list[Annotated[PropertyId, StringConstraints(max_length=MAX_USER_ID_LENGTH)]],
        Field(min_length=1, max_length=MAX_DIRECTORY_LOOKUP_IDS),
    ]


class IdentityByEmailQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: Annotated[str, StringConstraints(max_length=254, pattern=EMAIL_PATTERN)]


class AddressLookupQuery(BaseModel):
    """`lookupAddressByPostalCode`: CEP com 8 digitos, com ou sem hifen (ADR-027)."""

    model_config = ConfigDict(extra="forbid")

    postalCode: Annotated[str, StringConstraints(pattern=POSTAL_CODE_PATTERN)]


class NoQuery(BaseModel):
    """Rotas sem parametro de consulta: qualquer parametro e desconhecido."""

    model_config = ConfigDict(extra="forbid")


class PermissionCatalogItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: Annotated[str, StringConstraints(max_length=150, pattern=PERMISSION_CODE_PATTERN)]
    description: Annotated[str, StringConstraints(min_length=1)]
    allowedScopes: list[PermissionScope]
    # Opcional, verdadeiro quando ausente; so aceita `true` e `false` (SPEC-002, ADR-011).
    includedInAdmin: StrictBool = True

    @field_validator("allowedScopes")
    @classmethod
    def _unique_scopes(cls, value: list[PermissionScope]) -> list[PermissionScope]:
        if len(set(value)) != len(value):
            raise ValueError("Escopo repetido.")
        return value


class PermissionCatalogInput(BaseModel):
    """`PermissionCatalogInput` do contrato de Usuarios: o catalogo completo do servico."""

    model_config = ConfigDict(extra="forbid")

    permissions: list[PermissionCatalogItem]


class PrimaryManagerReplacementInput(BaseModel):
    """Item de `PrimaryManagerReplacements`: o novo principal de uma propriedade."""

    model_config = ConfigDict(extra="forbid")

    propertyId: Annotated[str, StringConstraints(min_length=1)]
    userId: Annotated[str, StringConstraints(min_length=1)]


_PRIMARY_MANAGERS = TypeAdapter(list[PrimaryManagerReplacementInput])


def _primary_managers(value: object) -> list[PrimaryManagerReplacementInput]:
    """Qualquer recusa no campo, inclusive nos itens, sai com `details.field` igual a
    `primaryManagers`, como no 400 do org-api; propriedade repetida e recusada (SPEC-013)."""

    try:
        items = _PRIMARY_MANAGERS.validate_python(value)
    except ValidationError:
        raise ValueError("primaryManagers invalido.") from None
    if len({item.propertyId for item in items}) != len(items):
        raise ValueError("Propriedade repetida.")
    return items


def refuse_null_primary_managers(value: object) -> object:
    """`primaryManagers: null` e recusado: o campo e uma lista e, sem escolha, e omitido.

    Validador `before` do campo, que so roda quando ele vem no corpo (ADR-011).
    """

    if value is None:
        raise ValueError("primaryManagers nao aceita nulo.")
    return value


# `PrimaryManagerReplacements` de `TransferInput` e `InactivationInput` (SPEC-013, FR-013).
PrimaryManagers = Annotated[
    list[PrimaryManagerReplacementInput], BeforeValidator(_primary_managers)
]


class InactivationInput(BaseModel):
    """`InactivationInput` do contrato de Usuarios: motivo obrigatorio, em texto livre, e o
    novo principal de cada propriedade em que o usuario e o principal (SPEC-013)."""

    model_config = ConfigDict(extra="forbid")

    # Motivo so com espacos conta como vazio.
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    primaryManagers: PrimaryManagers | None = None

    @field_validator("primaryManagers", mode="before")
    @classmethod
    def _sem_nulo(cls, value: object) -> object:
        return refuse_null_primary_managers(value)


class OfficialLinkInput(BaseModel):
    """`OfficialLink` do contrato: propriedade, setor e cargo, sempre completos."""

    model_config = ConfigDict(extra="forbid")

    propertyId: Annotated[str, StringConstraints(min_length=1, max_length=64)]
    sectorId: Annotated[str, StringConstraints(min_length=1, max_length=64)]
    jobTitleId: Annotated[str, StringConstraints(min_length=1, max_length=64)]


class InvitationInput(BaseModel):
    """`InvitationInput` do contrato: so e-mail, vinculo oficial e data de admissao.

    Senha, gestor, nome e qualquer outro campo sao recusados (ADR-011). O intervalo da
    data de admissao depende do dia atual e e conferido no servico.
    """

    model_config = ConfigDict(extra="forbid")

    # Normalizado como no login: sem espacos nas pontas e em minusculas.
    email: Annotated[
        str,
        StringConstraints(strip_whitespace=True, to_lower=True, max_length=254, pattern=EMAIL_PATTERN),
    ]
    officialLink: OfficialLinkInput
    admissionDate: date


class ReactivationInput(BaseModel):
    """`ReactivationInput` do contrato: so o novo vinculo oficial, completo (SPEC-016)."""

    model_config = ConfigDict(extra="forbid")

    officialLink: OfficialLinkInput


class PendingInvitationTargetInput(BaseModel):
    """`PendingInvitationTarget` do contrato: pelo menos um campo, e nenhum nulo."""

    model_config = ConfigDict(extra="forbid")

    propertyIds: (
        Annotated[list[PropertyId], Field(min_length=1, max_length=MAX_TARGET_PROPERTY_IDS)] | None
    ) = None
    sectorId: SectorId | None = None
    jobTitleId: JobTitleId | None = None

    @field_validator("propertyIds", "sectorId", "jobTitleId", mode="before")
    @classmethod
    def _sem_nulo(cls, value: object) -> object:
        # So roda no campo enviado: um nulo ignorado ampliaria o alvo.
        if value is None:
            raise ValueError("O campo nao aceita nulo.")
        return value

    @model_validator(mode="after")
    def _pelo_menos_um_campo(self) -> PendingInvitationTargetInput:
        if not self.model_fields_set:
            raise ValueError("Informe propertyIds, sectorId ou jobTitleId.")
        return self


class CancellationOriginInput(BaseModel):
    """`origin` de `PendingInvitationCancellationInput`."""

    model_config = ConfigDict(extra="forbid")

    operation: Literal[
        "inactivateProperty",
        "inactivateSector",
        "inactivateJobTitle",
        "replacePropertyTypeSectors",
        "replaceSectorJobTitles",
    ]
    resourceType: Literal["property", "sector", "job_title", "property_type"]
    resourceId: Annotated[PropertyId, StringConstraints(max_length=255)]


class PendingInvitationCancellationInput(BaseModel):
    """`PendingInvitationCancellationInput` do contrato de Usuarios (SPEC-010, FR-012)."""

    model_config = ConfigDict(extra="forbid")

    operationKey: Annotated[PropertyId, StringConstraints(max_length=64)]
    reason: CancellationReason
    origin: CancellationOriginInput
    targets: Annotated[
        list[PendingInvitationTargetInput],
        Field(min_length=1, max_length=MAX_CANCELLATION_TARGETS),
    ]


class RoleCodesInput(BaseModel):
    """`RoleCodesInput` do contrato de Usuarios: a lista completa, sem repeticao.

    A lista vazia passa aqui e e recusada no servico, com `details.field` igual a `roles`.
    """

    model_config = ConfigDict(extra="forbid")

    roles: list[Annotated[str, StringConstraints(pattern=ROLE_CODE_PATTERN)]]

    @field_validator("roles")
    @classmethod
    def _sem_repeticao(cls, value: list[str]) -> list[str]:
        if len(set(value)) != len(value):
            raise ValueError("Perfil repetido.")
        return value


class RoleInput(BaseModel):
    """`RoleInput` do contrato: codigo, nome e descricao opcional. Sem outros campos."""

    model_config = ConfigDict(extra="forbid")

    code: Annotated[str, StringConstraints(pattern=ROLE_CODE_PATTERN)]
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    description: str | None = None


class RoleUpdateInput(BaseModel):
    """`RoleUpdateInput` do contrato: nome e descricao. O codigo nao e aceito (nao muda)."""

    model_config = ConfigDict(extra="forbid")

    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    description: str | None = None


class RoleListQuery(BaseModel):
    """`listRoles`: paginacao padrao 20."""

    model_config = ConfigDict(extra="forbid")

    page: Annotated[int, Field(ge=1, le=MAX_PAGE)] = 1
    pageSize: Annotated[int, Field(ge=1, le=MAX_PAGE_SIZE)] = 20


class PermissionListQuery(BaseModel):
    """`listPermissions`: filtro `service` e `includeDiscontinued` (padrao `false`).

    O booleano so aceita `true` e `false`, sem as outras grafias do Pydantic (ADR-011).
    """

    model_config = ConfigDict(extra="forbid")

    service: (
        Annotated[str, StringConstraints(max_length=50, pattern=SERVICE_PREFIX_PATTERN)] | None
    ) = None
    includeDiscontinued: Literal["true", "false"] = "false"


class RolePermissionItem(BaseModel):
    """`Permission` do contrato: sem `scope`, irrestrita."""

    model_config = ConfigDict(extra="forbid")

    code: Annotated[str, StringConstraints(max_length=150, pattern=PERMISSION_CODE_PATTERN)]
    scope: PermissionScope | None = None

    @field_validator("scope", mode="before")
    @classmethod
    def _sem_nulo(cls, value: object) -> object:
        # O contrato nao aceita `scope: null`: a permissao irrestrita omite o campo. O
        # validador nao roda no padrao, so no valor recebido.
        if value is None:
            raise ValueError("Escopo nulo.")
        return value


class RolePermissionsInput(BaseModel):
    """`RolePermissionsInput` do contrato: a lista completa; vazia remove todas.

    O codigo repetido e a validacao contra o catalogo ficam no servico, que devolve o
    codigo recusado em `details.field`.
    """

    model_config = ConfigDict(extra="forbid")

    permissions: list[RolePermissionItem]
