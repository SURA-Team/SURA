---
tipo: task
status: obsoleto
identificador: TASK-DOC-075
modulo:
  - estrutura-organizacional
  - usuarios
  - arquivos
area: documentacao
atualizado_em: 2026-11-12
tags:
  - tipo/task
  - status/obsoleto
  - area/documentacao
  - modulo/estrutura-organizacional
  - modulo/usuarios
  - modulo/arquivos
---

# TASK-DOC-075 — Definir a avaliação do escopo das permissões no backend e no aplicativo

Substituída pela spec specs/020-escopo-de-permissoes/ (ADR-039).

## Objetivo

Documentar como o escopo das permissões (propriedade e setor) do ADR-007 é avaliado no backend e no aplicativo, e definir o padrão das ações para as quais o usuário não tem permissão: ocultas ou visíveis com aviso.

## Contexto

Categoria: documentação. Módulos: Estrutura Organizacional, Usuários e Arquivos. Origem: levantamento de impactos da revisão de telas de 2026-10-28 e código do `SURA` e do `sura-app` (`origin/dev`).

- As verificações de permissão do `org-api` usam só `has_unrestricted` (por exemplo, `services/org-api/src/org_api/application/property_type_sector_service.py:104`), sem avaliar o escopo.
- O aplicativo ignora `scope` (`src/services/permissions/permissions-service.api.js:10-13`).
- Em Arquivos, "Enviar arquivo" aparece para todos, e o 403 só vem depois do envio.
- Os frames da REVIEW TELAS trazem avisos de sem permissão (07.x), mas nenhuma fonte diz quando a ação fica oculta e quando fica visível com aviso.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-075-escopo-das-permissoes`
- **Branch base:** `main`
- **Responsável:** PENDENTE

## Escopo

- Registrar a regra de avaliação do escopo (propriedade e setor) para o backend e para o aplicativo, nas consequências do [ADR-007 — Modelo de autorização](../../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) ou em nova versão dele;
- refletir a regra na [Matriz de permissões de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/matriz-de-permissoes.md) (status: em revisão);
- levar a UX a decisão sobre o padrão de ação sem permissão e registrá-la nas especificações de UX/UI de [Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), [Usuários](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md) e [Arquivos](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-arquivos.md).

Os documentos `aprovado` recebem nova versão em `rascunhos/`, no caminho espelhado, para aprovação do autor.

## Fora do escopo

- A implementação, na TASK-USER-035 (backend) e na TASK-USER-036 (aplicativo);
- a revisão completa da Matriz de permissões, na TASK-DOC-051.

## Regras e referências

- [ADR-007 — Modelo de autorização](../../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md);
- [ADR-019 — Respostas de autorização](../../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md);
- [Matriz de permissões de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/matriz-de-permissoes.md) (status: em revisão);
- [TASK-AUTH-040](../../../docs/09-tasks/frontend/task-auth-040-consumir-permissoes-efetivas-no-aplicativo.md), que levou as permissões efetivas ao aplicativo.

## Dependências

- TASK-DOC-051, que finaliza a Matriz de permissões;
- decisão de UX sobre o padrão de ação sem permissão;
- destrava a TASK-USER-035, a TASK-USER-036 e a TASK-DOC-073.

## Critérios de aceite

- [ ] A regra de avaliação do escopo por propriedade e por setor está registrada no ADR-007 (consequências ou nova versão em `rascunhos/`), com o comportamento do backend e o do aplicativo.
- [ ] A Matriz de permissões indica, para cada ação, se a permissão é avaliada com escopo.
- [ ] O padrão de ação sem permissão (oculta ou visível com o aviso 07.x) está definido nas três especificações de UX/UI, com quem decidiu e a data.
- [ ] Os documentos alterados estão em `rascunhos/` ou editados no lugar quando `em-revisao`, e os `aprovado` estão submetidos ao autor para aprovação.

## Pendências

> **PENDENTE:** decisão de UX sobre o padrão de ação sem permissão. Registrar nas especificações de UX/UI de Estrutura Organizacional, Usuários e Arquivos.
