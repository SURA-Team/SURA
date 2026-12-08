"""Consultas internas de propriedades e cargos por identificador (SPEC-022, ADR-042).

Atendem `lookupPropertiesByIds` e `lookupJobTitlesByIds`, chamadas pelo Servico de Chat
para mostrar a propriedade e o cargo dos colegas e o nome e a situacao do canal da
propriedade. Nao conferem permissao de usuario: o chamador e autenticado pelo token de
servico (ADR-031).

Devolvem os itens em qualquer situacao, ativa ou inativa, na ordem dos identificadores
informados; o repetido volta uma vez so, e o identificador sem cadastro fica de fora.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping

from org_api.application.ports.job_title_repository import JobTitleRepository
from org_api.application.ports.property_repository import PropertyRepository
from org_api.domain.job_title import JobTitle
from org_api.domain.property import Property

# Limite de identificadores por chamada, do parametro `LookupIds` do contrato.
LOOKUP_IDS_MAX = 100


class StructureLookupQueries:
    """Leitura em lote de propriedades e cargos, sem efeito colateral."""

    def __init__(
        self,
        properties: PropertyRepository,
        job_titles: JobTitleRepository,
    ) -> None:
        self._properties = properties
        self._job_titles = job_titles

    def lookup_properties(self, property_ids: Iterable[str]) -> tuple[Property, ...]:
        ids = _unique_in_order(property_ids)

        return _in_requested_order(ids, self._properties.get_by_ids(ids))

    def lookup_job_titles(self, job_title_ids: Iterable[str]) -> tuple[JobTitle, ...]:
        ids = _unique_in_order(job_title_ids)

        return _in_requested_order(ids, self._job_titles.get_by_ids(ids))


def _unique_in_order(ids: Iterable[str]) -> tuple[str, ...]:
    """Tira os repetidos, mantendo a posicao da primeira ocorrencia."""

    return tuple(dict.fromkeys(ids))


def _in_requested_order[ItemT](
    ids: tuple[str, ...], found: Mapping[str, ItemT]
) -> tuple[ItemT, ...]:
    return tuple(found[item_id] for item_id in ids if item_id in found)
