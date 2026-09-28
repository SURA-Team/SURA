---
tipo: task
status: aprovado
identificador: TASK-AUTH-030
modulo: autenticacao-e-acessos
area: backend
atualizado_em: 2026-09-28
aprovado_por: Eduardo Kipper
aprovado_em: 2026-09-28
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/autenticacao-e-acessos
---

# TASK-AUTH-030 — Separar a credencial e consultar o Serviço de Usuários

## Objetivo

Manter no banco da Auth API somente a credencial do usuário e passar a obter e-mail e situação do Serviço de Usuários no login, na renovação e na solicitação de redefinição de senha, com HTTP 503 e `SERVICE_UNAVAILABLE` quando ele estiver indisponível.

## Contexto

Módulo de Autenticação e Acessos. O [ADR-025](../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md) mantém o hash da senha na Auth API e atribui e-mail e situação ao Serviço de Usuários, consultado de forma síncrona, sem cópia local e sem cache.

Estado atual do `auth-api`:

- a tabela `users` guarda identificador, e-mail, hash da senha, situação e papéis;
- o repositório de usuários é selecionado entre `memory` e `postgres` por `USER_REPOSITORY_BACKEND`;
- o login localiza o usuário pelo e-mail no repositório local;
- a renovação não consulta a situação atual do usuário: lê a situação gravada no registro do refresh token e, na ausência dela, assume usuário ativo. Um usuário inativado depois do login continua renovando, o que descumpre `RN-AUTH-03`;
- toda falha de login responde HTTP 401.

Nenhum ambiente hospedado existe: a [TASK-INFRA-005](../infraestrutura/task-infra-005-contratar-a-aws-e-configurar-as-contas.md) ainda não contratou a AWS, e os dados locais são fictícios.

## Escopo

- Migração Alembic que reduz a tabela de usuários da Auth API à credencial: identificador do usuário no Serviço de Usuários, hash da senha e datas de criação e atualização;
- login: localizar o usuário pelo e-mail no Serviço de Usuários, verificar a situação (`RN-AUTH-01`) e verificar a senha contra o hash local;
- renovação: consultar a situação do usuário no Serviço de Usuários a cada renovação (`RN-AUTH-03`), deixando de usar a situação gravada no refresh token;
- solicitação de redefinição de senha: localizar o usuário pelo e-mail no Serviço de Usuários;
- responder HTTP 503 com `SERVICE_UNAVAILABLE` nessas três operações quando o Serviço de Usuários estiver indisponível, sem emitir token nem enviar código;
- adaptar a criação do usuário de desenvolvimento para gravar apenas a credencial de um identificador presente nos exemplos do contrato do Serviço de Usuários.

## Fora do escopo

- Contrato de rascunho, mock e cliente HTTP do Serviço de Usuários, tratados na [TASK-AUTH-029](task-auth-029-consumir-servico-de-usuarios-por-mock.md);
- declaração de `SERVICE_UNAVAILABLE` no contrato, tratada na [TASK-DOC-029](../documentacao/task-doc-029-registrar-service-unavailable-no-catalogo-e-no-contrato.md);
- resolução de papéis e permissões em Estrutura Organizacional, tratada na [TASK-AUTH-018](task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md). A coluna de papéis permanece até essa entrega;
- implementação do Serviço de Usuários, tratada na [TASK-USER-001](task-user-001-expor-consulta-de-usuario-para-a-auth-api.md).

## Regras e referências

- [ADR-025 — Dados de usuário na autenticação](../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md);
- [ADR-006 — Proteção e armazenamento de senhas](../../02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md), quanto ao formato do hash e à regravação no login;
- [ADR-021 — Mocks de dependências entre serviços](../../02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md), seção "Limites de uso";
- [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md), `RN-AUTH-01` e `RN-AUTH-03`;
- [HLD do módulo de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/hld-do-modulo.md), seção 4;
- `RNF-SEG-07`, quanto à resposta neutra da redefinição de senha.

## Requisitos técnicos

- O banco da Auth API não armazena e-mail nem situação do usuário;
- a Auth API não mantém cache do resultado das consultas ao Serviço de Usuários;
- a verificação e a regravação do hash continuam locais, e a senha nunca é enviada ao Serviço de Usuários;
- quando o usuário existe e o serviço responde, a solicitação de redefinição mantém a resposta neutra de `RNF-SEG-07`;
- o comportamento que depende do serviço real é verificado contra ele antes da promoção a homologação, conforme o ADR-021.

## Critérios de aceite

- [ ] Após a migração, a tabela de credenciais não possui colunas de e-mail nem de situação.
- [ ] Um login com e-mail e senha válidos de usuário ativo no Serviço de Usuários emite tokens.
- [ ] Um login de usuário cuja situação impede autenticação retorna HTTP 401 com `AUTH_LOGIN_FAILED`.
- [ ] Uma renovação de usuário inativado depois do login retorna HTTP 401 com `AUTH_REFRESH_FAILED`.
- [ ] Com o Serviço de Usuários indisponível, login e renovação retornam HTTP 503 com `SERVICE_UNAVAILABLE` e nenhum token é emitido.
- [ ] Com o Serviço de Usuários indisponível, a solicitação de redefinição retorna HTTP 503 com `SERVICE_UNAVAILABLE` e nenhum código é enviado.
- [ ] Duas renovações seguidas geram duas consultas ao Serviço de Usuários.
- [ ] A variável `USER_REPOSITORY_BACKEND` não seleciona mais a origem de e-mail e situação.
- [ ] Os critérios que dependem do Serviço de Usuários estão marcados como verificados contra o mock ou contra o serviço real.

## Pendências

Nenhuma.
