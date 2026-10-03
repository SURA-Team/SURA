---
tipo: task
status: aprovado
identificador: TASK-ORG-008
execucao:
modulo: estrutura-organizacional
area: backend
atualizado_em: 2026-10-03
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-03
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/estrutura-organizacional
---

# TASK-ORG-008 — Implementar o cadastro e a manutenção de propriedades

## Objetivo

Implementar no serviço de Estrutura Organizacional o cadastro, o detalhe, a edição, a listagem e a inativação de propriedades, conforme a FEAT-ORG-001.

## Contexto

Categoria: backend. Módulo: Estrutura Organizacional.

A [FEAT-ORG-001 — Cadastro e manutenção de propriedades](../../03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md) faz parte do recorte do MVP. As Tasks existentes cobrem partes isoladas: a [TASK-ORG-001](task-org-001-foto-da-propriedade-por-filed.md) cobre a foto, a [TASK-ORG-002](task-org-002-controle-otimista-e-vinculo-de-setores.md) cobre o controle de concorrência e o vínculo de setores, e a [TASK-ORG-005](task-org-005-consulta-de-vinculos-e-contagens.md) cobre a contagem de colaboradores. Esta Task implementa as operações de propriedade em si, sobre as quais essas partes se apoiam.

No ambiente local, as dependências de outros serviços usam o mock de dependência do [ADR-021](../../02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md).

## Repositório e branch

- **Repositório:** PENDENTE
- **Branch de trabalho:** `feature/task-org-008-cadastro-e-manutencao-de-propriedades`
- **Branch base:** PENDENTE

## O que deve ser feito (escopo)

- Implementar as operações `createProperty`, `getProperty`, `updateProperty`, `listProperties` e `inactivateProperty` do [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml);
- validar a unicidade do CNPJ no cadastro e na edição;
- bloquear a inativação de propriedade já inativa ou com usuários de vínculo ativo, consultando o Serviço de Usuários, conforme o [ADR-016](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md);
- ocultar a propriedade inativa das opções de seleção para novos vínculos, mantendo-a consultável;
- emitir evento de auditoria em cadastro, edição e inativação, na categoria "Alterações de cadastro" do [ADR-008](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md);
- verificar a permissão de cada operação por meio da Auth API, conforme o [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md).

## O que não deve ser feito (fora do escopo)

- Foto, controle de concorrência, vínculo de setores e contagem de colaboradores, tratados nas TASK-ORG-001, TASK-ORG-002 e TASK-ORG-005;
- situação "Temporariamente suspensa", código interno, vários responsáveis e reativação, que dependem de decisão registrada na FEAT-ORG-001;
- busca e filtros, tratados na [TASK-ORG-011](task-org-011-implementar-busca-na-estrutura-organizacional.md);
- histórico exibido em tela, cujo recorte é `posterior`.

## Regras e referências

- [FEAT-ORG-001 — Cadastro e manutenção de propriedades](../../03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md);
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md), `RB-GCA-079`, `RB-GCA-085`, `RB-GCA-085-K` a `RB-GCA-085-M` e `RB-GCA-113-B` (status: em revisão);
- [ADR-001 — Persistência por microsserviço](../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md);
- ADR-007, ADR-008, ADR-016 e ADR-021.

## Requisitos técnicos

- Os dados de propriedade vivem só no banco de Estrutura Organizacional;
- a consulta ao Serviço de Usuários segue a seção 5.4 do [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md#54-comunicação-entre-serviços): timeout, retentativa só em leitura e circuit breaker;
- não há exclusão de propriedade em produção, conforme `RB-GCA-079`;
- as respostas de erro seguem o catálogo do [ADR-019](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md).

## Dependências

Bloqueada por:

- [TASK-DOC-022 — Atualizar o contrato OpenAPI de Estrutura Organizacional](../documentacao/task-doc-022-atualizar-contrato-estrutura-organizacional.md);
- [TASK-INFRA-003 — Compor o ambiente de desenvolvimento local](../infraestrutura/task-infra-003-compor-o-ambiente-de-desenvolvimento-local.md).

Desbloqueia: [TASK-ORG-012](../frontend/task-org-012-telas-de-propriedades.md).

## Critérios de aceite

- [ ] Uma propriedade com dados válidos e CNPJ inédito é criada e devolvida no detalhe.
- [ ] O cadastro com CNPJ existente retorna HTTP 409 com `PROPERTY_ALREADY_EXISTS`.
- [ ] A listagem devolve as propriedades paginadas, com a quantidade de colaboradores quando o Serviço de Usuários responde.
- [ ] A edição altera os dados e é refletida no detalhe seguinte.
- [ ] A inativação de propriedade com usuários de vínculo ativo retorna HTTP 409 com `PROPERTY_HAS_LINKED_USERS` e a quantidade de usuários.
- [ ] A inativação de propriedade já inativa retorna HTTP 409 com `PROPERTY_ALREADY_INACTIVE`.
- [ ] Uma propriedade inativa não aparece nas opções de seleção e continua acessível no detalhe.
- [ ] Cadastro, edição e inativação geram evento de auditoria.
- [ ] Uma operação sem a permissão exigida retorna HTTP 403 com `FORBIDDEN`.

## Pendências

> **PENDENTE:** definir o repositório e a branch base. O serviço de Estrutura Organizacional ainda não existe no repositório de backend.

> **PENDENTE:** definir os campos obrigatórios do cadastro, conforme a seção 23.2 das Regras de negócio de Estrutura Organizacional e o `PropertyInput` do contrato.

> **PENDENTE:** decidir se pré-cadastros em andamento bloqueiam a inativação nesta entrega, como exige `RB-GCA-085-C`. O pré-cadastro tem recorte `posterior`.
