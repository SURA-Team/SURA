---
tipo: task
status: aprovado
identificador: TASK-AUTH-039
modulo: autenticacao-e-acessos
area: backend
atualizado_em: 2026-10-21
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-21
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/autenticacao-e-acessos
---

# TASK-AUTH-039 — Concluir a troca de senha no primeiro acesso

## Objetivo

Implementar na Auth API a troca de senha do primeiro acesso pela operação `changePassword`, com a senha temporária como senha atual. Concluída a troca, a senha temporária deixa de valer, a sessão atual deixa de ser restrita e as demais sessões abertas com a senha temporária são revogadas (`RF-AUTH-26`, `RN-AUTH-39`).

## Contexto

Módulo de Autenticação e Acessos, no primeiro acesso do convidado definido pelo [ADR-026 — Convite e credencial temporária](../../02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md) (status: Aceito).

A TASK-AUTH-037 entrega a emissão da senha temporária e o login com ela, que abre uma sessão restrita com `passwordChangeRequired: true`. Ela deixa fora do escopo a troca de senha e os seus efeitos sobre a senha temporária, apontando para a [TASK-AUTH-032 — Implementar a alteração de senha autenticada](task-auth-032-alterar-senha-autenticada.md). A TASK-AUTH-036 faz o mesmo apontamento. A TASK-AUTH-032, porém, foi aprovada em 2026-10-01, antes do ADR-026, e trata só da alteração de senha comum: não menciona a senha temporária e não foi executada.

Sem esta Task, o primeiro acesso fica incompleto de duas formas:

- o convidado entra com a senha temporária, mas não consegue concluir a troca, porque a rota `changePassword` não existe no backend;
- quando a troca existir, se ela não invalidar a senha temporária, quem tiver lido o e-mail de primeiro acesso continua entrando com ela até completar as 24 horas da emissão.

