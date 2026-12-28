---
tipo: task
status: aprovado
identificador: TASK-USER-011
execucao: concluida
modulo:
  - usuarios
  - estrutura-organizacional
area: backend
atualizado_em: 2026-12-04
aprovado_por: João Emanuel Danielski
aprovado_em: 2026-10-22
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/usuarios
  - modulo/estrutura-organizacional
  - execucao/concluida
---

# TASK-USER-011 — Expor a busca de candidatos a responsável de propriedade no Serviço de Usuários

## Objetivo

Implementar no Serviço de Usuários (`services/users-api`) a operação de consumo interno `listPropertyManagerCandidates` (`GET /users/property-manager-candidates`), que Estrutura Organizacional usa para montar a busca de responsáveis de propriedade.

## Contexto

Categoria: backend. Módulos: Usuários, a serviço de Estrutura Organizacional.

O campo "Responsável" do cadastro e da edição de propriedade é preenchido pela busca `listPropertyManagers` (`GET /properties/managers`) de Estrutura Organizacional, implementada na [TASK-ORG-020](task-org-020-opcoes-do-formulario-e-responsaveis-de-propriedade.md). Os responsáveis são usuários, e os dados de usuário pertencem ao Serviço de Usuários ([ADR-001](../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md) e [ADR-016](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md)). Por decisão de Eduardo Kipper de 2026-10-19, Estrutura Organizacional obtém os candidatos por uma operação de consumo interno nova deste serviço. A TASK-ORG-020 consome a operação pelo mock do [ADR-021](../../02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md); esta Task implementa a origem.

O `users-api` da `dev` já calcula os perfis e as permissões de cada usuário para `getUserAuthorization` (`application/authorization_queries.py` e `infrastructure/postgres_authorization_repository.py`). A busca de candidatos usa o mesmo cálculo.

A operação está no [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), alterado e aprovado por Eduardo Kipper em 2026-10-19 no mesmo pull request desta Task. A permissão `structures.properties.manage` chega ao catálogo do Serviço de Usuários pelo registro do catálogo de Estrutura Organizacional, feito pela TASK-ORG-020 com `registerPermissionCatalog`, que já existe no `users-api` da `dev`.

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
- incluir no seed local um usuário ativo com perfil que concede `structures.properties.manage` e um sem ela, para a verificação da TASK-ORG-020 contra o serviço real. O seed não registra o catálogo de Estrutura Organizacional, para não descontinuar as demais permissões `structures.*`: ele roda depois do comando de registro da TASK-ORG-020 e, se a permissão não estiver registrada, termina com mensagem que indica rodar esse comando antes;
- testes unitários e de contrato da operação.

## O que não deve ser feito (fora do escopo)

- O consumo da operação por Estrutura Organizacional, feito na [TASK-ORG-020](task-org-020-opcoes-do-formulario-e-responsaveis-de-propriedade.md);
- a declaração e o registro de `structures.properties.manage` no catálogo de permissões de Estrutura Organizacional, também da TASK-ORG-020;
- a autenticação do serviço chamador, que o contrato de Usuários deixa para o ADR de autenticação entre serviços, ainda não criado; a rota segue sem credencial, como `getUserIdentity` e `getUserAuthorization`;
- expor a rota no gateway de API;
- a listagem pública de usuários (`listUsers`), da [TASK-USER-006](task-user-006-implementar-listagem-detalhe-e-busca-de-usuarios.md).

## Regras e referências

- [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), operação `listPropertyManagerCandidates` e schema `PropertyManagerCandidate`, e operação `getUserAuthorization`, cujo cálculo de permissões é reaproveitado;
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), operação `listPropertyManagers` e schema `Manager`;
- [ADR-001](../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md), [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), [ADR-016](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md) e [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md);
- [ADR-010](../../02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md) e [ADR-011 — Validação HTTP 400 segura e estrita](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md);
- [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md), seção 5.4;
- [TASK-USER-003](../../09-tasks/backend/task-user-003-consulta-de-vinculos-e-contagens.md) e [TASK-USER-004](../../09-tasks/backend/task-user-004-manter-perfis-e-expor-a-auth-api.md), que implementaram as outras operações internas e o cálculo de perfis e permissões.

