---
tipo: task
status: rascunho
identificador: TASK-ORG-020
execucao:
modulo: estrutura-organizacional
area: backend
atualizado_em: 2026-10-19
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-19
tags:
  - tipo/task
  - status/rascunho
  - modulo/estrutura-organizacional
  - area/backend
---

# TASK-ORG-020 — Implementar as opções do formulário e a busca de responsáveis de propriedade

## Objetivo

Implementar no serviço de Estrutura Organizacional (`services/org-api`) as operações `getPropertyFormOptions` (`GET /properties/form-options`) e `listPropertyManagers` (`GET /properties/managers`), para que o formulário de cadastro e de edição de propriedade tenha os valores de tipo, situação e UF e a lista de responsáveis.

## Contexto

Categoria: backend. Módulo: Estrutura Organizacional.

O [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) declara as duas operações com `x-sura-status: APROVADO_NAO_IMPLEMENTADO`. A [TASK-ORG-008](../../../docs/09-tasks/backend/task-org-008-implementar-cadastro-e-manutencao-de-propriedades.md) implementou `createProperty`, `getProperty`, `updateProperty`, `listProperties` e `inactivateProperty`, e nenhuma Task cobre estas duas rotas. A própria TASK-ORG-008 registra, na pendência das decisões da D7, que faltava a rota de opções de seleção de propriedade.

O cadastro exige o responsável (`managerId`) desde a [TASK-ORG-014](../../../docs/09-tasks/backend/task-org-014-ajustar-cadastro-de-propriedades-as-decisoes-do-mvp.md), conforme a `RN-ORG-198`. As telas da [TASK-ORG-012](../../../docs/09-tasks/frontend/task-org-012-telas-de-propriedades.md) buscam as opções do campo "Responsável" em `listPropertyManagers`, como diz a [Especificação de UX/UI de Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md). O aplicativo chama `GET /properties/managers?query=<texto>&limit=8`.

Hoje o `org-api` da `dev` não implementa as duas rotas. Testando o aplicativo da TASK-ORG-012 contra o ambiente local, `GET /api/v1/properties/form-options` e `GET /api/v1/properties/managers` caem em `getProperty`, que trata `form-options` e `managers` como identificador e responde HTTP 404 com `PROPERTY_NOT_FOUND`. Com isso, o cadastro e a edição de propriedade não funcionam no aplicativo.

