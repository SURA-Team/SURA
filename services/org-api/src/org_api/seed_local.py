"""Carga inicial do ambiente local, com dados ficticios (TASK-INFRA-019).

Uso: `python -m org_api.seed_local`. Cria no `org-api` os cargos, setores e propriedades
que a carga local do `users-api` (`users_api.seed_local`) usa nos vinculos oficiais, com os
mesmos identificadores, e os vinculos entre eles: os setores no tipo `hotel` e os cargos
nos setores. Sem esses registros, o `users-api` recebe 404 ao buscar os nomes no `org-api`
e `listUsers` responde HTTP 503.

Recusa rodar fora de SURA_ENV=local e nao fica nas migrations, para nao chegar a outros
ambientes. Repetir nao duplica registros: o que ja existe com o mesmo identificador fica
como esta, e so os vinculos que faltam sao acrescentados ao fim da lista. A carga nao gera
historico (`NO_HISTORY`, SPEC-012): nao ha quem a tenha feito.
"""

from __future__ import annotations

import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from org_api.application.errors import (
    JobTitleAlreadyExistsError,
    PreconditionFailedError,
    PropertyAlreadyExistsError,
    SectorAlreadyExistsError,
    UnknownJobTitlesError,
    UnknownSectorsError,
)
from org_api.application.history_recorder import NO_HISTORY
from org_api.domain.job_title import (
    JobTitle,
    JobTitleData,
    format_job_title_code,
    normalize_job_title_name,
)
from org_api.domain.property import (
    Property,
    PropertyData,
    PropertyStatus,
    PropertyType,
    format_property_code,
)
from org_api.domain.sector import (
    Sector,
    SectorAlreadyInactiveError,
    SectorType,
    format_sector_code,
)
from org_api.domain.sector_name import normalize_sector_name
from org_api.infrastructure.database import (
    JOB_TITLE_CODE_SEQUENCE_NAME,
    PROPERTY_CODE_SEQUENCE_NAME,
    SECTOR_CODE_SEQUENCE_NAME,
    create_database_engine,
    create_session_factory,
)
from org_api.infrastructure.repositories import (
    PostgresCodeSequence,
    PostgresJobTitleRepository,
    PostgresPropertyRepository,
    PostgresPropertyTypeSectorRepository,
    PostgresSectorJobTitleRepository,
    PostgresSectorRepository,
)
from org_api.settings import OrgSettings, load_org_settings

# Os nomes levam "(carga local)" para nao colidir com o que a equipe cadastra pelo
# aplicativo: o nome do cargo e o do setor sao unicos (o do setor pela `RN-ORG-67`).
LOCAL_JOB_TITLES: tuple[tuple[str, str], ...] = (
    ("job-title-receptionist", "Recepcionista (carga local)"),
    ("job-title-cook", "Cozinheiro (carga local)"),
)

LOCAL_SECTORS: tuple[tuple[str, str, SectorType], ...] = (
    ("sector-reception", "Recepção (carga local)", SectorType.OPERATIONAL),
    ("sector-kitchen", "Cozinha (carga local)", SectorType.OPERATIONAL),
)


@dataclass(frozen=True, slots=True)
class LocalProperty:
    property_id: str
    name: str
    # CNPJ ficticio com digitos verificadores validos; e unico na tabela.
    document: str
    city: str
    zip_code: str
    address_line: str


LOCAL_PROPERTY_TYPE = PropertyType.HOTEL
LOCAL_STATE_CODE = "PR"

LOCAL_PROPERTIES: tuple[LocalProperty, ...] = (
    LocalProperty(
        "property-1",
        "Hotel Exemplo 1 (carga local)",
        "90000001000129",
        "Curitiba",
        "80000000",
        "Rua Exemplo, 1",
    ),
    LocalProperty(
        "property-2",
        "Hotel Exemplo 2 (carga local)",
        "90000002000173",
        "Curitiba",
        "80000000",
        "Rua Exemplo, 2",
    ),
)

# Setores das propriedades do tipo `hotel` (ADR-017) e cargos de cada setor (TASK-ORG-010),
# na combinacao dos vinculos oficiais da carga do `users-api`, que o convite confere.
LOCAL_PROPERTY_TYPE_SECTORS: tuple[str, ...] = ("sector-reception", "sector-kitchen")
LOCAL_SECTOR_JOB_TITLES: tuple[tuple[str, str], ...] = (
    ("sector-reception", "job-title-receptionist"),
    ("sector-kitchen", "job-title-cook"),
)


@dataclass(frozen=True, slots=True)
class CodeSequences:
    """Proximo numero do codigo interno de cada cadastro (`RN-ORG-02`, `RN-ORG-66`)."""

    property: Callable[[], int]
    sector: Callable[[], int]
    job_title: Callable[[], int]


@dataclass(slots=True)
class SeedResult:
    """Quantos registros e vinculos a carga incluiu, e os avisos do que ficou de fora."""

    job_titles: int = 0
    sectors: int = 0
    properties: int = 0
    links: int = 0
    warnings: list[str] = field(default_factory=list)

    def warn(self, message: str) -> None:
        self.warnings.append(message)
        print(f"Carga inicial local: {message}")


def seed_local_structure(
    settings: OrgSettings,
    session_factory: sessionmaker[Session],
    sequences: CodeSequences | None = None,
    now: datetime | None = None,
) -> SeedResult:
    """Inclui o que falta da carga ficticia. Um conflito vira aviso e nao derruba a carga."""

    if settings.sura_env != "local":
        raise RuntimeError("A carga inicial so roda com SURA_ENV=local.")

    sequences = sequences or _postgres_sequences(session_factory)
    now = now or datetime.now(UTC)
    result = SeedResult()

    _seed_job_titles(PostgresJobTitleRepository(session_factory), sequences, now, result)
    _seed_sectors(PostgresSectorRepository(session_factory), sequences, now, result)
    _seed_properties(PostgresPropertyRepository(session_factory), sequences, now, result)
    _seed_property_type_sectors(PostgresPropertyTypeSectorRepository(session_factory), result)
    _seed_sector_job_titles(PostgresSectorJobTitleRepository(session_factory), result)

    return result


