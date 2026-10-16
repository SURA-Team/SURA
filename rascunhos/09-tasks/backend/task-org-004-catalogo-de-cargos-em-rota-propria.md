---
tipo: task
status: rascunho
identificador: TASK-ORG-004
execucao: concluida
modulo: estrutura-organizacional
area: backend
atualizado_em: 2026-10-15
aprovado_por: Guilherme Fischer
aprovado_em: 2026-10-16
tags:
  - tipo/task
  - status/rascunho
  - execucao/concluida
  - area/backend
  - modulo/estrutura-organizacional
---

# TASK-ORG-004 — Catálogo de cargos em rota própria com ciclo completo

## Objetivo

Expor o catálogo de cargos em `/job-titles`, com consulta, cadastro, edição, ativação, inativação e exclusão, e concluir a renomeação de `role` para `jobTitle`.

## Contexto

Módulo de Estrutura Organizacional. O [ADR-020](../../../docs/02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md) tira os cargos de `/sectors/form-options` e reserva o termo `role` ao papel de autorização.

A renomeação é mudança de contrato público e alcança quatro elementos: a rota, os identificadores no cadastro do setor, os cargos resolvidos e a contagem na propriedade.

## Escopo

- `GET /job-titles` com filtro opcional `sectorType`, paginação, ordenação e busca;
- cadastro, edição, ativação, inativação e exclusão de cargo;
- renomear `roleIds` para `jobTitleIds`, `roles` para `jobTitles` e `rolesCount` para `jobTitlesCount`;
- remover os cargos de `/sectors/form-options`, mantendo ali apenas os valores próprios do setor;
- aplicar as permissões por ação.

## Fora do escopo

- Papéis de autorização, que pertencem ao [ADR-013](../../../docs/02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md) e usam `role`;
- ajustes no aplicativo, tratados na [TASK-ORG-006](../../../docs/09-tasks/frontend/task-org-006-ajustes-do-aplicativo-de-estrutura.md);
- glossário, tratado na [TASK-DOC-023](../../../docs/09-tasks/documentacao/task-doc-023-criar-glossario-do-vault.md).

## Regras e referências

- [ADR-020 — Catálogo de cargos em rota própria](../../../docs/02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md);
- [ADR-007 — Modelo de autorização](../../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), que dá a propriedade do catálogo a este módulo;
- [Matriz de permissões de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/matriz-de-permissoes.md) (status: em revisão; não constitui decisão aprovada);
- [Regras de negócio de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão), quanto à relação entre cargo e tipo de setor; usar somente como contexto não validado.

## Dependências

Sem dependência bloqueante para a conclusão. As permissões por ação, inclusive `structures.jobTitles.read`, dependem da resolução de permissões pela Auth API, conforme o [ADR-007](../../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), e a verificação delas foi levada para a [TASK-AUTH-018](../../../docs/09-tasks/backend/task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md) (decisão P3).

## Requisitos técnicos

| Item | Definição |
|---|---|
| Leitura | `structures.jobTitles.read` |
| Mutações | Permissão própria por ação |
| Paginação | Número de página e tamanho |
| Ordenação | Por nome |
| Busca | Trecho do nome |
| Código interno | Gerado pelo sistema no formato `CAR-` seguido de quatro dígitos (`CAR-0001`), sequencial, único, permanente e nunca reutilizado; acima de 9999, a numeração continua sem alterar os códigos anteriores. Somente leitura (`RN-ORG-88`) |
| Concorrência | A edição e a inativação de cargo não têm controle otimista |

- O termo `role` não aparece em nenhum campo ou rota deste módulo;
- só pode ser excluído o cargo que nunca entrou em uso: o que consta da lista de cargos de algum setor ou tem ocupantes é recusado com HTTP 409 `JOB_TITLE_IN_USE` (`RN-ORG-96`). *O bloqueio por uso foi levado para a TASK-ORG-015; hoje a exclusão funciona, sem bloquear por uso.*

Formato do código e ausência de controle otimista decididos por Eduardo Kipper em 2026-10-09, registrados na [TASK-DOC-042](../../../docs/09-tasks/documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md).

## Estado da entrega

