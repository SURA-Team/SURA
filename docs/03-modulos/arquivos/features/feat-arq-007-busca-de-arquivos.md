---
tipo: feature
status: aprovado
identificador: FEAT-ARQ-007
modulo: arquivos
area: produto
atualizado_em: 2026-10-02
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-03
tags:
  - tipo/feature
  - status/aprovado
  - modulo/arquivos
  - area/produto
---

# FEAT-ARQ-007 — Busca de arquivos

## Objetivo

Permitir que um colaborador encontre arquivos por texto e filtros, vendo apenas os arquivos que tem permissão de visualizar.

## Atores

- Colaborador autenticado.
- Serviço de Arquivos.

## Pré-condições

- O colaborador está autenticado.

## Fluxo principal

1. O colaborador informa um texto de busca e, se quiser, filtros.
2. O sistema devolve os arquivos que correspondem à busca e que o colaborador pode visualizar.
3. O colaborador abre o detalhe de um arquivo encontrado.
4. O colaborador pode limpar os filtros e refazer a busca.

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| Nenhum arquivo encontrado | Estado "Nenhum resultado encontrado" |
| Falha ao carregar | Estado "Erro de carregamento", com possibilidade de tentar de novo |
| Arquivos sem permissão de visualização | Não aparecem no resultado, conforme a [FEAT-ARQ-005 — Permissões de visualização de pastas e arquivos](feat-arq-005-permissoes-de-visualizacao.md) |

## Regras relacionadas

| Regra | Aplicação nesta feature |
| --- | --- |
| ADR-001 | Cada serviço tem banco próprio: filtrar por dados de outro módulo, como o nome do usuário, exige consulta por API |
| ADR-018 | Se houver exportação do resultado, ela segue a exportação CSV direta e é registrada na auditoria |

## Estados e validações

| Elemento | Comportamento |
| --- | --- |
| Filtros previstos | Tipo de arquivo, responsável pelo envio, data de envio, propriedade, setor e etiqueta, conforme a seção 6.4 do Mapa do Módulo (status: em revisão) e a [FEAT-ARQ-004 — Organização em pastas e etiquetas](feat-arq-004-organizacao-em-pastas-e-etiquetas.md) |
| Estados da tela | Carregando, nenhum resultado, erro de carregamento e sem permissão, conforme a seção 17 do Mapa do Módulo |

## Critérios de aceite

- [ ] A busca por texto devolve os arquivos cujo nome contém o texto informado.
- [ ] Cada filtro aplicado restringe o resultado ao valor escolhido.
- [ ] Limpar os filtros devolve o resultado sem filtros.
- [ ] Um arquivo que o colaborador não pode visualizar nunca aparece no resultado.
- [ ] Uma busca sem resultado mostra o estado "Nenhum resultado encontrado".

## Referências

- [ADR-001 — Persistência por microsserviço](../../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md)
- [ADR-018 — Exportação CSV direta e localizada](../../../02-arquitetura/adrs/ADR-018-exportacao-csv-direta-localizada.md)
- [Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md), seções 6.4, 11.7 e 17 (status: em revisão)
- [TASK-DOC-032 — Definir as funcionalidades de Usuários, Estrutura Organizacional e Arquivos, incluindo a busca](../../../09-tasks/documentacao/task-doc-032-definir-funcionalidades-de-usuarios-estrutura-e-arquivos.md), item "Buscar arquivos, com filtro"

## Pendências

> **PENDENTE:** definir os campos de busca, a ordenação e a paginação. A seção 5 do inventário da TASK-DOC-032 ainda não foi preenchida.

> **Decisão:** no recorte do MVP, feito por Bianca Volpato em 2026-10-02, a busca é feita dentro de cada módulo. A busca global entre módulos não faz parte do MVP e está registrada como proposta no [Discovery de busca global entre módulos](../../../01-produto/discovery-e-pesquisas/discovery-de-busca-global-entre-modulos.md).

> **PENDENTE:** definir se a busca alcança o conteúdo do arquivo ou apenas os detalhes.

> **PENDENTE:** definir se o resultado pode ser exportado.
