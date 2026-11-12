---
tipo: task
status: aprovado
identificador: TASK-USER-019
execucao: concluida
modulo: usuarios
area: frontend
atualizado_em: 2026-10-23
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-23
tags:
  - tipo/task
  - status/aprovado
  - area/frontend
  - execucao/concluida
  - modulo/usuarios
---

# TASK-USER-019 — Tratar no convite a recusa por cargo sem perfil

## Objetivo

Mostrar no convite uma mensagem própria quando o servidor recusar o cargo escolhido por não ter perfil (`JOB_TITLE_WITHOUT_ROLES`), em vez de tratar a recusa como falha de conexão.

## Contexto

Categoria: frontend. Módulo: Usuários.

No teste de 2026-10-22, o convite foi recusado com HTTP 409 `JOB_TITLE_WITHOUT_ROLES`, porque o cargo não tinha perfil, e o aplicativo mostrou "Não foi possível enviar o convite — Verifique sua conexão e tente novamente". A mensagem leva a pessoa a repetir o envio, que continuará sendo recusado.

Na `dev` do `sura-app`, `getInvitationErrorFeedback` (`src/features/users/invitation-form-model.js`) trata `USER_EMAIL_ALREADY_IN_USE`, `USER_INVITATION_ALREADY_PENDING`, `USER_EMAIL_BELONGS_TO_INACTIVE_USER`, `VALIDATION_ERROR` e `FORBIDDEN`; qualquer outro código cai no caso de indisponibilidade. O [Contrato OpenAPI — Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), na resposta `InvitationConflict`, diz que, com `JOB_TITLE_WITHOUT_ROLES`, "o cliente orienta a vincular perfis ao cargo". A [Especificação de UX/UI — Usuários](../../05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md) não tem texto para esse caso. O texto mais próximo está na seção 6.1 das [Mensagens de Vínculos](../../05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-vinculos.md): "Este cargo ainda não tem perfil e não pode receber convites. Selecione ao menos um perfil e salve."

## Repositório e branch

- **Repositório:** [`SURA-Team/sura-app`](https://github.com/SURA-Team/sura-app)
- **Branch de trabalho:** `feature/task-user-019-cargo-sem-perfil-no-convite`
- **Branch base:** `dev`
- **Responsável:** Eduardo Kipper

## Escopo

- Tratar `JOB_TITLE_WITHOUT_ROLES` em `getInvitationErrorFeedback`, destacando o campo de cargo com a mensagem definida, sem o alerta de conexão e sem o botão "Tentar novamente";
- manter os dados do formulário;
- oferecer o caminho para os perfis do cargo em Vínculos → Cargos a quem tem a permissão de alterá-los, se a especificação definir esse caminho.

## Fora do escopo

- Os perfis no cadastro de cargo, que dependem da [TASK-USER-015](../backend/task-user-015-consultar-perfis-e-substituir-permissoes.md);
- as demais mensagens de falha de carregamento das telas de Usuários.

## Regras e referências

- [Contrato OpenAPI — Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), `inviteUser` e `InvitationConflict`;
- [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md);
- [Especificação de UX/UI — Usuários](../../05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md), seção do convite;
- [Mensagens de Vínculos](../../05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-vinculos.md), seção 6.1.

## Critérios de aceite

- [x] Um convite recusado com HTTP 409 `JOB_TITLE_WITHOUT_ROLES` mostra a mensagem definida junto ao campo de cargo e não mostra "Verifique sua conexão".
- [x] Depois dessa recusa, os dados do formulário continuam preenchidos.
- [x] As demais recusas já tratadas continuam com o comportamento atual.
- [x] Os testes automatizados de `getInvitationErrorFeedback` cobrem `JOB_TITLE_WITHOUT_ROLES`.

## Pendências

Sem pendências. O texto da recusa e o link para Vínculos → Cargos, só para quem tem `users.jobTitleRoles.update`, foram definidos por Bianca Volpato em 2026-10-23 na seção 5.6 da [Especificação de UX/UI — Usuários](../../05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md) (docs-sura#193), e a entrega os segue ([sura-app#46](https://github.com/SURA-Team/sura-app/pull/46)).
