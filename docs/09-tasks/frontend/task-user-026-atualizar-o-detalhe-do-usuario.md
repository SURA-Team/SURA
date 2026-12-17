---
tipo: task
status: obsoleto
identificador: TASK-USER-026
modulo: usuarios
area: frontend
atualizado_em: 2026-11-12
tags:
  - tipo/task
  - status/obsoleto
  - area/frontend
  - modulo/usuarios
---

# TASK-USER-026 — Atualizar o detalhe do usuário conforme a revisão de telas

Substituída pela spec specs/015-usuarios-lista-convite-e-detalhe/ (ADR-039).

## Objetivo

Atualizar no aplicativo a tela de detalhe do usuário, com os dados restritos e todos os estados, para ficar igual aos frames revisados na página REVIEW TELAS do Figma.

## Contexto

Categoria: frontend. Módulo: Usuários.

A [TASK-USER-008](../../../docs/09-tasks/frontend/task-user-008-telas-de-usuarios.md) implementou as telas de usuários no aplicativo. Depois disso, as telas foram revisadas no Figma, na página **REVIEW TELAS**, [seção USUÁRIOS → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-18290). Esta Task leva ao aplicativo a revisão destas telas:

- [USR 04 · Detalhes](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-18773)
- [USR 04.1 · Detalhes — Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-21593)
- [USR 04.2 · Detalhes — Erro de carregamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-21633)
- [USR 04.3 · Detalhes — Usuário não encontrado ou sem acesso](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-21669)
- [USR 04.4 · Detalhes — Usuário inativo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-21705)
- [USR 04.5 · Detalhes — Sem CPF e endereço](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-21765)

## Repositório e branch

- **Repositório:** `SURA-Team/sura-app`
- **Branch de trabalho:** `feature/task-user-026-atualizar-o-detalhe-do-usuario`
- **Branch base:** `dev`

## O que deve ser feito (escopo)

- Topo com nome, situação, cargo e o botão **Editar usuário**;
- "Dados do usuário", com vínculo (propriedade, gestor e setor), contato (e-mail e telefone) e dados pessoais (CPF e endereço);
- detalhe sem CPF e endereço para quem não tem a permissão de dados pessoais;
- usuário inativo, com o aviso de acesso bloqueado e sem dados restritos;
- bloco "Inativar usuário" no fim da tela, com a explicação do efeito;
- estados de carregando, erro de carregamento e usuário não encontrado ou sem acesso (com **Voltar para usuários**).

## O que não deve ser feito (fora do escopo)

- Edição e inativação, tratadas nas TASK-USER-027 e 028;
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

- [ ] O detalhe segue o frame USR 04.
- [ ] Sem `users.personalData.read`, o detalhe de outro usuário não mostra CPF nem endereço, como no frame USR 04.5.
- [ ] Um usuário inativo aparece como no frame USR 04.4, sem dados restritos e sem as ações de editar e inativar.
- [ ] Cada estado (carregando, erro de carregamento e usuário não encontrado ou sem acesso) aparece na situação correspondente, como nos frames USR 04.1 a 04.3.

## Pendências

> **PENDENTE:** **Botão Editar usuário.** O detalhe mostra **Editar usuário**. A [FEAT-USER-004](../../../docs/03-modulos/usuarios/features/feat-user-004-consulta-e-edicao-de-usuarios.md) deixa pendente quais campos são editáveis e por quem, a [TASK-USER-008](../../../docs/09-tasks/frontend/task-user-008-telas-de-usuarios.md) deixou a edição fora do escopo, com recorte `posterior`, e o contrato de Usuários não tem operação de edição de outro usuário (só `updateMyProfile`, do próprio perfil). Falta decidir os campos e criar a operação; até lá, a edição não deve ser implementada.

> **PENDENTE:** **Reativação do usuário.** O bloco "Inativar usuário" diz que "dá para reativar depois". A reativação de usuário ainda não tem Feature Spec nem operação no contrato: a [TASK-USER-002](../../../docs/09-tasks/backend/task-user-002-inativar-usuario-com-revogacao-imediata.md) e a [TASK-USER-007](../../../docs/09-tasks/backend/task-user-007-registrar-motivo-na-inativacao.md) a deixam fora do escopo, com recorte `posterior`. Falta decidir se o texto promete a reativação; até lá, a tela não deve oferecer ação de reativar.
