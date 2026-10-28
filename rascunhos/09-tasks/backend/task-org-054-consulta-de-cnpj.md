---
tipo: task
status: rascunho
identificador: TASK-ORG-054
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

# TASK-ORG-054 — Implementar a consulta de CNPJ

## Objetivo

Implementar a consulta que sugere o nome da propriedade a partir do CNPJ, se a TASK-DOC-061 mantiver a funcionalidade, com o provedor, o contrato e o comportamento de falha decididos nela.

## Contexto

Categoria: backend. Módulo: Estrutura Organizacional. Origem: levantamento de impactos da revisão de telas (Figma REVIEW TELAS, arquivo `3MlgOKlfzupVt9GX9dqxdw`) de 2026-10-28.

O frame PROP 02.1 diz "Informe o CNPJ e preenchemos o nome". O contrato de Estrutura Organizacional não tem operação de consulta de CNPJ, nenhum documento aprovado define integração com provedor externo, e o ponto está PENDENTE na [TASK-ORG-030](../../../docs/09-tasks/frontend/task-org-030-atualizar-o-cadastro-de-propriedade.md).

A TASK-DOC-061 decide se a funcionalidade fica e, se ficar, propõe o ADR do provedor externo (custo, timeout, falhas e LGPD) e descreve a operação no contrato.

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/org-api`
- **Branch de trabalho:** `backend/task-org-054-consulta-de-cnpj`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

Conforme decidido na TASK-DOC-061 e no ADR correspondente, depois de aceito:

- operação de consulta de CNPJ descrita no contrato;
- cliente do provedor externo, com o timeout e o comportamento sem resposta definidos;
- comportamento no ambiente local definido na decisão.

## Fora do escopo

- A validação do dígito verificador do CNPJ, na TASK-ORG-055;
- o preenchimento do nome na tela, na TASK-ORG-030.

## Regras e referências

- [Contrato OpenAPI — Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml);
- [FEAT-ORG-001 — Cadastro e manutenção de propriedades](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md);
- [ADR-021 — Mocks de dependências entre serviços](../../../docs/02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md);
- [ADR-022 — Ambiente de desenvolvimento local](../../../docs/02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md).

## Requisitos técnicos

- Respostas no envelope do contrato;
- parâmetro desconhecido ou inválido recusado com HTTP 400 e `VALIDATION_ERROR` (ADR-011);
- testes de contrato da operação, com o provedor simulado.

## Dependências

- **Bloqueante:** TASK-DOC-061, com o ADR do provedor aceito e a operação no contrato.
- **Destrava** o ponto PENDENTE de CNPJ da [TASK-ORG-030](../../../docs/09-tasks/frontend/task-org-030-atualizar-o-cadastro-de-propriedade.md).

## Critérios de aceite

- [ ] A operação responde conforme o contrato definido na TASK-DOC-061, com o nome sugerido para um CNPJ encontrado.
- [ ] Timeout e falha do provedor produzem a resposta definida na TASK-DOC-061.
- [ ] No ambiente local, a operação funciona conforme a decisão, sem depender do provedor real.
- [ ] Os testes de contrato cobrem CNPJ encontrado, não encontrado, inválido e provedor indisponível.

## Pendências

> **PENDENTE:** manter ou remover a funcionalidade, a decidir na TASK-DOC-061. Se for removida, esta Task deve ser cancelada.

> **PENDENTE:** provedor, timeout, comportamento sem resposta e avaliação de LGPD, a registrar no ADR proposto pela TASK-DOC-061.
