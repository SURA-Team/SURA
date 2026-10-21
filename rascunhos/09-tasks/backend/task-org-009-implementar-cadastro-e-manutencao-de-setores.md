---
tipo: task
status: rascunho
identificador: TASK-ORG-009
execucao: concluida
modulo: estrutura-organizacional
area: backend
atualizado_em: 2026-10-21
aprovado_por: Guilherme Fischer
aprovado_em: 2026-10-21
tags:
  - tipo/task
  - status/rascunho
  - area/backend
  - modulo/estrutura-organizacional
  - execucao/concluida
---

# TASK-ORG-009 — Implementar o cadastro e a manutenção de setores

## Objetivo

Implementar no serviço de Estrutura Organizacional o cadastro, o detalhe, a edição, a listagem e a inativação de setores, conforme a FEAT-ORG-003.

## Contexto

Categoria: backend. Módulo: Estrutura Organizacional.

A [FEAT-ORG-003 — Cadastro e manutenção de setores e relatório do setor](../../03-modulos/estrutura-organizacional/features/feat-org-003-cadastro-e-manutencao-de-setores.md) faz parte do recorte do MVP. O relatório já está na [TASK-ORG-003](task-org-003-exportacao-csv-localizada.md), e a presença derivada e o controle de concorrência, na [TASK-ORG-002](task-org-002-controle-otimista-e-vinculo-de-setores.md). O detalhe, a edição e a inativação de setor entram no contrato pela [TASK-DOC-038](../documentacao/task-doc-038-completar-contrato-de-estrutura-para-as-features.md).

## Repositório e branch

- **Repositório:** `SURA-Team/SURA`
- **Branch de trabalho:** `feature/task-org-009-cadastro-e-manutencao-de-setores`
- **Branch base:** `dev`

## O que deve ser feito (escopo)

- Implementar `createSector` e `listSectors` e as operações de detalhe, edição e inativação de setor definidas pela TASK-DOC-038;
- exigir no cadastro somente o nome e o tipo do setor (`RN-ORG-200`);
- validar a unicidade do nome sem diferenciar maiúsculas e acentos;
- criar o setor ativo, com presença vazia;
- emitir evento de auditoria em cadastro, edição e inativação, conforme o [ADR-008](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md);
- verificar a permissão de cada operação por meio da Auth API.

## O que não deve ser feito (fora do escopo)

- Relatório, presença derivada e controle de concorrência, tratados nas TASK-ORG-003 e TASK-ORG-002;
- vínculo de cargos ao setor, tratado na [TASK-ORG-010](task-org-010-implementar-vinculo-de-cargos-ao-setor.md);
- busca e filtros, tratados na [TASK-ORG-011](task-org-011-implementar-busca-na-estrutura-organizacional.md);
- reativação e histórico em tela, que não fazem parte do recorte do MVP;
- a retirada de `jobTitleIds` do cadastro de setor, tratada na [TASK-ORG-021 — Retirar os cargos do cadastro de setor no `org-api`](task-org-021-retirar-cargos-do-cadastro-de-setor.md) (decisão P3);
- o código interno `code` do setor (`RN-ORG-66`), transferido para a [TASK-ORG-019](task-org-019-gerar-codigo-interno-do-setor.md) (decisão P2);
- o bloqueio da inativação de setor com vínculos ativos com propriedades (`RN-ORG-61`) e a manutenção dos cargos do catálogo e da lista de cargos do setor na inativação (`RN-ORG-94`, descontinuada), transferidos para a [TASK-ORG-015](task-org-015-integrar-setores-tipos-de-propriedade-e-cargos.md) (decisão P1).

## Regras e referências

- [FEAT-ORG-003 — Cadastro e manutenção de setores e relatório do setor](../../03-modulos/estrutura-organizacional/features/feat-org-003-cadastro-e-manutencao-de-setores.md);
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md), `RN-ORG-61`, `RN-ORG-66`, `RN-ORG-94` (descontinuada), `RN-ORG-166`, `RN-ORG-170` e `RN-ORG-200` (status: em revisão);
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml);
- [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md).

## Requisitos técnicos

- A edição e a inativação exigem `If-Match`, conforme o ADR-017;
- não há exclusão de setor em produção, conforme `RN-ORG-72`;
- as respostas de erro seguem o catálogo do [ADR-019](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md).

## Dependências

Bloqueada por: [TASK-DOC-038 — Completar o contrato de Estrutura Organizacional para as features do MVP](../documentacao/task-doc-038-completar-contrato-de-estrutura-para-as-features.md).

Desbloqueia: [TASK-ORG-013](../frontend/task-org-013-telas-de-setores-e-cargos.md).

## Critérios de aceite

- [x] Um setor com nome inédito é criado ativo, com presença vazia.
- [x] `createSector` sem `name` ou sem `type` retorna HTTP 400 com `VALIDATION_ERROR`.
- [x] Um setor com nome já existente, com outra combinação de maiúsculas ou acentos, retorna HTTP 409 com `SECTOR_ALREADY_EXISTS`.
- [x] A edição sem `If-Match` retorna HTTP 428, e com `If-Match` desatualizado, HTTP 412.
- [x] Cadastro, edição e inativação geram evento de auditoria.

