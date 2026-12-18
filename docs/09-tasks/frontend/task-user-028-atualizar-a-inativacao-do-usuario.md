---
tipo: task
status: obsoleto
identificador: TASK-USER-028
modulo: usuarios
area: frontend
atualizado_em: 2026-11-12
tags:
  - tipo/task
  - status/obsoleto
  - area/frontend
  - modulo/usuarios
---

# TASK-USER-028 — Atualizar a inativação do usuário conforme a revisão de telas

Substituída pela spec specs/015-usuarios-lista-convite-e-detalhe/ (ADR-039).

## Objetivo

Atualizar no aplicativo a inativação do usuário, com o motivo, a confirmação, os bloqueios e o resultado, para ficar igual aos frames revisados na página REVIEW TELAS do Figma.

## Contexto

Categoria: frontend. Módulo: Usuários.

A [TASK-USER-008](../../../docs/09-tasks/frontend/task-user-008-telas-de-usuarios.md) implementou as telas de usuários no aplicativo. Depois disso, as telas foram revisadas no Figma, na página **REVIEW TELAS**, [seção USUÁRIOS → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-18290). Esta Task leva ao aplicativo a revisão destas telas:

- [USR 06 · Inativar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-18913)
- [AUTH 05 · Pop-up — Atenção](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-19132)
- [AUTH 05 · Pop-up — Concluído](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-20175)
- [USR 06.1 · Inativar — Enviando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-21829)
- [USR 06.2 · Inativar — Motivo ausente](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-21871)
- [USR 06.3 · Inativar — Bloqueio pelo último responsável](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-21001)
- [USR 06.4 · Inativar — Indisponibilidade](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-21008)
- [USR 06.5 · Inativar — Usuário já inativo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-21015)
- [USR 06.6 · Inativar — Descartar alterações](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-22777)
- [USR 06.7 · Inativar — Inativado com sucesso](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-22785)
- [USR 07 · Sem permissão — Inativar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-19749)

## Repositório e branch

- **Repositório:** `SURA-Team/sura-app`
- **Branch de trabalho:** `feature/task-user-028-atualizar-a-inativacao-do-usuario`
- **Branch base:** `dev`

## O que deve ser feito (escopo)

- Tela "Inativar usuário" com o resumo do usuário e o motivo da inativação em texto livre;
- barra de ação fixa com **Cancelar** e **Inativar usuário**;
- confirmação (**Sim, inativar** e **Manter ativo**), envio em andamento e inativado com sucesso (**Voltar para usuários**);
- motivo ausente, bloqueio pelo último responsável da propriedade, indisponibilidade, usuário já inativo, descartar alterações e sem permissão.

## O que não deve ser feito (fora do escopo)

- Reativação do usuário, ver pendência;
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

- [ ] A inativação segue o frame USR 06 e não avança sem motivo, como no frame USR 06.2.
- [ ] Inativar pede a confirmação do pop-up de atenção e só aparece como concluída depois da resposta de sucesso.
- [ ] O último responsável ativo de uma propriedade não é inativado, e a tela mostra o frame USR 06.3 (`RN-USER-85`).
- [ ] Em indisponibilidade, a inativação aparece como não concluída, como no frame USR 06.4, e pode ser repetida.
- [ ] Um usuário já inativo mostra o frame USR 06.5; sair com o motivo preenchido pede a confirmação do frame USR 06.6.
- [ ] Quem não pode inativar vê o aviso do frame USR 07.

## Pendências

> **PENDENTE:** **Reativação do usuário.** A confirmação e o resultado dizem que "dá para reativar depois". A reativação de usuário ainda não tem Feature Spec nem operação no contrato: a [TASK-USER-002](../../../docs/09-tasks/backend/task-user-002-inativar-usuario-com-revogacao-imediata.md) e a [TASK-USER-007](../../../docs/09-tasks/backend/task-user-007-registrar-motivo-na-inativacao.md) a deixam fora do escopo, com recorte `posterior`. Falta decidir se o texto promete a reativação; até lá, a tela não deve oferecer ação de reativar.
