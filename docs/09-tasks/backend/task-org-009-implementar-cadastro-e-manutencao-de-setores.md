---
tipo: task
status: aprovado
identificador: TASK-ORG-009
execucao:
modulo: estrutura-organizacional
area: backend
atualizado_em: 2026-10-16
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-16
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/estrutura-organizacional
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
- exigir no cadastro somente o nome e o tipo do setor (`RN-ORG-200`). O cadastro não aceita cargos: `jobTitleIds`, como qualquer campo desconhecido, retorna HTTP 400 com `VALIDATION_ERROR`, e o setor nasce sem cargos. A lista de cargos do setor é mantida só por `PUT /sectors/{id}/job-titles`, em Vínculos → Setores, por decisão de Eduardo Kipper de 2026-10-09, registrada na [TASK-DOC-043](../documentacao/task-doc-043-documentar-o-menu-de-vinculos.md);
- gerar o código interno `code` no cadastro, no formato `SET-` seguido de quatro dígitos, sequencial entre os setores, único, permanente e nunca reutilizado. Acima de 9999, a numeração continua sem alterar os códigos anteriores (`RN-ORG-66`). O código é somente leitura, devolvido em todas as respostas que trazem o setor e recusado na entrada com HTTP 400;
- validar a unicidade do nome sem diferenciar maiúsculas e acentos;
- criar o setor ativo, com presença vazia;
- bloquear a inativação de setor com vínculos ativos com propriedades, conforme `RN-ORG-61`;
- não alterar os cargos do catálogo nem a lista de cargos do setor quando o setor for inativado: a `RN-ORG-94`, que inativava os cargos do setor, foi descontinuada;
- emitir evento de auditoria em cadastro, edição e inativação, conforme o [ADR-008](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md);
- verificar a permissão de cada operação por meio da Auth API.

## O que não deve ser feito (fora do escopo)

- Relatório, presença derivada e controle de concorrência, tratados nas TASK-ORG-003 e TASK-ORG-002;
- vínculo de cargos ao setor, tratado na [TASK-ORG-010](task-org-010-implementar-vinculo-de-cargos-ao-setor.md);
- busca e filtros, tratados na [TASK-ORG-011](task-org-011-implementar-busca-na-estrutura-organizacional.md);
- reativação e histórico em tela, que não fazem parte do recorte do MVP.

## Regras e referências

- [FEAT-ORG-003 — Cadastro e manutenção de setores e relatório do setor](../../03-modulos/estrutura-organizacional/features/feat-org-003-cadastro-e-manutencao-de-setores.md);
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md), `, `RN-ORG-94` (descontinuada), `RN-ORG-166` e `RN-ORG-170` (status: em revisão);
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

- [ ] Um setor com nome inédito é criado ativo, com presença vazia.
- [ ] `createSector` sem `name` ou sem `type` retorna HTTP 400 com `VALIDATION_ERROR`.
- [ ] `createSector` com `jobTitleIds` retorna HTTP 400 com `VALIDATION_ERROR`, e o setor criado não tem cargos.
- [ ] O setor criado recebe `code` no formato `SET-0001`, e o criado em seguida recebe o próximo número da sequência.
- [ ] `code` enviado na entrada do cadastro ou da edição retorna HTTP 400 com `VALIDATION_ERROR`.
- [ ] Um setor com nome já existente, com outra combinação de maiúsculas ou acentos, retorna HTTP 409 com `SECTOR_ALREADY_EXISTS`.
- [ ] O detalhe do setor devolve as propriedades em que ele está ativo.
- [ ] A edição sem `If-Match` retorna HTTP 428, e com `If-Match` desatualizado, HTTP 412.
- [ ] A inativação de setor com vínculo ativo é recusada.
- [ ] Ao inativar um setor, seus cargos continuam com a mesma situação no catálogo e a lista de cargos do setor não muda.
- [ ] Cadastro, edição e inativação geram evento de auditoria.

## Pendências

Os campos obrigatórios e o código interno do setor foram decididos por Eduardo Kipper em 2026-10-09 e estão registrados na [TASK-DOC-042](../documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md). A retirada de `jobTitleIds` do cadastro foi decidida em 2026-10-09 e registrada na TASK-DOC-043.

Não há pendências.
