---
tipo: task
status: obsoleto
identificador: TASK-USER-036
modulo:
  - usuarios
  - estrutura-organizacional
  - arquivos
area: frontend
atualizado_em: 2026-11-12
tags:
  - tipo/task
  - status/obsoleto
  - area/frontend
  - modulo/usuarios
  - modulo/estrutura-organizacional
  - modulo/arquivos
---

# TASK-USER-036 — Aplicar as permissões e o escopo no aplicativo

Substituída pela spec specs/020-escopo-de-permissoes/ (ADR-039).

## Objetivo

Fazer o aplicativo considerar o escopo das permissões e aplicar o padrão de ação sem permissão definido na TASK-DOC-075, conferindo a permissão antes de ações como o envio de arquivo, sem alteração visual além do que esse padrão determinar.

## Contexto

Categoria: frontend (não visual). Módulos: Usuários, Estrutura Organizacional e Arquivos. Origem: levantamento de impactos da revisão de telas de 2026-10-28 e código do `sura-app` (`origin/dev`).

- O aplicativo ignora `scope` nas permissões efetivas (`src/services/permissions/permissions-service.api.js:10-13`).
- Arquivos não consulta `PERMISSIONS`: "Enviar arquivo" aparece para todos, e o 403 só aparece depois do envio (`src/app/files/index.jsx:265-267`).
- A falha do aviso de administrador único no menu Vínculos é silenciosa (`src/app/links/index.jsx:75`).
- A [TASK-AUTH-040](../../../docs/09-tasks/frontend/task-auth-040-consumir-permissoes-efetivas-no-aplicativo.md) levou as permissões efetivas ao aplicativo.

## Repositório e branch

- **Repositório:** `SURA-Team/sura-app`
- **Branch de trabalho:** `feature/task-user-036-permissoes-e-escopo-no-aplicativo`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

- Ler e expor o `scope` das permissões efetivas, conforme a regra registrada na TASK-DOC-075;
- aplicar às ações das telas de Estrutura Organizacional, Usuários e Arquivos o padrão de ação sem permissão definido na TASK-DOC-075 (oculta ou visível com aviso);
- conferir `files.files.create` antes de iniciar o envio de arquivo;
- tratar a falha da consulta do aviso de administrador único com estado de erro, em vez de silêncio;
- testes automatizados.

## Fora do escopo

- A avaliação de escopo no servidor, na TASK-USER-035;
- mudanças nos frames;
- a regra de escopo, definida na TASK-DOC-075.

## Regras e referências

- TASK-DOC-075, regra de escopo e padrão de ação sem permissão;
- [ADR-007 — Modelo de autorização](../../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md);
- [Matriz de permissões de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/matriz-de-permissoes.md) (status: em revisão);
- [Contrato OpenAPI de Arquivos](../../../docs/04-contratos/openapi/arquivos.openapi.yaml), permissão `files.files.create`.

## Requisitos técnicos

- A verificação no aplicativo não substitui a do servidor: o tratamento do 403 continua existindo;
- a parte de escopo e do padrão de ação só é implementada depois da decisão da TASK-DOC-075. A conferência de `files.files.create` e o estado de erro do aviso de administrador único não dependem dela.

## Dependências

- TASK-DOC-075 e TASK-DOC-051;
- contribui para a verificação contra a API real da [TASK-ARQ-008](../../../docs/09-tasks/frontend/task-arq-008-atualizar-a-lista-e-a-busca-de-arquivos.md), da [TASK-ARQ-009](../../../docs/09-tasks/frontend/task-arq-009-atualizar-o-envio-de-arquivo.md) e da [TASK-ORG-045](../../../docs/09-tasks/frontend/task-org-045-atualizar-o-menu-e-os-tipos-de-vinculo.md).

## Critérios de aceite

- [ ] As ações sem permissão seguem o padrão definido na TASK-DOC-075 nas telas de Estrutura Organizacional, Usuários e Arquivos.
- [ ] Um usuário sem `files.files.create` não consegue iniciar o envio de arquivo, e nenhuma requisição de criação é feita.
- [ ] Um usuário com permissão restrita por escopo tem as ações avaliadas conforme a regra da TASK-DOC-075, coberto por teste automatizado.
- [ ] Uma falha na consulta do aviso de administrador único mostra estado de erro.
- [ ] Uma resposta 403 do servidor continua tratada.

## Pendências

> **PENDENTE:** regra de escopo e padrão de ação sem permissão, decididos na TASK-DOC-075.
