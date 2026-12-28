---
tipo: task
status: aprovado
identificador: TASK-DOC-047
execucao: concluida
modulo: estrutura-organizacional
area: documentacao
atualizado_em: 2026-10-23
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-23
tags:
  - tipo/task
  - status/aprovado
  - execucao/concluida
  - area/documentacao
  - modulo/estrutura-organizacional
---

# TASK-DOC-047 — Registrar no contrato a reativação de setor e de propriedade

## Objetivo

Acrescentar ao [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml) as operações de reativação de setor e de propriedade, que as regras de negócio preveem e o contrato não tem, para que o backend e o aplicativo possam implementá-las.

## Contexto

Categoria: documentação. Módulo: Estrutura Organizacional.

No teste manual de 2026-10-22, a equipe não conseguiu reativar um setor nem um cargo inativados. A situação no acervo e no código, conferida em 2026-10-23:

| Entidade | Regra | Contrato | `org-api` (`dev`) | Aplicativo (`dev`) |
| --- | --- | --- | --- | --- |
| Cargo | `RN-ORG-83` e `RN-ORG-87` | `activateJobTitle` (`POST /job-titles/{id}/activate`) | Implementada (`job_title_service.activate`) | Sem a ação |
| Setor | `RN-ORG-70` e `RN-ORG-71` | Sem operação | Sem rota | Sem a ação |
| Propriedade | `RN-ORG-10` e `RN-ORG-27` a `RN-ORG-30` | Sem operação. A edição recusa entrar e sair de `inactive` (`RN-ORG-199`, decisão de Eduardo Kipper de 2026-10-19) | Sem rota; a edição recusa a mudança de `inactive` | Sem a ação |

A [Especificação de UX/UI — Estrutura Organizacional](../../05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md) registra a lacuna da propriedade: "**PENDENTE:** a reativação da propriedade (`RN-ORG-10`) não existe no contrato". As [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md) e a [Matriz de permissões](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md) estão `em-revisao`: as regras citadas aqui ainda não foram validadas. A Matriz agrupa "Ativar/Inativar" de propriedade, setor e cargo numa mesma linha.

## Repositório e branch

- **Repositório:** [`SURA-Team/docs-sura`](https://github.com/SURA-Team/docs-sura)
- **Branch de trabalho:** `docs/task-doc-047-reativacao-de-setor-e-propriedade`
- **Branch base:** `main`
- **Responsável:** PENDENTE

## Escopo

- Acrescentar `activateSector` (`POST /sectors/{id}/activate`) e `activateProperty` (`POST /properties/{id}/activate`) no modelo de `activateJobTitle` e das inativações correspondentes: permissão, controle otimista, respostas 200, 400, 401, 403, 404, 409 e 503, regras ligadas em `x-sura-regras` e exemplos coerentes com o schema. `activateSector` não tem corpo; `activateProperty` recebe no corpo o responsável (`managerId`), obrigatório, e responde HTTP 400 `VALIDATION_ERROR` sem ele (`RN-ORG-31` e ADR-011), por decisão de Eduardo Kipper de 2026-10-22;
- registrar em `inactivateProperty` que a inativação encerra o responsável da propriedade (`RN-ORG-21`), que passa a sair sem `managerId`, com o histórico do encerramento preservado na auditoria (`RN-ORG-23`), por decisão de Eduardo Kipper de 2026-10-23;
- registrar em `createProperty`, `updateProperty` e `activateProperty` que o `managerId` é conferido em `listPropertyManagerCandidates` do contrato de Usuários, com HTTP 400 `VALIDATION_ERROR` em `managerId` para quem não é candidato e HTTP 503 `SERVICE_UNAVAILABLE`, sem gravar, quando o Serviço de Usuários não responde, por decisão de Eduardo Kipper de 2026-10-23 (implementação na TASK-ORG-023);
- registrar que a propriedade reativada volta à situação `active` (`RN-ORG-10`) e que a reativação não restaura vínculos, responsáveis nem convites (`RN-ORG-27` a `RN-ORG-30` e `RN-ORG-71`);
- atualizar `x-sura-status` de `activateJobTitle` para a situação real, já implementada no `org-api`;
- remover a pendência da reativação da propriedade da seção 5.4 da Especificação de UX/UI de Estrutura Organizacional, apontando para a nova operação.

## Fora do escopo

- O comportamento das telas, na [TASK-UX-018](../ux-ui/task-ux-018-especificar-reativacao-e-preenchimento-por-cep-em-estrutura.md);
- a implementação, na [TASK-ORG-023](../backend/task-org-023-reativar-setor-e-propriedade.md) e na [TASK-ORG-024](../frontend/task-org-024-reativar-cargo-setor-e-propriedade-no-aplicativo.md);
- a validação das Regras de negócio e da Matriz de permissões.

## Regras e referências

- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), operações `activateJobTitle`, `inactivateSector` e `inactivateProperty`;
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão), `RN-ORG-10`, `RN-ORG-27` a `RN-ORG-30`, `RN-ORG-70`, `RN-ORG-71`, `RN-ORG-83`, `RN-ORG-87` e `RN-ORG-199`;
- [Matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md) (status: em revisão);
- [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md), quanto ao `If-Match`;
- [Especificação de UX/UI — Estrutura Organizacional](../../05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), seção 5.4.

## Critérios de aceite

- [x] O contrato tem `activateSector` e `activateProperty`, com permissão, `If-Match`, respostas e regras declaradas, e o arquivo passa na validação OpenAPI usada no repositório.
- [x] A descrição das duas operações diz que a reativação não restaura vínculos, responsáveis nem convites, com as regras citadas por identificador.
- [x] `activateProperty` declara que a propriedade volta à situação `active`.
- [x] `activateJobTitle` tem `x-sura-status` igual à situação no `org-api`.
- [x] A seção 5.4 da Especificação de UX/UI de Estrutura Organizacional não traz mais a pendência da reativação da propriedade.
- [x] Cada escolha da lista de pendências abaixo está registrada no contrato com o nome de quem decidiu e a data, ou continua como `x-sura-pendencias`.

## Pendências

> **PENDENTE:** confirmar a permissão das reativações. Proposta, no modelo de `activateJobTitle` e das inativações: `structures.sectors.update` para o setor e `structures.properties.update` para a propriedade. A Matriz de permissões marca "Ativar/Inativar" só para o Administrador, distinção que a mesma permissão da edição não expressa.

> **PENDENTE:** confirmar se reativar um setor ou uma propriedade já ativos retorna HTTP 409 com `SECTOR_ALREADY_ACTIVE` e `PROPERTY_ALREADY_ACTIVE`, como o desenho provisório de `activateJobTitle`, ou se as operações são idempotentes.

> **PENDENTE:** confirmar se `activateSector` e `activateProperty` exigem `If-Match`, como as inativações correspondentes. `activateJobTitle` não exige, porque o cargo não tem controle otimista (TASK-DOC-042).

> **PENDENTE:** definir se a propriedade reativada pode voltar a `implementation` ("Em implantação") em vez de `active`. A `RN-ORG-10` fala só em "Ativa".
