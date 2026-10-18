---
tipo: task
status: aprovado
identificador: TASK-ORG-014
execucao: concluida
modulo: estrutura-organizacional
area: backend
atualizado_em: 2026-10-18
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-18
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/estrutura-organizacional
  - execucao/concluida
---

# TASK-ORG-014 — Ajustar o cadastro de propriedades às decisões do MVP

## Objetivo

Ajustar no serviço de Estrutura Organizacional o cadastro de propriedades entregue pela [TASK-ORG-008](task-org-008-implementar-cadastro-e-manutencao-de-propriedades.md) às decisões de campos obrigatórios, situação na criação e código interno registradas na [TASK-DOC-042](../documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md).

## Contexto

Categoria: backend. Módulo: Estrutura Organizacional.

A TASK-ORG-008 está no `dev` do `SURA-Team/SURA`, pelo PR #46 daquele repositório. Depois dela, Eduardo Kipper decidiu, em 2026-10-09 e 2026-10-13, os campos obrigatórios do cadastro, as situações aceitas na criação e o formato do código interno, e o [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml) foi atualizado pela TASK-DOC-042. O serviço difere do contrato atualizado em quatro pontos:

| Ponto | Serviço hoje | Contrato atualizado |
| --- | --- | --- |
| Responsável (`managerId`) | Opcional | Obrigatório |
| Situação (`status`) no cadastro | Opcional, com padrão `active` | Obrigatória |
| Cadastro com `status: inactive` | Aceito com a permissão `structures.properties.update`; sem ela, HTTP 403 | Recusado com HTTP 400 `VALIDATION_ERROR` |
| Código interno (`code`) | Não existe | Gerado pelo sistema, no formato `PRO-0001`, somente leitura |

Os demais campos obrigatórios e opcionais do cadastro já seguem o contrato.

## Repositório e branch

- **Repositório:** `SURA-Team/SURA`
- **Branch de trabalho:** `feature/task-org-014-ajustar-cadastro-de-propriedades`
- **Branch base:** `dev`
- **Responsável:** Eduardo Kipper

## O que deve ser feito (escopo)

- Tornar `managerId` obrigatório em `createProperty`;
- tornar `status` obrigatório em `createProperty`, aceitando somente `active` e `implementation`, e recusar qualquer outro valor com HTTP 400 `VALIDATION_ERROR`, para qualquer permissão. Retirar a regra que aceitava o cadastro já inativo com `structures.properties.update`;
- gerar o código interno `code` no cadastro, no formato `PRO-` seguido de quatro dígitos, sequencial entre as propriedades, único, permanente e nunca reutilizado. Acima de 9999, a numeração continua sem alterar os códigos anteriores (`RN-ORG-02`);
- devolver `code` em todas as respostas que trazem a propriedade, e recusar `code` na entrada do cadastro e da edição com HTTP 400;
- atribuir código às propriedades já cadastradas, sem repetir números.

## O que não deve ser feito (fora do escopo)

- Bloqueio da inativação por convites pendentes e `details.pendingInvitationsCount`, que dependem de operação ainda inexistente no contrato de Usuários, conforme a pendência da TASK-ORG-008;
- campos obrigatórios da edição (`PropertyUpdateInput`), que continuam pendentes no contrato;
- código interno do setor, tratado na [TASK-ORG-009](task-org-009-implementar-cadastro-e-manutencao-de-setores.md);
- exibição do código em tela: o código não aparece em nenhuma tela.

## Regras e referências

- [FEAT-ORG-001 — Cadastro e manutenção de propriedades](../../03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md);
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md), `RN-ORG-02`, `RN-ORG-11`, `RN-ORG-198` e `RN-ORG-199` (status: em revisão);
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), `PropertyInput`, `Property` e operação `createProperty`;
- [ADR-011 — Validação HTTP 400 segura e estrita](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md) e [ADR-019 — Respostas e erros de autorização](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md).

## Requisitos técnicos

- O código é gerado pelo servidor e não depende de dado informado pelo cliente;
- dois cadastros simultâneos não recebem o mesmo código;
- as respostas de erro seguem o ADR-011 e o catálogo do ADR-019, sem devolver o valor recebido.

## Dependências

Bloqueada por: a promoção do Contrato OpenAPI de Estrutura Organizacional atualizado pela [TASK-DOC-042](../documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md).

Desbloqueia: [TASK-ORG-012](../frontend/task-org-012-telas-de-propriedades.md), quanto aos campos obrigatórios e à situação na criação.

## Critérios de aceite

- [x] `createProperty` sem `managerId` retorna HTTP 400 com `VALIDATION_ERROR`.
- [x] `createProperty` sem `status` retorna HTTP 400 com `VALIDATION_ERROR`.
- [x] `createProperty` com `status: inactive` retorna HTTP 400 com `VALIDATION_ERROR`, mesmo para quem tem `structures.properties.update`.
- [x] `createProperty` com `status: active` ou `status: implementation` cria a propriedade com a situação informada.
- [x] A propriedade criada recebe `code` no formato `PRO-0001`, e a criada em seguida recebe o próximo número da sequência.
- [x] `createProperty` ou `updateProperty` com `code` na entrada retorna HTTP 400 com `VALIDATION_ERROR`.
- [x] `getProperty` e `listProperties` devolvem `code`.
- [x] O `code` de uma propriedade não muda na edição nem na inativação.
- [x] Depois do ajuste, todas as propriedades já cadastradas têm `code`, sem repetição.

## Pendências

Nenhuma pendência em aberto. Os critérios são verificados pelos testes `test_properties_mvp_contract.py`, `test_PropertyServiceCreateAndGet.py`, `test_PropertyDomain.py` e `test_AlembicMigrations.py` do `org-api`, na branch `feature/task-org-014-ajustar-cadastro-de-propriedades` do `SURA-Team/SURA`.
