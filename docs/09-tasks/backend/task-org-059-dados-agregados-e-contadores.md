---
tipo: task
status: obsoleto
identificador: TASK-ORG-059
modulo:
  - estrutura-organizacional
  - usuarios
area: backend
atualizado_em: 2026-11-12
tags:
  - tipo/task
  - status/obsoleto
  - area/backend
  - modulo/estrutura-organizacional
  - modulo/usuarios
---

# TASK-ORG-059 — Disponibilizar os dados agregados e os contadores das telas

Substituída pela spec specs/011-contadores-das-telas/ (ADR-039).

## Objetivo

Disponibilizar, nas operações que a TASK-DOC-065 definir, os contadores e os dados agregados das telas revisadas aprovados para o MVP.

## Contexto

Categoria: backend. Módulos: Estrutura Organizacional e Usuários. Origem: levantamento de impactos da revisão de telas (Figma REVIEW TELAS, arquivo `3MlgOKlfzupVt9GX9dqxdw`) de 2026-10-28.

As telas exibem dados sem fonte nos contratos:

- avatares de colaboradores no card da propriedade;
- indicadores de Cargos (ativos, total, inativos e colaboradores), "N vinculados" por cargo e "Propriedades" do cargo;
- "Gestão por unidade", "Responsáveis por hotel" (gerente e equipe) e colaboradores por cargo do setor;
- quantidade de propriedades por tipo (VINC 03.1 e 14).

A TASK-DOC-065 decide quais entram no MVP e, para esses, o serviço de origem, a operação, o campo e o comportamento com o Serviço de Usuários indisponível.

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviços `services/org-api` e `services/users-api`
- **Branch de trabalho:** `backend/task-org-059-dados-agregados-e-contadores`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

Conforme decidido na TASK-DOC-065:

- cada contador ou dado agregado aprovado, na operação e no campo registrados nos contratos;
- cálculo no servidor, sem exigir do cliente uma chamada por item;
- comportamento definido para a indisponibilidade do serviço de origem.

## Fora do escopo

- Os dados não aprovados para o MVP;
- `Property.jobTitlesCount` e `Sector.collaboratorsCount`, já definidos no contrato;
- as telas que exibem os dados.

## Regras e referências

- [Contrato OpenAPI — Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml);
- [Contrato OpenAPI — Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml), operações `countPropertyUserLinks` e `countSectorUserLinks`;
- [FEAT-ORG-001 — Cadastro e manutenção de propriedades](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md), [FEAT-ORG-003 — Cadastro e manutenção de setores e relatório do setor](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-003-cadastro-e-manutencao-de-setores.md), [FEAT-ORG-005 — Catálogo de cargos e colaboradores do cargo](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-005-catalogo-de-cargos.md) e [FEAT-ORG-008 — Vínculos](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md);
- [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../../docs/02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md).

## Requisitos técnicos

- Respostas no envelope do contrato;
- consultas entre serviços com o padrão de timeout e circuit breaker já usado nas contagens de colaboradores;
- testes de contrato de cada campo ou operação nova.

## Dependências

- **Bloqueante:** TASK-DOC-065, com os contratos atualizados.
- **Destrava** a verificação contra a API real de:
  - [TASK-ORG-038](../../../docs/09-tasks/frontend/task-org-038-atualizar-o-detalhe-e-a-inativacao-do-setor.md);
  - [TASK-ORG-041](../../../docs/09-tasks/frontend/task-org-041-atualizar-a-lista-de-cargos.md);
  - [TASK-ORG-043](../../../docs/09-tasks/frontend/task-org-043-atualizar-o-detalhe-e-a-inativacao-do-cargo.md);
  - [TASK-ORG-046](../../../docs/09-tasks/frontend/task-org-046-atualizar-os-setores-do-tipo-de-propriedade-em-vinculos.md).

## Critérios de aceite

- [ ] Cada dado aprovado na TASK-DOC-065 está disponível na operação e no campo definidos no contrato.
- [ ] Para uma tela com N itens, o dado agregado é obtido sem uma chamada por item.
- [ ] Com o serviço de origem indisponível, o campo segue o comportamento definido na TASK-DOC-065, e a operação continua respondendo.
- [ ] Os testes de contrato cobrem cada dado aprovado, com o serviço de origem disponível e indisponível.

## Pendências

> **PENDENTE:** lista dos dados que entram no MVP, serviço de origem, operação, campo e comportamento com o serviço indisponível, a decidir na TASK-DOC-065.
