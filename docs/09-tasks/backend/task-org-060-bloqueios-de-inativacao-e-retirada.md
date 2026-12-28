---
tipo: task
status: obsoleto
identificador: TASK-ORG-060
modulo:
  - estrutura-organizacional
  - usuarios
area: backend
atualizado_em: 2026-11-18
tags:
  - tipo/task
  - status/obsoleto
  - area/backend
  - modulo/estrutura-organizacional
  - modulo/usuarios
---

# TASK-ORG-060 — Completar os bloqueios de inativação e de retirada de vínculo

Substituída pela spec specs/010-bloqueios-de-inativacao/ (ADR-039).

## Objetivo

Fazer o `org-api` recusar a inativação de propriedade, setor e cargo e a retirada de setor do tipo e de cargo do setor sempre que houver um dos impedimentos que a TASK-DOC-066 fechou, com os códigos e os `details` do contrato, e aplicar os efeitos que não bloqueiam: o cancelamento dos convites pendentes, com notificação, a retirada dos cargos da lista do setor inativado e a herança do cargo superior pelos cargos inferiores.

## Contexto

Categoria: backend. Módulos: Estrutura Organizacional e Usuários. Origem: levantamento de impactos da revisão de telas (Figma REVIEW TELAS, arquivo `3MlgOKlfzupVt9GX9dqxdw`) de 2026-10-28.

Na `dev` do `SURA`, em 2026-10-28:

- `inactivateProperty` não bloqueia por convites pendentes (`application/property_service.py:222`, `RN-ORG-16`);
- `property_type_sector_link_inspector.py:3-6` conta usuários, convites e responsabilidades do setor como zero, "até a TASK-ORG-005", que já está concluída;
- `NoJobTitleUsageInspector` (`application/ports/job_title_usage_inspector.py:31-36`) sempre informa o cargo sem uso;
- `replaceSectorJobTitles` não recusa a retirada de cargo com ocupantes (`application/sector_job_title_service.py:105`);
- `api/errors.py` reutiliza o código `SECTOR_HAS_LINKED_USERS`.

A [TASK-DOC-066](../../09-tasks/documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md), concluída em 2026-11-09, fechou a lista de impedimentos, com quem decidiu e a data:

| Operação | Impede | Não impede, mas tem efeito |
| --- | --- | --- |
| `inactivateProperty` | Usuários com vínculo ativo (`PROPERTY_HAS_LINKED_USERS`) | Convites pendentes da propriedade são cancelados |
| `inactivateSector` | Vínculo com algum tipo de propriedade (`SECTOR_HAS_LINKED_USERS`) | Convites pendentes do setor são cancelados; os cargos da lista do setor são retirados dela e continuam ativos nos demais setores; responsabilidades do setor não impedem |
| `inactivateJobTitle` | Ocupantes ativos (`JOB_TITLE_HAS_LINKED_USERS`) | Convites pendentes do cargo são cancelados; cada cargo diretamente abaixo passa a ter como superior o cargo superior do cargo inativado, ou passa ao topo |
| `deleteJobTitle` | Cargo na lista de algum setor ou com ocupantes (`JOB_TITLE_IN_USE`) | Cada cargo diretamente abaixo herda o cargo superior, como na inativação |
| `replacePropertyTypeSectors` | Usuários ativos do setor retirado em alguma propriedade do tipo (`SECTOR_HAS_LINKED_USERS`) | Convites pendentes do setor nessas propriedades são cancelados |
| `replaceSectorJobTitles` | Ocupantes ativos do cargo retirado no setor (`JOB_TITLE_HAS_LINKED_USERS`, `RN-ORG-203`) | Convites pendentes do cargo no setor são cancelados |

Em todas as operações:

