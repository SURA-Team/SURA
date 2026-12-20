---
tipo: adr
status: aprovado
identificador: ADR-047
decisao: aceito
modulo: gerenciamento-de-tarefas
area: arquitetura
atualizado_em: 2026-12-18
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - modulo/gerenciamento-de-tarefas
  - area/arquitetura
---

# ADR-047 — Quem atribui e quem vê tarefas

| Campo | Valor |
| --- | --- |
| Status | Aceito |
| Data | 2026-12-04 |
| Decisores | Tech Lead |
| Decisão no Suricato | `DEC-023` (q1 e q2, decididas em 2026-12-02 e confirmadas em reunião em 2026-12-04), na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes) |
| Revisão | Em 2026-12-18, pela [SPEC-038 — Painel da equipe](../../../specs/038-painel-da-equipe/spec.md), decisão do Tech Lead: o mecanismo da leitura da tarefa da equipe pelo gestor, a recusa do painel e o uso de `tasks.tasks.read` para ele estão no [ADR-061 — Avisos de tarefa e painel da equipe](ADR-061-avisos-de-tarefa-e-painel-da-equipe.md), sem mudar a DEC-023. Em 2026-12-08, pela [SPEC-036 — Minhas tarefas](../../../specs/036-minhas-tarefas/spec.md), decisão do Tech Lead: entra a terceira permissão, `tasks.tasks.update`, para alterar as próprias tarefas, concedida a todos os perfis como as outras duas (item 2). A DEC-023 não muda |

## Contexto

O MVP do Gerenciamento de Tarefas tem tarefas entre pessoas e lembretes pessoais (DEC-022 q1). A [SPEC-035 — Criar e atribuir tarefa](../../../specs/035-criar-e-atribuir-tarefa/spec.md) precisa saber quem pode atribuir uma tarefa a quem e quem a vê. A PO sugeriu as respostas na DEC-023. A decisão passa no teste de mão única do [ADR-032 — Quem decide e como se aprova](ADR-032-quem-decide-e-como-se-aprova.md), porque toca permissões (item 3).

## Decisão

1. **Quem atribui (DEC-023 q1):** todo colaborador autenticado cria lembrete para si e atribui tarefa a colegas ativos da mesma propriedade do vínculo oficial dele, no Serviço de Usuários. A responsabilidade sobre outra propriedade não amplia os colegas.
2. **Permissões próprias, concedidas a todos os perfis:**
   - o Serviço de Gerenciamento de Tarefas declara e registra três permissões sem escopo, conforme o [ADR-007](ADR-007-modelo-de-autorizacao.md): `tasks.tasks.create`, para criar lembrete, atribuir tarefa e listar os colegas; `tasks.tasks.read`, para consultar as próprias tarefas; e `tasks.tasks.update`, para alterar as próprias tarefas — editar, mudar o status, concluir, reabrir, devolver e excluir o lembrete (revisão de 2026-12-08, SPEC-036);
   - para cumprir o item 1, as três são acrescentadas a todos os perfis existentes, uma vez, na implantação, por um comando do Serviço de Usuários, com evento de auditoria por perfil alterado. Quem cria um perfil depois decide se ele as recebe;
   - `tasks.tasks.update` não muda quem faz cada alteração: quem criou edita e exclui o lembrete, o responsável muda o status e devolve, e os dois concluem e reabrem, conforme a SPEC-036. A alteração que não cabe a quem pede é recusada com HTTP 409 `TASK_ACTION_NOT_ALLOWED`, porque quem chega a ela já tem a permissão;
   - sem a permissão, a operação é recusada com HTTP 403 `FORBIDDEN` ([ADR-019](ADR-019-respostas-autorizacao.md));
   - a permissão não amplia as regras dos itens 3 a 5, que valem para todos, inclusive para o `admin`.
