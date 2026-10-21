---
tipo: task
status: rascunho
identificador: TASK-DOC-046
execucao:
modulo:
  - usuarios
  - estrutura-organizacional
area: documentacao
atualizado_em: 2026-10-21
aprovado_por: Guilherme Fischer
aprovado_em: 2026-10-21
tags:
  - tipo/task
  - status/rascunho
  - area/documentacao
  - modulo/usuarios
  - modulo/estrutura-organizacional
---

# TASK-DOC-046 — Declarar no contrato de Usuários a contagem de vínculos por setor

## Objetivo

Declarar no contrato de Usuários uma operação de consumo interno, somente leitura, que devolva por setor e por propriedade a quantidade de usuários ativos e de convites pendentes. Estrutura Organizacional precisa dela para recusar com `SECTOR_HAS_LINKED_USERS` a retirada de um setor do tipo de propriedade.

## Contexto

Categoria: documentação. Módulo: Usuários, a serviço de Estrutura Organizacional.

O [ADR-017](../../../docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md) e a operação `replacePropertyTypeSectors` do [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) recusam com HTTP 409 `SECTOR_HAS_LINKED_USERS` a retirada de um setor que tem usuários ativos ou convites pendentes em alguma propriedade do tipo. A resposta informa, em `details.sectors`, cada setor bloqueado e, em `properties`, as propriedades com `linkedUsersCount` e `pendingInvitationsCount`.

Pelo [ADR-001](../../../docs/02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md), essas contagens pertencem ao Serviço de Usuários. Hoje o [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml) só conta por propriedade, em `countPropertyUserLinks`. A pendência do próprio contrato registra que a contagem por setor "não é coberta por este contrato".

Em 2026-10-15, Guilherme Fischer decidiu que o contrato de Usuários vai trazer essa contagem. A decisão está registrada na [TASK-ORG-005](../../../docs/09-tasks/backend/task-org-005-consulta-de-vinculos-e-contagens.md). Sem a operação, o org-api usa um adaptador que sempre informa "sem vínculos", e a retirada de setor nunca é bloqueada.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-046-contagem-de-vinculos-por-setor`
- **Branch base:** `main`
- **Responsável:** Guilherme Fischer

## O que deve ser feito (escopo)

- Declarar no contrato de Usuários uma operação de consumo interno, somente leitura e idempotente, que receba setores e propriedades e devolva, para cada par setor e propriedade, a quantidade de usuários ativos e de convites pendentes;
- definir a contagem de usuários com o mesmo critério de colaborador de `countPropertyUserLinks`: vínculo oficial vigente no setor e na propriedade, com situação `active`, `registration_pending` ou `blocked`;
- definir a contagem de convites pendentes com o mesmo sentido de `pendingInvitationsCount` de `countPropertyUserLinks`: usuários em `invited` ou `invitation_expired` cujo vínculo indicado no convite está no setor e na propriedade, sem os convites em `invitation_cancelled`;
- definir o resultado para setor ou propriedade sem vínculos ou desconhecidos pelo Serviço de Usuários: contagem zero, e não erro;
- declarar a permissão em `x-sura-permissao`, `x-sura-consumidor: estrutura-organizacional` e `x-sura-status: APROVADO_NAO_IMPLEMENTADO`;
- substituir no contrato a pendência que diz que a contagem por setor não é coberta.

## O que não deve ser feito (fora do escopo)

- A implementação no Serviço de Usuários e o consumo pelo org-api, tratados na [TASK-USER-012](../backend/task-user-012-contar-vinculos-por-setor.md);
- `Sector.collaboratorsCount`, a métrica `collaborators` do ranking de presença e a coluna Colaboradores do relatório de setores ([TASK-ORG-003](../../../docs/09-tasks/backend/task-org-003-exportacao-csv-localizada.md)), que também dependem de contagem por setor, mas não do par setor e propriedade;
- o bloqueio da inativação de setor por vínculos (`RN-ORG-61` a `RN-ORG-64`), tratado na [TASK-ORG-015](../../../docs/09-tasks/backend/task-org-015-integrar-setores-tipos-de-propriedade-e-cargos.md);
- as responsabilidades ativas (`activeResponsibilitiesCount`) do `SECTOR_HAS_LINKED_USERS` da inativação de setor;
- `pendingInvitationsCount` por propriedade em `countPropertyUserLinks`, tratado na TASK-USER-009, ainda em rascunho.

## Regras e referências

- [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../../docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md);
- [ADR-001 — Persistência por microsserviço](../../../docs/02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md) e [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../../docs/02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md);
- [ADR-010](../../../docs/02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md), [ADR-011](../../../docs/02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md), [ADR-012](../../../docs/02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md) e [ADR-019](../../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md), quanto às convenções do contrato;
- [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml), operação `countPropertyUserLinks` e pendências do documento;
- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), operação `replacePropertyTypeSectors`, resposta 409;
- [Convenções dos contratos OpenAPI](../../../docs/04-contratos/openapi/README.md).

## Dependências

Bloqueada por: nenhuma task.

Desbloqueia: [TASK-USER-012 — Contar usuários e convites por setor e bloquear a retirada de setor do tipo](../backend/task-user-012-contar-vinculos-por-setor.md).

## Entregáveis

Contrato `usuarios.openapi.yaml` atualizado, em `rascunhos/04-contratos/openapi/`, aprovado e promovido para `docs/04-contratos/openapi/` na branch.

## Critérios de aceite

- [ ] O contrato de Usuários declara a operação de contagem por setor e propriedade, somente leitura, com `x-sura-consumidor: estrutura-organizacional`.
- [ ] A operação devolve, para cada par setor e propriedade, a contagem de usuários ativos e a de convites pendentes, com os critérios de contagem descritos no contrato.
- [ ] O contrato define que setor ou propriedade sem vínculos ou desconhecidos devolve contagem zero, e não erro.
- [ ] A operação declara a permissão em `x-sura-permissao`, e os códigos de erro constam do catálogo do ADR-019.
- [ ] O caminho começa com `/api/v1`, e todas as chaves estão em `camelCase`.
- [ ] A pendência do contrato que dizia que a contagem por setor não é coberta foi substituída.
- [ ] O arquivo passa em `npx @redocly/cli lint`, e os exemplos são consistentes com os schemas.

## Pendências

> **PENDENTE:** forma da operação: caminho, nome (`operationId`), parâmetros de entrada (setores e propriedades, ou setores e tipo de propriedade) e limite de itens por chamada.
> - **O que destrava:** decisão do responsável pela Task na elaboração do contrato, com a revisão de Eduardo Kipper no pull request.

> **PENDENTE:** permissão exigida. `countPropertyUserLinks` usa `users.links.read`; reaproveitá-la ou criar outra é decisão do contrato.
> - **O que destrava:** decisão do responsável pela Task, com a revisão de Eduardo Kipper.
