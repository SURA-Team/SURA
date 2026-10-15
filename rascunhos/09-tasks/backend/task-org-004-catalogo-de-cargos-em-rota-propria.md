---
tipo: task
status: rascunho
identificador: TASK-ORG-004
modulo: estrutura-organizacional
area: backend
atualizado_em: 2026-10-15
aprovado_por: Guilherme Fischer
aprovado_em: 2026-10-15
tags:
  - tipo/task
  - status/rascunho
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

- O termo `role` não aparece em nenhum campo ou rota deste módulo;
- a exclusão precisa respeitar cargos em uso, conforme as regras de negócio do módulo.

## Estado da entrega

O código está no [SURA#54](https://github.com/SURA-Team/SURA/pull/54), mesclado na `dev` em 2026-10-14, na branch `backend/task-org-004-catalogo-de-cargos-em-rota-propria`. Este rascunho **prepara a conclusão, mas não a registra**: a Task não recebe `execucao: concluida` porque quatro critérios ainda não podem ser cumpridos (seção 8 do [Guia de execução de tasks](../../../docs/00-governanca/guia-de-execucao-de-tasks.md)). Os critérios marcados abaixo têm a evidência na descrição do SURA#54.

Propostas para decisão do responsável pela Task (P1 a P4 foram decididas e estão aplicadas neste rascunho):

| # | Proposta |
| --- | --- |
| P1 | **Decidida:** o critério do filtro `sectorType` sai desta Task e passa para uma Task própria, a ser criada depois que o contrato definir a base do filtro. Decisão do responsável pela Task, Guilherme Fischer, em 2026-10-15, comunicada a Eduardo Kipper, que pode reverter a decisão na revisão do pull request |
| P2 | **Decidida:** os critérios `/sectors/form-options` sem cargos e `jobTitleIds` no cadastro de setor passam para a [TASK-ORG-015](../../../docs/09-tasks/backend/task-org-015-integrar-setores-tipos-de-propriedade-e-cargos.md) (aprovada por Eduardo Kipper em 2026-10-14, ainda em pull request), que liga os setores aos cargos do catálogo. Decisão do responsável pela Task, Guilherme Fischer, em 2026-10-15 |
| P3 | **Decidida:** os critérios de permissão (403 e cada ação do ciclo sob a sua permissão) passam para a [TASK-AUTH-018](../../../docs/09-tasks/backend/task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md), que resolve as permissões pela Auth API. A verificação contra a Auth API real, depois da AUTH-018, fica na tarefa de verificação do ClickUp com vencimento em 2026-10-21. Decisão do responsável pela Task, Guilherme Fischer, em 2026-10-15 |
| P4 | **Decidida:** a contagem `jobTitlesCount` real da propriedade passa para a [TASK-ORG-010](../../../docs/09-tasks/backend/task-org-010-implementar-vinculo-de-cargos-ao-setor.md). Decisão do responsável pela Task, Guilherme Fischer, em 2026-10-15 |

## Critérios de aceite

- [x] `GET /job-titles` responde com paginação, e `GET /roles` retorna HTTP 404.
- [ ] O filtro `sectorType` restringe o resultado ao tipo informado. *Não cumprido: o contrato deixa a base do filtro PENDENTE; o parâmetro é aceito, mas não filtra. Levado para uma Task própria (P1).*
- [x] A busca por trecho do nome retorna os cargos correspondentes, sem diferenciar maiúsculas de minúsculas.
- [ ] Uma leitura sem `structures.jobTitles.read` retorna HTTP 403 com `FORBIDDEN` e `details.requiredPermission`. *Testado só contra mock da Auth API. Levado para a TASK-AUTH-018 (P3).*
- [ ] Cadastrar, editar, ativar, inativar e excluir cargo funcionam, cada uma sob sua permissão. *O ciclo funciona; a verificação de cada permissão foi testada só contra mock da Auth API. Levada para a TASK-AUTH-018 (P3).*
- [ ] `/sectors/form-options` não devolve cargos. *Não cumprido: a rota `/sectors/form-options` ainda não existe no `org-api`, embora os setores da TASK-ORG-009 já estejam na `dev`. Levado para a TASK-ORG-015 (P2).*
- [x] Nenhum campo ou rota do módulo usa `role`, `roleIds`, `roles` ou `rolesCount`. *Verdadeiro no código existente; vale para os setores quando a TASK-ORG-009 entrar.*
- [ ] O cadastro de setor aceita `jobTitleIds` e recusa `roleIds` com HTTP 400. *Parcial: o `org-api` já recusa campo desconhecido, inclusive `roleIds`, com HTTP 400, e aceita `jobTitleIds`, mas só vazio, porque o cadastro de setores ainda usa um catálogo de cargos vazio. Levado para a TASK-ORG-015 (P2).*
- [ ] A propriedade devolve `jobTitlesCount`. *Parcial: o campo já é devolvido, mas fixo em `0`, sem fonte para a contagem. A contagem real foi levada para a TASK-ORG-010 (P4).*

As evidências dos critérios marcados estão na descrição do [SURA#54](https://github.com/SURA-Team/SURA/pull/54).

## Pendências

> **PENDENTE:** base do filtro `sectorType` de `listJobTitles`. O cargo não tem tipo de setor, e o contrato registra a pendência em `createJobTitle`: acrescentar `sectorType` ao cadastro do cargo, ou fazer o filtro considerar os setores que listam o cargo.
> - **Direção escolhida:** o responsável pela Task, Guilherme Fischer, escolheu em 2026-10-15 a primeira opção do contrato: cada cargo passa a ter o seu `sectorType`, informado no cadastro, e o filtro restringe por ele. O contrato ainda não foi alterado, e a confirmação é de Eduardo Kipper.
> - **O que destrava:** a confirmação de Eduardo Kipper, a alteração do contrato (campo `sectorType` no cargo) e a criação da Task própria do filtro (decisão P1).
> - **O que muda quando destravar:** o cargo ganha o campo `sectorType` (com migration), o cadastro e a edição o recebem, e o filtro passa a restringir o resultado, com testes unitário e de contrato; hoje o parâmetro é aceito e validado, mas não filtra.

> **PENDENTE:** formato do código do cargo. O contrato usa `CAR-0001` como exemplo e marca o formato como PENDENTE (`RN-ORG-109`). A entrega gera `CAR-NNNN` por uma `SEQUENCE` do PostgreSQL.
> - **O que destrava:** decisão sobre o padrão de identificação do projeto.
> - **O que muda quando destravar:** o prefixo e o formato em `format_job_title_code`, com a sequência preservada.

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

> **PENDENTE:** `jobTitlesCount` real da propriedade, levado para a TASK-ORG-010 (decisão P4), que ainda não cita esse critério.
> - **O que destrava:** decisão de Eduardo Kipper para incluir o critério na TASK-ORG-010.

> **PENDENTE:** repositório e branch base. A Task ainda não registra o repositório nem a branch base. Em 03/10, Eduardo indicou o repositório `SURA` com a branch base `dev`, e a entrega seguiu essa indicação.
> - **O que destrava:** registro da definição na Task.

> **PENDENTE:** a regra de exclusão de cargos em uso e as permissões por ação vêm de documentos em revisão (Regras de negócio e Matriz de permissões de Estrutura Organizacional), ainda não validados. A exclusão segue a decisão de Eduardo Kipper de 2026-10-06, registrada no contrato, e diverge da `RN-ORG-96`.
