---
tipo: task
status: obsoleto
identificador: TASK-USER-027
modulo: usuarios
area: frontend
atualizado_em: 2026-11-12
tags:
  - tipo/task
  - status/obsoleto
  - area/frontend
  - modulo/usuarios
---

# TASK-USER-027 — Implementar a edição do usuário conforme a revisão de telas

Substituída pela spec specs/016-edicao-e-reativacao-de-usuario/ (ADR-039).

## Objetivo

Implementar no aplicativo a edição dos dados do usuário, com os campos travados, para ficar igual aos frames revisados na página REVIEW TELAS do Figma.

## Contexto

Categoria: frontend. Módulo: Usuários.

A [TASK-USER-008](../../../docs/09-tasks/frontend/task-user-008-telas-de-usuarios.md) implementou as telas de usuários no aplicativo. Depois disso, as telas foram revisadas no Figma, na página **REVIEW TELAS**, [seção USUÁRIOS → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-18290). Esta Task leva ao aplicativo a revisão destas telas:

- [USR 05 · Editar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-18843)
- [USR 05.1 · Editar — Campos travados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-20013)
- [USR 07.2 · Sem permissão — Editar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-19763)

## Repositório e branch

- **Repositório:** `SURA-Team/sura-app`
- **Branch de trabalho:** `feature/task-user-027-implementar-a-edicao-do-usuario`
- **Branch base:** `dev`

## O que deve ser feito (escopo)

- "Dados do usuário" com nome, sobrenome, telefone e e-mail;
- campos travados (CPF e data de admissão), com o aviso "Alguns campos estão travados";
- "Lotação e situação" só para leitura, com o aviso de que não mudam pela edição e os atalhos **Transferir** e **Inativar**;
- aviso de sem permissão para editar.

## O que não deve ser feito (fora do escopo)

- Transferência, já entregue pela [TASK-USER-018](../../../docs/09-tasks/frontend/task-user-018-transferir-usuario-no-aplicativo.md);
- inativação, tratada na TASK-USER-028;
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

- [ ] A edição segue o frame USR 05, e os campos travados aparecem como no frame USR 05.1, sem edição.
- [ ] A edição não permite alterar a lotação nem a situação, conforme o ADR-016; **Transferir** e **Inativar** levam às ações próprias.
- [ ] Quem não pode editar vê o aviso do frame USR 07.2.

## Pendências

> **PENDENTE:** **Edição do usuário.** A [FEAT-USER-004](../../../docs/03-modulos/usuarios/features/feat-user-004-consulta-e-edicao-de-usuarios.md) deixa pendente quais campos são editáveis e por quem, a [TASK-USER-008](../../../docs/09-tasks/frontend/task-user-008-telas-de-usuarios.md) deixou a edição fora do escopo, com recorte `posterior`, e o contrato de Usuários não tem operação de edição de outro usuário (só `updateMyProfile`, do próprio perfil). Falta decidir os campos e criar a operação; até lá, a edição não deve ser implementada.

> **PENDENTE:** **E-mail editável.** O frame USR 05 deixa editar o e-mail, que é o identificador de acesso na Auth API. Falta decidir se o e-mail pode mudar pela edição e como a mudança chega à Auth API.
