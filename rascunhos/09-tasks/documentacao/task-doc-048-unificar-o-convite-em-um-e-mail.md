---
tipo: task
status: rascunho
identificador: TASK-DOC-048
modulo:
  - usuarios
  - autenticacao-e-acessos
area: documentacao
atualizado_em: 2026-10-23
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - area/documentacao
  - modulo/usuarios
  - modulo/autenticacao-e-acessos
---

# TASK-DOC-048 — Unificar o convite em um e-mail, como no Figma

## Objetivo

Revisar o ADR-026, o contrato de Autenticação e Acessos, o contrato de Usuários e o Conteúdo dos e-mails do convite para que o convidado receba **um único e-mail**, com a senha temporária e o link de download do aplicativo, como na tela do Figma.

## Contexto

Categoria: documentação. Módulos: Usuários e Autenticação e Acessos.

No teste de 2026-10-22, o convite gerou dois e-mails no Mailpit: um com o link de download e outro com a senha temporária. Isso segue o [ADR-026 — Convite e credencial temporária](../../../docs/02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md) (aprovado), que divide o envio: a Auth API gera a senha e envia o e-mail de primeiro acesso, para que a senha não passe pelo Serviço de Usuários ([ADR-025 — Dados de usuário na autenticação](../../../docs/02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md)), e o Serviço de Usuários envia depois o e-mail com o link de download (seção "Comando de emissão da credencial temporária", passo 6). O [Conteúdo e Mensagens — E-mails do Convite](../../../docs/05-experiencia-do-usuario/conteudo-e-mensagens/conteudo-dos-e-mails-do-convite.md) dividiu em dois textos a tela do e-mail de boas-vindas enviada por Bianca Volpato em 2026-10-08, que reunia senha e download numa mensagem só, e deixou pendente a confirmação com UX/UI.

**Decisão de Eduardo Kipper em 2026-10-23:** o convite segue o Figma, com um único e-mail.

Para não fazer a senha passar pelo Serviço de Usuários, a forma que preserva o ADR-025 é a Auth API enviar o e-mail único, já que é ela quem conhece a senha. O link de download não é segredo.

## Repositório e branch

- **Repositório:** [`SURA-Team/docs-sura`](https://github.com/SURA-Team/docs-sura)
- **Branch de trabalho:** `docs/task-doc-048-e-mail-unico-do-convite`
- **Branch base:** `main`
- **Responsável:** PENDENTE

## Escopo

- Propor em `rascunhos/` a revisão do ADR-026: a Auth API envia, na emissão e no reenvio, um único e-mail com a senha temporária e o link de download; o Serviço de Usuários deixa de enviar o e-mail de download; a decisão de 2026-10-23 fica registrada no ADR, com a alternativa de dois e-mails descrita em "Alternativas consideradas";
- atualizar a descrição de `issueTemporaryPassword` no contrato de Autenticação e Acessos (e-mail de convite com senha e link) e, se a origem do link exigir, o corpo da operação;
- atualizar as descrições de `inviteUser` e `resendInvitation` no contrato de Usuários, que hoje citam o e-mail de download enviado pelo Serviço de Usuários;
- reescrever o Conteúdo e Mensagens — E-mails do Convite para um e-mail só, partindo do texto da tela do Figma, com o link do frame, e retirar a pendência do desdobramento;
- apontar as Tasks de implementação: [TASK-AUTH-041](../backend/task-auth-041-enviar-e-mail-unico-do-convite.md) e [TASK-USER-020](../backend/task-user-020-deixar-de-enviar-o-e-mail-de-download.md).

## Fora do escopo

- A implementação, nas Tasks citadas;
- o link definitivo de download, que depende da TASK-INFRA-012.

## Regras e referências

- [ADR-026 — Convite e credencial temporária](../../../docs/02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md), seções "Comando de emissão da credencial temporária" e "Reenvio e cancelamento";
- [ADR-025 — Dados de usuário na autenticação](../../../docs/02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md);
- [Contrato OpenAPI — Autenticação e Acessos](../../../docs/04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), `issueTemporaryPassword`;
- [Contrato OpenAPI — Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml), `inviteUser` e `resendInvitation`;
- [Conteúdo e Mensagens — E-mails do Convite](../../../docs/05-experiencia-do-usuario/conteudo-e-mensagens/conteudo-dos-e-mails-do-convite.md);
- [TASK-DOC-041](../../../docs/09-tasks/documentacao/task-doc-041-atualizar-acervo-para-cadastro-por-convite.md), que registrou a decisão de 2026-10-06.

## Critérios de aceite

- [ ] Há em `rascunhos/` a revisão do ADR-026 com o e-mail único enviado pela Auth API, a decisão de Eduardo Kipper de 2026-10-23 e a alternativa de dois e-mails descrita.
- [ ] A revisão mantém que a senha temporária não passa pelo Serviço de Usuários.
- [ ] `issueTemporaryPassword`, `inviteUser` e `resendInvitation` descrevem um único e-mail, e o reenvio manda de novo o mesmo e-mail único.
- [ ] O Conteúdo e Mensagens — E-mails do Convite traz um só texto, com senha, link de download e o link do frame do Figma, sem a pendência do desdobramento.
- [ ] Os dois arquivos OpenAPI alterados passam na validação usada no repositório.

## Pendências

> **PENDENTE:** definir de onde a Auth API obtém o link de download: (a) configuração própria da Auth API, sem mudança no corpo de `issueTemporaryPassword`; ou (b) informado pelo Serviço de Usuários na chamada, o que muda o contrato. Proposta: (a), porque o link é o mesmo para todos os convites.

> **PENDENTE:** a ação "Copiar senha" da tela continua sem validação (Conteúdo e Mensagens — E-mails do Convite, Pendências).
