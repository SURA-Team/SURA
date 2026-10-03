---
tipo: feature
status: aprovado
identificador: FEAT-ORG-007
modulo: estrutura-organizacional
area: produto
atualizado_em: 2026-10-02
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-03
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
2. O sistema devolve os registros que correspondem, paginados, ocultando os inativos, a menos que o filtro de situação os peça.
3. O colaborador abre o detalhe de um registro encontrado.
4. O colaborador pode limpar os filtros.

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| Nenhum registro encontrado | Estado "Nenhum resultado encontrado" |
| Página pedida além da última | É devolvida a última página |
| Colaborador sem permissão de leitura | A busca não é exibida |

## Regras relacionadas

As regras abaixo estão nas [Regras de negócio de Estrutura Organizacional](../regras-de-negocio.md) (status: em revisão; numeração provisória).

| Regra | Aplicação nesta feature |
| --- | --- |
| `RB-GCA-113-F` e `RB-GCA-113-G` | Inativos ocultos por padrão e filtro por situação |
| `RB-GCA-113-H` e `RB-GCA-113-I` | Listagens priorizam registros operacionais e ativos |

## Estados e validações

| Entidade | Busca e filtros previstos |
| --- | --- |
| Propriedade | Texto por nome ou CNPJ, sem diferenciar maiúsculas, acentos e máscara; filtros por tipo e região, conforme o contrato |
| Setor | Texto; filtros por presença e tipo, conforme o contrato |
| Cargo | Trecho do nome, sem diferenciar maiúsculas; ordenação por nome, conforme o [ADR-020](../../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md) |
| Paginação | Página e tamanho de página, com total de itens e de páginas, conforme o contrato |

## Critérios de aceite

- [ ] A busca de propriedades por CNPJ encontra a propriedade com ou sem a máscara do CNPJ.
- [ ] A busca de propriedades por nome não diferencia maiúsculas nem acentos.
- [ ] A busca de cargos por trecho do nome devolve os cargos que contêm o trecho, ordenados por nome.
- [ ] Registros inativos não aparecem sem o filtro de situação.
- [ ] Com o filtro de situação inativa, os registros inativos aparecem.
- [ ] O resultado informa o total de itens e de páginas.

## Referências

- [Contrato OpenAPI de Estrutura Organizacional](../../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), operações `listProperties`, `listSectors` e `listJobTitles`
- [ADR-020 — Catálogo de cargos em rota própria](../../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md)
- [ADR-001 — Persistência por microsserviço](../../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md)
- [Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md), seções 6.4 e 11.7 (status: em revisão)
- [TASK-DOC-032 — Definir as funcionalidades de Usuários, Estrutura Organizacional e Arquivos, incluindo a busca](../../../09-tasks/documentacao/task-doc-032-definir-funcionalidades-de-usuarios-estrutura-e-arquivos.md)

## Pendências

> **PENDENTE:** o contrato não tem filtro de situação nem parâmetro de ordenação em nenhuma listagem, embora `RB-GCA-113-G` exija filtro por situação.

> **PENDENTE:** definir o tamanho máximo de página, que está pendente no contrato, e o comportamento do texto de busca de setores, que o contrato não descreve.

> **Decisão:** no recorte do MVP, feito por Bianca Volpato em 2026-10-02, a busca é feita dentro de cada módulo. A busca global entre módulos não faz parte do MVP e está registrada como proposta no [Discovery de busca global entre módulos](../../../01-produto/discovery-e-pesquisas/discovery-de-busca-global-entre-modulos.md).
