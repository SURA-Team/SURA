---
tipo: task
status: rascunho
identificador: TASK-ORG-002
modulo: estrutura-organizacional
area: backend
atualizado_em: 2026-10-14
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - area/backend
  - modulo/estrutura-organizacional
---

# TASK-ORG-002 — Controle otimista e vínculo atômico de setores

## Objetivo

Implementar a presença derivada do setor, a substituição atômica dos vínculos e o controle otimista de concorrência por `ETag` e `If-Match`.

## Contexto

Módulo de Estrutura Organizacional. O [ADR-017](../../../docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md) resolve dois problemas de uma vez: a presença deixa de ser valor único e passa a ser derivada, e a substituição da lista completa de setores passa a exigir controle de concorrência.

Sem esse controle, duas telas abertas sobre a mesma propriedade descartariam silenciosamente a alteração uma da outra.

## Escopo

- Coluna de versão inteira na propriedade, incrementada em **toda** escrita, inclusive nas que alteram apenas vínculos;
- `ETag` devolvido em `GET /properties/{id}`;
- `If-Match` exigido em `PUT /properties/{id}/sectors`, `PUT /properties/{id}` e `POST /properties/{id}/inactivate`;
- substituição atômica da lista de `sectorIds`;
- `sector.presence` derivada dos vínculos, somente leitura.

## Fora do escopo

- Tratamento do `ETag` no cliente, tratado na [TASK-ORG-006](../../../docs/09-tasks/frontend/task-org-006-ajustes-do-aplicativo-de-estrutura.md);
- contrato, tratado na [TASK-DOC-022](../../../docs/09-tasks/documentacao/task-doc-022-atualizar-contrato-estrutura-organizacional.md).

## Regras e referências

- [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../../docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md);
- [ADR-019 — Respostas e erros de autorização](../../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md), quanto aos códigos de precondição;
- [Regras de negócio de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão; usar somente como contexto não validado);
- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), operação `replacePropertySectors`.

## Dependências

Bloqueada por:

- [TASK-AUTH-018 — Resolver permissões em Estrutura Organizacional com cache e fail closed](../../../docs/09-tasks/backend/task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md), porque a resposta HTTP 403 para `sectorId` não autorizado depende da resolução de permissões pela Auth API, conforme o [ADR-007](../../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md).

## Requisitos técnicos

| Situação | Resposta |
|---|---|
| `If-Match` divergente da versão atual | HTTP 412 com `PRECONDITION_FAILED` |
| `If-Match` ausente | HTTP 428 com `PRECONDITION_REQUIRED` |
| `sectorId` inexistente | HTTP 400, nada aplicado |
| `sectorId` não autorizado | HTTP 403, nada aplicado |
| `sectorIds` repetidos | Tratados como conjunto, sem erro |

- `presence` não é persistida de forma independente: é sempre calculada;
- um setor sem vínculo algum tem `presence` vazia, e isso é estado válido.

## Estado da entrega

