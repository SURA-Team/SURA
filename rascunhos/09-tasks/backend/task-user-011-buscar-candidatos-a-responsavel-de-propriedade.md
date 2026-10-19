---
tipo: task
status: rascunho
identificador: TASK-USER-011
execucao:
modulo:
  - usuarios
  - estrutura-organizacional
area: backend
atualizado_em: 2026-10-19
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-19
tags:
  - tipo/task
  - status/rascunho
  - area/backend
  - modulo/usuarios
  - modulo/estrutura-organizacional
---

# TASK-USER-011 — Expor a busca de candidatos a responsável de propriedade no Serviço de Usuários

## Objetivo

Implementar no Serviço de Usuários (`services/users-api`) a operação de consumo interno `listPropertyManagerCandidates` (`GET /users/property-manager-candidates`), que Estrutura Organizacional usa para montar a busca de responsáveis de propriedade.

## Contexto

Categoria: backend. Módulos: Usuários, a serviço de Estrutura Organizacional.

O campo "Responsável" do cadastro e da edição de propriedade é preenchido pela busca `listPropertyManagers` (`GET /properties/managers`) de Estrutura Organizacional, implementada na [TASK-ORG-020](task-org-020-opcoes-do-formulario-e-responsaveis-de-propriedade.md). Os responsáveis são usuários, e os dados de usuário pertencem ao Serviço de Usuários ([ADR-001](../../../docs/02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md) e [ADR-016](../../../docs/02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md)). Por decisão de Eduardo Kipper de 2026-10-19, Estrutura Organizacional obtém os candidatos por uma operação de consumo interno nova deste serviço. A TASK-ORG-020 consome a operação pelo mock do [ADR-021](../../../docs/02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md); esta Task implementa a origem.

O `users-api` da `dev` já calcula os perfis e as permissões de cada usuário para `getUserAuthorization` (`application/authorization_queries.py` e `infrastructure/postgres_authorization_repository.py`). A busca de candidatos usa o mesmo cálculo.

