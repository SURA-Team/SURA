---
tipo: adr
status: aprovado
identificador: ADR-037
decisao: aceito
modulo: estrutura-organizacional
area: arquitetura
atualizado_em: 2026-11-16
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - modulo/estrutura-organizacional
  - area/arquitetura
---

# ADR-037 — Propriedade só Ativa e Inativa

| Campo | Valor |
| --- | --- |
| Status | Aceito |
| Data | 2026-11-16 |
| Decisores | Tech Lead |
| Decisão no Suricato | `DOC-059` (q1 a q3, de 2026-10-29, confirmada em reunião em 2026-11-13) e `DEC-013` (q1, de 2026-11-16), na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes) |

## Contexto

A propriedade tinha três situações: Em implantação, Ativa e Inativa (`RN-ORG-03`). Quem cadastrava escolhia entre Ativa e Em implantação (`RN-ORG-199`), e a edição passava a propriedade de Em implantação para Ativa pelo campo "Status" (`RN-ORG-08`). O SURA-Team/docs-sura#225 registrou esse desenho em 2026-11-12, e o `org-api` o implementa: `createProperty` aceita `status` com `active` ou `implementation`, `updateProperty` aceita `status`, e `getPropertyFormOptions` devolve as duas situações em `statuses`.

Na decisão DOC-059, o Tech Lead decidiu que a propriedade é cadastrada sempre Ativa (q1), que a situação só muda por inativar e reativar (q2) e que não há situação para editar, porque a propriedade só tem Ativa e Inativa (q3). Os frames PROP 02.1 ("A propriedade entra como Ativa") e PROP 04.5 ("A situação muda apenas por Inativar ou Reativar") desenham o mesmo. Na DEC-013, o Tech Lead escolheu seguir a DOC-059 e mandou revisar a TASK-ORG-052 no lugar, em vez de abrir uma Task nova.

A decisão passa no teste de mão única do [ADR-032 — Quem decide e como se aprova](ADR-032-quem-decide-e-como-se-aprova.md): retira um valor de `PropertyStatus` e campos de operações marcadas como `IMPLEMENTADO` e exige migrar os dados gravados.

## Decisão

1. A propriedade tem só as situações Ativa (`active`) e Inativa (`inactive`). O valor `implementation` sai de `PropertyStatus`, e a `RN-ORG-04` é descontinuada.
2. A propriedade é cadastrada sempre Ativa. `createProperty` deixa de aceitar `status`; o campo sai de `PropertyInput` e, se enviado, é recusado com HTTP 400 `VALIDATION_ERROR` (ADR-011).
3. A situação só muda por `inactivateProperty` e `activateProperty`. `updateProperty` deixa de aceitar `status`; o campo sai de `PropertyUpdateInput` e, se enviado, é recusado com HTTP 400 `VALIDATION_ERROR`.
4. `getPropertyFormOptions` deixa de devolver `statuses`.
5. As propriedades gravadas como `implementation` passam a `active`, com evento de auditoria (ADR-008).

## Consequências

- `createProperty`, `updateProperty` e `getPropertyFormOptions` passam a `AJUSTE_APROVADO` até o `org-api` aplicar a decisão, na [TASK-ORG-052 — Implementar a situação única de cadastro da propriedade](../../09-tasks/backend/task-org-052-transicao-de-situacao-da-propriedade.md).
- A migração é simples. Em 2026-11-16, não havia ambiente publicado fora do local: o deploy de DEV, HML e PRD do `SURA-Team/SURA` ainda era um placeholder (`.github/workflows/cd.yml`), e a carga local do `org-api` (`seed_local.py`) não cria propriedade em implantação. Só os bancos locais em que alguém cadastrou uma propriedade Em implantação têm linhas a migrar.
- O aplicativo deixa de enviar `status` no cadastro e na edição e deixa de mostrar o campo "Status" nessas telas (TASK-ORG-030 e TASK-ORG-032).
- O filtro de situação das listas já não tinha opção para Em implantação (TASK-DOC-057, DOC-057 q2).
- Para desfazer depois da implementação, é preciso devolver `implementation` ao contrato e a `status` às entradas, em clientes já publicados, e não há como saber quais propriedades eram Em implantação antes da migração.

## Alternativas consideradas

| Alternativa | Por que não |
| --- | --- |
| Manter `implementation` e reabrir a DOC-059 (DEC-013, opção b) | Contraria a DOC-059, confirmada em reunião em 2026-11-13, e os frames PROP 02.1 e PROP 04.5 |
| Abrir uma Task nova para remover `implementation` | O Tech Lead escolheu revisar a TASK-ORG-052 no lugar (DEC-013), porque Tasks novas estão suspensas pelo item 4 do ADR-034, em revisão no SURA-Team/docs-sura#254 |
| Manter `status` em `createProperty`, aceitando só `active` | Mantém um campo que não decide nada; a propriedade é sempre cadastrada Ativa |

## Referências

- [TASK-DOC-059 — Definir a situação inicial e as transições da propriedade](../../09-tasks/documentacao/task-doc-059-situacao-inicial-e-transicoes-da-propriedade.md);
- [TASK-ORG-052 — Implementar a situação única de cadastro da propriedade](../../09-tasks/backend/task-org-052-transicao-de-situacao-da-propriedade.md);
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md), `RN-ORG-03`, `RN-ORG-04`, `RN-ORG-08` e `RN-ORG-199`;
- [FEAT-ORG-001 — Cadastro e manutenção de propriedades](../../03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md);
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), `createProperty`, `updateProperty`, `getPropertyFormOptions`, `PropertyStatus`, `PropertyInput` e `PropertyUpdateInput`;
- [ADR-008 — Retenção e integridade da auditoria](ADR-008-retencao-e-integridade-da-auditoria.md);
- [ADR-011 — Validação HTTP 400 segura e estrita](ADR-011-validacao-http-400-segura-e-estrita.md).
