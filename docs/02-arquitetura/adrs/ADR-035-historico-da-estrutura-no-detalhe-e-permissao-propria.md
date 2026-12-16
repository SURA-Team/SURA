---
tipo: adr
status: aprovado
identificador: ADR-035
decisao: aceito
modulo: estrutura-organizacional
area: arquitetura
atualizado_em: 2026-12-09
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - modulo/estrutura-organizacional
  - area/arquitetura
---

# ADR-035 — Histórico da estrutura no detalhe e permissão própria de consulta

| Campo | Valor |
| --- | --- |
| Status | Aceito |
| Data | 2026-11-06 |
| Decisores | Eduardo Kipper |
| Decisão no Suricato | `DOC-064`, perguntas q1 e q2, na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes) |

## Contexto

O [ADR-029 — Histórico funcional separado da trilha de auditoria](ADR-029-historico-funcional-separado-da-auditoria.md) criou o histórico de propriedade, setor e cargo, mas não definiu as ações registradas, o que cada item mostra nem quem pode consultá-lo. O [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml) trazia em `Property.history` só `occurredAt` e `description`, no `getProperty`, e não tinha operação de histórico nem permissão própria.

Em 2026-11-06, na decisão DOC-064, Eduardo Kipper decidiu:

- **q1:** o histórico registra cadastro, edição, inativação, reativação, troca de responsáveis e vínculos; cada item mostra data e hora, quem fez, a ação, os campos com o valor anterior e o novo, e o motivo; o detalhe mostra as 5 alterações mais recentes; o histórico completo filtra por período e por tipo de ação;
- **q2:** a consulta exige a permissão própria `structures.history.read`, com escopo `property`; no MVP, só o Administrador a recebe.

As duas decisões passam no teste de mão única do [ADR-032 — Quem decide e como se aprova](ADR-032-quem-decide-e-como-se-aprova.md): a q1 muda o formato de um campo de uma operação marcada como `IMPLEMENTADO`, e a q2 toca em permissões.

## Decisão

1. `Property.history`, no `getProperty`, passa a trazer as 5 alterações mais recentes no formato `HistoryEntry` (`id`, `occurredAt`, `action`, `actor`, `changes` e `reason`), no lugar de `occurredAt` e `description`. O histórico completo vem de `listPropertyHistory`, `listSectorHistory` e `listJobTitleHistory`.
2. Sem `structures.history.read`, o campo `history` não existe no objeto da propriedade, e as operações de histórico respondem como as demais operações sem permissão.
3. `structures.history.read` é registrada no catálogo do Serviço de Estrutura Organizacional, aceita o escopo `property` e, no MVP, só o perfil Administrador a recebe.

## Consequências

- O `getProperty` passa a `AJUSTE_APROVADO` até o `org-api` devolver `history` no formato novo. Em 2026-11-15, o `org-api` da `dev` (`SURA-Team/SURA`, commit `3dca007`) não devolvia o campo `history`, e o `apps/web` não o lia. Por isso, nenhum cliente recebia o formato antigo.
- O catálogo de permissões do Serviço de Estrutura Organizacional ganha `structures.history.read`. Pelo [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md#registro-do-catálogo-de-permissões), ela passa a valer para o Administrador no registro seguinte do catálogo.
- No MVP, quem não é Administrador, inclusive Recursos Humanos, não vê o "Histórico recente" no detalhe da propriedade.
- O escopo `property` se aplica diretamente à propriedade. Como ele se aplica ao setor, presente em várias propriedades ([ADR-017 — Presença multivalorada e vínculo atômico de setores](ADR-017-presenca-e-vinculo-setores.md)), e ao cargo, que é um catálogo sem propriedade (`RN-ORG-201`), fica pendente no contrato, na [FEAT-ORG-006 — Histórico da Estrutura Organizacional](../../03-modulos/estrutura-organizacional/features/feat-org-006-historico-da-estrutura-organizacional.md) e na [Matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md#9-permissão-de-histórico).
- Para desfazer depois da implementação, é preciso mudar de novo o formato de `history` em clientes já publicados e retirar a permissão do catálogo, o que a descontinua (ADR-030).

## Alternativas consideradas

A decisão DOC-064 não registra alternativas comparadas.

## Referências

- [TASK-DOC-064 — Definir o histórico e o "Ver alterações" da Estrutura Organizacional](../../09-tasks/documentacao/task-doc-064-historico-e-ver-alteracoes.md), que levou as perguntas ao PO;
- [ADR-029 — Histórico funcional separado da trilha de auditoria](ADR-029-historico-funcional-separado-da-auditoria.md);
- [ADR-058 — Histórico da Estrutura Organizacional só de inserção, com os nomes gravados no item](ADR-058-historico-da-estrutura-so-de-insercao.md), que define como o histórico é guardado no `org-api`;
- [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md);
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), `getProperty`, `listPropertyHistory`, `listSectorHistory`, `listJobTitleHistory` e `HistoryEntry`.
