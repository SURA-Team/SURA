---
tipo: task
status: obsoleto
identificador: TASK-USER-023
modulo: usuarios
area: frontend
atualizado_em: 2026-11-12
tags:
  - tipo/task
  - status/obsoleto
  - area/frontend
  - modulo/usuarios
---

# TASK-USER-023 — Atualizar a lista de usuários conforme a revisão de telas

Substituída pela spec specs/015-usuarios-lista-convite-e-detalhe/ (ADR-039).

## Objetivo

Atualizar no aplicativo a tela de lista de usuários, com a busca, os filtros e todos os estados, para ficar igual aos frames revisados na página REVIEW TELAS do Figma.

## Contexto

Categoria: frontend. Módulo: Usuários.

A [TASK-USER-008](../../../docs/09-tasks/frontend/task-user-008-telas-de-usuarios.md) implementou as telas de usuários no aplicativo. Depois disso, as telas foram revisadas no Figma, na página **REVIEW TELAS**, [seção USUÁRIOS → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-18290). Esta Task leva ao aplicativo a revisão destas telas:

- [USR 01 · Lista](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-18291)
- [USR 01.1 · Lista — Filtros abertos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-18447)
- [USR 01.2 · Lista — Sem resultados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-18644)
- [USR 01.3 · Lista — Vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-18688)
- [USR 01.4 · Lista — Erro de carregamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-18729)
- [USR 01.5 · Lista — Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-19719)
- [USR 01.6 · Lista — Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-21335)
- [USR 01.7 · Lista — Filtros preenchidos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-21396)
- [USR 01.8 · Lista — Período de datas inválido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-22497)

## Repositório e branch

- **Repositório:** `SURA-Team/sura-app`
- **Branch de trabalho:** `feature/task-user-023-atualizar-a-lista-de-usuarios`
- **Branch base:** `dev`

## O que deve ser feito (escopo)

- Busca de usuário e botão **Filtros**;
- "Usuários cadastrados" com a quantidade exibida e um card por usuário com as iniciais, o nome, o cargo e o setor, a situação e a propriedade;
- paginação com "Mostrar mais";
- painel de filtros com situação (Todos, Ativo, Inativo, Convite pendente e Cadastro pendente), propriedade, setor, cargo e data de cadastro (De e Até), e os filtros preenchidos;
- erro de período inválido ("A data inicial deve ser anterior à data final");
- botão fixo **Convidar colaborador** no rodapé;
- estados de carregando, vazio (com **Convidar colaborador**), sem resultados (com **Limpar busca**), erro de carregamento (com **Tentar novamente**) e sem permissão (com **Voltar ao início**).

## O que não deve ser feito (fora do escopo)

- Convite, convites pendentes, detalhe, edição, inativação e autocadastro, tratados nas TASK-USER-024 a 029;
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

- [ ] A lista, os cards, a paginação e o botão fixo seguem o frame USR 01.
- [ ] O painel de filtros segue os frames USR 01.1 e 01.7, e a busca e os filtros restringem a lista.
- [ ] Usuários inativos só aparecem com o filtro de situação.
- [ ] Uma data inicial maior que a final mostra o erro do frame USR 01.8 e não filtra.
- [ ] Cada estado (carregando, vazio, sem resultados, erro de carregamento e sem permissão) aparece na situação correspondente, como nos frames USR 01.2 a 01.6.

## Pendências

> **PENDENTE:** **Situações de convite no filtro.** O filtro de situação oferece "Convite pendente" e "Cadastro pendente". A [TASK-USER-008](../../../docs/09-tasks/frontend/task-user-008-telas-de-usuarios.md) registrou como pendente se a busca de usuários encontra os usuários na situação convidado, que ainda não têm nome ([FEAT-USER-008](../../../docs/03-modulos/usuarios/features/feat-user-008-busca-de-usuarios-e-perfis.md)). Falta confirmar se o contrato da busca aceita essas situações e como o card mostra quem ainda não tem nome.
