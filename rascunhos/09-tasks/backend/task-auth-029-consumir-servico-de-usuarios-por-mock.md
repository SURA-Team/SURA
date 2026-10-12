---
tipo: task
status: rascunho
identificador: TASK-AUTH-029
modulo:
  - autenticacao-e-acessos
  - usuarios
area: backend
atualizado_em: 2026-10-11
aprovado_por: João Emanuel Danielski
aprovado_em: 2026-10-11
tags:
  - tipo/task
  - status/rascunho
  - area/backend
  - modulo/autenticacao-e-acessos
  - modulo/usuarios
  - execucao/concluida
execucao: concluida
---

# TASK-AUTH-029 — Consumir o Serviço de Usuários por mock de dependência

## Objetivo

Escrever o contrato de rascunho das consultas que a Auth API faz ao Serviço de Usuários, servir o mock gerado a partir dele no ambiente local e implementar no `auth-api` o cliente HTTP que faz essas consultas.

## Contexto

Módulo de Autenticação e Acessos, com dependência do módulo de Usuários. O [ADR-025](../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md) define que a Auth API obtém e-mail e situação do usuário por consulta síncrona ao Serviço de Usuários, sem cópia local e sem cache.

O Serviço de Usuários ainda não existe e não possui contrato. Pelo [ADR-021](../../02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md), quem consome a dependência escreve o OpenAPI de rascunho das operações consumidas e gera o mock a partir dele, na mesma entrega.

Hoje o `auth-api` não possui cliente HTTP entre serviços: não há timeout, retentativa nem circuit breaker para chamadas a outros serviços.

## Escopo

- Escrever, em `rascunhos/04-contratos/openapi/`, o contrato de rascunho do Serviço de Usuários com duas operações: consulta de usuário por e-mail e consulta por identificador, ambas devolvendo identificador, e-mail e situação;
- declarar no contrato as respostas de usuário não encontrado e de validação, seguindo as convenções dos contratos;
- incluir o mock do Serviço de Usuários, servido pelo Prism a partir desse contrato, e o Toxiproxy entre o `auth-api` e o mock na composição local;
- implementar no `auth-api` um cliente HTTP para essas consultas, com timeout, retentativa por leitura idempotente e circuit breaker;
- configurar o endereço do Serviço de Usuários por variável de ambiente.

## Fora do escopo

- Uso do cliente no login, na renovação e na redefinição de senha, tratado na [TASK-AUTH-030](task-auth-030-separar-credencial-e-consultar-servico-de-usuarios.md);
- implementação do Serviço de Usuários, tratada na [TASK-USER-001](task-user-001-expor-consulta-de-usuario-para-a-auth-api.md);
- composição base do ambiente local com Prism e Toxiproxy, tratada na [TASK-INFRA-003](../infraestrutura/task-infra-003-compor-o-ambiente-de-desenvolvimento-local.md);
- autenticação entre serviços, que depende de ADR próprio.

## Regras e referências

- [ADR-025 — Dados de usuário na autenticação](../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md);
- [ADR-021 — Mocks de dependências entre serviços](../../02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md), seções "Forma", "Dependência sem contrato" e "Limites de uso";
- [ADR-022 — Ambiente de desenvolvimento local](../../02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md);
- [ADR-010](../../02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md), [ADR-011](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md) e [ADR-012](../../02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md), convenções aplicadas ao contrato;
- [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md), seção 5.4;
- [Convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md).

## Requisitos técnicos

- O mock é gerado a partir do contrato; nenhuma resposta do mock é escrita à mão;
- o contrato de rascunho é revisado no mesmo PR que o origina, conforme o ADR-021;
- a retentativa se aplica somente às consultas, que são leituras idempotentes;
- nenhuma configuração destinada a homologação ou produção aponta para o mock;
- os exemplos do contrato usam apenas dados fictícios.

## Critérios de aceite

- [x] O contrato de rascunho do Serviço de Usuários existe em `rascunhos/04-contratos/openapi/`, é válido segundo a especificação OpenAPI e declara as duas consultas.
- [x] As duas consultas devolvem identificador, e-mail e situação, em `camelCase`, sob o prefixo `/api/v1`.
- [x] O Prism responde às duas consultas com os exemplos do contrato no ambiente local.
- [x] Com o Toxiproxy aplicando latência acima do timeout, o cliente encerra a chamada no tempo configurado.
- [x] Após falhas sucessivas, o circuito abre e novas chamadas falham sem alcançar o mock.
- [x] Uma consulta que falha por queda de conexão é repetida, e nenhuma operação de escrita é repetida.
- [x] O endereço do Serviço de Usuários vem de variável de ambiente, listada no arquivo de exemplo sem valor real.
- [x] Nenhum arquivo de configuração de homologação ou produção referencia o mock.

## Pendências

> **PENDENTE:** a autenticação da Auth API perante o Serviço de Usuários depende de ADR próprio sobre autenticação entre serviços, ainda não criado. O desenvolvimento contra o mock não depende dessa decisão; a integração com o serviço real, sim.
