---
tipo: task
status: aprovado
identificador: TASK-ORG-008
execucao: concluida
modulo: estrutura-organizacional
area: backend
atualizado_em: 2026-10-13
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-14
tags:
  - tipo/task
  - status/aprovado
  - execucao/concluida
  - area/backend
  - modulo/estrutura-organizacional
---

# TASK-ORG-008 — Implementar o cadastro e a manutenção de propriedades

## Objetivo

Implementar no serviço de Estrutura Organizacional o cadastro, o detalhe, a edição, a listagem e a inativação de propriedades, conforme a FEAT-ORG-001.

## Contexto

Categoria: backend. Módulo: Estrutura Organizacional.

A [FEAT-ORG-001 — Cadastro e manutenção de propriedades](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md) faz parte do recorte do MVP. As Tasks existentes cobrem partes isoladas: a [TASK-ORG-001](../../../docs/09-tasks/backend/task-org-001-foto-da-propriedade-por-filed.md) cobre a foto, a [TASK-ORG-002](../../../docs/09-tasks/backend/task-org-002-controle-otimista-e-vinculo-de-setores.md) cobre o controle de concorrência e o vínculo de setores, e a [TASK-ORG-005](../../../docs/09-tasks/backend/task-org-005-consulta-de-vinculos-e-contagens.md) cobre a contagem de colaboradores. Esta Task implementa as operações de propriedade em si, sobre as quais essas partes se apoiam.

No ambiente local, as dependências de outros serviços usam o mock de dependência do [ADR-021](../../../docs/02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md).

