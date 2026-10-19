---
tipo: task
status: rascunho
identificador: TASK-ORG-020
execucao:
modulo: estrutura-organizacional
area: backend
atualizado_em: 2026-10-19
aprovado_por:
aprovado_em:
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

O cadastro exige o responsável (`managerId`) desde a [TASK-ORG-014](../../../docs/09-tasks/backend/task-org-014-ajustar-cadastro-de-propriedades-as-decisoes-do-mvp.md), conforme a `RN-ORG-198`, e as telas da [TASK-ORG-012](../../../docs/09-tasks/frontend/task-org-012-telas-de-propriedades.md) buscam as opções do campo "Responsável" em `listPropertyManagers`, como diz a [Especificação de UX/UI de Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md).

Hoje o `org-api` da `dev` não implementa as duas rotas. Testando o aplicativo da TASK-ORG-012 contra o ambiente local, `GET /api/v1/properties/form-options` e `GET /api/v1/properties/managers` caem em `getProperty`, que trata `form-options` e `managers` como identificador e responde HTTP 404 com `PROPERTY_NOT_FOUND`. Com isso, o cadastro e a edição de propriedade não funcionam no aplicativo.

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/org-api`
- **Branch de trabalho:** `feature/task-org-020-opcoes-do-formulario-e-responsaveis-de-propriedade`
- **Branch base:** `dev`

## O que deve ser feito (escopo)

- Implementar `getPropertyFormOptions` (`GET /properties/form-options`), devolvendo `types`, `statuses` e `states` como listas de `SelectOption` (`label` e `value`), no formato do contrato;
- implementar `listPropertyManagers` (`GET /properties/managers`), com os parâmetros `query` e `limit` e a resposta `items` de `Manager` (`id`, `name` e, quando houver, `phone` e `email`), no formato do contrato;
- declarar as duas rotas de modo que não sejam tratadas como `/properties/{id}`;
- verificar a permissão `structures.properties.read` nas duas operações por meio da Auth API, como nas demais operações de propriedade;
- testes unitários e de contrato das duas operações.

## O que não deve ser feito (fora do escopo)

- Vários responsáveis por propriedade e responsável principal (`RN-ORG-33` e `RN-ORG-34`): o contrato tem um único `managerId`, e a conciliação está pendente na [FEAT-ORG-001](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md);
- validar no cadastro e na edição se o `managerId` informado existe, que não consta desta Task nem da TASK-ORG-014;
- o vocabulário de `region` e o filtro de região da listagem, tratados na [TASK-ORG-011](../../../docs/09-tasks/backend/task-org-011-implementar-busca-na-estrutura-organizacional.md);
- `/sectors/form-options`, tratada na [TASK-ORG-015](../../../docs/09-tasks/backend/task-org-015-integrar-setores-tipos-de-propriedade-e-cargos.md);
- qualquer alteração no aplicativo, tratada na TASK-ORG-012.

## Regras e referências

- [FEAT-ORG-001 — Cadastro e manutenção de propriedades](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md);
- [Regras de negócio de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md), `RN-ORG-198` (campos obrigatórios, entre eles o responsável) e `RN-ORG-199` (situação na criação) (status: em revisão);
- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), operações `getPropertyFormOptions` e `listPropertyManagers` e schemas `SelectOption`, `PropertyType`, `PropertyStatus` e `Manager`;
- [Especificação de UX/UI de Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), seção do cadastro de propriedade, com os rótulos "Hotel" e "Sede" e "Ativa" e "Em implantação";
- [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../../docs/02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md), que permite à Estrutura Organizacional consultar dados do Serviço de Usuários;
- [ADR-010 — `camelCase` nos contratos públicos](../../../docs/02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md), [ADR-011 — Validação HTTP 400 segura e estrita](../../../docs/02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md) e [ADR-019 — Respostas e erros de autorização](../../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md);
- [ADR-021 — Mocks de dependências entre serviços](../../../docs/02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md), para o ambiente local;
- [TASK-ORG-008 — Implementar o cadastro e a manutenção de propriedades](../../../docs/09-tasks/backend/task-org-008-implementar-cadastro-e-manutencao-de-propriedades.md) e [TASK-ORG-014 — Ajustar o cadastro de propriedades às decisões do MVP](../../../docs/09-tasks/backend/task-org-014-ajustar-cadastro-de-propriedades-as-decisoes-do-mvp.md).

## Requisitos técnicos

- Os valores de `value` são os canônicos do contrato, em minúsculas e não traduzidos, salvo a UF, cujo exemplo no contrato é a sigla (`PR`); `label` é o rótulo em português do Brasil;
- `types` traz os valores de `PropertyType` (`hotel` e `headquarters`), com os rótulos "Hotel" e "Sede" da Especificação de UX/UI;
- o rótulo de cada UF segue o formato do exemplo do contrato, "PR — Paraná";
- parâmetro desconhecido na consulta e `limit` menor que 1 ou não inteiro retornam HTTP 400 com `VALIDATION_ERROR`, sem ecoar o valor recebido (ADR-011);
- `limit` omitido vale 8, como o padrão do contrato;
- falta de `structures.properties.read` retorna HTTP 403 com `FORBIDDEN`, e a indisponibilidade da resolução de permissões, HTTP 503, como nas demais operações de propriedade (ADR-019);
- se a fonte dos responsáveis for outro serviço, a consulta segue a seção 5.4 do [HLD geral do SURA](../../../docs/02-arquitetura/hld/hld-geral-sura.md#54-comunicação-entre-serviços) (timeout, retentativa só em leitura e circuit breaker), como o cliente de `countPropertyUserLinks` da TASK-ORG-008.

## Dependências

Bloqueada por:

- decisão da fonte dos responsáveis em `listPropertyManagers` (ver Pendências), somente para essa operação.

Desbloqueia: o cadastro e a edição de propriedade nas telas da [TASK-ORG-012](../../../docs/09-tasks/frontend/task-org-012-telas-de-propriedades.md).

## Critérios de aceite

- [ ] `GET /properties/form-options` retorna HTTP 200 com `success: true` e `data` com `types`, `statuses` e `states`, cada item com `label` e `value`, válido contra o schema do contrato.
- [ ] `types` contém exatamente `hotel` e `headquarters`, com os rótulos "Hotel" e "Sede".
- [ ] `states` contém as 27 unidades federativas, com a sigla em `value`.
- [ ] `GET /properties/managers` sem parâmetros retorna HTTP 200 com `success: true` e `data.items`, com no máximo 8 itens, cada um válido contra o schema `Manager`.
- [ ] `GET /properties/managers?limit=3` retorna no máximo 3 itens.
- [ ] `GET /properties/managers?query=<termo>` retorna somente responsáveis que correspondem ao termo, conforme o critério definido na pendência da busca.
- [ ] Nenhuma das duas rotas responde HTTP 404 com `PROPERTY_NOT_FOUND`, e `GET /properties/{id}` com um identificador existente continua devolvendo a propriedade.
- [ ] `GET /properties/managers?limit=0` e uma consulta com parâmetro desconhecido em qualquer das duas rotas retornam HTTP 400 com `VALIDATION_ERROR`.
- [ ] As duas rotas sem `structures.properties.read` retornam HTTP 403 com `FORBIDDEN`.

## Pendências

> **PENDENTE:** fonte dos responsáveis em `listPropertyManagers`. O contrato não diz de onde vêm nem quem pode ser responsável. O mais provável é o Serviço de Usuários, que é dono dos dados de usuário (ADR-016), mas o [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml) não tem operação de consumo interno para buscar candidatos a responsável; `listUsers` é pública e exige permissões próprias. Também não está definido se o candidato precisa estar ativo, ter um cargo ou perfil específico ou estar vinculado à propriedade.
> - **O que destrava:** decisão de Eduardo Kipper sobre a fonte e o critério de elegibilidade, registrada no contrato de Estrutura Organizacional e, se a fonte for o Serviço de Usuários, uma operação no contrato de Usuários e a Task que a implementa.
> - **O que muda quando destravar:** o cliente HTTP e o mock de dependência do ADR-021 de `listPropertyManagers`, e os critérios de aceite da busca. Se a decisão demorar, o responsável pode propor dividir esta Task, entregando antes `getPropertyFormOptions`, que não depende dela.

> **PENDENTE:** limite máximo de `limit` em `listPropertyManagers`. O contrato o deixa PENDENTE (`x-sura-pendencias` e descrição do parâmetro), e também não diz o que acontece acima do máximo: HTTP 400 ou corte no máximo. Esta Task não decide.
> - **O que destrava:** decisão no contrato de Estrutura Organizacional.
> - **O que muda quando destravar:** a validação de `limit` e um critério de aceite para o valor acima do máximo.

> **PENDENTE:** critério da busca de `query`. O contrato diz só que "a busca ocorre no servidor" e que a query vazia devolve o início da lista; não diz em quais campos procura (nome, e-mail ou telefone), se ignora caixa e acento, como `listProperties`, nem a ordem do resultado.
> - **O que destrava:** decisão no contrato de Estrutura Organizacional, junto com a fonte dos responsáveis.
> - **O que muda quando destravar:** a consulta e o critério de aceite da busca.

> **PENDENTE:** quais situações `statuses` devolve. O contrato não diz se a lista inclui `inactive`. O cadastro aceita só `active` e `implementation` (`RN-ORG-199`, `PropertyInput`), e a Especificação de UX/UI oferece só "Ativa" e "Em implantação" no cadastro; `PropertyUpdateInput` aceita os três valores de `PropertyStatus`, mas a inativação tem rota própria. O rótulo de `inactive` também não está nas fontes lidas.
> - **O que destrava:** decisão no contrato de Estrutura Organizacional.
> - **O que muda quando destravar:** o conteúdo de `statuses` e um critério de aceite para ele.

> **PENDENTE:** o identificador `TASK-ORG-020` e o nome da branch devem ser conferidos no índice de Tasks na hora da promoção. Os números `TASK-ORG-018` e `TASK-ORG-019` não estão no índice da `main`, mas já são usados em branches do `docs-sura` (`docs/task-doc-043-menu-de-vinculos` e `feature/task-org-009-cadastro-e-manutencao-de-setores`).
