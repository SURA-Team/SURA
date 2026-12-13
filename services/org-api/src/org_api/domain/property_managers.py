"""Regras da lista de responsaveis da propriedade (SPEC-013, ADR-040).

A propriedade ativa tem de 1 a 5 responsaveis, com exatamente um principal
(`RN-ORG-31` a `RN-ORG-35`, FR-011). Um unico responsavel e sempre o principal
(`RN-ORG-35`), e o servidor nunca promove um adicional por conta propria (`RN-ORG-38`).
A propriedade inativa nao tem responsaveis (`RN-ORG-40`).

Os dados das pessoas ficam no Servico de Usuarios: aqui so o identificador do usuario
(principio III da constituicao, FR-007).
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime

# Sem inicio (item ainda nao gravado), o item vai antes dos que ja tem data.
_NO_START = datetime.min.replace(tzinfo=UTC)

# Limite de responsaveis por propriedade, igual ao do setor (`RN-ORG-42`, FR-011).
MAX_PROPERTY_MANAGERS = 5
MANAGERS_FIELD = "managers"


@dataclass(frozen=True, slots=True)
class PropertyManagerAssignment:
    """Responsavel da propriedade, principal ou adicional.

    Na entrada (cadastro, edicao e reativacao), `started_at` ainda nao existe, e
    `primary` falso tambem representa o `primary` omitido. Na lista gravada, `started_at`
    e o inicio da responsabilidade, e os adicionais seguem a ordem dele.
    """

    user_id: str
    primary: bool = False
    started_at: datetime | None = None


class PropertyManagersInvalidError(Exception):
    """Lista de responsaveis recusada (HTTP 400, `VALIDATION_ERROR`, sem o valor).

    `field` e o `details.field` da recusa: `managers` para a lista ou
    `managers[<posicao>].id` para um item (research D3).
    """

    def __init__(self, field: str = MANAGERS_FIELD) -> None:
        super().__init__(field)
        self.field = field


def item_field(position: int) -> str:
    """`details.field` de um item da lista, com a posicao contada a partir de zero."""

    return f"{MANAGERS_FIELD}[{position}].id"


def resolve_managers(
    requested: Sequence[PropertyManagerAssignment],
    current: Iterable[PropertyManagerAssignment],
    now: datetime,
) -> tuple[PropertyManagerAssignment, ...]:
    """Valida a lista informada e devolve a lista que sera gravada.

    As recusas seguem a ordem do research D3: lista vazia, mais de 5 itens, `id`
    repetido e, com dois ou mais itens, nenhum ou mais de um principal. A conferencia
    dos candidatos no Servico de Usuarios fica com o caso de uso.

    Quem ja era responsavel e continua mantem o inicio da responsabilidade; os novos
    comecam em `now`.
    """

    if not requested or len(requested) > MAX_PROPERTY_MANAGERS:
        raise PropertyManagersInvalidError

    seen: set[str] = set()
    for position, item in enumerate(requested):
        if item.user_id in seen:
            raise PropertyManagersInvalidError(item_field(position))
        seen.add(item.user_id)

    single = len(requested) == 1
    if not single and sum(1 for item in requested if item.primary) != 1:
        raise PropertyManagersInvalidError

    started = {manager.user_id: manager.started_at for manager in current}

    return order_managers(
        PropertyManagerAssignment(
            user_id=item.user_id,
            primary=single or item.primary,
            started_at=started.get(item.user_id) or now,
        )
        for item in requested
    )


def order_managers(
    managers: Iterable[PropertyManagerAssignment],
) -> tuple[PropertyManagerAssignment, ...]:
    """Principal primeiro; os adicionais pela ordem de inicio da responsabilidade.

    O identificador desempata quem comecou no mesmo instante, para que a ordem seja a
    mesma na memoria e no banco.
    """

    return tuple(
        sorted(
            managers,
            key=lambda manager: (
                not manager.primary,
                manager.started_at or _NO_START,
                manager.user_id,
            ),
        )
    )


def new_manager_positions(
    requested: Sequence[PropertyManagerAssignment],
    current: Iterable[PropertyManagerAssignment],
) -> tuple[tuple[int, str], ...]:
    """Posicao e usuario dos responsaveis que nao estavam na lista atual.

    So eles sao conferidos no Servico de Usuarios: quem ja era responsavel e continua nao
    e conferido de novo (research D3).
    """

    current_ids = {manager.user_id for manager in current}

    return tuple(
        (position, item.user_id)
        for position, item in enumerate(requested)
        if item.user_id not in current_ids
    )


def primary_manager(
    managers: Iterable[PropertyManagerAssignment],
) -> PropertyManagerAssignment | None:
    """O responsavel principal, ou None na lista vazia da propriedade inativa."""

    return next((manager for manager in managers if manager.primary), None)


def same_managers(
    left: Iterable[PropertyManagerAssignment],
    right: Iterable[PropertyManagerAssignment],
) -> bool:
    """Compara as listas pelo usuario e pelo papel, sem o inicio da responsabilidade."""

    return _roles(left) == _roles(right)


def _roles(managers: Iterable[PropertyManagerAssignment]) -> dict[str, bool]:
    return {manager.user_id: manager.primary for manager in managers}


REFERENCE_SOURCE_SECTOR = "sector"
REFERENCE_SOURCE_PROPERTY = "property"


@dataclass(frozen=True, slots=True)
class OrganizationalReference:
    """Referencia organizacional dos usuarios do setor na propriedade (`reference` de
    `getPropertySector`): a origem e o principal que vale (`RN-ORG-46` e `RN-ORG-48`)."""

    source: str
    manager_id: str | None


def organizational_reference(
    property_managers: Iterable[PropertyManagerAssignment],
    sector_managers: Iterable[PropertyManagerAssignment] = (),
) -> OrganizationalReference:
    """O principal do setor, quando ele tem responsavel especifico; senao, o principal da
    propriedade (`RN-ORG-46`). Com varios responsaveis na propriedade, vale so o principal
    (SPEC-013, cenario 4.1). As duas listas nao se misturam (`RN-ORG-52` e `RN-ORG-53`).

    Fica aqui para o `getPropertySector` da SPEC-009 usar em `reference.manager` (T042).
    """

    sector_primary = primary_manager(sector_managers)
    if sector_primary is not None:
        return OrganizationalReference(REFERENCE_SOURCE_SECTOR, sector_primary.user_id)

    property_primary = primary_manager(property_managers)

    return OrganizationalReference(
        REFERENCE_SOURCE_PROPERTY,
        property_primary.user_id if property_primary is not None else None,
    )
