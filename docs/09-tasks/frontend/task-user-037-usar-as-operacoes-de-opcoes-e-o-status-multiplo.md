---
tipo: task
status: obsoleto
identificador: TASK-USER-037
modulo: usuarios
area: frontend
atualizado_em: 2026-11-17
tags:
  - tipo/task
  - status/obsoleto
  - area/frontend
  - modulo/usuarios
---

# TASK-USER-037 — Usar as operações de opções e o status múltiplo do servidor

Substituída pela spec specs/019-opcoes-de-filtro-do-servidor/ (ADR-039).

## Objetivo

Trocar a montagem das opções no cliente e as N requisições por status pelas operações do servidor, sem alteração visual.

## Contexto

Categoria: frontend (não visual). Módulo: Usuários. Origem: levantamento de impactos da revisão de telas de 2026-10-28 e código do `sura-app` (`origin/dev`).

- `getUserFilterOptions`, `getInvitationOptions` e `getTransferOptions` são montados no cliente, com N chamadas a propriedades, setores e cargos (`src/services/users/users-service.api.js:186-281`). `getInvitationOptions` devolve `scope: {}`, e por isso as travas do convite não funcionam no modo API.
- O filtro "Convite pendente" reúne `invited` e `invitation_expired` com uma requisição por status, juntando as páginas no cliente, e o total sai aproximado (`src/services/users/users-service.api.js:52-78`).
- `src/app/sectors/[id]/index.jsx:46-67` carrega todas as páginas de propriedades, e `src/app/users/[id]/inactivate.jsx:40-52` também monta dados no cliente.
- As operações de opções são descritas na TASK-DOC-073 e implementadas na TASK-USER-033; o filtro de situação é decidido na TASK-DOC-057, sem status múltiplo (DEC-012).

## Repositório e branch

- **Repositório:** `SURA-Team/sura-app`
- **Branch de trabalho:** `feature/task-user-037-opcoes-e-status-multiplo`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

- Fazer `getUserFilterOptions`, `getInvitationOptions` e `getTransferOptions` chamarem as operações descritas na TASK-DOC-073, no modo API;
- remover a paginação completa no cliente em `src/app/sectors/[id]/index.jsx` e `src/app/users/[id]/inactivate.jsx`, quando houver operação do servidor que a substitua;
- atualizar os mocks para o mesmo formato de resposta;
- testes automatizados.

## Fora do escopo

- As telas, na [TASK-USER-023](../../../docs/09-tasks/frontend/task-user-023-atualizar-a-lista-de-usuarios.md) e na [TASK-USER-024](../../../docs/09-tasks/frontend/task-user-024-atualizar-o-convite-de-colaborador.md);
- mudanças no contrato ou no backend.

## Regras e referências

- TASK-DOC-073, operações de opções;
- TASK-DOC-057, filtro de situação nas listagens: sem status múltiplo, e "Convite pendente" continua com as duas requisições juntadas no aplicativo (DEC-012, do Tech Lead, de 2026-11-16);
- [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml);
- [FEAT-USER-008 — Busca de usuários e perfis](../../../docs/03-modulos/usuarios/features/feat-user-008-busca-de-usuarios-e-perfis.md);
- [FEAT-USER-012 — Convite de funcionário](../../../docs/03-modulos/usuarios/features/feat-user-012-convite-de-funcionario.md).

## Requisitos técnicos

- Cada parte só é implementada depois que a operação correspondente estiver no contrato e no backend.

## Dependências

- TASK-USER-033 (operações de opções). a TASK-ORG-050, revista pela DEC-012 (q1, atualizada em 2026-11-17), implementa só o `status=all` no `org-api`, sem `listUsers`, e não é mais dependência desta Task;
- destrava a verificação contra a API real da [TASK-USER-023](../../../docs/09-tasks/frontend/task-user-023-atualizar-a-lista-de-usuarios.md) e da [TASK-USER-024](../../../docs/09-tasks/frontend/task-user-024-atualizar-o-convite-de-colaborador.md).

## Critérios de aceite

- [ ] No modo API, cada um dos três serviços de opções faz uma única chamada à operação correspondente, sem chamar listagens de propriedades, setores ou cargos.
- [ ] `getInvitationOptions` devolve o escopo e as travas recebidos do servidor.
- [ ] Nenhuma tela citada no escopo percorre todas as páginas de uma listagem no cliente.
- [ ] O modo mock continua funcionando, coberto pelos testes automatizados.

## Pendências

> **Registro — status múltiplo.** O item do escopo e o critério de aceite do "Convite pendente" em uma única requisição saíram em 2026-11-16: pela decisão DOC-057 q3 e pela DEC-012, do Tech Lead, `listUsers` não aceita mais de um `status`, e a junção continua no aplicativo.

> **PENDENTE:** operações da TASK-DOC-073.
