---
tipo: task
status: aprovado
identificador: TASK-DOC-049
modulo:
  - estrutura-organizacional
  - usuarios
area: documentacao
atualizado_em: 2026-10-28
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-28
tags:
  - tipo/task
  - status/aprovado
  - area/documentacao
  - modulo/estrutura-organizacional
  - modulo/usuarios
---

# TASK-DOC-049 — Finalizar o Modelo de dados conceitual inicial

## Objetivo

Revisar o [Modelo de Dados Conceitual Inicial](../../../docs/02-arquitetura/diagramas/modelo-de-dados-conceitual-inicial.md) (status: em revisão) até que ele esteja coerente com as decisões aprovadas e possa ser submetido ao autor para aprovação.

## Contexto

Categoria: revisão de documento. Módulos: Estrutura Organizacional e Usuários. Origem: levantamento de impactos da revisão de telas de 2026-10-28.

O documento é uma conversão do Google Docs e diverge do acervo atual:

- afirma que "Propriedade possui Setores" (linhas 175, 194, 716 e 750), contra o [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../../docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md), que relaciona o setor ao tipo de propriedade;
- não traz a situação "Em implantação", que existe em `PropertyStatus` (`active`, `implementation`, `inactive`) no [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml);
- lista múltiplos vínculos por usuário, enquanto o backend (`SURA`, `origin/dev`) usa a tabela `user_official_links` com chave primária `user_id`, ou seja, um vínculo por usuário;
- as tags não têm a família `modulo/`.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-049-modelo-de-dados-conceitual`
- **Branch base:** `main`
- **Responsável:** PENDENTE

## Escopo

- Editar o documento no lugar, mantendo `status: em-revisao` (AGENTS.md, regra 6);
- remover a relação direta Propriedade–Setor e registrar a relação do setor com o tipo de propriedade, conforme o ADR-017;
- alinhar as situações da propriedade a `PropertyStatus` do contrato;
- registrar a cardinalidade do vínculo do usuário conforme a decisão da TASK-DOC-069 ou, enquanto ela não existir, como `PENDENTE` apontando para essa task;
- ajustar as propriedades e as tags às [Convenções do vault Obsidian](../../../docs/00-governanca/convencoes-do-vault-obsidian.md);
- submeter a revisão ao autor do documento para aprovação, sem preencher `aprovado_por` nem `aprovado_em`.

## Fora do escopo

- A decisão sobre a cardinalidade do vínculo, na TASK-DOC-069;
- alterações no código do backend;
- a revisão dos Fluxos principais, na TASK-DOC-055.

## Regras e referências

- [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../../docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md);
- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), schema `PropertyStatus`;
- [Regras de Negócio — Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão);
- [Usuários](../../../docs/03-modulos/usuarios/README.md);
- [Convenções do vault Obsidian](../../../docs/00-governanca/convencoes-do-vault-obsidian.md).

## Dependências

- TASK-DOC-069, que decide a cardinalidade do vínculo do usuário;
- a TASK-DOC-055 depende desta task.

## Critérios de aceite

- [ ] O documento não tem relação direta Propriedade–Setor; o setor aparece relacionado ao tipo de propriedade, conforme o ADR-017.
- [ ] As situações da propriedade são as mesmas de `PropertyStatus`: `active`, `implementation` e `inactive`.
- [ ] A cardinalidade do vínculo do usuário está registrada como decisão, com quem decidiu e a data, ou como `PENDENTE` apontando para a TASK-DOC-069.
- [ ] As propriedades e as tags seguem as Convenções do vault, com as tags `modulo/estrutura-organizacional` e `modulo/usuarios`.
- [ ] O documento continua `em-revisao`, com `aprovado_por` e `aprovado_em` vazios, e a revisão foi submetida ao autor.

## Pendências

> **PENDENTE:** identificar o autor do documento, que fará a aprovação. O bloco de propriedades não o registra.

> **PENDENTE:** cardinalidade do vínculo do usuário (único ou múltiplo), a decidir na TASK-DOC-069.
