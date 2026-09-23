---
tipo: adr
status: rascunho
identificador: ADR-010
decisao: proposto
area: arquitetura
atualizado_em: 2026-09-23
aprovado_por:
aprovado_em:
tags:
  - tipo/adr
  - status/rascunho
  - decisao/proposto
  - area/arquitetura
---

# ADR-010 — camelCase nos contratos públicos

| Campo | Valor |
|---|---|
| Status | Proposto |
| Data | 2026-09-23 |
| Decisores | Eduardo Kipper |

## Contexto

O `auth-api` implementado utiliza `PascalCase` em parâmetros, corpos e respostas, enquanto os serviços e as telas novas do aplicativo trabalham internamente com `camelCase`. Manter os dois padrões exigiria normalizadores específicos por recurso e aumentaria a chance de inconsistência.

Os eventos de auditoria estão em uma terceira situação: a [seção 10 do HLD do módulo de Autenticação e Acessos](../../../docs/03-modulos/autenticacao-e-acessos/hld-do-modulo.md#10-auditoria-e-observabilidade) e `RNF-AUD-09` registram `snake_case` em português para campos e `PascalCase` em inglês para nomes de evento. Quem cruza um log com uma resposta de API precisa traduzir mentalmente entre três convenções.

## Decisão

### Alcance

`camelCase` é a convenção única de nomes em todo JSON que trafega no SURA:

| Superfície | Convenção |
|---|---|
| Parâmetros, corpos e respostas dos contratos públicos | `camelCase` |
| APIs REST internas entre serviços | `camelCase` |
| Campos dos eventos de auditoria | `camelCase` |
| Nomes dos eventos de auditoria | `camelCase` |

Não há exceção por serviço, por superfície nem por tipo de documento.

### Migração

**Corte único, sem período de compatibilidade.** O `auth-api` passa a `camelCase` de uma vez, e o aplicativo acompanha na mesma entrega. Não há aceitação simultânea dos dois formatos, nem alias, nem prazo de convivência.

A migração é feita junto com a do prefixo de versão do [ADR-012](ADR-012-versionamento-publico-api-v1.md), em uma única alteração coordenada de backend e cliente.

## Consequências

- Elimina normalizadores por recurso no frontend e estabelece convenção única para os serviços que ainda serão escritos;
- reduz divergência entre mock e API real: como o mock é gerado do contrato, ele herda a convenção automaticamente;
- `RNF-AUD-09` e a seção 10 do HLD do módulo de Autenticação e Acessos passam a estar incorretos e precisam ser reescritos;
- os nomes de evento em `PascalCase` deixam de valer. Dois deles — `SessionActivityConfirmationRequested` e `SessionActivityConfirmed` — já foram descontinuados pelo [ADR-005](../../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md), e os demais precisam ser convertidos;
- o corte único exige implantar backend e aplicativo de forma coordenada: entre uma implantação e outra o sistema fica inconsistente, o que é aceitável enquanto não houver usuário em produção e deixa de ser assim que houver;
- eventos de auditoria já gravados permanecem no formato antigo. Consultas sobre a trilha histórica precisam considerar as duas convenções, e esse é o custo permanente do corte único;
- campos em português nos eventos passam a `camelCase` mantendo o idioma, como `dataHora`, salvo decisão posterior sobre idioma, que este ADR não trata.

## Alternativas consideradas

Sobre o alcance:

- **Manter `PascalCase` nos contratos:** rejeitada pelo custo recorrente de normalização no frontend;
- **Permitir padrão por serviço:** rejeitada por fragmentar o contrato público;
- **Aplicar `camelCase` apenas aos campos dos eventos, mantendo os nomes como estão:** rejeitada por manter duas convenções dentro do mesmo registro de auditoria;
- **Deixar os eventos fora do alcance, por serem internos:** rejeitada porque a divergência atinge exatamente quem cruza log com resposta de API durante uma apuração;
- **Decidir junto com o contrato de eventos, ainda não elaborado:** rejeitada por deixar o assunto aberto por tempo indeterminado.

Sobre a migração:

- **Compatibilidade por prazo definido:** preterida por exigir normalizadores temporários nos dois lados e um prazo a cobrar;
- **Rotas antigas como alias permanente:** rejeitada por carregar dois nomes para o mesmo campo desde o primeiro dia;
- **Migrar apenas quando surgir um segundo consumidor:** rejeitada por aumentar o custo da migração à medida que mais telas forem construídas sobre o padrão antigo.

## Critérios de revisão

Reavaliar a estratégia de corte único caso o SURA entre em produção antes da migração, situação em que a convivência temporária passa a ser necessária.

## Referências

- [Convenções dos contratos OpenAPI](../../../docs/04-contratos/openapi/README.md);
- [HLD do módulo de Autenticação e Acessos](../../../docs/03-modulos/autenticacao-e-acessos/hld-do-modulo.md), seções 7 e 10;
- [Requisitos não funcionais de Autenticação e Acessos](../../../docs/02-arquitetura/requisitos-nao-funcionais/autenticacao-e-acessos.md), `RNF-AUD-09`;
- [ADR-005 — Ciclo de vida dos tokens e sessões](../../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md);
- [ADR-008 — Retenção e integridade da auditoria](ADR-008-retencao-e-integridade-da-auditoria.md);
- [ADR-012 — Versionamento público em /api/v1](ADR-012-versionamento-publico-api-v1.md);
- [TASK-DOC-017 — Atualizar o contrato OpenAPI de Autenticação e Acessos](../../09-tasks/documentacao/task-doc-017-atualizar-contrato-openapi-autenticacao.md).

---

**Área:** [Arquitetura](../../../docs/00-governanca/areas/area-arquitetura.md)
