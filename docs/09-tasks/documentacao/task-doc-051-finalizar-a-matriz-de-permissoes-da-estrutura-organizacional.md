---
tipo: task
status: aprovado
identificador: TASK-DOC-051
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

# TASK-DOC-051 — Finalizar a Matriz de permissões da Estrutura Organizacional

## Objetivo

Revisar a [Matriz de Permissões — Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/matriz-de-permissoes.md) (status: em revisão) até que ela não tenha pendências abertas sem destino, esteja coerente com os Casos de uso e possa ser submetida ao autor para aprovação.

## Contexto

Categoria: revisão de documento. Módulo: Estrutura Organizacional. Origem: levantamento de impactos da revisão de telas de 2026-10-28.

Situação do documento:

- o status é `em-revisao`, mas `aprovado_por` e `aprovado_em` estão preenchidos (Guilherme Fischer, 2026-10-21);
- há `PENDENTE` na linha 145 (`users.invitations.create` para Coordenação e Suporte) e na linha 211 (leitura parcial em Vínculos → Cargos);
- diverge dos [Casos de Uso — Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/casos-de-uso.md) (status: em revisão) sobre quem inativa a propriedade;
- não registra a decisão de 2026-10-22 que restringe perfis e permissões ao `admin`, hoje aplicada no aplicativo (`sura-app`, `src/features/links/link-permissions.js:24`).

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-051-matriz-de-permissoes-da-estrutura`
- **Branch base:** `main`
- **Responsável:** PENDENTE

## Escopo

- Editar o documento no lugar, mantendo `status: em-revisao`;
- levar os dois `PENDENTE` a quem decide e registrar a decisão, com nome e data, ou manter o `PENDENTE` com responsável e documento de destino;
- definir, com quem decide, quem inativa e reativa propriedade, setor e cargo, e registrar a mesma resposta na Matriz e nos Casos de uso (TASK-DOC-050);
- registrar a decisão de 2026-10-22 sobre perfis e permissões, com quem decidiu e a fonte;
- apresentar ao autor a incoerência entre status e aprovação: o autor reaprova a versão revisada, ou os campos de aprovação são esvaziados até nova aprovação, por decisão dele;
- submeter a revisão ao autor para aprovação, sem preencher `aprovado_por` nem `aprovado_em`.

## Fora do escopo

- A avaliação de escopo (`scope`) das permissões, na TASK-DOC-075;
- alterações no catálogo de permissões do contrato;
- a revisão dos Casos de uso, na TASK-DOC-050.

## Regras e referências

- [ADR-007 — Modelo de autorização](../../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md);
- [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../../docs/02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md);
- [Casos de Uso — Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/casos-de-uso.md) (status: em revisão);
- [Especificação de UX/UI — Vínculos](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-vinculos.md).

## Dependências

- Nenhuma task bloqueante;
- as TASK-DOC-050, TASK-DOC-075 e TASK-USER-036 dependem desta task.

## Critérios de aceite

- [ ] Os `PENDENTE` das linhas 145 e 211 estão resolvidos, com quem decidiu e a data, ou têm responsável e documento de destino.
- [ ] Quem inativa e reativa propriedade, setor e cargo está definido na Matriz e é igual ao dos Casos de uso.
- [ ] A decisão de 2026-10-22 sobre perfis e permissões está registrada com quem decidiu e a fonte.
- [ ] Status e aprovação estão coerentes, conforme a escolha do autor: reaprovação registrada por ele ou campos de aprovação vazios.
- [ ] A revisão foi submetida ao autor, e nenhum campo de aprovação foi preenchido pela IA.

## Pendências

> **PENDENTE:** identificar quem decidiu, em 2026-10-22, restringir perfis e permissões ao `admin`, e a fonte da decisão.

> **PENDENTE:** confirmar com Guilherme Fischer se ele é o autor do documento ou apenas registrou a aprovação.
