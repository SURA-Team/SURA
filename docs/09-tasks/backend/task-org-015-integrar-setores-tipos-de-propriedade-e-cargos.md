---
tipo: task
status: aprovado
identificador: TASK-ORG-015
execucao:
modulo: estrutura-organizacional
area: backend
atualizado_em: 2026-10-16
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-16
tags:
  - tipo/task
  - status/aprovado
  - modulo/estrutura-organizacional
  - area/backend
---

# TASK-ORG-015 — Integrar setores, tipos de propriedade e cargos no serviço de Estrutura Organizacional

## Objetivo

Ligar entre si as partes de Estrutura Organizacional entregues em separado pela TASK-ORG-002, pela TASK-ORG-004 e pela TASK-ORG-009, trocando os catálogos vazios e os inspetores provisórios por consultas aos dados reais do próprio serviço, para que o vínculo de setores por tipo, a presença do setor e os bloqueios de inativação e exclusão funcionem de ponta a ponta.

## Contexto

Categoria: backend. Módulo: Estrutura Organizacional.

As três Tasks foram desenvolvidas em paralelo, cada uma com substitutos provisórios para a parte que ainda não existia. Na revisão dos pull requests delas, em 2026-10-14, ficaram de fora da `dev`:

| Ponto | Situação depois do merge das três Tasks |
| --- | --- |
| Setores aceitos em `replacePropertyTypeSectors` | O catálogo de setores é vazio e recusa todo `sectorId` com HTTP 400 |
| `property_type_sectors.sector_id` | Sem chave estrangeira para `sectors`, porque a tabela de setores ainda não existia |
| `presence` e `propertiesCount` do setor | Sempre vazios, sem leitura de `property_type_sectors` |
| Inativação de setor vinculado a tipo de propriedade | Não é bloqueada, porque o inspetor de vínculos nunca encontra vínculo |
| Inativação de setor | Chama a inativação dos cargos do setor, regra descontinuada |
| Exclusão de cargo em uso | Não é bloqueada, porque o inspetor de uso de cargos responde sempre "sem uso" |
| Cargos aceitos em `jobTitleIds` no cadastro de setor | O catálogo de cargos usado pelo cadastro de setor é vazio |

Quatro critérios vêm das Tasks de origem, que não puderam cumpri-los sem o cadastro real de setores e de cargos: da TASK-ORG-002, o `sectorId` repetido aceito como conjunto e a recusa de `presence` na entrada; da TASK-ORG-004, `/sectors/form-options` sem cargos e o cadastro de setor com `jobTitleIds`. A decisão é do responsável por elas, Guilherme Fischer, em 2026-10-15 (decisão P2 dos rascunhos de conclusão das duas Tasks).

Por decisão de Eduardo Kipper de 2026-10-09, registrada na [TASK-DOC-043](../documentacao/task-doc-043-documentar-o-menu-de-vinculos.md), o cadastro de setor deixa de aceitar cargos: a lista de cargos do setor é mantida só por `PUT /sectors/{id}/job-titles`, em Vínculos → Setores. Por isso, o critério do cadastro de setor com `jobTitleIds`, levado da TASK-ORG-004, passa a ser a recusa do campo.

Esta Task trata somente o que depende de dados do próprio serviço de Estrutura Organizacional. O que depende do Serviço de Usuários fica com a TASK-ORG-005.

## Repositório e branch

- **Repositório:** `SURA-Team/SURA`
- **Branch de trabalho:** `feature/task-org-015-integrar-setores-tipos-e-cargos`
- **Branch base:** `dev`

## O que deve ser feito (escopo)

- Substituir o catálogo vazio de setores usado por `getPropertyTypeSectors` e `replacePropertyTypeSectors` por uma consulta aos setores cadastrados, aceitando somente setores ativos;
- criar a chave estrangeira de `property_type_sectors.sector_id` para `sectors.id`;
- calcular `presence` e `propertiesCount` do setor a partir de `property_type_sectors`, sem gravá-los em coluna própria, conforme o [ADR-017](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md);
- bloquear a inativação do setor vinculado a algum tipo de propriedade com HTTP 409 `SECTOR_HAS_LINKED_USERS`, informando os tipos em `details`, conforme `RN-ORG-61` e `inactivateSector`;
- retirar da inativação do setor a inativação dos cargos do setor, porque a `RN-ORG-94` foi descontinuada: a inativação do setor não altera os cargos do catálogo nem a lista de cargos do setor;
- recusar com HTTP 409 `JOB_TITLE_IN_USE` a exclusão de cargo que consta da lista de cargos de algum setor, conforme `RN-ORG-96` e `deleteJobTitle`;
- retirar do cadastro de setor o catálogo vazio de cargos e o campo `jobTitleIds`: `createSector` recusa `jobTitleIds` com HTTP 400 `VALIDATION_ERROR`, como qualquer campo desconhecido, e o setor nasce sem cargos;
- confirmar, com o cadastro real de setores e de cargos, os comportamentos levados da TASK-ORG-002 e da TASK-ORG-004: `sectorId` repetido tratado como conjunto, `presence` recusada na entrada e `getSectorFormOptions` sem cargos ([ADR-020](../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md)).

