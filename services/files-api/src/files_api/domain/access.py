"""Acesso as pastas e aos arquivos delas (SPEC-002; ADR-054).

Duas camadas: a permissao `files.*` diz o que a pessoa pode fazer, e o acesso a pasta
diz onde. A pessoa acessa a pasta por um destes caminhos, nesta ordem (ADR-054):

1. tem `files.folders.readAll` (Diretoria);
2. e responsavel da unidade dona: da propriedade, na pasta de hotel; do setor na
   propriedade, na pasta da sede. O responsavel da propriedade-sede nao acessa as
   pastas dos setores (FR-005);
3. tem concessao vigente na pasta por perfil, propriedade, setor na propriedade ou,
   como excecao, por pessoa;
4. e `admin` com acesso de emergencia vigente aberto por ele na pasta ou numa pasta acima
   dela (ADR-054, item 5, revisao de 2026-12-13).

As concessoes nao sao herdadas (FR-009); so a emergencia alcanca as subpastas. No arquivo com acesso proprio (`own`), as concessoes do
arquivo substituem as da pasta, e os caminhos 1, 2 e 4 continuam valendo.

A mesma regra tem uma traducao em SQL para listar e buscar (pesquisa, R4); os casos de
`tests/support/access_cases.py` conferem que as duas concordam.
"""

from __future__ import annotations

import unicodedata
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field, replace
from datetime import datetime
from enum import Enum

from files_api.domain.emergency_access import EmergencyAccess
from files_api.domain.file import FileAccessMode, FileRecord
from files_api.domain.folder import Folder, OwnerUnit

# Unico codigo de perfil que o servico conhece (ADR-013 e ADR-030): o `admin` nao acessa
# o conteudo das pastas pelo perfil e nao recebe concessao (ADR-054, item 5).
ADMIN_ROLE = "admin"

# Motivo da concessao individual e do acesso de emergencia (contrato de Arquivos).
MAX_REASON_LENGTH = 500


class InvalidReasonError(ValueError):
    """Motivo vazio, longo demais ou com caractere de controle (`details.field: reason`)."""


def normalize_reason(raw: str) -> str:
    reason = raw.strip()
    if not reason or len(reason) > MAX_REASON_LENGTH:
        raise InvalidReasonError
    if any(unicodedata.category(char) == "Cc" for char in reason):
        raise InvalidReasonError
    return reason


class GrantType(str, Enum):
    """Destino da concessao (`AccessGrantType`; ADR-054, item 3)."""

    ROLE = "role"
    PROPERTY = "property"
    PROPERTY_SECTOR = "propertySector"
    USER = "user"


class DenialReason(str, Enum):
    """O que falta, em `FOLDER_ACCESS_DENIED.details.reason` (ADR-019)."""

    FOLDER_ACCESS = "folderAccess"
    UNIT_MANAGER = "unitManager"
    ADMIN_ONLY = "adminOnly"
    OWNER_UNIT = "ownerUnit"


