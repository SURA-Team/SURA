---
tipo: task
status: aprovado
identificador: TASK-USER-006
execucao:
modulo: usuarios
area: backend
atualizado_em: 2026-10-03
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-03
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/usuarios
---

# TASK-USER-006 — Implementar a listagem, o detalhe e a busca de usuários

## Objetivo

Implementar no Serviço de Usuários a listagem paginada com busca e filtros e o detalhe de usuário, conforme a FEAT-USER-004 e a FEAT-USER-008.

## Contexto

Categoria: backend. Módulo: Usuários.

Fazem parte do recorte do MVP a listagem e o detalhe da [FEAT-USER-004 — Consulta e edição de usuários](../../03-modulos/usuarios/features/feat-user-004-consulta-e-edicao-de-usuarios.md) e a busca de usuários da [FEAT-USER-008 — Busca de usuários e perfis](../../03-modulos/usuarios/features/feat-user-008-busca-de-usuarios-e-perfis.md). A edição e a busca de perfis têm recorte `posterior`. As operações entram no contrato pela [TASK-DOC-039](../documentacao/task-doc-039-completar-contrato-de-usuarios-para-as-features.md).

## Repositório e branch

- **Repositório:** PENDENTE
- **Branch de trabalho:** `feature/task-user-006-listagem-detalhe-e-busca-de-usuarios`
- **Branch base:** PENDENTE

## O que deve ser feito (escopo)

- Implementar a listagem paginada de usuários, com texto de busca e os filtros de situação, propriedade, setor, cargo e data de cadastro;
- ocultar os usuários inativos quando o filtro de situação não é informado;
- implementar o detalhe do usuário, com dados cadastrais, situação, vínculo oficial, gestor derivado e documentos;
- limitar o resultado ao escopo do colaborador, conforme o [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md);
- verificar a permissão por meio da Auth API.

## O que não deve ser feito (fora do escopo)

- Edição de dados do usuário e busca de perfis, cujo recorte é `posterior`;
- consulta para a Auth API e consulta de vínculos e contagens, tratadas nas [TASK-USER-001](task-user-001-expor-consulta-de-usuario-para-a-auth-api.md) e [TASK-USER-003](task-user-003-consulta-de-vinculos-e-contagens.md).

## Regras e referências

- FEAT-USER-004 e FEAT-USER-008;
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md), `RB-GCA-105` e `RB-GCA-113-F` a `RB-GCA-113-J` (status: em revisão);
- [ADR-001 — Persistência por microsserviço](../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md) e ADR-007.

## Requisitos técnicos

- Filtros por dados de Estrutura Organizacional usam os identificadores guardados no vínculo, sem consultar o banco de outro serviço, conforme o ADR-001;
- o gestor exibido é derivado da estrutura no momento da consulta;
- parâmetro desconhecido retorna HTTP 400 com `VALIDATION_ERROR`, conforme o [ADR-011](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md).

## Dependências

Bloqueada por: [TASK-DOC-039 — Completar o contrato de Usuários para as features do MVP](../documentacao/task-doc-039-completar-contrato-de-usuarios-para-as-features.md) e [TASK-USER-005](task-user-005-implementar-cadastro-de-usuario.md).

Desbloqueia: [TASK-USER-008](../frontend/task-user-008-telas-de-usuarios.md).

## Critérios de aceite

- [ ] A busca por nome devolve os usuários cujo nome contém o texto.
- [ ] Cada filtro restringe o resultado ao valor escolhido.
- [ ] Sem o filtro de situação, usuários inativos não são devolvidos.
- [ ] Um usuário fora do escopo do colaborador não é devolvido na listagem nem no detalhe.
- [ ] O detalhe devolve dados cadastrais, situação, vínculo oficial, gestor e documentos.
- [ ] A resposta da listagem informa página, tamanho de página, total de itens e total de páginas.

## Pendências

> **PENDENTE:** definir o repositório e a branch base. O Serviço de Usuários ainda não existe no repositório de backend.

> **PENDENTE:** definir o escopo de cada perfil na consulta de usuários. A Matriz de permissões marca as consultas como condicionais, com a observação "Definir escopo da consulta".

> **PENDENTE:** definir campos de ordenação e tamanho máximo de página.
