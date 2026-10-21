---
tipo: task
status: aprovado
identificador: TASK-AUTH-039
execucao: concluida
modulo: autenticacao-e-acessos
area: backend
atualizado_em: 2026-10-21
aprovado_por: João Emanuel Danielski
aprovado_em: 2026-10-21
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/autenticacao-e-acessos
  - execucao/concluida
---

# TASK-AUTH-039 — Concluir a troca de senha no primeiro acesso

## Objetivo

Implementar na Auth API a troca de senha do primeiro acesso pela operação `changePassword`, com a senha temporária como senha atual. Concluída a troca, a senha temporária deixa de valer, a sessão atual deixa de ser restrita e as demais sessões abertas com a senha temporária são revogadas (`RF-AUTH-26`, `RN-AUTH-39`). Enquanto a troca não for concluída, a sessão restrita só aceita a troca, a identidade do usuário autenticado e o encerramento da sessão (`RN-AUTH-38`).

## Contexto

Módulo de Autenticação e Acessos, no primeiro acesso do convidado definido pelo [ADR-026 — Convite e credencial temporária](../../02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md) (status: Aceito).

A TASK-AUTH-037 entrega a emissão da senha temporária e o login com ela, que abre uma sessão restrita com `passwordChangeRequired: true`. Ela deixava fora do escopo a troca de senha e os seus efeitos sobre a senha temporária, apontando para a [TASK-AUTH-032 — Implementar a alteração de senha autenticada](task-auth-032-alterar-senha-autenticada.md). A TASK-AUTH-036 fazia o mesmo apontamento. A TASK-AUTH-032, porém, foi aprovada em 2026-10-01, antes do ADR-026, e trata só da alteração de senha comum: não menciona a senha temporária e não foi executada.

Sem esta Task, o primeiro acesso fica incompleto de três formas:

- o convidado entra com a senha temporária, mas não consegue concluir a troca, porque a rota `changePassword` não existe no backend;
- quando a troca existir, se ela não invalidar a senha temporária, quem tiver lido o e-mail de primeiro acesso continua entrando com ela até completar as 24 horas da emissão;
- a sessão restrita usa as demais rotas protegidas como uma sessão comum, o que contraria o ADR-026.