As evidências dos critérios marcados são os testes do `org-api` na `dev`, listados na descrição do pull request #117 do `docs-sura`. O critério do HTTP 400 sem `name` ou sem `type` é atendido pelo schema, verificado por `test_SectorInputExigeOsCamposObrigatoriosDoContrato`, e pelo tratamento de validação de `api/errors.py`, que converte a recusa do schema em HTTP 400 com `VALIDATION_ERROR`, verificado por `test_CadastroComCampoDesconhecidoRetorna400`. Não há teste HTTP específico do cadastro de setor sem `name` ou sem `type`.

O critério do cadastro foi dividido em 2026-10-21, na revisão do PR #117 do `docs-sura`: a metade do HTTP 400 sem `name` ou sem `type` fica nesta Task, e a metade do cadastro sem `jobTitleIds` passou para a TASK-ORG-021, cujo critério de criar o setor só com o nome e o tipo a cobre (decisão P3).

Cinco critérios saíram desta Task em 2026-10-19, por decisão de Eduardo Kipper:

- o setor criado receber `code` no formato `SET-0001`, sequencial, e o `code` enviado na entrada retornar HTTP 400 passaram para a [TASK-ORG-019](task-org-019-gerar-codigo-interno-do-setor.md), criada para o código interno do setor (decisão P2);
- o detalhe do setor devolver as propriedades em que ele está ativo, a inativação de setor com vínculo ativo ser recusada e os cargos manterem a situação ao inativar o setor passaram para a TASK-ORG-015, que deriva `presence` e `propertiesCount` de `property_type_sectors`, bloqueia a inativação com `SECTOR_HAS_LINKED_USERS` e retira a inativação dos cargos (decisão P1).

O cadastro, o detalhe, a edição, a listagem e a inativação de setores funcionam na `dev`. Os itens transferidos para a TASK-ORG-015 estão no PR #77 do `SURA-Team/SURA`, em revisão, e o código interno do setor aguarda a TASK-ORG-019.

## Pendências

Os campos obrigatórios e o código interno do setor foram decididos por Eduardo Kipper em 2026-10-09 e estão registrados na [TASK-DOC-042](../documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md).

| # | Decisão |
|---|---|
| P1 | **Decidida:** os vínculos reais, as propriedades no detalhe do setor e a manutenção dos cargos na inativação passam para a TASK-ORG-015, sem mudar o escopo dela. Decisão de Eduardo Kipper em 2026-10-19 |
| P2 | **Decidida:** o código interno do setor (`RN-ORG-66`) passa para a nova TASK-ORG-019, no modelo da [TASK-ORG-014](task-org-014-ajustar-cadastro-de-propriedades-as-decisoes-do-mvp.md). Decisão de Eduardo Kipper em 2026-10-19 |
| P3 | **Decidida:** `jobTitleIds` sai do cadastro de setor pela [TASK-ORG-021 — Retirar os cargos do cadastro de setor no `org-api`](task-org-021-retirar-cargos-do-cadastro-de-setor.md), aprovada por Eduardo Kipper em 2026-10-21 e levada à `main` pelo pull request #92 do `docs-sura` (TASK-DOC-043). Substitui a decisão de 2026-10-19, que deixava o campo na TASK-ORG-015 |
| P4 | **Decidida:** a Task é concluída agora, com os critérios atendidos marcados e os demais registrados como transferidos. Decisão de Eduardo Kipper em 2026-10-19 |

> **PENDENTE:** texto do critério do detalhe do setor. A TASK-ORG-009 pedia que o detalhe devolvesse "as propriedades em que ele está ativo", e a TASK-ORG-015 entrega os tipos de propriedade em `presence` e a contagem em `propertiesCount`, conforme o [ADR-017](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md), que vincula o setor ao tipo de propriedade.
> - **O que destrava:** Eduardo Kipper confirmar que a entrega da TASK-ORG-015 cobre o critério, ou ajustar o texto dele.

> **PENDENTE:** verificação do HTTP 403 das operações de setor contra a Auth API real. As operações de setor foram testadas com permissões simuladas e, com permissão concedida, contra a Auth API e o Serviço de Usuários reais na verificação ponta a ponta da TASK-ORG-015 e da TASK-ORG-010; a recusa sem permissão ainda não foi verificada contra eles.
> - **Situação:** destravada, porque a [TASK-AUTH-018](task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md) está concluída na `main`.
> - **Quem verifica:** Guilherme Fischer, responsável por esta Task, pelo script `scripts/verificar_permissoes_estrutura.py`, usado na verificação da TASK-ORG-002 e da TASK-ORG-004. O script ainda não está na `dev` do `SURA-Team/SURA`: existe só na branch `claude/open-tasks-pending-reviews-4rdlhi`, sem pull request.
