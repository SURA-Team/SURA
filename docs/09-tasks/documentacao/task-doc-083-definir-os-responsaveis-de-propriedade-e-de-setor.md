---
tipo: task
status: aprovado
identificador: TASK-DOC-083
modulo: estrutura-organizacional
area: documentacao
atualizado_em: 2026-11-17
tags:
  - tipo/task
  - status/aprovado
  - area/documentacao
  - modulo/estrutura-organizacional
---

# TASK-DOC-083 — Definir os responsáveis de propriedade e de setor

## Objetivo

Permitir que uma propriedade tenha vários responsáveis e que o setor tenha responsáveis próprios, conforme decisão do Tech Lead de 2026-10-28, e registrar a mudança no contrato e nas regras de Estrutura Organizacional.

## Contexto

Categoria: documentação. Módulo: Estrutura Organizacional. Origem: [TASK-DOC-051 — Finalizar a Matriz de permissões da Estrutura Organizacional](../../09-tasks/documentacao/task-doc-051-finalizar-a-matriz-de-permissoes-da-estrutura-organizacional.md), na definição do acesso por pastas de Arquivos (TASK-DOC-082).

Decisões do Tech Lead de 2026-10-28:

- uma propriedade pode ter **vários** responsáveis;
- o setor passa a ter responsáveis. Na sede, os responsáveis do setor respondem pelas pastas do setor em Arquivos, e o responsável da propriedade-sede não acessa as pastas dos setores; no hotel, quem responde pelas pastas é o responsável da propriedade.

Situação atual:

- o [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml) tem um único responsável por propriedade (`managerId`), obrigatório na reativação (`RN-ORG-31`), e escolhido entre quem tem `structures.properties.manage`;
- "Definir o responsável pelo setor" constava do material de origem da Matriz de permissões, mas não tem operação no contrato (seção 7 da [Matriz de Permissões — Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md)).

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-083-responsaveis-de-propriedade-e-de-setor`
- **Branch base:** `main`
- **Responsável:** PENDENTE

## Escopo

- Propor nova versão do contrato de Estrutura Organizacional com vários responsáveis por propriedade, no lugar de `managerId`, e com os responsáveis de setor, incluindo a permissão exigida e os erros;
- atualizar as [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão) afetadas, como `RN-ORG-31`, e acrescentar as regras do responsável de setor;
- atualizar a Matriz de Permissões — Estrutura Organizacional com a operação e a permissão do responsável de setor, retirando o item da seção 7;
- localizar e listar as Features, Tasks e especificações de UX/UI que usam `managerId` ou o responsável único, e propor as novas versões necessárias.

Os documentos `aprovado` recebem nova versão em `rascunhos/`, no caminho espelhado, para aprovação do autor.

## Fora do escopo

- O acesso por pastas em Arquivos, na TASK-DOC-082;
- os escopos aceitos das permissões, na TASK-DOC-081;
- a implementação no `org-api` e no aplicativo.

## Regras e referências

- Contrato OpenAPI de Estrutura Organizacional, operações de propriedade e `listPropertyManagers`;
- `listPropertyManagerCandidates`, do [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml);
- [TASK-ORG-020](../../09-tasks/backend/task-org-020-opcoes-do-formulario-e-responsaveis-de-propriedade.md), que implementou a busca de responsáveis;
- [TASK-DOC-047](../../09-tasks/documentacao/task-doc-047-registrar-reativacao-de-setor-e-propriedade-no-contrato.md), que tornou o responsável obrigatório na reativação da propriedade.

## Dependências

- Nenhuma Task bloqueante;
- a TASK-DOC-082 depende desta Task para saber quem são os responsáveis da unidade.

## Critérios de aceite

- [ ] A nova versão do contrato permite mais de um responsável por propriedade e define os responsáveis de setor, com a permissão exigida e os erros de cada operação.
- [ ] `RN-ORG-31` e as demais regras afetadas estão coerentes com vários responsáveis.
- [ ] A Matriz de Permissões — Estrutura Organizacional tem a permissão e a operação do responsável de setor, e o item saiu da seção 7.
- [ ] Os documentos que usam o responsável único estão listados, com a nova versão proposta para cada um.
- [ ] As pendências abaixo estão resolvidas, com quem decidiu e a data.
- [ ] Os campos de aprovação dos documentos alterados não foram preenchidos pela IA.

## Pendências

O responsável do setor na propriedade foi entregue pela [TASK-DOC-068](task-doc-068-decidir-as-acoes-do-setor-na-propriedade.md), conforme a decisão [DOC-068](https://suricatotask.lovable.app/decisoes) do Suricato, do Tech Lead: a operação `replacePropertySectorManagers`, a permissão `structures.propertySectorManagers.update`, a saída do item da seção 7 da Matriz de Permissões e as regras do responsável de setor. Com isso, a parte do responsável de setor do escopo e dos critérios de aceite 1 e 3 desta Task está atendida, e o que segue aberto aqui é o responsável da propriedade.

Decisões do executor da TASK-DOC-068, de 2026-11-15, pelo ADR-032, coerentes com a DOC-068:

- o responsável de setor é por setor em cada propriedade, em hotel e em sede (`RN-ORG-49`). O gerente operacional do hotel Lapa responde só pelo hotel Lapa, e o gerente financeiro da sede 1 responde só pela sede 1. Opção não escolhida: responsável por setor só na sede;
- o responsável do setor é opcional (`RN-ORG-41`). Motivo: sem responsável específico, vale o responsável da propriedade (`RN-ORG-46`), então o setor sempre tem alguém de referência. A propriedade continua exigindo responsável no cadastro e na reativação (`RN-ORG-31` e `RN-ORG-39`), porque a referência do setor depende dele. Opção não escolhida: exigir ao menos um responsável por setor. Como desfazer: exigir responsável no setor é mudança de regra e de contrato, com validação nova no `PUT`.

Para o responsável de setor, a DOC-068 decidiu também quem pode ser escolhido (só colaboradores do setor naquela propriedade, q8) e o limite (de 0 a 5, q7), e o executor da TASK-DOC-068 decidiu em 2026-11-17 que a transferência para fora do setor encerra a responsabilidade, como a inativação ([ADR-036](../../02-arquitetura/adrs/ADR-036-permissoes-dos-responsaveis-do-setor-na-propriedade.md)).

> **PENDENTE:** definir se há limite de responsáveis por propriedade. Decide quem executar esta Task (ADR-032).

> **PENDENTE:** definir o que acontece com a responsabilidade pela propriedade quando o responsável é transferido ou desligado. Decide quem executar esta Task (ADR-032).