O código está no [SURA#54](https://github.com/SURA-Team/SURA/pull/54), mesclado na `dev` em 2026-10-14, na branch `backend/task-org-004-catalogo-de-cargos-em-rota-propria`. Este rascunho **registra a conclusão**: todos os critérios que ficaram nesta Task estão marcados, e os critérios que esta Task não cumpre foram levados para outras Tasks por decisão do responsável (seção 8 do [Guia de execução de tasks](../../../docs/00-governanca/guia-de-execucao-de-tasks.md); mesmo caminho da [TASK-ORG-008](../../../docs/09-tasks/backend/task-org-008-implementar-cadastro-e-manutencao-de-propriedades.md)). Os critérios marcados abaixo têm a evidência na descrição do SURA#54. Este rascunho parte da versão da Task do pull request da TASK-DOC-042 (docs-sura#65).

Decisões do responsável pela Task, aplicadas neste rascunho:

| # | Decisão |
| --- | --- |
| P1 | **Decidida:** o critério do filtro `sectorType` sai desta Task e passa para a TASK-ORG-017 (rascunho no [docs-sura#79](https://github.com/SURA-Team/docs-sura/pull/79)), que depende de o contrato registrar a base do filtro. A base escolhida por Eduardo Kipper, informada pelo responsável pela Task em 2026-10-15, é considerar os setores que listam o cargo, o que depende da [TASK-ORG-010](../../../docs/09-tasks/backend/task-org-010-implementar-vinculo-de-cargos-ao-setor.md) |
| P2 | **Decidida:** os critérios `/sectors/form-options` sem cargos e `jobTitleIds` no cadastro de setor passam para a [TASK-ORG-015](../../../docs/09-tasks/backend/task-org-015-integrar-setores-tipos-de-propriedade-e-cargos.md) (aprovada por Eduardo Kipper em 2026-10-14, ainda em pull request), que liga os setores aos cargos do catálogo. Decisão do responsável pela Task, Guilherme Fischer, em 2026-10-15 |
| P3 | **Decidida:** os critérios de permissão (403 e cada ação do ciclo sob a sua permissão) passam para a [TASK-AUTH-018](../../../docs/09-tasks/backend/task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md), que resolve as permissões pela Auth API. A verificação contra a Auth API real, depois da AUTH-018, fica na tarefa de verificação do ClickUp com vencimento em 2026-10-21. Decisão do responsável pela Task, Guilherme Fischer, em 2026-10-15 |
| P4 | **Decidida:** a contagem `jobTitlesCount` real da propriedade passa para a [TASK-ORG-010](../../../docs/09-tasks/backend/task-org-010-implementar-vinculo-de-cargos-ao-setor.md). Decisão do responsável pela Task, Guilherme Fischer, em 2026-10-15 |

## Critérios de aceite

- [x] `GET /job-titles` responde com paginação, e `GET /roles` retorna HTTP 404.
- [x] A busca por trecho do nome retorna os cargos correspondentes, sem diferenciar maiúsculas de minúsculas.
- [x] O cargo cadastrado recebe `code` no formato `CAR-0001`, sequencial, e um `code` enviado na entrada é recusado com HTTP 400.
- [x] Nenhum campo ou rota do módulo usa `role`, `roleIds`, `roles` ou `rolesCount`. *Verdadeiro no código existente, que já inclui os setores da TASK-ORG-009.*

As evidências dos critérios marcados estão na descrição do [SURA#54](https://github.com/SURA-Team/SURA/pull/54).

Sete critérios saíram desta Task, por decisão do responsável: o filtro `sectorType` passou para a TASK-ORG-017 (rascunho no [docs-sura#79](https://github.com/SURA-Team/docs-sura/pull/79)), dependente da [TASK-ORG-010](../../../docs/09-tasks/backend/task-org-010-implementar-vinculo-de-cargos-ao-setor.md) (decisão P1); a leitura sem `structures.jobTitles.read` retornar HTTP 403 e cada ação do ciclo sob a sua permissão passaram para a [TASK-AUTH-018](../../../docs/09-tasks/backend/task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md), porque só foram testadas contra mock da Auth API (decisão P3); `/sectors/form-options` sem cargos e o cadastro de setor com `jobTitleIds` passaram para a [TASK-ORG-015](../../../docs/09-tasks/backend/task-org-015-integrar-setores-tipos-de-propriedade-e-cargos.md) (decisão P2); a contagem `jobTitlesCount` real da propriedade passou para a [TASK-ORG-010](../../../docs/09-tasks/backend/task-org-010-implementar-vinculo-de-cargos-ao-setor.md) (decisão P4); e a exclusão de cargo em uso retornar HTTP 409 com `JOB_TITLE_IN_USE` passou para a TASK-ORG-015, que já assume a exclusão de cargo que consta da lista de cargos de algum setor. A exclusão por ocupantes depende do Serviço de Usuários (TASK-ORG-005). O ciclo do cargo funciona, o campo `jobTitlesCount` já é devolvido, hoje fixo em `0`, e a exclusão funciona, sem bloquear por uso.

## Pendências

> **PENDENTE:** base do filtro `sectorType` de `listJobTitles`. O cargo não tem tipo de setor, e o contrato registra a pendência em `createJobTitle`: acrescentar `sectorType` ao cadastro do cargo, ou fazer o filtro considerar os setores que listam o cargo.
> - **Direção escolhida:** Eduardo Kipper escolheu a segunda opção, a de considerar os setores que listam o cargo, conforme informado pelo responsável pela Task, Guilherme Fischer, em 2026-10-15. O contrato ainda não registra essa base.
> - **O que destrava:** o registro da base do filtro no contrato de Estrutura Organizacional e a lista de cargos do setor, da [TASK-ORG-010](../../../docs/09-tasks/backend/task-org-010-implementar-vinculo-de-cargos-ao-setor.md), que o filtro usa, e a aprovação da TASK-ORG-017 (decisão P1).
> - **O que muda quando destravar:** o filtro passa a restringir o resultado aos cargos listados por setores do tipo informado, com testes unitário e de contrato; hoje o parâmetro é aceito e validado, mas não filtra.

> **PENDENTE:** uso do cargo na exclusão e na inativação. A exclusão depende dos setores que listam o cargo e dos ocupantes (`JOB_TITLE_IN_USE`), e a inativação depende de ocupantes e convites pendentes (`JOB_TITLE_HAS_LINKED_USERS`, `RN-ORG-84` e `RN-ORG-100`). O contrato de Usuários não conta ocupantes nem convites por cargo, e o vínculo de cargos ao setor é da TASK-ORG-010. Enquanto isso, o inspetor padrão informa que o cargo não está em uso, e nenhuma das duas operações é bloqueada por uso.
> - **O que destrava:** o contrato de Usuários com as contagens por cargo, a TASK-ORG-010 e a TASK-USER-003.
> - **O que muda quando destravar:** trocar `NoJobTitleUsageInspector` por um inspetor com as duas fontes, com testes unitário e de contrato.

> **PENDENTE:** desenhos provisórios do contrato seguidos pela entrega: HTTP 409 ao ativar um cargo ativo ou inativar um inativo (`JOB_TITLE_ALREADY_ACTIVE` e `JOB_TITLE_ALREADY_INACTIVE`); `structures.jobTitles.update` também para ativar e inativar, embora a Matriz de permissões (em revisão) distinga essas ações da edição; e `JOB_TITLE_HAS_LINKED_USERS` na inativação.
> - **O que destrava:** decisão de Eduardo Kipper no contrato e na Matriz de permissões.
> - **O que muda quando destravar:** troca dos códigos de erro ou das permissões, com os testes de contrato.

> **PENDENTE:** nome único sem diferenciar caixa e acento. A `RN-ORG-78` (em revisão) diz só "nome único"; a entrega aplica a mesma normalização dos setores.
> - **O que destrava:** confirmação na regra de negócio.
> - **O que muda quando destravar:** a função `normalize_job_title_name`, se a regra for mais estrita ou mais frouxa.

> **PENDENTE:** histórico da renomeação (`RN-ORG-90`). A troca de nome emite o evento `JobTitleUpdated`, mas o histórico funcional do ADR-029 não faz parte desta entrega, e nenhuma Task o cobre para Estrutura Organizacional.
> - **O que destrava:** Task que implemente o histórico funcional de Estrutura Organizacional.

> **PENDENTE:** os critérios dos setores levados para a TASK-ORG-015 (decisão P2) não constam dos critérios dela. A TASK-ORG-015 aprovada trata do catálogo de setores, da presença, da inativação do setor e da exclusão de cargo em uso, mas não cita a rota `/sectors/form-options` sem cargos nem a troca do catálogo vazio de cargos do cadastro de setor (`jobTitleIds`).
> - **O que destrava:** decisão de Eduardo Kipper para incluir esses critérios na TASK-ORG-015.
> - **O que muda quando destravar:** o cadastro de setor passa a resolver `jobTitleIds` pelo catálogo real de cargos, com testes unitário e de contrato.

> **PENDENTE:** verificação das permissões por ação contra a Auth API real. As permissões foram testadas só com permissões simuladas. Este comportamento foi levado para a TASK-AUTH-018 (decisão P3), mas a TASK-AUTH-018 aprovada ainda não tem critério para ele.
> - **O que destrava:** a TASK-AUTH-018 concluída e a decisão de Eduardo Kipper para incluir o critério nela; a verificação fica na tarefa do ClickUp com vencimento em 2026-10-21.

> **PENDENTE:** `jobTitlesCount` real da propriedade, levado para a [TASK-ORG-010](../../../docs/09-tasks/backend/task-org-010-implementar-vinculo-de-cargos-ao-setor.md) (decisão P4). A TASK-ORG-010 já traz o critério e a definição do campo: os cargos distintos de quem tem vínculo oficial na propriedade, com o cargo repetido contado uma vez e os inativos de fora.
> - **O que destrava:** a contagem de cargos distintos por propriedade no contrato de Usuários e a entrega na TASK-USER-003 ou em Task própria, conforme a pendência da TASK-ORG-010.

> **PENDENTE:** repositório e branch base. A Task ainda não registra o repositório nem a branch base. Em 03/10, Eduardo indicou o repositório `SURA` com a branch base `dev`, e a entrega seguiu essa indicação.
> - **O que destrava:** registro da definição na Task.
