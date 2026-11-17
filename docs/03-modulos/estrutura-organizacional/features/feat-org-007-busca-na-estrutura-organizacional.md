---
tipo: feature
status: aprovado
identificador: FEAT-ORG-007
modulo: estrutura-organizacional
area: produto
atualizado_em: 2026-10-29
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-29
tags:
  - tipo/feature
  - status/aprovado
  - modulo/estrutura-organizacional
  - area/produto
---

# FEAT-ORG-007 — Busca de propriedades, setores e cargos

## Objetivo

Permitir encontrar propriedades, setores e cargos por texto e filtros, com resultado paginado.

## Atores

- Colaborador autenticado com permissão de leitura da entidade buscada.

## Pré-condições

- O colaborador está autenticado.

## Fluxo principal

1. O colaborador abre a lista da entidade e informa um texto de busca ou filtros.
2. O sistema devolve os registros que correspondem, paginados, conforme o filtro de situação. O filtro começa em "Todas", que inclui os inativos.
3. O colaborador abre o detalhe de um registro encontrado.
4. O colaborador pode limpar os filtros.

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| Nenhum registro encontrado | Estado "Nenhum resultado encontrado" |
| Página pedida além da última | É devolvida a última página |
| Colaborador sem permissão de leitura | A busca não é exibida |

## Regras relacionadas

As regras abaixo estão nas [Regras de negócio de Estrutura Organizacional](../regras-de-negocio.md) (status: em revisão).

| Regra | Aplicação nesta feature |
| --- | --- |
| `RN-ORG-167` e `RN-ORG-168` | Inativos consultáveis e filtro por situação; nas listas desta feature, os inativos aparecem por padrão |
| `RN-ORG-169` e `RN-ORG-170` | Filtro de situação começa em "Todas". A ordem padrão é alfabética, sem prioridade por situação (decisão de 2026-10-29, abaixo) |

## Estados e validações

| Entidade | Busca e filtros previstos |
| --- | --- |
| Propriedade | Texto por nome ou CNPJ, sem diferenciar maiúsculas, acentos e máscara; filtros por tipo e região, conforme o contrato |
| Setor | Texto; filtros por presença e tipo, conforme o contrato |
| Cargo | Trecho do nome, sem diferenciar maiúsculas; ordenação por nome, conforme o [ADR-020](../../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md) |
| Paginação | Página e tamanho de página, com total de itens e de páginas, conforme o contrato. As listas carregam 10 itens por vez (`pageSize=10`) e acrescentam os seguintes com "Mostrar mais" |
| Ordenação | `sortBy` com `name` ou `createdAt` e `sortOrder` com `asc` ou `desc`, conforme o contrato. Propriedades, setores e cargos abrem em ordem alfabética por nome (`name` e `asc`) |

## Critérios de aceite

- [ ] A busca de propriedades por CNPJ encontra a propriedade com ou sem a máscara do CNPJ.
- [ ] A busca de propriedades por nome não diferencia maiúsculas nem acentos.
- [ ] A busca de cargos por trecho do nome devolve os cargos que contêm o trecho, ordenados por nome.
- [ ] Com o filtro de situação em "Todas", o padrão, os registros de todas as situações aparecem, inclusive os inativos.
- [ ] Com o filtro de situação em "Ativas", os registros inativos não aparecem.
- [ ] Com o filtro de situação inativa, só os registros inativos aparecem.
- [ ] O resultado informa o total de itens e de páginas.
- [ ] As listas de propriedades, setores e cargos pedem 10 itens por vez, e "Mostrar mais" traz os 10 seguintes com a mesma busca, os mesmos filtros e a mesma ordem.
- [ ] Sem escolha do colaborador, propriedades, setores e cargos aparecem em ordem alfabética por nome, sem prioridade por situação.
- [ ] Com a ordem por data decrescente (`createdAt` e `desc`), os registros cadastrados por último aparecem primeiro.

## Referências

- [Contrato OpenAPI de Estrutura Organizacional](../../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), operações `listProperties`, `listSectors` e `listJobTitles`
- [ADR-020 — Catálogo de cargos em rota própria](../../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md)
- [ADR-001 — Persistência por microsserviço](../../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md)
- [Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md), seções 6.4 e 11.7 (status: em revisão)
- [TASK-DOC-056 — Registrar os padrões transversais das telas revisadas](../../../09-tasks/documentacao/task-doc-056-padroes-transversais-das-telas-revisadas.md)
- [TASK-DOC-032 — Definir as funcionalidades de Usuários, Estrutura Organizacional e Arquivos, incluindo a busca](../../../09-tasks/documentacao/task-doc-032-definir-funcionalidades-de-usuarios-estrutura-e-arquivos.md)

## Pendências

> **PENDENTE:** definir o comportamento do texto de busca de setores, que o contrato não descreve.

> **Decisão:** por Eduardo Kipper e Bianca Volpato em 2026-10-29, registrada na [TASK-DOC-056](../../../09-tasks/documentacao/task-doc-056-padroes-transversais-das-telas-revisadas.md): as listas de propriedades, setores e cargos carregam 10 itens por vez com "Mostrar mais", no lugar da paginação por páginas; abrem em ordem alfabética, sem prioridade por situação; e oferecem as ordens que o contrato aceita em `sortBy` e `sortOrder`. O contrato já tem o filtro de situação (`status`), a ordenação e o tamanho máximo de página, de 100 itens. Os detalhes de interface estão nas seções 4.4 e 4.5 da [Especificação de UX/UI — Estrutura Organizacional](../../../05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md).

> **PENDENTE:** a `RN-ORG-169` e a `RN-ORG-170` ainda dizem que os registros operacionais e ativos são priorizados na ordenação, o que não coincide com a ordem alfabética decidida acima ([Regras de negócio de Estrutura Organizacional](../regras-de-negocio.md), Produto).

> **Decisão:** por Bianca Volpato e Eduardo Kipper em 2026-10-28, registrada na [TASK-DOC-057](../../../09-tasks/documentacao/task-doc-057-filtro-de-situacao-e-status-multiplo-nas-listagens.md): o filtro de situação das listas de propriedades, setores e cargos começa em "Todas", que inclui os inativos. As opções de cada lista estão na seção 4.1 da [Especificação de UX/UI — Estrutura Organizacional](../../../05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md).

> **Decisão:** por Bianca Volpato e Eduardo Kipper em 2026-10-28, registrada na [TASK-DOC-057](../../../09-tasks/documentacao/task-doc-057-filtro-de-situacao-e-status-multiplo-nas-listagens.md): o filtro de situação das listas de propriedades, setores e cargos começa em "Todas", que inclui os inativos. As opções de cada lista estão na seção 4.1 da [Especificação de UX/UI — Estrutura Organizacional](../../../05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md).

> **Decisão:** no recorte do MVP, feito por Bianca Volpato em 2026-10-02, a busca é feita dentro de cada módulo. A busca global entre módulos não faz parte do MVP e está registrada como proposta no [Discovery de busca global entre módulos](../../../01-produto/discovery-e-pesquisas/discovery-de-busca-global-entre-modulos.md).
