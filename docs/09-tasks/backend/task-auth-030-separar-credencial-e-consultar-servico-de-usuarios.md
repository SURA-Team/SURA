---
tipo: task
status: aprovado
identificador: TASK-AUTH-030
modulo: autenticacao-e-acessos
area: backend
atualizado_em: 2026-10-02
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-02
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/autenticacao-e-acessos
---

# TASK-AUTH-030 — Separar a credencial e consultar o Serviço de Usuários

## Objetivo

Remover da Auth API a cópia local de e-mail e situação do usuário, mantendo temporariamente os dados locais de papéis até que sua substituição seja implementada, e passar a obter e-mail e situação do Serviço de Usuários no login, na renovação e na solicitação de redefinição de senha, com HTTP 503 e `SERVICE_UNAVAILABLE` quando ele estiver indisponível.

## Contexto

Módulo de Autenticação e Acessos. O [ADR-025 — Dados de usuário na autenticação](../../../docs/02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md) mantém o hash da senha na Auth API e atribui e-mail e situação ao Serviço de Usuários, consultado de forma síncrona, sem cópia local e sem cache.

Estado atual do `auth-api`:

- a tabela `users` guarda identificador, e-mail, hash da senha, situação e papéis;
- o repositório de usuários é selecionado entre `memory` e `postgres` por `USER_REPOSITORY_BACKEND`;
- o login localiza o usuário pelo e-mail no repositório local;
- a renovação não consulta a situação atual do usuário: lê a situação gravada no registro do refresh token e, na ausência dela, assume usuário ativo. Um usuário inativado depois do login continua renovando, o que descumpre `RN-AUTH-03`;
- toda falha de login responde HTTP 401.

Esta entrega é uma migração de transição. Ela remove somente e-mail e situação da persistência local. As colunas e os dados de papéis permanecem temporariamente na Auth API para preservar a autorização atual enquanto a resolução de papéis e permissões no Serviço de Usuários não estiver implementada, conforme a revisão de 2026-10-02 do ADR-007. A futura `TASK-AUTH-018` ainda está em rascunho e não é fonte de requisitos desta task.

Nenhum ambiente hospedado existe: a contratação da AWS está prevista na `TASK-INFRA-005`, ainda em rascunho e sem valor de decisão, e os dados locais são fictícios.

## Escopo

- Migração Alembic que remove da tabela de usuários da Auth API **somente** as colunas de e-mail e situação;
- preservação temporária, sem alteração de valores, das colunas e dos dados de papéis existentes;
- manutenção do identificador do usuário no Serviço de Usuários, do hash da senha e das datas de criação e atualização;
- login: localizar o usuário pelo e-mail no Serviço de Usuários, verificar a situação (`RN-AUTH-01`) e verificar a senha contra o hash local;
- renovação: consultar a situação do usuário no Serviço de Usuários a cada renovação (`RN-AUTH-03`), deixando de usar a situação gravada no refresh token;
- solicitação de redefinição de senha: localizar o usuário pelo e-mail no Serviço de Usuários;
- responder HTTP 503 com `SERVICE_UNAVAILABLE` nessas três operações quando o Serviço de Usuários estiver indisponível, sem emitir token nem enviar código;
- adaptar a criação do usuário de desenvolvimento para gravar a credencial de um identificador presente nos exemplos do contrato do Serviço de Usuários e manter os papéis temporários necessários ao fluxo atual.

## Fora do escopo

- Contrato de rascunho, mock e cliente HTTP do Serviço de Usuários, tratados na [TASK-AUTH-029 — Consumir o Serviço de Usuários por mock](../../../docs/09-tasks/backend/task-auth-029-consumir-servico-de-usuarios-por-mock.md);
- declaração de `SERVICE_UNAVAILABLE` no contrato, tratada na [TASK-DOC-029 — Registrar `SERVICE_UNAVAILABLE` no catálogo e no contrato](../../../docs/09-tasks/documentacao/task-doc-029-registrar-service-unavailable-no-catalogo-e-no-contrato.md);
- resolução de papéis e permissões no Serviço de Usuários e remoção das colunas locais de papéis, previstas para uma entrega futura associada à `TASK-AUTH-018`; até essa substituição estar implementada, validada e disponível no mesmo ambiente, as colunas e os dados de papéis permanecem na Auth API;
- implementação do Serviço de Usuários, tratada na [TASK-USER-001 — Expor a consulta de usuário para a Auth API](../../../docs/09-tasks/backend/task-user-001-expor-consulta-de-usuario-para-a-auth-api.md).

