---
tipo: task
status: rascunho
identificador: TASK-AUTH-020
modulo: autenticacao-e-acessos
area: frontend
atualizado_em: 2026-09-23
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - area/frontend
  - modulo/autenticacao-e-acessos
---

# TASK-AUTH-020 — Remover a confirmação de atividade e aplicar a política de senha na interface

## Objetivo

Retirar do aplicativo a interface de confirmação de atividade da sessão e aplicar a política de composição de senha de quatro classes nos campos de cadastro, alteração e redefinição.

## Contexto

Módulo de Autenticação e Acessos, aplicativo React Native. O [ADR-005](../../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) descontinua a confirmação de atividade: a sessão passa a ser renovada pelo próprio uso, e o backend deixa de emitir aviso de expiração iminente. O [ADR-006](../../../docs/02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md) acrescenta as quatro classes obrigatórias.

## Escopo

- Remover o temporizador, o aviso e o diálogo de confirmação de atividade;
- remover a chamada a `POST /auth/session/confirm-activity` e o tratamento de `AUTH_CONFIRM_ACTIVITY_FAILED`;
- deixar de ler `activityPromptAfter` e `requiresActivityConfirmation`;
- validar a composição da senha no cliente, indicando qual classe falta enquanto o usuário digita;
- tratar o HTTP 401 por sessão encerrada levando ao fluxo de retomada da [TASK-AUTH-019](task-auth-019-dispositivo-e-desbloqueio-local.md).

## Fora do escopo

- Aviso local de inatividade iminente, se for desejado: é decisão de UX e depende da [TASK-UX-009](../ux-ui/task-ux-009-desbloqueio-local-e-remocao-da-confirmacao.md);
- validação no servidor, tratada na [TASK-AUTH-017](../backend/task-auth-017-bcrypt-custo-12-e-politica-de-senha.md), que continua sendo a fonte de verdade.

## Regras e referências

- [ADR-005 — Ciclo de vida dos tokens e sessões](../../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md);
- [ADR-006 — Proteção e armazenamento de senhas](../../../docs/02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md);
- [FEAT-AUTH-003 — Confirmação de atividade da sessão](../../../docs/03-modulos/autenticacao-e-acessos/features/feat-auth-003-confirmacao-de-atividade-da-sessao.md), descontinuada pela [TASK-DOC-018](../documentacao/task-doc-018-descontinuar-confirmacao-de-atividade.md);
- [FEAT-AUTH-006 — Redefinição de senha](../../../docs/03-modulos/autenticacao-e-acessos/features/feat-auth-006-redefinicao-de-senha.md).

## Requisitos técnicos

- A validação no cliente é conveniência e não substitui a do servidor: o campo é liberado apenas quando as quatro classes e o tamanho forem satisfeitos, e a resposta do servidor continua sendo tratada;
- o aplicativo nunca registra a senha digitada em log nem em relatório de erro;
- nenhuma tela deve depender de `activityPromptAfter` ou `requiresActivityConfirmation` após esta entrega.

## Critérios de aceite

- [ ] Nenhuma tela exibe diálogo ou temporizador de confirmação de atividade.
- [ ] O aplicativo não chama `POST /auth/session/confirm-activity` em nenhum fluxo.
- [ ] Uma busca no código do aplicativo por `activityPromptAfter`, `requiresActivityConfirmation` e `confirmSessionActivity` não retorna ocorrência.
- [ ] Um HTTP 401 por sessão encerrada leva ao fluxo de retomada com desbloqueio local, sem mensagem de erro técnica.
- [ ] O campo de senha indica quais das quatro classes ainda faltam.
- [ ] Uma senha com menos de 8 caracteres não é submetida.
- [ ] Uma senha recusada pelo servidor apresenta a mensagem retornada, sem exibir o valor digitado.

## Pendências

Nenhuma.

---

**Área:** [Frontend](../../../docs/00-governanca/areas/area-frontend.md) · **Módulo:** [Autenticação e Acessos](../../../docs/00-governanca/areas/modulo-autenticacao-e-acessos.md)
