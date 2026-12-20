---
tipo: task
status: obsoleto
identificador: TASK-DOC-086
modulo:
  - usuarios
  - estrutura-organizacional
area: documentacao
atualizado_em: 2026-11-12
tags:
  - tipo/task
  - status/obsoleto
  - area/documentacao
  - modulo/usuarios
  - modulo/estrutura-organizacional
---

# TASK-DOC-086 — Cancelamento de convites em lote e contagens por cargo para Estrutura Organizacional

Substituída pela spec specs/010-bloqueios-de-inativacao/ (ADR-039).

## Objetivo

Registrar no contrato de Usuários as operações internas de que Estrutura Organizacional precisa para aplicar os bloqueios e os efeitos decididos na TASK-DOC-066: cancelar em lote os convites pendentes de uma propriedade, de um setor e de um cargo no setor, e contar os ocupantes ativos e os convites pendentes por cargo e por setor e cargo.

## Contexto

Categoria: documentação. Módulos: Usuários e Estrutura Organizacional. Origem: revisão do Tech Lead de 2026-11-09 no PR #240, da [TASK-DOC-066 — Definir os bloqueios de inativação e de retirada de vínculo](../../../docs/09-tasks/documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md), que pediu para indicar a Task que cria essas operações.

Pelas decisões da TASK-DOC-066, as operações abaixo de Estrutura Organizacional cancelam os convites pendentes afetados quando são concluídas, e quem enviou cada convite é notificado no aplicativo:

| Operação de Estrutura Organizacional | Convites cancelados | Contagem que bloqueia ou informa |
| --- | --- | --- |
| `inactivateProperty` | Da propriedade | Usuários e convites da propriedade: `countPropertyUserLinks`, já existente |
| `inactivateSector` | Do setor | Convites do setor |
| `inactivateJobTitle` | Do cargo | Ocupantes ativos e convites do cargo: **não existe** |
| `replacePropertyTypeSectors` | Do setor retirado, em cada propriedade do tipo | Usuários e convites por setor e propriedade: `countSectorUserLinks`, já existente |
| `replaceSectorJobTitles` | Do cargo retirado, no setor | Ocupantes ativos e convites por setor e cargo (`RN-ORG-203`): **não existe** |

Hoje o [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml) tem só `cancelInvitation`, que cancela um convite por vez, é chamada pelo aplicativo e só pode ser usada por quem convidou. As operações internas para Estrutura Organizacional, como `countPropertyUserLinks` e `countSectorUserLinks`, são marcadas com `x-sura-consumidor: estrutura-organizacional`.

A [TASK-ORG-060](../../../docs/09-tasks/backend/task-org-060-bloqueios-de-inativacao-e-retirada.md), na versão da TASK-DOC-066 aprovada em 2026-11-09, registra essas operações como dependência bloqueante.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-086-cancelamento-de-convites-e-contagens`
- **Branch base:** `main`
- **Responsável:** definido na tarefa do Suricato

## Escopo

- No Contrato OpenAPI de Usuários, operações internas (`x-sura-consumidor: estrutura-organizacional`) que:
  - cancelem, de uma vez, os convites pendentes de uma propriedade, de um setor e de um cargo em um setor, e devolvam a quantidade cancelada;
  - contem os ocupantes ativos e os convites pendentes de um cargo e de um par setor e cargo, no mesmo critério de `countPropertyUserLinks` e `countSectorUserLinks`.
- Cada operação com `x-sura-status: APROVADO_NAO_IMPLEMENTADO`, permissão, respostas, erros e exemplos, conforme a seção 8.5 do [Guia para agentes de IA](../../../docs/00-governanca/guia-para-agentes-de-ia.md).
- O registro, em cada cancelamento, do motivo e da operação de Estrutura Organizacional que o originou, para a notificação a quem enviou o convite e para a auditoria.
- No Contrato OpenAPI de Estrutura Organizacional, as cinco operações da tabela passam a citar as operações novas no lugar da pendência de dependência.

## Fora do escopo

- O mecanismo de notificações no aplicativo, o texto da notificação e o serviço que a envia;
- implementar as operações no `users-api` e consumi-las no `org-api`. A Task de backend é criada depois da aprovação do contrato, e o consumo fica na TASK-ORG-060;
- a autenticação entre serviços, que depende de ADR ainda não criado, como registrado no rascunho da TASK-DOC-084, ainda fora da `main`;
- a consulta prévia da quantidade de convites a cancelar, que o contrato de Estrutura Organizacional desenha depois da TASK-UX-022.

## Regras e referências

- [FEAT-USER-012 — Convite de funcionário](../../../docs/03-modulos/usuarios/features/feat-user-012-convite-de-funcionario.md), para as situações do convite (`invited`, `invitation_expired` e `invitation_cancelled`);
- [ADR-026 — Convite e credencial temporária](../../../docs/02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md), que `cancelInvitation` segue na revogação da senha temporária;
- Contrato OpenAPI de Usuários, operações `cancelInvitation`, `countPropertyUserLinks` e `countSectorUserLinks`;
- `RN-ORG-203`, nas [Regras de Negócio — Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão).

## Dependências

- Depende da aprovação da nova versão do contrato de Estrutura Organizacional proposta pela TASK-DOC-066;
- destrava a TASK-ORG-060.

## Critérios de aceite

- [ ] O contrato de Usuários proposto tem operações internas para cancelar em lote os convites pendentes de uma propriedade, de um setor e de um cargo em um setor, e cada uma devolve a quantidade cancelada.
- [ ] O contrato de Usuários proposto tem operações internas que contam os ocupantes ativos e os convites pendentes de um cargo e de um par setor e cargo.
- [ ] Cada operação nova tem permissão, respostas, erros e exemplos coerentes com o schema, e o contrato passa na validação OpenAPI.
- [ ] O cancelamento em lote registra o motivo e a operação de origem de cada convite cancelado.
- [ ] As cinco operações de Estrutura Organizacional da tabela citam as operações novas, e a pendência de dependência sai delas.
- [ ] Os campos de aprovação dos documentos alterados não foram preenchidos pela IA.

## Pendências

> **PENDENTE:** já existe um rascunho do contrato de Usuários em `rascunhos/04-contratos/openapi/usuarios.openapi.yaml`, de outra Task. A proposta desta Task precisa partir dele ou esperar a promoção dele.

> **PENDENTE:** como Estrutura Organizacional se autentica ao chamar as operações internas, que depende do ADR de autenticação entre serviços citado no rascunho da TASK-DOC-084.