## Regras e referências

- [ADR-025 — Dados de usuário na autenticação](../../../docs/02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md);
- [ADR-006 — Proteção e armazenamento de senhas](../../../docs/02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md), quanto ao formato do hash e à regravação no login;
- [ADR-007 — Modelo de autorização](../../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), quanto ao destino arquitetural dos papéis e permissões;
- [ADR-013 — Identidade e papéis na autenticação](../../../docs/02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md), quanto aos papéis carregados no access token;
- [ADR-021 — Mocks de dependências entre serviços](../../../docs/02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md), seção "Limites de uso";
- [Regras de negócio de Autenticação e Acessos](../../../docs/03-modulos/autenticacao-e-acessos/regras-de-negocio.md), `RN-AUTH-01` e `RN-AUTH-03`;
- [HLD do módulo de Autenticação e Acessos](../../../docs/03-modulos/autenticacao-e-acessos/hld-do-modulo.md), seção 4;
- `RNF-SEG-07`, quanto à resposta neutra da redefinição de senha.

## Requisitos técnicos

- O banco da Auth API não armazena e-mail nem situação do usuário depois desta migração;
- as colunas e os dados de papéis existentes permanecem temporariamente e não são removidos, renomeados nem esvaziados por esta task;
- a remoção dos papéis locais somente pode ocorrer na entrega que disponibilizar sua fonte substituta no mesmo ambiente;
- a Auth API não mantém cache do resultado das consultas ao Serviço de Usuários;
- a verificação e a regravação do hash continuam locais, e a senha nunca é enviada ao Serviço de Usuários;
- quando o usuário existe e o serviço responde, a solicitação de redefinição mantém a resposta neutra de `RNF-SEG-07`;
- o comportamento que depende do serviço real é verificado contra ele antes da promoção a homologação, conforme o ADR-021.

## Critérios de aceite

- [ ] Após a migração, a tabela de usuários não possui colunas de e-mail nem de situação.
- [ ] Após a migração, as colunas de papéis existentes continuam presentes e preservam os valores anteriores.
- [ ] Os papéis temporariamente persistidos continuam disponíveis para emissão do access token e para os fluxos atuais de autorização.
- [ ] Um login com e-mail e senha válidos de usuário ativo no Serviço de Usuários emite tokens.
- [ ] Um login de usuário cuja situação impede autenticação retorna HTTP 401 com `AUTH_LOGIN_FAILED`.
- [ ] Uma renovação de usuário inativado depois do login retorna HTTP 401 com `AUTH_REFRESH_FAILED`.
- [ ] Com o Serviço de Usuários indisponível, login e renovação retornam HTTP 503 com `SERVICE_UNAVAILABLE` e nenhum token é emitido.
- [ ] Com o Serviço de Usuários indisponível, a solicitação de redefinição retorna HTTP 503 com `SERVICE_UNAVAILABLE` e nenhum código é enviado.
- [ ] Duas renovações seguidas geram duas consultas ao Serviço de Usuários.
- [ ] A variável `USER_REPOSITORY_BACKEND` não seleciona mais a origem de e-mail e situação.
- [ ] Os critérios que dependem do Serviço de Usuários estão marcados como verificados contra o mock ou contra o serviço real.

## Pendências

> **PENDENTE:** a `TASK-AUTH-018` permanece em rascunho. A remoção das colunas locais de papéis não faz parte desta task e depende da aprovação e da implementação da entrega substituta.
