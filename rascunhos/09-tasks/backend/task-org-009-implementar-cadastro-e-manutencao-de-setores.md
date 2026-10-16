---
tipo: task
status: rascunho
identificador: TASK-ORG-009
execucao:
modulo: estrutura-organizacional
area: backend
atualizado_em: 2026-10-16
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - area/backend
  - modulo/estrutura-organizacional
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
- exigir no cadastro somente o nome e o tipo do setor (`RN-ORG-200`). `jobTitleIds` é opcional; a retirada do campo do cadastro é tratada na [TASK-DOC-043](../../../docs/09-tasks/documentacao/task-doc-043-documentar-o-menu-de-vinculos.md);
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
- [ ] `createSector` sem `name` ou sem `type` retorna HTTP 400 com `VALIDATION_ERROR`, e sem `jobTitleIds` cria o setor.
- [ ] O setor criado recebe `code` no formato `SET-0001`, e o criado em seguida recebe o próximo número da sequência.
- [ ] `code` enviado na entrada do cadastro ou da edição retorna HTTP 400 com `VALIDATION_ERROR`.
- [x] Um setor com nome já existente, com outra combinação de maiúsculas ou acentos, retorna HTTP 409 com `SECTOR_ALREADY_EXISTS`.
- [ ] O detalhe do setor devolve as propriedades em que ele está ativo.
- [x] A edição sem `If-Match` retorna HTTP 428, e com `If-Match` desatualizado, HTTP 412.
- [ ] A inativação de setor com vínculo ativo é recusada.
- [ ] Ao inativar um setor, seus cargos continuam com a mesma situação no catálogo e a lista de cargos do setor não muda.
- [x] Cadastro, edição e inativação geram evento de auditoria.

## Pendências

Os campos obrigatórios e o código interno do setor foram decididos por Eduardo Kipper em 2026-10-09 e estão registrados na [TASK-DOC-042](../../../docs/09-tasks/documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md).

Não há pendências na especificação da Task. As pendências da entrega estão em "Estado da entrega".

## Estado da entrega

Código: [SURA#53](https://github.com/SURA-Team/SURA/pull/53), mesclado na `dev`. Marcados acima apenas os critérios integralmente cobertos por teste que os comprova no código atual da `dev`:

| Critério | Situação | Evidência ou lacuna |
|---|---|---|
| Nome inédito cria setor ativo, presença vazia | Atendido | `test_SetorComNomeIneditoECriadoAtivoComPresencaVazia` |
| 400 sem `name`/`type`; sem `jobTitleIds` cria | Parcial | 400 coberto por `test_SectorInputExigeOsCamposObrigatoriosDoContrato` (unitário). No código, `jobTitleIds` ainda é obrigatório |
| `code` `SET-0001` sequencial | Não atendido | o código atual não gera `code` de setor |
| `code` na entrada retorna 400 | Não atendido | depende do critério anterior |
| Nome repetido retorna 409 | Atendido | `test_NomeJaUsadoComOutraCaixaOuAcentoRetorna409`, `test_EdicaoComNomeDeOutroSetorRetorna409` |
| Detalhe devolve as propriedades do setor | Não atendido | devolve ETag e presença, sem a lista de propriedades; fonte real na TASK-ORG-015 |
| 428 sem `If-Match`, 412 desatualizado | Atendido | `test_EdicaoSemIfMatchRetorna428`, `test_EdicaoComIfMatchDesatualizadoOuInvalidoRetorna412` |
| Inativação com vínculo ativo recusada | Parcial | `test_InativacaoDeSetorComVinculoAtivoRetorna409` usa vínculos simulados; não vale como integração real (HLD 5.4). Fonte real na TASK-ORG-015 |
| Cargos mantêm a situação ao inativar o setor | Não atendido | `sector_service.py` ainda chama `inactivate_by_sector`, o oposto da RN-ORG-94 descontinuada |
| Auditoria em cadastro, edição e inativação | Atendido | `test_CadastroEdicaoEInativacaoGeramEventoDeAuditoria` |

A verificação de permissão pela Auth API roda hoje contra mock (TASK-AUTH-018, escopo parcial).

### Propostas de destino (a decidir; nada abaixo está aprovado)

- **P1.** Vínculos reais, propriedades do detalhe e cargos mantidos na inativação: tratar na TASK-ORG-015.
- **P2.** `code` `SET-NNNN` (dois critérios): sem Task que o cubra; criar Task própria, análoga à de código de propriedade.
- **P3.** `jobTitleIds` opcional: sem Task que o cubra; incluir na Task do P2 ou em outra.
- **P4.** Como há critérios abertos, a Task não recebe `execucao: concluida` neste rascunho. Decidir se a entrega parcial é registrada assim ou se a conclusão aguarda P1 a P3.
