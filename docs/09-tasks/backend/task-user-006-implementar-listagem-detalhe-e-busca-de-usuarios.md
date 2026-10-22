---
tipo: task
status: aprovado
identificador: TASK-USER-006
execucao: concluida
modulo: usuarios
area: backend
atualizado_em: 2026-10-22
aprovado_por: João Emanuel Danielski
aprovado_em: 2026-10-22
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/usuarios
  - execucao/concluida
---

# TASK-USER-006 — Implementar a listagem, o detalhe e a busca de usuários

## Objetivo

Implementar no Serviço de Usuários a listagem paginada com busca e filtros e o detalhe de usuário, conforme a FEAT-USER-004 e a FEAT-USER-008.

## Contexto

Categoria: backend. Módulo: Usuários.

Fazem parte do recorte do MVP a listagem e o detalhe da [FEAT-USER-004 — Consulta e edição de usuários](../../03-modulos/usuarios/features/feat-user-004-consulta-e-edicao-de-usuarios.md) e a busca de usuários da [FEAT-USER-008 — Busca de usuários e perfis](../../03-modulos/usuarios/features/feat-user-008-busca-de-usuarios-e-perfis.md). A edição e a busca de perfis têm recorte `posterior`. As operações entram no contrato pela [TASK-DOC-039](../documentacao/task-doc-039-completar-contrato-de-usuarios-para-as-features.md).

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/users-api`
- **Branch de trabalho:** `feature/task-user-006-listagem-detalhe-e-busca-de-usuarios`, no [SURA#90](https://github.com/SURA-Team/SURA/pull/90)
- **Branch base:** `dev`
- **Responsável:** João Emanuel Danielski

## O que deve ser feito (escopo)

- Implementar a listagem paginada de usuários, com texto de busca e os filtros de situação, propriedade, setor, cargo e data de cadastro;
- ocultar os usuários inativos quando o filtro de situação não é informado;
- implementar o detalhe do usuário, com dados cadastrais, situação, vínculo oficial, gestor derivado e documentos (exceto CPF, endereço, documentos e o gestor do Setor × Propriedade; ver Fora do escopo);
- limitar o resultado ao escopo do colaborador, conforme o [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) (ver Fora do escopo);
- verificar a permissão por meio da Auth API.

## O que não deve ser feito (fora do escopo)

- Edição de dados do usuário e busca de perfis, cujo recorte é `posterior`;
- consulta para a Auth API e consulta de vínculos e contagens, tratadas nas [TASK-USER-001](task-user-001-expor-consulta-de-usuario-para-a-auth-api.md) e [TASK-USER-003](task-user-003-consulta-de-vinculos-e-contagens.md);
- a limitação do resultado ao escopo do colaborador, que depende da avaliação de escopo do ADR-007, ainda não implementada em nenhum serviço. Por decisão de Eduardo Kipper em 2026-10-22, registrada na [revisão do docs-sura#155](https://github.com/SURA-Team/docs-sura/pull/155#pullrequestreview-5615644711), o critério de aceite correspondente sai desta Task (ver Pendências);
- CPF, endereço e documentos no detalhe, que o Serviço de Usuários ainda não guarda, e o gestor do Setor × Propriedade (`RN-ORG-114`), que o contrato de Estrutura Organizacional ainda não expõe. Por decisão de Eduardo Kipper em 2026-10-22, registrada na [revisão do docs-sura#155](https://github.com/SURA-Team/docs-sura/pull/155#pullrequestreview-5615644711), o critério "O detalhe devolve dados cadastrais, situação, vínculo oficial, gestor e documentos" foi dividido: a parte entregue fica nesta Task, e esta parte sai dela (ver Pendências).

## Regras e referências

- FEAT-USER-004 e FEAT-USER-008;
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md), `RN-ORG-113` e ` (status: em revisão);
- [ADR-001 — Persistência por microsserviço](../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md) e ADR-007.

## Requisitos técnicos

