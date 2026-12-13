"""Casos de acesso comuns ao avaliador de dominio e ao predicado SQL (SPEC-002, pesquisa R4).

Cada caso descreve quem consulta, a pasta, as concessoes, os acessos de emergencia e, no
caso do arquivo, o modo e as concessoes proprias, com o resultado esperado. O teste
unitario do `AccessEvaluator` e o teste de integracao da paridade com o PostgreSQL
percorrem a mesma lista: se as duas traducoes da regra divergirem, um dos dois falha.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

from files_api.domain.access import AccessContext, AccessGrant, GrantType
from files_api.domain.emergency_access import EmergencyAccess
from files_api.domain.file import FileAccessMode
from files_api.domain.folder import Folder, OwnerUnit

NOW = datetime(2026, 12, 11, 12, 0, tzinfo=UTC)
CREATED_AT = NOW - timedelta(days=10)

HQ = "property-headquarters"
HOTEL = "property-hotel-centro"
OTHER_HOTEL = "property-hotel-praia"
FINANCE = "sector-finance"
HR = "sector-hr"

FINANCE_FOLDER = Folder(
    folder_id="folder-finance",
    name="Notas fiscais",
    owner=OwnerUnit(HQ, FINANCE),
    created_by_id="user-ana",
    created_at=CREATED_AT,
    updated_at=CREATED_AT,
)
HOTEL_FOLDER = Folder(
    folder_id="folder-hotel",
    name="Escalas",
    owner=OwnerUnit(HOTEL),
    created_by_id="user-gerente-hotel",
    created_at=CREATED_AT,
    updated_at=CREATED_AT,
)
# Arvore do Financeiro: subpasta e subpasta da subpasta, da mesma unidade (`DEC-080` q1).
FINANCE_SUBFOLDER = Folder(
    folder_id="folder-finance-2026",
    name="2026",
    owner=OwnerUnit(HQ, FINANCE),
    created_by_id="user-ana",
    created_at=CREATED_AT,
    updated_at=CREATED_AT,
    parent_id=FINANCE_FOLDER.folder_id,
)
FINANCE_DEEP_FOLDER = Folder(
    folder_id="folder-finance-2026-12",
    name="Dezembro",
    owner=OwnerUnit(HQ, FINANCE),
    created_by_id="user-ana",
    created_at=CREATED_AT,
    updated_at=CREATED_AT,
    parent_id=FINANCE_SUBFOLDER.folder_id,
)
# Unidade dona sem responsavel: ninguem a gerencia (caso de borda do `spec.md`).
ORPHAN_UNIT_FOLDER = Folder(
    folder_id="folder-sem-responsavel",
    name="Arquivo morto",
    owner=OwnerUnit(OTHER_HOTEL),
    created_by_id="user-antigo",
    created_at=CREATED_AT,
    updated_at=CREATED_AT,
)


# Da raiz para baixo: a pasta-mae vem antes da subpasta.
ALL_FOLDERS = (
    FINANCE_FOLDER,
    HOTEL_FOLDER,
    ORPHAN_UNIT_FOLDER,
    FINANCE_SUBFOLDER,
    FINANCE_DEEP_FOLDER,
)


def grant(grant_type: GrantType, grant_id: str = "grant-1", **fields: object) -> AccessGrant:
    return AccessGrant(
        grant_id=grant_id,
        grant_type=grant_type,
        granted_by_id="user-ana",
        granted_at=CREATED_AT,
        **fields,  # type: ignore[arg-type]
    )


def emergency(
    folder: Folder,
    opened_by_id: str = "user-admin",
    opened_at: datetime = NOW - timedelta(minutes=10),
) -> EmergencyAccess:
    return EmergencyAccess.open(
        emergency_id=f"emergency-{folder.folder_id}-{opened_by_id}",
        folder_id=folder.folder_id,
        opened_by_id=opened_by_id,
        reason="Correcao de arquivo corrompido",
        now=opened_at,
    )


def person(user_id: str = "user-carla", **fields: object) -> AccessContext:
    return AccessContext(user_id=user_id, **fields)  # type: ignore[arg-type]


ADMIN = person("user-admin", roles=frozenset({"admin"}))


@dataclass(frozen=True)
class AccessCase:
    """`file_mode` ausente: o caso e da pasta; presente: do arquivo da pasta."""

    name: str
    context: AccessContext
    folder: Folder
    expected: bool
    folder_grants: tuple[AccessGrant, ...] = ()
    emergencies: tuple[EmergencyAccess, ...] = ()
    file_mode: FileAccessMode | None = None
    file_grants: tuple[AccessGrant, ...] = field(default_factory=tuple)
    # Concessoes da pasta-mae: nunca valem para a subpasta (FR-009).
    parent_grants: tuple[AccessGrant, ...] = ()


ACCESS_CASES: tuple[AccessCase, ...] = (
    # Caminho 1: Diretoria (FR-004).
    AccessCase(
        "diretoria acessa a pasta de qualquer unidade",
        person("user-diretoria", has_read_all=True),
        FINANCE_FOLDER,
        True,
    ),
    # Caminho 2: responsavel da unidade dona (ADR-054, item 2).
    AccessCase(
        "responsavel do setor na sede acessa a pasta do setor",
        person("user-ana", managed_property_sectors=frozenset({(HQ, FINANCE)})),
        FINANCE_FOLDER,
        True,
    ),
    AccessCase(
        "responsavel da propriedade-sede nao acessa a pasta do setor (FR-005)",
        person("user-gerente-sede", managed_properties=frozenset({HQ})),
        FINANCE_FOLDER,
        False,
    ),
    AccessCase(
        "responsavel de outro setor da sede nao acessa (US2-c4)",
        person("user-rh", managed_property_sectors=frozenset({(HQ, HR)})),
        FINANCE_FOLDER,
        False,
    ),
    AccessCase(
        "responsavel do hotel acessa a pasta do hotel",
        person("user-gerente-hotel", managed_properties=frozenset({HOTEL})),
        HOTEL_FOLDER,
        True,
    ),
    # Caminho 3: concessoes (ADR-054, item 3).
    AccessCase(
        "concessao ao perfil vale para quem tem o perfil",
        person(roles=frozenset({"auditoria"})),
        FINANCE_FOLDER,
        True,
        folder_grants=(grant(GrantType.ROLE, role_code="auditoria"),),
    ),
    AccessCase(
        "concessao ao perfil nao vale para quem nao tem o perfil",
        person(roles=frozenset({"recepcao"})),
        FINANCE_FOLDER,
        False,
        folder_grants=(grant(GrantType.ROLE, role_code="auditoria"),),
    ),
    AccessCase(
        "concessao a propriedade vale para o vinculo oficial nela",
        person(official_property_id=HOTEL, official_sector_id="sector-reception"),
        FINANCE_FOLDER,
        True,
        folder_grants=(grant(GrantType.PROPERTY, property_id=HOTEL),),
    ),
    AccessCase(
        "concessao a propriedade nao vale para outra propriedade",
        person(official_property_id=OTHER_HOTEL),
        FINANCE_FOLDER,
        False,
        folder_grants=(grant(GrantType.PROPERTY, property_id=HOTEL),),
    ),
    AccessCase(
        "concessao ao setor na propriedade vale para quem esta nele",
        person(official_property_id=HQ, official_sector_id=HR),
        FINANCE_FOLDER,
        True,
        folder_grants=(grant(GrantType.PROPERTY_SECTOR, property_id=HQ, sector_id=HR),),
    ),
    AccessCase(
        "concessao ao setor na propriedade nao vale para outro setor",
        person(official_property_id=HQ, official_sector_id="sector-it"),
        FINANCE_FOLDER,
        False,
        folder_grants=(grant(GrantType.PROPERTY_SECTOR, property_id=HQ, sector_id=HR),),
    ),
    AccessCase(
        "concessao individual vigente da acesso",
        person("user-bruno"),
        FINANCE_FOLDER,
        True,
        folder_grants=(
            grant(
                GrantType.USER,
                user_id="user-bruno",
                reason="Auditoria externa",
                expires_at=NOW + timedelta(days=1),
            ),
        ),
    ),
    AccessCase(
        "concessao individual vencida nao da acesso, sem rotina (T11)",
        person("user-bruno"),
        FINANCE_FOLDER,
        False,
        folder_grants=(
            grant(
                GrantType.USER,
                user_id="user-bruno",
                reason="Auditoria externa",
                expires_at=NOW - timedelta(seconds=1),
            ),
        ),
    ),
    AccessCase(
        "concessao individual vence no instante de expiresAt",
        person("user-bruno"),
        FINANCE_FOLDER,
        False,
        folder_grants=(
            grant(
                GrantType.USER,
                user_id="user-bruno",
                reason="Auditoria externa",
                expires_at=NOW,
            ),
        ),
    ),
    AccessCase(
        "concessao retirada nao da acesso",
        person(roles=frozenset({"auditoria"})),
        FINANCE_FOLDER,
        False,
        folder_grants=(
            grant(
                GrantType.ROLE,
                role_code="auditoria",
                revoked_at=NOW - timedelta(minutes=1),
                revoked_by_id="user-ana",
            ),
        ),
    ),
    AccessCase(
        "pessoa com mais de um caminho acessa",
        person(
            "user-ana",
            roles=frozenset({"auditoria"}),
            managed_property_sectors=frozenset({(HQ, FINANCE)}),
        ),
        FINANCE_FOLDER,
        True,
        folder_grants=(grant(GrantType.ROLE, role_code="auditoria"),),
    ),
    # Caminho 4: emergencia do `admin` (ADR-054, item 5).
    AccessCase(
        "admin sem emergencia nao acessa (SC-005)",
        ADMIN,
        FINANCE_FOLDER,
        False,
    ),
    AccessCase(
        "admin com emergencia vigente acessa",
        ADMIN,
        FINANCE_FOLDER,
        True,
        emergencies=(emergency(FINANCE_FOLDER),),
    ),
    AccessCase(
        "admin com emergencia vencida nao acessa (FR-015)",
        ADMIN,
        FINANCE_FOLDER,
        False,
        emergencies=(emergency(FINANCE_FOLDER, opened_at=NOW - timedelta(hours=1)),),
    ),
    AccessCase(
        "emergencia de outro admin nao vale",
        ADMIN,
        FINANCE_FOLDER,
        False,
        emergencies=(emergency(FINANCE_FOLDER, opened_by_id="user-admin-2"),),
    ),
    AccessCase(
        "emergencia de outra pasta nao vale",
        ADMIN,
        FINANCE_FOLDER,
        False,
        emergencies=(emergency(HOTEL_FOLDER),),
    ),
    AccessCase(
        "quem nao e admin nao usa a emergencia que abriu antes de perder o perfil",
        person("user-admin"),
        FINANCE_FOLDER,
        False,
        emergencies=(emergency(FINANCE_FOLDER),),
    ),
    # A emergencia alcanca as subpastas (ADR-054, item 5, revisao de 2026-12-13).
    AccessCase(
        "emergencia da pasta vale para a subpasta",
        ADMIN,
        FINANCE_SUBFOLDER,
        True,
        emergencies=(emergency(FINANCE_FOLDER),),
    ),
    AccessCase(
        "emergencia da pasta vale para a subpasta da subpasta",
        ADMIN,
        FINANCE_DEEP_FOLDER,
        True,
        emergencies=(emergency(FINANCE_FOLDER),),
    ),
    AccessCase(
        "emergencia da subpasta nao vale para a pasta-mae",
        ADMIN,
        FINANCE_FOLDER,
        False,
        emergencies=(emergency(FINANCE_SUBFOLDER),),
    ),
    AccessCase(
        "emergencia vencida da pasta nao vale para a subpasta",
        ADMIN,
        FINANCE_SUBFOLDER,
        False,
        emergencies=(emergency(FINANCE_FOLDER, opened_at=NOW - timedelta(hours=1)),),
    ),
    AccessCase(
        "emergencia de outro admin na pasta nao vale para a subpasta",
        ADMIN,
        FINANCE_SUBFOLDER,
        False,
        emergencies=(emergency(FINANCE_FOLDER, opened_by_id="user-admin-2"),),
    ),
    AccessCase(
        "emergencia da pasta vale para o arquivo com acesso proprio da subpasta",
        ADMIN,
        FINANCE_SUBFOLDER,
        True,
        emergencies=(emergency(FINANCE_FOLDER),),
        file_mode=FileAccessMode.OWN,
    ),
    AccessCase(
        "concessao da pasta nao vale para a subpasta (FR-009)",
        person(roles=frozenset({"auditoria"})),
        FINANCE_SUBFOLDER,
        False,
        parent_grants=(grant(GrantType.ROLE, role_code="auditoria"),),
    ),
    # Unidade dona sem responsavel: so a Diretoria e a emergencia.
    AccessCase(
        "pasta sem responsavel: colaborador comum nao acessa",
        person(official_property_id=OTHER_HOTEL),
        ORPHAN_UNIT_FOLDER,
        False,
    ),
    AccessCase(
        "pasta sem responsavel: Diretoria acessa",
        person("user-diretoria", has_read_all=True),
        ORPHAN_UNIT_FOLDER,
        True,
    ),
    AccessCase(
        "pasta sem responsavel: admin com emergencia acessa",
        ADMIN,
        ORPHAN_UNIT_FOLDER,
        True,
        emergencies=(emergency(ORPHAN_UNIT_FOLDER),),
    ),
    # Arquivo da pasta (FR-014).
    AccessCase(
        "arquivo que segue a pasta usa as concessoes da pasta",
        person(roles=frozenset({"auditoria"})),
        FINANCE_FOLDER,
        True,
        folder_grants=(grant(GrantType.ROLE, role_code="auditoria"),),
        file_mode=FileAccessMode.FOLDER,
    ),
    AccessCase(
        "arquivo com acesso proprio ignora as concessoes da pasta",
        person(roles=frozenset({"auditoria"})),
        FINANCE_FOLDER,
        False,
        folder_grants=(grant(GrantType.ROLE, role_code="auditoria"),),
        file_mode=FileAccessMode.OWN,
    ),
    AccessCase(
        "arquivo com acesso proprio usa as concessoes dele",
        person("user-bruno"),
        FINANCE_FOLDER,
        True,
        file_mode=FileAccessMode.OWN,
        file_grants=(
            grant(
                GrantType.USER,
                grant_id="grant-file-1",
                user_id="user-bruno",
                reason="Revisao do contrato",
                expires_at=NOW + timedelta(days=2),
            ),
        ),
    ),
    AccessCase(
        "responsavel acessa o arquivo com acesso proprio",
        person("user-ana", managed_property_sectors=frozenset({(HQ, FINANCE)})),
        FINANCE_FOLDER,
        True,
        file_mode=FileAccessMode.OWN,
    ),
    AccessCase(
        "Diretoria acessa o arquivo com acesso proprio",
        person("user-diretoria", has_read_all=True),
        FINANCE_FOLDER,
        True,
        file_mode=FileAccessMode.OWN,
    ),
    AccessCase(
        "emergencia vale para o arquivo com acesso proprio",
        ADMIN,
        FINANCE_FOLDER,
        True,
        emergencies=(emergency(FINANCE_FOLDER),),
        file_mode=FileAccessMode.OWN,
    ),
)
