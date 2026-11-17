---
tipo: task
status: aprovado
identificador: TASK-DOC-069
modulo:
  - usuarios
  - estrutura-organizacional
area: documentacao
atualizado_em: 2026-11-16
tags:
  - tipo/task
  - status/aprovado
  - area/documentacao
  - modulo/usuarios
  - modulo/estrutura-organizacional
---

# TASK-DOC-069 — Decidir a transferência em lote e a cardinalidade do vínculo do colaborador

## Objetivo

Levar a Produto as decisões sobre transferência em lote, tratamento de convites na transferência, transferência imediata ou com aceite e cardinalidade do vínculo do colaborador, e registrá-las nas regras, na Feature Spec e no contrato de Usuários, para destravar a [TASK-ORG-034](../../../docs/09-tasks/frontend/task-org-034-atualizar-colaboradores-vinculados-e-transferencia.md).

## Contexto

Categoria: documentação. Módulos: Usuários e Estrutura Organizacional. Origem: levantamento de impactos da revisão de telas de 2026-10-28, página REVIEW TELAS do Figma, [seção PROPRIEDADES → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-7492), frames de colaboradores vinculados e transferência citados na TASK-ORG-034.

- A TASK-ORG-034 prevê seleção múltipla com destino único, mas o [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml) só tem `transferUser`, individual.
- A mesma Task inclui "convite pendente", enquanto a `RN-ORG-58` e a [FEAT-USER-012 — Convite de funcionário](../../../docs/03-modulos/usuarios/features/feat-user-012-convite-de-funcionario.md) dizem que o convite é cancelado, não transferido.
- As `RN-USER-33`, `RN-USER-34`, `RN-USER-50` e `RN-USER-51` (aceite pelo destino) contrariam o `transferUser` imediato, implementado na [TASK-USER-017](../../../docs/09-tasks/backend/task-user-017-transferir-usuario.md). A especificação de Usuários registra a transferência com aceite como `posterior`.
- A cardinalidade do vínculo (único ou múltiplo) está em aberto: o [Modelo de dados conceitual inicial](../../../docs/02-arquitetura/diagramas/modelo-de-dados-conceitual-inicial.md) (status: em revisão) lista múltiplos vínculos, e o `users-api` usa `user_official_links` com PK `user_id`, um vínculo por usuário.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-069-transferencia-em-lote-e-vinculo`
- **Branch base:** `main`
- **Responsável:** definido na tarefa do Suricato

## Escopo

- Levar a Produto as quatro questões do contexto e obter a decisão de cada uma;
- registrar as decisões, com quem decidiu e a data, nas [Regras de negócio de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão), que contêm as RN-USER, descontinuando as regras conflitantes sem reutilizar identificadores;
- registrar a transferência em lote e o tratamento de convites na [FEAT-USER-005 — Transferência de usuário](../../../docs/03-modulos/usuarios/features/feat-user-005-transferencia-de-usuario.md) e no contrato de Usuários;
- registrar a cardinalidade do vínculo no [Overview de Usuários](../../../docs/03-modulos/usuarios/README.md).

Os documentos são alterados no próprio arquivo, em `docs/`, num PR em rascunho, conforme o ADR-032.

## Fora do escopo

- A implementação da transferência em lote, na TASK-USER-030;
- a revisão do Modelo de dados, na TASK-DOC-049, que usa a cardinalidade decidida aqui;
- alterações visuais.

## Regras e referências

- [Regras de negócio de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão): `RN-ORG-58`, `RN-USER-33`, `RN-USER-34`, `RN-USER-50` e `RN-USER-51`;
- [FEAT-USER-005 — Transferência de usuário](../../../docs/03-modulos/usuarios/features/feat-user-005-transferencia-de-usuario.md);
- [FEAT-USER-012 — Convite de funcionário](../../../docs/03-modulos/usuarios/features/feat-user-012-convite-de-funcionario.md);
- [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml), operação `transferUser`;
- [Especificação de UX/UI — Usuários](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md), seção 12.

## Dependências

- Decisão de Produto sobre as quatro questões;
- destrava a [TASK-ORG-034](../../../docs/09-tasks/frontend/task-org-034-atualizar-colaboradores-vinculados-e-transferencia.md), a TASK-USER-030 e a TASK-DOC-049.

## Critérios de aceite

- [ ] A transferência em lote está decidida: operação própria ou N chamadas de `transferUser`, com atomicidade e comportamento de falha parcial registrados na FEAT-USER-005 e, se houver operação, no contrato de Usuários.
- [ ] O tratamento de convites pendentes na transferência está registrado, coerente com a `RN-ORG-58` ou com a nova versão dela.
- [ ] Está registrado que a transferência é imediata, e as RN conflitantes de aceite e agendamento estão marcadas como recorte posterior, sem reutilizar identificadores.
- [ ] A cardinalidade do vínculo (único ou múltiplo) está registrada no Overview de Usuários, com quem decidiu e a data.
- [ ] Os documentos alterados estão em `docs/`, em PR em rascunho, para revisão de quem não é o autor.

## Pendências

As quatro questões do contexto estão decididas na [DOC-069](https://suricatotask.lovable.app/decisoes), do Tech Lead, confirmada em 2026-11-06 na aba Decisões do Suricato: transferir vários colaboradores de uma vez (q1), o convite pendente permanece no vínculo em que foi feito (q2), transferência imediata (q3) e vínculo oficial único (q4).

Decisões do executor da Task, de 2026-11-13, pelo ADR-032: aceite, rejeição, cancelamento, reenvio e agendamento ficam como recorte posterior; a transferência em lote usa N chamadas de `transferUser`, sem atomicidade entre elas. O motivo e como desfazer estão na [FEAT-USER-005](../../03-modulos/usuarios/features/feat-user-005-transferencia-de-usuario.md) e no PR.

> **PENDENTE:** três questões de tela, que são da UX/UI: os convites pendentes na tela de colaboradores vinculados, a escolha só da propriedade de destino na transferência em lote e a lista de quem não pôde ser transferido. A recomendação do executor está na FEAT-USER-005. A TASK-ORG-034 depende dessas respostas.
