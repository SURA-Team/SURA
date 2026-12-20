---
tipo: task
status: aprovado
identificador: TASK-DOC-031
execucao: concluida
aliases:
  - TASK-DOC-031 — Registrar perfis e permissões no contrato de Usuários
modulo:
  - usuarios
  - autenticacao-e-acessos
  - estrutura-organizacional
area: documentacao
atualizado_em: 2026-10-09
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-09
tags:
  - tipo/task
  - status/aprovado
  - execucao/concluida
  - area/documentacao
  - modulo/usuarios
  - modulo/autenticacao-e-acessos
  - modulo/estrutura-organizacional
---

# TASK-DOC-031 — Registrar perfis e permissões no contrato de Usuários

## Objetivo

Registrar no contrato do Serviço de Usuários as operações de perfis e permissões: a consulta pela qual a Auth API obtém os perfis e as permissões de um usuário, o registro do catálogo de permissões de cada serviço, a gestão dos perfis, os perfis de cada cargo e os perfis de cada usuário. Registrar também a árvore de cargos que trava o convite, a transferência e a inativação, o mínimo de dois administradores, o administrador inicial, a invalidação do cache de autorização e o código da permissão de auditoria, sem deixar pendências próprias.

## Contexto

Módulos de Usuários, de Autenticação e Acessos e de Estrutura Organizacional. A revisão de 2026-10-02 do [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) torna o Serviço de Usuários dono do perfil, do vínculo entre perfil e permissão e do vínculo entre usuário e perfil, e faz a Auth API consultá-lo. A revisão de 2026-10-02 do [ADR-013](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md) troca a enumeração fechada de papéis por códigos de perfil em lista aberta, com o `admin` garantido.

O cadastro por convite da [TASK-DOC-041](task-doc-041-atualizar-acervo-para-cadastro-por-convite.md) deixou o convidado sem perfil, o que a `RN-AUTH-12` não permite. Em 2026-10-08, Eduardo Kipper decidiu, na análise desta Task:

| Tema | Decisão |
| --- | --- |
| Origem dos perfis | Os perfis continuam no Serviço de Usuários, mas são vinculados ao cargo. O convidado recebe os perfis do cargo. Há também atribuição direta, como exceção |
| Trava do convite | Quem convida só convida para cargos inferiores ao seu. Qualquer perfil com a permissão de convite sem escopo convida para qualquer cargo, para não depender de uma só pessoa |
| Hierarquia de cargos | Definida pelo próprio sistema, por um cargo superior em cada cargo |
| Administrador inicial | Pessoa nominal, com dados pessoais, criada por comando de implantação, sem conta master |

Em 2026-10-09, antes do merge, na definição das telas de Vínculos, Eduardo Kipper completou a decisão:

| Tema | Decisão |
| --- | --- |
| Perfis do cargo | Modelo inicial: o convidado recebe uma cópia, e mudar os perfis do cargo não altera quem já o ocupa. Todo cargo nasce com ao menos um perfil |
| Perfis do usuário | Ficam só no vínculo entre usuário e perfil e são alterados na tela do usuário. A atribuição direta, como origem separada, deixa de existir |
| Transferência | Sugere os perfis do novo cargo, que quem transfere confirma ou ajusta. Nunca atribui nem remove o `admin` |
| Travas da transferência e da inativação | Ninguém transfere ou inativa quem não está abaixo dele na árvore de cargos, exceto o administrador; um administrador só é transferido ou inativado por outro administrador |
| Administradores | Mínimo de dois ativos; enquanto houver um só, os administradores veem um aviso fixo |
| Árvore de cargos | Um único cargo superior por cargo, mantido no menu Vínculos |

Essas decisões estão no [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md), que revisa o ADR-007. O [ADR-008](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md) exige uma permissão própria de auditoria, cujo código é definido no ADR-030.

## Escopo

- ADR-030, com a decisão `Aceito`;
- no contrato de Usuários:
  - consulta interna dos perfis (`roles`) e das permissões de um usuário, consumida apenas pela Auth API;
  - registro interno do catálogo de permissões de cada serviço, com o formato do código e os escopos aceitos por permissão;
  - cadastro, consulta, edição e exclusão de perfis e substituição das permissões de um perfil;
  - consulta do catálogo de permissões;
  - perfis de um cargo e perfis de um usuário;
  - regras do `admin`, do mínimo de dois administradores e do administrador inicial;
  - trava do convite pela árvore de cargos, travas da transferência e da inativação, perfis na transferência e cargo sem perfil;
- no contrato de Estrutura Organizacional: cargo superior, filtro de cargos inferiores, consulta dos cargos superiores e erros da árvore;
- no contrato de Autenticação e Acessos: operação interna de invalidação do cache de autorização e declaração de `auth.audit.read`;
- nas [Convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md): seção "Escopo das permissões", códigos de permissão, códigos de erro, responsabilidades entre serviços e o texto sobre cargo e perfil.

## Fora do escopo

- Feature Specs e telas de gestão de perfis e da árvore de cargos;
- a propagação do ADR-030 para a TASK-USER-004, a TASK-AUTH-018, a TASK-AUTH-021, a FEAT-USER-011, a FEAT-USER-012, a [matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md), a `RN-ORG-195` e os documentos da subtask 041.7 da TASK-DOC-041, listados nas consequências do ADR-030;
- implementação, tratada na [TASK-USER-004](../backend/task-user-004-manter-perfis-e-expor-a-auth-api.md) e na [TASK-AUTH-018](../backend/task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md).

## Regras e referências

