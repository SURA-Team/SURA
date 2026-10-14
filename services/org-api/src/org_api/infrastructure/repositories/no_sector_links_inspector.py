"""Consulta de vinculos do setor enquanto nenhuma fonte desses vinculos existe.

PENDENTE: nenhum dos vinculos de `RN-ORG-61` a `RN-ORG-64` pode ser consultado nesta
versao:

- o vinculo de setores ao tipo de propriedade (`replacePropertyTypeSectors`, ADR-017)
  ainda nao esta implementado, entao nenhum setor tem tipo de propriedade vinculado;
- o contrato de Usuarios nao tem operacao que conte usuarios ativos, convites pendentes
  ou responsabilidades ativas por setor, so por propriedade (`countPropertyUserLinks`).

Ate la, este adaptador informa que nao ha vinculos, e a inativacao nao e bloqueada por
eles. Quando as fontes existirem, um adaptador que as consulte substitui este.
"""

from __future__ import annotations

from org_api.application.ports.sector_link_inspector import SectorBlockingLinks


class NoSectorLinksInspector:
    """Adaptador sem fonte de vinculos."""

    def find_blocking_links(self, sector_id: str) -> SectorBlockingLinks:
        del sector_id

        return SectorBlockingLinks()
