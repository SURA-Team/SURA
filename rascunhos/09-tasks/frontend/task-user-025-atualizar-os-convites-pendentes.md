---
tipo: task
status: rascunho
identificador: TASK-USER-025
execucao: concluida
modulo: usuarios
area: frontend
atualizado_em: 2026-10-30
aprovado_por: Guilherme Fischer
aprovado_em: 2026-10-30
tags:
  - tipo/task
  - status/rascunho
  - area/frontend
  - modulo/usuarios
  - execucao/concluida
---

# TASK-USER-025 — Atualizar os convites pendentes conforme a revisão de telas

## Objetivo

Atualizar no aplicativo a tela de convites pendentes, com o reenvio, o cancelamento e todos os estados, para ficar igual aos frames revisados na página REVIEW TELAS do Figma.

## Contexto

Categoria: frontend. Módulo: Usuários.

A [TASK-USER-008](../../../docs/09-tasks/frontend/task-user-008-telas-de-usuarios.md) implementou as telas de usuários no aplicativo. Depois disso, as telas foram revisadas no Figma, na página **REVIEW TELAS**, [seção USUÁRIOS → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-18290). Esta Task leva ao aplicativo a revisão destas telas:

- [USR 08 · Convites pendentes](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-20107)
- [USR 08.1 · Convites pendentes — Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-20545)
- [USR 08.2 · Convites pendentes — Vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-20592)
- [USR 08.3 · Convites pendentes — Erro de carregamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-20629)
- [USR 08.4 · Convites pendentes — Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-20665)
- [USR 08.5 · Convites pendentes — Confirmar cancelamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-20985)
- [USR 08.6 · Convites pendentes — Convite reenviado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-20701)
- [USR 08.7 · Convites pendentes — Convite cancelado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-20775)
- [USR 08.8 · Convites pendentes — Falha no reenvio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-20837)
- [USR 08.9 · Convites pendentes — Falha no cancelamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-20911)
- [USR 08.10 · Convites pendentes — Reenviando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-22348)
- [USR 08.11 · Convites pendentes — Ação indisponível](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-22422)

## Repositório e branch

- **Repositório:** `SURA-Team/sura-app`
- **Branch de trabalho:** `feature/task-user-025-atualizar-os-convites-pendentes`
- **Branch base:** `dev`

## O que deve ser feito (escopo)

- Resumo com o total de convites, os pendentes e os expirados;
- card de cada convite com e-mail, situação (Pendente ou Expirado), cargo e setor, propriedade, data de envio e de expiração, **Reenviar convite** e **Cancelar convite**;
- reenvio em andamento ("Reenviando…"), convite reenviado (prazo renovado por 24 horas) e falha no reenvio;
- confirmação de cancelamento, convite cancelado e falha no cancelamento;
- ação indisponível para a situação atual, com a lista atualizada;
- botão fixo **Convidar colaborador** no rodapé;
- estados de carregando, vazio, erro de carregamento e sem permissão.

## O que não deve ser feito (fora do escopo)

- O formulário de convite, tratado na TASK-USER-024;
- mudanças no contrato ou no backend.

## Regras e referências

- Frames revisados na página REVIEW TELAS do Figma, listados no contexto;
- [FEAT-USER-004](../../../docs/03-modulos/usuarios/features/feat-user-004-consulta-e-edicao-de-usuarios.md), [FEAT-USER-006](../../../docs/03-modulos/usuarios/features/feat-user-006-inativacao-de-usuario.md), [FEAT-USER-008](../../../docs/03-modulos/usuarios/features/feat-user-008-busca-de-usuarios-e-perfis.md), [FEAT-USER-012](../../../docs/03-modulos/usuarios/features/feat-user-012-convite-de-funcionario.md) e [FEAT-USER-013](../../../docs/03-modulos/usuarios/features/feat-user-013-autocadastro-no-primeiro-acesso.md);
- [Especificação de UX/UI — Usuários](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md);
- [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml);
- [Regras de negócio](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md), seção `RN-USER`;
- [ADR-016](../../../docs/02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md) e [ADR-026](../../../docs/02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md).

## Requisitos técnicos

- Reaproveitar os serviços, o mock de cliente e os componentes já criados na [TASK-USER-008](../../../docs/09-tasks/frontend/task-user-008-telas-de-usuarios.md);
- a ação só aparece como concluída depois da resposta de sucesso; em falha, o aplicativo informa que ela não foi concluída e permite repetir;
- a mensagem de falta de permissão não mostra o nome técnico da permissão;
- textos, cores, espaçamentos e componentes conforme os frames;
- barra de ação fixa no rodapé enquanto a tela rola, onde o frame a mostra.

