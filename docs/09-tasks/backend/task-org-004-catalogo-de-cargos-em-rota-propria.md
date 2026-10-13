---
tipo: task
status: aprovado
identificador: TASK-ORG-004
modulo: estrutura-organizacional
area: backend
atualizado_em: 2026-10-13
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-13
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/estrutura-organizacional
---

# TASK-ORG-004 — Catálogo de cargos em rota própria com ciclo completo

## Objetivo

Expor o catálogo de cargos em `/job-titles`, com consulta, cadastro, edição, ativação, inativação e exclusão, e concluir a renomeação de `role` para `jobTitle`.

## Contexto

Módulo de Estrutura Organizacional. O [ADR-020](../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md) tira os cargos de `/sectors/form-options` e reserva o termo `role` ao papel de autorização.

A renomeação é mudança de contrato público e alcança quatro elementos: a rota, os identificadores no cadastro do setor, os cargos resolvidos e a contagem na propriedade.

## Escopo

- `GET /job-titles` com filtro opcional `sectorType`, paginação, ordenação e busca;
- cadastro, edição, ativação, inativação e exclusão de cargo;
- renomear `roleIds` para `jobTitleIds`, `roles` para `jobTitles` e `rolesCount` para `jobTitlesCount`;
- remover os cargos de `/sectors/form-options`, mantendo ali apenas os valores próprios do setor;
- aplicar as permissões por ação.

## Fora do escopo

- Papéis de autorização, que pertencem ao [ADR-013](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md) e usam `role`;
- ajustes no aplicativo, tratados na [TASK-ORG-006](../../09-tasks/frontend/task-org-006-ajustes-do-aplicativo-de-estrutura.md);
- glossário, tratado na [TASK-DOC-023](../../09-tasks/documentacao/task-doc-023-criar-glossario-do-vault.md).

## Regras e referências

- [ADR-020 — Catálogo de cargos em rota própria](../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md);
- [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), que dá a propriedade do catálogo a este módulo;
- [Matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md) (status: em revisão; não constitui decisão aprovada);
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão), quanto à relação entre cargo e tipo de setor; usar somente como contexto não validado.

## Dependências

Bloqueada por:

- [TASK-AUTH-018 — Resolver permissões em Estrutura Organizacional com cache e fail closed](task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md), porque as permissões por ação, inclusive `structures.jobTitles.read`, dependem da resolução de permissões pela Auth API, conforme o ADR-007.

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
- só pode ser excluído o cargo que nunca entrou em uso: o que consta da lista de cargos de algum setor ou tem ocupantes é recusado com HTTP 409 `JOB_TITLE_IN_USE` (`RN-ORG-96`).

Formato do código e ausência de controle otimista decididos por Eduardo Kipper em 2026-10-09, registrados na [TASK-DOC-042](../documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md).

## Critérios de aceite

- [ ] `GET /job-titles` responde com paginação, e `GET /roles` retorna HTTP 404.
- [ ] O filtro `sectorType` restringe o resultado ao tipo informado.
- [ ] A busca por trecho do nome retorna os cargos correspondentes, sem diferenciar maiúsculas de minúsculas.
- [ ] Uma leitura sem `structures.jobTitles.read` retorna HTTP 403 com `FORBIDDEN` e `details.requiredPermission`.
- [ ] Cadastrar, editar, ativar, inativar e excluir cargo funcionam, cada uma sob sua permissão.
- [ ] O cargo cadastrado recebe `code` no formato `CAR-0001`, sequencial, e um `code` enviado na entrada é recusado com HTTP 400.
- [ ] A exclusão de cargo que consta da lista de cargos de algum setor ou tem ocupantes retorna HTTP 409 com `JOB_TITLE_IN_USE`.
- [ ] `/sectors/form-options` não devolve cargos.
- [ ] Nenhum campo ou rota do módulo usa `role`, `roleIds`, `roles` ou `rolesCount`.
- [ ] O cadastro de setor aceita `jobTitleIds` e recusa `roleIds` com HTTP 400.
- [ ] A propriedade devolve `jobTitlesCount`.

## Pendências

Nenhuma.
