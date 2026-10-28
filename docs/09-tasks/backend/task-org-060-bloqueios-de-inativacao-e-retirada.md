---
tipo: task
status: aprovado
identificador: TASK-ORG-060
modulo:
  - estrutura-organizacional
  - usuarios
area: backend
atualizado_em: 2026-10-28
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-28
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/estrutura-organizacional
  - modulo/usuarios
---

# TASK-ORG-060 — Completar os bloqueios de inativação e de retirada de vínculo

## Objetivo

Fazer o `org-api` recusar a inativação de propriedade, setor e cargo e a retirada de setor do tipo e de cargo do setor sempre que houver um dos impedimentos que a TASK-DOC-066 fechar, com os códigos e os `details` do contrato.

## Contexto

Categoria: backend. Módulos: Estrutura Organizacional e Usuários. Origem: levantamento de impactos da revisão de telas (Figma REVIEW TELAS, arquivo `3MlgOKlfzupVt9GX9dqxdw`) de 2026-10-28.

O contrato aprovado já prevê as recusas `PROPERTY_HAS_LINKED_USERS` (com `linkedUsersCount` e `pendingInvitationsCount`), `SECTOR_HAS_LINKED_USERS` e `JOB_TITLE_HAS_LINKED_USERS` (este como desenho provisório, em `x-sura-pendencias`). Na `dev` do `SURA`, em 2026-10-28:

- `inactivateProperty` não bloqueia por convites pendentes (`application/property_service.py:222`, `RN-ORG-16`);
- `property_type_sector_link_inspector.py:3-6` conta usuários, convites e responsabilidades do setor como zero, "até a TASK-ORG-005", que já está concluída;
- `NoJobTitleUsageInspector` (`application/ports/job_title_usage_inspector.py:31-36`) sempre informa o cargo sem uso;
- `replaceSectorJobTitles` não recusa a retirada de cargo com ocupantes (`application/sector_job_title_service.py:105`);
- `api/errors.py` reutiliza o código `SECTOR_HAS_LINKED_USERS`.

Nas telas, PROP 03.2 mostra um único número, SET 03.2 trata cargos ativos como impedimento (contra a `RN-ORG-94`, descontinuada), CARG 03.2 não cita convites nem subordinados, e VINC 12.1 e 12.2 tratam da retirada. A TASK-DOC-066 fecha a lista de impedimentos por entidade, os códigos e os `details`.

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/org-api` (consultas ao `services/users-api`)
- **Branch de trabalho:** `backend/task-org-060-bloqueios-de-inativacao-e-retirada`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

Conforme decidido na TASK-DOC-066:

- `inactivateProperty`, `inactivateSector` e `inactivateJobTitle` recusam a inativação com qualquer impedimento da lista fechada;
- `replacePropertyTypeSectors` e `replaceSectorJobTitles` recusam a retirada com ocupantes ou convites, conforme a decisão;
- inspetores ligados às contagens reais do Serviço de Usuários, sem valores fixos em zero;
- códigos de erro e `details` exatamente como registrados no contrato.

## Fora do escopo

- `JOB_TITLE_HAS_ACTIVE_SUBORDINATES`, na TASK-ORG-057;
- o destino das ações "Ver vínculos" e "Ver colaboradores" nas telas;
- novas contagens no contrato de Usuários que a TASK-DOC-066 venha a exigir, se forem tratadas em Task própria.

## Regras e referências

- [Contrato OpenAPI — Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), operações `inactivateProperty`, `inactivateSector`, `inactivateJobTitle`, `replacePropertyTypeSectors` e `replaceSectorJobTitles`;
- [Contrato OpenAPI — Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml), operações `countPropertyUserLinks` e `countSectorUserLinks`;
- `RN-ORG-13`, `RN-ORG-16`, `RN-ORG-84` e `RN-ORG-100`, nas [Regras de Negócio — Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão);
- [FEAT-ORG-001 — Cadastro e manutenção de propriedades](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md), [FEAT-ORG-003 — Cadastro e manutenção de setores e relatório do setor](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-003-cadastro-e-manutencao-de-setores.md) e [FEAT-ORG-005 — Catálogo de cargos e colaboradores do cargo](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-005-catalogo-de-cargos.md);
- [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../../docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md).

## Requisitos técnicos

- Respostas de erro no envelope do contrato;
- as operações de propriedade, setor e listas de vínculo mantêm o controle otimista por `If-Match` previsto no contrato (ADR-017);
- recusa sem nenhuma alteração gravada;
- testes de contrato para cada impedimento.

## Dependências

- **Bloqueante:** TASK-DOC-066, com o contrato atualizado.
- **Destrava** os critérios de bloqueio, contra a API real, de:
  - [TASK-ORG-031](../../../docs/09-tasks/frontend/task-org-031-atualizar-o-detalhe-e-a-inativacao-da-propriedade.md);
  - [TASK-ORG-038](../../../docs/09-tasks/frontend/task-org-038-atualizar-o-detalhe-e-a-inativacao-do-setor.md);
  - [TASK-ORG-043](../../../docs/09-tasks/frontend/task-org-043-atualizar-o-detalhe-e-a-inativacao-do-cargo.md);
  - [TASK-ORG-046](../../../docs/09-tasks/frontend/task-org-046-atualizar-os-setores-do-tipo-de-propriedade-em-vinculos.md);
  - [TASK-ORG-047](../../../docs/09-tasks/frontend/task-org-047-atualizar-os-cargos-do-setor-em-vinculos.md).

## Critérios de aceite

- [ ] Inativar propriedade, setor ou cargo com qualquer impedimento listado na TASK-DOC-066 retorna HTTP 409 com o código e o `details` definidos no contrato, sem alterar o registro.
- [ ] Inativar propriedade com convites pendentes e sem colaboradores ativos é recusado, se a TASK-DOC-066 mantiver a `RN-ORG-16`.
- [ ] Retirar setor do tipo ou cargo do setor com ocupantes ou convites retorna HTTP 409 com o código definido, e nada é aplicado.
- [ ] Sem nenhum impedimento, a inativação e a retirada são concluídas como hoje.
- [ ] Nenhum inspetor de uso devolve contagem fixa: os valores vêm do Serviço de Usuários.
- [ ] Os testes de contrato cobrem cada impedimento de cada entidade.

## Pendências

> **PENDENTE:** lista fechada de impedimentos por entidade, códigos de erro, campos de `details` e escolha entre `JOB_TITLE_HAS_LINKED_USERS` e `JOB_TITLE_IN_USE`, a decidir na TASK-DOC-066.

> **PENDENTE:** comportamento com o Serviço de Usuários indisponível na inativação de setor e de cargo, se o contrato não o definir, a registrar na TASK-DOC-066.