Os responsáveis são usuários, e os dados de usuário pertencem ao Serviço de Usuários ([ADR-001](../../../docs/02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md) e [ADR-016](../../../docs/02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md)). O `users-api` da `dev` só implementa operações internas (`findUserIdentityByEmail`, `listPropertyUserLinks`, `countPropertyUserLinks`, `getUserIdentity` e `getUserAuthorization`), sem busca de usuários. Por isso a busca dos responsáveis usa uma operação interna nova do Serviço de Usuários (decisão D1), e esta Task a consome pelo mock de dependência do [ADR-021](../../../docs/02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md) até ela existir.

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/org-api`
- **Branch de trabalho:** `feature/task-org-020-opcoes-do-formulario-e-responsaveis-de-propriedade`
- **Branch base:** `dev`

## Decisões

Decisões de Eduardo Kipper em 2026-10-19, tomadas sobre as pendências do primeiro rascunho desta Task. Elas estão registradas nas propostas de alteração dos dois contratos, nesta mesma branch: `rascunhos/04-contratos/openapi/estrutura-organizacional.openapi.yaml` e `rascunhos/04-contratos/openapi/usuarios.openapi.yaml`, que aguardam aprovação.

| # | Decisão |
| --- | --- |
| D1 | **Fonte dos responsáveis:** o Serviço de Usuários, pela operação de consumo interno `listPropertyManagerCandidates` (`GET /users/property-manager-candidates`), chamada pelo `org-api`. A operação recebe `query` e `limit` e devolve itens com `id`, `name` e, quando houver, `phone` e `email`, o mesmo formato de `Manager`. Ela não exige permissão nem credencial de usuário (`security: []`), como `getUserIdentity` e `getUserAuthorization`: o `org-api` já verificou `structures.properties.read`. A implementação no `users-api` é da [TASK-USER-011](task-user-011-buscar-candidatos-a-responsavel-de-propriedade.md). |
| D2 | **Quem pode ser responsável:** usuários ativos cujos perfis concedem a permissão `structures.properties.manage`, com ou sem escopo. A permissão é declarada pelo `org-api` no catálogo de permissões (`PERMISSION_CATALOG`, em `org_api/domain/permissions.py`) e marca a elegibilidade para responsável; nenhuma operação do `org-api` a exige. Quem tem o `admin` recebe todas as permissões ([ADR-030](../../../docs/02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md)) e, por isso, é elegível. O Serviço de Usuários, dono do vínculo entre perfil e permissão ([ADR-007](../../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md)), aplica o filtro. |
| D3 | **Limite de `limit`:** inteiro de 1 a 50, com padrão 8. Valor acima de 50, menor que 1 ou não inteiro retorna HTTP 400 com `VALIDATION_ERROR` (ADR-011). |
| D4 | **Busca por `query`:** procura o texto no nome ou no e-mail do usuário, por "contém", ignorando caixa e acento. `query` omitida ou vazia devolve o início da lista. O resultado é ordenado por nome, em ordem crescente. A busca é feita pelo Serviço de Usuários; o `org-api` repassa `query` e `limit`. |
| D5 | **Situações em `statuses`:** somente `active` ("Ativa") e `implementation` ("Em implantação"), as situações aceitas no cadastro (`RN-ORG-199`). `inactive` não é devolvida, porque a inativação tem rota própria (`inactivateProperty`). |

## O que deve ser feito (escopo)

- Implementar `getPropertyFormOptions` (`GET /properties/form-options`), devolvendo `types`, `statuses` e `states` como listas de `SelectOption` (`label` e `value`), no formato do contrato e conforme a D5;
- implementar `listPropertyManagers` (`GET /properties/managers`), com os parâmetros `query` e `limit` (D3) e a resposta `items` de `Manager`, obtida da operação interna do Serviço de Usuários (D1, D2 e D4);
- criar o cliente HTTP de `listPropertyManagerCandidates` no padrão do cliente de `countPropertyUserLinks` da TASK-ORG-008 (variáveis `USERS_API_*`, timeout, uma retentativa e circuit breaker), sem enviar o access token do usuário, porque a operação não exige credencial de usuário (D1);
- incluir a operação no mock do Serviço de Usuários usado no ambiente local (ADR-021), configurável para sucesso, lista vazia, ausência de resposta e indisponibilidade;
- acrescentar `structures.properties.manage` ao `PERMISSION_CATALOG` do `org-api` (D2);
- declarar as duas rotas de modo que não sejam tratadas como `/properties/{id}`;
- verificar a permissão `structures.properties.read` nas duas operações por meio da Auth API, como nas demais operações de propriedade;
- testes unitários e de contrato das duas operações e do cliente.

## O que não deve ser feito (fora do escopo)

- Implementar `listPropertyManagerCandidates` no `users-api`, que é da [TASK-USER-011](task-user-011-buscar-candidatos-a-responsavel-de-propriedade.md);
- registrar o catálogo de permissões do `org-api` em `registerPermissionCatalog` (ver Pendências);
- vários responsáveis por propriedade e responsável principal (`RN-ORG-33` e `RN-ORG-34`): o contrato tem um único `managerId`, e a conciliação está pendente na [FEAT-ORG-001](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md);
- validar no cadastro e na edição se o `managerId` informado é elegível, que não consta desta Task nem da TASK-ORG-014;
- o vocabulário de `region` e o filtro de região da listagem, tratados na [TASK-ORG-011](../../../docs/09-tasks/backend/task-org-011-implementar-busca-na-estrutura-organizacional.md);
- `/sectors/form-options`, tratada na [TASK-ORG-015](../../../docs/09-tasks/backend/task-org-015-integrar-setores-tipos-de-propriedade-e-cargos.md);
- qualquer alteração no aplicativo, tratada na TASK-ORG-012.

## Regras e referências

- [FEAT-ORG-001 — Cadastro e manutenção de propriedades](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md);
- [Regras de negócio de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md), `RN-ORG-198` (campos obrigatórios, entre eles o responsável) e `RN-ORG-199` (situação na criação) (status: em revisão);
- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), operações `getPropertyFormOptions` e `listPropertyManagers` e schemas `SelectOption`, `PropertyType`, `PropertyStatus` e `Manager`;
- [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml), operação `listPropertyManagerCandidates` e schema `PropertyManagerCandidate`, na proposta desta branch;
- [TASK-USER-011 — Expor a busca de candidatos a responsável de propriedade no Serviço de Usuários](task-user-011-buscar-candidatos-a-responsavel-de-propriedade.md), rascunho desta branch;
- [Especificação de UX/UI de Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), seção do cadastro de propriedade, com os rótulos "Hotel" e "Sede" e "Ativa" e "Em implantação";
- [ADR-001](../../../docs/02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md), [ADR-007](../../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), [ADR-016](../../../docs/02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md) e [ADR-030](../../../docs/02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md);
- [ADR-010 — `camelCase` nos contratos públicos](../../../docs/02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md), [ADR-011 — Validação HTTP 400 segura e estrita](../../../docs/02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md) e [ADR-019 — Respostas e erros de autorização](../../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md);
- [ADR-021 — Mocks de dependências entre serviços](../../../docs/02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md);
- [TASK-ORG-008 — Implementar o cadastro e a manutenção de propriedades](../../../docs/09-tasks/backend/task-org-008-implementar-cadastro-e-manutencao-de-propriedades.md) e [TASK-ORG-014 — Ajustar o cadastro de propriedades às decisões do MVP](../../../docs/09-tasks/backend/task-org-014-ajustar-cadastro-de-propriedades-as-decisoes-do-mvp.md).

## Requisitos técnicos

- Os valores de `value` são os canônicos do contrato, em minúsculas e não traduzidos, salvo a UF, cujo exemplo no contrato é a sigla (`PR`); `label` é o rótulo em português do Brasil;
- `types` traz `hotel` ("Hotel") e `headquarters` ("Sede"); `statuses` traz `active` ("Ativa") e `implementation` ("Em implantação");
- `states` traz as 27 unidades federativas, com o rótulo no formato do exemplo do contrato, "PR — Paraná";
- parâmetro desconhecido na consulta retorna HTTP 400 com `VALIDATION_ERROR`, sem ecoar o valor recebido (ADR-011);
- falta de `structures.properties.read` retorna HTTP 403 com `FORBIDDEN`, e a indisponibilidade da resolução de permissões, HTTP 503, como nas demais operações de propriedade (ADR-019);
- a consulta ao Serviço de Usuários segue a seção 5.4 do [HLD geral do SURA](../../../docs/02-arquitetura/hld/hld-geral-sura.md#54-comunicação-entre-serviços): timeout, retentativa só em leitura e circuit breaker;
- a indisponibilidade do Serviço de Usuários em `listPropertyManagers` responde HTTP 503 com `SERVICE_UNAVAILABLE`, como a inativação da TASK-ORG-008, com a mesma pendência de código registrada lá;
- `getPropertyFormOptions` não consulta outro serviço.

## Dependências

Bloqueada por: aprovação das propostas de alteração dos contratos de Estrutura Organizacional e de Usuários desta branch. A implementação no `org-api` não depende do `users-api`: usa o mock do ADR-021.

O critério de integração com o serviço real depende da [TASK-USER-011](task-user-011-buscar-candidatos-a-responsavel-de-propriedade.md).

Desbloqueia: o cadastro e a edição de propriedade nas telas da [TASK-ORG-012](../../../docs/09-tasks/frontend/task-org-012-telas-de-propriedades.md).

## Critérios de aceite

Opções do formulário:

- [ ] `GET /properties/form-options` retorna HTTP 200 com `success: true` e `data` com `types`, `statuses` e `states`, cada item com `label` e `value`, válido contra o schema do contrato.
- [ ] `types` contém exatamente `hotel` ("Hotel") e `headquarters` ("Sede").
- [ ] `statuses` contém exatamente `active` ("Ativa") e `implementation` ("Em implantação").
- [ ] `states` contém as 27 unidades federativas, com a sigla em `value`.

Responsáveis, verificáveis contra o mock do Serviço de Usuários:

- [ ] `GET /properties/managers` sem parâmetros repassa `limit=8` ao Serviço de Usuários e retorna HTTP 200 com `success: true` e `data.items`, cada item válido contra o schema `Manager`.
- [ ] `GET /properties/managers?query=ana&limit=3` repassa `query=ana` e `limit=3` ao Serviço de Usuários e devolve os itens recebidos, na mesma ordem.
- [ ] Com o mock devolvendo lista vazia, a rota retorna HTTP 200 com `data.items` vazio.
- [ ] Com o mock indisponível ou sem resposta dentro do timeout, a rota retorna HTTP 503 com `SERVICE_UNAVAILABLE`.
- [ ] `limit=0`, `limit=51` e `limit=abc` retornam HTTP 400 com `VALIDATION_ERROR`, sem chamar o Serviço de Usuários.
- [ ] A chamada ao Serviço de Usuários não leva o access token do usuário.

Gerais:

- [ ] Nenhuma das duas rotas responde HTTP 404 com `PROPERTY_NOT_FOUND`, e `GET /properties/{id}` com um identificador existente continua devolvendo a propriedade.
- [ ] Uma consulta com parâmetro desconhecido em qualquer das duas rotas retorna HTTP 400 com `VALIDATION_ERROR`.
- [ ] As duas rotas sem `structures.properties.read` retornam HTTP 403 com `FORBIDDEN`.
- [ ] `structures.properties.manage` consta do `PERMISSION_CATALOG` do `org-api`.

Integração, que exige o serviço real (ADR-021, limite 3):

- [ ] Contra o `users-api` real, `GET /properties/managers` devolve somente usuários ativos com `structures.properties.manage` (inclusive os com `admin`), filtrados por `query` no nome ou no e-mail e ordenados por nome.

## Pendências

> **PENDENTE:** aprovação das propostas de alteração dos contratos de Estrutura Organizacional e de Usuários, em `rascunhos/04-contratos/openapi/` nesta branch, que registram as decisões D1 a D5.
> - **O que destrava:** Eduardo Kipper preencher `aprovado_por` e `aprovado_em` no cabeçalho das duas propostas e pedir a promoção.
> - **O que muda quando destravar:** nada, se a aprovação mantiver as decisões; se mudar o caminho ou o formato de `listPropertyManagerCandidates`, o cliente e o mock do `org-api` acompanham.

> **PENDENTE:** autenticação entre serviços. `listPropertyManagerCandidates` não exige credencial de usuário (D1), como as consultas de identidade, e a autenticação do `org-api` como serviço chamador depende do ADR de autenticação entre serviços, ainda não criado.
> - **O que destrava:** ADR de autenticação entre serviços.
> - **O que muda quando destravar:** o cliente passa a enviar a credencial definida, e os testes do cliente acompanham.

> **PENDENTE:** registro do catálogo de Estrutura Organizacional. O `org-api` da `dev` declara o seu catálogo em `PERMISSION_CATALOG`, mas não o registra em `registerPermissionCatalog`, e nenhuma Task cobre esse registro. Sem ele, `structures.properties.manage` não chega ao Serviço de Usuários, e nenhum usuário é candidato a responsável no serviço real, nem quem tem o `admin`.
> - **O que destrava:** Task que faça o `org-api` registrar o próprio catálogo.
> - **O que muda quando destravar:** nada nesta Task; até lá, o seed local da [TASK-USER-011](task-user-011-buscar-candidatos-a-responsavel-de-propriedade.md) inclui a permissão, para a verificação local.

> **PENDENTE:** o identificador `TASK-ORG-020` e o nome da branch devem ser conferidos no índice de Tasks na hora da promoção. Os números `TASK-ORG-018` e `TASK-ORG-019` não estão no índice da `main`, mas já são usados em branches do `docs-sura` (`docs/task-doc-043-menu-de-vinculos` e `feature/task-org-009-cadastro-e-manutencao-de-setores`).
