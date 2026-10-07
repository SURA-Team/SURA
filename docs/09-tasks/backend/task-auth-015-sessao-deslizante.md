---
tipo: task
status: aprovado
identificador: TASK-AUTH-015
modulo: autenticacao-e-acessos
area: backend
atualizado_em: 2026-10-06
aprovado_por: João Emanuel
aprovado_em: 2026-10-06
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/autenticacao-e-acessos
  - execucao/concluida
execucao: concluida
---

# TASK-AUTH-015 — Implementar a sessão deslizante e remover a confirmação de atividade

## Objetivo

Substituir a sessão de janela fixa com confirmação explícita por uma sessão renovada pelo próprio uso, com janela de inatividade de 30 minutos e teto absoluto de 12 horas.

## Contexto

Módulo de Autenticação e Acessos. O [ADR-005](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) descontinua a confirmação de atividade, hoje implementada em `POST /auth/session/confirm-activity`. O desenho atual interrompe o usuário com o aplicativo em uso, situação comum na operação da Rede Andrade, em que o SURA é usado ao longo de todo o turno.

O backend opera hoje com 900, 86400 e 3600 segundos para access token, refresh token e sessão. Dois desses valores mudam.

## Escopo

- Registrar o instante da última atividade da sessão a cada requisição autenticada bem-sucedida;
- encerrar a sessão após 30 minutos sem requisição;
- encerrar a sessão 12 horas após sua criação, independentemente de atividade;
- remover a rota `POST /auth/session/confirm-activity` e o código de erro `AUTH_CONFIRM_ACTIVITY_FAILED`;
- remover os eventos de auditoria `SessionActivityConfirmationRequested` e `SessionActivityConfirmed`;
- permitir que a renovação crie uma nova sessão quando a anterior tiver terminado.

## Fora do escopo

- Aviso de expiração iminente na interface, que passa a ser decisão local do aplicativo;
- vínculo com dispositivo e nova validade do refresh token, tratados na [TASK-AUTH-016](task-auth-016-refresh-token-por-dispositivo.md).

## Regras e referências

- [ADR-005 — Ciclo de vida dos tokens e sessões](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md), seções "Validades", "Sessão deslizante" e "Renovação";
- `RN-AUTH-34`, `RN-AUTH-36` e `RN-AUTH-37`, descontinuadas pela [TASK-DOC-018](../documentacao/task-doc-018-descontinuar-confirmacao-de-atividade.md);
- [FEAT-AUTH-003 — Confirmação de atividade da sessão](../../03-modulos/autenticacao-e-acessos/features/feat-auth-003-confirmacao-de-atividade-da-sessao.md), descontinuada;
- [TASK-AUTH-020](../frontend/task-auth-020-remover-confirmacao-e-politica-de-senha-na-interface.md), que remove a interface correspondente.

## Requisitos técnicos

| Parâmetro | Valor |
|---|---|
| Access token | 900 s |
| Inatividade da sessão | 1800 s |
| Teto absoluto da sessão | 43200 s |

- O instante de última atividade é atualizado em toda requisição autenticada bem-sucedida, o que representa uma escrita por requisição: a implementação deve evitar que essa gravação bloqueie a resposta;
- o teto absoluto é contado a partir da criação da sessão e não é estendido por atividade;
- a renovação sobre sessão encerrada cria sessão nova, e não retorna erro.

## Critérios de aceite

- [x] Uma requisição autenticada bem-sucedida atualiza o instante de última atividade da sessão.
- [x] Após 30 minutos sem requisição, uma requisição com access token válido retorna HTTP 401.
- [x] Com requisições a cada 20 minutos, a sessão permanece ativa até completar 12 horas desde sua criação.
- [x] Ao completar 12 horas, a sessão é encerrada mesmo sob uso contínuo.
- [x] `POST /auth/session/confirm-activity` retorna HTTP 404.
- [x] Uma renovação com refresh token válido sobre sessão encerrada cria uma nova sessão e devolve novo access token.
- [x] Nenhum evento `SessionActivityConfirmationRequested` ou `SessionActivityConfirmed` é emitido.

## Pendências

Nenhuma.

---

**Área:** [Backend](../../00-governanca/areas/area-backend.md) · **Módulo:** [Autenticação e Acessos](../../00-governanca/areas/modulo-autenticacao-e-acessos.md)
