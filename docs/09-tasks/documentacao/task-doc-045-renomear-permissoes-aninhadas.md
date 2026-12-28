---
tipo: task
status: aprovado
identificador: TASK-DOC-045
execucao: concluida
modulo: estrutura-organizacional
area: documentacao
atualizado_em: 2026-10-20
aprovado_por: Guilherme Fischer
aprovado_em: 2026-10-20
tags:
  - tipo/task
  - status/aprovado
  - execucao/concluida
  - area/documentacao
  - modulo/estrutura-organizacional
---

# TASK-DOC-045 — Renomear as permissões de recurso aninhado para três partes

## Objetivo

Trocar no acervo os dois códigos de permissão de quatro partes da Estrutura Organizacional pelos nomes de três partes decididos por Eduardo Kipper em 2026-10-20, e registrar a regra de nome para recursos aninhados.

## Contexto

Categoria: documentação. Módulo: Estrutura Organizacional.

O schema `PermissionCode` do [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml) aceita somente códigos de três partes, `<serviço>.<recurso>.<ação>`. O [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) diz que o formato do código pertence a esse contrato. Duas permissões da Estrutura Organizacional têm quatro partes e, por isso, não podem ser registradas pelo `registerPermissionCatalog`: no ambiente real, nenhum usuário as recebe, e as operações que as exigem respondem HTTP 403 para todos.

Em 2026-10-20, Eduardo Kipper decidiu manter o formato de três partes e renomear as duas permissões:

| Nome atual | Nome novo | Operações |
| --- | --- | --- |
| `structures.propertyTypes.sectors.update` | `structures.propertyTypeSectors.update` | `replacePropertyTypeSectors` (`PUT /property-types/{type}/sectors`) |
| `structures.sectors.jobTitles.update` | `structures.sectorJobTitles.update` | `replaceSectorJobTitles` (`PUT /sectors/{sectorId}/job-titles`) |

Para recursos aninhados, a regra passa a ser a mesma: o recurso recebe um nome composto em camelCase, sem quarta parte.

A [TASK-ORG-002 — Controle otimista e vínculo atômico de setores](../../09-tasks/backend/task-org-002-controle-otimista-e-vinculo-de-setores.md) e a [TASK-DOC-038 — Completar o contrato de Estrutura Organizacional para as features do MVP](../../09-tasks/documentacao/task-doc-038-completar-contrato-de-estrutura-para-as-features.md) estão concluídas e mantêm o nome antigo como registro histórico, por decisão de Guilherme Fischer em 2026-10-20, a quem Eduardo Kipper deixou a escolha.

