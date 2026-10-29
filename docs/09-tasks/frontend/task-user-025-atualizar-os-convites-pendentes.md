---
tipo: task
status: aprovado
identificador: TASK-USER-025
modulo: usuarios
area: frontend
atualizado_em: 2026-10-28
aprovado_por: Bianca Volpato
aprovado_em: 2026-10-28
tags:
  - tipo/task
  - status/aprovado
  - area/frontend
  - modulo/usuarios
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

- [ ] A lista segue o frame USR 08, só com convites pendentes e expirados, e as duas ações em ambos.
- [ ] Reenviar mostra o estado do frame USR 08.10 e, depois, o aviso do frame USR 08.6 com o novo prazo; em falha, mostra o frame USR 08.8.
- [ ] Cancelar pede a confirmação do frame USR 08.5; o convite cancelado sai da lista com o aviso do frame USR 08.7; em falha, o convite continua pendente com o aviso do frame USR 08.9.
- [ ] Uma ação que não vale mais para a situação do convite mostra o aviso do frame USR 08.11 e atualiza a lista.
- [ ] Cada estado (carregando, vazio, erro de carregamento e sem permissão) aparece na situação correspondente, como nos frames USR 08.1 a 08.4.

## Pendências

> **PENDENTE:** **Quem vê os convites.** A [TASK-USER-008](../../../docs/09-tasks/frontend/task-user-008-telas-de-usuarios.md) registrou como pendente se, além de quem convidou, outros colaboradores com `users.invitations.create` no mesmo escopo podem ver, reenviar e cancelar o convite; a TASK-USER-009, sobre os convites pendentes por propriedade, ainda está em rascunho no [docs-sura#98](https://github.com/SURA-Team/docs-sura/pull/98). Falta essa decisão para saber quais convites a lista mostra.
