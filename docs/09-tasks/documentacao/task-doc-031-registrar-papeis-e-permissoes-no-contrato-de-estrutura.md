---
tipo: task
status: aprovado
identificador: TASK-DOC-031
modulo:
  - estrutura-organizacional
  - autenticacao-e-acessos
area: documentacao
atualizado_em: 2026-09-29
aprovado_por: Eduardo Kipper
aprovado_em: 2026-09-29
tags:
  - tipo/task
  - status/aprovado
  - area/documentacao
  - modulo/estrutura-organizacional
  - modulo/autenticacao-e-acessos
---

# TASK-DOC-031 — Registrar papéis e permissões no contrato de Estrutura Organizacional

## Objetivo

Registrar no contrato de Estrutura Organizacional a operação pela qual a Auth API obtém os papéis e as permissões de um usuário, e incluir no vocabulário de permissões o código da permissão de auditoria.

## Contexto

Módulos de Estrutura Organizacional e de Autenticação e Acessos. O [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) torna Estrutura Organizacional proprietária de papel, permissão e vínculos entre usuário e acesso, e faz a Auth API consultá-la. O contrato atual de Estrutura Organizacional não tem essa operação. A [TASK-DOC-022](../../09-tasks/documentacao/task-doc-022-atualizar-contrato-estrutura-organizacional.md) cobriu os ADRs de propriedades, setores e cargos, não o de autorização.

A seção 12 do [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md) lista como pendência "aplicar aos contratos as decisões dos ADRs `ADR-007`, `ADR-013` e `ADR-019` sobre papéis e permissões".

O [ADR-008](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md) exige uma permissão própria para consultar e exportar auditoria e diz que ela "entra no vocabulário de permissões do ADR-007", mas não define seu código. A TASK-AUTH-021 está bloqueada por essa falta.

## Escopo

- Operação que devolve, para um usuário, os papéis (`roles`) e as permissões, cada uma com `code` e, quando condicional, `scope`;
- `roles` restrito ao vocabulário do [ADR-013](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md);
- `scope` restrito aos cinco valores do ADR-007: `self`, `team`, `sector`, `property` e `managementChain`;
- registro de que a operação é consumida apenas pela Auth API, e não pelos serviços de domínio, conforme o ADR-007;
- código da permissão de consulta e exportação de auditoria, com a decisão humana registrada;
- atualização da seção "Escopo das permissões" das [Convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md), cujo `PENDENTE` sobre o vocabulário de `scope` foi resolvido pelo ADR-007.

## Fora do escopo

- Gestão de papéis e permissões por interface, como cadastro e atribuição, que não tem Feature Spec;
- `GET /auth/me/permissions`, que pertence ao [Contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml);
- implementação, tratada na [TASK-ORG-007](../backend/task-org-007-expor-papeis-e-permissoes-a-auth-api.md) e na [TASK-AUTH-018](../backend/task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md).

## Regras e referências

- [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md);
- [ADR-008 — Retenção e integridade da auditoria](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md), seção "Acesso e dados pessoais";
- [ADR-013 — Identidade e papéis na autenticação](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md);
- [ADR-019 — Respostas e erros de autorização](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md);
- [ADR-009 — Redis para limite de requisições e cache](../../02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md), seção "Invalidação";
- [Matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md) (status: em revisão; não constitui decisão aprovada);
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml).

## Dependências

Bloqueada por: nenhuma task.

Desbloqueia:

- [TASK-ORG-007 — Expor à Auth API os papéis e as permissões do usuário](../backend/task-org-007-expor-papeis-e-permissoes-a-auth-api.md);
- [TASK-AUTH-018 — Resolver permissões em Estrutura Organizacional com cache e fail closed](../backend/task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md);
- [TASK-AUTH-021 — Emitir os eventos de auditoria e proteger a consulta](../backend/task-auth-021-eventos-de-auditoria-e-consulta-protegida.md), que precisa do código da permissão de auditoria.

## Entregáveis

Contrato de Estrutura Organizacional e Convenções dos contratos OpenAPI atualizados, ambos em `rascunhos/`, espelhando o caminho de destino em `docs/04-contratos/openapi/`.

## Critérios de aceite

- [ ] O contrato declara a operação que devolve `roles` e permissões de um usuário.
- [ ] Todo valor de `roles` nos schemas e exemplos pertence ao vocabulário do ADR-013.
- [ ] `scope` é uma enumeração fechada com exatamente `self`, `team`, `sector`, `property` e `managementChain`.
- [ ] Cada permissão tem `code` obrigatório e `scope` opcional.
- [ ] A descrição da operação registra que o único consumidor é a Auth API.
- [ ] O código da permissão de auditoria consta do contrato, com a decisão humana que o definiu citada.
- [ ] O `PENDENTE` sobre o vocabulário de `scope` nas Convenções dos contratos OpenAPI foi substituído pela referência ao ADR-007.
- [ ] O arquivo passa em `npx @redocly/cli lint`, e os exemplos são consistentes com os schemas.

## Pendências

> **PENDENTE:** definir o código da permissão de consulta e exportação de auditoria. O ADR-008 exige a permissão, mas não define o identificador, e esta task não deve escolhê-lo.

> **PENDENTE:** definir como a Auth API fica sabendo de uma mudança de papel, permissão ou vínculo para invalidar o cache. O ADR-007 e o ADR-009 exigem invalidação imediata de todos os usuários afetados, mas não definem o mecanismo, e a mensageria está fora da arquitetura inicial pela [seção 5.4 do HLD geral](../../02-arquitetura/hld/hld-geral-sura.md#54-comunicação-entre-serviços). A escolha é arquitetural: registrar em ADR com status `Proposto`. Ela pode acrescentar uma operação a este contrato ou ao de Autenticação e Acessos.

> **PENDENTE:** decidir se esta operação interna entra no contrato OpenAPI do serviço ou em contrato interno separado. A mesma decisão está registrada na [TASK-DOC-029](task-doc-029-elaborar-contrato-openapi-de-arquivos.md).
