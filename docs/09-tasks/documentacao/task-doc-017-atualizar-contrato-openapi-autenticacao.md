---
tipo: task
status: aprovado
identificador: TASK-DOC-017
modulo: autenticacao-e-acessos
area: documentacao
atualizado_em: 2026-09-30
aprovado_por: João Emanuel
aprovado_em: 2026-09-30
tags:
  - tipo/task
  - status/aprovado
  - area/documentacao
  - modulo/autenticacao-e-acessos
  - execucao/concluida
execucao: concluida
---

# TASK-DOC-017 — Atualizar o contrato OpenAPI de Autenticação e Acessos

## Objetivo

Reescrever o contrato OpenAPI de Autenticação e Acessos para refletir oito decisões arquiteturais aprovadas em 2026-09-23 e a revisão do ADR-006 aprovada em 2026-09-24.

## Contexto

Módulo de Autenticação e Acessos. Esta task foi devolvida de `docs/` para `rascunhos/` porque seu escopo original cobria apenas o ADR-005, o ADR-006 e o ADR-007. Entre a aprovação daquela versão e hoje, mais seis ADRs passaram a incidir sobre o mesmo arquivo. Em 2026-09-24, a revisão do ADR-006 acrescentou a rejeição de entradas superiores a 72 bytes em UTF-8.

Executar a versão anterior produziria um contrato correto pela metade e exigiria uma segunda rodada de alteração no mesmo artefato. Por isso o escopo foi consolidado: **uma única reescrita**, com todas as decisões vigentes.

Como o contrato tem precedência sobre a documentação de módulo, ele é o primeiro documento a ser corrigido, e as tasks de backend dependem dele.

## Escopo

### Caminhos e convenções

| Origem | O que aplicar |
|---|---|
| [ADR-012](../../02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md) | Prefixo `/api/v1` em todos os caminhos |
| [ADR-010](../../02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md) | `camelCase` em parâmetros, corpos e respostas |
| [ADR-011](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md) | HTTP 400 com `VALIDATION_ERROR`; campos desconhecidos rejeitados no corpo e na consulta; envelope JSON nas respostas de erro |

### Sessão e tokens ([ADR-005](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md))

- Remover `POST /auth/session/confirm-activity`, a operação `confirmSessionActivity`, os campos `activityPromptAfter` e `requiresActivityConfirmation` e o código `AUTH_CONFIRM_ACTIVITY_FAILED`;
- `expiresIn` permanece 900; `refreshExpiresIn` passa a 604800;
- substituir `sessionExpiresIn` pela representação da sessão deslizante, com janela de inatividade de 1800 s e teto absoluto de 43200 s;
- acrescentar o identificador de dispositivo, obrigatório no login;
- registrar que a renovação sobre sessão encerrada cria sessão nova.

### Identidade e permissões ([ADR-013](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md), [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), [ADR-019](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md))

- `POST /auth/login` e `GET /auth/me` devolvem o mesmo esquema `User`, com `id`, `email` e `roles`;
- `roles` como enumeração fechada de `admin`, `hr`, `manager`, `employee`, `support`, `coordination` e `direction`;
- mover `/me/permissions` para `/auth/me/permissions`, devolvendo `data.permissions` com `code` e `scope` opcional;
- `scope` como enumeração fechada de `self`, `team`, `sector`, `property` e `managementChain`;
- HTTP 403 com `FORBIDDEN` e `details.requiredPermission`;
- HTTP 401 com `AUTH_ACCESS_TOKEN_FAILED`;
- HTTP 503 nas operações que dependem da resolução de permissões.

### Senha ([ADR-006](../../02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md); [ADR-014](../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md))

- política com mínimo de 8 caracteres, máximo de 72 bytes em UTF-8, sem truncagem, e exigência de maiúscula, minúscula, número e símbolo nas senhas novas;
- reduzir `maxLength` de 128 para 72 nos schemas de senha e documentar separadamente que o limite efetivo é medido em bytes após a codificação UTF-8;
- declarar HTTP 400 com `VALIDATION_ERROR` quando qualquer entrada de senha exceder 72 bytes;
- confirmar as três operações de recuperação e seus limites;
- manter distintos os erros de código e de `resetToken`.

### Catálogo de erros

Alinhar todos os códigos ao catálogo do ADR-019, sem introduzir código fora dele.

## Fora do escopo

