---
tipo: task
status: rascunho
identificador: TASK-ORG-019
execucao: concluida
modulo: estrutura-organizacional
area: backend
atualizado_em: 2026-10-22
aprovado_por: Guilherme Fischer
aprovado_em: 2026-10-22
tags:
  - tipo/task
  - status/rascunho
  - area/backend
  - modulo/estrutura-organizacional
  - execucao/concluida
---

# TASK-ORG-019 — Gerar o código interno do setor

## Objetivo

Gerar no serviço de Estrutura Organizacional o código interno do setor (`code`), no formato `SET-0001`, conforme a `RN-ORG-66` e o [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml).

## Contexto

Categoria: backend. Módulo: Estrutura Organizacional.

O cadastro de setores foi entregue pela [TASK-ORG-009](task-org-009-implementar-cadastro-e-manutencao-de-setores.md), no PR #53 do `SURA-Team/SURA`, sem o código interno. O código foi decidido por Eduardo Kipper em 2026-10-09, na `RN-ORG-66`, registrada na [TASK-DOC-042](../documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md), e o contrato já o define no schema `Sector`.

Os dois critérios do código saíram da TASK-ORG-009 e vieram para esta Task, por decisão de Eduardo Kipper em 2026-10-19. A Task segue o modelo da [TASK-ORG-014](task-org-014-ajustar-cadastro-de-propriedades-as-decisoes-do-mvp.md), que fez o mesmo para o código da propriedade (`PRO-0001`).

## Repositório e branch

- **Repositório:** `SURA-Team/SURA`
- **Branch de trabalho:** `feature/task-org-019-gerar-codigo-interno-do-setor`
- **Branch base:** `dev`
- **Responsável:** Guilherme Fischer

## O que deve ser feito (escopo)

- Gerar o código interno `code` no cadastro do setor, no formato `SET-` seguido de quatro dígitos, sequencial entre os setores, único, permanente e nunca reutilizado. Acima de 9999, a numeração continua sem alterar os códigos anteriores (`RN-ORG-66`);
- devolver `code` em todas as respostas que trazem o setor;
- recusar `code` na entrada do cadastro e da edição do setor com HTTP 400;
- atribuir código aos setores já cadastrados, sem repetir números. A ordem dessa atribuição está em Pendências.

## O que não deve ser feito (fora do escopo)

- Código interno da propriedade, tratado na TASK-ORG-014, e do cargo, tratado na [TASK-ORG-004](task-org-004-catalogo-de-cargos-em-rota-propria.md);
- demais campos do cadastro do setor, entregues pela TASK-ORG-009, e a retirada de `jobTitleIds` do cadastro, tratada na [TASK-ORG-021 — Retirar os cargos do cadastro de setor no `org-api`](task-org-021-retirar-cargos-do-cadastro-de-setor.md);
- exibição do código em tela.

## Regras e referências

- [FEAT-ORG-003 — Cadastro e manutenção de setores e relatório do setor](../../03-modulos/estrutura-organizacional/features/feat-org-003-cadastro-e-manutencao-de-setores.md);
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md), `RN-ORG-66` (status: em revisão);
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), schemas `Sector` e `SectorInput` e operações `createSector`, `getSector`, `listSectors` e `updateSector`;
- [ADR-011 — Validação HTTP 400 segura e estrita](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md) e [ADR-019 — Respostas e erros de autorização](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md).

## Requisitos técnicos

- O código é gerado pelo servidor e não depende de dado informado pelo cliente;
- dois cadastros simultâneos não recebem o mesmo código;
- as respostas de erro seguem o ADR-011 e o catálogo do ADR-019, sem devolver o valor recebido;
- a migration parte da head vigente do Alembic na `dev`, sem criar uma segunda head.

## Dependências

Bloqueada por: [TASK-ORG-015](task-org-015-integrar-setores-tipos-de-propriedade-e-cargos.md), somente pela migration. O contrato já define o código, e o cadastro de setores já está na `dev`.

Coordenação: a [TASK-ORG-015](task-org-015-integrar-setores-tipos-de-propriedade-e-cargos.md) altera as mesmas operações (`createSector`, `updateSector` e `SectorInput`) e também cria migration. Esta Task parte da `dev` depois do merge da TASK-ORG-015, ou parte da head que a TASK-ORG-015 criar, para a `dev` não ficar com duas heads do Alembic.

Desbloqueia: nenhuma Task.

## Critérios de aceite

- [x] O setor criado recebe `code` no formato `SET-0001`, e o criado em seguida recebe o próximo número da sequência.
- [x] `code` enviado na entrada do cadastro ou da edição retorna HTTP 400 com `VALIDATION_ERROR`.
- [x] `createSector`, `getSector`, `listSectors` e `updateSector` devolvem `code`.
- [x] O `code` de um setor não muda na edição nem na inativação.
- [x] Depois do ajuste, todos os setores já cadastrados têm `code`, sem repetição.

As evidências dos critérios marcados estão na descrição do [SURA-Team/SURA#89](https://github.com/SURA-Team/SURA/pull/89).

## Pendências

> **PENDENTE:** ordem da atribuição de código aos setores já cadastrados. O critério só exige que não haja repetição.
> - **Referência:** a TASK-ORG-014, que fez o mesmo para as propriedades, não registrou a ordem; a implementação dela, no `SURA-Team/SURA`, numerou as propriedades na ordem do cadastro.
> - **Implementação:** a migration `20261022_org019a` numera os setores já cadastrados na ordem do cadastro (`created_at` e, no empate, `id`), como a TASK-ORG-014 fez com as propriedades.
> - **O que destrava:** o responsável pela Task registrar se a ordem importa e, se importar, qual é.
