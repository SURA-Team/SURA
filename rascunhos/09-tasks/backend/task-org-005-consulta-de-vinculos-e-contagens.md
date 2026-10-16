---
tipo: task
status: rascunho
identificador: TASK-ORG-005
modulo:
  - estrutura-organizacional
  - usuarios
area: backend
atualizado_em: 2026-10-15
aprovado_por: Guilherme Fischer
aprovado_em: 2026-10-15
tags:
  - tipo/task
  - status/rascunho
  - area/backend
  - modulo/estrutura-organizacional
  - modulo/usuarios
---

# TASK-ORG-005 — Consultar vínculos e contagens no Serviço de Usuários

## Objetivo

Fazer Estrutura Organizacional obter vínculos e contagens de colaboradores por consulta síncrona ao Serviço de Usuários, com cache de vida curta, e remover as rotas de mutação sobre usuários.

## Contexto

Módulo de Estrutura Organizacional, com dependência do módulo de Usuários. O [ADR-016](../../../docs/02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md) mantém a mutação com o dono do dado e deixa a Estrutura apenas consultando.

Nada é replicado: fosse réplica, a [seção 6.1 do HLD geral](../../../docs/02-arquitetura/hld/hld-geral-sura.md#61-dados-relacionais) exigiria documentar origem e estratégia de atualização.

## Escopo

- Consultar vínculos e contagens na API de Usuários;
- cache de vida curta sobre o resultado;
- timeout, retentativa por leitura idempotente e circuit breaker;
- garantir que `/properties/{id}/linked-users` não exponha mutação;
- degradar a resposta quando o Serviço de Usuários estiver indisponível, sem falhar a listagem de propriedades;
- bloquear a retirada de setor do tipo de propriedade quando houver usuários ativos ou convites pendentes (`SECTOR_HAS_LINKED_USERS`), com as contagens por setor e por propriedade do Serviço de Usuários. (Vindo da [TASK-ORG-002](task-org-002-controle-otimista-e-vinculo-de-setores.md).)

## Fora do escopo

- Implementação de `POST /users/{id}/transfer` e `POST /users/{id}/inactivate`, que pertencem ao módulo de Usuários;
- revogação de sessões na inativação, tratada na [TASK-AUTH-016](../../../docs/09-tasks/backend/task-auth-016-refresh-token-por-dispositivo.md);
- nota de agrupamento na matriz de permissões, tratada na [TASK-DOC-022](../../../docs/09-tasks/documentacao/task-doc-022-atualizar-contrato-estrutura-organizacional.md).

## Regras e referências

- [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../../docs/02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md);
- [ADR-001 — Persistência por microsserviço](../../../docs/02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md);
- [HLD geral do SURA](../../../docs/02-arquitetura/hld/hld-geral-sura.md), seções 5.4 e 6.1;
- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), operação `listPropertyLinkedUsers`.

## Dependências

Bloqueada por:

- [TASK-DOC-030 — Elaborar o contrato OpenAPI do Serviço de Usuários](../../../docs/09-tasks/documentacao/task-doc-030-elaborar-contrato-openapi-de-usuarios.md), que define a operação consultada;
- [TASK-USER-003 — Expor a consulta de vínculos e contagens no Serviço de Usuários](../../../docs/09-tasks/backend/task-user-003-consulta-de-vinculos-e-contagens.md), que implementa essa operação;
- [TASK-INFRA-003 — Compor o ambiente de desenvolvimento local](../../../docs/09-tasks/infraestrutura/task-infra-003-compor-o-ambiente-de-desenvolvimento-local.md), para o mock do Serviço de Usuários na máquina local.

## Requisitos técnicos

- O cache tem vida curta o bastante para que a contagem exibida não confunda o usuário;
- Estrutura Organizacional não grava nem deriva dado de usuário em seu banco;
- a indisponibilidade do Serviço de Usuários degrada a contagem, e não interrompe a consulta da propriedade.

## Critérios de aceite

- [ ] A contagem de colaboradores de uma propriedade vem da API de Usuários, e não de tabela local.
- [ ] Uma segunda consulta dentro da validade do cache não gera nova chamada ao Serviço de Usuários.
- [ ] Com o Serviço de Usuários indisponível, a consulta da propriedade responde com sucesso e sem a contagem.
- [ ] A chamada possui timeout configurado e abre o circuito após falhas sucessivas.
- [ ] Nenhuma rota de Estrutura Organizacional altera lotação ou situação de usuário.
- [ ] Uma tentativa de mutação sob `/properties/{id}/linked-users` retorna HTTP 405 ou HTTP 404.
- [ ] O banco de Estrutura Organizacional não contém tabela de usuários nem cópia de seus vínculos.
- [ ] A listagem de propriedades devolve a quantidade de colaboradores de cada propriedade quando o Serviço de Usuários responde. (Vindo da TASK-ORG-008.)
- [ ] A inativação de propriedade com usuários de vínculo ativo retorna HTTP 409 com `PROPERTY_HAS_LINKED_USERS` e a quantidade de usuários. (Vindo da TASK-ORG-008.)
- [ ] A substituição dos setores de um tipo de propriedade que retira um setor com usuários ativos ou convites pendentes em alguma propriedade do tipo retorna HTTP 409 com `SECTOR_HAS_LINKED_USERS` e os detalhes do contrato, e nenhum vínculo é alterado. (Vindo da TASK-ORG-002, decisão P4 de 2026-10-15.)

O último critério acima, de setor, veio da [TASK-ORG-002](task-org-002-controle-otimista-e-vinculo-de-setores.md), e o código do formato do 409 já existe no `org-api`; o bloqueio por usuários só funciona quando houver a contagem por setor no Serviço de Usuários. Os dois critérios anteriores vieram da [TASK-ORG-008](task-org-008-implementar-cadastro-e-manutencao-de-propriedades.md) (decisão D8): o código já existe no `org-api` desde o [SURA#46](https://github.com/SURA-Team/SURA/pull/46), e a verificação contra o Serviço de Usuários real, sem simulação (limite 3 do [ADR-021](../../../docs/02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md)), é o que permite marcá-los aqui.

## Pendências

> **PENDENTE:** o módulo de Usuários não possui contrato OpenAPI em `docs/`. Esta task depende da existência desse contrato para definir a operação consultada. A dependência é de outro módulo e não se resolve dentro desta entrega: o contrato é tratado na [TASK-DOC-030](../../../docs/09-tasks/documentacao/task-doc-030-elaborar-contrato-openapi-de-usuarios.md), e a implementação, na [TASK-USER-003](../../../docs/09-tasks/backend/task-user-003-consulta-de-vinculos-e-contagens.md).

> **PENDENTE:** definir a validade do cache de vínculos e contagens. O ADR-016 exige vida curta, mas não fixa um valor verificável; a implementação não deve escolher esse prazo silenciosamente.

> **PENDENTE:** o contrato de Usuários ainda não traz a contagem de usuários e convites por setor, que o bloqueio de `SECTOR_HAS_LINKED_USERS` exige.
> - **O que destrava:** decisão de Eduardo Kipper no contrato de Usuários e a entrega na [TASK-USER-003](task-user-003-consulta-de-vinculos-e-contagens.md).
