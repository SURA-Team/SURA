---
tipo: task
status: aprovado
identificador: TASK-DOC-055
modulo: estrutura-organizacional
area: documentacao
atualizado_em: 2026-10-28
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-28
tags:
  - tipo/task
  - status/aprovado
  - area/documentacao
  - modulo/estrutura-organizacional
---

# TASK-DOC-055 — Finalizar os Fluxos principais do usuário da Estrutura Organizacional

## Objetivo

Revisar os [Fluxos Principais do Usuário — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/userflows/fluxos-principais-do-usuario-estrutura-organizacional.md) (status: em revisão) até que estejam compatíveis com o Modelo de dados revisado e com as telas da REVIEW TELAS, para que possam ser submetidos ao autor para aprovação.

## Contexto

Categoria: revisão de documento. Módulo: Estrutura Organizacional. Origem: levantamento de impactos da revisão de telas de 2026-10-28.

Situação do documento:

- há `PENDENTE` na linha 178 sobre o conflito entre múltiplos vínculos do usuário e o [Modelo de Dados Conceitual Inicial](../../../docs/02-arquitetura/diagramas/modelo-de-dados-conceitual-inicial.md) (status: em revisão);
- o documento cita as [Regras de Negócio — Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão), ainda não validadas;
- a REVIEW TELAS (seções `2541:*` do arquivo Figma `3MlgOKlfzupVt9GX9dqxdw`) redesenhou as telas de Propriedades, Setores, Cargos e Vínculos.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-055-fluxos-principais-da-estrutura`
- **Branch base:** `main`
- **Responsável:** PENDENTE

## Escopo

- Editar o documento no lugar, mantendo `status: em-revisao`;
- resolver o `PENDENTE` da linha 178 conforme o Modelo de dados revisado na TASK-DOC-049;
- ajustar os fluxos de Propriedades, Setores, Cargos e Vínculos às telas da REVIEW TELAS, nos pontos em que elas não dependem de decisão pendente deste lote;
- nos pontos que dependem de decisão, manter `PENDENTE` apontando para a task correspondente;
- atualizar as referências às regras de negócio revisadas na TASK-DOC-052;
- submeter a revisão ao autor para aprovação, sem preencher `aprovado_por` nem `aprovado_em`.

## Fora do escopo

- O [Fluxo do Usuário — Vínculos](../../../docs/05-experiencia-do-usuario/userflows/fluxo-de-vinculos.md), documento próprio e aprovado;
- as decisões de UX/PO deste lote.

## Regras e referências

- [Modelo de Dados Conceitual Inicial](../../../docs/02-arquitetura/diagramas/modelo-de-dados-conceitual-inicial.md) (status: em revisão);
- [Regras de Negócio — Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão);
- [Especificação de UX/UI — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md);
- [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../../docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md).

## Dependências

- TASK-DOC-049, que revisa o Modelo de dados;
- TASK-DOC-052, que revisa as regras de negócio.

## Critérios de aceite

- [ ] O `PENDENTE` da linha 178 está resolvido conforme o Modelo de dados revisado na TASK-DOC-049, ou aponta para a TASK-DOC-069 enquanto a cardinalidade do vínculo não for decidida.
- [ ] Os fluxos de Propriedades, Setores, Cargos e Vínculos seguem as telas da REVIEW TELAS, e cada ponto ainda sem decisão tem `PENDENTE` com a task de destino.
- [ ] Nenhum fluxo descreve vínculo direto entre setor e propriedade.
- [ ] O documento continua `em-revisao`, com `aprovado_por` e `aprovado_em` vazios, e a revisão foi submetida ao autor.

## Pendências

> **PENDENTE:** identificar o autor do documento, que fará a aprovação.