@dataclass(frozen=True, slots=True)
class AccessGrant:
    """Concessao da pasta ou, no acesso proprio, do arquivo (pesquisa, R9).

    Exatamente um entre `folder_id` e `file_id`. Retirada logica (`revoked_at`); a
    individual vale ate `expires_at`, conferido na consulta (T11).
    """

    grant_id: str
    grant_type: GrantType
    granted_by_id: str
    granted_at: datetime
    folder_id: str | None = None
    file_id: str | None = None
    role_code: str | None = None
    property_id: str | None = None
    sector_id: str | None = None
    user_id: str | None = None
    reason: str | None = None
    expires_at: datetime | None = None
    revoked_at: datetime | None = None
    revoked_by_id: str | None = None
    # Marcado pela rotina quando o vencimento vai para a auditoria (pesquisa, R5).
    expiry_recorded_at: datetime | None = None

    @property
    def is_individual(self) -> bool:
        return self.grant_type is GrantType.USER

    def is_expired(self, now: datetime) -> bool:
        """Individual depois de `expires_at`: nao da acesso e continua na lista."""

        return self.is_individual and self.expires_at is not None and self.expires_at <= now

    def is_active(self, now: datetime) -> bool:
        return self.revoked_at is None and not self.is_expired(now)

    def target(self) -> tuple[str, str | None, str | None, str | None, str | None]:
        """Tipo e valor: duas concessoes vigentes com o mesmo alvo sao repetidas (409)."""

        return (
            self.grant_type.value,
            self.role_code,
            self.property_id,
            self.sector_id,
            self.user_id,
        )

    def applies_to(self, context: AccessContext) -> bool:
        """A concessao alcanca a pessoa no momento da consulta (ADR-054, item 3)."""

        if self.grant_type is GrantType.ROLE:
            return self.role_code in context.roles
        if self.grant_type is GrantType.PROPERTY:
            return (
                context.official_property_id is not None
                and context.official_property_id == self.property_id
            )
        if self.grant_type is GrantType.PROPERTY_SECTOR:
            return (
                context.official_property_id is not None
                and context.official_property_id == self.property_id
                and context.official_sector_id == self.sector_id
            )
        return context.user_id is not None and context.user_id == self.user_id

    def depends_on_unknown_source(self, context: AccessContext) -> bool:
        """A fonte que confirmaria esta concessao nao respondeu (*fail closed*)."""

        if self.grant_type is GrantType.ROLE:
            return not context.roles_known
        if self.grant_type in (GrantType.PROPERTY, GrantType.PROPERTY_SECTOR):
            return not context.link_known
        return False

    def revoked(self, revoked_by_id: str, now: datetime) -> AccessGrant:
        return replace(self, revoked_at=now, revoked_by_id=revoked_by_id)

    def copied_to_file(
        self,
        grant_id: str,
        file_id: str,
        granted_by_id: str,
        now: datetime,
    ) -> AccessGrant:
        """Copia para o acesso proprio do arquivo (`DEC-080` q3; decisao M2 do plano).

        A individual mantem o motivo e a validade; quem fez a troca passa a ser quem
        concedeu.
        """

        return replace(
            self,
            grant_id=grant_id,
            folder_id=None,
            file_id=file_id,
            granted_by_id=granted_by_id,
            granted_at=now,
            revoked_at=None,
            revoked_by_id=None,
            expiry_recorded_at=None,
        )

    def expiry_recorded(self, now: datetime) -> AccessGrant:
        return replace(self, expiry_recorded_at=now)


@dataclass(frozen=True, slots=True)
class AccessContext:
    """Quem consulta, montado a cada pedido, sem cache (pesquisa, R1; ADR-054, item 8).

    `*_known` diz se a fonte respondeu: o que nao pode ser confirmado e negado
    (ADR-007), e a abertura direta responde 503 quando a negacao depende dela.
    """

    user_id: str | None
    has_read_all: bool = False
    roles: frozenset[str] = frozenset()
    official_property_id: str | None = None
    official_sector_id: str | None = None
    managed_properties: frozenset[str] = frozenset()
    managed_property_sectors: frozenset[tuple[str, str]] = frozenset()
    roles_known: bool = True
    link_known: bool = True
    managers_known: bool = True

    @property
    def is_admin(self) -> bool:
        return ADMIN_ROLE in self.roles

    @property
    def fully_known(self) -> bool:
        return self.roles_known and self.link_known and self.managers_known

    def manages(self, owner: OwnerUnit) -> bool:
        """Responsavel da unidade dona (ADR-054, item 2).

        Na pasta da sede, so o responsavel do setor na propriedade: o da propriedade-sede
        nao acessa as pastas dos setores (FR-005).
        """

        if owner.sector_id is not None:
            return (owner.property_id, owner.sector_id) in self.managed_property_sectors
        return owner.property_id in self.managed_properties


@dataclass(frozen=True, slots=True)
class AccessDecision:
    """Resultado da avaliacao.

    `unconfirmed`: negado porque uma fonte que poderia dar o acesso nao respondeu. Na
    abertura direta vira 503; na listagem, o item so nao aparece (pesquisa, R13).
    `emergency`: o acesso veio do acesso de emergencia, que vai para a auditoria.
    """

    allowed: bool
    reason: DenialReason | None = None
    unconfirmed: bool = False
    emergency: EmergencyAccess | None = None

    @classmethod
    def allow(cls, emergency: EmergencyAccess | None = None) -> AccessDecision:
        return cls(allowed=True, emergency=emergency)

    @classmethod
    def deny(cls, reason: DenialReason, unconfirmed: bool = False) -> AccessDecision:
        return cls(allowed=False, reason=reason, unconfirmed=unconfirmed)


