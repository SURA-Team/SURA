"""Nome do cargo e da propriedade do vinculo oficial de cada pessoa (SPEC-013, research D10).

O Servico de Usuarios devolve so os identificadores do vinculo (`propertyId` e
`jobTitleId`) em `lookupUsersByIds` e em `listPropertyManagerCandidates`. Estrutura
Organizacional e dona do cargo e da propriedade e troca os identificadores pelos nomes no
proprio banco, numa leitura em lote de cada, sem chamada nova ao Servico de Usuarios.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from org_api.application.ports.job_title_repository import JobTitleRepository
from org_api.application.ports.property_repository import PropertyRepository


@dataclass(frozen=True, slots=True)
class OfficialLinkNames:
    """`jobTitleName` e `linkPropertyName`; cada um e None quando nao foi resolvido."""

    job_title_name: str | None = None
    link_property_name: str | None = None


# (propriedade, cargo) do vinculo oficial; cada um pode faltar.
OfficialLinkIds = tuple[str | None, str | None]


class OfficialLinkNameResolver:
    """Le em lote os nomes das propriedades e dos cargos dos vinculos informados."""

    def __init__(
        self,
        properties: PropertyRepository,
        job_titles: JobTitleRepository | None,
    ) -> None:
        self._properties = properties
        self._job_titles = job_titles

    def resolve(self, links: Mapping[str, OfficialLinkIds]) -> dict[str, OfficialLinkNames]:
        """Nomes por pessoa. Fica de fora quem nao tem vinculo e quem tem cargo e
        propriedade que nao estao no cadastro; com um so deles, o outro sai None."""

        property_ids = tuple(sorted({prop for prop, _ in links.values() if prop}))
        job_title_ids = tuple(sorted({job for _, job in links.values() if job}))
        properties = self._properties.get_by_ids(property_ids) if property_ids else {}
        job_titles = (
            self._job_titles.get_by_ids(job_title_ids)
            if job_title_ids and self._job_titles is not None
            else {}
        )

        resolved: dict[str, OfficialLinkNames] = {}
        for user_id, (property_id, job_title_id) in links.items():
            prop = properties.get(property_id) if property_id else None
            job_title = job_titles.get(job_title_id) if job_title_id else None
            names = OfficialLinkNames(
                job_title_name=job_title.data.name if job_title is not None else None,
                link_property_name=prop.data.name if prop is not None else None,
            )
            if names.job_title_name or names.link_property_name:
                resolved[user_id] = names

        return resolved
