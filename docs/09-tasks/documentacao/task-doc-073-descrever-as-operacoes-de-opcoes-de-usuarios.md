---
tipo: task
status: obsoleto
identificador: TASK-DOC-073
modulo: usuarios
area: documentacao
atualizado_em: 2026-11-12
tags:
  - tipo/task
  - status/obsoleto
  - area/documentacao
  - modulo/usuarios
---

# TASK-DOC-073 — Descrever no contrato as operações de opções de filtro, convite e transferência de Usuários

Substituída pela spec specs/019-opcoes-de-filtro-do-servidor/ (ADR-039).

## Objetivo

Descrever no contrato de Usuários as operações que devolvem as opções do filtro de usuários, do convite e da transferência, com o escopo e as travas aplicados no servidor, para que o aplicativo deixe de montá-las no cliente.

## Contexto

Categoria: documentação. Módulo: Usuários. Origem: levantamento de impactos da revisão de telas de 2026-10-28 e código do `sura-app` (`origin/dev`).

- O aplicativo monta no cliente `getUserFilterOptions`, `getInvitationOptions` e `getTransferOptions`, com N chamadas a propriedades, setores e cargos (`src/services/users/users-service.api.js:186-281`).
- `getInvitationOptions` devolve `scope: {}`; por isso, no modo API, nenhuma trava de escopo é aplicada no convite.
- O [ADR-007 — Modelo de autorização](../../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) define o escopo das permissões, e o [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../../docs/02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md) define as travas por cargo.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-073-operacoes-de-opcoes-de-usuarios`
- **Branch base:** `main`
- **Responsável:** PENDENTE

## Escopo

- Descrever no [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml) as operações de opções do filtro de usuários, do convite e da transferência: caminho, permissão, parâmetros, resposta, erros e exemplos coerentes com o schema;
- declarar em cada operação que o escopo (ADR-007) e as travas do ADR-030 são aplicados no servidor, conforme a regra definida na TASK-DOC-075;
- registrar o uso das operações na [FEAT-USER-008 — Busca de usuários e perfis](../../../docs/03-modulos/usuarios/features/feat-user-008-busca-de-usuarios-e-perfis.md) e na [FEAT-USER-012 — Convite de funcionário](../../../docs/03-modulos/usuarios/features/feat-user-012-convite-de-funcionario.md).

Os documentos `aprovado` recebem nova versão em `rascunhos/`, no caminho espelhado, para aprovação do autor.

## Fora do escopo

- A implementação, na TASK-USER-033 (backend) e na TASK-USER-037 (aplicativo);
- a regra de avaliação de escopo, definida na TASK-DOC-075;
- alterações visuais.

## Regras e referências

- [ADR-007 — Modelo de autorização](../../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md);
- [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../../docs/02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md);
- [FEAT-USER-005 — Transferência de usuário](../../../docs/03-modulos/usuarios/features/feat-user-005-transferencia-de-usuario.md);
- [FEAT-USER-008 — Busca de usuários e perfis](../../../docs/03-modulos/usuarios/features/feat-user-008-busca-de-usuarios-e-perfis.md);
- [FEAT-USER-012 — Convite de funcionário](../../../docs/03-modulos/usuarios/features/feat-user-012-convite-de-funcionario.md);
- [README dos contratos OpenAPI](../../../docs/04-contratos/openapi/README.md) (status: em revisão).

## Dependências

- TASK-DOC-075, que define a regra de avaliação de escopo;
- destrava a TASK-USER-033 e a TASK-USER-037, que permitem verificar contra a API real os critérios da [TASK-USER-023](../../../docs/09-tasks/frontend/task-user-023-atualizar-a-lista-de-usuarios.md) e da [TASK-USER-024](../../../docs/09-tasks/frontend/task-user-024-atualizar-o-convite-de-colaborador.md).

## Critérios de aceite

- [ ] O contrato de Usuários tem uma operação para cada conjunto de opções (filtro de usuários, convite e transferência), com permissão, parâmetros, respostas e erros, e o arquivo passa na validação OpenAPI usada no repositório.
- [ ] Cada operação declara que o escopo do ADR-007 e as travas do ADR-030 são aplicados no servidor, com referência à regra da TASK-DOC-075.
- [ ] Cada operação devolve as opções numa única chamada do cliente, sem exigir paginação completa de propriedades, setores ou cargos.
- [ ] A FEAT-USER-008 e a FEAT-USER-012 citam as novas operações pelo `operationId`.
- [ ] Os documentos alterados estão em `rascunhos/`, submetidos ao autor para aprovação.

## Pendências

> **PENDENTE:** caminhos, `operationId` e formato de resposta das três operações, a definir nesta Task com o Tech Lead e registrar no contrato de Usuários.
