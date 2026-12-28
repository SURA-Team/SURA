---
tipo: task
status: aprovado
identificador: TASK-ORG-005
execucao: concluida
modulo:
  - estrutura-organizacional
  - usuarios
area: backend
atualizado_em: 2026-10-21
aprovado_por: Guilherme Fischer
aprovado_em: 2026-10-21
tags:
  - tipo/task
  - status/aprovado
  - execucao/concluida
  - area/backend
  - modulo/estrutura-organizacional
  - modulo/usuarios
---

# TASK-ORG-005 — Consultar vínculos e contagens no Serviço de Usuários

## Objetivo

Fazer Estrutura Organizacional obter vínculos e contagens de colaboradores por consulta síncrona ao Serviço de Usuários, com cache de vida curta, e remover as rotas de mutação sobre usuários.

## Contexto

Módulo de Estrutura Organizacional, com dependência do módulo de Usuários. O [ADR-016](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md) mantém a mutação com o dono do dado e deixa a Estrutura apenas consultando.

Nada é replicado: fosse réplica, a [seção 6.1 do HLD geral](../../02-arquitetura/hld/hld-geral-sura.md#61-dados-relacionais) exigiria documentar origem e estratégia de atualização.

## Escopo

- Consultar vínculos e contagens na API de Usuários;
- cache de vida curta sobre o resultado;
- timeout, retentativa por leitura idempotente e circuit breaker;
- garantir que `/properties/{id}/linked-users` não exponha mutação;
- degradar a resposta quando o Serviço de Usuários estiver indisponível, sem falhar a listagem de propriedades;
- bloquear a retirada de setor do tipo de propriedade quando houver usuários ativos ou convites pendentes (`SECTOR_HAS_LINKED_USERS`), com as contagens por setor e por propriedade do Serviço de Usuários. (Vindo da [TASK-ORG-002](task-org-002-controle-otimista-e-vinculo-de-setores.md).) Transferido para a [TASK-USER-012](task-user-012-contar-vinculos-por-setor.md) em 2026-10-21.

## Fora do escopo

- Implementação de `POST /users/{id}/transfer` e `POST /users/{id}/inactivate`, que pertencem ao módulo de Usuários;
- revogação de sessões na inativação, tratada na [TASK-AUTH-016](task-auth-016-refresh-token-por-dispositivo.md);
- nota de agrupamento na matriz de permissões, tratada na [TASK-DOC-022](../documentacao/task-doc-022-atualizar-contrato-estrutura-organizacional.md).

## Regras e referências

- [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md);
- [ADR-001 — Persistência por microsserviço](../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md);
- [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md), seções 5.4 e 6.1;
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), operação `listPropertyLinkedUsers`.

## Dependências

Bloqueada por:

- [TASK-DOC-030 — Elaborar o contrato OpenAPI do Serviço de Usuários](../documentacao/task-doc-030-elaborar-contrato-openapi-de-usuarios.md), que define a operação consultada;
- [TASK-USER-003 — Expor a consulta de vínculos e contagens no Serviço de Usuários](task-user-003-consulta-de-vinculos-e-contagens.md), que implementa essa operação;
- [TASK-INFRA-003 — Compor o ambiente de desenvolvimento local](../infraestrutura/task-infra-003-compor-o-ambiente-de-desenvolvimento-local.md), para o mock do Serviço de Usuários na máquina local.

## Requisitos técnicos

- O cache tem vida curta o bastante para que a contagem exibida não confunda o usuário;
- Estrutura Organizacional não grava nem deriva dado de usuário em seu banco;
- a indisponibilidade do Serviço de Usuários degrada a contagem, e não interrompe a consulta da propriedade.

## Estado da entrega