@dataclass(frozen=True, slots=True)
class AccessEvaluator:
    """Regra unica de acesso a pasta e ao arquivo dela, sem banco nem HTTP (R4)."""

    now: datetime
    emergency_accesses: tuple[EmergencyAccess, ...] = field(default_factory=tuple)
    # Subpastas, em qualquer nivel, de cada pasta com emergencia aberta. Montado a cada
    # consulta: a subpasta criada durante a emergencia tambem entra.
    emergency_subfolders: Mapping[str, frozenset[str]] = field(default_factory=dict)

    def folder(self, context: AccessContext, folder: Folder, grants: Iterable[AccessGrant]) -> AccessDecision:
        """Acesso a pasta, pelas concessoes dela."""

        return self._evaluate(context, folder, tuple(grants))

    def file(
        self,
        context: AccessContext,
        folder: Folder,
        record: FileRecord,
        folder_grants: Iterable[AccessGrant],
        file_grants: Iterable[AccessGrant],
    ) -> AccessDecision:
        """Acesso ao arquivo da pasta: `own` usa as concessoes dele, `folder` as da pasta."""

        grants = file_grants if record.access_mode is FileAccessMode.OWN else folder_grants
        return self._evaluate(context, folder, tuple(grants))

    def can_manage(self, context: AccessContext, folder: Folder) -> bool:
        """Conceder e retirar: so os responsaveis da unidade dona (ADR-054, item 3).

        A Diretoria e o acesso de emergencia nao dao a gestao do acesso.
        """

        return context.manages(folder.owner)

    def active_emergency(self, context: AccessContext, folder: Folder) -> EmergencyAccess | None:
        """Emergencia vigente que alcanca a pasta; com mais de uma, a que termina por ultimo."""

        if not context.is_admin:
            return None
        return max(
            self._emergencies_reaching(context, folder),
            key=lambda emergency: emergency.expires_at,
            default=None,
        )

    def _emergencies_reaching(
        self, context: AccessContext, folder: Folder
    ) -> tuple[EmergencyAccess, ...]:
        """Vigentes, abertas pela pessoa na pasta ou numa pasta acima dela."""

        if context.user_id is None:
            return ()
        return tuple(
            emergency
            for emergency in self.emergency_accesses
            if emergency.opened_by_id == context.user_id
            and emergency.is_active(self.now)
            and (
                emergency.folder_id == folder.folder_id
                or folder.folder_id
                in self.emergency_subfolders.get(emergency.folder_id, frozenset())
            )
        )

    def _evaluate(
        self,
        context: AccessContext,
        folder: Folder,
        grants: tuple[AccessGrant, ...],
    ) -> AccessDecision:
        if context.has_read_all:
            return AccessDecision.allow()
        if context.manages(folder.owner):
            return AccessDecision.allow()

        active = [grant for grant in grants if grant.is_active(self.now)]
        if any(grant.applies_to(context) for grant in active):
            return AccessDecision.allow()

        emergency = self.active_emergency(context, folder)
        if emergency is not None:
            return AccessDecision.allow(emergency=emergency)

        return AccessDecision.deny(
            DenialReason.FOLDER_ACCESS,
            unconfirmed=self._unconfirmed(context, folder, active),
        )

    def _unconfirmed(
        self,
        context: AccessContext,
        folder: Folder,
        active: list[AccessGrant],
    ) -> bool:
        """A negacao dependeu de uma fonte que nao respondeu?

        Sem as responsabilidades, a pessoa poderia ser responsavel; sem os perfis, uma
        concessao por perfil ou a emergencia do `admin` poderiam valer; sem o vinculo,
        uma concessao por unidade poderia valer.
        """

        if not context.managers_known:
            return True
        if any(grant.depends_on_unknown_source(context) for grant in active):
            return True
        if not context.roles_known:
            return bool(self._emergencies_reaching(context, folder))
        return False
