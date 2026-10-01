---
tipo: task
status: rascunho
identificador: TASK-AUTH-016
modulo: autenticacao-e-acessos
area: backend
execucao: concluida
atualizado_em: 2026-10-01
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-01
tags:
  - tipo/task
  - status/rascunho
  - area/backend
  - modulo/autenticacao-e-acessos
  - execucao/concluida
---

# TASK-AUTH-016 — Vincular o refresh token ao dispositivo

## Objetivo

Vincular o refresh token a um dispositivo, ampliar sua validade para 7 dias e permitir revogação por sessão, por dispositivo e por usuário.

## Contexto

Módulo de Autenticação e Acessos. O [ADR-005](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) vincula o refresh token a usuário, sessão e dispositivo, e estende sua validade de 1 dia para 7 dias.

A ampliação da validade aumenta a janela em que um aparelho perdido mantém acesso. A contenção passa a depender de dois mecanismos: o desbloqueio local exigido pelo aplicativo, tratado na [TASK-AUTH-019](../frontend/task-auth-019-dispositivo-e-desbloqueio-local.md), e a revogação por dispositivo, que é o escopo desta task.

Esta versão foi revisada durante a execução, em 2026-09-30, por decisão de Eduardo Kipper:

- os campos que a task toca seguem o contrato em camelCase, antecipando somente esse trecho da [TASK-AUTH-023](task-auth-023-migrar-para-camelcase-e-api-v1.md);
- a revogação após a **alteração** de senha passa para a [TASK-AUTH-032](task-auth-032-alterar-senha-autenticada.md), porque a rota `POST /auth/password/change` ainda não existe no backend e o efeito da alteração sobre as sessões é pendência do contrato e de `RN-AUTH-10`;
- a resposta HTTP 400 com `VALIDATION_ERROR` fica com a [TASK-AUTH-025](task-auth-025-validacao-estrita-http-400.md), que implementa o tratamento global de validação do [ADR-011](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md).

## Escopo

- Receber e persistir o identificador de dispositivo enviado pelo aplicativo no login;
- vincular cada refresh token a usuário, sessão e dispositivo;
- alterar a validade do refresh token para 7 dias;
- implementar revogação por sessão, por dispositivo e por usuário, como casos de uso da aplicação;
- negar a renovação quando o dispositivo tiver sido revogado;
- manter a rotação e a detecção de reutilização já previstas;
- adotar o camelCase do contrato no corpo do login (`email`, `password`, `deviceIdentifier`), no corpo da renovação (`refreshToken`) e nos campos de token das respostas de login e renovação (`accessToken`, `refreshToken`, `tokenType`, `expiresIn`, `refreshExpiresIn`, `user`).

## Fora do escopo

- Geração e guarda do identificador no aplicativo, tratadas na TASK-AUTH-019;
- tela de sessões ativas, ainda não especificada em nenhuma Feature Spec;
- verificação do desbloqueio biométrico, que o backend não realiza e não tem como realizar;
- rota ou serviço que dispara a revogação por sessão, por dispositivo ou por usuário;
- rota de alteração de senha e revogação após a alteração, tratadas na TASK-AUTH-032;
- resposta HTTP 400 com `VALIDATION_ERROR`, tratada na TASK-AUTH-025;
- campos da janela de sessão, tratados na [TASK-AUTH-015](task-auth-015-sessao-deslizante.md), e as demais rotas e o prefixo `/api/v1`, tratados na TASK-AUTH-023.

## Regras e referências

- [ADR-005 — Ciclo de vida dos tokens e sessões](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md), seções "Refresh token e dispositivo", "Renovação" e "Retorno sem digitar a senha";
- [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md), `RN-AUTH-03` e `RN-AUTH-10`;
- [ADR-006 — Proteção e armazenamento de senhas](../../02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md);
- [ADR-010 — camelCase nos contratos públicos](../../02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md);
- [Contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), `LoginRequest`, `RefreshTokenRequest` e `AUTH_REFRESH_FAILED`;
- [TASK-DOC-017](../documentacao/task-doc-017-atualizar-contrato-openapi-autenticacao.md), que registra o identificador de dispositivo no contrato.

## Requisitos técnicos

- Validade do refresh token: 604800 s;
- o identificador de dispositivo é um valor opaco recebido do cliente; o backend não o interpreta nem deriva dado dele;
- somente o hash do refresh token é persistido, em SHA-256 com pepper em segredo gerenciado;
- a rotação mantém `replacedByTokenId`;
- a reutilização de um token substituído revoga a cadeia da sessão, marca a sessão como comprometida e registra evento de segurança;
- a revogação por dispositivo alcança todas as sessões e refresh tokens daquele dispositivo.

## Critérios de aceite

- [x] Um login sem identificador de dispositivo é recusado pela validação, sem verificar a senha. O código HTTP 400 com `VALIDATION_ERROR` é critério da TASK-AUTH-025.
- [x] Um refresh token emitido está associado ao usuário, à sessão e ao dispositivo informados no login.
- [x] Um refresh token com 7 dias completos retorna HTTP 401 na renovação.
- [x] A renovação devolve um novo refresh token e invalida o anterior.
- [x] O reuso de um refresh token já substituído revoga a cadeia da sessão e registra evento de segurança.
- [x] Após a revogação de um dispositivo, a renovação com refresh token daquele dispositivo retorna HTTP 401, e as sessões de outros dispositivos do mesmo usuário permanecem ativas.
- [x] Após a redefinição da senha, todos os refresh tokens do usuário são revogados, em todos os dispositivos.
- [x] O valor bruto do refresh token não aparece em nenhuma consulta ao banco nem em log.

## Pendências

> **PENDENTE:** definir no contrato o tamanho máximo de `deviceIdentifier`. O backend limita o campo a 255 caracteres, como limite técnico da coluna.

O disparo da revogação por usuário na inativação, que o caso de uso desta task ainda não expõe, é tratado na [TASK-AUTH-031](task-auth-031-expor-revogacao-imediata-por-usuario.md) e na [TASK-USER-002](task-user-002-inativar-usuario-com-revogacao-imediata.md).
