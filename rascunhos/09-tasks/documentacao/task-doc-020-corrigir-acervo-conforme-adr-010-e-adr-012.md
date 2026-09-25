---
tipo: task
status: rascunho
identificador: TASK-DOC-020
modulo: autenticacao-e-acessos
area: documentacao
atualizado_em: 2026-09-23
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - area/documentacao
  - modulo/autenticacao-e-acessos
---

# TASK-DOC-020 — Corrigir o acervo conforme o ADR-010 e o ADR-012

## Objetivo

Corrigir os documentos que passaram a estar incorretos com a aprovação do ADR-008 a ADR-012, em especial o formato dos eventos de auditoria e o prefixo de versão interno.

## Contexto

Áreas de Arquitetura e Documentação. Três afirmações do acervo deixaram de valer:

| Documento | O que passou a estar errado |
|---|---|
| `RNF-AUD-09` | Registra `snake_case` em português e `PascalCase` em inglês para os eventos |
| [Seção 10 do HLD do módulo](../../../docs/03-modulos/autenticacao-e-acessos/hld-do-modulo.md#10-auditoria-e-observabilidade) | Mesmo formato de nomes e campos de evento |
| [Seção 5.4 do HLD geral](../../../docs/02-arquitetura/hld/hld-geral-sura.md#54-comunicação-entre-serviços) | Prevê versionamento interno iniciando por `/v1` |

Enquanto isso não for corrigido, o acervo orienta a escrever eventos e caminhos em um formato que os ADRs aprovados proíbem.

## Escopo

- Reescrever `RNF-AUD-09` com `camelCase` para nomes e campos de evento;
- reescrever a seção 10 do HLD do módulo de Autenticação e Acessos, incluindo a lista de eventos;
- reescrever a seção 5.4 do HLD geral para o prefixo único `/api/v1`;
- registrar na seção 5.2 do HLD geral que o WebSocket também usa o prefixo;
- registrar na seção 9 do HLD geral as categorias, os prazos e o arquivamento com Object Lock do ADR-008;
- registrar o Redis na arquitetura do HLD geral, hoje ausente, conforme o ADR-009;
- acrescentar ADR-008 a ADR-012 à tabela da seção 11 do HLD geral, com situação `Aceito`, e remover da seção 12 as pendências que eles resolvem;
- registrar os cinco ADRs no [mapa Área — Arquitetura](../../../docs/00-governanca/areas/area-arquitetura.md).

## Fora do escopo

- Contrato OpenAPI, tratado na [TASK-DOC-017](../../../docs/09-tasks/documentacao/task-doc-017-atualizar-contrato-openapi-autenticacao.md);
- correções decorrentes do ADR-005 e do ADR-007, tratadas na [TASK-DOC-019](task-doc-019-corrigir-hlds-conforme-adr-005-e-adr-007.md);
- conversão dos eventos no código, tratada na [TASK-AUTH-023](../../../docs/09-tasks/backend/task-auth-023-migrar-para-camelcase-e-api-v1.md).

## Regras e referências

- [ADR-008 — Retenção e integridade da auditoria](../../../docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md);
- [ADR-009 — Redis para limite de requisições e cache](../../../docs/02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md);
- [ADR-010 — camelCase nos contratos públicos](../../../docs/02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md);
- [ADR-011 — Validação HTTP 400 segura e estrita](../../../docs/02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md);
- [ADR-012 — Versionamento em /api/v1](../../../docs/02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md);
- [Guia para agentes de IA, seção 4](../../../docs/00-governanca/guia-para-agentes-de-ia.md#4-fonte-de-verdade-e-precedência), quanto à precedência do ADR sobre o HLD.

## Entregáveis

Versões atualizadas dos requisitos não funcionais, dos dois HLDs e do mapa de área, em `rascunhos/`, espelhando o caminho de destino.

## Critérios de aceite

- [ ] `RNF-AUD-09` descreve `camelCase` para nomes e campos de evento, sem menção a `snake_case` ou `PascalCase`.
- [ ] A seção 10 do HLD do módulo lista os eventos em `camelCase`.
- [ ] A seção 5.4 do HLD geral não menciona `/v1` interno e registra o prefixo único `/api/v1`.
- [ ] A seção 5.2 do HLD geral registra o prefixo na API WebSocket.
- [ ] A seção 9 do HLD geral registra as três categorias de retenção e o arquivamento com Object Lock.
- [ ] O Redis consta da arquitetura descrita no HLD geral.
- [ ] A tabela da seção 11 do HLD geral lista ADR-008 a ADR-012 como `Aceito`.
- [ ] A seção 12 do HLD geral não contém mais as pendências sobre retenção, imutabilidade e versionamento.
- [ ] O mapa Área — Arquitetura lista os cinco ADRs.
- [ ] Nenhum documento do acervo orienta a usar `snake_case` ou `PascalCase` em evento, nem `/v1` como prefixo interno.

## Pendências

Nenhuma.

---

**Área:** [Documentação](../../../docs/00-governanca/areas/area-documentacao.md) · **Módulo:** [Autenticação e Acessos](../../../docs/00-governanca/areas/modulo-autenticacao-e-acessos.md)