- quem enviou cada convite cancelado é notificado no aplicativo, com o motivo;
- o 409 traz as contagens que bloqueiam e, à parte, em `details.effects`, o que seria cancelado ou reorganizado;
- as contagens com valor zero sempre aparecem;
- com o Serviço de Usuários indisponível, a operação é recusada com 503 `SERVICE_UNAVAILABLE`, e nada é aplicado.

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/org-api` (consultas ao `services/users-api`)
- **Branch de trabalho:** `backend/task-org-060-bloqueios-de-inativacao-e-retirada`
- **Branch base:** `dev`
- **Responsável:** definido na tarefa do Suricato

## Escopo

Conforme decidido na TASK-DOC-066:

- `inactivateProperty`, `inactivateSector`, `inactivateJobTitle`, `replacePropertyTypeSectors` e `replaceSectorJobTitles` recusam a operação com os impedimentos da tabela do Contexto, com os códigos e os `details` do contrato, inclusive `details.effects`;
- as mesmas operações, quando concluídas, cancelam os convites pendentes afetados e disparam a notificação a quem enviou cada convite;
- `inactivateSector`, quando concluída, retira todos os cargos da lista do setor, sem inativá-los nem alterá-los nos demais setores, por decisão do Tech Lead de 2026-11-10;
- `inactivateJobTitle` e `deleteJobTitle` aplicam a herança do cargo superior pelos cargos diretamente abaixo do cargo removido;
- `inactivateSector` deixa de devolver `activeResponsibilitiesCount`;
- retirada da recusa `JOB_TITLE_HAS_ACTIVE_SUBORDINATES`, entregue pela [TASK-ORG-057](../../09-tasks/backend/task-org-057-arvore-de-cargos.md), que saiu do contrato: os cargos inferiores deixam de impedir a inativação e a exclusão, por decisão do Tech Lead de 2026-11-10;
- inspetores ligados às contagens reais do Serviço de Usuários, sem valores fixos em zero;
- recusa com 503 `SERVICE_UNAVAILABLE` quando o Serviço de Usuários não responder.

## Fora do escopo

- o destino da ação **Ver colaboradores** nas telas;
- a criação, no contrato e no `users-api`, das operações de Usuários listadas em Dependências;
- a consulta prévia da quantidade de convites a cancelar: o desenho no contrato e a implementação no backend ficam com o responsável pela TASK-DOC-066, depois da TASK-UX-022 (ver Pendências).

## Regras e referências

- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), operações `inactivateProperty`, `inactivateSector`, `inactivateJobTitle`, `deleteJobTitle`, `replacePropertyTypeSectors` e `replaceSectorJobTitles`, na versão da TASK-DOC-066;
- [Contrato OpenAPI — Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), operações `countPropertyUserLinks`, `countSectorUserLinks` e `cancelInvitation`;
- `RN-ORG-13`, `RN-ORG-84`, `RN-ORG-137` e `RN-ORG-203`, nas [Regras de Negócio — Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão). As `RN-ORG-16`, `RN-ORG-58`, `RN-ORG-62` a `RN-ORG-64`, `RN-ORG-100` e `RN-ORG-101` ainda tratam convites e responsabilidades como impedimento; a conciliação fica para a TASK-DOC-052, e esta Task segue a TASK-DOC-066;
- [FEAT-ORG-001](../../03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md), [FEAT-ORG-003](../../03-modulos/estrutura-organizacional/features/feat-org-003-cadastro-e-manutencao-de-setores.md), [FEAT-ORG-005](../../03-modulos/estrutura-organizacional/features/feat-org-005-catalogo-de-cargos.md) e [FEAT-ORG-008](../../03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md), nas versões da TASK-DOC-066;
- [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md) e [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md), nas versões da TASK-DOC-066.

## Requisitos técnicos

- Respostas de erro no envelope do contrato;
- as operações de propriedade, setor e listas de vínculo mantêm o controle otimista por `If-Match` previsto no contrato (ADR-017);
- recusa sem nenhuma alteração gravada;
- testes de contrato para cada impedimento e para cada efeito.

## Dependências

- **Bloqueante:** operações do Contrato OpenAPI de Usuários que ainda não existem. Hoje há só `cancelInvitation`, que cancela um convite por vez. Faltam:
  - cancelar em lote os convites pendentes de uma propriedade, de um setor e de um cargo no setor;
  - contar os ocupantes ativos e os convites pendentes por setor e cargo, para `replaceSectorJobTitles`, e por cargo, para `inactivateJobTitle`.
- **Bloqueante:** a [TASK-USER-009](task-user-009-devolver-convites-pendentes-por-propriedade.md), porque `countPropertyUserLinks` ainda não devolve `pendingInvitationsCount`, que `inactivateProperty` informa em `details.effects.pendingInvitationsCount`.
- **Bloqueante:** mecanismo de notificações no aplicativo e serviço que as envie. Nenhum dos dois existe nem está documentado.
- **Destrava** os critérios de bloqueio, contra a API real, de:
  - [TASK-ORG-031](../../09-tasks/frontend/task-org-031-atualizar-o-detalhe-e-a-inativacao-da-propriedade.md);
  - [TASK-ORG-038](../../09-tasks/frontend/task-org-038-atualizar-o-detalhe-e-a-inativacao-do-setor.md);
  - [TASK-ORG-043](../../09-tasks/frontend/task-org-043-atualizar-o-detalhe-e-a-inativacao-do-cargo.md);
  - [TASK-ORG-046](../../09-tasks/frontend/task-org-046-atualizar-os-setores-do-tipo-de-propriedade-em-vinculos.md);
  - [TASK-ORG-047](../../09-tasks/frontend/task-org-047-atualizar-os-cargos-do-setor-em-vinculos.md).

## Critérios de aceite

- [ ] Cada operação da tabela do Contexto, com um dos impedimentos dela, retorna HTTP 409 com o código e o `details` definidos no contrato, inclusive `details.effects`, sem alterar o registro.
- [ ] As contagens com valor zero aparecem em `details`.
- [ ] Inativar uma propriedade com convites pendentes e sem usuários ativos é concluído, e os convites passam à situação cancelado.
- [ ] Inativar setor ou cargo e retirar setor do tipo ou cargo do setor, sem impedimentos e com convites pendentes, cancela esses convites.
- [ ] Cada convite cancelado por essas operações gera a notificação a quem o enviou.
- [ ] Inativar ou excluir um cargo com cargos inferiores ativos é concluído, e cada cargo diretamente abaixo passa a ter como superior o cargo superior do cargo removido, ou passa ao topo quando o cargo removido estava no topo.
- [ ] `inactivateSector` não devolve `activeResponsibilitiesCount`.
- [ ] Inativar um setor com cargos na lista é concluído, a lista de cargos do setor fica vazia, e cada cargo continua ativo e nas listas dos demais setores.
- [ ] Inativar ou excluir um cargo com cargos inferiores ativos não retorna `JOB_TITLE_HAS_ACTIVE_SUBORDINATES`.
- [ ] Com o Serviço de Usuários indisponível, cada operação retorna HTTP 503 com `SERVICE_UNAVAILABLE`, e nada é aplicado.
- [ ] Sem nenhum impedimento, a inativação e a retirada são concluídas.
- [ ] Nenhum inspetor de uso devolve contagem fixa: os valores vêm do Serviço de Usuários.
- [ ] Os testes de contrato cobrem cada impedimento e cada efeito de cada operação.

## Pendências

As pendências da versão de 2026-10-28 foram decididas na TASK-DOC-066: a lista fechada de impedimentos, os códigos, os campos de `details` e a escolha de `JOB_TITLE_HAS_LINKED_USERS` (Tech Lead, 2026-10-31), e o comportamento com o Serviço de Usuários indisponível (Tech Lead, 2026-10-31 e 2026-11-09).

> **PENDENTE:** as operações de cancelamento de convites em lote e de contagem por cargo e por setor e cargo são propostas no contrato de Usuários pela [TASK-DOC-086](../../09-tasks/documentacao/task-doc-086-cancelamento-de-convites-e-contagens-para-estrutura.md); a Task de backend que as implementa no `users-api` ainda não existe.

> **PENDENTE:** a operação de consulta prévia da quantidade de convites a cancelar. O desenho no contrato e a implementação no backend ficam com o responsável pela TASK-DOC-066, por decisão do Tech Lead de 2026-11-10, depois da TASK-UX-022. As Tasks serão criadas quando a TASK-UX-022 for concluída.

> **PENDENTE:** se o 409 de `inactivateSector` ou a confirmação informam quantos cargos seriam retirados da lista do setor, a decidir pelo Tech Lead.

> **PENDENTE:** o mecanismo de notificações no aplicativo, o texto da notificação e o serviço que a envia não estão documentados, e nenhuma Task os cria.
