---
tipo: task
status: obsoleto
identificador: TASK-USER-038
modulo: usuarios
area: frontend
atualizado_em: 2026-11-12
tags:
  - tipo/task
  - status/obsoleto
  - area/frontend
  - modulo/usuarios
---

# TASK-USER-038 — Integrar a edição e a reativação de usuário

Substituída pela spec specs/016-edicao-e-reativacao-de-usuario/ (ADR-039).

## Objetivo

Criar no aplicativo a camada de serviço da edição e da reativação de usuário, com mock e API e o tratamento dos erros do contrato, conforme decidido na TASK-DOC-072, sem alteração visual.

## Contexto

Categoria: frontend (não visual). Módulo: Usuários. Origem: levantamento de impactos da revisão de telas de 2026-10-28, página REVIEW TELAS do Figma, [seção USUÁRIOS → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-18290).

- A [TASK-USER-027](../../../docs/09-tasks/frontend/task-user-027-implementar-a-edicao-do-usuario.md) está aprovada, mas a própria pendência dela proíbe implementar a edição até a decisão de Produto.
- A TASK-DOC-072 decide se a edição de terceiros e a reativação entram no MVP e registra as operações no contrato; a TASK-USER-031 as implementa no backend.
- No aplicativo não existem a camada de serviço nem o tratamento de erros dessas operações.

## Repositório e branch

- **Repositório:** `SURA-Team/sura-app`
- **Branch de trabalho:** `feature/task-user-038-edicao-e-reativacao-de-usuario`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

- Serviços de edição e de reativação de usuário, com implementação de mock e de API, para as operações que a TASK-DOC-072 aprovar e o contrato descrever;
- tratamento dos erros definidos no contrato para essas operações, inclusive 403;
- testes automatizados.

## Fora do escopo

- As telas de edição, na [TASK-USER-027](../../../docs/09-tasks/frontend/task-user-027-implementar-a-edicao-do-usuario.md);
- o ponto de entrada da reativação nas telas, que depende de frames;
- mudanças no contrato ou no backend.

## Regras e referências

- TASK-DOC-072, decisão sobre edição e reativação;
- [FEAT-USER-004 — Consulta e edição de usuários](../../../docs/03-modulos/usuarios/features/feat-user-004-consulta-e-edicao-de-usuarios.md);
- [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml);
- [ADR-019 — Respostas de autorização](../../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md).

## Requisitos técnicos

- Só implementar as operações que a TASK-DOC-072 aprovar e que estiverem no contrato;
- os nomes dos serviços seguem o `operationId` das operações do contrato.

## Dependências

- TASK-DOC-072 e TASK-USER-031;
- destrava a [TASK-USER-027](../../../docs/09-tasks/frontend/task-user-027-implementar-a-edicao-do-usuario.md).

## Critérios de aceite

- [ ] Existe um serviço para cada operação de edição e de reativação aprovada na TASK-DOC-072, com implementação de mock e de API.
- [ ] No modo API, cada serviço chama a rota descrita no contrato, com o corpo e os cabeçalhos exigidos.
- [ ] Cada código de erro definido no contrato para essas operações, inclusive 403, é convertido em erro identificável pela tela e coberto por teste automatizado.
- [ ] O mock reproduz o sucesso e cada erro definido no contrato.

## Pendências

> **PENDENTE:** decisão da TASK-DOC-072 sobre a edição de terceiros e a reativação. Se nenhuma das duas entrar no MVP, esta Task deve ser descontinuada.
