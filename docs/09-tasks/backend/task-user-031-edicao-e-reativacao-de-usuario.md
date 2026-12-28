---
tipo: task
status: obsoleto
identificador: TASK-USER-031
modulo: usuarios
area: backend
atualizado_em: 2026-11-12
tags:
  - tipo/task
  - status/obsoleto
  - area/backend
  - modulo/usuarios
---

# TASK-USER-031 — Implementar a edição e a reativação de usuário

Substituída pela spec specs/016-edicao-e-reativacao-de-usuario/ (ADR-039).

## Objetivo

Implementar no Serviço de Usuários a edição de outro usuário e a reativação de usuário, se a TASK-DOC-072 as incluir no MVP, com as operações, os campos e as permissões registrados no contrato.

## Contexto

Categoria: backend. Módulo: Usuários. Origem: levantamento de impactos da revisão de telas (Figma REVIEW TELAS, arquivo `3MlgOKlfzupVt9GX9dqxdw`) de 2026-10-28.

- Os frames USR 05, 05.1 e 07.2 mostram a edição de outro usuário, mas a Especificação de UX/UI de Usuários a classifica como `posterior`.
- O contrato de Usuários não tem operação de edição de outro usuário nem a permissão correspondente; a FEAT-USER-004 deixa pendentes os campos e quem edita. `updateMyProfile` diz que nome, sobrenome, CPF, e-mail, vínculo e admissão são corrigidos "por quem tem a permissão de editar usuários (FEAT-USER-004)".
- O frame USR 02.10 manda "reativar o usuário", mas a reativação não existe; `inactivateUser` registra em `x-sura-pendencia` que ela falta definir.
- O e-mail é editável no USR 05, mas é o identificador de acesso na Auth API (pendência da TASK-USER-027).

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/users-api`
- **Branch de trabalho:** `backend/task-user-031-edicao-e-reativacao-de-usuario`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

Conforme decidido na TASK-DOC-072:

- operação de edição de outro usuário, com os campos editáveis, a permissão e as regras de CPF, admissão e e-mail registrados;
- operação de reativação de usuário, com os efeitos sobre vínculo, perfis e acesso registrados;
- evento de auditoria com valor anterior e novo, sem dados pessoais em texto claro.

## Fora do escopo

- A edição do próprio perfil (`updateMyProfile`), na TASK-USER-032;
- a camada de serviço e as telas do aplicativo, nas TASK-USER-038 e TASK-USER-027.

## Regras e referências

- [Contrato OpenAPI — Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml), operações `getUser`, `updateMyProfile` e `inactivateUser`;
- [FEAT-USER-004 — Consulta e edição de usuários](../../../docs/03-modulos/usuarios/features/feat-user-004-consulta-e-edicao-de-usuarios.md) e [FEAT-USER-006 — Inativação de usuário com motivo e lista restritiva](../../../docs/03-modulos/usuarios/features/feat-user-006-inativacao-de-usuario.md);
- [Especificação de UX/UI — Usuários](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md);
- [ADR-025 — Dados de usuário na autenticação](../../../docs/02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md);
- [ADR-008 — Retenção e integridade da auditoria](../../../docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md).

## Requisitos técnicos

- Respostas no envelope do contrato;
- campo desconhecido ou não editável recusado com HTTP 400 e `VALIDATION_ERROR` (ADR-011);
- auditoria de cada alteração (ADR-008), sem CPF ou endereço em texto claro no evento, como já faz `updateMyProfile`;
- testes de contrato das duas operações.

## Dependências

- **Bloqueante:** TASK-DOC-072, com as operações no contrato.
- **Destrava** a TASK-USER-038 e, por ela, [TASK-USER-027](../../../docs/09-tasks/frontend/task-user-027-implementar-a-edicao-do-usuario.md).

## Critérios de aceite

- [ ] A edição de outro usuário altera somente os campos definidos na TASK-DOC-072; outro campo retorna HTTP 400 com `VALIDATION_ERROR`.
- [ ] Sem a permissão definida, ou fora do escopo dela, a edição retorna HTTP 403.
- [ ] A troca de e-mail segue a regra de unicidade e de sincronização com a Auth API definida na TASK-DOC-072.
- [ ] A reativação de um usuário inativo responde conforme o contrato, e a de um usuário não inativo retorna o erro definido.
- [ ] Cada edição e cada reativação geram evento de auditoria com valor anterior e novo, sem CPF ou endereço em texto claro.
- [ ] Os testes de contrato cobrem edição, reativação e as recusas.

## Pendências

> **PENDENTE:** edição de terceiros no MVP, campos editáveis, permissão, regra de CPF e admissão, tratamento do e-mail e reativação (FEAT, RN e operação), a decidir na TASK-DOC-072. Se ambas ficarem `posterior`, esta Task deve ser cancelada.

> **PENDENTE:** controle otimista na edição de usuário, se a TASK-DOC-072 o exigir, a registrar no contrato.
