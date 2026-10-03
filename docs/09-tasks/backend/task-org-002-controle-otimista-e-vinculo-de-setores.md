---
tipo: task
status: aprovado
identificador: TASK-ORG-002
modulo: estrutura-organizacional
area: backend
atualizado_em: 2026-09-29
aprovado_por: Eduardo Kipper
aprovado_em: 2026-09-29
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/estrutura-organizacional
---

# TASK-ORG-002 — Controle otimista e vínculo atômico de setores

## Objetivo

Implementar a presença derivada do setor, a substituição atômica dos vínculos e o controle otimista de concorrência por `ETag` e `If-Match`.

## Contexto

Módulo de Estrutura Organizacional. O [ADR-017](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md) resolve dois problemas de uma vez: a presença deixa de ser valor único e passa a ser derivada, e a substituição da lista completa de setores passa a exigir controle de concorrência.

Sem esse controle, duas telas abertas sobre a mesma propriedade descartariam silenciosamente a alteração uma da outra.

## Escopo

- Coluna de versão inteira na propriedade, incrementada em **toda** escrita, inclusive nas que alteram apenas vínculos;
- `ETag` devolvido em `GET /properties/{id}`;
- `If-Match` exigido em `PUT /properties/{id}/sectors`, `PUT /properties/{id}` e `POST /properties/{id}/inactivate`;
- substituição atômica da lista de `sectorIds`;
- `sector.presence` derivada dos vínculos, somente leitura.

## Fora do escopo

- Tratamento do `ETag` no cliente, tratado na [TASK-ORG-006](../../09-tasks/frontend/task-org-006-ajustes-do-aplicativo-de-estrutura.md);
- contrato, tratado na [TASK-DOC-022](../../09-tasks/documentacao/task-doc-022-atualizar-contrato-estrutura-organizacional.md).

## Regras e referências

- [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md);
- [ADR-019 — Respostas e erros de autorização](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md), quanto aos códigos de precondição;
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão; usar somente como contexto não validado);
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), operação `replacePropertySectors`.

## Dependências

Bloqueada por:

- [TASK-AUTH-018 — Resolver permissões em Estrutura Organizacional com cache e fail closed](task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md), porque a resposta HTTP 403 para `sectorId` não autorizado depende da resolução de permissões pela Auth API, conforme o [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md).

## Requisitos técnicos

| Situação | Resposta |
|---|---|
| `If-Match` divergente da versão atual | HTTP 412 com `PRECONDITION_FAILED` |
| `If-Match` ausente | HTTP 428 com `PRECONDITION_REQUIRED` |
| `sectorId` inexistente | HTTP 400, nada aplicado |
| `sectorId` não autorizado | HTTP 403, nada aplicado |
| `sectorIds` repetidos | Tratados como conjunto, sem erro |

- `presence` não é persistida de forma independente: é sempre calculada;
- um setor sem vínculo algum tem `presence` vazia, e isso é estado válido.

## Critérios de aceite

- [ ] `GET /properties/{id}` devolve o header `ETag`.
- [ ] `PUT /properties/{id}/sectors` sem `If-Match` retorna HTTP 428 com `PRECONDITION_REQUIRED`.
- [ ] `PUT /properties/{id}/sectors` com `If-Match` desatualizado retorna HTTP 412 com `PRECONDITION_FAILED` e nada é alterado.
- [ ] Duas atualizações concorrentes sobre a mesma propriedade: a segunda falha com 412, e a primeira permanece aplicada.
- [ ] `PUT /properties/{id}` e `POST /properties/{id}/inactivate` exigem `If-Match` com o mesmo comportamento.
- [ ] A versão da propriedade é incrementada também quando apenas os vínculos de setor mudam.
- [ ] Uma lista com `sectorId` inexistente retorna HTTP 400 e nenhum vínculo é alterado.
- [ ] Uma lista com `sectorId` repetido é aceita, e o vínculo resultante contém o setor uma única vez.
- [ ] Removido o último vínculo de um tipo, esse tipo desaparece de `sector.presence`.
- [ ] Um setor sem vínculo algum responde com `presence` vazia, e não com erro.
- [ ] Enviar `presence` na entrada retorna HTTP 400.

## Pendências

Nenhuma.
