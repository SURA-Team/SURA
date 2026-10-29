---
tipo: task
status: rascunho
identificador: TASK-DOC-059
execucao: concluida
modulo: estrutura-organizacional
area: documentacao
atualizado_em: 2026-10-29
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - area/documentacao
  - modulo/estrutura-organizacional
  - execucao/concluida
---

# TASK-DOC-059 — Definir a situação inicial e as transições da propriedade

## Objetivo

Levar ao PO a decisão sobre a situação inicial da propriedade, a transição de "Em implantação" para "Ativa" e a editabilidade do Status na edição, e registrá-la nas regras, na Feature Spec, na especificação e no contrato.

## Contexto

Categoria: documentação. Módulo: Estrutura Organizacional. Origem: levantamento de impactos da revisão de telas de 2026-10-28.

- O frame PROP 02.1 da REVIEW TELAS diz que a propriedade "entra como Ativa", e o PROP 02.10 oferece "Ativa" e "Em implantação" (`RN-ORG-199`). A [TASK-ORG-030](../../../docs/09-tasks/frontend/task-org-030-atualizar-o-cadastro-de-propriedade.md) registra o ponto como `PENDENTE`.
- O PROP 04.1 mostra o Status editável, enquanto o PROP 04.5 diz que ele "muda apenas por Inativar ou Reativar".
- A transição de "Em implantação" para "Ativa" (`RN-ORG-08`) não tem caminho na interface nem operação própria no contrato.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-059-situacao-da-propriedade`
- **Branch base:** `main`
- **Responsável:** PENDENTE

## Escopo

- Levar ao PO as perguntas da seção Pendências e registrar as respostas, com quem decidiu e a data;
- registrar a decisão na `RN-ORG-08` e na `RN-ORG-199`, nas [Regras de Negócio — Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão);
- registrar a decisão na [FEAT-ORG-001 — Cadastro e manutenção de propriedades](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md) e na [Especificação de UX/UI — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md);
- registrar no [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) a operação e a permissão da transição de "Em implantação" para "Ativa" e o comportamento de `updateProperty` quanto ao `status`;
- propor as novas versões dos documentos `aprovado` em `rascunhos/`, no caminho espelhado; editar as regras de negócio no lugar.

## Fora do escopo

- Escolher a situação inicial ou a operação de transição sem decisão;
- a reativação da propriedade, já registrada no contrato (`activateProperty`);
- a implementação, na TASK-ORG-052.

## Regras e referências

- `RN-ORG-08`, `RN-ORG-10` e `RN-ORG-199`, nas [Regras de Negócio — Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão);
- [FEAT-ORG-001 — Cadastro e manutenção de propriedades](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md);
- [Especificação de UX/UI — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), seções 5.2 e 5.4;
- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), operações `createProperty`, `updateProperty` e `activateProperty`;
- [TASK-DOC-047 — Registrar no contrato a reativação de setor e de propriedade](../../../docs/09-tasks/documentacao/task-doc-047-registrar-reativacao-de-setor-e-propriedade-no-contrato.md).

## Dependências

- Decisão do PO;
- destrava a TASK-ORG-052 (transição de situação no backend);
- afeta a Task visual [TASK-ORG-030](../../../docs/09-tasks/frontend/task-org-030-atualizar-o-cadastro-de-propriedade.md), cuja revisão fica na TASK-DOC-079.

## Critérios de aceite

- [x] A situação inicial da propriedade no cadastro está registrada na `RN-ORG-199`, na FEAT-ORG-001 e na especificação, com quem decidiu e a data.
- [x] A operação e a permissão da transição de "Em implantação" para "Ativa" estão descritas no contrato, ou a decisão de não ter a transição está registrada.
- [x] A editabilidade do Status na edição está registrada, e os textos dos frames PROP 04.1 e 04.5 deixam de se contradizer na especificação.
- [x] O que não foi decidido continua como `PENDENTE`, com o documento de destino.

## Pendências

As três perguntas foram respondidas em 2026-10-29, em comentários na página de decisão com as telas da revisão:

- situação inicial: mantida a escolha entre "Ativa" e "Em implantação", por Bianca Volpato e Eduardo Kipper (`RN-ORG-199`);
- transição de "Em implantação" para "Ativa": feita pelo campo Status, na edição, com a permissão da edição (`structures.properties.update`), por Bianca Volpato (`RN-ORG-08` e `updateProperty`);
- Status na edição: editável entre "Ativa" e "Em implantação", por Bianca Volpato (especificação, seção 5.4).

O erro da edição que leva a propriedade para Inativa ou a tira de Inativa (HTTP 400 `VALIDATION_ERROR`, com `details.field` igual a `status`) foi confirmado por Eduardo Kipper em 2026-10-29.

> **PENDENTE:** definir se a edição permite passar a propriedade de "Ativa" para "Em implantação" (PO). Registro na `RN-ORG-08` e no contrato (`updateProperty`).