- [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md);
- [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md);
- [ADR-008 — Retenção e integridade da auditoria](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md), seção "Acesso e dados pessoais";
- [ADR-009 — Redis para limite de requisições e cache](../../02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md), seção "Invalidação";
- [ADR-013 — Identidade e papéis na autenticação](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md);
- [ADR-019 — Respostas e erros de autorização](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md);
- [ADR-025 — Dados de usuário na autenticação](../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md);
- `RN-AUTH-12`, nas [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md);
- `RN-ORG-190` e `RN-ORG-195`, nas [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão).

## Dependências

Dependia da [TASK-DOC-030 — Elaborar o contrato OpenAPI do Serviço de Usuários](task-doc-030-elaborar-contrato-openapi-de-usuarios.md) e do contrato de Estrutura Organizacional, cujos PRs #39 e #37 já entraram na `main`. Os rascunhos partem das versões da `main` de 2026-10-08, que já incluem as subtasks 041.3, 041.4 e 041.5 da TASK-DOC-041.

Desbloqueia:

- [TASK-USER-004 — Manter perfis e expô-los à Auth API](../backend/task-user-004-manter-perfis-e-expor-a-auth-api.md);
- [TASK-AUTH-018 — Resolver permissões no Serviço de Usuários com cache e fail closed](../backend/task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md);
- [TASK-AUTH-021 — Emitir os eventos de auditoria e proteger a consulta](../backend/task-auth-021-eventos-de-auditoria-e-consulta-protegida.md), que precisa do código da permissão de auditoria.

## Entregáveis

Na branch `docs/task-doc-031-perfis-e-permissoes`, elaborados em `rascunhos/`, aprovados e promovidos para `docs/`:

- [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md);
- [contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml);
- [contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml);
- [contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml);
- esta Task.

As [Convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md) foram editadas no lugar e continuam `em-revisao`, por decisão de Eduardo Kipper de 2026-10-08.

## Critérios de aceite

- [x] O ADR-030 existe com a decisão `Aceito` e registra a origem dos perfis, a árvore de cargos, a trava do convite, as travas da transferência e da inativação, o mínimo de dois administradores, o administrador inicial, a invalidação do cache e o código da permissão de auditoria.
- [x] O contrato de Usuários declara `getUserAuthorization`, que devolve `roles` e permissões de um usuário, e a descrição registra que o único consumidor é a Auth API.
- [x] `roles` é uma lista de texto sem enumeração, e os exemplos usam códigos em minúsculas, incluindo `admin`.
- [x] O contrato de Usuários declara `registerPermissionCatalog`, com o formato `<serviço>.<recurso>.<ação>` e os escopos aceitos por permissão.
- [x] `scope` é uma enumeração fechada com exatamente `self`, `team`, `sector`, `property` e `managementChain`.
- [x] Cada permissão tem `code` obrigatório e `scope` opcional.
- [x] O contrato de Usuários declara as operações de perfis, de perfis do cargo e de perfis do usuário, com `ROLE_IS_PROTECTED`, `USER_ADMIN_MINIMUM` e `USER_WITHOUT_ROLES`.
- [x] `inviteUser` descreve a trava pela árvore de cargos e recusa cargo sem perfil com `JOB_TITLE_WITHOUT_ROLES`; `transferUser` e `inactivateUser` descrevem as travas pelo cargo inferior e pelo `admin`, e `transferUser` recebe os perfis confirmados em `roles`.
- [x] O contrato de Estrutura Organizacional tem `parentJobTitleId`, o filtro `descendantOf`, `getJobTitleAncestors` e os erros `JOB_TITLE_HIERARCHY_CYCLE` e `JOB_TITLE_HAS_ACTIVE_SUBORDINATES`, e não declara operação de perfis ou permissões.
- [x] O contrato de Autenticação e Acessos declara `invalidateAuthorizationCache`, consumida pelo Serviço de Usuários.
- [x] `auth.audit.read` consta do contrato de Usuários, do contrato de Autenticação e Acessos e das Convenções, com a decisão de Eduardo Kipper de 2026-10-08 citada.
- [x] O `PENDENTE` sobre o vocabulário de `scope` nas Convenções dos contratos OpenAPI foi substituído pela referência ao ADR-007.
- [x] Os três contratos passam em `npx @redocly/cli lint`, e os exemplos são consistentes com os schemas.

Concluída em 2026-10-08 e revista em 2026-10-09, antes do merge, com as decisões da seção Contexto. O `npx @redocly/cli lint` valida todos os contratos do `redocly.yaml`; o único aviso, `Forbidden` sem uso no contrato de Autenticação e Acessos, já existia na `main`.

## Pendências

Nenhuma pendência própria. As pendências da versão anterior foram resolvidas assim:

| Pendência | Resolução |
| --- | --- |
| Código da permissão de auditoria | `auth.audit.read`, decidido por Eduardo Kipper em 2026-10-08 e registrado no ADR-030 |
| Como a Auth API fica sabendo das mudanças para invalidar o cache | Operação interna `invalidateAuthorizationCache` da Auth API, chamada pelo Serviço de Usuários, conforme o ADR-030 |
| Operações internas no contrato do serviço ou em contrato separado | No contrato do serviço, com a tag `Interno` e `x-sura-consumidor`, conforme decisão de Eduardo Kipper de 2026-10-06 registrada nas Convenções dos contratos OpenAPI |
| Nome do arquivo diferente do título | O nome é mantido para não quebrar links, e o título correto está em `aliases`. Decisão de Eduardo Kipper de 2026-10-08 |