3. **O servidor confere o responsável:** a atribuição a pessoa de outra propriedade, inativa ou inexistente é recusada com HTTP 400 `VALIDATION_ERROR`, com a mesma razão nos três casos ([ADR-011](ADR-011-validacao-http-400-segura-e-estrita.md)).
4. **Quem vê (DEC-023 q2):**
   - a tarefa atribuída é vista por quem a criou, pelo responsável e pelo gestor organizacional do responsável (`RN-ORG-113` a `RN-ORG-115`). O gestor a vê pelo Painel da equipe;
   - o lembrete, tarefa em que quem criou é o responsável, só por quem o criou, nunca pelo gestor.
5. **Recusa sem revelar:** para qualquer outra pessoa, a tarefa não existe. A resposta é HTTP 404 `TASK_NOT_FOUND`, a mesma da tarefa inexistente. A recusa de uma tarefa que existe gera evento de segurança ([ADR-008](ADR-008-retencao-e-integridade-da-auditoria.md)). O código entra no catálogo do [ADR-019](ADR-019-respostas-autorizacao.md).

## Consequências

- O [Contrato OpenAPI de Gerenciamento de Tarefas](../../04-contratos/openapi/gerenciamento-de-tarefas.openapi.yaml) marca as operações com `tasks.tasks.create`, `tasks.tasks.read` ou `tasks.tasks.update`.
- Restringir um perfil a só consultar tarefas é configuração: basta não conceder `tasks.tasks.update`.
- A recusa por falta de permissão do cenário 4 da história 5 da SPEC-030 acontece para o perfil sem `tasks.tasks.create`.
- Restringir um perfil depois, como um perfil de terceirizado, é configuração, na tela Vínculos → Perfis, sem código nem ADR novo.
- Um perfil criado sem as permissões deixa quem o tem sem criar nem ver tarefas. A falha é visível, com o aviso de acesso negado, e se corrige na mesma tela.
- A leitura pelo gestor depende da resolução do gestor organizacional por Estrutura Organizacional e entra com o Painel da equipe (SPEC-038). As operações da SPEC-035 abrem a tarefa só a quem criou e ao responsável.
- A conferência do responsável depende do Serviço de Usuários. Se ele não responder, a atribuição é recusada com HTTP 503, e nada é criado (*fail closed*).
- Para desfazer: retirar a conferência das permissões no serviço e descontinuar as três no catálogo. O app publicado continua funcionando, porque só deixa de receber o 403.

## Alternativas consideradas

| Alternativa | Por que não |
| --- | --- |
| Só autenticação, sem permissão própria | Contraria o princípio IV da constituição, que exige permissão do ADR-007 em toda operação. Foi a primeira proposta do plano da SPEC-035, trocada pelo Tech Lead em 2026-12-04 |
| Marca de "permissão padrão" no catálogo, aplicada pelo Serviço de Usuários a todo perfil, inclusive aos criados depois | Muda o modelo de autorização do ADR-007 para um caso que o comando único da implantação resolve |
| Escopo `property` nas permissões | A regra da mesma propriedade é fixa pela DEC-023 q1, e não varia por perfil |
| Atribuir a qualquer colaborador ativo, de qualquer propriedade | Contraria a DEC-023 q1 |
| HTTP 403 `FORBIDDEN` para quem não vê a tarefa | Confirma que a tarefa existe. O 403 fica para a permissão ausente, e quem chega à regra de quem vê já tem a permissão |

## Referências

- [SPEC-035 — Criar e atribuir tarefa](../../../specs/035-criar-e-atribuir-tarefa/spec.md), FR-005 a FR-008, e o [plano da SPEC-035](../../../specs/035-criar-e-atribuir-tarefa/plan.md), decisões D3 a D5;
- [SPEC-036 — Minhas tarefas](../../../specs/036-minhas-tarefas/spec.md), FR-005 a FR-010, e a [pesquisa da SPEC-036](../../../specs/036-minhas-tarefas/research.md), decisão D2;
- [ADR-030 — Perfis por cargo e hierarquia de cargos](ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md);
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md), `RN-ORG-113` a `RN-ORG-115`;
- [ADR-007 — Modelo de autorização](ADR-007-modelo-de-autorizacao.md);
- [ADR-019 — Respostas e erros de autorização](ADR-019-respostas-autorizacao.md).
