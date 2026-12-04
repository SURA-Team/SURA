---
tipo: adr
status: aprovado
identificador: ADR-045
decisao: aceito
modulo: gerenciamento-de-tarefas
area: arquitetura
atualizado_em: 2026-12-04
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - modulo/gerenciamento-de-tarefas
  - area/arquitetura
---

# ADR-045 — Quem atribui e quem vê tarefas

| Campo | Valor |
| --- | --- |
| Status | Aceito |
| Data | 2026-12-04 |
| Decisores | Tech Lead |
| Decisão no Suricato | `DEC-023` (q1 e q2, decididas em 2026-12-02 e confirmadas em reunião em 2026-12-04), na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes) |

## Contexto

O MVP do Gerenciamento de Tarefas tem tarefas entre pessoas e lembretes pessoais (DEC-022 q1). A [SPEC-035 — Criar e atribuir tarefa](../../../specs/035-criar-e-atribuir-tarefa/spec.md) precisa saber quem pode atribuir uma tarefa a quem e quem a vê. A PO sugeriu as respostas na DEC-023. A decisão passa no teste de mão única do [ADR-032 — Quem decide e como se aprova](ADR-032-quem-decide-e-como-se-aprova.md), porque toca permissões (item 3).

## Decisão

1. **Quem atribui (DEC-023 q1):** todo colaborador autenticado cria lembrete para si e atribui tarefa a colegas ativos da mesma propriedade do vínculo oficial dele, no Serviço de Usuários. A responsabilidade sobre outra propriedade não amplia os colegas.
2. **Sem permissão própria:** a criação e a atribuição exigem só autenticação. O Serviço de Gerenciamento de Tarefas não declara catálogo de permissões no MVP, ao contrário do que o [ADR-007](ADR-007-modelo-de-autorizacao.md) prevê para o serviço que protege operações por permissão.
3. **O servidor confere o responsável:** a atribuição a pessoa de outra propriedade, inativa ou inexistente é recusada com HTTP 400 `VALIDATION_ERROR`, com a mesma razão nos três casos ([ADR-011](ADR-011-validacao-http-400-segura-e-estrita.md)).
4. **Quem vê (DEC-023 q2):**
   - a tarefa atribuída é vista por quem a criou, pelo responsável e pelo gestor organizacional do responsável (`RN-ORG-113` a `RN-ORG-115`). O gestor a vê pelo Painel da equipe;
   - o lembrete, tarefa em que quem criou é o responsável, só por quem o criou, nunca pelo gestor.
5. **Recusa sem revelar:** para qualquer outra pessoa, a tarefa não existe. A resposta é HTTP 404 `TASK_NOT_FOUND`, a mesma da tarefa inexistente. A recusa de uma tarefa que existe gera evento de segurança ([ADR-008](ADR-008-retencao-e-integridade-da-auditoria.md)). O código entra no catálogo do [ADR-019](ADR-019-respostas-autorizacao.md).

## Consequências

- O [Contrato OpenAPI de Gerenciamento de Tarefas](../../04-contratos/openapi/gerenciamento-de-tarefas.openapi.yaml) marca as operações com `x-sura-permissao: nenhuma; exige apenas autenticação`.
- A recusa por falta de permissão do cenário 4 da história 5 da SPEC-030 não acontece no MVP.
- Restringir a criação ou a atribuição depois, por perfil ou por cargo, exige uma permissão nova, o registro dela nos perfis e um ADR que substitua o item 2.
- A leitura pelo gestor depende da resolução do gestor organizacional por Estrutura Organizacional e entra com o Painel da equipe (SPEC-038). As operações da SPEC-035 abrem a tarefa só a quem criou e ao responsável.
- A conferência do responsável depende do Serviço de Usuários. Se ele não responder, a atribuição é recusada com HTTP 503, e nada é criado (*fail closed*).
- Para desfazer: acrescentar a permissão e a conferência dela às operações e concedê-la aos perfis. O app publicado não muda, porque já trata o 403 `FORBIDDEN`.

## Alternativas consideradas

| Alternativa | Por que não |
| --- | --- |
| Permissão `tasks.tasks.create` concedida a todos os perfis | Não muda quem pode no MVP e acrescenta catálogo, carga e manutenção |
| Atribuir a qualquer colaborador ativo, de qualquer propriedade | Contraria a DEC-023 q1 |
| HTTP 403 `FORBIDDEN` para quem não vê a tarefa | Confirma que a tarefa existe, e não há permissão a informar em `details.requiredPermission` |

## Referências

- [SPEC-035 — Criar e atribuir tarefa](../../../specs/035-criar-e-atribuir-tarefa/spec.md), FR-005 a FR-008, e o [plano da SPEC-035](../../../specs/035-criar-e-atribuir-tarefa/plan.md), decisões D3 a D5;
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md), `RN-ORG-113` a `RN-ORG-115`;
- [ADR-007 — Modelo de autorização](ADR-007-modelo-de-autorizacao.md);
- [ADR-019 — Respostas e erros de autorização](ADR-019-respostas-autorizacao.md).