A operação está na proposta de alteração do [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml) desta mesma branch, em `rascunhos/04-contratos/openapi/usuarios.openapi.yaml`, ainda sem aprovação.

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/users-api`
- **Branch de trabalho:** `feature/task-user-011-buscar-candidatos-a-responsavel-de-propriedade`
- **Branch base:** `dev`

## O que deve ser feito (escopo)

- Implementar `listPropertyManagerCandidates` (`GET /users/property-manager-candidates`), com os parâmetros `query` e `limit` e a resposta `items` de `PropertyManagerCandidate` (`id`, `name` e, quando houver, `phone` e `email`), no formato do contrato;
- devolver somente usuários com situação `active` cujos perfis concedem `structures.properties.manage`, com ou sem escopo, incluindo quem tem o `admin`, com o mesmo cálculo de permissões de `getUserAuthorization`;
- aplicar a busca: `query` procurada por "contém" no nome ou no e-mail, ignorando caixa e acento; `query` omitida ou vazia devolve o início da lista;
- ordenar por nome crescente, com desempate por `id`, e limitar a `limit` itens (1 a 50, padrão 8);
- declarar a rota antes de `/users/{id}`, para que `property-manager-candidates` não seja tratado como identificador;
- incluir no seed local um usuário ativo com perfil que concede `structures.properties.manage` e um sem ela, para a verificação da TASK-ORG-020 contra o serviço real;
- testes unitários e de contrato da operação.

## O que não deve ser feito (fora do escopo)

- O consumo da operação por Estrutura Organizacional, feito na [TASK-ORG-020](task-org-020-opcoes-do-formulario-e-responsaveis-de-propriedade.md);
- a declaração de `structures.properties.manage` no catálogo de permissões de Estrutura Organizacional, também da TASK-ORG-020;
- a autenticação entre serviços, que depende de ADR ainda não criado;
- expor a rota no API Gateway;
- a listagem pública de usuários (`listUsers`), da [TASK-USER-006](task-user-006-implementar-listagem-detalhe-e-busca-de-usuarios.md).

## Regras e referências

- [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml), operação `listPropertyManagerCandidates` e schema `PropertyManagerCandidate`, na proposta desta branch, e operação `getUserAuthorization`, cujo cálculo de permissões é reaproveitado;
- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), operação `listPropertyManagers` e schema `Manager`, na proposta desta branch;
- [ADR-001](../../../docs/02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md), [ADR-007 — Modelo de autorização](../../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), [ADR-016](../../../docs/02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md) e [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../../docs/02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md);
- [ADR-010](../../../docs/02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md) e [ADR-011 — Validação HTTP 400 segura e estrita](../../../docs/02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md);
- [HLD geral do SURA](../../../docs/02-arquitetura/hld/hld-geral-sura.md), seção 5.4;
- [TASK-USER-003](../../../docs/09-tasks/backend/task-user-003-consulta-de-vinculos-e-contagens.md) e [TASK-USER-004](../../../docs/09-tasks/backend/task-user-004-manter-perfis-e-expor-a-auth-api.md), que implementaram as outras operações internas e o cálculo de perfis e permissões.

## Requisitos técnicos

- A operação é somente leitura e idempotente, e lê apenas o banco do Serviço de Usuários;
- não exige permissão nem credencial de usuário (`security: []`), como `getUserIdentity` e `getUserAuthorization`;
- a resposta não traz dado pessoal além de `id`, `name`, `phone` e `email`;
- parâmetro desconhecido, `limit` fora de 1 a 50 ou não inteiro e `query` com mais de 254 caracteres retornam HTTP 400 com `VALIDATION_ERROR`, sem ecoar o valor recebido (ADR-011);
- o valor de `query` não é gravado nos logs da requisição;
- o identificador de correlação recebido é propagado aos logs.

## Dependências

Bloqueada por: aprovação da proposta de alteração do contrato de Usuários desta branch, que define a operação.

Desbloqueia: o critério de integração da [TASK-ORG-020](task-org-020-opcoes-do-formulario-e-responsaveis-de-propriedade.md).

## Critérios de aceite

- [ ] `GET /users/property-manager-candidates` retorna HTTP 200 com `success: true` e `data.items`, cada item válido contra o schema `PropertyManagerCandidate`, com no máximo 8 itens.
- [ ] Só aparecem usuários com situação `active` cujos perfis concedem `structures.properties.manage`, com ou sem escopo.
- [ ] Um usuário com o `admin` aparece, mesmo que nenhum outro perfil dele conceda a permissão.
- [ ] Usuários inativos, convidados, em `registration_pending` ou bloqueados não aparecem, mesmo com a permissão.
- [ ] Uma permissão descontinuada não torna o usuário candidato.
- [ ] `query=ana` devolve os candidatos com "ana" no nome ou no e-mail, e `query=ANA` e `query=Âna` devolvem o mesmo resultado.
- [ ] O resultado vem ordenado por nome crescente e tem no máximo `limit` itens.
- [ ] Sem candidatos, a resposta é HTTP 200 com `data.items` vazio.
- [ ] `limit=0`, `limit=51`, `limit=abc` e um parâmetro desconhecido retornam HTTP 400 com `VALIDATION_ERROR`.
- [ ] `GET /users/{id}` e as demais rotas de `/users` continuam respondendo como antes.
- [ ] A operação não altera nenhum registro.

## Pendências

> **PENDENTE:** autenticação entre serviços. A operação não exige credencial, como as consultas de identidade, e a autenticação do serviço chamador depende do ADR de autenticação entre serviços, ainda não criado.
> - **O que destrava:** o ADR de autenticação entre serviços.
> - **O que muda quando destravar:** a rota passa a exigir a credencial definida, com teste correspondente.

> **PENDENTE:** registro do catálogo de Estrutura Organizacional. O `org-api` da `dev` declara o seu catálogo em `PERMISSION_CATALOG`, mas não o registra em `registerPermissionCatalog`, e nenhuma Task cobre esse registro. Sem ele, `structures.properties.manage` não está no catálogo do Serviço de Usuários, nenhum perfil pode recebê-la e o `admin` também não a recebe.
> - **O que destrava:** Task que faça o `org-api` registrar o próprio catálogo.
> - **O que muda quando destravar:** nada nesta Task; até lá, o seed local inclui a permissão no catálogo, para a verificação local.

> **PENDENTE:** o identificador `TASK-USER-011` e o nome da branch devem ser conferidos no índice de Tasks na hora da promoção. Os números `TASK-USER-008` a `TASK-USER-010` não estão no índice da `main`, mas já são usados em branches do `docs-sura`.