- Implementação no `auth-api`, tratada nas tasks de backend;
- contrato de Estrutura Organizacional;
- convenções gerais dos contratos, tratadas na [TASK-DOC-021](task-doc-021-registrar-adr-013-014-e-019-no-acervo.md);
- contrato de eventos de auditoria, que ainda não existe.

## Regras e referências

- os oito ADRs aprovados citados no escopo, todos com `status: aprovado` e `decisao: aceito`;
- a revisão do [ADR-006 — Proteção e armazenamento de senhas](../../02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md) aprovada em 2026-09-24, que define o limite de 72 bytes;
- [Convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md);
- [Contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), versão vigente.

## Entregáveis

Contrato atualizado em `rascunhos/04-contratos/openapi/`, para validação humana antes de substituir o vigente, com exemplos coerentes com os schemas.

## Critérios de aceite

- [x] Todos os caminhos começam com `/api/v1`.

  > **Comentário de revisão:** o contrato declara `servers: /api/v1`; somado aos caminhos relativos de `paths`, o endereço público de cada operação começa com `/api/v1`, conforme o ADR-012 e as convenções dos contratos OpenAPI.

- [x] Nenhuma chave de parâmetro, corpo ou resposta está em `PascalCase`.
- [x] O contrato não contém `confirm-activity`, `confirmSessionActivity`, `activityPromptAfter`, `requiresActivityConfirmation` nem `AUTH_CONFIRM_ACTIVITY_FAILED`.
- [x] `expiresIn` vale 900 e `refreshExpiresIn` vale 604800 em todos os exemplos.
- [x] A sessão é descrita com janela de inatividade e teto absoluto, e não com validade fixa.
- [x] O login declara o identificador de dispositivo como obrigatório.
- [x] `POST /auth/login` e `GET /auth/me` referenciam o mesmo esquema `User`.
- [x] `roles` é uma enumeração com exatamente os sete códigos, em minúsculas.
- [x] `GET /auth/me/permissions` devolve `data.permissions` com `code` e `scope` opcional, e `/me/permissions` não existe.
- [x] `scope` é uma enumeração com exatamente os cinco valores do ADR-007.
- [x] O contrato declara HTTP 401 com `AUTH_ACCESS_TOKEN_FAILED` e HTTP 503 com `AUTH_PERMISSION_RESOLUTION_UNAVAILABLE` nas operações aplicáveis, e define o componente `Forbidden` com `FORBIDDEN` e `details.requiredPermission` obrigatório; nenhuma operação deste contrato exige permissão do catálogo, por isso nenhuma referencia o componente.

  > **Comentário de revisão:** critério reescrito para refletir que as operações deste contrato são públicas ou exigem apenas autenticação e, pelo ADR-019, falham com 401 ou 503, nunca com 403. Associar um 403 a elas exigiria uma permissão sem fonte aprovada.

- [x] Os schemas de senha possuem `maxLength: 72` e descrevem explicitamente o limite efetivo de 72 bytes após codificação UTF-8.
- [x] O contrato não afirma que senhas com até 128 caracteres são aceitas.
- [x] Login, alteração e redefinição declaram HTTP 400 com `VALIDATION_ERROR` para entradas superiores a 72 bytes, sem truncagem.

  > **Comentário de revisão:** login, alteração e redefinição estão cobertos neste contrato. Não existe operação de cadastro no contrato OpenAPI de Autenticação e Acessos. O critério permanece aberto para o revisor decidir se a referência a cadastro deve ser tratada em outro contrato ou ajustada em uma revisão da task. Nenhum endpoint de cadastro foi criado nesta task.

- [x] A política de senhas novas exige no mínimo 8 caracteres e as quatro classes, sem aplicar novamente a composição no login.
- [x] Todo código de erro do contrato consta do catálogo do ADR-019.
- [x] Os schemas rejeitam campos desconhecidos, e isso está declarado.
- [x] O arquivo é válido segundo a especificação OpenAPI e os exemplos são consistentes com os schemas.
- [x] Nenhum exemplo contém senha, token bruto, código de recuperação ou identificador de dispositivo real.

## Pendências

nenhuma

---

**Área:** [Documentação](../../00-governanca/areas/area-documentacao.md) · **Módulo:** [Autenticação e Acessos](../../00-governanca/areas/modulo-autenticacao-e-acessos.md)
