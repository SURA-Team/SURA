---
tipo: task
status: rascunho
identificador: TASK-DOC-039
execucao:
modulo: usuarios
area: documentacao
atualizado_em: 2026-10-03
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - area/documentacao
  - modulo/usuarios
---

# TASK-DOC-039 — Completar o contrato de Usuários para as features da entrega de 23/10

## Objetivo

Acrescentar ao contrato do Serviço de Usuários as operações de cadastro, listagem, detalhe e busca de usuários, e o motivo na inativação, exigidos pelas Feature Specs da entrega de 23/10.

## Contexto

Categoria: documentação. Módulo: Usuários.

A [TASK-DOC-030](task-doc-030-elaborar-contrato-openapi-de-usuarios.md) cria o contrato com a consulta de vínculos e contagens, a transferência e a inativação, e deixa fora "cadastro, consulta e atualização de dados funcionais". A [TASK-DOC-031](task-doc-031-registrar-papeis-e-permissoes-no-contrato-de-estrutura.md) acrescenta perfis e permissões. As Feature Specs da entrega de 23/10 pedem:

- [FEAT-USER-002 — Cadastro de usuário com documentos](../../03-modulos/usuarios/features/feat-user-002-cadastro-de-usuario-com-documentos.md): cadastro com vínculo oficial e documentos;
- [FEAT-USER-004 — Consulta e edição de usuários](../../03-modulos/usuarios/features/feat-user-004-consulta-e-edicao-de-usuarios.md): listagem e detalhe. A edição tem recorte `posterior`;
- [FEAT-USER-006 — Inativação de usuário com motivo e lista restritiva](../../03-modulos/usuarios/features/feat-user-006-inativacao-de-usuario.md): motivo obrigatório na inativação;
- [FEAT-USER-008 — Busca de usuários e perfis](../../03-modulos/usuarios/features/feat-user-008-busca-de-usuarios-e-perfis.md): busca de usuários. A busca de perfis tem recorte `posterior`.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-039-contrato-de-usuarios-para-as-features`
- **Branch base:** `main`

## O que deve ser feito (escopo)

- Declarar o cadastro de usuário, com dados cadastrais, vínculo oficial (propriedade, setor e cargo) e identificadores dos documentos no Serviço de Arquivos, conforme o [ADR-015](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md);
- declarar a listagem paginada e o detalhe de usuário, com situação, vínculo oficial, gestor derivado e documentos;
- declarar os parâmetros de busca e filtros da listagem: texto, situação, propriedade, setor, cargo e data de cadastro;
- acrescentar o motivo obrigatório ao corpo de `POST /users/{id}/inactivate`;
- declarar a permissão de cada operação em `x-sura-permissao`.

## O que não deve ser feito (fora do escopo)

- Pré-cadastro, link de acesso, edição de dados, transferência com aceite e busca de perfis, cujo recorte é `posterior`;
- lista restritiva, que depende de decisão;
- implementação, tratada nas Tasks de backend.

## Regras e referências

- [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md), que reserva transferência e inativação a operações próprias;
- [ADR-025 — Dados de usuário na autenticação](../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md), que proíbe senha no Serviço de Usuários;
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md), `RB-GCA-097` a `RB-GCA-099-D`, `RB-GCA-104-A` e `RB-GCA-105` a `RB-GCA-105-F` (status: em revisão);
- [Convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md) e os ADR-010, ADR-011, ADR-012 e ADR-019.

## Dependências

Bloqueada por: [TASK-DOC-030 — Elaborar o contrato OpenAPI do Serviço de Usuários](task-doc-030-elaborar-contrato-openapi-de-usuarios.md), que cria o arquivo.

Desbloqueia: [TASK-USER-005](../backend/task-user-005-implementar-cadastro-de-usuario.md), [TASK-USER-006](../backend/task-user-006-implementar-listagem-detalhe-e-busca-de-usuarios.md) e [TASK-USER-007](../backend/task-user-007-registrar-motivo-na-inativacao.md).

## Entregáveis

Contrato do Serviço de Usuários atualizado em `rascunhos/04-contratos/openapi/`, espelhando o caminho de destino.

## Critérios de aceite

- [ ] O contrato declara o cadastro de usuário com propriedade, setor e cargo obrigatórios.
- [ ] O cadastro não tem campo de gestor nem de senha.
- [ ] O contrato declara a listagem paginada e o detalhe de usuário.
- [ ] A listagem aceita texto de busca e os filtros de situação, propriedade, setor, cargo e data de cadastro.
- [ ] Sem o filtro de situação, a descrição registra que os inativos não são devolvidos.
- [ ] `POST /users/{id}/inactivate` exige o motivo no corpo.
- [ ] Toda operação tem `x-sura-permissao`, e todo código de erro consta do catálogo do ADR-019.
- [ ] O arquivo passa em `npx @redocly/cli lint`, e os exemplos são consistentes com os schemas.

## Pendências

> **PENDENTE:** definir os dados cadastrais do usuário e quais são obrigatórios. A pendência está na FEAT-USER-002.

> **PENDENTE:** definir o catálogo de motivos de inativação ou se o motivo é texto livre. A pendência está na FEAT-USER-006.

> **PENDENTE:** definir a lista de documentos, os tipos aceitos e o tamanho. Item `INV-001` do [Inventário de anotações da TASK-DOC-027](inventario-task-doc-027.md).