- Filtros por dados de Estrutura Organizacional usam os identificadores guardados no vínculo, sem consultar o banco de outro serviço, conforme o ADR-001;
- o gestor exibido é derivado da estrutura no momento da consulta;
- parâmetro desconhecido retorna HTTP 400 com `VALIDATION_ERROR`, conforme o [ADR-011](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md).

## Dependências

Bloqueada por: [TASK-DOC-039 — Completar o contrato de Usuários para as features do MVP](../documentacao/task-doc-039-completar-contrato-de-usuarios-para-as-features.md) e [TASK-USER-005](task-user-005-implementar-cadastro-de-usuario.md).

Desbloqueia: [TASK-USER-008](../frontend/task-user-008-telas-de-usuarios.md).

## Critérios de aceite

- [x] A busca por nome devolve os usuários cujo nome contém o texto.
- [x] Cada filtro restringe o resultado ao valor escolhido.
- [x] Sem o filtro de situação, usuários inativos não são devolvidos.
- [x] O detalhe devolve os dados cadastrais guardados pelo Serviço de Usuários, a situação, o vínculo oficial e o gestor da propriedade.
- [x] A resposta da listagem informa página, tamanho de página, total de itens e total de páginas.

## Pendências

> **PENDENTE:** definir o escopo de cada perfil na consulta de usuários. A Matriz de permissões marca as consultas como condicionais, com a observação "Definir escopo da consulta". Falta também a Task que implementa a avaliação de escopo do ADR-007 no Serviço de Usuários. Até lá, só `users.users.read` sem escopo consulta: com escopo, a listagem e o detalhe retornam HTTP 403 com `FORBIDDEN` (fail closed). Por decisão de Eduardo Kipper em 2026-10-22, registrada na [revisão do docs-sura#155](https://github.com/SURA-Team/docs-sura/pull/155#pullrequestreview-5615644711), saiu desta Task o critério "Um usuário fora do escopo do colaborador não é devolvido na listagem nem no detalhe".

> **PENDENTE:** definir no contrato de Estrutura Organizacional a operação que informa o responsável do Setor × Propriedade (`RN-ORG-114`). Até lá, o gestor do detalhe é o responsável da propriedade (`RN-ORG-115`), por decisão de João Emanuel Danielski em 2026-10-21, e é omitido quando a propriedade não tem responsável. O gestor do Setor × Propriedade saiu do critério do detalhe por decisão de Eduardo Kipper em 2026-10-22, registrada na [revisão do docs-sura#155](https://github.com/SURA-Team/docs-sura/pull/155#pullrequestreview-5615644711).

> **PENDENTE:** o Serviço de Usuários ainda não guarda CPF, endereço nem documentos. O detalhe e a listagem os omitem, e `documentFileIds` vem vazio; por isso, `users.personalData.read` ainda não tem efeito. CPF, endereço e documentos saíram do critério do detalhe por decisão de Eduardo Kipper em 2026-10-22, registrada na [revisão do docs-sura#155](https://github.com/SURA-Team/docs-sura/pull/155#pullrequestreview-5615644711).

> **PENDENTE:** registrar no contrato de Usuários o que a implementação já faz, por decisão de João Emanuel Danielski em 2026-10-21: com Estrutura Organizacional indisponível, o detalhe e a listagem retornam HTTP 503 com `SERVICE_UNAVAILABLE`; `createdFrom` e `createdTo` são dias em UTC; os filtros de vínculo não encontram o usuário inativo, que é devolvido sem vínculo oficial e sem gestor; e o convite cujo primeiro envio não foi concluído fica fora da listagem e retorna HTTP 404 no detalhe.

> **PENDENTE:** criar índices para a busca por texto e para `users.status` e `users.created_at`.

Resolvidas em 2026-10-22:

- **Repositório e branch:** o Serviço de Usuários existe em `services/users-api` do `SURA-Team/SURA`, com base `dev`;
- **Ordenação e tamanho de página:** o contrato de Usuários define a ordenação por `name` ou `createdAt`, com `name` crescente como padrão, e a página padrão de 20 itens, com máximo de 100, por decisão de Eduardo Kipper em 2026-10-06.
