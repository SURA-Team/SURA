---
tipo: task
status: rascunho
identificador: TASK-ORG-002
execucao: concluida
modulo: estrutura-organizacional
area: backend
atualizado_em: 2026-10-15
aprovado_por: Guilherme Fischer  
aprovado_em: 2026-15-10
tags:
  - tipo/task
  - status/rascunho
  - execucao/concluida
  - area/backend
  - modulo/estrutura-organizacional
---

# TASK-ORG-002 — Controle otimista e vínculo atômico de setores

## Objetivo

Implementar a presença derivada do setor, a substituição atômica dos setores vinculados ao **tipo** de propriedade (`hotel` e `headquarters`) e o controle otimista de concorrência por `ETag` e `If-Match`.

## Contexto

Módulo de Estrutura Organizacional. O [ADR-017](../../../docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md) resolve dois problemas de uma vez: a presença deixa de ser valor único e passa a ser derivada, e a substituição da lista completa de setores passa a exigir controle de concorrência.

Pelo ADR-017 revisado (aprovado em 2026-10-07), os setores são vinculados ao **tipo** de propriedade, e não a cada propriedade: toda propriedade de um tipo tem os setores desse tipo. A lista de cada tipo tem versão própria, separada da versão das propriedades.

Sem esse controle, duas telas abertas sobre a mesma propriedade descartariam silenciosamente a alteração uma da outra.

## Escopo

- Coluna de versão inteira na propriedade, incrementada em toda escrita da propriedade (edição e inativação); a substituição dos setores de um tipo não a altera;
- `ETag` devolvido em `GET /properties/{id}`;
- `GET /property-types/{type}/sectors`, com a lista de setores do tipo e o `ETag` da versão da lista; um tipo sem vínculo devolve a lista vazia na versão 1;
- `If-Match` exigido em `PUT /property-types/{type}/sectors`, `PUT /properties/{id}` e `POST /properties/{id}/inactivate`;
- substituição atômica da lista de `sectorIds` do tipo;
- `sector.presence` derivada dos vínculos por tipo, somente leitura.

## Fora do escopo

- Tratamento do `ETag` no cliente, tratado na [TASK-ORG-006](../../../docs/09-tasks/frontend/task-org-006-ajustes-do-aplicativo-de-estrutura.md);
- contrato, tratado na [TASK-DOC-038 — Completar o contrato de Estrutura Organizacional para as features do MVP](../../../docs/09-tasks/documentacao/task-doc-038-completar-contrato-de-estrutura-para-as-features.md).

## Regras e referências

- [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../../docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md);
- [ADR-019 — Respostas e erros de autorização](../../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md), quanto aos códigos de precondição;
- [Regras de negócio de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão; usar somente como contexto não validado);
- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), operações `getPropertyTypeSectors` e `replacePropertyTypeSectors`.

## Dependências

Sem dependência bloqueante para a conclusão. O 403 de setor não autorizado depende da resolução de permissões pela Auth API, conforme o [ADR-007](../../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), e foi levado para a [TASK-AUTH-018](../../../docs/09-tasks/backend/task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md) (decisão P3).

## Requisitos técnicos

| Situação | Resposta |
|---|---|
| `If-Match` divergente da versão atual | HTTP 412 com `PRECONDITION_FAILED` |
| `If-Match` ausente | HTTP 428 com `PRECONDITION_REQUIRED` |
| `sectorId` inexistente | HTTP 400, nada aplicado |
| Setor não autorizado | HTTP 403, nada aplicado. *Levado para a TASK-AUTH-018 (P3); esta Task só testou com permissões simuladas* |
| `sectorIds` repetidos | Tratados como conjunto, sem erro |

- a lista de setores de cada tipo tem versão própria (tabela `property_type_sector_versions`), separada da versão das propriedades;
- `presence` não é persistida de forma independente: é sempre calculada;
- um setor sem vínculo algum tem `presence` vazia, e isso é estado válido.

## Estado da entrega