O código está no [SURA#55](https://github.com/SURA-Team/SURA/pull/55), contra a `dev`, na branch `backend/task-org-002-controle-otimista-e-vinculo-de-setores`. Este rascunho **prepara a conclusão, mas não a registra**: seis critérios ainda não podem ser cumpridos (seção 8 do [Guia de execução de tasks](../../../docs/00-governanca/guia-de-execucao-de-tasks.md)). Os critérios marcados abaixo têm a evidência na descrição do SURA#55.

**A Task está desatualizada em relação ao ADR-017.** Ela ainda descreve `PUT /properties/{id}/sectors`, mas o ADR-017 revisado (aprovado em 2026-10-07) e o contrato aprovado vinculam os setores ao **tipo** de propriedade, por `PUT /property-types/{type}/sectors`, e dizem que a substituição de setores do tipo não altera a versão das propriedades. A entrega seguiu o ADR e o contrato. O próprio ADR-017 pede a revisão desta Task.

Propostas para decisão do responsável pela Task, que não foram tomadas por este rascunho:

| # | Proposta |
| --- | --- |
| P1 | Atualizar a Task ao ADR-017 revisado: trocar `PUT /properties/{id}/sectors` por `PUT /property-types/{type}/sectors` e `GET /property-types/{type}/sectors` nos critérios 2 e 3 e no escopo, e retirar o critério da versão da propriedade quando só os vínculos mudam, que o ADR-017 contradiz |
| P2 | Os critérios dependentes da lista real de setores (inexistente, repetido, presença e `presence` na entrada) ficam desta Task até a [TASK-ORG-009](../../../docs/09-tasks/backend/task-org-009-implementar-cadastro-e-manutencao-de-setores.md) entrar na `dev`, ou passam para ela, que cria os setores |
| P3 | O 403 de setor não autorizado fica nesta Task e só é cumprido depois da [TASK-AUTH-018](../../../docs/09-tasks/backend/task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md), ou passa para ela |
| P4 | A retirada de setor com usuários ativos ou convites pendentes (`SECTOR_HAS_LINKED_USERS`) depende das contagens por setor e por propriedade no contrato de Usuários; fica para a [TASK-ORG-005](../../../docs/09-tasks/backend/task-org-005-consulta-de-vinculos-e-contagens.md) ou para uma Task própria |

## Critérios de aceite

- [x] `GET /properties/{id}` devolve o header `ETag`.
- [x] `PUT /properties/{id}/sectors` sem `If-Match` retorna HTTP 428 com `PRECONDITION_REQUIRED`. *Cumprido na rota vigente do ADR-017, `PUT /property-types/{type}/sectors` (P1).*
- [x] `PUT /properties/{id}/sectors` com `If-Match` desatualizado retorna HTTP 412 com `PRECONDITION_FAILED` e nada é alterado. *Cumprido na rota vigente do ADR-017 (P1).*
- [x] Duas atualizações concorrentes sobre a mesma propriedade: a segunda falha com 412, e a primeira permanece aplicada.
- [x] `PUT /properties/{id}` e `POST /properties/{id}/inactivate` exigem `If-Match` com o mesmo comportamento.
- [ ] A versão da propriedade é incrementada também quando apenas os vínculos de setor mudam. *Não se aplica pelo ADR-017 revisado: a substituição de setores do tipo não altera a versão das propriedades, e a lista de cada tipo tem a própria versão (P1).*
- [ ] Uma lista com `sectorId` inexistente retorna HTTP 400 e nenhum vínculo é alterado. *Cumprido com um catálogo de teste; o catálogo real depende da TASK-ORG-009 (P2).*
- [ ] Uma lista com `sectorId` repetido é aceita, e o vínculo resultante contém o setor uma única vez. *Cumprido com um catálogo de teste; depende da TASK-ORG-009 (P2).*
- [ ] Removido o último vínculo de um tipo, esse tipo desaparece de `sector.presence`. *Calculado e testado na camada de serviço; a resposta do setor é da TASK-ORG-009 (P2).*
- [ ] Um setor sem vínculo algum responde com `presence` vazia, e não com erro. *Calculado e testado na camada de serviço; a resposta do setor é da TASK-ORG-009 (P2).*
- [ ] Enviar `presence` na entrada retorna HTTP 400. *Cumprido em `PUT /property-types/{type}/sectors`; a entrada do setor é da TASK-ORG-009 (P2).*

As evidências dos critérios marcados estão na descrição do [SURA#55](https://github.com/SURA-Team/SURA/pull/55).

## Pendências

> **PENDENTE:** a Task e o ClickUp ainda descrevem `PUT /properties/{id}/sectors`, que o ADR-017 revisado extinguiu. O ADR-017 pede a revisão desta Task e do contrato (já feito na TASK-DOC-038).
> - **O que destrava:** decisão de Eduardo Kipper sobre a proposta P1.
> - **O que muda quando destravar:** a Task passa a citar as rotas por tipo de propriedade e perde o critério da versão da propriedade.

> **PENDENTE:** catálogo de setores. Os setores são da TASK-ORG-009 (SURA#53), ainda fora da `dev`. Até lá, o serviço usa um catálogo vazio: só a lista vazia é aceita em `PUT /property-types/{type}/sectors`, e qualquer setor informado responde HTTP 400.
> - **O que destrava:** a entrada da TASK-ORG-009 na `dev`.
> - **O que muda quando destravar:** um adaptador sobre o repositório de setores substitui o catálogo vazio, e a `presence` passa a sair na resposta do setor, com testes de contrato.

> **PENDENTE:** setor não autorizado (HTTP 403, texto da Task). Depende de a Auth API resolver o escopo `sector`; hoje uma permissão condicional a escopo não autoriza.
> - **O que destrava:** a [TASK-AUTH-018](../../../docs/09-tasks/backend/task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md).
> - **O que muda quando destravar:** o serviço avalia o escopo por setor e responde 403 sem aplicar nada, com testes unitário e de contrato.

> **PENDENTE:** retirada de setor com usuários ativos ou convites pendentes (`SECTOR_HAS_LINKED_USERS`, ADR-017). As contagens por setor e por propriedade pertencem ao Serviço de Usuários, e o contrato de Usuários ainda não as traz. O inspetor padrão informa que nenhum setor tem vínculo, e a retirada não é bloqueada por usuários.
> - **O que destrava:** decisão de Eduardo Kipper no contrato de Usuários e a entrega na TASK-USER-003.
> - **O que muda quando destravar:** um inspetor que lê as contagens substitui o padrão; o formato do 409 já segue o contrato.

> **PENDENTE:** migrations em mais de uma ponta. As migrations desta Task (`20261014_org002a` e `20261014_org002b`), a da TASK-ORG-004 (`20261014_org004a`) e a da TASK-ORG-009 (`20261005_org009a`) partem da mesma `20261005_org008a`.
> - **O que destrava:** a ordem de merge dos três PRs (SURA#53, SURA#54 e SURA#55).
> - **O que muda quando destravar:** uma migration de união (`alembic merge`) ou o ajuste do `down_revision` da migration que entrar depois.

> **PENDENTE:** repositório e branch base. A Task ainda não registra o repositório da entrega; em 03/10, Eduardo indicou o repositório `SURA` com a branch base `dev`, e a entrega seguiu essa indicação.
> - **O que destrava:** registro da definição na Task.

> **PENDENTE:** as regras de negócio e a Matriz de permissões de Estrutura Organizacional estão `em-revisao`. A permissão `structures.propertyTypes.sectors.update` vem do ADR-017 e precisa constar da Matriz, conforme o próprio ADR.
> - **O que destrava:** validação da Matriz de permissões.