## O que não deve ser feito (fora do escopo)

- Contagens e vínculos de usuários, convites pendentes e responsabilidades, inclusive os bloqueios que dependem deles, tratados na [TASK-ORG-005](task-org-005-consulta-de-vinculos-e-contagens.md);
- a lista de cargos do setor (`getSectorJobTitles` e `replaceSectorJobTitles`), tratada na [TASK-ORG-010](task-org-010-implementar-vinculo-de-cargos-ao-setor.md);
- o filtro `sectorType` do catálogo de cargos, pendente de decisão no contrato.

## Regras e referências

- Regras de negócio `RN-ORG-61`, `RN-ORG-94` (descontinuada), `RN-ORG-96` e `RN-ORG-201`, nas [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão);
- [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md);
- [ADR-020 — Catálogo de cargos em rota própria](../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md);
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), operações `getPropertyTypeSectors`, `replacePropertyTypeSectors`, `getSector`, `listSectors`, `createSector`, `updateSector`, `getSectorFormOptions`, `inactivateSector` e `deleteJobTitle`;
- [TASK-ORG-002 — Controle otimista e vínculo atômico de setores](task-org-002-controle-otimista-e-vinculo-de-setores.md);
- [TASK-ORG-004 — Catálogo de cargos em rota própria com ciclo completo](task-org-004-catalogo-de-cargos-em-rota-propria.md);
- [TASK-ORG-009 — Implementar o cadastro e a manutenção de setores](task-org-009-implementar-cadastro-e-manutencao-de-setores.md).

## Requisitos técnicos

- `presence` e `propertiesCount` não são persistidos de forma independente: são sempre derivados de `property_type_sectors` (ADR-017);
- a migration da chave estrangeira parte da head vigente do Alembic na `dev`, sem criar uma segunda head;
- a checagem de vínculo com tipo de propriedade na inativação do setor e a gravação da inativação rodam na mesma transação;
- as respostas de erro seguem o catálogo do [ADR-019](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md).

## Dependências

Bloqueada por:

- [TASK-ORG-002](task-org-002-controle-otimista-e-vinculo-de-setores.md), [TASK-ORG-004](task-org-004-catalogo-de-cargos-em-rota-propria.md) e [TASK-ORG-009](task-org-009-implementar-cadastro-e-manutencao-de-setores.md), com os pull requests na `dev`;
- [TASK-ORG-010](task-org-010-implementar-vinculo-de-cargos-ao-setor.md), somente para o critério de exclusão de cargo em uso.

Desbloqueia: [TASK-ORG-013](../frontend/task-org-013-telas-de-setores-e-cargos.md), na exibição da presença e da contagem de propriedades do setor.

## Critérios de aceite

- [ ] `replacePropertyTypeSectors` aceita um setor ativo cadastrado e recusa com HTTP 400 um `sectorId` inexistente ou de setor inativo.
- [ ] O banco recusa um registro de `property_type_sectors` com `sector_id` que não existe em `sectors`.
- [ ] Depois de vincular um setor a um tipo de propriedade, `getSector` devolve o tipo em `presence` e a contagem correspondente em `propertiesCount`; depois de retirar o último vínculo, `presence` volta vazia.
- [ ] A tabela `sectors` não tem coluna de presença.
- [ ] A inativação de setor vinculado a algum tipo de propriedade retorna HTTP 409 com `SECTOR_HAS_LINKED_USERS` e os tipos em `details`, e o setor continua ativo.
- [ ] A inativação de setor sem vínculos mantém a situação dos cargos que constam da lista do setor e mantém a lista.
- [ ] A exclusão de cargo que consta da lista de cargos de algum setor retorna HTTP 409 com `JOB_TITLE_IN_USE`, e o cargo continua no catálogo.
- [ ] Uma lista com `sectorId` repetido em `replacePropertyTypeSectors` é aceita, e o vínculo resultante contém o setor uma única vez.
- [ ] Enviar `presence` na entrada do cadastro ou da edição de setor retorna HTTP 400.
- [ ] `/sectors/form-options` não devolve cargos.
- [ ] O cadastro de setor recusa `jobTitleIds` e `roleIds` com HTTP 400 `VALIDATION_ERROR`, e o setor criado não tem cargos.
- [ ] `alembic upgrade head` roda sem erro de múltiplas heads.

## Pendências

> **PENDENTE:** o contrato marca `collaboratorsCount` como obrigatório no schema `Sector`, mas a contagem depende do Serviço de Usuários (TASK-ORG-005). Decidir se o campo fica `null`, se é omitido até lá ou se ganha `x-sura-pendencia` no contrato. A decisão é do responsável pelo contrato.

> **PENDENTE:** a descontinuação da `RN-ORG-94` está na [TASK-DOC-042](../documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md), ainda em pull request. Esta Task só deve ser aprovada depois do merge dele.
