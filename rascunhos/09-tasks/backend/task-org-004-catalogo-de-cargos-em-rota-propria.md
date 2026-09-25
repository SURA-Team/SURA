---
tipo: task
status: rascunho
identificador: TASK-ORG-004
modulo: estrutura-organizacional
area: backend
atualizado_em: 2026-09-23
aprovado_por:
aprovado_em:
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
- [Matriz de permissões de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/matriz-de-permissoes.md);
- [Regras de negócio de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md), quanto à relação entre cargo e tipo de setor.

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

## Critérios de aceite

- [ ] `GET /job-titles` responde com paginação, e `GET /roles` retorna HTTP 404.
- [ ] O filtro `sectorType` restringe o resultado ao tipo informado.
- [ ] A busca por trecho do nome retorna os cargos correspondentes, sem diferenciar maiúsculas de minúsculas.
- [ ] Uma leitura sem `structures.jobTitles.read` retorna HTTP 403 com `FORBIDDEN` e `details.requiredPermission`.
- [ ] Cadastrar, editar, ativar, inativar e excluir cargo funcionam, cada uma sob sua permissão.
- [ ] `/sectors/form-options` não devolve cargos.
- [ ] Nenhum campo ou rota do módulo usa `role`, `roleIds`, `roles` ou `rolesCount`.
- [ ] O cadastro de setor aceita `jobTitleIds` e recusa `roleIds` com HTTP 400.
- [ ] A propriedade devolve `jobTitlesCount`.

## Pendências

Nenhuma.

---

**Área:** [Backend](../../../docs/00-governanca/areas/area-backend.md) · **Módulo:** [Estrutura Organizacional](../../../docs/00-governanca/areas/modulo-estrutura-organizacional.md)
