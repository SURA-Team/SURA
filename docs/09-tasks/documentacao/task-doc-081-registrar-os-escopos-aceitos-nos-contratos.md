---
tipo: task
status: aprovado
identificador: TASK-DOC-081
modulo:
  - usuarios
  - estrutura-organizacional
area: documentacao
atualizado_em: 2026-10-29
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-29
tags:
  - tipo/task
  - status/aprovado
  - area/documentacao
  - modulo/usuarios
  - modulo/estrutura-organizacional
---

# TASK-DOC-081 — Registrar os escopos aceitos nos contratos de Usuários e de Estrutura Organizacional

## Objetivo

Levar aos contratos OpenAPI de Usuários e de Estrutura Organizacional os escopos aceitos (`allowedScopes`) decididos na TASK-DOC-051, para que contrato, matrizes de permissões e catálogos registrados digam a mesma coisa.

## Contexto

Categoria: documentação. Módulos: Usuários e Estrutura Organizacional. Origem: [TASK-DOC-051 — Finalizar a Matriz de permissões da Estrutura Organizacional](../../09-tasks/documentacao/task-doc-051-finalizar-a-matriz-de-permissoes-da-estrutura-organizacional.md).

Por decisões de Eduardo Kipper de 2026-10-22 e 2026-10-28, os escopos aceitos passam a ser:

| Permissão | Escopos aceitos | Situação no contrato | Situação no catálogo registrado |
| --- | --- | --- | --- |
| `structures.properties.read` | `property` | Não informa | Sem escopo (TASK-ORG-020, D6) |
| `structures.properties.manage` | `property` | Fala em "com ou sem escopo", mas não informa os escopos aceitos | Sem escopo |
| Demais `structures.*` | Nenhum | Não informa | Sem escopo |
| `users.users.read` | `property` e `sector` | Não informa | Sem escopo |
| `users.links.read` | `property` | Não informa | Sem escopo |
| `users.invitations.create` e `users.users.transfer` | `property` e `sector` | Informa | `property` e `sector` |
| `users.personalData.read`, `users.users.inactivate`, `users.roles.*`, `users.jobTitleRoles.update`, `users.userRoles.update` e `users.adminRole.assign` | Nenhum | Não informa, exceto `users.adminRole.assign` | Sem escopo |

O [README dos contratos OpenAPI](../../04-contratos/openapi/README.md) e a descrição do [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml) dizem que Usuários não tem matriz de permissões. A TASK-DOC-051 criou as matrizes de Usuários e de Arquivos.

A [FEAT-USER-004 — Consulta e edição de usuários](../../03-modulos/usuarios/features/feat-user-004-consulta-e-edicao-de-usuarios.md) e a [TASK-USER-006](../../09-tasks/backend/task-user-006-implementar-listagem-detalhe-e-busca-de-usuarios.md) têm a pendência "definir o escopo de cada perfil na consulta", que se apoiava nas marcações por perfil da versão anterior da Matriz de Estrutura Organizacional.