## Dependências

Nenhuma Task bloqueante identificada.

## Critérios de aceite

- [x] A lista segue o frame USR 08, só com convites pendentes e expirados, e as duas ações em ambos.
- [x] Reenviar mostra o estado do frame USR 08.10 e, depois, o aviso do frame USR 08.6 com o novo prazo; em falha, mostra o frame USR 08.8.
- [x] Cancelar pede a confirmação do frame USR 08.5; o convite cancelado sai da lista com o aviso do frame USR 08.7; em falha, o convite continua pendente com o aviso do frame USR 08.9.
- [x] Uma ação que não vale mais para a situação do convite mostra o aviso do frame USR 08.11 e atualiza a lista.
- [x] Cada estado (carregando, vazio, erro de carregamento e sem permissão) aparece na situação correspondente, como nos frames USR 08.1 a 08.4.

## Pendências

- **Registro — entrega.** Entrega no [sura-app#58](https://github.com/SURA-Team/sura-app/pull/58). Evidências dos critérios:
  - critério 1: a lista mostra só convites pendentes e expirados. O card tem os selos "Pendente" e "Expirado" com contorno, "Reenviar convite" em fundo lilás e "Cancelar convite" só em texto vermelho. O resumo omite a situação zerada, como no USR 08.7. Testes: `invitation-card.test.js` e `user-list-and-inactivation.test.js`;
  - critério 2: "Reenviando…" no botão, com as duas ações bloqueadas, e depois o aviso "Convite reenviado" com o prazo renovado por 24 horas. Em falha, o aviso de falha, que já existia desde a TASK-USER-008 e não tem teste de tela. Testes: `invitation-card.test.js` e `invitations-screen.test.js`;
  - critério 3: "Cancelar este convite?" com "Cancelar convite" e "Manter convite". O convite cancelado sai da lista com o aviso informativo "Convite cancelado". Em falha, o convite continua pendente com o aviso de falha, que já existia desde a TASK-USER-008 e não tem teste de tela. Teste: `invitations-screen.test.js`;
  - critério 4: com `USER_INVALID_STATE`, o aviso de erro "Esta ação não está disponível para a situação atual do usuário." aparece e a lista e o resumo são recarregados. Teste: `invitations-screen.test.js`, sobre o convite `ja.aceito@gmail.com` do mock;
  - critério 5: os estados carregando, vazio, erro de carregamento e sem permissão já existiam desde a TASK-USER-008. "Convidar colaborador" fica numa barra fixa abaixo da rolagem: aparece com a lista e, desabilitado, no carregamento, e some no vazio (que tem o próprio botão), no erro e sem permissão. Teste: `invitations-screen.test.js`.

> **Registro — decisões de execução.** Por decisão de Guilherme Fischer em 2026-10-30, responsável pela Task:
> - **Textos do cancelamento:** continuam dizendo "senha temporária", conforme a [Especificação de UX/UI — Usuários](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md), o [ADR-026](../../../docs/02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md) e o contrato, em que o cancelamento revoga a senha temporária. Os frames USR 08.5 e USR 08.7 dizem "o link enviado" e "o link".
> - **Botão no carregamento:** "Convidar colaborador" fica desabilitado enquanto a lista carrega, como na especificação. O USR 08.1 mostra o botão ativo.
> - **"Cancelando…":** aparece no botão durante o cancelamento, no mesmo padrão do "Reenviando…" do USR 08.10. Nenhum frame mostra esse estado.
> - **Paginação:** continua com 20 convites por página, conforme a especificação. Os frames não mostram paginação.

> **Registro — quem vê os convites.** O aplicativo segue o [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml), aprovado. Nele, `listInvitations`, `resendInvitation` e `cancelInvitation` valem só para os convites de quem convidou. A pendência abaixo continua aberta, e uma mudança virá pelo contrato.

> **PENDENTE:** **Quem vê os convites.** A [TASK-USER-008](../../../docs/09-tasks/frontend/task-user-008-telas-de-usuarios.md) registrou como pendente se, além de quem convidou, outros colaboradores com `users.invitations.create` no mesmo escopo podem ver, reenviar e cancelar o convite; a TASK-USER-009, sobre os convites pendentes por propriedade, ainda está em rascunho no [docs-sura#98](https://github.com/SURA-Team/docs-sura/pull/98). Falta essa decisão para saber quais convites a lista mostra.
