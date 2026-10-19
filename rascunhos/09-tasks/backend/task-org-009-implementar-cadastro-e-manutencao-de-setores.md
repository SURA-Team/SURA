---
tipo: task
status: rascunho
identificador: TASK-ORG-009
execucao: concluida
modulo: estrutura-organizacional
area: backend
atualizado_em: 2026-10-19
aprovado_por: Guilherme Fischer
aprovado_em: 2026-10-19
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

A [FEAT-ORG-003 — Cadastro e manutenção de setores e relatório do setor](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-003-cadastro-e-manutencao-de-setores.md) faz parte do recorte do MVP. O relatório já está na [TASK-ORG-003](../../../docs/09-tasks/backend/task-org-003-exportacao-csv-localizada.md), e a presença derivada e o controle de concorrência, na [TASK-ORG-002](../../../docs/09-tasks/backend/task-org-002-controle-otimista-e-vinculo-de-setores.md). O detalhe, a edição e a inativação de setor entram no contrato pela [TASK-DOC-038](../../../docs/09-tasks/documentacao/task-doc-038-completar-contrato-de-estrutura-para-as-features.md).

## Repositório e branch

- **Repositório:** `SURA-Team/SURA`
- **Branch de trabalho:** `feature/task-org-009-cadastro-e-manutencao-de-setores`
- **Branch base:** `dev`

## O que deve ser feito (escopo)

- Implementar `createSector` e `listSectors` e as operações de detalhe, edição e inativação de setor definidas pela TASK-DOC-038;
- exigir no cadastro somente o nome e o tipo do setor (`RN-ORG-200`). `jobTitleIds` no cadastro é tratado na [TASK-ORG-015](../../../docs/09-tasks/backend/task-org-015-integrar-setores-tipos-de-propriedade-e-cargos.md);
- gerar o código interno `code` no cadastro, no formato `SET-` seguido de quatro dígitos, sequencial entre os setores, único, permanente e nunca reutilizado. Acima de 9999, a numeração continua sem alterar os códigos anteriores (`RN-ORG-66`). O código é somente leitura, devolvido em todas as respostas que trazem o setor e recusado na entrada com HTTP 400;
- validar a unicidade do nome sem diferenciar maiúsculas e acentos;
- criar o setor ativo, com presença vazia;
- bloquear a inativação de setor com vínculos ativos com propriedades, conforme `RN-ORG-61`;
- não alterar os cargos do catálogo nem a lista de cargos do setor quando o setor for inativado: a `RN-ORG-94`, que inativava os cargos do setor, foi descontinuada;
- emitir evento de auditoria em cadastro, edição e inativação, conforme o [ADR-008](../../../docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md);
- verificar a permissão de cada operação por meio da Auth API.

## O que não deve ser feito (fora do escopo)

- Relatório, presença derivada e controle de concorrência, tratados nas TASK-ORG-003 e TASK-ORG-002;
- vínculo de cargos ao setor, tratado na [TASK-ORG-010](../../../docs/09-tasks/backend/task-org-010-implementar-vinculo-de-cargos-ao-setor.md);
- busca e filtros, tratados na [TASK-ORG-011](../../../docs/09-tasks/backend/task-org-011-implementar-busca-na-estrutura-organizacional.md);
- reativação e histórico em tela, que não fazem parte do recorte do MVP.

## Regras e referências

