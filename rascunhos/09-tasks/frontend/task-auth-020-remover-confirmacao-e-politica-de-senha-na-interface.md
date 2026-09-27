---
tipo: task
status: rascunho
identificador: TASK-AUTH-020
modulo: autenticacao-e-acessos
area: frontend
atualizado_em: 2026-09-27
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

Retirar do aplicativo a interface de confirmação de atividade da sessão, aplicar a política de composição de quatro classes e impedir o envio de senhas superiores a 72 bytes em UTF-8.

## Contexto

Módulo de Autenticação e Acessos, aplicativo React Native. O [ADR-005](../../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) descontinua a confirmação de atividade: a sessão passa a ser renovada pelo próprio uso, e o backend deixa de emitir aviso de expiração iminente. O [ADR-006 — Proteção e armazenamento de senhas](../../../docs/02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md) (status: Aceito) mantém as quatro classes obrigatórias e substitui o máximo de 128 caracteres pelo limite de 72 bytes em UTF-8, sem truncagem.

## Escopo

- Remover o temporizador, o aviso e o diálogo de confirmação de atividade;
- remover a chamada a `POST /auth/session/confirm-activity` e o tratamento de `AUTH_CONFIRM_ACTIVITY_FAILED`;
- deixar de ler `activityPromptAfter` e `requiresActivityConfirmation`;
- validar a composição da senha no cliente, indicando qual classe falta enquanto o usuário digita;
- impedir o envio de entradas de senha superiores a 72 bytes em UTF-8 no login, cadastro, alteração e redefinição;
- tratar o HTTP 401 por sessão encerrada levando ao fluxo de retomada da [TASK-AUTH-019](../../../docs/09-tasks/frontend/task-auth-019-dispositivo-e-desbloqueio-local.md).

## Fora do escopo

- Aviso local de inatividade iminente, se for desejado: é decisão de UX e depende da [TASK-UX-009](../../../docs/09-tasks/ux-ui/task-ux-009-desbloqueio-local-e-remocao-da-confirmacao.md);
- validação no servidor, tratada na [TASK-AUTH-017](../../../docs/09-tasks/backend/task-auth-017-bcrypt-custo-12-e-politica-de-senha.md), que continua sendo a fonte de verdade.

## Regras e referências

- [ADR-005 — Ciclo de vida dos tokens e sessões](../../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md);
- [ADR-006 — Proteção e armazenamento de senhas](../../../docs/02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md) (status: Aceito);
- [FEAT-AUTH-003 — Confirmação de atividade da sessão](../../../docs/03-modulos/autenticacao-e-acessos/features/feat-auth-003-confirmacao-de-atividade-da-sessao.md), descontinuada pela [TASK-DOC-018](../../../docs/09-tasks/documentacao/task-doc-018-descontinuar-confirmacao-de-atividade.md);
- [FEAT-AUTH-006 — Redefinição de senha](../../../docs/03-modulos/autenticacao-e-acessos/features/feat-auth-006-redefinicao-de-senha.md).

## Requisitos técnicos

- A validação no cliente é conveniência e não substitui a do servidor: a composição é aplicada apenas à criação, alteração e redefinição, enquanto o limite de 72 bytes em UTF-8 vale também para o login;
- o tamanho é calculado sobre a codificação UTF-8, e a entrada nunca é truncada para caber no limite;
- o aplicativo nunca registra a senha digitada em log nem em relatório de erro;
- nenhuma tela deve depender de `activityPromptAfter` ou `requiresActivityConfirmation` após esta entrega.

## Critérios de aceite

- [ ] Nenhuma tela exibe diálogo ou temporizador de confirmação de atividade.
- [ ] O aplicativo não chama `POST /auth/session/confirm-activity` em nenhum fluxo.
- [ ] Uma busca no código do aplicativo por `activityPromptAfter`, `requiresActivityConfirmation` e `confirmSessionActivity` não retorna ocorrência.
- [ ] Um HTTP 401 por sessão encerrada leva ao fluxo de retomada com desbloqueio local, sem mensagem de erro técnica.
- [ ] O campo de senha indica quais das quatro classes ainda faltam.
- [ ] Uma senha com menos de 8 caracteres não é submetida.
- [ ] Uma entrada com exatamente 72 bytes em UTF-8 pode ser submetida quando atende às demais regras aplicáveis.
- [ ] Uma entrada com mais de 72 bytes em UTF-8 não é submetida no login, cadastro, alteração ou redefinição, e a interface informa o limite sem repetir a senha.
- [ ] A validação do limite funciona com caracteres de um byte e com caracteres UTF-8 de múltiplos bytes.
- [ ] Uma senha recusada pelo servidor apresenta a mensagem retornada, sem exibir o valor digitado.

## Pendências

Nenhuma.

---

**Área:** Frontend · **Módulo:** Autenticação e Acessos · **Task vigente:** [TASK-AUTH-020](../../../docs/09-tasks/frontend/task-auth-020-remover-confirmacao-e-politica-de-senha-na-interface.md)
