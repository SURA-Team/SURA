---
tipo: task
status: rascunho
identificador: TASK-DOC-017
modulo: autenticacao-e-acessos
area: documentacao
atualizado_em: 2026-09-23
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - area/documentacao
  - modulo/autenticacao-e-acessos
---

# TASK-DOC-017 — Atualizar o contrato OpenAPI de Autenticação e Acessos

## Objetivo

Reescrever o contrato OpenAPI de Autenticação e Acessos para refletir as nove decisões arquiteturais aprovadas em 2026-09-23.

## Contexto

Módulo de Autenticação e Acessos. Esta task foi devolvida de `docs/` para `rascunhos/` porque seu escopo original cobria apenas o ADR-005, o ADR-006 e o ADR-007. Entre a aprovação daquela versão e hoje, mais seis ADRs passaram a incidir sobre o mesmo arquivo.

Executar a versão anterior produziria um contrato correto pela metade e exigiria uma segunda rodada de alteração no mesmo artefato. Por isso o escopo foi consolidado: **uma única reescrita**, com todas as decisões vigentes.

Como o contrato tem precedência sobre a documentação de módulo, ele é o primeiro documento a ser corrigido, e as tasks de backend dependem dele.

## Escopo

### Caminhos e convenções

| Origem | O que aplicar |
|---|---|
| [ADR-012](../../../docs/02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md) | Prefixo `/api/v1` em todos os caminhos |
| [ADR-010](../../../docs/02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md) | `camelCase` em parâmetros, corpos e respostas |
| [ADR-011](../../../docs/02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md) | HTTP 400 com `VALIDATION_ERROR`; campos desconhecidos rejeitados no corpo e na consulta; envelope JSON nas respostas de erro |

### Sessão e tokens ([ADR-005](../../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md))

- Remover `POST /auth/session/confirm-activity`, a operação `confirmSessionActivity`, os campos `activityPromptAfter` e `requiresActivityConfirmation` e o código `AUTH_CONFIRM_ACTIVITY_FAILED`;
- `expiresIn` permanece 900; `refreshExpiresIn` passa a 604800;
- substituir `sessionExpiresIn` pela representação da sessão deslizante, com janela de inatividade de 1800 s e teto absoluto de 43200 s;
- acrescentar o identificador de dispositivo, obrigatório no login;
- registrar que a renovação sobre sessão encerrada cria sessão nova.

### Identidade e permissões ([ADR-013](../../../docs/02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md), [ADR-007](../../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), [ADR-019](../../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md))

- `POST /auth/login` e `GET /auth/me` devolvem o mesmo esquema `User`, com `id`, `email` e `roles`;
- `roles` como enumeração fechada de `admin`, `hr`, `manager`, `employee`, `support`, `coordination` e `direction`;
- mover `/me/permissions` para `/auth/me/permissions`, devolvendo `data.permissions` com `code` e `scope` opcional;
- `scope` como enumeração fechada de `self`, `team`, `sector`, `property` e `managementChain`;
- HTTP 403 com `FORBIDDEN` e `details.requiredPermission`;
- HTTP 401 com `AUTH_ACCESS_TOKEN_FAILED`;
- HTTP 503 nas operações que dependem da resolução de permissões.

### Senha ([ADR-006](../../../docs/02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md), [ADR-014](../../../docs/02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md))

- Política de 8 a 128 caracteres com maiúscula, minúscula, número e símbolo;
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

- Os nove ADRs citados no escopo, todos com `status: aprovado` e `decisao: aceito`;
- [Convenções dos contratos OpenAPI](../../../docs/04-contratos/openapi/README.md);
- [Contrato OpenAPI de Autenticação e Acessos](../../../docs/04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), versão vigente.

## Entregáveis

Contrato atualizado em `rascunhos/04-contratos/openapi/`, para validação humana antes de substituir o vigente, com exemplos coerentes com os schemas.

## Critérios de aceite

- [ ] Todos os caminhos começam com `/api/v1`.
- [ ] Nenhuma chave de parâmetro, corpo ou resposta está em `PascalCase`.
- [ ] O contrato não contém `confirm-activity`, `confirmSessionActivity`, `activityPromptAfter`, `requiresActivityConfirmation` nem `AUTH_CONFIRM_ACTIVITY_FAILED`.
- [ ] `expiresIn` vale 900 e `refreshExpiresIn` vale 604800 em todos os exemplos.
- [ ] A sessão é descrita com janela de inatividade e teto absoluto, e não com validade fixa.
- [ ] O login declara o identificador de dispositivo como obrigatório.
- [ ] `POST /auth/login` e `GET /auth/me` referenciam o mesmo esquema `User`.
- [ ] `roles` é uma enumeração com exatamente os sete códigos, em minúsculas.
- [ ] `GET /auth/me/permissions` devolve `data.permissions` com `code` e `scope` opcional, e `/me/permissions` não existe.
- [ ] `scope` é uma enumeração com exatamente os cinco valores do ADR-007.
- [ ] As respostas de 401, 403 e 503 estão declaradas com os códigos corretos, e o 403 inclui `details.requiredPermission`.
- [ ] A política de senha declarada exige as quatro classes, mantendo o intervalo de 8 a 128.
- [ ] Todo código de erro do contrato consta do catálogo do ADR-019.
- [ ] Os schemas rejeitam campos desconhecidos, e isso está declarado.
- [ ] O arquivo é válido segundo a especificação OpenAPI e os exemplos são consistentes com os schemas.
- [ ] Nenhum exemplo contém senha, token bruto, código de recuperação ou identificador de dispositivo real.

## Pendências

> **Devolução registrada em 2026-09-23.** Esta task foi devolvida de `docs/` para `rascunhos/` por escopo defasado: a versão aprovada cobria três ADRs, e outros seis passaram a incidir sobre o mesmo contrato. O motivo está resolvido por esta versão, que consolida as nove decisões. A execução anterior foi cancelada e a task depende de nova aprovação.

---

**Área:** [Documentação](../../../docs/00-governanca/areas/area-documentacao.md) · **Módulo:** [Autenticação e Acessos](../../../docs/00-governanca/areas/modulo-autenticacao-e-acessos.md)
