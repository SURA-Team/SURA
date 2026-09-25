---
tipo: task
status: rascunho
identificador: TASK-DOC-021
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

# TASK-DOC-021 — Registrar no acervo o que o ADR-013, o ADR-014 e o ADR-019 alteram

## Objetivo

Atualizar o HLD do módulo de Autenticação e Acessos e as convenções de contrato para refletir as três decisões aprovadas em 2026-09-23.

## Contexto

Áreas de Arquitetura e Documentação. Cada um dos três ADRs deixou uma afirmação do acervo desatualizada:

| Origem | O que precisa mudar |
|---|---|
| [ADR-013](../../../docs/02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md) | `GET /auth/me` não consta da seção 7 do HLD do módulo, e a entidade `Role` da seção 4 deixa de pertencer à Auth API |
| [ADR-014](../../../docs/02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md) | `PasswordResetRequest`, na seção 4, prevê uma comprovação e passa a representar duas credenciais |
| [ADR-019](../../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) | O catálogo de códigos de erro não está reunido em nenhum lugar das convenções de contrato |

## Escopo

No [HLD do módulo de Autenticação e Acessos](../../../docs/03-modulos/autenticacao-e-acessos/hld-do-modulo.md):

- seção 4: registrar que `Role` é mantida por Estrutura Organizacional, e reescrever `PasswordResetRequest` com as duas credenciais, cada uma com hash, validade e situação de uso;
- seção 7: registrar `GET /auth/me`, `GET /auth/me/permissions` e as três operações de recuperação de senha, e remover as rotas substituídas.

Nas [convenções dos contratos OpenAPI](../../../docs/04-contratos/openapi/README.md):

- reunir o catálogo de códigos de erro do ADR-019, agrupado por classe;
- registrar a regra de crescimento do catálogo;
- marcar `AUTH_CONFIRM_ACTIVITY_FAILED` como descontinuado, sem reuso.

No [Overview de Autenticação e Acessos](../../../docs/03-modulos/autenticacao-e-acessos/README.md):

- atualizar o vocabulário de papéis e a raiz do usuário autenticado;
- remover a menção a SMS como canal possível de recuperação, que o ADR-014 colocou fora de escopo.

## Fora do escopo

- Contrato OpenAPI em si, tratado na [TASK-DOC-017](../../../docs/09-tasks/documentacao/task-doc-017-atualizar-contrato-openapi-autenticacao.md);
- correções do ADR-005 e do ADR-007, tratadas na [TASK-DOC-019](task-doc-019-corrigir-hlds-conforme-adr-005-e-adr-007.md);
- correções do ADR-010 e do ADR-012, tratadas na [TASK-DOC-020](task-doc-020-corrigir-acervo-conforme-adr-010-e-adr-012.md);
- implementação, tratada nas tasks de backend.

## Regras e referências

- [ADR-013 — Identidade e papéis na autenticação](../../../docs/02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md);
- [ADR-014 — Recuperação de senha com código de seis dígitos](../../../docs/02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md);
- [ADR-019 — Respostas e erros de autorização](../../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md);
- [Guia para agentes de IA, seção 4](../../../docs/00-governanca/guia-para-agentes-de-ia.md#4-fonte-de-verdade-e-precedência).

## Entregáveis

Versões atualizadas do HLD do módulo, das convenções de contrato e do Overview do módulo, em `rascunhos/`, espelhando o caminho de destino.

## Critérios de aceite

- [ ] A seção 4 do HLD do módulo registra `Role` como mantida por Estrutura Organizacional.
- [ ] A seção 4 descreve `PasswordResetRequest` com duas credenciais distintas, cada uma com hash, validade e situação de uso.
- [ ] A seção 7 lista `GET /auth/me` e `GET /auth/me/permissions`.
- [ ] A seção 7 lista `password/forgot`, `password/verify-code` e `password/reset`, e não lista as rotas substituídas.
- [ ] As convenções de contrato reúnem o catálogo de códigos de erro agrupado por classe.
- [ ] As convenções registram a regra de crescimento do catálogo.
- [ ] `AUTH_CONFIRM_ACTIVITY_FAILED` consta como descontinuado e sem reuso.
- [ ] O Overview do módulo apresenta os sete papéis e a raiz `/auth/me`.
- [ ] Nenhum documento do módulo cita SMS como canal de recuperação vigente.

## Pendências

Nenhuma.

---

**Área:** [Documentação](../../../docs/00-governanca/areas/area-documentacao.md) · **Módulo:** [Autenticação e Acessos](../../../docs/00-governanca/areas/modulo-autenticacao-e-acessos.md)
