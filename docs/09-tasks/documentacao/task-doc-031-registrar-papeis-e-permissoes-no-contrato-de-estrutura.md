---
tipo: task
status: aprovado
identificador: TASK-DOC-031
modulo:
  - usuarios
  - autenticacao-e-acessos
area: documentacao
atualizado_em: 2026-10-02
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-02
tags:
  - tipo/task
  - status/aprovado
  - area/documentacao
  - modulo/usuarios
  - modulo/autenticacao-e-acessos
---

# TASK-DOC-031 — Registrar perfis e permissões no contrato de Usuários

## Objetivo

Registrar no contrato do Serviço de Usuários a operação pela qual a Auth API obtém os perfis e as permissões de um usuário e a operação pela qual cada serviço registra o catálogo das próprias permissões, e incluir no vocabulário de permissões o código da permissão de auditoria.

## Contexto

Módulos de Usuários e de Autenticação e Acessos. A revisão de 2026-10-02 do [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) torna o Serviço de Usuários, por meio do braço de Perfis e Permissões, proprietário do perfil, do vínculo entre perfil e permissão e do vínculo entre usuário e perfil, e faz a Auth API consultá-lo. Cada serviço declara em código as próprias permissões e as registra no Serviço de Usuários na implantação. A versão anterior desta Task registrava a consulta no contrato de Estrutura Organizacional, que deixou de ser proprietária desses dados.

A revisão de 2026-10-02 do [ADR-013](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md) troca a enumeração fechada de papéis por códigos de perfil em lista aberta, com o perfil `admin` garantido.

A seção 12 do [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md) lista como pendência "aplicar aos contratos as decisões dos ADRs `ADR-007`, `ADR-013` e `ADR-019` sobre papéis e permissões".

O [ADR-008](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md) exige uma permissão própria para consultar e exportar auditoria e diz que ela "entra no vocabulário de permissões do ADR-007", mas não define seu código. A TASK-AUTH-021 está bloqueada por essa falta.

## Escopo

- Operação que devolve, para um usuário, os códigos dos perfis (`roles`) e as permissões, cada uma com `code` e, quando condicional, `scope`;
- `roles` como lista aberta de códigos em minúsculas, sem enumeração, conforme o ADR-013, com `admin` nos exemplos;
- operação pela qual um serviço registra o catálogo das próprias permissões, com o formato do código de permissão, conforme o ADR-007;
- `scope` restrito aos cinco valores do ADR-007: `self`, `team`, `sector`, `property` e `managementChain`;
- registro de que a consulta de perfis e permissões é consumida apenas pela Auth API, e não pelos serviços de domínio, conforme o ADR-007;
- código da permissão de consulta e exportação de auditoria, com a decisão humana registrada;
- atualização da seção "Escopo das permissões" das [Convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md), cujo `PENDENTE` sobre o vocabulário de `scope` foi resolvido pelo ADR-007.

## Fora do escopo

- Operações de gestão de perfis por interface, como cadastro de perfil e vínculo de permissões e de usuários, que dependem das Feature Specs listadas no inventário da [TASK-DOC-032](task-doc-032-definir-funcionalidades-de-usuarios-estrutura-e-arquivos.md);
- `GET /auth/me/permissions`, que pertence ao [Contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml);
- criação do arquivo do contrato de Usuários, tratada na [TASK-DOC-030](task-doc-030-elaborar-contrato-openapi-de-usuarios.md);
- implementação, tratada na [TASK-USER-004](../backend/task-user-004-manter-perfis-e-expor-a-auth-api.md) e na [TASK-AUTH-018](../backend/task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md).

## Regras e referências

- [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), revisão de 2026-10-02 (aguarda aprovação);
- [ADR-008 — Retenção e integridade da auditoria](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md), seção "Acesso e dados pessoais";
- [ADR-013 — Identidade e papéis na autenticação](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md), revisão de 2026-10-02 (aguarda aprovação);
- [ADR-019 — Respostas e erros de autorização](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md);
- [ADR-009 — Redis para limite de requisições e cache](../../02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md), seção "Invalidação";
- [Matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md) (status: em revisão; não constitui decisão aprovada).

## Dependências

Bloqueada por:

- [TASK-DOC-030 — Elaborar o contrato OpenAPI do Serviço de Usuários](task-doc-030-elaborar-contrato-openapi-de-usuarios.md), que cria o arquivo do contrato.

Desbloqueia:

- [TASK-USER-004 — Manter perfis e expô-los à Auth API](../backend/task-user-004-manter-perfis-e-expor-a-auth-api.md);
- [TASK-AUTH-018 — Resolver permissões no Serviço de Usuários com cache e fail closed](../backend/task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md);
- [TASK-AUTH-021 — Emitir os eventos de auditoria e proteger a consulta](../backend/task-auth-021-eventos-de-auditoria-e-consulta-protegida.md), que precisa do código da permissão de auditoria.

## Entregáveis

Contrato do Serviço de Usuários e Convenções dos contratos OpenAPI atualizados, ambos em `rascunhos/`, espelhando o caminho de destino em `docs/04-contratos/openapi/`.

## Critérios de aceite

- [ ] O contrato declara a operação que devolve `roles` e permissões de um usuário.
- [ ] `roles` é uma lista de texto sem enumeração, e os exemplos usam códigos em minúsculas, incluindo `admin`.
- [ ] O contrato declara a operação de registro do catálogo de permissões de um serviço.
- [ ] `scope` é uma enumeração fechada com exatamente `self`, `team`, `sector`, `property` e `managementChain`.
- [ ] Cada permissão tem `code` obrigatório e `scope` opcional.
- [ ] A descrição da consulta de perfis e permissões registra que o único consumidor é a Auth API.
- [ ] O código da permissão de auditoria consta do contrato, com a decisão humana que o definiu citada.
- [ ] O `PENDENTE` sobre o vocabulário de `scope` nas Convenções dos contratos OpenAPI foi substituído pela referência ao ADR-007.
- [ ] O contrato de Estrutura Organizacional não declara operação de papéis ou permissões.
- [ ] O arquivo passa em `npx @redocly/cli lint`, e os exemplos são consistentes com os schemas.

## Pendências

> **PENDENTE:** definir o código da permissão de consulta e exportação de auditoria. O ADR-008 exige a permissão, mas não define o identificador, e esta task não deve escolhê-lo.

> **PENDENTE:** definir como a Auth API fica sabendo de uma mudança de perfil, de permissão do perfil ou de vínculo entre usuário e perfil para invalidar o cache. O ADR-007 e o ADR-009 exigem invalidação imediata de todos os usuários afetados, mas não definem o mecanismo, e a mensageria está fora da arquitetura inicial pela [seção 5.4 do HLD geral](../../02-arquitetura/hld/hld-geral-sura.md#54-comunicação-entre-serviços). A escolha é arquitetural: registrar em ADR com status `Proposto`. Ela pode acrescentar uma operação a este contrato ou ao de Autenticação e Acessos.

> **PENDENTE:** decidir se estas operações internas entram no contrato OpenAPI do serviço ou em contrato interno separado. A mesma decisão está registrada na [TASK-DOC-033](task-doc-033-elaborar-contrato-openapi-de-arquivos.md) e na TASK-DOC-030.

> **PENDENTE:** o nome do arquivo desta Task, `task-doc-031-registrar-papeis-e-permissoes-no-contrato-de-estrutura.md`, não corresponde mais ao título. Renomear quebraria os links existentes; a decisão é humana.
