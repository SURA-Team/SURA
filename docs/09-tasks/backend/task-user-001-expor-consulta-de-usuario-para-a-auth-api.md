---
tipo: task
status: aprovado
identificador: TASK-USER-001
execucao: concluida
modulo:
  - usuarios
  - autenticacao-e-acessos
area: backend
atualizado_em: 2026-12-04
aprovado_por: João Emanuel Danielski
aprovado_em: 2026-10-18
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/usuarios
  - modulo/autenticacao-e-acessos
  - execucao/concluida
---

# TASK-USER-001 — Expor a consulta de usuário para a Auth API

## Objetivo

Criar o Serviço de Usuários com as duas consultas que a Auth API utiliza: usuário por e-mail e usuário por identificador, ambas devolvendo a situação.

## Contexto

Módulo de Usuários. O [ADR-025](../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md) torna o Serviço de Usuários a origem do e-mail e da situação consultados pela Auth API no login, na renovação e na solicitação de redefinição de senha.

O serviço ainda não existe no repositório de backend, e o módulo não possui documentação em `docs/03-modulos/`. O contrato das consultas é escrito na [TASK-AUTH-029](task-auth-029-consumir-servico-de-usuarios-por-mock.md), a partir das necessidades da Auth API. Pelo [ADR-021](../../02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md), o mock não alcança homologação nem produção. Por isso a Auth API com o ADR-025 só é promovida a esses ambientes junto deste serviço ou depois dele.

## Escopo

- Estrutura inicial do Serviço de Usuários: aplicação Python, banco lógico próprio com credenciais exclusivas e migrações controladas pelo serviço, e imagem Docker;
- inclusão do serviço na composição do ambiente local;
- implementação das duas consultas conforme o contrato do Serviço de Usuários;
- carga inicial local com dados fictícios coerentes com os exemplos do contrato.

## Fora do escopo

- Cadastro, atualização, transferência e inativação de usuários, incluindo as operações do [ADR-016](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md);
- Overview e HLD do módulo de Usuários;
- consultas de vínculos e contagens para Estrutura Organizacional, tratadas na [TASK-ORG-005](task-org-005-consulta-de-vinculos-e-contagens.md);
- provisionamento na nuvem.

## Regras e referências

- [ADR-025 — Dados de usuário na autenticação](../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md);
- [ADR-001 — Persistência por microsserviço](../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md);
- [ADR-002 — Execução dos microsserviços em contêineres gerenciados](../../02-arquitetura/adrs/ADR-002-execucao-dos-microsservicos-em-conteineres-gerenciados.md);
- [ADR-022 — Ambiente de desenvolvimento local](../../02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md);
- [ADR-010](../../02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md), [ADR-011](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md) e [ADR-012](../../02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md), convenções das respostas;
- [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md), seções 5.3, 5.4 e 6.1.

## Requisitos técnicos

- O serviço não armazena nem recebe senhas;
- nenhum outro serviço acessa o banco do Serviço de Usuários;
- as respostas não contêm dados além dos declarados no contrato;
- os logs não registram e-mail completo nem outro dado pessoal desnecessário.

## Critérios de aceite

- [x] O serviço sobe na composição local com banco lógico próprio, e o usuário de banco de outro serviço não consegue ler esse banco.
- [x] A consulta por e-mail de usuário existente devolve identificador, e-mail e situação conforme o contrato.
- [x] A consulta por identificador de usuário existente devolve identificador, e-mail e situação conforme o contrato.
- [x] A consulta de usuário inexistente devolve a resposta de não encontrado declarada no contrato.
- [x] Uma consulta com parâmetro inválido ou desconhecido devolve HTTP 400 com `VALIDATION_ERROR`.
- [x] O `auth-api` configurado para o serviço real, e não para o mock, conclui login e renovação na composição local.
- [x] O banco do serviço não possui coluna de senha nem de hash de senha.

## Estado da entrega

Código: [SURA#50](https://github.com/SURA-Team/SURA/pull/50), mesclado na `dev` em 2026-10-18. O critério da auth-api real dependia da [TASK-AUTH-030](task-auth-030-separar-credencial-e-consultar-servico-de-usuarios.md), entregue no [SURA#69](https://github.com/SURA-Team/SURA/pull/69); este registro só recebe merge depois do merge do SURA#69 na `dev`.

| Critério | Situação | Evidência |
|---|---|---|
| Sobe com banco próprio; outro serviço não lê o banco | Atendido | Compose isolado de 2026-10-12: `users-api` saudável com `sura_usuarios`; `psql -U sura_auth -d sura_usuarios` → `permission denied for database "sura_usuarios"` |
| Consulta por e-mail conforme o contrato | Atendido | teste de contrato e contêiner: 200 com `user-1`, `adriana.almeida@exemplo.com`, `active` |
| Consulta por identificador conforme o contrato | Atendido | teste de contrato e contêiner: 200 com `user-2`, `inactive` |
| Inexistente → não encontrado do contrato | Atendido | teste de contrato e contêiner: 404 `USER_NOT_FOUND` |
| Parâmetro inválido ou desconhecido → 400 `VALIDATION_ERROR` | Atendido | teste de contrato com 6 casos e contêiner |
| auth-api no serviço real conclui login e renovação | Atendido | Compose isolado de 2026-10-18 com o SURA#69: `AUTH_USERS_API_BASE_URL=http://users-api:8020/api/v1`, login de `admin@sura.local` (`dev-user-local`) e duas renovações com HTTP 200 |
| Banco sem coluna de senha nem de hash | Atendido | teste de migração e `information_schema` |

## Pendências

> **PENDENTE:** a forma como o Serviço de Usuários autentica a Auth API depende de ADR próprio sobre autenticação entre serviços, ainda não criado. Sem essa decisão, as consultas não podem ser expostas fora do ambiente local.
