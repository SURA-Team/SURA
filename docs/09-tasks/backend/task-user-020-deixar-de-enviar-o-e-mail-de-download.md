---
tipo: task
status: aprovado
identificador: TASK-USER-020
modulo: usuarios
area: backend
execucao: concluida
atualizado_em: 2026-10-23
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-23
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/usuarios
  - execucao/concluida
---

# TASK-USER-020 — Deixar de enviar o e-mail de download no convite

## Objetivo

Retirar do Serviço de Usuários o envio do e-mail com o link de download do aplicativo, no convite e no reenvio, porque o convite passa a ser um único e-mail enviado pela Auth API.

## Contexto

Categoria: backend. Módulo: Usuários.

Por decisão de Eduardo Kipper em 2026-10-23, o convite segue a tela do Figma, com um e-mail só. A revisão do ADR-026 e dos contratos está na [TASK-DOC-048](../documentacao/task-doc-048-unificar-o-convite-em-um-e-mail.md), e o e-mail único, na [TASK-AUTH-041](task-auth-041-enviar-e-mail-unico-do-convite.md).

Na `dev` do `SURA`, em 2026-10-23, o `users-api` envia o e-mail "Convite para o SURA" depois da emissão da senha temporária, pelo `infrastructure/download_email_senders.py`, com o link de `APP_DOWNLOAD_URL`, no convite (`inviteUser`) e no reenvio (`resendInvitation`).

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/users-api`
- **Branch de trabalho:** `backend/task-user-020-sem-e-mail-de-download`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

- Retirar o envio do e-mail de download do convite e do reenvio;
- retirar o remetente, os modelos e as configurações que só existiam para esse e-mail (`APP_DOWNLOAD_URL` e as variáveis SMTP do `users-api` na composição), se nada mais os usar;
- apresentar o convite como enviado assim que a Auth API confirmar a emissão;
- atualizar os testes e o `README.md` do `users-api`.

## Fora do escopo

- O e-mail único, na TASK-AUTH-041;
- a revisão do ADR-026 e dos contratos, na TASK-DOC-048.

## Regras e referências

- Revisão do [ADR-026 — Convite e credencial temporária](../../02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md) pela TASK-DOC-048;
- [Contrato OpenAPI — Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), `inviteUser` e `resendInvitation`, depois da TASK-DOC-048;
- [TASK-USER-005](../../09-tasks/backend/task-user-005-implementar-cadastro-de-usuario.md), que implementou o convite.

## Critérios de aceite

- [x] Um convite na composição local não gera nenhum e-mail do `users-api` no Mailpit; só o e-mail único da Auth API chega.
- [x] O reenvio também não gera e-mail do `users-api`.
- [x] Com a Auth API indisponível, o convite continua sem ser apresentado como enviado, como hoje.
- [x] Nenhum código, configuração ou teste do envio de download fica sem uso no `users-api`.

## Pendências

> **PENDENTE:** depende da aprovação da TASK-DOC-048 e deve chegar à `dev` junto com a TASK-AUTH-041.