O código entrou pelo [SURA#57](https://github.com/SURA-Team/SURA/pull/57), mesclado em 2026-10-16 na branch da TASK-ORG-011, e não na `dev`: a base do PR não foi trocada depois do merge do [SURA#56](https://github.com/SURA-Team/SURA/pull/56). O [SURA#83](https://github.com/SURA-Team/SURA/pull/83) leva esse código para a `dev`, sem código novo, junto com o da TASK-ORG-003 ([SURA#61](https://github.com/SURA-Team/SURA/pull/61)), que estava empilhado sobre ele.

Os critérios que dependem do Serviço de Usuários foram verificados em 2026-10-21 contra o Serviço de Usuários real, sem simulação, como exigem a seção 5.4 do [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md) e o limite 3 do [ADR-021](../../02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md). A verificação usou o código do SURA#83 sobre a `dev`, com a Auth API real e PostgreSQL 16. As evidências de cada critério estão na descrição do pull request desta conclusão.

## Critérios de aceite

- [x] A contagem de colaboradores de uma propriedade vem da API de Usuários, e não de tabela local.
- [x] Uma segunda consulta dentro da validade do cache não gera nova chamada ao Serviço de Usuários.
- [x] Com o Serviço de Usuários indisponível, a consulta da propriedade responde com sucesso e sem a contagem.
- [x] A chamada possui timeout configurado e abre o circuito após falhas sucessivas.
- [x] Nenhuma rota de Estrutura Organizacional altera lotação ou situação de usuário.
- [x] Uma tentativa de mutação sob `/properties/{id}/linked-users` retorna HTTP 405 ou HTTP 404.
- [x] O banco de Estrutura Organizacional não contém tabela de usuários nem cópia de seus vínculos.
- [x] A listagem de propriedades devolve a quantidade de colaboradores de cada propriedade quando o Serviço de Usuários responde. (Vindo da TASK-ORG-008.)
- [x] A inativação de propriedade com usuários de vínculo ativo retorna HTTP 409 com `PROPERTY_HAS_LINKED_USERS` e a quantidade de usuários. (Vindo da TASK-ORG-008.)

Os dois critérios vindos da [TASK-ORG-008](task-org-008-implementar-cadastro-e-manutencao-de-propriedades.md) (decisão D8) têm código no `org-api` desde o [SURA#46](https://github.com/SURA-Team/SURA/pull/46) e foram marcados aqui depois da verificação contra o Serviço de Usuários real.

Um critério saiu desta Task em 2026-10-21, por decisão de Guilherme Fischer:

- a substituição dos setores de um tipo de propriedade que retira um setor com usuários ativos ou convites pendentes retornar HTTP 409 com `SECTOR_HAS_LINKED_USERS` passou para a [TASK-USER-012](task-user-012-contar-vinculos-por-setor.md). O critério veio da [TASK-ORG-002](task-org-002-controle-otimista-e-vinculo-de-setores.md) (decisão P4 de 2026-10-15) e depende de uma contagem por setor que o contrato de Usuários não tem. A [TASK-USER-003](task-user-003-consulta-de-vinculos-e-contagens.md), apontada antes como entrega dessa contagem, foi concluída só com a contagem por propriedade. A [TASK-DOC-046](../documentacao/task-doc-046-declarar-contagem-de-vinculos-por-setor.md) declara a operação no contrato, e a TASK-USER-012 a implementa e liga o bloqueio no `org-api`, onde o formato do 409 já existe.

## Pendências

**Contrato de Usuários (resolvida).** A operação consultada foi definida na [TASK-DOC-030](../documentacao/task-doc-030-elaborar-contrato-openapi-de-usuarios.md) e implementada na [TASK-USER-003](task-user-003-consulta-de-vinculos-e-contagens.md), as duas concluídas.

**Validade do cache (decisão do responsável pela Task).** A validade do cache de vínculos e contagens é de 60 segundos, decisão de Guilherme Fischer em 2026-10-15. O código usa esse valor como padrão de `USERS_API_LINK_COUNT_CACHE_TTL_SECONDS`, configurável.

**Contagem por setor (transferida).** A contagem de usuários e convites por setor, que o bloqueio de `SECTOR_HAS_LINKED_USERS` exige, saiu desta Task com o critério correspondente. Ela é tratada na [TASK-DOC-046](../documentacao/task-doc-046-declarar-contagem-de-vinculos-por-setor.md) e na [TASK-USER-012](task-user-012-contar-vinculos-por-setor.md).

> **PENDENTE:** `GET /properties/{id}/linked-users` (`listPropertyLinkedUsers`) não foi implementada. O contrato de Estrutura Organizacional traz `cpf` e `email` no colaborador, liberados por `users.personalData.read`, e o de Usuários (`listPropertyUserLinks`) devolve só `email`, liberado por `people.collaborators.personal-data.read`. Implementar seria escolher uma das versões.
> - **O que destrava:** decisão de Eduardo Kipper para alinhar os dois contratos.
> - **O que muda quando destravar:** a rota passa a existir, com a permissão de dado pessoal decidida e testes de contrato.
