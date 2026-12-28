---
tipo: task
status: aprovado
identificador: TASK-AUTH-041
modulo: autenticacao-e-acessos
area: backend
execucao: concluida
atualizado_em: 2026-10-23
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-23
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/autenticacao-e-acessos
  - execucao/concluida
---

# TASK-AUTH-041 — Enviar o convite em um único e-mail pela Auth API

## Objetivo

Fazer a Auth API enviar, na emissão e no reenvio da senha temporária (`issueTemporaryPassword`), um único e-mail de convite com a senha temporária e o link de download do aplicativo, no texto do Conteúdo dos e-mails do convite revisado pela TASK-DOC-048.

## Contexto

Categoria: backend. Módulo: Autenticação e Acessos.

Por decisão de Eduardo Kipper em 2026-10-23, o convite segue a tela do Figma, com um e-mail só. A revisão do ADR-026, dos contratos e do texto é a [TASK-DOC-048](../documentacao/task-doc-048-unificar-o-convite-em-um-e-mail.md), da qual esta Task depende. Para preservar o [ADR-025 — Dados de usuário na autenticação](../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md), quem envia o e-mail único é a Auth API, que gera a senha; o Serviço de Usuários deixa de enviar o e-mail de download pela [TASK-USER-020](task-user-020-deixar-de-enviar-o-e-mail-de-download.md).

Na `dev` do `SURA`, em 2026-10-23, o `auth-api` envia o e-mail "Primeiro acesso - SURA" (`infrastructure/email_senders/first_access_email_senders.py` e `first_access_email_templates.py`), e o `users-api` envia "Convite para o SURA" com `APP_DOWNLOAD_URL`. Os dois assuntos já divergem do documento de conteúdo aprovado ("Boas-vindas à Rede Andrade: baixe o aplicativo S.U.R.A." e "Sua senha temporária do S.U.R.A.").

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/auth-api`
- **Branch de trabalho:** `backend/task-auth-041-e-mail-unico-do-convite`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

- Trocar o e-mail de primeiro acesso pelo e-mail único do convite, com assunto, corpo e dados variáveis do documento de conteúdo revisado, inclusive a senha temporária e o link de download;
- obter o link de download como a TASK-DOC-048 definir (proposta: configuração própria da Auth API, com valor de exemplo no `.env.example`);
- enviar o mesmo e-mail único no reenvio;
- manter as garantias do ADR-026: a emissão só é confirmada depois de gravar o hash e de o envio ser aceito, e a senha não aparece em log nem em auditoria.

## Fora do escopo

- A retirada do e-mail de download do `users-api`, na TASK-USER-020;
- o e-mail de redefinição de senha, que não muda;
- o link definitivo de download, que depende da TASK-INFRA-012.

## Regras e referências

- Revisão do [ADR-026 — Convite e credencial temporária](../../02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md) e do [Contrato OpenAPI — Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), `issueTemporaryPassword`, pela TASK-DOC-048;
- [Conteúdo e Mensagens — E-mails do Convite](../../05-experiencia-do-usuario/conteudo-e-mensagens/conteudo-dos-e-mails-do-convite.md), depois da TASK-DOC-048;
- [ADR-025 — Dados de usuário na autenticação](../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md);
- `RN-AUTH-39` e `RF-AUTH-27`.

## Critérios de aceite

- [x] Um convite na composição local gera, no Mailpit, um único e-mail da Auth API, com o assunto do documento de conteúdo, a senha temporária e o link de download.
- [x] O reenvio do convite gera um novo e-mail único, com a nova senha, e a senha anterior deixa de valer.
- [x] Sem o link de download configurado, a Auth API não sobe ou recusa a emissão conforme a TASK-DOC-048 definir, sem enviar e-mail incompleto.
- [x] Com falha no envio do e-mail, a emissão não é confirmada, como hoje.
- [x] Nenhum log nem evento de auditoria contém a senha temporária.
- [x] Os testes automatizados do envio cobrem assunto, senha e link no corpo.

## Pendências

> **PENDENTE:** depende da aprovação da TASK-DOC-048 (origem do link e texto final).

> **PENDENTE:** a TASK-AUTH-041 e a TASK-USER-020 precisam chegar juntas à `dev`; com só uma delas, o convidado recebe dois e-mails com o link ou nenhum.
