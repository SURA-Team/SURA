---
tipo: task
status: aprovado
identificador: TASK-DOC-021
modulo: autenticacao-e-acessos
area: documentacao
execucao: concluida
atualizado_em: 2026-10-05
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-05
tags:
  - tipo/task
  - status/aprovado
  - area/documentacao
  - modulo/autenticacao-e-acessos
  - execucao/concluida
---

# TASK-DOC-021 — Registrar no acervo o que o ADR-013, o ADR-014 e o ADR-019 alteram

## Objetivo

Atualizar o HLD do módulo de Autenticação e Acessos e as convenções de contrato para refletir as três decisões aprovadas em 2026-09-23.

## Contexto

Áreas de Arquitetura e Documentação. Cada um dos três ADRs deixou uma afirmação do acervo desatualizada:

| Origem | O que precisa mudar |
|---|---|
| [ADR-013](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md) | `GET /auth/me` não consta da seção 7 do HLD do módulo, e a entidade `Role` da seção 4 deixa de pertencer à Auth API |
| [ADR-014](../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md) | `PasswordResetRequest`, na seção 4, prevê uma comprovação e passa a representar duas credenciais |
| [ADR-019](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) | O catálogo de códigos de erro não está reunido em nenhum lugar das convenções de contrato |

## Escopo

No [HLD do módulo de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/hld-do-modulo.md):

- seção 4: registrar que `Role` é mantida pelo Serviço de Usuários, conforme a revisão de 2026-10-02 do [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), e reescrever `PasswordResetRequest` com as duas credenciais, cada uma com hash, validade e situação de uso;
- seção 7: registrar `GET /auth/me`, `GET /auth/me/permissions` e as três operações de recuperação de senha, e remover as rotas substituídas.

Nas [convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md):

- reunir o catálogo de códigos de erro do ADR-019, agrupado por classe;
- registrar a regra de crescimento do catálogo;
- marcar `AUTH_CONFIRM_ACTIVITY_FAILED` como descontinuado, sem reuso.

No [Overview de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/README.md):

- atualizar o vocabulário de papéis, que passou a lista aberta de códigos de perfil na revisão de 2026-10-02 do ADR-013, e a raiz do usuário autenticado;
- remover a menção a SMS como canal possível de recuperação, que o ADR-014 colocou fora de escopo.

## Fora do escopo

- Contrato OpenAPI em si, tratado na [TASK-DOC-017](../documentacao/task-doc-017-atualizar-contrato-openapi-autenticacao.md);
- correções do ADR-005 e do ADR-007, tratadas na [TASK-DOC-019](task-doc-019-corrigir-hlds-conforme-adr-005-e-adr-007.md);
- correções do ADR-010 e do ADR-012, tratadas na [TASK-DOC-020](task-doc-020-corrigir-acervo-conforme-adr-010-e-adr-012.md);
- implementação, tratada nas tasks de backend.

## Regras e referências

- [ADR-013 — Identidade e papéis na autenticação](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md);
- [ADR-014 — Recuperação de senha com código de seis dígitos](../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md);
- [ADR-019 — Respostas e erros de autorização](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md);
- [Guia para agentes de IA, seção 4](../../00-governanca/guia-para-agentes-de-ia.md#4-fonte-de-verdade-e-precedência).

## Entregáveis

Versões atualizadas do HLD do módulo, das convenções de contrato e do Overview do módulo, em `rascunhos/`, espelhando o caminho de destino.

## Critérios de aceite

- [x] A seção 4 do HLD do módulo registra `Role` como mantida pelo Serviço de Usuários.
- [x] A seção 4 descreve `PasswordResetRequest` com duas credenciais distintas, cada uma com hash, validade e situação de uso.
- [x] A seção 7 lista `GET /auth/me` e `GET /auth/me/permissions`.
- [x] A seção 7 lista `password/forgot`, `password/verify-code` e `password/reset`, e não lista as rotas substituídas.
- [x] As convenções de contrato reúnem o catálogo de códigos de erro agrupado por classe.
- [x] As convenções registram a regra de crescimento do catálogo.
- [x] `AUTH_CONFIRM_ACTIVITY_FAILED` consta como descontinuado e sem reuso.
- [x] O Overview do módulo apresenta `roles` como lista aberta de códigos de perfil, com `admin` como único código garantido, e a raiz `/auth/me`.
- [x] Nenhum documento do módulo cita SMS como canal de recuperação vigente.

## Pendências

Nenhuma.

---

**Área:** [Documentação](../../00-governanca/areas/area-documentacao.md) · **Módulo:** [Autenticação e Acessos](../../00-governanca/areas/modulo-autenticacao-e-acessos.md)
