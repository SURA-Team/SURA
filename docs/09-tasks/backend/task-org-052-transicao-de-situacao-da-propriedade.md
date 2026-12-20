---
tipo: task
status: obsoleto
identificador: TASK-ORG-052
modulo: estrutura-organizacional
area: backend
atualizado_em: 2026-11-23
tags:
  - tipo/task
  - status/obsoleto
  - area/backend
  - modulo/estrutura-organizacional
---

# TASK-ORG-052 — Implementar a situação única de cadastro da propriedade

Substituída pela spec specs/005-propriedades/ (ADR-039).

## Objetivo

Fazer o Serviço de Estrutura Organizacional tratar a propriedade só como Ativa ou Inativa: cadastrar sempre Ativa, deixar de aceitar a situação no cadastro e na edição e migrar as propriedades Em implantação para Ativa, conforme o [ADR-037 — Propriedade só Ativa e Inativa](../../../docs/02-arquitetura/adrs/ADR-037-propriedade-so-ativa-e-inativa.md).

## Contexto

Categoria: backend. Módulo: Estrutura Organizacional. Origem: levantamento de impactos da revisão de telas (Figma REVIEW TELAS, arquivo `3MlgOKlfzupVt9GX9dqxdw`) de 2026-10-28.

- Pela decisão DOC-059 do Tech Lead, de 2026-10-29, confirmada em reunião em 2026-11-13, a propriedade é cadastrada sempre Ativa, só muda de situação por inativar e reativar e só tem Ativa e Inativa. Os frames PROP 02.1 ("A propriedade entra como Ativa") e PROP 04.5 ("A situação muda apenas por Inativar ou Reativar") desenham o mesmo.
- Pela DEC-013, de 2026-11-16, o Tech Lead mandou revisar esta Task no lugar, em vez de abrir uma Task nova.
- O `org-api` da `dev` ainda aceita `status` com `active` ou `implementation` em `createProperty`, aceita `status` em `updateProperty`, devolve `statuses` em `getPropertyFormOptions` e tem `PropertyStatus.IMPLEMENTATION` no domínio.
- Em 2026-11-16, não havia ambiente publicado fora do local (o deploy de DEV, HML e PRD do `.github/workflows/cd.yml` era um placeholder), e a carga local (`seed_local.py`) não cria propriedade em implantação. A migração só afeta bancos locais.

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/org-api`
- **Branch de trabalho:** `backend/task-org-052-transicao-de-situacao-da-propriedade`
- **Branch base:** `dev`
- **Responsável:** definido na tarefa do Suricato

## Escopo

- Cadastrar a propriedade sempre como `active` em `createProperty` e recusar `status` no corpo com HTTP 400 `VALIDATION_ERROR`;
- recusar `status` no corpo de `updateProperty` com HTTP 400 `VALIDATION_ERROR`;
- tirar `statuses` da resposta de `getPropertyFormOptions`;
- tirar `implementation` de `PropertyStatus` no domínio, nos schemas e nas validações;
- migração de dados (Alembic) que passa as propriedades `implementation` a `active`, com evento de auditoria;
- ajustar as regras que citam Em implantação (responsável obrigatório, contagem de propriedades do setor e reativação) para considerar só `active`.

## Fora do escopo

- A inativação e a reativação (`inactivateProperty` e `activateProperty`), já implementadas;
- as telas de cadastro e edição, nas TASK-ORG-030 e TASK-ORG-032;
- o filtro de situação das listas (`status=all`), da TASK-DOC-057.

## Regras e referências

- [ADR-037 — Propriedade só Ativa e Inativa](../../../docs/02-arquitetura/adrs/ADR-037-propriedade-so-ativa-e-inativa.md);
- [Contrato OpenAPI — Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), operações `createProperty`, `updateProperty` e `getPropertyFormOptions` e schemas `PropertyInput`, `PropertyUpdateInput` e `PropertyStatus`;
- `RN-ORG-03`, `RN-ORG-04` (descontinuada), `RN-ORG-08` e `RN-ORG-199`, nas [Regras de Negócio — Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md);
- [FEAT-ORG-001 — Cadastro e manutenção de propriedades](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md);
- [ADR-008 — Retenção e integridade da auditoria](../../../docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md);
- [ADR-011 — Validação HTTP 400 segura e estrita](../../../docs/02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md).

## Requisitos técnicos

- Respostas no envelope do contrato;
- a migração de `implementation` para `active` gera evento de auditoria por propriedade (ADR-008) e pode ser executada mais de uma vez sem efeito novo;
- operações de escrita sobre a propriedade seguem o controle otimista por `If-Match` já previsto no contrato (ADR-017);
- testes de contrato das operações alteradas.

## Dependências

- **Bloqueante:** a decisão é de mão única; o código só é liberado depois da confirmação na reunião de sexta (DEC-013).
- **Relacionadas:** [TASK-ORG-030](../../../docs/09-tasks/frontend/task-org-030-atualizar-o-cadastro-de-propriedade.md) e [TASK-ORG-032](../../../docs/09-tasks/frontend/task-org-032-atualizar-a-edicao-de-propriedade.md), que deixam de enviar e de mostrar como editável a situação.

## Critérios de aceite

- [ ] `createProperty` cadastra a propriedade como `active`, e um corpo com `status` retorna HTTP 400 com `VALIDATION_ERROR`.
- [ ] `updateProperty` com `status` no corpo retorna HTTP 400 com `VALIDATION_ERROR`, e nada é gravado.
- [ ] `getPropertyFormOptions` devolve só `types` e `states`.
- [ ] Nenhuma resposta devolve `status: implementation`.
- [ ] A migração passa as propriedades `implementation` a `active`, com evento de auditoria, e não muda nada ao rodar de novo.
- [ ] Os testes de contrato cobrem o cadastro sem `status`, as recusas de `status` e as opções do formulário.

## Pendências

> **Registro — Task revista no lugar, 2026-11-16.** O escopo anterior (situação inicial escolhida no cadastro, transição de Em implantação para Ativa pela edição e aceitação de `status` em `updateProperty`, conforme a TASK-DOC-059) foi substituído pela DOC-059 e pela DEC-013, do Tech Lead. O título mudou de "Implementar a transição de situação da propriedade" para o atual; o nome do arquivo e o da branch continuam os mesmos.
