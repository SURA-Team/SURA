---
tipo: task
status: rascunho
identificador: TASK-DOC-072
modulo: usuarios
area: documentacao
atualizado_em: 2026-10-28
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-28
tags:
  - tipo/task
  - status/rascunho
  - area/documentacao
  - modulo/usuarios
---

# TASK-DOC-072 — Decidir a edição de usuário por terceiros e a reativação

## Objetivo

Levar a Produto a decisão sobre a edição de outro usuário e a reativação de usuário no MVP, e registrá-la na Feature Spec, nas regras, no contrato e na especificação de Usuários, para destravar a [TASK-USER-027](../../../docs/09-tasks/frontend/task-user-027-implementar-a-edicao-do-usuario.md).

## Contexto

Categoria: documentação. Módulo: Usuários. Origem: levantamento de impactos da revisão de telas de 2026-10-28, página REVIEW TELAS do Figma, [seção USUÁRIOS → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-18290), frames [USR 05 · Editar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-18843), [USR 05.1 · Editar — Campos travados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-20013), USR 07.2 e USR 02.10.

- Os frames mostram a edição de outro usuário, mas a [Especificação de UX/UI — Usuários](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md) diz que a edição é do recorte `posterior` (seções 1 e 10).
- Não há operação nem permissão `users.users.update` no [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml), e a [FEAT-USER-004 — Consulta e edição de usuários](../../../docs/03-modulos/usuarios/features/feat-user-004-consulta-e-edicao-de-usuarios.md) deixa pendentes os campos e quem edita.
- "Só o administrador altera" CPF e data de admissão não tem fonte; o CPF aparece mascarado na edição.
- "Transferir" existe só dentro da edição.
- O USR 02.10 manda "reativar o usuário", mas a reativação não existe em nenhuma fonte.
- O e-mail é editável no USR 05, mas é o identificador de acesso na Auth API (pendência da TASK-USER-027).

A TASK-USER-027 está aprovada, mas a própria pendência dela proíbe implementar a edição até esta decisão. As [TASK-USER-026](../../../docs/09-tasks/frontend/task-user-026-atualizar-o-detalhe-do-usuario.md) e [TASK-USER-028](../../../docs/09-tasks/frontend/task-user-028-atualizar-a-inativacao-do-usuario.md) também são afetadas.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-072-edicao-e-reativacao-de-usuario`
- **Branch base:** `main`
- **Responsável:** PENDENTE

## Escopo

- Levar a Produto as questões do contexto e obter a decisão: edição de terceiros no MVP ou não; se sim, campos editáveis, perfis que editam, regra de CPF, data de admissão e e-mail; mascaramento do CPF; lugar de "Transferir"; reativação no MVP ou `posterior`;
- registrar a decisão, com quem decidiu e a data, na FEAT-USER-004, nas RN-USER das [Regras de negócio de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão) e na especificação de Usuários;
- se a reativação entrar no MVP, criar a Feature Spec dela em `rascunhos/03-modulos/usuarios/features/`, com o próximo identificador livre (FEAT-USER-015);
- descrever no contrato de Usuários as operações e permissões aprovadas, com o evento de auditoria.

Os documentos `aprovado` recebem nova versão em `rascunhos/`, no caminho espelhado, para aprovação do autor.

## Fora do escopo

- A implementação, na TASK-USER-031 (backend) e na TASK-USER-038 (aplicativo);
- alterações visuais nos frames.

## Regras e referências

- [FEAT-USER-004 — Consulta e edição de usuários](../../../docs/03-modulos/usuarios/features/feat-user-004-consulta-e-edicao-de-usuarios.md);
- [FEAT-USER-006 — Inativação de usuário com motivo e lista restritiva](../../../docs/03-modulos/usuarios/features/feat-user-006-inativacao-de-usuario.md);
- [Especificação de UX/UI — Usuários](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md);
- [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml);
- [ADR-025 — Dados de usuário na autenticação](../../../docs/02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md), quanto ao e-mail como identificador de acesso;
- [ADR-008 — Retenção e integridade da auditoria](../../../docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md).

## Dependências

- Decisão de Produto sobre edição e reativação;
- avaliação de LGPD do mascaramento do CPF, por quem a Produto indicar;
- destrava a [TASK-USER-027](../../../docs/09-tasks/frontend/task-user-027-implementar-a-edicao-do-usuario.md), a TASK-USER-031 e a TASK-USER-038.

## Critérios de aceite

- [ ] Está registrado na FEAT-USER-004 se a edição de terceiros entra no MVP; se entrar, constam os campos editáveis, os perfis que editam e a regra de CPF, data de admissão e e-mail.
- [ ] O mascaramento do CPF está definido (no servidor ou no cliente), com a avaliação de LGPD citada.
- [ ] A reativação de usuário está especificada (Feature Spec, RN e operação no contrato) ou marcada como `posterior` na especificação de Usuários.
- [ ] Cada operação aprovada declara evento de auditoria com valor anterior e novo, sem dados pessoais em texto claro.
- [ ] Os documentos alterados estão em `rascunhos/`, submetidos ao autor para aprovação.

## Pendências

> **PENDENTE:** decisão de Produto sobre a edição de usuário por terceiros e a reativação. Registrar na FEAT-USER-004, nas RN-USER, no contrato e na especificação de Usuários.

> **PENDENTE:** responsável pela avaliação de LGPD do mascaramento do CPF.
