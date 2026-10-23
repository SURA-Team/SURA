---
tipo: task
status: aprovado
identificador: TASK-AUTH-040
modulo: autenticacao-e-acessos
area: frontend
atualizado_em: 2026-10-23
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-23
tags:
  - tipo/task
  - status/aprovado
  - area/frontend
  - modulo/autenticacao-e-acessos
  - execucao/concluida
execucao: concluida
---

# TASK-AUTH-040 — Consumir no aplicativo as permissões efetivas da Auth API

## Objetivo

Fazer o aplicativo, com os mocks desligados, decidir o que mostra e o que oferece a partir das permissões efetivas devolvidas por `getCurrentUserPermissions` (`GET /auth/me/permissions`), e não da tabela de permissões por papel do mock.

## Contexto

Categoria: frontend. Módulo: Autenticação e Acessos.

Na `dev` do `sura-app`, em 2026-10-23, a fachada `src/services/permissions/permissions-service.js` reexporta `getUserPermissions` do mock nos dois modos. O mock deriva as permissões dos papéis da sessão por uma tabela fixa (`src/services/mocks/fixtures/permissions-fixtures.js`), em que o `admin` tem, por exemplo, `files.files.read` e `files.files.create`. Os usos estão no hook `useUserPermissions` e nas telas de cadastro e edição de propriedade, setor e cargo.

A Auth API já implementa `getCurrentUserPermissions` ([TASK-AUTH-018](../../09-tasks/backend/task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md), concluída), e o ponto de entrada local já encaminha `/api/v1/auth/me/permissions` ([TASK-INFRA-018](../../09-tasks/infraestrutura/task-infra-018-autenticacao-e-cors-no-ponto-de-entrada-local.md)). Sem esta Task, o aplicativo sem mocks oferece ações que o servidor recusa e esconde ações que o servidor aceita, o que confunde o diagnóstico dos testes manuais, como o do módulo de Arquivos em 2026-10-22.

## Repositório e branch

- **Repositório:** [`SURA-Team/sura-app`](https://github.com/SURA-Team/sura-app)
- **Branch de trabalho:** `feature/task-auth-040-permissoes-efetivas`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

- Criar a implementação real de `getUserPermissions`, que chama `GET /auth/me/permissions` autenticado e devolve os códigos concedidos, e escolher entre real e mock por `selectServiceImplementation`, como os demais serviços;
- manter a assinatura usada pelas telas, para que os chamadores não mudem;
- tratar a falha da consulta como falha de carregamento da tela, sem conceder nenhuma permissão por omissão;
- manter o mock atual para o modo com mocks.

## Fora do escopo

- Avaliação do escopo das permissões condicionais no aplicativo (ver Pendências);
- cache das permissões entre telas;
- o registro dos catálogos de Usuários e de Arquivos, na [TASK-USER-014](../backend/task-user-014-registrar-catalogo-de-permissoes-de-usuarios.md) e na [TASK-ARQ-006](../backend/task-arq-006-registrar-catalogo-de-permissoes-de-arquivos.md).

## Regras e referências

- [Contrato OpenAPI — Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), operação `getCurrentUserPermissions` e respostas 401, 403 e 503;
- [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md): a interface pode ocultar ações, mas o backend valida toda permissão (`RNF-SEG-04`);
- [ADR-019 — Respostas de autorização](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md);
- [ADR-012 — Versionamento em /api/v1](../../02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md).

## Requisitos técnicos

- O caminho é montado pelo cliente HTTP com o prefixo `API_PATH_PREFIX`;
- sem lista de permissões válida, nenhuma ação protegida é oferecida (*fail closed*);
- a resposta 401 segue o tratamento de sessão já existente no cliente HTTP.

## Critérios de aceite

- [x] Com `EXPO_PUBLIC_USE_MOCKS=false`, o aplicativo chama `GET /api/v1/auth/me/permissions` e não usa a tabela do mock.
- [x] Com `EXPO_PUBLIC_USE_MOCKS=true`, o comportamento atual se mantém, sem chamada HTTP.
- [x] Um usuário cujas permissões efetivas não incluem `structures.jobTitles.create` não vê "Cadastrar cargo", mesmo com o papel `admin` na sessão.
- [x] Com a consulta respondendo HTTP 503, a tela de cadastro mostra o estado de falha de carregamento, com "Tentar novamente", e não mostra o formulário.
- [x] Os testes automatizados cobrem o modo real com o cliente HTTP simulado: sucesso, 401 e 503.

## Pendências

> **PENDENTE:** o contrato devolve permissões com `scope`. O aplicativo hoje compara só o código, e os serviços recusam a permissão condicional quando exigem a irrestrita. Definir se uma permissão com escopo libera a ação na interface.

> **PENDENTE:** a mensagem de falha de carregamento do cadastro de cargo é "Verifique sua conexão e tente novamente" também para respostas 404 e 403 do servidor. Confirmar com UX se o texto muda para falhas que não são de rede.