Na revisão do [PR #223](https://github.com/SURA-Team/docs-sura/pull/223), Guilherme Fischer apontou, em 2026-10-29, outros documentos que continuam citando os perfis da versão anterior da Matriz (Recursos Humanos, Coordenação, Direção e outros), uma pendência resolvida pela TASK-DOC-051 ou o status "em revisão" da Matriz:

| Documento | Ponto |
| --- | --- |
| [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml) | Linhas 1445, 2117 e 2161: "desenho provisório" que aguardava a decisão sobre quem inativa e reativa |
| [ADR-013 — Identidade e papéis na autenticação](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md) | Linha 67: perfis avaliados pela Matriz |
| [FEAT-ORG-001 — Cadastro e manutenção de propriedades](../../03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md) | Linha 131: `PENDENTE` sobre quem inativa, resolvido na TASK-DOC-051 |
| [FEAT-ORG-006 — Histórico de propriedades, setores e cargos](../../03-modulos/estrutura-organizacional/features/feat-org-006-historico-da-estrutura-organizacional.md) | Linhas 26 e 83: atores por perfil e status "em revisão" |
| [TASK-DOC-064 — Definir o histórico e o "Ver alterações" da Estrutura Organizacional](../../09-tasks/documentacao/task-doc-064-historico-e-ver-alteracoes.md) | Linha 81 |
| [FEAT-USER-007 — Histórico de usuários e perfis](../../03-modulos/usuarios/features/feat-user-007-historico-de-usuarios-e-perfis.md) | Linha 27: ator por perfil e status "em revisão" |
| [Especificação de UX/UI — Estrutura Organizacional](../../05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md) | Linha 652: "RH e Administrador" |
| [Discovery de busca global entre módulos](../../01-produto/discovery-e-pesquisas/discovery-de-busca-global-entre-modulos.md) | Hipótese H4: perfis da Matriz |

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-081-escopos-aceitos-nos-contratos`
- **Branch base:** `main`
- **Responsável:** PENDENTE

## Escopo

- Registrar os escopos aceitos de cada permissão nos contratos de Usuários e de Estrutura Organizacional, na descrição geral ou junto da operação, conforme o padrão já usado para `users.invitations.create`;
- registrar no contrato de Estrutura Organizacional o efeito do escopo `property` em `structures.properties.read` (a consulta e os colaboradores vinculados se limitam à propriedade de quem recebe a permissão) e em `structures.properties.manage` (candidato a responsável apenas da própria propriedade);
- registrar no contrato de Usuários o efeito do escopo em `users.users.read` e em `users.links.read`;
- atualizar o README dos contratos OpenAPI e a descrição do contrato de Usuários para apontar para as matrizes de Usuários, de Estrutura Organizacional e de Arquivos;
- resolver a pendência de escopo da FEAT-USER-004 e da TASK-USER-006 por nova versão em `rascunhos/`, apontando para a Matriz de Usuários;
- reduzir a seção 5 da Matriz de Permissões — Estrutura Organizacional a uma referência à Matriz de Permissões — Usuários;
- atualizar os documentos da tabela do Contexto, trocando os perfis da versão anterior da Matriz pelas permissões, retirando o "desenho provisório" e o `PENDENTE` já decididos e corrigindo o status citado da Matriz;
- criar em `rascunhos/09-tasks/backend/` as Tasks de atualização dos catálogos do `org-api` e do `users-api`.

Os documentos `aprovado` recebem nova versão em `rascunhos/`, no caminho espelhado, para aprovação do autor.

## Fora do escopo

- A avaliação do escopo nas operações, na [TASK-DOC-075](../../09-tasks/documentacao/task-doc-075-definir-a-avaliacao-do-escopo-das-permissoes.md) (documentação) e na TASK-USER-035 (backend);
- as permissões de Arquivos e o acesso por pastas, na TASK-DOC-082;
- os responsáveis de propriedade e de setor, na TASK-DOC-083.

## Regras e referências

- [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), seção "Escopo das permissões condicionais";
- [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md);
- [Matriz de Permissões — Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md), [Matriz de Permissões — Usuários](../../03-modulos/usuarios/matriz-de-permissoes.md) e [Matriz de Permissões — Arquivos](../../03-modulos/arquivos/matriz-de-permissoes.md);
- [TASK-USER-014](../../09-tasks/backend/task-user-014-registrar-catalogo-de-permissoes-de-usuarios.md) e [TASK-ORG-020](../../09-tasks/backend/task-org-020-opcoes-do-formulario-e-responsaveis-de-propriedade.md), que registraram os catálogos.

## Dependências

- TASK-DOC-051, com as matrizes de Usuários e de Arquivos promovidas;
- relação com a TASK-DOC-075: a regra de avaliação do escopo deve considerar os escopos aceitos registrados aqui.

## Critérios de aceite

- [ ] Cada permissão `structures.*` e `users.*` dos contratos tem os escopos aceitos informados, iguais aos da tabela do Contexto.
- [ ] O contrato de Estrutura Organizacional descreve o efeito do escopo `property` em `structures.properties.read` e em `structures.properties.manage`.
- [ ] O contrato de Usuários descreve o efeito do escopo em `users.users.read` e em `users.links.read`.
- [ ] Nenhum documento de `docs/` diz que Usuários não tem matriz de permissões.
- [ ] A FEAT-USER-004 e a TASK-USER-006 não têm mais a pendência de escopo por perfil na consulta, em nova versão submetida aos autores.
- [ ] Nenhum documento da tabela do Contexto cita os perfis da versão anterior da Matriz, o `PENDENTE` sobre quem inativa, o "desenho provisório" da inativação ou o status "em revisão" da Matriz de Estrutura Organizacional.
- [ ] As Tasks de backend de atualização dos catálogos do `org-api` e do `users-api` existem em `rascunhos/09-tasks/backend/`.
- [ ] Os campos de aprovação dos documentos alterados não foram preenchidos pela IA.

## Pendências

> **PENDENTE:** definir o comportamento de quem recebe `structures.properties.manage` com escopo `property` e ainda não tem vínculo com nenhuma propriedade, por exemplo para ser responsável de uma propriedade nova. Decidir com Eduardo Kipper nesta Task, alinhado com a TASK-DOC-075.
