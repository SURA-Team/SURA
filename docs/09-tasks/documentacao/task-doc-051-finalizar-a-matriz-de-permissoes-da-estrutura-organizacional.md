---
tipo: task
status: aprovado
identificador: TASK-DOC-051
modulo: estrutura-organizacional
area: documentacao
atualizado_em: 2026-10-29
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-29
tags:
  - tipo/task
  - status/aprovado
  - area/documentacao
  - modulo/estrutura-organizacional
  - execucao/concluida
execucao: concluida
---

# TASK-DOC-051 — Finalizar a Matriz de permissões da Estrutura Organizacional

## Objetivo

Revisar a [Matriz de Permissões — Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md) (status: em revisão) até que ela não tenha pendências abertas sem destino, esteja coerente com os Casos de uso e possa ser submetida ao autor para aprovação.

## Contexto

Categoria: revisão de documento. Módulo: Estrutura Organizacional. Origem: levantamento de impactos da revisão de telas de 2026-10-28.

Situação do documento:

- o status é `em-revisao`, mas `aprovado_por` e `aprovado_em` estão preenchidos (Guilherme Fischer, 2026-10-21);
- há `PENDENTE` na linha 145 (`users.invitations.create` para Coordenação e Suporte) e na linha 211 (leitura parcial em Vínculos → Cargos);
- diverge dos [Casos de Uso — Estrutura Organizacional](../../03-modulos/estrutura-organizacional/casos-de-uso.md) (status: em revisão) sobre quem inativa a propriedade;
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

- [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md);
- [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md);
- [Casos de Uso — Estrutura Organizacional](../../03-modulos/estrutura-organizacional/casos-de-uso.md) (status: em revisão);
- [Especificação de UX/UI — Vínculos](../../05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-vinculos.md).

## Dependências

- Nenhuma task bloqueante;
- as TASK-DOC-050, TASK-DOC-075 e TASK-USER-036 dependem desta task.

## Critérios de aceite

- [x] Os `PENDENTE` das linhas 145 e 211 estão resolvidos, com quem decidiu e a data, ou têm responsável e documento de destino.
- [x] Quem inativa e reativa propriedade, setor e cargo está definido na Matriz e é igual ao dos Casos de uso.
- [x] A decisão de 2026-10-22 sobre perfis e permissões está registrada com quem decidiu e a fonte.
- [x] Status e aprovação estão coerentes, conforme a escolha do autor: reaprovação registrada por ele ou campos de aprovação vazios.
- [x] A revisão foi submetida ao autor, e nenhum campo de aprovação foi preenchido pela IA.

## Pendências

> **Registro — pendências desta Task resolvidas.** Quem decidiu, em 2026-10-22, restringir perfis e permissões ao `admin` foi Eduardo Kipper; a fonte é a seção "Recorte do MVP para perfis" da [TASK-ORG-018](../../09-tasks/frontend/task-org-018-telas-de-vinculos.md) (aprovada). A autoria da Matriz foi confirmada por Guilherme Fischer em 2026-10-29, na revisão do [PR #223](https://github.com/SURA-Team/docs-sura/pull/223): o autor é Eduardo Kipper, e Guilherme Fischer havia preenchido `aprovado_por` e `aprovado_em` (2026-10-21) apenas como responsável pela TASK-DOC-045, que renomeou as permissões para três partes. Eduardo Kipper confirmou a autoria no mesmo PR. Os campos de aprovação da versão anterior foram esvaziados, e Eduardo Kipper aprovou a versão revisada como autor.

- **Registro — entrega.** Evidências dos critérios, na branch `docs/task-doc-051-matriz-de-permissoes-da-estrutura`:
  - critério 1: o `PENDENTE` da linha 145 deixou de existir com a nota da seção 1 da Matriz (pode convidar quem recebe `users.invitations.create` do administrador); o da linha 211 foi resolvido na seção 6. Ambos por decisão de Eduardo Kipper de 2026-10-28;
  - critério 2: seção 4 da Matriz e regra de leitura da seção 2 dos Casos de uso: inativa e reativa quem tem a permissão de edição da entidade (`structures.properties.update`, `structures.sectors.update` ou `structures.jobTitles.update`), por decisão de Eduardo Kipper de 2026-10-28;
  - critério 3: seção 1 da Matriz, com a TASK-ORG-018 como fonte;
  - critérios 4 e 5: a autoria foi confirmada por Guilherme Fischer em 2026-10-29, conforme o registro acima; a Matriz foi submetida ao autor, Eduardo Kipper, que preencheu `aprovado_por` e `aprovado_em`; a IA não preencheu campos de aprovação.

> **Registro — ampliação do escopo.** Por decisão de Eduardo Kipper de 2026-10-28, esta Task também:
>
> - reorganizou a Matriz pelas permissões, com o que cada uma permite, as operações, os escopos aceitos e a tabela de perfis, hoje só com o `admin`, e retirou as colunas de perfis do material de origem e o rodapé dos mapas descontinuados;
> - acrescentou aos Casos de uso, editados no lugar, a regra de leitura de que os atores são do material de origem, antecipando parte da TASK-DOC-050;
> - definiu os escopos aceitos das permissões `structures.*` e `users.*`, inclusive `property` em `structures.properties.read` e `structures.properties.manage`, o que alterou o item "alterações no catálogo de permissões do contrato", antes fora do escopo, para uma decisão registrada nas matrizes; o registro nos contratos ficou na TASK-DOC-081;
> - criou a [Matriz de Permissões — Usuários](../../03-modulos/usuarios/matriz-de-permissoes.md) e a [Matriz de Permissões — Arquivos](../../03-modulos/arquivos/matriz-de-permissoes.md);
> - criou a [TASK-DOC-081](../../09-tasks/documentacao/task-doc-081-registrar-os-escopos-aceitos-nos-contratos.md), a [TASK-DOC-082](../../09-tasks/documentacao/task-doc-082-definir-o-acesso-por-pastas-em-arquivos.md) e a [TASK-DOC-083](../../09-tasks/documentacao/task-doc-083-definir-os-responsaveis-de-propriedade-e-de-setor.md), com as questões em aberto de cada assunto.