A implementação desta Task está no `dev` do `SURA-Team/SURA`, pelo PR #46 daquele repositório. As decisões de 2026-10-09 e 2026-10-13, registradas na [TASK-DOC-042](../documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md), vieram depois dessa entrega; os ajustes que elas exigem estão na [TASK-ORG-014 — Ajustar o cadastro de propriedades às decisões do MVP](task-org-014-ajustar-cadastro-de-propriedades-as-decisoes-do-mvp.md).

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/org-api`
- **Branch de trabalho:** `feature/task-org-008-cadastro-e-manutencao-de-propriedades`
- **Branch base:** `dev`

## O que deve ser feito (escopo)

- Implementar as operações `createProperty`, `getProperty`, `updateProperty`, `listProperties` e `inactivateProperty` do [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml);
- validar a unicidade do CNPJ no cadastro e na edição;
- bloquear a inativação de propriedade já inativa ou com usuários de vínculo ativo, consultando o Serviço de Usuários, conforme o [ADR-016](../../../docs/02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md);
- ocultar a propriedade inativa das opções de seleção para novos vínculos, mantendo-a consultável;
- emitir evento de auditoria em cadastro, edição e inativação, na categoria "Alterações de cadastro" do [ADR-008](../../../docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md);
- verificar a permissão de cada operação por meio da Auth API, conforme o [ADR-007](../../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md).

## O que não deve ser feito (fora do escopo)

- Foto, controle de concorrência, vínculo de setores e contagem de colaboradores, tratados nas TASK-ORG-001, TASK-ORG-002 e TASK-ORG-005;
- campos obrigatórios do responsável e da situação, situação aceita na criação e código interno, tratados na [TASK-ORG-014](task-org-014-ajustar-cadastro-de-propriedades-as-decisoes-do-mvp.md);
- vários responsáveis e reativação, que dependem de decisão registrada na FEAT-ORG-001;
- bloqueio da inativação por convites pendentes, ver Pendências;
- busca e filtros, tratados na [TASK-ORG-011](task-org-011-implementar-busca-na-estrutura-organizacional.md);
- histórico exibido em tela, cujo recorte é `posterior`.

## Regras e referências

- [FEAT-ORG-001 — Cadastro e manutenção de propriedades](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md);
- [Regras de negócio de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md), `RN-ORG-11`, `RN-ORG-13`, `RN-ORG-16`, `RN-ORG-163` e `RN-ORG-169` (status: em revisão);
- [ADR-001 — Persistência por microsserviço](../../../docs/02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md);
- ADR-007, ADR-008, ADR-016 e ADR-021;
- [ADR-019 — Respostas e erros de autorização](../../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) e [ADR-029 — Histórico funcional separado da trilha de auditoria](../../../docs/02-arquitetura/adrs/ADR-029-historico-funcional-separado-da-auditoria.md);
- [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml), operação `countPropertyUserLinks`.

## Requisitos técnicos

- Os dados de propriedade vivem só no banco de Estrutura Organizacional;
- a consulta ao Serviço de Usuários segue a seção 5.4 do [HLD geral do SURA](../../../docs/02-arquitetura/hld/hld-geral-sura.md#54-comunicação-entre-serviços): timeout, retentativa só em leitura e circuit breaker;
- não há exclusão de propriedade em produção, conforme `RN-ORG-11`;
- as respostas de erro seguem o catálogo do [ADR-019](../../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md).

## Decisões de execução

Decisões do responsável pela Task para esta entrega. Nenhuma altera ADR, contrato ou regra; as lacunas de fonte estão em [Pendências](#pendências).

| # | Decisão |
| --- | --- |
| D1 | A contagem de colaboradores usa nesta Task um cliente HTTP de `countPropertyUserLinks` (`GET /users/link-counts`, até 100 `propertyId` por chamada), sem cache, com timeout, uma retentativa e circuit breaker, no padrão do cliente da Auth API, com as variáveis `USERS_API_*`. A chamada repassa o access token do usuário. O cache e `listPropertyLinkedUsers` continuam na TASK-ORG-005 |
| D2 | O evento de "Alterações de cadastro" sai por log estruturado (`sura_common.logging`), uma linha JSON por evento na saída padrão, conforme o ADR-008 e o ADR-029. A tabela `audit_events`, a migration e os repositórios de auditoria foram removidos |
| D2.1 | O histórico funcional do ADR-029 fica fora desta entrega; nenhuma Task o cobre hoje |
| D3 | A indisponibilidade da resolução de permissões responde HTTP 503 com `AUTH_PERMISSION_RESOLUTION_UNAVAILABLE`, como o contrato e o ADR-019 |
| D4 | Sem o filtro `status`, a listagem não devolve propriedades inativas. O parâmetro `status` fica para a TASK-ORG-011 e responde HTTP 400 até lá |
| D5 | A verificação local usa a composição da TASK-INFRA-003 e um override fora do repositório com os mocks de Autenticação e de Usuários; nada disso é versionado |
| D6 | Dockerfile e serviço do `org-api` no Compose ficam fora desta entrega; localmente, o serviço roda com uvicorn, apontando para as portas do Toxiproxy |
| D7 | Campos obrigatórios do cadastro: `name`, `document`, `type`, `zipCode`, `stateCode`, `city` e `addressLine`; `status` é opcional, com padrão `active`. `region` usa as cinco regiões do IBGE. `pageSize` tem padrão 20 e máximo 100, como o parâmetro `PageSize` do contrato. A edição só alterna entre `active` e `implementation`; sem `status`, mantém a situação atual, porque o `status` de `PropertyUpdateInput` não tem padrão no contrato. Cadastrar já inativa exige também `structures.properties.update`. Permissão condicional a `scope` não autoriza. O usuário da auditoria vem da claim `sub` do token. Depois desta entrega, os campos obrigatórios do cadastro e a situação na criação foram decididos nas `RN-ORG-198` e `RN-ORG-199`, e o ajuste está na [TASK-ORG-014](task-org-014-ajustar-cadastro-de-propriedades-as-decisoes-do-mvp.md). |
| D8 | Opção A, com a concordância de Eduardo Kipper: os dois critérios que dependem do Serviço de Usuários (listagem com a quantidade de colaboradores; inativação com vínculo ativo retornando HTTP 409 `PROPERTY_HAS_LINKED_USERS` com a quantidade) passam para a TASK-ORG-005, e esta Task é concluída sem eles. A listagem, sem a contagem, continua nos critérios desta Task |

## Dependências

Bloqueada por:

- [TASK-DOC-038 — Atualizar e completar o contrato de Estrutura Organizacional para as features do MVP](../../../docs/09-tasks/documentacao/task-doc-038-completar-contrato-de-estrutura-para-as-features.md), que incorporou a TASK-DOC-022, obsoleta;
- [TASK-INFRA-003 — Compor o ambiente de desenvolvimento local](../../../docs/09-tasks/infraestrutura/task-infra-003-compor-o-ambiente-de-desenvolvimento-local.md).

Desbloqueia: [TASK-ORG-012](../../../docs/09-tasks/frontend/task-org-012-telas-de-propriedades.md).

## Critérios de aceite

- [x] Uma propriedade com dados válidos e CNPJ inédito é criada e devolvida no detalhe.
- [x] O cadastro com CNPJ existente retorna HTTP 409 com `PROPERTY_ALREADY_EXISTS`.
- [x] A listagem devolve as propriedades paginadas.
- [x] A edição altera os dados e é refletida no detalhe seguinte.
- [x] A inativação de propriedade já inativa retorna HTTP 409 com `PROPERTY_ALREADY_INACTIVE`.
- [x] Uma propriedade inativa não aparece nas opções de seleção e continua acessível no detalhe.
- [x] Cadastro, edição e inativação geram evento de auditoria.
- [x] Uma operação sem a permissão exigida retorna HTTP 403 com `FORBIDDEN`.

As evidências de cada critério estão na descrição do [SURA#46](https://github.com/SURA-Team/SURA/pull/46), já com merge na `dev`.

Dois critérios saíram desta Task e passaram para a [TASK-ORG-005](../../../docs/09-tasks/backend/task-org-005-consulta-de-vinculos-e-contagens.md), conforme a decisão D8: a listagem com a quantidade de colaboradores e a inativação com usuários de vínculo ativo dependem do Serviço de Usuários, que ainda não existe, e pelo limite 3 do [ADR-021](../../../docs/02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md) o resultado contra simulação não satisfaz sozinho o critério. O código dos dois comportamentos está implementado e testado contra o contrato de Usuários.

## Pendências

> **PENDENTE:** decisões da D7 sem fonte aprovada. O contrato mantém PENDENTE os campos obrigatórios de `PropertyUpdateInput` e o vocabulário de `region`; a avaliação de permissão condicional a `scope` não está definida para Estrutura Organizacional; o contrato não tem rota de opções de seleção de propriedade; e a FEAT-ORG-001 registra o conflito entre os Casos de uso e a Matriz de permissões sobre quem pode inativar. Os campos obrigatórios do cadastro e a situação na criação já estão decididos nas `RN-ORG-198` e `RN-ORG-199`, com o ajuste na [TASK-ORG-014](task-org-014-ajustar-cadastro-de-propriedades-as-decisoes-do-mvp.md).
> - **O que destrava:** decisões no contrato de Estrutura Organizacional, na FEAT-ORG-001 e na Matriz de permissões.
> - **O que muda quando destravar:** ajustes pontuais na validação de entrada, no cálculo de `region` ou na verificação de permissão, se a decisão divergir da D7.