O código está no [SURA#55](https://github.com/SURA-Team/SURA/pull/55), mesclado na `dev` em 2026-10-14, na branch `backend/task-org-002-controle-otimista-e-vinculo-de-setores`. Este rascunho **registra a conclusão**: todos os critérios que ficaram nesta Task estão marcados, e os critérios que esta Task não cumpre foram levados para outras Tasks por decisão do responsável (seção 8 do [Guia de execução de tasks](../../../docs/00-governanca/guia-de-execucao-de-tasks.md); mesmo caminho da [TASK-ORG-008](../../../docs/09-tasks/backend/task-org-008-implementar-cadastro-e-manutencao-de-propriedades.md)). Os critérios marcados abaixo têm a evidência na descrição do SURA#55.

**Task atualizada ao ADR-017 (decisão P1).** A Task descrevia `PUT /properties/{id}/sectors`, mas o ADR-017 revisado e o contrato aprovado vinculam os setores ao **tipo** de propriedade, por `PUT /property-types/{type}/sectors`, e dizem que a substituição de setores do tipo não altera a versão das propriedades. O escopo, a referência ao contrato e os critérios agora seguem o ADR, que pedia a revisão desta Task. A entrega já seguia o ADR e o contrato. Decisão do responsável pela Task, Guilherme Fischer, em 2026-10-15, ainda sujeita à aprovação do documento.

Decisões do responsável pela Task, aplicadas neste rascunho:

| # | Decisão |
| --- | --- |
| P1 | **Decidida e aplicada:** Task atualizada ao ADR-017 revisado, com as rotas por tipo de propriedade e sem o critério da versão da propriedade quando só os vínculos mudam |
| P2 | **Decidida:** os critérios dependentes da lista real de setores (inexistente, repetido, presença e `presence` na entrada) passam para a [TASK-ORG-015](../../../docs/09-tasks/backend/task-org-015-integrar-setores-tipos-de-propriedade-e-cargos.md) (aprovada por Eduardo Kipper em 2026-10-14, ainda em pull request), que liga o vínculo por tipo ao cadastro de setores. Decisão do responsável pela Task, Guilherme Fischer, em 2026-10-15 |
| P3 | **Decidida:** o 403 de setor não autorizado deixa de ser requisito desta Task e passa para a [TASK-AUTH-018](../../../docs/09-tasks/backend/task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md), que resolve as permissões pela Auth API. A verificação contra a Auth API real, depois da AUTH-018, fica na tarefa de verificação do ClickUp com vencimento em 2026-10-21. Decisão do responsável pela Task, Guilherme Fischer, em 2026-10-15 |
| P4 | **Decidida:** a retirada de setor com usuários ativos ou convites pendentes (`SECTOR_HAS_LINKED_USERS`) é levada para a [TASK-ORG-005](../../../docs/09-tasks/backend/task-org-005-consulta-de-vinculos-e-contagens.md), que consulta o Serviço de Usuários, como a [TASK-ORG-015](../../../docs/09-tasks/backend/task-org-015-integrar-setores-tipos-de-propriedade-e-cargos.md) já estabelece para o que depende de usuários. Decisão do responsável pela Task, Guilherme Fischer, em 2026-10-15 |

## Critérios de aceite

- [x] `GET /properties/{id}` devolve o header `ETag`.
- [x] `PUT /property-types/{type}/sectors` sem `If-Match` retorna HTTP 428 com `PRECONDITION_REQUIRED`.
- [x] `PUT /property-types/{type}/sectors` com `If-Match` desatualizado retorna HTTP 412 com `PRECONDITION_FAILED` e nada é alterado.
- [x] Duas atualizações concorrentes sobre a mesma propriedade: a segunda falha com 412, e a primeira permanece aplicada.
- [x] `PUT /properties/{id}` e `POST /properties/{id}/inactivate` exigem `If-Match` com o mesmo comportamento.
- [x] `GET /property-types/{type}/sectors` devolve a lista de setores do tipo e o `ETag` da versão da lista, e um tipo sem vínculo devolve a lista vazia na versão 1.
- [x] A lista de setores de cada tipo de propriedade tem versão própria (`ETag`), independente da dos outros tipos. *Substitui o critério anterior, da versão da propriedade, que o ADR-017 revisado contradiz (P1).*

Cinco critérios saíram desta Task e passaram para a [TASK-ORG-015](../../../docs/09-tasks/backend/task-org-015-integrar-setores-tipos-de-propriedade-e-cargos.md), conforme a decisão P2: `sectorId` inexistente retorna HTTP 400, `sectorId` repetido é aceito como conjunto, o último vínculo removido tira o tipo de `sector.presence`, um setor sem vínculo responde com `presence` vazia e `presence` na entrada retorna HTTP 400. A lógica existe e foi testada com um catálogo de teste, mas o cadastro real de setores só é ligado ao vínculo pela ORG-015. O 403 de setor não autorizado foi para a [TASK-AUTH-018](../../../docs/09-tasks/backend/task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md) (decisão P3), e a retirada de setor com usuários ou convites, para a [TASK-ORG-005](../../../docs/09-tasks/backend/task-org-005-consulta-de-vinculos-e-contagens.md) (decisão P4).

As evidências dos critérios marcados estão na descrição do [SURA#55](https://github.com/SURA-Team/SURA/pull/55).

## Pendências

> **PENDENTE:** a descrição da tarefa no ClickUp ainda cita `PUT /properties/{id}/sectors`. Depois da aprovação desta Task, a descrição precisa ser reescrita para seguir o texto atualizado.
> - **O que destrava:** aprovação desta Task.

> **PENDENTE:** a substituição dos setores de um tipo não alterar a versão das propriedades é verdadeira por construção (a lista e a versão do tipo ficam em tabelas próprias), mas não há teste dedicado que prove isso.
> - **O que destrava:** um teste na TASK-ORG-015 ou em ajuste posterior do `org-api`.

> **PENDENTE:** catálogo de setores. Os critérios que dependem da lista real de setores passaram para a TASK-ORG-015 (decisão P2), ainda em pull request (docs-sura#69), que só deve ser aprovada depois da TASK-DOC-042 (docs-sura#65). Até a integração, o serviço usa um catálogo vazio: só a lista vazia é aceita em `PUT /property-types/{type}/sectors`, e qualquer setor informado responde HTTP 400.
> - **O que destrava:** a implementação da TASK-ORG-015.
> - **O que muda quando destravar:** um adaptador sobre o repositório de setores substitui o catálogo vazio, e a `presence` passa a sair na resposta do setor, com testes de contrato.

> **PENDENTE:** dois critérios levados para a TASK-ORG-015 não constam dos critérios dela: o `sectorId` repetido ser aceito como conjunto (hoje coberto pelo código e por teste com catálogo de teste) e `presence` na entrada do setor retornar HTTP 400 (que depende da TASK-ORG-009).
> - **O que destrava:** decisão de Eduardo Kipper sobre incluir esses dois critérios na TASK-ORG-015.

> **PENDENTE:** setor não autorizado (HTTP 403, texto da Task). Depende de a Auth API resolver o escopo `sector`; hoje uma permissão condicional a escopo não autoriza, e o serviço só foi testado com permissões simuladas. Este comportamento foi levado para a TASK-AUTH-018 (decisão P3), mas a TASK-AUTH-018 aprovada ainda não tem critério para ele.
> - **O que destrava:** a TASK-AUTH-018 concluída e a decisão de Eduardo Kipper para incluir o critério nela; a verificação contra a Auth API real fica na tarefa do ClickUp com vencimento em 2026-10-21.
> - **O que muda quando destravar:** o serviço avalia o escopo por setor e responde 403 sem aplicar nada, com testes unitário e de contrato.

> **PENDENTE:** retirada de setor com usuários ativos ou convites pendentes (`SECTOR_HAS_LINKED_USERS`, ADR-017). As contagens por setor e por propriedade pertencem ao Serviço de Usuários, e o contrato de Usuários ainda não as traz. O inspetor padrão informa que nenhum setor tem vínculo, e a retirada não é bloqueada por usuários. Este comportamento foi levado para a TASK-ORG-005 (decisão P4), mas a TASK-ORG-005 aprovada ainda não tem critério para ele.
> - **O que destrava:** decisão de Eduardo Kipper para incluir o critério na TASK-ORG-005 e a entrega das contagens por setor no contrato de Usuários e na TASK-USER-003.
> - **O que muda quando destravar:** um inspetor que lê as contagens substitui o padrão; o formato do 409 já segue o contrato.

> **PENDENTE:** migrations em mais de uma ponta (coberta pela TASK-ORG-015). As migrations desta Task (`20261014_org002a` e `20261014_org002b`), a da TASK-ORG-004 (`20261014_org004a`) e a da TASK-ORG-009 (`20261005_org009a`) partem da mesma `20261005_org008a`.
> - **O que destrava:** os três PRs de código (SURA#53, SURA#54 e SURA#55) já entraram na `dev`. Se as pontas ainda não foram unidas, a união é coberta pelo critério `alembic upgrade head` da TASK-ORG-015.
> - **O que muda quando destravar:** uma migration de união (`alembic merge`) ou o ajuste do `down_revision` da migration que entrar depois.

> **PENDENTE:** repositório e branch base. A Task ainda não registra o repositório da entrega; em 03/10, Eduardo indicou o repositório `SURA` com a branch base `dev`, e a entrega seguiu essa indicação.
> - **O que destrava:** registro da definição na Task.

> **PENDENTE:** as regras de negócio e a Matriz de permissões de Estrutura Organizacional estão `em-revisao`. A permissão `structures.propertyTypes.sectors.update` vem do ADR-017 e precisa constar da Matriz, conforme o próprio ADR.
> - **O que destrava:** validação da Matriz de permissões.
