---
tipo: adr
status: em-revisao
identificador: ADR-017
decisao: proposto
modulo: estrutura-organizacional
area: arquitetura
atualizado_em: 2026-09-22
aprovado_por:
aprovado_em:
tags:
  - tipo/adr
  - status/em-revisao
  - decisao/proposto
  - modulo/estrutura-organizacional
  - area/arquitetura
---

# ADR-017 — Presença multivalorada e vínculo atômico de setores

| Campo | Valor |
|---|---|
| Status | Proposto |
| Data | 2026-09-22 |
| Decisores | Tech Lead, produto e backend |

## Contexto

O contrato anterior restringia um setor a hotéis ou sedes. Um setor pode existir nos dois tipos de propriedade. Também não havia contrato para manter os vínculos.

## Decisão

`sector.presence` será uma lista derivada dos tipos de propriedades vinculadas. `PUT /properties/{id}/sectors` substituirá atomicamente a lista completa de `sectorIds` da propriedade.

A substituição da lista completa exige controle otimista de concorrência, sob pena de duas atualizações simultâneas descartarem silenciosamente a alteração uma da outra. O controle será feito por `ETag` e `If-Match`:

- `GET /properties/{id}` devolve o header `ETag` com a versão atual da propriedade;
- `PUT /properties/{id}/sectors` exige o header `If-Match` com esse valor;
- a divergência entre o `If-Match` e a versão atual retorna HTTP 412 com o código `PRECONDITION_FAILED`;
- a ausência do header retorna HTTP 428 com o código `PRECONDITION_REQUIRED`.

### Itens ainda não decididos

> **PENDENTE:** aprovar a decisão proposta acima.

> **PENDENTE:** definir como a versão da propriedade é derivada e se o mesmo controle se aplica a `PUT /properties/{id}` e a `POST /properties/{id}/inactivate`.

> **PENDENTE:** confirmar que `sector.presence` é somente leitura e definir o comportamento quando o último vínculo de um tipo de propriedade for removido.

> **PENDENTE:** definir o comportamento quando a lista enviada contiver `sectorIds` inexistentes, duplicados ou não autorizados.

> **PENDENTE:** conciliar com as [regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md), que tratam setores globais e vínculos Setor × Propriedade. O módulo ainda não possui Overview nem HLD em `docs/03-modulos/`, onde o efeito desta decisão deve ser registrado.

## Consequências

### Positivas

- Representa a realidade sem duplicar setores;
- evita inconsistência entre `presence` e vínculos;
- atualização atômica simplifica o estado esperado pelo frontend.

### Negativas e riscos

- Exige alterar a tela que esperava um único valor;
- o cliente deve enviar a lista completa ao atualizar;
- o cliente precisa guardar o `ETag` da leitura e tratar o HTTP 412 recarregando a propriedade antes de nova tentativa;
- o backend precisa manter e versionar o estado da propriedade para gerar o `ETag`.

## Alternativas consideradas

- **Um tipo de presença por setor:** rejeitada pela limitação funcional;
- **Rotas separadas de adicionar e remover:** rejeitada por facilitar estado parcial;
- **Campo `expectedVersion` no corpo, com HTTP 409:** rejeitada por resolver o mesmo problema fora do mecanismo já previsto pelo HTTP;
- **Última escrita vence:** rejeitada por aceitar a perda silenciosa de atualizações simultâneas.

## Referências

- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), operação `replacePropertySectors` e esquema `Sector` (contrato de API do SURA 1.0.0, seções 6.10 e 7.1);
- [ADR-020 — Catálogo de cargos em rota própria](ADR-020-catalogo-cargos-rota-propria.md);
- [HLD geral do SURA, seção 5.3](../hld/hld-geral-sura.md#53-microsserviços)

---

**Área:** [Arquitetura](../../00-governanca/areas/area-arquitetura.md) · **Módulo:** [Estrutura Organizacional](../../00-governanca/areas/modulo-estrutura-organizacional.md)