O segundo ponto foi levantado em 2026-10-21, na revisão do pull request de código da TASK-AUTH-037 ([SURA-Team/SURA#80](https://github.com/SURA-Team/SURA/pull/80)): na implementação entregue, o login testa a senha definitiva e, se ela não confere, aceita a senha temporária ainda vigente.

Os demais serviços (Serviço de Usuários, Estrutura Organizacional e Arquivos) resolvem as permissões pela `getCurrentUserPermissions` (`GET /api/v1/auth/me/permissions`) e já repassam ao cliente o HTTP 403 com `AUTH_PASSWORD_CHANGE_REQUIRED` quando a Auth API o devolve. Por isso, a negação da sessão restrita é feita só na Auth API.

Esta Task cobre só a troca feita numa sessão restrita. A alteração de senha comum, numa sessão aberta com a senha definitiva, continua na TASK-AUTH-032, com as pendências dela.

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/auth-api`
- **Branch base:** `dev`
- **Branch de trabalho:** `backend/task-auth-039-concluir-a-troca-de-senha-no-primeiro-acesso`
- **Responsável:** João Emanuel Danielski

## Escopo

- Expor `POST /api/v1/auth/password/change` (`changePassword`), protegida por access token válido, com `currentPassword` e `newPassword` conforme `ChangePasswordRequest`;
- numa sessão restrita, aceitar em `currentPassword` a senha temporária vigente do usuário;
- numa sessão que não é restrita, recusar a troca com HTTP 403 e `FORBIDDEN`, sem alterar nada, até a execução da TASK-AUTH-032;
- validar a nova senha pela política do ADR-006 e recusar a nova senha igual à senha temporária (`RN-AUTH-40`);
- gravar o hash da nova senha como senha definitiva;
- na mesma confirmação, invalidar a senha temporária, retirar a restrição da sessão atual e revogar as demais sessões e refresh tokens abertos com a senha temporária;
- numa sessão restrita, negar as demais rotas protegidas da Auth API com HTTP 403 e `AUTH_PASSWORD_CHANGE_REQUIRED`, inclusive a `getCurrentUserPermissions`, e aceitar só `changePassword`, `getCurrentUser` e `logout` (`RN-AUTH-38`, ADR-026);
- limitar as requisições da rota com o mesmo mecanismo e os mesmos valores de `forgotPassword` e `resetPassword`: 5 requisições a cada 300 segundos;
- registrar o evento de auditoria da troca obrigatória concluída, sem nenhuma das senhas.

## Fora do escopo

- A alteração de senha numa sessão que não é restrita e o efeito dela sobre as sessões, que continuam na TASK-AUTH-032;
- a negação nos demais serviços, que já repassam o HTTP 403 com `AUTH_PASSWORD_CHANGE_REQUIRED` recebido da `getCurrentUserPermissions`;
- a emissão, a revogação e o login com a senha temporária, entregues pela TASK-AUTH-037;
- a tela de troca de senha no aplicativo.

## Regras e referências

- [ADR-026 — Convite e credencial temporária](../../02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md), seções "Troca obrigatória no primeiro acesso", "Exceção ao ADR-019" e "Auditoria";
- [ADR-006 — Proteção e armazenamento de senhas](../../02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md), quanto à política de senha e ao limite de 72 bytes;
- [ADR-008 — Retenção e integridade da auditoria](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md);
- [ADR-019 — Respostas e erros de autorização](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md);
- [Requisitos funcionais de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/requisitos-funcionais.md), `RF-AUTH-24` e `RF-AUTH-26`;
- [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md), `RN-AUTH-38`, `RN-AUTH-39` e `RN-AUTH-40`;
- [FEAT-AUTH-009 — Primeiro acesso com senha temporária](../../03-modulos/autenticacao-e-acessos/features/feat-auth-009-primeiro-acesso-com-senha-temporaria.md);
- [Contrato OpenAPI — Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), operação `changePassword`, schema `ChangePasswordRequest` e resposta `PasswordChangeRequired`.

## Dependências

Depende de: TASK-AUTH-037, que cria a senha temporária e a sessão restrita. O pull request de código dela ([SURA-Team/SURA#80](https://github.com/SURA-Team/SURA/pull/80)) recebeu merge na `dev` em 2026-10-21.

Relacionada a: [TASK-AUTH-032](task-auth-032-alterar-senha-autenticada.md), que implementa a mesma rota para a sessão comum. Quem executar a TASK-AUTH-032 deve reaproveitar a rota criada por esta Task e retirar a recusa da sessão comum.

## Requisitos técnicos

- A rota exige access token válido; sem ele, responde HTTP 401 com `AUTH_ACCESS_TOKEN_FAILED`;
- senha atual incorreta, ou senha temporária invalidada ou vencida, responde HTTP 401 com `AUTH_ACCESS_TOKEN_FAILED`, conforme o contrato, sem alterar nada;
- numa sessão que não é restrita, a rota responde HTTP 403 com `FORBIDDEN` e `details` vazio, porque a recusa não decorre de uma permissão;
- nova senha igual à senha temporária responde HTTP 400 com `VALIDATION_ERROR` no campo `newPassword` (`RN-AUTH-40`);
- `currentPassword` e `newPassword` acima de 72 bytes em UTF-8 são rejeitados com HTTP 400 e `VALIDATION_ERROR`, sem truncagem;
- a gravação da senha definitiva, a invalidação da senha temporária, a retirada da restrição e a revogação das demais sessões ocorrem numa só transação: ou tudo é confirmado, ou nada muda;
- a restrição é verificada no mesmo ponto em que a requisição protegida já verifica se a sessão está ativa, sem consulta a outro serviço (ADR-026);
- a resposta de sucesso é HTTP 200 com `MessageEnvelope`;
- acima do limite, a rota responde HTTP 429; sem o controle de limite disponível, HTTP 503, como em `forgotPassword` e `resetPassword`;
- nenhuma das senhas, nem os hashes, aparece em resposta, log ou evento de auditoria.

## Critérios de aceite

- [x] Numa sessão restrita, a troca com a senha temporária vigente em `currentPassword` e uma nova senha válida retorna HTTP 200 com `MessageEnvelope`.
- [x] Depois da troca, o login com a senha temporária retorna HTTP 401 com `AUTH_LOGIN_FAILED`, e o login com a nova senha retorna HTTP 200 com `passwordChangeRequired: false`.
- [x] Depois da troca, a renovação da sessão atual devolve `passwordChangeRequired: false`.
- [x] Depois da troca, a renovação de outra sessão aberta com a mesma senha temporária retorna HTTP 401.
- [x] Uma troca com `currentPassword` incorreto retorna HTTP 401 com `AUTH_ACCESS_TOKEN_FAILED`, e a senha temporária continua entrando.
- [x] Uma nova senha igual à senha temporária retorna HTTP 400 com `VALIDATION_ERROR` no campo `newPassword`, e nada é alterado.
- [x] Uma nova senha sem alguma das quatro classes do ADR-006, ou acima de 72 bytes em UTF-8, retorna HTTP 400 com `VALIDATION_ERROR`, e nada é alterado.
- [x] Uma troca sem access token retorna HTTP 401 com `AUTH_ACCESS_TOKEN_FAILED`.
- [x] Uma troca numa sessão que não é restrita retorna HTTP 403 com `FORBIDDEN`, e a senha do usuário não muda.
- [x] Numa sessão restrita, `getCurrentUserPermissions` retorna HTTP 403 com `AUTH_PASSWORD_CHANGE_REQUIRED`, enquanto `getCurrentUser` e `logout` retornam HTTP 200.
- [x] Depois da troca, `getCurrentUserPermissions` na sessão atual retorna HTTP 200.
- [x] A sexta requisição de troca em 300 segundos retorna HTTP 429.
- [x] Uma falha simulada durante a confirmação mantém a senha temporária válida, a sessão restrita e as demais sessões ativas.
- [x] A troca concluída gera um evento de auditoria, e nenhum evento, log ou resposta contém as senhas ou os hashes.
- [x] O contrato de Autenticação e Acessos marca `changePassword` e a resposta `PasswordChangeRequired` conforme o que foi implementado, e o teste de contrato confirma que a implementação coincide com ele.

## Decisões

Decisões de João Emanuel Danielski, responsável por esta Task, em 2026-10-21:

- a negação das demais rotas protegidas na sessão restrita (`RN-AUTH-38`) entra nesta Task, para o primeiro acesso chegar completo à homologação, como pede a TASK-AUTH-037;
- numa sessão que não é restrita, `changePassword` responde HTTP 403 com `FORBIDDEN` e `details` vazio até a execução da TASK-AUTH-032;
- o limite de requisições da rota é o mesmo de `forgotPassword` e `resetPassword`: 5 a cada 300 segundos;
- o validador da política do ADR-006 é criado nesta Task, com os nomes da TASK-AUTH-017 (`validate_new_password`), e usado só pela `changePassword`; o `resetPassword` continua com a TASK-AUTH-017;
- uma falha durante a confirmação da troca responde HTTP 503 com `SERVICE_UNAVAILABLE`, sem nada alterado, e é auditada.

## Pendências

Nenhuma. O 403 da sessão comum, o 503 da confirmação e os valores do limite estão no [Contrato OpenAPI — Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), na operação `changePassword`, registrados junto com a entrega ([SURA-Team/SURA#86](https://github.com/SURA-Team/SURA/pull/86)).