O segundo ponto foi levantado em 2026-10-21, na revisão do pull request de código da TASK-AUTH-037 ([SURA-Team/SURA#80](https://github.com/SURA-Team/SURA/pull/80)): na implementação entregue, o login testa a senha definitiva e, se ela não confere, aceita a senha temporária ainda vigente.

Esta Task cobre só a troca feita numa sessão restrita. A alteração de senha comum, numa sessão aberta com a senha definitiva, continua na TASK-AUTH-032, com as pendências dela.

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/auth-api`
- **Branch base:** `dev`
- **Branch de trabalho:** `backend/task-auth-039-concluir-a-troca-de-senha-no-primeiro-acesso`
- **Responsável:** PENDENTE

## Escopo

- Expor `POST /api/v1/auth/password/change` (`changePassword`), protegida por access token válido, com `currentPassword` e `newPassword` conforme `ChangePasswordRequest`;
- numa sessão restrita, aceitar em `currentPassword` a senha temporária vigente do usuário;
- validar a nova senha pela política do ADR-006 e recusar a nova senha igual à senha temporária (`RN-AUTH-40`);
- gravar o hash da nova senha como senha definitiva;
- na mesma confirmação, invalidar a senha temporária, retirar a restrição da sessão atual e revogar as demais sessões e refresh tokens abertos com a senha temporária;
- registrar o evento de auditoria da troca obrigatória concluída, sem nenhuma das senhas.

## Fora do escopo

- A alteração de senha numa sessão que não é restrita e o efeito dela sobre as sessões, que continuam na TASK-AUTH-032;
- a negação das demais rotas protegidas com HTTP 403 e `AUTH_PASSWORD_CHANGE_REQUIRED` na sessão restrita (`RN-AUTH-38`), salvo decisão diferente na primeira pendência desta Task;
- a emissão, a revogação e o login com a senha temporária, entregues pela TASK-AUTH-037;
- a tela de troca de senha no aplicativo.

## Regras e referências

- [ADR-026 — Convite e credencial temporária](../../02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md), seções "Troca obrigatória no primeiro acesso" e "Auditoria";
- [ADR-006 — Proteção e armazenamento de senhas](../../02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md), quanto à política de senha e ao limite de 72 bytes;
- [ADR-008 — Retenção e integridade da auditoria](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md);
- [Requisitos funcionais de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/requisitos-funcionais.md), `RF-AUTH-24` e `RF-AUTH-26`;
- [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md), `RN-AUTH-38`, `RN-AUTH-39` e `RN-AUTH-40`;
- [FEAT-AUTH-009 — Primeiro acesso com senha temporária](../../03-modulos/autenticacao-e-acessos/features/feat-auth-009-primeiro-acesso-com-senha-temporaria.md);
- [Contrato OpenAPI — Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), operação `changePassword` e schema `ChangePasswordRequest`.

## Dependências

Bloqueada por: TASK-AUTH-037, que cria a senha temporária e a sessão restrita. O pull request de código dela ([SURA-Team/SURA#80](https://github.com/SURA-Team/SURA/pull/80)) ainda não recebeu merge na `dev`.

Relacionada a: [TASK-AUTH-032](task-auth-032-alterar-senha-autenticada.md), que implementa a mesma rota para a sessão comum. Quem executar a segunda Task deve reaproveitar a rota criada pela primeira.

## Requisitos técnicos

- A rota exige access token válido; sem ele, responde HTTP 401 com `AUTH_ACCESS_TOKEN_FAILED`;
- senha atual incorreta, ou senha temporária invalidada ou vencida, responde HTTP 401 com `AUTH_ACCESS_TOKEN_FAILED`, conforme o contrato, sem alterar nada;
- nova senha igual à senha temporária responde HTTP 400 com `VALIDATION_ERROR` no campo `newPassword` (`RN-AUTH-40`);
- `currentPassword` e `newPassword` acima de 72 bytes em UTF-8 são rejeitados com HTTP 400 e `VALIDATION_ERROR`, sem truncagem;
- a gravação da senha definitiva, a invalidação da senha temporária, a retirada da restrição e a revogação das demais sessões ocorrem numa só transação: ou tudo é confirmado, ou nada muda;
- a resposta de sucesso é HTTP 200 com `MessageEnvelope`;
- nenhuma das senhas, nem os hashes, aparece em resposta, log ou evento de auditoria.

## Critérios de aceite

- [ ] Numa sessão restrita, a troca com a senha temporária vigente em `currentPassword` e uma nova senha válida retorna HTTP 200 com `MessageEnvelope`.
- [ ] Depois da troca, o login com a senha temporária retorna HTTP 401 com `AUTH_LOGIN_FAILED`, e o login com a nova senha retorna HTTP 200 com `passwordChangeRequired: false`.
- [ ] Depois da troca, a renovação da sessão atual devolve `passwordChangeRequired: false`.
- [ ] Depois da troca, a renovação de outra sessão aberta com a mesma senha temporária retorna HTTP 401.
- [ ] Uma troca com `currentPassword` incorreto retorna HTTP 401 com `AUTH_ACCESS_TOKEN_FAILED`, e a senha temporária continua entrando.
- [ ] Uma nova senha igual à senha temporária retorna HTTP 400 com `VALIDATION_ERROR` no campo `newPassword`, e nada é alterado.
- [ ] Uma nova senha sem alguma das quatro classes do ADR-006, ou acima de 72 bytes em UTF-8, retorna HTTP 400 com `VALIDATION_ERROR`, e nada é alterado.
- [ ] Uma troca sem access token retorna HTTP 401 com `AUTH_ACCESS_TOKEN_FAILED`.
- [ ] Uma falha simulada durante a confirmação mantém a senha temporária válida, a sessão restrita e as demais sessões ativas.
- [ ] A troca concluída gera um evento de auditoria, e nenhum evento, log ou resposta contém as senhas ou os hashes.
- [ ] O contrato de Autenticação e Acessos marca `changePassword` conforme o que foi implementado, e o teste de contrato confirma que a implementação coincide com ele.

## Pendências

> **PENDENTE:** definir se a negação das demais rotas protegidas com HTTP 403 e `AUTH_PASSWORD_CHANGE_REQUIRED` (`RN-AUTH-38`) entra nesta Task. A TASK-AUTH-036 deixa essa decisão aberta, e a TASK-AUTH-037 diz que a sessão restrita sem essa negação contraria o ADR-026 e que as duas entregas devem chegar juntas à homologação.

> **PENDENTE:** definir o que `changePassword` responde numa sessão que não é restrita enquanto a TASK-AUTH-032 não for executada.

> **PENDENTE:** definir os limites de requisição da rota. O contrato prevê HTTP 429 e 503, mas não informa os valores. A mesma pendência está na TASK-AUTH-032.

> **PENDENTE:** definir o responsável por esta Task.

> **PENDENTE:** corrigir, na TASK-AUTH-036 e na TASK-AUTH-037, o apontamento da troca de senha do primeiro acesso para a TASK-AUTH-032, que deve passar a apontar para esta Task.