## Requisitos técnicos

- A operação é somente leitura e idempotente, e lê apenas o banco do Serviço de Usuários;
- não exige permissão nem credencial de usuário (`security: []`), como `getUserIdentity` e `getUserAuthorization`;
- a resposta não traz dado pessoal além de `id`, `name`, `phone` e `email`;
- parâmetro desconhecido, `limit` fora de 1 a 50 ou não inteiro e `query` com mais de 254 caracteres retornam HTTP 400 com `VALIDATION_ERROR`, sem ecoar o valor recebido (ADR-011);
- o valor de `query` não é gravado nos logs da requisição;
- o identificador de correlação recebido é propagado aos logs.

## Dependências

Bloqueada por: nenhuma. Os testes da operação registram o catálogo de que precisam no próprio banco de teste.

A verificação com o seed local depende do comando de registro do catálogo da [TASK-ORG-020](task-org-020-opcoes-do-formulario-e-responsaveis-de-propriedade.md).

Desbloqueia: o critério de integração da busca da TASK-ORG-020.

## Critérios de aceite

- [x] `GET /users/property-manager-candidates` retorna HTTP 200 com `success: true` e `data.items`, cada item válido contra o schema `PropertyManagerCandidate`, com no máximo 8 itens.
- [x] Só aparecem usuários com situação `active` cujos perfis concedem `structures.properties.manage`, com ou sem escopo.
- [x] Um usuário com o `admin` aparece, mesmo que nenhum outro perfil dele conceda a permissão.
- [x] Usuários inativos, convidados, em `registration_pending` ou bloqueados não aparecem, mesmo com a permissão.
- [x] Uma permissão descontinuada não torna o usuário candidato.
- [x] `query=ana` devolve os candidatos com "ana" no nome ou no e-mail, e `query=ANA` e `query=Âna` devolvem o mesmo resultado.
- [x] O resultado vem ordenado por nome crescente e tem no máximo `limit` itens.
- [x] Sem candidatos, a resposta é HTTP 200 com `data.items` vazio.
- [x] `limit=0`, `limit=51`, `limit=abc` e um parâmetro desconhecido retornam HTTP 400 com `VALIDATION_ERROR`.
- [x] `GET /users/{id}` e as demais rotas de `/users` continuam respondendo como antes.
- [x] A operação não altera nenhum registro.

## Pendências

> **PENDENTE:** registrar no contrato de Usuários que o usuário ativo sem nome (`firstName` e `lastName` ausentes) não aparece como candidato, porque o schema `PropertyManagerCandidate` exige `name`. A implementação já o deixa de fora, por decisão de João Emanuel Danielski em 2026-10-22.

> **PENDENTE:** o Serviço de Usuários ainda não guarda telefone, a mesma lacuna de dados pessoais da [TASK-USER-006](task-user-006-implementar-listagem-detalhe-e-busca-de-usuarios.md). Por decisão de João Emanuel Danielski em 2026-10-22, `phone` sai sempre omitido.

> **PENDENTE:** sem `structures.properties.manage` registrada, o seed local grava o resto da carga, pula só a concessão e termina com sucesso, com a mensagem que manda rodar antes o registro do catálogo da [TASK-ORG-020](task-org-020-opcoes-do-formulario-e-responsaveis-de-propriedade.md), para não derrubar o `users-api-init` do Compose. Decisão de João Emanuel Danielski em 2026-10-22.

> **PENDENTE:** por decisão de João Emanuel Danielski em 2026-10-22, a busca e a ordem ignoram acento e caixa na aplicação, sem a extensão `unaccent`, e a rota grava um log próprio por chamada com `correlationId`, `limit` e `itemsCount`, sem o valor de `query`.
