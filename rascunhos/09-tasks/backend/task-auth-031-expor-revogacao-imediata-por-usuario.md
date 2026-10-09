---
tipo: task
status: rascunho
identificador: TASK-AUTH-031
modulo:
  - autenticacao-e-acessos
  - usuarios
area: backend
atualizado_em: 2026-10-08
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - area/backend
  - modulo/autenticacao-e-acessos
  - modulo/usuarios
  - execucao/concluida
execucao: concluida
---

# TASK-AUTH-031 — Expor revogação imediata por usuário

## Objetivo

Permitir que o Serviço de Usuários ordene à Auth API a revogação imediata de todas as sessões e refresh tokens de um usuário durante a inativação, tornando também inutilizáveis os access tokens já emitidos.

## Contexto

O [ADR-005 — Ciclo de vida dos tokens e sessões](../../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) e o [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../../docs/02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md) exigem efeito imediato. Consultar a situação somente na renovação, como faz a [TASK-AUTH-030 — Separar a credencial e consultar o Serviço de Usuários](../../../docs/09-tasks/backend/task-auth-030-separar-credencial-e-consultar-servico-de-usuarios.md), deixa um access token existente utilizável por até 15 minutos.

A revisão aprovada do [ADR-025 — Dados de usuário na autenticação](../../../docs/02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md) mantém a consulta na renovação como defesa adicional e define um comando síncrono de revogação para a inativação.

## Escopo

- Expor ao Serviço de Usuários uma operação interna de revogação por identificador de usuário;
- revogar, em uma única transação da Auth API, todas as sessões ativas e todos os refresh tokens do usuário;
- tornar a operação idempotente e segura para repetição após timeout;
- confirmar sucesso somente depois da persistência da revogação;
- impedir que uma renovação concorrente deixe sessão ou refresh token utilizável depois da confirmação;
- fazer a validação de toda requisição protegida rejeitar access token cujo `sessionId` pertença a sessão encerrada ou revogada;
- registrar auditoria da solicitação e do resultado sem incluir tokens ou dados pessoais desnecessários.

## Fora do escopo

- Alterar a situação cadastral do usuário, responsabilidade da [TASK-USER-002 — Inativar usuário com revogação imediata](task-user-002-inativar-usuario-com-revogacao-imediata.md);
- consultas de e-mail e situação no Serviço de Usuários, tratadas nas tasks `TASK-USER-001` e `TASK-AUTH-030`;
- revogação limitada a um dispositivo ou a uma sessão escolhida pelo usuário;
- definir a autenticação entre serviços, que depende de ADR próprio ainda não criado.

## Regras e referências

- [ADR-005 — Ciclo de vida dos tokens e sessões](../../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md), seção "Mudança durante a sessão";
- [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../../docs/02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md), seção "Efeito sobre o acesso";
- [ADR-025 — Dados de usuário na autenticação](../../../docs/02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md), seção "Inativação e revogação imediata";
- [TASK-AUTH-016 — Vincular o refresh token ao dispositivo](../../../docs/09-tasks/backend/task-auth-016-refresh-token-por-dispositivo.md), que implementa a capacidade de revogação por usuário;
- [TASK-AUTH-015 — Implementar a sessão deslizante e remover a confirmação de atividade](../../../docs/09-tasks/backend/task-auth-015-sessao-deslizante.md), quanto à verificação do estado da sessão em requisições autenticadas.

## Requisitos técnicos

- A operação recebe o identificador estável do usuário e uma chave idempotente da solicitação;
- o resultado não depende da quantidade de sessões ou tokens existentes: revogar um usuário sem sessão ativa também retorna sucesso;
- a assinatura válida e o `exp` futuro do JWT não bastam para autorizar uma requisição quando a sessão estiver revogada;
- a verificação do estado da sessão deve ocorrer no caminho comum das requisições protegidas, sem depender de cada endpoint lembrar de aplicá-la;
- a operação não recebe nem devolve access token, refresh token, senha ou hash de senha;
- falha antes da confirmação não pode ser interpretada pelo chamador como revogação concluída.

## Critérios de aceite

- [x] Dadas duas sessões ativas do mesmo usuário, uma única solicitação de revogação encerra ambas e revoga todos os seus refresh tokens.
- [x] Depois da confirmação da revogação, uma requisição com access token ainda não expirado de qualquer sessão revogada retorna HTTP 401.
- [x] Depois da confirmação da revogação, a renovação com qualquer refresh token anterior do usuário retorna HTTP 401 com `AUTH_REFRESH_FAILED`.
- [x] Repetir a mesma solicitação com a mesma chave idempotente mantém o usuário sem sessões ativas e devolve o mesmo resultado funcional.
- [x] Revogar um usuário que já não possui sessão ativa é uma operação idempotente bem-sucedida.
- [x] Uma renovação concorrente com a revogação não deixa sessão nem refresh token utilizável depois que a revogação foi confirmada.
- [x] Uma falha de persistência não produz confirmação de sucesso.
- [x] Logs e auditoria não contêm o valor bruto de access token nem de refresh token.

## Pendências

> **PENDENTE:** definir em contrato o caminho, o método e as respostas da operação interna de revogação. A execução propõe `POST /api/v1/auth/users/{userId}/sessions/revoke`, com o cabeçalho `Idempotency-Key`, no rascunho do contrato de Autenticação e Acessos, a confirmar pela revisão técnica.

> **PENDENTE:** criar e aprovar o ADR de autenticação entre serviços antes de expor a operação fora do ambiente local. Até lá, a implementação só responde com `SURA_ENV` `local` ou `test` e, nos demais ambientes, responde como rota inexistente.
