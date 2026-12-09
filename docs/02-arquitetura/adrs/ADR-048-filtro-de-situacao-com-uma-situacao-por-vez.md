---
tipo: adr
status: aprovado
identificador: ADR-048
decisao: aceito
modulo:
  - estrutura-organizacional
  - usuarios
area: arquitetura
atualizado_em: 2026-12-04
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - modulo/estrutura-organizacional
  - modulo/usuarios
  - area/arquitetura
---

# ADR-048 — Filtro de situação com uma situação por vez

| Campo | Valor |
| --- | --- |
| Status | Aceito |
| Data | 2026-12-04 |
| Decisores | Tech Lead |
| Decisão no Suricato | `DEC-012` (q1, de 2026-11-17, e q2, de 2026-11-16, confirmada em reunião em 2026-11-20), na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes) |

## Contexto

A DOC-057 q3 (Tech Lead, 2026-10-28, confirmada em reunião em 2026-11-13) decidiu que as listas não precisam filtrar por mais de uma situação. A [TASK-ORG-050 — Aceitar `status=all` nas listagens de Estrutura Organizacional](../../09-tasks/backend/task-org-050-status-multiplo-nas-listagens.md), na versão anterior, e o SURA-Team/docs-sura#222, porém, aceitavam uma lista de situações no parâmetro `status`. A DEC-012 resolveu o conflito.

A decisão é de mão única pelo [ADR-032 — Quem decide e como se aprova](ADR-032-quem-decide-e-como-se-aprova.md): ela retira do contrato a lista de situações que o SURA-Team/docs-sura#222 tinha acrescentado.

## Decisão

1. **Uma situação por vez.** O parâmetro `status` de `listProperties`, `listSectors`, `listJobTitles` e `exportSectorsReport` aceita um valor só, do esquema `StatusFilter`: `all`, `active` ou `inactive` (q1).
2. **"Todas" é `status=all`.** `all` devolve os registros de todas as situações, inclusive os inativos, e é o padrão das listas das telas Propriedades, Setores e Cargos (`RN-ORG-169` e `RN-ORG-170`) (q1).
3. **Usuários.** `listUsers` continua com uma situação por vez e fica fora do `all` (q1). O filtro "Convite pendente" do aplicativo junta `invited` e `invitation_expired`, num chip só (q2). Quem executa decide como juntar: um valor agregado no servidor, com total exato, ou a junção no cliente.
4. **A TASK-ORG-050 é revista no lugar.** Ela não é cancelada: passa a implementar o `status=all` no `org-api`, e o SURA-Team/docs-sura#257 reverte a lista de situações do #222 (q1).

## Consequências

- No aplicativo, o `status=all` entra nas TASK-ORG-029, TASK-ORG-036 e TASK-ORG-041, que já têm "Todas" no escopo.
- Hoje o contrato de Usuários descreve a junção no cliente: o aplicativo faz uma requisição com `invited` e outra com `invitation_expired`, e o total da lista fica aproximado. Um valor agregado no servidor seria acréscimo ao `UserStatus`, sem quebra.
- Filtrar por mais de uma situação ao mesmo tempo exige reabrir a DOC-057 q3 e mudar o tipo do parâmetro nos clientes já publicados.

## Alternativas consideradas

| Alternativa | Por que não |
| --- | --- |
| Manter a lista de situações do #222 e reabrir a DOC-057 q3 (opção b da q1) | Contraria a DOC-057 q3, confirmada em reunião em 2026-11-13 |
| Cancelar a TASK-ORG-050 e abrir uma Task nova para o `all` | O Tech Lead escolheu revisá-la no lugar, como a TASK-ORG-052 na DEC-013, para manter as dependências que já apontam para ela |
| `all` também em `listUsers` | A DOC-057 q3 vale para a Estrutura Organizacional, com duas situações; Usuários têm cinco, e o caso real é o "Convite pendente" (q2) |

## Referências

- [TASK-DOC-057 — Definir o filtro de situação e o status múltiplo nas listagens](../../09-tasks/documentacao/task-doc-057-filtro-de-situacao-e-status-multiplo-nas-listagens.md);
- [TASK-ORG-050 — Aceitar `status=all` nas listagens de Estrutura Organizacional](../../09-tasks/backend/task-org-050-status-multiplo-nas-listagens.md);
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md), `RN-ORG-167` a `RN-ORG-170`;
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), `StatusFilter`;
- [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), parâmetro `status` de `listUsers`.
