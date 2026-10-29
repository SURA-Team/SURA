---
tipo: task
status: aprovado
identificador: TASK-ORG-061
modulo: estrutura-organizacional
area: backend
atualizado_em: 2026-10-28
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-28
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/estrutura-organizacional
---

# TASK-ORG-061 — Implementar o filtro por propriedade e o relatório de setores decididos

## Objetivo

Implementar no `org-api` o filtro de setores por propriedade e as mudanças no relatório de setores, se a TASK-DOC-067 os aprovar.

## Contexto

Categoria: backend. Módulo: Estrutura Organizacional. Origem: levantamento de impactos da revisão de telas (Figma REVIEW TELAS, arquivo `3MlgOKlfzupVt9GX9dqxdw`) de 2026-10-28.

- O frame SET 01.9 tem o filtro "Propriedade", que `listSectors` e `exportSectorsReport` não aceitam.
- A tela SET 05, de relatório, conflita com a decisão de 08/10 e com o ADR-018 (CSV direto); "data de atualização" e geração assíncrona não têm fonte.

A TASK-DOC-067 decide se o filtro entra no contrato e se o relatório continua como CSV direto ou passa a ser tela com geração assíncrona.

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/org-api`
- **Branch de trabalho:** `backend/task-org-061-filtro-por-propriedade-e-relatorio-de-setores`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

Conforme decidido na TASK-DOC-067:

- parâmetro de filtro por propriedade em `listSectors` e `exportSectorsReport`, com a semântica registrada no contrato;
- se aprovado o relatório em tela, as operações de geração e de consulta, com a data de atualização, conforme o contrato e a nova versão do ADR-018.

## Fora do escopo

- A coluna Propriedades vazia no CSV atual, na TASK-ORG-062;
- os cargos no cadastro de setor;
- as telas de lista e de relatório, nas TASK-ORG-036 e TASK-ORG-040.

## Regras e referências

- [Contrato OpenAPI — Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), operações `listSectors` e `exportSectorsReport`;
- [ADR-018 — Exportação CSV direta e localizada](../../../docs/02-arquitetura/adrs/ADR-018-exportacao-csv-direta-localizada.md);
- [FEAT-ORG-003 — Cadastro e manutenção de setores e relatório do setor](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-003-cadastro-e-manutencao-de-setores.md);
- [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../../docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md).

## Requisitos técnicos

- Respostas no envelope do contrato; o CSV, sem envelope, como define o ADR-018;
- parâmetro desconhecido ou inválido recusado com HTTP 400 e `VALIDATION_ERROR` (ADR-011);
- cada exportação gera evento de auditoria com usuário, instante, filtros e quantidade de linhas (ADR-018);
- testes de contrato das operações alteradas.

## Dependências

- **Bloqueante:** TASK-DOC-067, com o contrato e, se mudar, o ADR-018 atualizados.
- **Destrava** a verificação contra a API real de [TASK-ORG-036](../../../docs/09-tasks/frontend/task-org-036-atualizar-a-lista-de-setores.md) e [TASK-ORG-040](../../../docs/09-tasks/frontend/task-org-040-atualizar-o-relatorio-de-setores.md).

## Critérios de aceite

- [ ] Se aprovado o filtro, `listSectors` com o parâmetro de propriedade devolve só os setores que atendem à semântica do contrato, com `totalItems` do resultado filtrado.
- [ ] Se aprovado o filtro, `exportSectorsReport` aceita o mesmo parâmetro e exporta as mesmas linhas da listagem filtrada.
- [ ] Se aprovado o relatório em tela, a geração e a consulta respondem conforme o contrato, com a data de atualização.
- [ ] Propriedade inexistente no filtro produz a resposta definida no contrato.
- [ ] Os testes de contrato cobrem o filtro e, se aprovado, o relatório em tela.

## Pendências

> **PENDENTE:** inclusão do filtro por propriedade no contrato e formato do relatório (CSV direto ou tela com geração assíncrona), a decidir na TASK-DOC-067. Se nada for aprovado, esta Task deve ser cancelada.

> **PENDENTE:** semântica do filtro por propriedade (quais setores uma propriedade "tem", dado que o ADR-017 vincula setores ao tipo), a registrar no contrato pela TASK-DOC-067.
