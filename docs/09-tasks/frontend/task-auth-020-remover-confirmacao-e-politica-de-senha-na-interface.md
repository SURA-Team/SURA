---
tipo: task
status: aprovado
identificador: TASK-AUTH-020
modulo: autenticacao-e-acessos
area: frontend
execucao: concluida
atualizado_em: 2026-10-05
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-05
tags:
  - tipo/task
  - status/aprovado
  - area/frontend
  - modulo/autenticacao-e-acessos
  - execucao/concluida
---

# TASK-AUTH-020 — Remover a confirmação de atividade e aplicar a política de senha na interface

## Objetivo

Retirar do aplicativo a interface de confirmação de atividade da sessão, aplicar a política de composição de quatro classes e impedir o envio de senhas superiores a 72 bytes em UTF-8.

## Contexto

Módulo de Autenticação e Acessos, aplicativo React Native. O [ADR-005](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) descontinua a confirmação de atividade: a sessão passa a ser renovada pelo próprio uso, e o backend deixa de emitir aviso de expiração iminente. O [ADR-006 — Proteção e armazenamento de senhas](../../02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md) (status: Aceito) mantém as quatro classes obrigatórias e substitui o máximo de 128 caracteres pelo limite de 72 bytes em UTF-8, sem truncagem.

## Escopo

- Remover o temporizador, o aviso e o diálogo de confirmação de atividade;
- remover a chamada a `POST /auth/session/confirm-activity` e o tratamento de `AUTH_CONFIRM_ACTIVITY_FAILED`;
- deixar de ler `activityPromptAfter` e `requiresActivityConfirmation`;
- disponibilizar a validação da composição da nova senha e um indicador que mostra qual classe falta enquanto o usuário digita, para uso nas telas de nova senha;
- impedir o envio de entradas de senha superiores a 72 bytes em UTF-8 no login e disponibilizar a mesma validação para as telas de nova senha;
- tratar o HTTP 401 por sessão encerrada levando ao fluxo de retomada da [TASK-AUTH-019](task-auth-019-dispositivo-e-desbloqueio-local.md).

## Fora do escopo

- Aviso local de inatividade iminente, se for desejado: é decisão de UX e depende da [TASK-UX-009](../ux-ui/task-ux-009-desbloqueio-local-e-remocao-da-confirmacao.md);
- validação no servidor, tratada na [TASK-AUTH-017](../backend/task-auth-017-bcrypt-custo-12-e-politica-de-senha.md), que continua sendo a fonte de verdade;
- telas de nova senha: a redefinição é tratada na [TASK-AUTH-033](task-auth-033-fluxo-de-redefinicao-de-senha-no-aplicativo.md), e o cadastro e a alteração de senha dependem das definições registradas em Pendências.

## Regras e referências

- [ADR-005 — Ciclo de vida dos tokens e sessões](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md);
- [ADR-006 — Proteção e armazenamento de senhas](../../02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md) (status: Aceito);
- [FEAT-AUTH-003 — Confirmação de atividade da sessão](../../03-modulos/autenticacao-e-acessos/features/feat-auth-003-confirmacao-de-atividade-da-sessao.md), descontinuada pela [TASK-DOC-018](../documentacao/task-doc-018-descontinuar-confirmacao-de-atividade.md);
- [FEAT-AUTH-006 — Redefinição de senha](../../03-modulos/autenticacao-e-acessos/features/feat-auth-006-redefinicao-de-senha.md).

## Requisitos técnicos

- A validação no cliente é conveniência e não substitui a do servidor: a composição é aplicada apenas à criação, alteração e redefinição, enquanto o limite de 72 bytes em UTF-8 vale também para o login;
- o tamanho é calculado sobre a codificação UTF-8, e a entrada nunca é truncada para caber no limite;
- o aplicativo nunca registra a senha digitada em log nem em relatório de erro;
- nenhuma tela deve depender de `activityPromptAfter` ou `requiresActivityConfirmation` após esta entrega.

## Critérios de aceite

- [x] Nenhuma tela exibe diálogo ou temporizador de confirmação de atividade.
- [x] O aplicativo não chama `POST /auth/session/confirm-activity` em nenhum fluxo.
- [x] Uma busca no código do aplicativo por `activityPromptAfter`, `requiresActivityConfirmation` e `confirmSessionActivity` não retorna ocorrência.
- [x] Um HTTP 401 por sessão encerrada leva ao fluxo de retomada com desbloqueio local, sem mensagem de erro técnica.
- [x] O indicador de composição da nova senha mostra quais das quatro classes ainda faltam.
- [x] A validação da nova senha recusa uma senha com menos de 8 caracteres.
- [x] Uma entrada com exatamente 72 bytes em UTF-8 pode ser submetida quando atende às demais regras aplicáveis.
- [x] Uma entrada com mais de 72 bytes em UTF-8 não é submetida no login, e a interface informa o limite sem repetir a senha.
- [x] A validação do limite funciona com caracteres de um byte e com caracteres UTF-8 de múltiplos bytes.

> **Observação:** em 2026-10-05, os critérios que exigiam as telas de cadastro, alteração e redefinição foram ajustados, porque essas telas não existem no aplicativo e não pertencem ao escopo desta Task. A aplicação da política na redefinição, inclusive o tratamento de uma senha recusada pelo servidor, passou para a [TASK-AUTH-033](task-auth-033-fluxo-de-redefinicao-de-senha-no-aplicativo.md). O cadastro e a alteração de senha permanecem em Pendências.

## Pendências

> **PENDENTE:** a política de senha ainda precisa ser aplicada à senha criada no cadastro e à alteração de senha pelo usuário autenticado, que não têm tela no aplicativo. O cadastro depende do primeiro acesso, ainda indefinido na [FEAT-USER-003 — Link de acesso para o novo usuário](../../03-modulos/usuarios/features/feat-user-003-link-de-acesso.md); a alteração (`RF-AUTH-24`) tem o backend previsto na [TASK-AUTH-032 — Implementar a alteração de senha autenticada](../backend/task-auth-032-alterar-senha-autenticada.md), ainda não executada, mas não tem wireframe nem Task de frontend. Pendência registrada também na [TASK-AUTH-033](task-auth-033-fluxo-de-redefinicao-de-senha-no-aplicativo.md#pendências).

> **PENDENTE:** o ADR-006 não define quais caracteres contam como maiúscula, minúscula, número e símbolo. O cliente adota as categorias Unicode de letra maiúscula, letra minúscula e número, e trata como símbolo qualquer caractere que não seja letra, número ou espaço. A definição precisa ser confirmada e alinhada com a validação do servidor na [TASK-AUTH-017](../backend/task-auth-017-bcrypt-custo-12-e-politica-de-senha.md). Pendência registrada também na [TASK-AUTH-033](task-auth-033-fluxo-de-redefinicao-de-senha-no-aplicativo.md#pendências).

> **PENDENTE — conflito documental:** o critério retirado desta Task pedia apresentar a mensagem retornada pelo servidor quando a senha é recusada, enquanto a seção 7 do [Conteúdo e Mensagens — Recuperação e Política de Senha](../../05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-recuperacao-e-politica-de-senha.md) proíbe interpolar o conteúdo recebido do backend. A decisão passou para a [TASK-AUTH-033](task-auth-033-fluxo-de-redefinicao-de-senha-no-aplicativo.md#pendências), onde a recusa da nova senha acontece.

---

**Área:** Frontend · **Módulo:** Autenticação e Acessos · **Task vigente:** [TASK-AUTH-020](task-auth-020-remover-confirmacao-e-politica-de-senha-na-interface.md)
