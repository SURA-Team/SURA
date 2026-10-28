---
tipo: task
status: rascunho
identificador: TASK-USER-037
modulo: usuarios
area: frontend
atualizado_em: 2026-10-28
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-28
tags:
  - tipo/task
  - status/rascunho
  - area/frontend
  - modulo/usuarios
---

# TASK-USER-037 — Usar as operações de opções e o status múltiplo do servidor

## Objetivo

Trocar a montagem das opções no cliente e as N requisições por status pelas operações do servidor, sem alteração visual.

## Contexto

Categoria: frontend (não visual). Módulo: Usuários. Origem: levantamento de impactos da revisão de telas de 2026-10-28 e código do `sura-app` (`origin/dev`).

- `getUserFilterOptions`, `getInvitationOptions` e `getTransferOptions` são montados no cliente, com N chamadas a propriedades, setores e cargos (`src/services/users/users-service.api.js:186-281`). `getInvitationOptions` devolve `scope: {}`, e por isso as travas do convite não funcionam no modo API.
- O filtro "Convite pendente" reúne `invited` e `invitation_expired` com uma requisição por status, juntando as páginas no cliente, e o total sai aproximado (`src/services/users/users-service.api.js:52-78`).
- `src/app/sectors/[id]/index.jsx:46-67` carrega todas as páginas de propriedades, e `src/app/users/[id]/inactivate.jsx:40-52` também monta dados no cliente.
- As operações de opções são descritas na TASK-DOC-073 e implementadas na TASK-USER-033; o status múltiplo é decidido na TASK-DOC-057 e implementado na TASK-ORG-050.

## Repositório e branch

- **Repositório:** `SURA-Team/sura-app`
- **Branch de trabalho:** `feature/task-user-037-opcoes-e-status-multiplo`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

- Fazer `getUserFilterOptions`, `getInvitationOptions` e `getTransferOptions` chamarem as operações descritas na TASK-DOC-073, no modo API;
- fazer o filtro "Convite pendente" usar uma única requisição com os status aceitos pelo contrato, conforme a TASK-DOC-057;
- remover a paginação completa no cliente em `src/app/sectors/[id]/index.jsx` e `src/app/users/[id]/inactivate.jsx`, quando houver operação do servidor que a substitua;
- atualizar os mocks para o mesmo formato de resposta;
- testes automatizados.

## Fora do escopo

- As telas, na [TASK-USER-023](../../../docs/09-tasks/frontend/task-user-023-atualizar-a-lista-de-usuarios.md) e na [TASK-USER-024](../../../docs/09-tasks/frontend/task-user-024-atualizar-o-convite-de-colaborador.md);
- mudanças no contrato ou no backend.

## Regras e referências

- TASK-DOC-073, operações de opções;
- TASK-DOC-057, status múltiplo nas listagens;
- [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml);
- [FEAT-USER-008 — Busca de usuários e perfis](../../../docs/03-modulos/usuarios/features/feat-user-008-busca-de-usuarios-e-perfis.md);
- [FEAT-USER-012 — Convite de funcionário](../../../docs/03-modulos/usuarios/features/feat-user-012-convite-de-funcionario.md).

## Requisitos técnicos

- Cada parte só é implementada depois que a operação correspondente estiver no contrato e no backend.

## Dependências

- TASK-ORG-050 (status múltiplo) e TASK-USER-033 (operações de opções);
- destrava a verificação contra a API real da [TASK-USER-023](../../../docs/09-tasks/frontend/task-user-023-atualizar-a-lista-de-usuarios.md) e da [TASK-USER-024](../../../docs/09-tasks/frontend/task-user-024-atualizar-o-convite-de-colaborador.md).

## Critérios de aceite

- [ ] No modo API, cada um dos três serviços de opções faz uma única chamada à operação correspondente, sem chamar listagens de propriedades, setores ou cargos.
- [ ] `getInvitationOptions` devolve o escopo e as travas recebidos do servidor.
- [ ] O filtro "Convite pendente" faz uma única requisição, e `totalItems` e `totalPages` exibidos são os devolvidos pelo servidor.
- [ ] Nenhuma tela citada no escopo percorre todas as páginas de uma listagem no cliente.
- [ ] O modo mock continua funcionando, coberto pelos testes automatizados.

## Pendências

> **PENDENTE:** decisão da TASK-DOC-057 sobre o status múltiplo e operações da TASK-DOC-073.