def _seed_job_titles(
    repository: PostgresJobTitleRepository,
    sequences: CodeSequences,
    now: datetime,
    result: SeedResult,
) -> None:
    for job_title_id, name in LOCAL_JOB_TITLES:
        if repository.get_by_id(job_title_id) is not None:
            continue
        if repository.get_by_name_key(normalize_job_title_name(name)) is not None:
            result.warn(f"já existe outro cargo com o nome {name!r}; {job_title_id} não foi criado.")
            continue

        code = format_job_title_code(sequences.job_title())
        try:
            repository.save(
                JobTitle.new(job_title_id, code, JobTitleData(name=name), now), NO_HISTORY
            )
        except (JobTitleAlreadyExistsError, IntegrityError):
            result.warn(f"o cargo {job_title_id} não foi criado: nome ou código já usado.")
            continue
        result.job_titles += 1


def _seed_sectors(
    repository: PostgresSectorRepository,
    sequences: CodeSequences,
    now: datetime,
    result: SeedResult,
) -> None:
    for sector_id, name, sector_type in LOCAL_SECTORS:
        if repository.get_by_id(sector_id) is not None:
            continue
        if repository.get_by_normalized_name(normalize_sector_name(name)) is not None:
            result.warn(f"já existe outro setor com o nome {name!r}; {sector_id} não foi criado.")
            continue

        code = format_sector_code(sequences.sector())
        try:
            repository.save(Sector.new(sector_id, name, sector_type, now, code=code), NO_HISTORY)
        except (SectorAlreadyExistsError, IntegrityError):
            result.warn(f"o setor {sector_id} não foi criado: nome ou código já usado.")
            continue
        result.sectors += 1


def _seed_properties(
    repository: PostgresPropertyRepository,
    sequences: CodeSequences,
    now: datetime,
    result: SeedResult,
) -> None:
    for local in LOCAL_PROPERTIES:
        if repository.get_by_id(local.property_id) is not None:
            continue
        if repository.get_by_document(local.document) is not None:
            result.warn(
                f"já existe outra propriedade com o CNPJ {local.document}; "
                f"{local.property_id} não foi criada."
            )
            continue

        data = PropertyData(
            name=local.name,
            document=local.document,
            type=LOCAL_PROPERTY_TYPE,
            status=PropertyStatus.ACTIVE,
            state_code=LOCAL_STATE_CODE,
            city=local.city,
            zip_code=local.zip_code,
            address_line=local.address_line,
        )
        code = format_property_code(sequences.property())
        try:
            repository.save(
                Property(
                    property_id=local.property_id,
                    code=code,
                    data=data,
                    created_at=now,
                    updated_at=now,
                ),
                NO_HISTORY,
            )
        except PropertyAlreadyExistsError:
            result.warn(f"a propriedade {local.property_id} não foi criada: CNPJ ou código já usado.")
            continue
        result.properties += 1


def _seed_property_type_sectors(
    repository: PostgresPropertyTypeSectorRepository, result: SeedResult
) -> None:
    current = repository.get(LOCAL_PROPERTY_TYPE)
    missing = tuple(
        sector_id for sector_id in LOCAL_PROPERTY_TYPE_SECTORS if sector_id not in current.sector_ids
    )
    if not missing:
        return

    try:
        repository.replace(
            LOCAL_PROPERTY_TYPE, current.sector_ids + missing, current.version, NO_HISTORY
        )
    except (UnknownSectorsError, PreconditionFailedError):
        result.warn(
            f"os setores {', '.join(missing)} não foram vinculados ao tipo "
            f"{LOCAL_PROPERTY_TYPE.value}: algum setor da lista não existe ou está inativo."
        )
        return
    result.links += len(missing)


def _seed_sector_job_titles(
    repository: PostgresSectorJobTitleRepository, result: SeedResult
) -> None:
    for sector_id, job_title_id in LOCAL_SECTOR_JOB_TITLES:
        try:
            current = repository.get(sector_id)
            if job_title_id in current.job_title_ids:
                continue
            repository.replace(
                sector_id, current.job_title_ids + (job_title_id,), current.version, NO_HISTORY
            )
        except (
            SectorAlreadyInactiveError,
            UnknownJobTitlesError,
            PreconditionFailedError,
        ):
            result.warn(
                f"o cargo {job_title_id} não foi vinculado ao setor {sector_id}: "
                "o setor ou o cargo não existe ou está inativo."
            )
            continue
        result.links += 1


def _postgres_sequences(session_factory: sessionmaker[Session]) -> CodeSequences:
    return CodeSequences(
        property=PostgresCodeSequence(session_factory, PROPERTY_CODE_SEQUENCE_NAME).next_value,
        sector=PostgresCodeSequence(session_factory, SECTOR_CODE_SEQUENCE_NAME).next_value,
        job_title=PostgresCodeSequence(session_factory, JOB_TITLE_CODE_SEQUENCE_NAME).next_value,
    )


def main() -> int:
    settings = load_org_settings()
    factory = create_session_factory(create_database_engine(settings.database_url))
    result = seed_local_structure(settings, factory)
    print(
        "Carga inicial local: "
        f"{result.job_titles} cargo(s), {result.sectors} setor(es), "
        f"{result.properties} propriedade(s) e {result.links} vínculo(s) incluído(s)."
    )

    return 0


if __name__ == "__main__":
    sys.exit(main())
