---
tipo: adr
status: rascunho
identificador: ADR-017
decisao: proposto
modulo: estrutura-organizacional
area: arquitetura
atualizado_em: 2026-09-23
aprovado_por:
aprovado_em:
tags:
  - tipo/adr
  - status/rascunho
  - decisao/proposto
  - modulo/estrutura-organizacional
  - area/arquitetura
---

# ADR-017 — Presença multivalorada e vínculo atômico de setores

| Campo | Valor |
|---|---|
| Status | Proposto |
| Data | 2026-09-23 |
| Decisores | Eduardo Kipper |

## Contexto

O contrato anterior restringia um setor a hotéis ou a sedes, como se a presença fosse um valor único. Um mesmo setor pode existir nos dois tipos de propriedade. Também não havia contrato para manter os vínculos entre setor e propriedade.

## Decisão

### Presença derivada

`sector.presence` é uma **lista somente leitura**, sempre calculada a partir dos tipos das propriedades vinculadas ao setor.

- Removido o último vínculo com propriedades de um tipo, esse tipo sai da lista;
- um setor sem vínculo algum tem lista vazia, e isso é estado válido;
- não existe estado em que `presence` divirja dos vínculos, porque ela não é armazenada de forma independente.

### Substituição atômica dos vínculos

`PUT /properties/{id}/sectors` substitui **a lista completa** de `sectorIds` da propriedade, em uma única operação.

### Controle otimista de concorrência

A substituição da lista completa exige controle otimista, sob pena de duas atualizações simultâneas descartarem silenciosamente a alteração uma da outra:

| Elemento | Comportamento |
|---|---|
| `GET /properties/{id}` | Devolve o header `ETag` com a versão atual |
| `PUT /properties/{id}/sectors` | Exige o header `If-Match` com esse valor |
| Divergência entre `If-Match` e versão atual | HTTP 412 com `PRECONDITION_FAILED` |
| Ausência do header | HTTP 428 com `PRECONDITION_REQUIRED` |

A versão é uma **coluna inteira na propriedade, incrementada a cada escrita**, inclusive na substituição de setores. O `ETag` é esse valor.

O mesmo controle vale para `PUT /properties/{id}` e `POST /properties/{id}/inactivate`: duas telas abertas sobre a mesma propriedade não podem se sobrescrever, qualquer que seja a operação.

### Tratamento dos `sectorIds`

Falha total, sem aplicação parcial:

| Situação | Resultado |
|---|---|
| Id inexistente | HTTP 400, nada é aplicado |
| Id não autorizado | HTTP 403, nada é aplicado |
| Ids repetidos no envio | Tratados como conjunto, sem erro |

A atomicidade é o ponto: o estado final é exatamente o que o cliente enviou, ou nada muda. Duplicados não geram erro porque a intenção é inequívoca — a lista é um conjunto.

## Consequências

- Representa a realidade sem duplicar setores por tipo de propriedade;
- elimina por construção a inconsistência entre `presence` e vínculos;
- a atualização atômica simplifica o estado esperado pelo frontend, que envia o conjunto pretendido e não uma sequência de operações;
- a tela que esperava um valor único de presença precisa ser alterada;
- o cliente passa a enviar a lista completa ao atualizar, e não apenas a diferença;
- o cliente precisa guardar o `ETag` da leitura e tratar o HTTP 412 recarregando a propriedade antes de nova tentativa — é trabalho novo na interface, e é o que evita perda silenciosa;
- o backend precisa manter e incrementar a versão da propriedade em toda escrita, inclusive nas que alteram apenas vínculos;
- estender o controle a `PUT /properties/{id}` e à inativação amplia o escopo de implementação, e evita que a propriedade tenha dois regimes de concorrência;
- um setor sem vínculo algum continua existindo com lista vazia, o que a interface precisa saber exibir.

## Alternativas consideradas

Sobre a presença:

- **Um tipo de presença por setor:** rejeitada pela limitação funcional, já que um setor pode existir em hotéis e em sedes;
- **Presença derivada mas preservando o último valor conhecido:** rejeitada por permitir `presence` que não corresponde a vínculo nenhum;
- **Presença derivada e sobrescrevível manualmente:** rejeitada por reabrir a inconsistência que esta decisão fecha;
- **Recusar a remoção do último vínculo:** rejeitada por travar reorganizações legítimas em que o setor fica temporariamente sem propriedade.

Sobre os vínculos:

- **Rotas separadas de adicionar e remover:** rejeitada por facilitar estado parcial;
- **Última escrita vence:** rejeitada por aceitar a perda silenciosa de atualizações simultâneas;
- **Campo `expectedVersion` no corpo, com HTTP 409:** rejeitada por resolver o mesmo problema fora do mecanismo já previsto pelo HTTP.

Sobre a derivação da versão:

- **Hash do estado serializado:** preterida por exigir recálculo a cada leitura e por ser sensível à ordem de serialização dos campos;
- **`updated_at` como versão:** rejeitada porque duas escritas no mesmo instante de relógio podem gerar o mesmo valor, deixando passar a sobrescrita que o controle deveria impedir;
- **Controle apenas na substituição de setores:** rejeitada por deixar a edição do cadastro da propriedade com perda silenciosa.

Sobre os `sectorIds`:

- **Aplicação parcial, devolvendo os rejeitados:** rejeitada por produzir exatamente o estado parcial que motivou descartar as rotas de adicionar e remover;
- **Duplicado como erro explícito:** rejeitada por recusar uma requisição cuja intenção era clara;
- **Sempre HTTP 400, sem distinguir não autorizado:** preterida por dificultar o diagnóstico de quem tem permissão parcial.

## Critérios de revisão

Reavaliar o controle otimista se ele mostrar-se excessivo para operações de baixa concorrência, e reavaliar a substituição total se a lista de setores de uma propriedade crescer a ponto de tornar o envio completo custoso.

## Referências

- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), operação `replacePropertySectors` e esquema `Sector`;
- [Regras de negócio de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md), quanto a setores globais e vínculos Setor × Propriedade;
- [ADR-011 — Validação HTTP 400 segura e estrita](../../../docs/02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md);
- [ADR-019 — Respostas e erros de autorização](../../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md), origem dos códigos `PRECONDITION_FAILED` e `PRECONDITION_REQUIRED` no catálogo;
- [ADR-020 — Catálogo de cargos em rota própria](ADR-020-catalogo-cargos-rota-propria.md);
- [HLD geral do SURA, seção 5.3](../../../docs/02-arquitetura/hld/hld-geral-sura.md#53-microsserviços).

---

**Área:** [Arquitetura](../../../docs/00-governanca/areas/area-arquitetura.md) · **Módulo:** [Estrutura Organizacional](../../../docs/00-governanca/areas/modulo-estrutura-organizacional.md)