- [FEAT-ORG-003 — Cadastro e manutenção de setores e relatório do setor](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-003-cadastro-e-manutencao-de-setores.md);
- [Regras de negócio de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md), `, `RN-ORG-94` (descontinuada), `RN-ORG-166` e `RN-ORG-170` (status: em revisão);
- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml);
- [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../../docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md).

## Requisitos técnicos

- A edição e a inativação exigem `If-Match`, conforme o ADR-017;
- não há exclusão de setor em produção, conforme `RN-ORG-72`;
- as respostas de erro seguem o catálogo do [ADR-019](../../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md).

## Dependências

Bloqueada por: [TASK-DOC-038 — Completar o contrato de Estrutura Organizacional para as features do MVP](../../../docs/09-tasks/documentacao/task-doc-038-completar-contrato-de-estrutura-para-as-features.md).

Desbloqueia: [TASK-ORG-013](../../../docs/09-tasks/frontend/task-org-013-telas-de-setores-e-cargos.md).

## Critérios de aceite

- [x] Um setor com nome inédito é criado ativo, com presença vazia.
- [x] Um setor com nome já existente, com outra combinação de maiúsculas ou acentos, retorna HTTP 409 com `SECTOR_ALREADY_EXISTS`.
- [x] A edição sem `If-Match` retorna HTTP 428, e com `If-Match` desatualizado, HTTP 412.
- [x] Cadastro, edição e inativação geram evento de auditoria.

As evidências dos critérios marcados estão na descrição do [SURA#53](https://github.com/SURA-Team/SURA/pull/53).

Seis critérios saíram desta Task em 2026-10-19, por decisão de Eduardo Kipper:

- o cadastro sem `name` ou sem `type` retornar HTTP 400 e sem `jobTitleIds` criar o setor passou para a [TASK-ORG-015](../../../docs/09-tasks/backend/task-org-015-integrar-setores-tipos-de-propriedade-e-cargos.md), que já trata o catálogo de cargos no cadastro de setor (decisão P3). O HTTP 400 sem `name` ou sem `type` já é atendido no código, por `test_SectorInputExigeOsCamposObrigatoriosDoContrato`;
- o setor criado receber `code` no formato `SET-0001`, sequencial, e o `code` enviado na entrada retornar HTTP 400 passaram para a [TASK-ORG-019](../../../docs/09-tasks/backend/task-org-019-gerar-codigo-interno-do-setor.md), criada para o código interno do setor (decisão P2);
- o detalhe do setor devolver as propriedades em que ele está ativo, a inativação de setor com vínculo ativo ser recusada e os cargos manterem a situação ao inativar o setor passaram para a TASK-ORG-015, que deriva `presence` e `propertiesCount` de `property_type_sectors`, bloqueia a inativação com `SECTOR_HAS_LINKED_USERS` e retira a inativação dos cargos (decisão P1).

O cadastro, o detalhe, a edição, a listagem e a inativação de setores funcionam na `dev`. Hoje o detalhe devolve `presence` e `propertiesCount` sem vínculo real, a inativação não é bloqueada por vínculos e ainda inativa os cargos do setor, e o setor não tem `code`.

## Pendências

Os campos obrigatórios e o código interno do setor foram decididos por Eduardo Kipper em 2026-10-09 e estão registrados na [TASK-DOC-042](../../../docs/09-tasks/documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md).

| # | Decisão |
|---|---|
| P1 | **Decidida:** os vínculos reais, as propriedades no detalhe do setor e a manutenção dos cargos na inativação passam para a TASK-ORG-015, sem mudar o escopo dela. Decisão de Eduardo Kipper em 2026-10-19 |
| P2 | **Decidida:** o código interno do setor (`RN-ORG-66`) passa para a nova TASK-ORG-019, no modelo da [TASK-ORG-014](../../../docs/09-tasks/backend/task-org-014-ajustar-cadastro-de-propriedades-as-decisoes-do-mvp.md). Decisão de Eduardo Kipper em 2026-10-19 |
| P3 | **Decidida:** `jobTitleIds` no cadastro de setor fica só na TASK-ORG-015; esta Task e a TASK-ORG-010 apenas remetem a ela. Decisão de Eduardo Kipper em 2026-10-19 |
| P4 | **Decidida:** a Task é concluída agora, com os critérios atendidos marcados e os demais registrados como transferidos. Decisão de Eduardo Kipper em 2026-10-19 |

> **PENDENTE:** texto do critério do detalhe do setor. A TASK-ORG-009 pedia que o detalhe devolvesse "as propriedades em que ele está ativo", e a TASK-ORG-015 entrega os tipos de propriedade em `presence` e a contagem em `propertiesCount`, conforme o [ADR-017](../../../docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md), que vincula o setor ao tipo de propriedade.
> - **O que destrava:** Eduardo Kipper confirmar que a entrega da TASK-ORG-015 cobre o critério, ou ajustar o texto dele.

> **PENDENTE:** verificação das permissões dos setores contra a Auth API real. As operações de setor foram testadas só com permissões simuladas.
> - **O que destrava:** a [TASK-AUTH-018](../../../docs/09-tasks/backend/task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md) concluída.
