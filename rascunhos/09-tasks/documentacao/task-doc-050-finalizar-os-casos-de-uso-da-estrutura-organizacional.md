---
tipo: task
status: rascunho
identificador: TASK-DOC-050
modulo: estrutura-organizacional
area: documentacao
atualizado_em: 2026-10-28
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-28
tags:
  - tipo/task
  - status/rascunho
  - area/documentacao
  - modulo/estrutura-organizacional
---

# TASK-DOC-050 — Finalizar os Casos de uso da Estrutura Organizacional

## Objetivo

Revisar os [Casos de Uso — Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/casos-de-uso.md) (status: em revisão) até que estejam coerentes com o ADR-017, com as regras de negócio vigentes e com a Matriz de permissões, e possam ser submetidos ao autor para aprovação.

## Contexto

Categoria: revisão de documento. Módulo: Estrutura Organizacional. Origem: levantamento de impactos da revisão de telas de 2026-10-28.

O documento não é atualizado desde 2026-09-22 e:

- ainda traz o caso "Vincular Setor à Propriedade", contra o [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../../docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md);
- traz "Excluir Propriedade/Setor/Cargo", enquanto as regras tratam de inativar e reativar;
- diverge da [Matriz de Permissões — Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/matriz-de-permissoes.md) (status: em revisão) sobre quem inativa a propriedade;
- está sujeito à revisão pedida na seção 23.4 das [Regras de Negócio — Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão).

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-050-casos-de-uso-da-estrutura`
- **Branch base:** `main`
- **Responsável:** PENDENTE

## Escopo

- Editar o documento no lugar, mantendo `status: em-revisao`;
- remover os casos de vínculo setor × propriedade e descrever os vínculos conforme o ADR-017 e a [FEAT-ORG-002 — Vínculo de setores ao tipo de propriedade](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-002-vinculo-de-setores-a-propriedade.md);
- substituir "Excluir" por inativar e reativar, citando as RN vigentes por identificador;
- alinhar os atores de cada caso à Matriz de permissões revisada na TASK-DOC-051;
- atender aos itens da seção 23.4 das regras de negócio que tratam dos casos de uso;
- submeter a revisão ao autor para aprovação, sem preencher `aprovado_por` nem `aprovado_em`.

## Fora do escopo

- A revisão da Matriz de permissões, na TASK-DOC-051;
- a revisão das regras de negócio, na TASK-DOC-052;
- novos casos de uso sem fonte no acervo.

## Regras e referências

- [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../../docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md);
- [Regras de Negócio — Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão), seção 23.4;
- [Matriz de Permissões — Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/matriz-de-permissoes.md) (status: em revisão);
- [FEAT-ORG-008 — Vínculos](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md).

## Dependências

- TASK-DOC-051, que define quem inativa e reativa cada entidade;
- TASK-DOC-052, que atualiza as regras de negócio citadas pelos casos.

## Critérios de aceite

- [ ] Nenhum caso de uso descreve vínculo direto entre setor e propriedade.
- [ ] Nenhum caso de uso descreve exclusão de propriedade, setor ou cargo; os casos de inativar e reativar citam as RN correspondentes por identificador.
- [ ] Os atores de cada caso são os mesmos da Matriz de permissões revisada na TASK-DOC-051.
- [ ] Os itens da seção 23.4 das regras de negócio sobre os casos de uso estão resolvidos ou registrados como `PENDENTE` com o documento de destino.
- [ ] O documento continua `em-revisao`, com `aprovado_por` e `aprovado_em` vazios, e a revisão foi submetida ao autor.

## Pendências

> **PENDENTE:** identificar o autor do documento, que fará a aprovação.
