---
tipo: adr
status: aprovado
identificador: ADR-036
decisao: aceito
modulo: estrutura-organizacional
area: arquitetura
atualizado_em: 2026-12-01
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - modulo/estrutura-organizacional
  - area/arquitetura
---

# ADR-036 — Permissões dos responsáveis do setor na propriedade

| Campo | Valor |
| --- | --- |
| Status | Aceito |
| Data | 2026-11-17 |
| Decisores | Tech Lead (DOC-068, perguntas q8 e q9) e executor da [TASK-DOC-068](../../09-tasks/documentacao/task-doc-068-decidir-as-acoes-do-setor-na-propriedade.md) (escopo da permissão e saída do setor) |
| Decisão no Suricato | `DOC-068` na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes) |

## Contexto

A TASK-DOC-068 levou ao [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml) os responsáveis específicos do setor dentro de cada propriedade: `getPropertySector` e `getPropertySectorManagers` para consultar e `replacePropertySectorManagers` para substituir a lista, com o principal (`RN-ORG-38` e `RN-ORG-41` a `RN-ORG-54`).

A decisão DOC-068 do Suricato definiu quem pode trocar essa lista e quem pode estar nela: a troca exige uma permissão própria, `structures.propertySectorManagers.update` (q9), e só colaboradores do setor naquela propriedade podem ser escolhidos (q8). Criar permissão muda o catálogo de permissões do `org-api` e toca em permissões, o que é decisão de mão única pelo [ADR-032 — Quem decide e como se aprova](ADR-032-quem-decide-e-como-se-aprova.md). A DOC-068 não definiu os escopos que a permissão aceita nem o que acontece com o responsável que deixa o setor.

## Decisão

1. **A troca dos responsáveis do setor na propriedade exige `structures.propertySectorManagers.update`** (DOC-068, q9). A permissão autoriza só `replacePropertySectorManagers` e é separada de `structures.properties.update`, que edita a propriedade.
2. **A permissão aceita o escopo `property`** (executor da TASK-DOC-068, 2026-11-17). Concedida com esse escopo, vale só para a propriedade de quem a tem; concedida sem escopo, vale para todas. É o mesmo escopo de `structures.properties.read`, que limita a consulta do setor na propriedade.
3. **Só o colaborador do setor naquela propriedade pode ser responsável** (DOC-068, q8): o usuário `active` com vínculo oficial no setor e na propriedade. `structures.properties.manage` continua marcando só os candidatos a responsável da propriedade.
4. **Quem deixa o setor perde a responsabilidade** (executor da TASK-DOC-068, 2026-11-17). A transferência para fora do setor ou da propriedade encerra a responsabilidade, como a inativação (`RN-ORG-111`). A `RN-ORG-51` ganha nova versão: vale para o responsável da propriedade, mas não para o responsável do setor na propriedade.
5. **A consulta continua com `structures.properties.read`**, com o escopo `property`. `structures.sectors.read` não serve, porque não aceita escopo e liberaria o detalhe de qualquer propriedade.

## Consequências

- **Catálogo de permissões.** O `org-api` registra `structures.propertySectorManagers.update` com `allowedScopes: [property]`. Enquanto o `org-api` não avaliar escopo, a permissão só pode ser concedida sem escopo, como as demais `structures.*` (pendência sobre `allowedScopes` da [Matriz de Permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md)).
- **MVP.** O único perfil é o `admin`, que recebe todas as permissões sem escopo, inclusive esta ([ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md)).
- **Concessão separada.** Um perfil pode trocar os responsáveis dos setores sem poder editar a propriedade, e vice-versa.
- **Dependências do Serviço de Usuários.** A escolha na interface usa `listPropertyUserLinks` com o filtro por setor, e quem entra na lista é conferido em `lookupUsersByIds`, com o setor e a propriedade. A saída pela transferência ou pela inativação é aplicada pelas operações internas que a SPEC-013 cria para o responsável da propriedade (`applyUserPropertyManagerChange`), às quais a SPEC-009 acrescenta o efeito no setor, conforme a decisão D3 do [plano da SPEC-009](../../../specs/009-setor-na-propriedade/plan.md) (Tech Lead, 2026-12-01).

## Alternativas consideradas

- **Reaproveitar `structures.properties.update` na troca e `structures.properties.manage` na escolha.** Foi a proposta da TASK-DOC-068 de 2026-11-15. Não segue a DOC-068 (q8 e q9) e, como `structures.properties.update` não aceita escopo, quem a tivesse trocaria responsáveis em qualquer propriedade.
- **Permissão própria sem escopo.** Mais simples, mas repetiria esse limite para os perfis futuros.
- **Manter a responsabilidade de quem é transferido até a próxima troca.** Evitaria a nova versão da `RN-ORG-51`, mas deixaria responsáveis que não são colaboradores do setor, o que a q8 não admite.

## Referências

- Decisão DOC-068 do Suricato — Ações do setor dentro da propriedade, perguntas q7 a q10
- [TASK-DOC-068 — Decidir as ações do setor dentro da propriedade](../../09-tasks/documentacao/task-doc-068-decidir-as-acoes-do-setor-na-propriedade.md)
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml): `getPropertySector`, `getPropertySectorManagers` e `replacePropertySectorManagers`
- [Matriz de Permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md), seções 1, 2 e 3
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md): `RN-ORG-49` a `RN-ORG-51` e `RN-ORG-111`
- [ADR-007 — Modelo de autorização](ADR-007-modelo-de-autorizacao.md)
- [ADR-032 — Quem decide e como se aprova](ADR-032-quem-decide-e-como-se-aprova.md)
