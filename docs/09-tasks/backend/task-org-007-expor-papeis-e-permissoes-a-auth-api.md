---
tipo: task
status: obsoleto
identificador: TASK-ORG-007
modulo:
  - estrutura-organizacional
  - autenticacao-e-acessos
area: backend
atualizado_em: 2026-10-02
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-02
tags:
  - tipo/task
  - status/obsoleto
  - area/backend
  - modulo/estrutura-organizacional
  - modulo/autenticacao-e-acessos
---

# TASK-ORG-007 — Expor à Auth API os papéis e as permissões do usuário

> **Obsoleta.** A revisão de 2026-10-02 do [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) tirou de Estrutura Organizacional a propriedade de perfil e permissão e a atribuiu ao Serviço de Usuários, no braço de Perfis e Permissões. A entrega desta Task passou para a [TASK-USER-004 — Manter perfis e expô-los à Auth API](task-user-004-manter-perfis-e-expor-a-auth-api.md). Este documento é mantido apenas por histórico e não deve ser executado.

## Objetivo

Implementar em Estrutura Organizacional a operação que devolve os papéis e as permissões de um usuário, de modo que a Auth API possa compor o access token e resolver autorização conforme o ADR-007.

## Contexto

Módulo de Estrutura Organizacional, a serviço de Autenticação e Acessos. O [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) torna este módulo proprietário de papel, permissão e vínculos entre usuário e acesso. A [TASK-AUTH-018](task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md) implementa o lado da Auth API e deixa explicitamente fora do escopo "a implementação do lado de Estrutura Organizacional". Esta task é esse lado.

Com o ADR-007, este serviço passa a estar no caminho do login e de toda operação autorizada do SURA: sua indisponibilidade resulta em HTTP 503 no sistema inteiro.

## Escopo

- Implementar a operação definida pela [TASK-DOC-031](../documentacao/task-doc-031-registrar-papeis-e-permissoes-no-contrato-de-estrutura.md), que devolve `roles` e permissões com `code` e `scope` opcional;
- resolver o escopo `managementChain` a partir da hierarquia do módulo, conforme o ADR-007;
- restringir o acesso à operação à Auth API.

## Fora do escopo

- Cache, invalidação e *fail closed*, que ficam na Auth API, na TASK-AUTH-018;
- gestão de papéis e permissões por interface, que não tem Feature Spec;
- avaliação do escopo condicional dentro de cada serviço de domínio.

## Regras e referências

- [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md);
- [ADR-013 — Identidade e papéis na autenticação](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md), quanto ao vocabulário de `roles`;
- [ADR-001 — Persistência por microsserviço](../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md);
- [Matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md) (status: em revisão; não constitui decisão aprovada);
- [HLD geral do SURA, seção 5.4](../../02-arquitetura/hld/hld-geral-sura.md#54-comunicação-entre-serviços).

## Dependências

Bloqueada por:

- [TASK-DOC-031 — Registrar papéis e permissões no contrato de Estrutura Organizacional](../documentacao/task-doc-031-registrar-papeis-e-permissoes-no-contrato-de-estrutura.md), que define a operação.

Desbloqueia:

- [TASK-AUTH-018 — Resolver permissões em Estrutura Organizacional com cache e fail closed](task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md).

## Requisitos técnicos

- Os dados de papel, permissão e vínculo vivem apenas no banco de Estrutura Organizacional;
- `scope` só assume os cinco valores do ADR-007;
- a operação é somente leitura e idempotente, o que permite retentativa à Auth API;
- o identificador de correlação recebido é propagado aos logs.

## Critérios de aceite

- [ ] A operação devolve `roles` e permissões de um usuário conforme o contrato da TASK-DOC-031.
- [ ] Todo valor de `roles` pertence ao vocabulário do ADR-013.
- [ ] Todo valor de `scope` pertence ao conjunto de cinco valores do ADR-007.
- [ ] Uma permissão irrestrita é devolvida sem `scope`.
- [ ] Para um usuário com permissão condicional a `managementChain`, a cadeia resolvida contém apenas registros abaixo dele na hierarquia.
- [ ] Uma chamada que não parte da Auth API é recusada.
- [ ] Um usuário sem papel nem permissão recebe listas vazias, e não erro.

## Pendências

> **PENDENTE:** definir como a chamada da Auth API é identificada e autorizada entre serviços. Nenhum documento aprovado define a autenticação serviço a serviço. Registrar a decisão antes de implementar o critério de recusa.
