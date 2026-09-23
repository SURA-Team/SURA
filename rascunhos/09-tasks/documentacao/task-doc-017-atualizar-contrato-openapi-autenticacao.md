---
tipo: task
status: rascunho
identificador: TASK-DOC-017
modulo: autenticacao-e-acessos
area: documentacao
atualizado_em: 2026-09-23
aprovado_por: Eduardo Kipper
aprovado_em: 2026-09-23
tags:
  - tipo/task
  - status/rascunho
  - area/documentacao
  - modulo/autenticacao-e-acessos
---

# TASK-DOC-017 — Atualizar o contrato OpenAPI de Autenticação e Acessos

## Objetivo

Refletir no contrato OpenAPI as decisões dos ADR-005, ADR-006 e ADR-007, aprovados em 2026-09-23.

## Contexto

Módulo de Autenticação e Acessos. O contrato vigente registra a confirmação de atividade, as validades antigas e uma resposta de permissões anterior ao vocabulário de escopo. Como o contrato tem precedência sobre a documentação de módulo, ele precisa ser o primeiro documento corrigido.

## Escopo

Remover:

- `POST /auth/session/confirm-activity` e a operação `confirmSessionActivity`;
- os campos `activityPromptAfter` e `requiresActivityConfirmation`;
- o código de erro `AUTH_CONFIRM_ACTIVITY_FAILED`.

Alterar:

- `expiresIn` permanece 900; `refreshExpiresIn` passa a 604800;
- substituir `sessionExpiresIn` pela representação da sessão deslizante, com a janela de inatividade e o teto absoluto;
- acrescentar o identificador de dispositivo no login;
- registrar a política de senha de 8 a 128 caracteres com as quatro classes;
- ajustar `GET /me/permissions` para `GET /auth/me/permissions`, com itens contendo `code` e `scope` opcional;
- declarar `scope` como enumeração fechada de `self`, `team`, `sector`, `property` e `managementChain`;
- acrescentar HTTP 503 nas operações que dependem da resolução de permissões.

## Fora do escopo

- Implementação no `auth-api`, tratada nas tasks de backend;
- convenções gerais de contrato, que dependem dos ADR-010, ADR-011, ADR-012 e ADR-019, ainda não aprovados.

## Regras e referências

- [ADR-005 — Ciclo de vida dos tokens e sessões](../../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md);
- [ADR-006 — Proteção e armazenamento de senhas](../../../docs/02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md);
- [ADR-007 — Modelo de autorização](../../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md);
- [Convenções dos contratos OpenAPI](../../../docs/04-contratos/openapi/README.md);
- [Contrato OpenAPI de Autenticação e Acessos](../../../docs/04-contratos/openapi/autenticacao-e-acessos.openapi.yaml).

## Entregáveis

- Contrato atualizado em `rascunhos/04-contratos/openapi/`, para validação humana antes de substituir o vigente;
- exemplos coerentes com os schemas alterados.

## Critérios de aceite

- [ ] O contrato não contém `confirm-activity`, `confirmSessionActivity`, `activityPromptAfter`, `requiresActivityConfirmation` nem `AUTH_CONFIRM_ACTIVITY_FAILED`.
- [ ] `refreshExpiresIn` vale 604800 em todos os exemplos.
- [ ] O login declara o campo de identificador de dispositivo como obrigatório.
- [ ] `GET /auth/me/permissions` devolve `data.permissions` com itens de `code` e `scope` opcional.
- [ ] `scope` é uma enumeração com exatamente os cinco valores do ADR-007.
- [ ] As operações que dependem de resolução de permissão declaram HTTP 503.
- [ ] O arquivo é válido segundo a especificação OpenAPI e os exemplos são consistentes com os schemas.
- [ ] Nenhum exemplo contém senha, token bruto ou identificador de dispositivo real.

## Pendências

Nenhuma.

---

**Área:** [Documentação](../../../docs/00-governanca/areas/area-documentacao.md) · **Módulo:** [Autenticação e Acessos](../../../docs/00-governanca/areas/modulo-autenticacao-e-acessos.md)
