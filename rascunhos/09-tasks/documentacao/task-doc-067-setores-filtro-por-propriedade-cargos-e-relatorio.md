---
tipo: task
status: rascunho
identificador: TASK-DOC-067
execucao: concluida
modulo: estrutura-organizacional
area: documentacao
atualizado_em: 2026-11-09
aprovado_por: Henrique Gravi
aprovado_em: 2026-11-10
tags:
  - tipo/task
  - status/rascunho
  - execucao/concluida
  - area/documentacao
  - modulo/estrutura-organizacional
---

# TASK-DOC-067 — Definir o filtro por propriedade, os cargos no cadastro e o relatório de setores

## Objetivo

Levar à UX e ao PO as divergências da REVIEW TELAS em Setores — filtro por propriedade, cargos no cadastro e na edição e tela de relatório — e registrar a decisão na FEAT-ORG-003, na especificação, no ADR-018 e no contrato.

## Contexto

Categoria: documentação. Módulo: Estrutura Organizacional. Origem: levantamento de impactos da revisão de telas de 2026-10-28.

- O frame SET 01.9 tem o filtro "Propriedade", que não existe em `listSectors` no [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml).
- Os frames SET 02.2 e SET 04.4 voltam a pedir cargos no cadastro e na edição do setor, contra a `RN-ORG-200`, a `RN-ORG-201` e a [FEAT-ORG-003 — Cadastro e manutenção de setores e relatório do setor](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-003-cadastro-e-manutencao-de-setores.md).
- A tela SET 05 de relatório conflita com a decisão de 2026-10-08 e com o [ADR-018 — Exportação CSV direta e localizada](../../../docs/02-arquitetura/adrs/ADR-018-exportacao-csv-direta-localizada.md), e a [TASK-ORG-040](../../../docs/09-tasks/frontend/task-org-040-atualizar-o-relatorio-de-setores.md) manda implementá-la. "Data de atualização" e geração assíncrona não têm fonte.
- A [TASK-ORG-049](../../../docs/09-tasks/frontend/task-org-049-ajustar-os-cadastros-de-setor-e-de-cargo-sem-vinculos.md) (VINC 07.1 e 07.2, setor sem cargos) e as [TASK-ORG-037](../../../docs/09-tasks/frontend/task-org-037-atualizar-o-cadastro-de-setor.md) e [TASK-ORG-039](../../../docs/09-tasks/frontend/task-org-039-atualizar-a-edicao-de-setor.md) (SET 02.2 e 04.4, setor com cargos) cobrem o mesmo cadastro com regras opostas.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-067-setores-filtro-cargos-e-relatorio`
- **Branch base:** `main`
- **Responsável:** Henrique Gravi

## Escopo

- Levar à UX e ao PO as perguntas da seção Pendências e registrar as respostas, com quem decidiu e a data;
- registrar as decisões na FEAT-ORG-003 e nas seções 6.1, 6.2, 6.4 e 6.6 da [Especificação de UX/UI — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md);
- se o filtro por propriedade for mantido, descrevê-lo em `listSectors` e `exportSectorsReport` no contrato;
- se o relatório em tela for aprovado, propor a nova versão do ADR-018 e descrever no contrato a geração e a data de atualização;
- registrar qual das Tasks visuais conflitantes prevalece quanto aos cargos no cadastro do setor;
- propor as novas versões dos documentos `aprovado` em `rascunhos/`, no caminho espelhado.

## Fora do escopo

- Escolher entre as alternativas sem decisão;
- a coluna Propriedades vazia no CSV de setores, defeito já coberto pelo ADR-018, na TASK-ORG-062;
- a implementação, na TASK-ORG-061;
- a revisão das Tasks visuais afetadas, na TASK-DOC-079.

## Regras e referências

- `RN-ORG-200` e `RN-ORG-201`, nas [Regras de Negócio — Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão);
- [ADR-018 — Exportação CSV direta e localizada](../../../docs/02-arquitetura/adrs/ADR-018-exportacao-csv-direta-localizada.md);
- [FEAT-ORG-003 — Cadastro e manutenção de setores e relatório do setor](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-003-cadastro-e-manutencao-de-setores.md);
- [FEAT-ORG-008 — Vínculos](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md);
- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), operações `listSectors` e `exportSectorsReport`.

## Dependências

- Decisão da UX e do PO;
- destrava a TASK-ORG-061 (filtro por propriedade e relatório no backend);
- afeta as Tasks visuais [TASK-ORG-036](../../../docs/09-tasks/frontend/task-org-036-atualizar-a-lista-de-setores.md), TASK-ORG-037, TASK-ORG-039, TASK-ORG-040 e TASK-ORG-049.

## Critérios de aceite

- [x] O filtro por propriedade está descrito em `listSectors` e `exportSectorsReport` no contrato, ou a decisão de removê-lo está registrada na especificação.
- [x] A presença ou ausência de cargos no cadastro e na edição do setor está registrada na FEAT-ORG-003 e na especificação, coerente com o menu Vínculos da FEAT-ORG-008.
- [x] O relatório de setores está definido como CSV direto, conforme o ADR-018, ou como tela com geração assíncrona, com nova versão do ADR-018 em `rascunhos/`.
- [x] O conflito entre a TASK-ORG-049 e as TASK-ORG-037 e TASK-ORG-039, e o da TASK-ORG-040 com o ADR-018, estão registrados como resolvidos pela decisão.
- [x] Cada decisão traz quem decidiu e a data.

## Decisões registradas

Por Eduardo Kipper em 2026-11-09:

- **Filtro:** a lista de setores não tem filtro por propriedade. O filtro é por tipo de propriedade (Hotel ou Sede), que o contrato já oferece em `presence`, em `listSectors` e em `exportSectorsReport`; o contrato não muda. Registro na especificação, seção 6.1.
- **Cargos:** escolhidos só no menu Vínculos, como decidido em 2026-10-09. Registro na FEAT-ORG-003 e na especificação, seções 6.2 e 6.4.
- **Relatório:** arquivo CSV gerado na hora e baixado direto, conforme o ADR-018, sem tela própria. O ADR-018 não muda. Registro na FEAT-ORG-003 e na especificação, seção 6.6.

Tasks visuais conflitantes: prevalece a [TASK-ORG-049](../../../docs/09-tasks/frontend/task-org-049-ajustar-os-cadastros-de-setor-e-de-cargo-sem-vinculos.md), com o setor sem cargos. A etapa e a seção de cargos da [TASK-ORG-037](../../../docs/09-tasks/frontend/task-org-037-atualizar-o-cadastro-de-setor.md) e da [TASK-ORG-039](../../../docs/09-tasks/frontend/task-org-039-atualizar-a-edicao-de-setor.md), a tela de relatório da [TASK-ORG-040](../../../docs/09-tasks/frontend/task-org-040-atualizar-o-relatorio-de-setores.md) e o filtro "Propriedade" da [TASK-ORG-036](../../../docs/09-tasks/frontend/task-org-036-atualizar-a-lista-de-setores.md) deixam de valer. A revisão do texto dessas Tasks é da TASK-DOC-079.

## Pendências

> **PENDENTE:** a [TASK-ORG-061](../../../docs/09-tasks/backend/task-org-061-filtro-por-propriedade-e-relatorio-de-setores.md) previa implementar o filtro por propriedade e as mudanças no relatório, se aprovados. Como nenhum dos dois foi aprovado, ela fica sem escopo. Decidir se é cancelada. Registro na própria TASK-ORG-061 e no Suricato.

> **PENDENTE:** ajustar o frame SET 01.9 ao filtro "Tipo de propriedade". Registro na seção 11 da especificação.
