---
tipo: task
status: rascunho
identificador: TASK-ORG-062
modulo: estrutura-organizacional
area: backend
atualizado_em: 2026-10-28
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-28
tags:
  - tipo/task
  - status/rascunho
  - area/backend
  - modulo/estrutura-organizacional
---

# TASK-ORG-062 — Preencher a coluna Propriedades no CSV de setores

## Objetivo

Corrigir `exportSectorsReport` para que a coluna Propriedades do CSV traga a quantidade de propriedades de cada setor, em vez de vir vazia.

## Contexto

Categoria: backend. Módulo: Estrutura Organizacional. Origem: levantamento de impactos da revisão de telas de 2026-10-28.

O contrato aprovado de Estrutura Organizacional define as colunas do relatório como Setor, Tipo, Presença, Propriedades, Colaboradores e Status, com exemplo `Recepção;Operacional;Hotéis, Sedes;24;700;Ativo`. Na `dev` do `SURA`, em 2026-10-28, `application/sector_service.py:575` grava `""` na coluna Propriedades de todas as linhas. É um defeito: o formato já está definido pelo contrato e pelo ADR-018, e não há decisão pendente.

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/org-api`
- **Branch de trabalho:** `backend/task-org-062-coluna-propriedades-no-csv-de-setores`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

- Preencher a coluna Propriedades de cada linha com o mesmo valor de `propertiesCount` do setor (schema `Sector`), no formato numérico do ADR-018;
- cobrir a coluna nos testes do relatório.

## Fora do escopo

- O filtro por propriedade e o relatório em tela, na TASK-ORG-061;
- as demais colunas, que já seguem o contrato;
- a tela de relatório, na TASK-ORG-040.

## Regras e referências

- [Contrato OpenAPI — Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), operação `exportSectorsReport` e schema `Sector` (`propertiesCount`);
- [ADR-018 — Exportação CSV direta e localizada](../../../docs/02-arquitetura/adrs/ADR-018-exportacao-csv-direta-localizada.md);
- [FEAT-ORG-003 — Cadastro e manutenção de setores e relatório do setor](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-003-cadastro-e-manutencao-de-setores.md).

## Requisitos técnicos

- O CSV continua sem envelope, em UTF-8 com marca de ordem de byte, separado por ponto e vírgula (ADR-018);
- a exportação continua gerando o evento de auditoria do ADR-018;
- teste de contrato do relatório valida a coluna Propriedades.

## Dependências

- Nenhuma Task bloqueante.
- **Destrava** a coluna Propriedades de [TASK-ORG-040](../../../docs/09-tasks/frontend/task-org-040-atualizar-o-relatorio-de-setores.md), contra a API real.

## Critérios de aceite

- [ ] Para cada linha do CSV, a coluna Propriedades traz o mesmo número que `getSector` devolve em `propertiesCount` para aquele setor.
- [ ] Nenhuma linha do CSV traz a coluna Propriedades vazia.
- [ ] Com filtros aplicados, a coluna Propriedades de cada linha não muda em relação ao relatório sem filtros.
- [ ] O teste de contrato do relatório falha se a coluna Propriedades vier vazia.

## Pendências

> **PENDENTE:** o contrato nomeia a coluna Propriedades, mas não diz em texto que ela é o `propertiesCount` do setor. O levantamento lê assim, e o exemplo do contrato é compatível. O autor desta Task deve confirmar essa leitura antes da aprovação.
