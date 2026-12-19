---
tipo: feature
status: aprovado
identificador: FEAT-USER-008
modulo: usuarios
area: produto
atualizado_em: 2026-12-17
tags:
  - tipo/feature
  - status/aprovado
  - modulo/usuarios
  - area/produto
---

# FEAT-USER-008 — Busca de usuários e perfis

## Objetivo

Permitir encontrar usuários e perfis por texto e filtros, vendo apenas os registros que o colaborador tem permissão de consultar.

## Atores

- Colaborador autenticado com permissão de consulta de usuários ou de perfis.

## Pré-condições

- O colaborador está autenticado.

## Fluxo principal

1. O colaborador informa um texto de busca e, se quiser, filtros.
2. O sistema devolve os usuários ou perfis que correspondem e que estão no escopo do colaborador.
3. O colaborador abre o detalhe de um registro encontrado.

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| Nenhum registro encontrado | Estado "Nenhum resultado encontrado" |
| Registro fora do escopo do colaborador | Não aparece no resultado |
| Colaborador sem `users.personalData.read` | A busca procura só no nome. Com a permissão, procura também no e-mail ([ADR-055 — Mascaramento de dados pessoais em Usuários](../../../02-arquitetura/adrs/ADR-055-mascaramento-de-dados-pessoais-em-usuarios.md), item 5) |
| Convidado ou cadastro pendente, ainda sem nome | É encontrado pelo e-mail, por quem tem `users.personalData.read`, e pelos filtros, por todos (SPEC-015) |

## Regras relacionadas

| Regra | Aplicação nesta feature |
| --- | --- |
| `RN-ORG-167` e `RN-ORG-168` | Inativos ocultos por padrão e filtro por situação, conforme as [Regras de negócio de Estrutura Organizacional](../../estrutura-organizacional/regras-de-negocio.md) (status: em revisão) |
| ADR-007 | O escopo das permissões condicionais limita o resultado |
| ADR-001 | Filtrar por dados de outro módulo, como o nome da propriedade, exige consulta por API |

## Estados e validações

| Entidade | Filtros previstos |
| --- | --- |
| Usuário | Nome, e-mail, situação, propriedade, setor, cargo, perfil e data de cadastro, conforme a seção 6.4 do Mapa do Módulo (status: em revisão) |
| Perfil | Nome |

## Critérios de aceite

- [ ] A busca de usuários por nome devolve os usuários cujo nome contém o texto.
- [ ] Cada filtro aplicado restringe o resultado ao valor escolhido.
- [ ] Usuários inativos só aparecem com o filtro de situação.
- [ ] Um usuário fora do escopo do colaborador nunca aparece no resultado.
- [ ] A busca de perfis por nome devolve os perfis cujo nome contém o texto.

## Referências

- [ADR-007 — Modelo de autorização](../../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md)
- [ADR-001 — Persistência por microsserviço](../../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md)
- [Contrato OpenAPI de Usuários](../../../04-contratos/openapi/usuarios.openapi.yaml), operação `getUserFilterOptions`: propriedades, setores e cargos dos filtros da lista, no escopo da permissão de leitura ([SPEC-019 — Opções de filtro do servidor](../../../../specs/019-opcoes-de-filtro-do-servidor/spec.md))
- [Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md), seções 6.4, 11.7 e 17 (status: em revisão)
- [TASK-DOC-032 — Definir as funcionalidades de Usuários, Estrutura Organizacional e Arquivos, incluindo a busca](../../../09-tasks/documentacao/task-doc-032-definir-funcionalidades-de-usuarios-estrutura-e-arquivos.md)

## Pendências

> **PENDENTE:** o Mapa do Módulo prevê filtro por CPF. Desde 2026-10-06, o CPF é obrigatório no autocadastro ([FEAT-USER-013 — Autocadastro no primeiro acesso](feat-user-013-autocadastro-no-primeiro-acesso.md)) e só é visto por quem tem a permissão de dados pessoais. Falta definir se ele vale como filtro.

A busca, a ordenação e a paginação da consulta de usuários estão em `listUsers`, no [Contrato OpenAPI de Usuários](../../../04-contratos/openapi/usuarios.openapi.yaml), e o escopo, na [Matriz de Permissões — Usuários](../matriz-de-permissoes.md).

> **PENDENTE:** definir campos de busca, ordenação e paginação da busca de perfis. A seção 5 do inventário da TASK-DOC-032 ainda não foi preenchida.
