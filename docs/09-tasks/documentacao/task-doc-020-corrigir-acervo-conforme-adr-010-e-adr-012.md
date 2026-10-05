---
tipo: task
status: aprovado
identificador: TASK-DOC-020
modulo: autenticacao-e-acessos
area: documentacao
atualizado_em: 2026-10-05
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-05
tags:
  - tipo/task
  - status/aprovado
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
| [Seção 10 do HLD do módulo](../../03-modulos/autenticacao-e-acessos/hld-do-modulo.md#10-auditoria-e-observabilidade) | Mesmo formato de nomes e campos de evento |
| [Seção 5.4 do HLD geral](../../02-arquitetura/hld/hld-geral-sura.md#54-comunicação-entre-serviços) | Prevê versionamento interno iniciando por `/v1` |

Enquanto isso não for corrigido, o acervo orienta a escrever eventos e caminhos em um formato que os ADRs aprovados proíbem.

## Escopo

- Reescrever `RNF-AUD-09` com `camelCase` para nomes e campos de evento;
- reescrever a seção 10 do HLD do módulo de Autenticação e Acessos, incluindo a lista de eventos;
- reescrever a seção 5.4 do HLD geral para o prefixo único `/api/v1`;
- registrar na seção 5.2 do HLD geral que o WebSocket também usa o prefixo;
- registrar na seção 9 do HLD geral as categorias, os prazos e o arquivamento com Object Lock do ADR-008;
- registrar o Redis na arquitetura do HLD geral, hoje ausente, conforme o ADR-009;
- acrescentar ADR-008 a ADR-012 à tabela da seção 11 do HLD geral, com situação `Aceito`, e remover da seção 12 as pendências que eles resolvem;
- registrar os cinco ADRs no [mapa Área — Arquitetura](../../00-governanca/areas/area-arquitetura.md).

## Fora do escopo

- Contrato OpenAPI, tratado na [TASK-DOC-017](../documentacao/task-doc-017-atualizar-contrato-openapi-autenticacao.md);
- correções decorrentes do ADR-005 e do ADR-007, tratadas na [TASK-DOC-019](task-doc-019-corrigir-hlds-conforme-adr-005-e-adr-007.md);
- conversão dos eventos no código, tratada na [TASK-AUTH-023](../backend/task-auth-023-migrar-para-camelcase-e-api-v1.md).

## Regras e referências

- [ADR-008 — Retenção e integridade da auditoria](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md);
- [ADR-009 — Redis para limite de requisições e cache](../../02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md);
- [ADR-010 — camelCase nos contratos públicos](../../02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md);
- [ADR-011 — Validação HTTP 400 segura e estrita](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md);
- [ADR-012 — Versionamento em /api/v1](../../02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md);
- [Guia para agentes de IA, seção 4](../../00-governanca/guia-para-agentes-de-ia.md#4-fonte-de-verdade-e-precedência), quanto à precedência do ADR sobre o HLD.

## Entregáveis

Versões atualizadas dos requisitos não funcionais, dos dois HLDs e do mapa de área, em `rascunhos/`, espelhando o caminho de destino.

## Critérios de aceite

- [x] `RNF-AUD-09` descreve `camelCase` para nomes e campos de evento, sem menção a `snake_case` ou `PascalCase`.
- [x] A seção 10 do HLD do módulo lista os eventos em `camelCase`.
- [x] A seção 5.4 do HLD geral não menciona `/v1` interno e registra o prefixo único `/api/v1`.
- [x] A seção 5.2 do HLD geral registra o prefixo na API WebSocket.
- [x] A seção 9 do HLD geral registra as três categorias de retenção e o arquivamento com Object Lock.
- [x] O Redis consta da arquitetura descrita no HLD geral.
- [x] A tabela da seção 11 do HLD geral lista ADR-008 a ADR-012 como `Aceito`.
- [x] A seção 12 do HLD geral não contém mais as pendências sobre retenção, imutabilidade e versionamento.
- [ ] O mapa Área — Arquitetura lista os cinco ADRs.
- [x] Nenhum documento do acervo orienta a usar `snake_case` ou `PascalCase` em evento, nem `/v1` como prefixo interno.

## Pendências

> **PENDENTE:** o critério do mapa Área — Arquitetura não pode ser cumprido. Os mapas de área e de módulo foram descontinuados, conforme a [seção 5.2 das Convenções do vault Obsidian](../../00-governanca/convencoes-do-vault-obsidian.md#52-navegação-por-área-e-por-módulo), e o arquivo `docs/00-governanca/areas/area-arquitetura.md` não existe. Definir se o critério será retirado da Task ou substituído por outra forma de registro.

---

**Área:** [Documentação](../../00-governanca/areas/area-documentacao.md) · **Módulo:** [Autenticação e Acessos](../../00-governanca/areas/modulo-autenticacao-e-acessos.md)
