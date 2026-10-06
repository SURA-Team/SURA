---
tipo: task
status: rascunho
identificador: TASK-DOC-039
execucao: concluida
modulo: usuarios
area: documentacao
atualizado_em: 2026-10-06
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-06
tags:
  - tipo/task
  - status/rascunho
  - execucao/concluida
  - area/documentacao
  - modulo/usuarios
---

# TASK-DOC-039 — Completar o contrato de Usuários para as features do MVP

## Objetivo

Acrescentar ao contrato do Serviço de Usuários as operações de cadastro, listagem, detalhe e busca de usuários, e o motivo na inativação, exigidos pelas Feature Specs do MVP.

## Contexto

Categoria: documentação. Módulo: Usuários.

A [TASK-DOC-030](task-doc-030-elaborar-contrato-openapi-de-usuarios.md) cria o contrato com a consulta de vínculos e contagens, a transferência e a inativação, e deixa fora "cadastro, consulta e atualização de dados funcionais". A [TASK-DOC-031](task-doc-031-registrar-papeis-e-permissoes-no-contrato-de-estrutura.md) acrescenta perfis e permissões. As Feature Specs do MVP pedem:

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
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md), `, `RN-USER-83` e ` (status: em revisão);
- [Convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md) e os ADR-010, ADR-011, ADR-012 e ADR-019.

## Dependências

Bloqueada por: [TASK-DOC-030 — Elaborar o contrato OpenAPI do Serviço de Usuários](task-doc-030-elaborar-contrato-openapi-de-usuarios.md), que cria o arquivo.

Desbloqueia: [TASK-USER-005](../backend/task-user-005-implementar-cadastro-de-usuario.md), [TASK-USER-006](../backend/task-user-006-implementar-listagem-detalhe-e-busca-de-usuarios.md) e [TASK-USER-007](../backend/task-user-007-registrar-motivo-na-inativacao.md).

## Entregáveis

Contrato do Serviço de Usuários atualizado em `rascunhos/04-contratos/openapi/`, espelhando o caminho de destino.

## Critérios de aceite

- [x] O contrato declara o cadastro de usuário com propriedade, setor e cargo obrigatórios.
- [x] O cadastro não tem campo de gestor nem de senha.
- [x] O contrato declara a listagem paginada e o detalhe de usuário.
- [x] A listagem aceita texto de busca e os filtros de situação, propriedade, setor, cargo e data de cadastro.
- [x] Sem o filtro de situação, a descrição registra que os inativos não são devolvidos.
- [x] `POST /users/{id}/inactivate` exige o motivo no corpo.
- [x] Toda operação tem `x-sura-permissao`, e todo código de erro consta do catálogo do ADR-019.
- [x] O arquivo passa em `npx @redocly/cli lint`, e os exemplos são consistentes com os schemas.

Evidência do critério sobre o catálogo: `VALIDATION_ERROR`, `FORBIDDEN` e `AUTH_ACCESS_TOKEN_FAILED` constam do catálogo vigente do [ADR-019](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md); `USER_NOT_FOUND`, `USER_ALREADY_INACTIVE` e `USER_IS_LAST_PROPERTY_MANAGER` constam da revisão proposta do ADR-019, feita pela [TASK-DOC-030](task-doc-030-elaborar-contrato-openapi-de-usuarios.md); e `SERVICE_UNAVAILABLE` foi acrescentado ao catálogo do ADR-019 pela seção "Código de erro" do [ADR-025 — Dados de usuário na autenticação](../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md), aceito, cujo registro no texto do ADR-019 é feito pela [TASK-DOC-029](task-doc-029-registrar-service-unavailable-no-catalogo-e-no-contrato.md). A evidência pelo ADR-025 foi aceita por Eduardo Kipper em 2026-10-06.

## Pendências

> **PENDENTE:** definir os dados cadastrais do usuário e quais são obrigatórios. A pendência está na FEAT-USER-002. O contrato declara o mínimo sustentado pelas fontes — nome, e-mail e vínculo oficial — e mantém o restante como `PENDENTE`.

> **PENDENTE:** em 2026-10-06, Eduardo Kipper decidiu que o pré-cadastro ([FEAT-USER-001 — Pré-cadastro de usuário](../../03-modulos/usuarios/features/feat-user-001-pre-cadastro-de-usuario.md)) deve entrar no MVP, porque o RH não tem o e-mail pessoal do colaborador e esses dados chegam pelo pré-cadastro. A revisão do recorte e o contrato do pré-cadastro serão tratados em Task separada e podem mudar a origem do nome e do e-mail exigidos no cadastro. Há conflito entre a pré-condição da [FEAT-USER-002 — Cadastro de usuário com documentos](../../03-modulos/usuarios/features/feat-user-002-cadastro-de-usuario-com-documentos.md) ("existe um pré-cadastro") e o cadastro declarado no contrato, que não referencia o pré-cadastro. A pendência está registrada em `createUser` e `UserInput`.

Os nomes de propriedade, setor e cargo do vínculo oficial no detalhe e na listagem são resolvidos pelo Serviço de Usuários em Estrutura Organizacional, conforme decisão de Eduardo Kipper em 2026-10-06. O comportamento na indisponibilidade de Estrutura Organizacional continua `PENDENTE` em `getUser`.

O motivo da inativação foi decidido por Eduardo Kipper em 2026-10-06: texto livre e obrigatório, sem catálogo de motivos. A lista restritiva continua fora do escopo e pendente na FEAT-USER-006.

> **PENDENTE:** definir a lista de documentos, os tipos aceitos e o tamanho. Item `INV-001` do [Inventário de anotações da TASK-DOC-027](inventario-task-doc-027.md).