A troca do nome no código do `org-api` acontece no repositório `SURA-Team/SURA`, em PR próprio que cita esta Task, e recebe merge depois desta.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-045-renomear-permissoes-aninhadas`
- **Branch base:** `main`

## O que deve ser feito (escopo)

- No [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md), trocar `structures.propertyTypes.sectors.update` por `structures.propertyTypeSectors.update` na seção "Permissões" e nas consequências, registrando a revisão de 2026-10-20;
- no [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), trocar o `x-sura-permissao` de `replacePropertyTypeSectors` e de `replaceSectorJobTitles` pelos nomes novos;
- na [Especificação de UX/UI de Estrutura Organizacional](../../05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), trocar os dois nomes onde aparecem;
- na [Matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md), trocar os dois nomes onde aparecem;
- no schema `PermissionCode` do [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), registrar na descrição a regra de nome para recursos aninhados, sem alterar o `pattern`.

## O que não deve ser feito (fora do escopo)

- Alterar a TASK-ORG-002 e a TASK-DOC-038, que mantêm o nome antigo como registro histórico;
- alterar o `pattern` de `PermissionCode`, que continua com exatamente três partes;
- alterar o código do `org-api` ou do Serviço de Usuários, feito no repositório `SURA-Team/SURA`.

## Regras e referências

- [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md);
- [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md);
- [Convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md).

## Dependências

Bloqueada por: nenhuma.

Desbloqueia: a troca do nome no `org-api` e o registro do catálogo de permissões da Estrutura Organizacional no Serviço de Usuários, de que dependem a [TASK-ORG-010 — Implementar o vínculo de cargos ao setor](../../09-tasks/backend/task-org-010-implementar-vinculo-de-cargos-ao-setor.md) e a verificação do HTTP 403 da TASK-ORG-002 e da TASK-ORG-004 no ambiente real.

## Entregáveis

ADR-017, Contrato OpenAPI de Estrutura Organizacional, Especificação de UX/UI de Estrutura Organizacional e Contrato OpenAPI de Usuários atualizados em `rascunhos/`, espelhando o caminho de destino, e a Matriz de permissões de Estrutura Organizacional, `em-revisao`, editada no lugar.

## Critérios de aceite

- [x] O ADR-017 exige `structures.propertyTypeSectors.update` em `PUT /property-types/{type}/sectors`, e `structures.propertyTypes.sectors.update` não aparece mais nele.
- [x] No Contrato OpenAPI de Estrutura Organizacional, `replacePropertyTypeSectors` declara `x-sura-permissao: structures.propertyTypeSectors.update`, e `replaceSectorJobTitles` declara `x-sura-permissao: structures.sectorJobTitles.update`.
- [x] Os nomes `structures.propertyTypes.sectors.update` e `structures.sectors.jobTitles.update` não aparecem mais no ADR-017, nos dois contratos, na Especificação de UX/UI e na Matriz de permissões de Estrutura Organizacional.
- [x] A descrição de `PermissionCode` registra que um recurso aninhado recebe nome composto em camelCase, sem quarta parte, e o `pattern` continua aceitando exatamente três partes.
- [x] A TASK-ORG-002 e a TASK-DOC-038 não são alteradas.
- [x] Os dois contratos passam em `npx @redocly/cli lint`.

## Registro de conclusão

Executada em 2026-10-20, na branch `docs/task-doc-045-renomear-permissoes-aninhadas`, com as decisões de Eduardo Kipper da mesma data:

- o [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md) exige `structures.propertyTypeSectors.update` em `PUT /property-types/{type}/sectors` e registra a revisão de 2026-10-20 no campo "Revisão" e na seção "Permissões";
- o [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml) declara `x-sura-permissao: structures.propertyTypeSectors.update` em `replacePropertyTypeSectors` e `x-sura-permissao: structures.sectorJobTitles.update` em `replaceSectorJobTitles`;
- a [Especificação de UX/UI de Estrutura Organizacional](../../05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md) e a [Matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md) usam os nomes novos; a Matriz, `em-revisao`, foi editada no lugar e cita esta Task como fonte do nome;
- a descrição de `PermissionCode`, no [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), registra a regra do recurso aninhado; o `pattern` não mudou;
- a busca pelos dois nomes antigos em `docs/` só os encontra na TASK-ORG-002, na TASK-DOC-038 e nesta Task;
- `npx @redocly/cli lint` (versão 2.58.2) valida os dois contratos sem erros nem avisos.

A troca do nome no `org-api` está na branch `feature/renomear-permissoes-aninhadas` do `SURA-Team/SURA`. Com ela, a verificação do HTTP 403 da TASK-ORG-002 e da TASK-ORG-004 contra os serviços reais registrou o catálogo inteiro e passou nos 21 cenários.

## Pendências

> **PENDENTE:** o PR [SURA-Team/docs-sura#92](https://github.com/SURA-Team/docs-sura/pull/92), da TASK-DOC-043, ainda aberto, altera os mesmos documentos e acrescenta os nomes antigos à FEAT-ORG-008, à Matriz de permissões e à Especificação de UX/UI. O PR que receber merge por último precisa trocar os nomes também nesses trechos.
