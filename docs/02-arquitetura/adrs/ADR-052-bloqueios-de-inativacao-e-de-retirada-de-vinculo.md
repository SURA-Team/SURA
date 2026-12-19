---
tipo: adr
status: aprovado
identificador: ADR-052
decisao: aceito
modulo: estrutura-organizacional
area: arquitetura
atualizado_em: 2026-12-14
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - modulo/estrutura-organizacional
  - area/arquitetura
---

# ADR-052 — Bloqueios de inativação e de retirada de vínculo

| Campo | Valor |
| --- | --- |
| Status | Aceito |
| Data | 2026-12-04 |
| Decisores | Tech Lead |
| Decisão no Suricato | `DOC-066` (a1 a a10, b1 a b4, b9 e c1 a c5, de 2026-10-30 a 2026-12-03, confirmada em reunião em 2026-12-04), na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes) |

## Contexto

O sistema deixava inativar propriedade, setor e cargo mesmo com pessoas vinculadas, e as regras tratavam convites pendentes, transferências e responsáveis do setor como impedimentos em pontos diferentes. A DOC-066 define o que impede cada operação, o que acontece com os convites pendentes e como o erro informa o bloqueio. As decisões já estão no [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml) e nas [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md), e a implementação é a [TASK-ORG-060 — Completar os bloqueios de inativação e de retirada de vínculo](../../09-tasks/backend/task-org-060-bloqueios-de-inativacao-e-retirada.md).

A decisão é de mão única pelo [ADR-032 — Quem decide e como se aprova](ADR-032-quem-decide-e-como-se-aprova.md): a conclusão da operação cancela convites gravados, o que não se desfaz, e muda as respostas de operações que o aplicativo já usa.

## Decisão

1. **O que bloqueia.** Inativar a propriedade: usuários com vínculo ativo (`RN-ORG-13`). Inativar o setor: o vínculo com algum tipo de propriedade (a5). Inativar o cargo: ocupantes ativos (a7). Retirar um setor de um tipo de propriedade: usuários ativos (a8). Retirar um cargo da lista do setor: ocupantes ativos nesse setor, em qualquer propriedade (`RN-ORG-203`, a9).
2. **O que não bloqueia.** Convites pendentes (a4, a5, a7 a a9), transferências pendentes (a1), o responsável da propriedade e os responsáveis do setor (b1, c4) e os cargos inferiores ativos, que passam a ficar abaixo do superior do cargo inativado ou excluído, conforme o [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md) (c1).
3. **Convites pendentes.** Quando a operação é concluída, os convites pendentes afetados são cancelados, e cada cancelamento guarda o motivo e a operação de origem (a4, c3). O aviso a quem enviou o convite é da SPEC-040 — Notificações do SURA (decisão DEC-060 do Suricato); até ela existir, as telas não prometem aviso. A pessoa pode receber novo convite depois.
4. **Erro de bloqueio.** Um único HTTP 409 reúne todos os motivos presentes (a2), com `PROPERTY_HAS_LINKED_USERS`, `SECTOR_HAS_LINKED_USERS` ou `JOB_TITLE_HAS_LINKED_USERS`; este vale na inativação do cargo e na retirada do cargo do setor (a10, b3). `details` traz as contagens que bloqueiam e, à parte, `details.effects` traz o que seria cancelado ou reorganizado se a operação fosse concluída, sem bloquear: `pendingInvitationsCount`; na inativação do setor, também `removedJobTitlesCount`, os cargos que sairiam da lista dele; e, na inativação do cargo, também `subordinatesCount`. As contagens com valor zero aparecem (c2, que substitui a b4).
5. **Serviço de Usuários indisponível.** A operação é recusada com HTTP 503 `SERVICE_UNAVAILABLE`, e nada é aplicado (a3).
6. **Consulta prévia.** Inativação e retirada de vínculo ganham uma consulta de impacto só de leitura, que devolve o que bloqueia, os convites a cancelar e os cargos a reorganizar, para a tela mostrar antes da confirmação (c5).

## Consequências

- O `org-api` depende do Serviço de Usuários para contar ocupantes e cancelar convites por propriedade, setor e cargo. O [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml) tem essas operações: `countPropertyUserLinks`, `countSectorUserLinks`, `countStructureUserLinks` e `cancelPendingInvitations`. A contagem e o cancelamento por setor e cargo, que eram a pendência da `RN-ORG-203`, são entregues pela [SPEC-010 — Bloqueios de inativação](../../../specs/010-bloqueios-de-inativacao/spec.md), no lugar da TASK-ORG-060.
- O aviso a quem enviou o convite cancelado depende da SPEC-040 — Notificações do SURA, que entra depois da SPEC-028 e usa o push dela (DEC-060). O motivo e a origem gravados em cada cancelamento são a base desse aviso.
- As `RN-ORG-16`, `RN-ORG-58`, `RN-ORG-62` a `RN-ORG-64`, `RN-ORG-100` e `RN-ORG-101` ainda tratam convites, usuários ou responsabilidades como impedimentos. A conciliação é da [TASK-DOC-052 — Finalizar as Regras de negócio da Estrutura Organizacional](../../09-tasks/documentacao/task-doc-052-finalizar-as-regras-de-negocio-da-estrutura-organizacional.md).
- A tela do bloqueio e a da confirmação com os convites cancelados são da UX/UI, na [TASK-UX-022 — Especificar o aviso de convites cancelados e o detalhe dos bloqueios](../../09-tasks/ux-ui/task-ux-022-especificar-o-aviso-de-convites-cancelados-e-o-detalhe-dos-bloqueios.md). A consulta prévia já está no [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), numa operação de leitura para cada uma das três inativações e das duas retiradas.
- Para desfazer depois da implementação, os convites já cancelados não voltam: as pessoas precisam ser convidadas de novo.

## Alternativas consideradas

| Alternativa | Por que não |
| --- | --- |
| Convites pendentes bloquearem a operação, como previam as `RN-ORG-58` e `RN-ORG-100` | Obriga quem administra a cancelar convite por convite antes de inativar; o Tech Lead escolheu o cancelamento automático com aviso (a4) |
| Um erro por motivo de bloqueio | A tela teria de repetir a operação para descobrir o motivo seguinte (a2) |
| Omitir as contagens com valor zero (b4) | Substituída pela c2, que segue o contrato revisado no PR #240 |
| Cargos inferiores bloquearem a inativação do cargo superior | Substituída pela herança do cargo superior, registrada no ADR-030 (c1) |

## Referências

- [TASK-DOC-066 — Definir os bloqueios de inativação e de retirada de vínculo](../../09-tasks/documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md);
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md), `RN-ORG-13` e `RN-ORG-203`;
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), `inactivateProperty`, `inactivateSector`, `inactivateJobTitle` e `deleteJobTitle`;
- [ADR-019 — Respostas e erros de autorização](ADR-019-respostas-autorizacao.md);
- [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md).
