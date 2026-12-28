---
tipo: task
status: aprovado
identificador: TASK-INFRA-015
area: infraestrutura
atualizado_em: 2026-12-04
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-18
tags:
  - tipo/task
  - status/aprovado
  - area/infraestrutura
  - execucao/concluida
execucao: concluida
---

# TASK-INFRA-015 — Ponto de entrada único no ambiente de desenvolvimento local

## Objetivo

Dar ao ambiente de desenvolvimento local um ponto de entrada HTTP único, que encaminhe cada requisição `/api/v1/...` ao serviço dono da rota, para que o aplicativo e o frontend web possam ser testados contra os serviços locais com uma só URL base, como farão com o gateway de API nos ambientes na nuvem.

## Contexto

Área de Infraestrutura. A [seção 5.2 do HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md#52-camada-de-entrada) faz do gateway de API o ponto único de entrada dos clientes, e a [TASK-INFRA-009](task-infra-009-provisionar-gateway-de-api-e-waf.md) o provisiona na nuvem. O [ADR-022](../../02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md) define o ambiente local e a [TASK-INFRA-003](task-infra-003-compor-o-ambiente-de-desenvolvimento-local.md) o entregou, mas nenhum dos dois prevê um equivalente local do gateway.

A consequência é que cada serviço responde em uma porta própria e o cliente só conhece uma URL base. No `SURA`, o `auth-api` responde na porta `8000`, o `org-api` roda fora da composição na porta `8010`, e Usuários e Arquivos existem apenas como mocks do [ADR-021](../../02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md), atrás do Toxiproxy. O aplicativo usa uma única URL base para login, propriedades e arquivos, e por isso só pode ser testado de ponta a ponta no próprio modo mock.

Há ainda uma dependência de autorização: pelo [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), o `org-api` resolve as permissões consultando `GET /api/v1/auth/me/permissions`, operação do [contrato de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml) que o `auth-api` ainda não implementa. A implementação é escopo da [TASK-AUTH-018](../backend/task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md). Até lá, a dependência pode ser atendida por um mock de dependência gerado desse contrato, como o ADR-021 prevê para serviço não desenvolvido.

## Escopo

- Serviço de ponto de entrada na composição local, publicado em uma única porta do `localhost`;
- roteamento por prefixo de caminho, de `/api/v1/<recurso>` para o serviço dono de cada recurso, conforme os contratos OpenAPI;
- inclusão do `org-api` na composição, com imagem própria;
- mock de dependência do contrato de Autenticação e Acessos, atrás do Toxiproxy, para atender o `org-api` enquanto a TASK-AUTH-018 não for concluída;
- propagação do identificador de correlação até o serviço de destino;
- chaves novas no arquivo de exemplo da composição e instruções de uso no `README.md` do `SURA`, inclusive a URL base a configurar no aplicativo e no frontend web.

## Fora do escopo

- Gateway de API, WAF, TLS e domínio nos ambientes na nuvem, tratados na [TASK-INFRA-009](task-infra-009-provisionar-gateway-de-api-e-waf.md);
- limites de requisição por origem, tratados na [TASK-AUTH-022](../backend/task-auth-022-dividir-limite-de-requisicoes.md);
- migração do `auth-api` para `/api/v1`, tratada na [TASK-AUTH-023](../backend/task-auth-023-migrar-para-camelcase-e-api-v1.md);
- implementação de `/auth/me/permissions` no `auth-api`, tratada na TASK-AUTH-018;
- alterações de código no aplicativo e no frontend web;
- API WebSocket do Chat, que ainda não tem contrato.

## Regras e referências

- [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md), seção 5.2;
- [ADR-012 — Versionamento em /api/v1](../../02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md), quanto ao prefixo único e à ausência de reescrita de caminho;
- [ADR-021 — Mocks de dependências entre serviços](../../02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md), quanto à forma e aos limites de uso do mock;
- [ADR-022 — Ambiente de desenvolvimento local](../../02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md);
- [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md);
- [TASK-INFRA-003 — Compor o ambiente de desenvolvimento local](task-infra-003-compor-o-ambiente-de-desenvolvimento-local.md);
- [Contrato de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml) e [contrato de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml).

## Dependências

Não há bloqueio para a parte de Estrutura Organizacional. O roteamento das rotas de autenticação para o `auth-api` real depende da [TASK-AUTH-023](../backend/task-auth-023-migrar-para-camelcase-e-api-v1.md), salvo decisão diferente na pendência sobre o prefixo.

## Requisitos técnicos

- O ponto de entrada não reescreve o prefixo `/api/v1` ao encaminhar para serviço que já o implementa, conforme o ADR-012;
- o ponto de entrada sobe sem conexão e sem credencial do provedor de nuvem, conforme o ADR-022;
- o mock de Autenticação e Acessos é gerado do contrato, e não escrito à mão, conforme o ADR-021;
- a configuração do ponto de entrada e do mock não pode ser selecionada por configuração destinada a homologação ou produção, conforme o limite 1 do ADR-021;
- o arquivo de configuração com valores não é versionado; o de exemplo é.

## Critérios de aceite

- [x] Um único comando sobe a composição com o ponto de entrada, o `org-api` e o mock de Autenticação e Acessos.
- [x] Uma requisição a `/api/v1/properties` pelo ponto de entrada chega ao `org-api` com o mesmo caminho.
- [x] Uma requisição a `/api/v1/sectors`, `/api/v1/job-titles` e `/api/v1/property-types/{type}/sectors` pelo ponto de entrada chega ao `org-api`.
- [x] Com o mock de Autenticação e Acessos de pé, uma requisição autenticada a `/api/v1/properties` pelo ponto de entrada retorna a resposta do `org-api`, e não erro de resolução de permissão.
- [x] Com o mock de Autenticação e Acessos derrubado pelo Toxiproxy, a mesma requisição recebe a resposta de indisponibilidade prevista no contrato de Estrutura Organizacional.
- [x] Uma requisição a caminho sem serviço dono retorna HTTP 404.
- [x] O identificador de correlação enviado pelo cliente chega ao serviço de destino.
- [x] O arquivo de exemplo da composição lista as chaves novas, sem valor real.
- [x] O `README.md` do `SURA` informa a porta do ponto de entrada e a URL base a usar no aplicativo e no frontend web.

## Pendências

- **Registro — ferramenta e porta.** Por decisão de Eduardo Kipper em 2026-10-15, o ponto de entrada é o Nginx, publicado na porta `8080` (`GATEWAY_PORT`), com as rotas em `infra/compose/gateway/nginx.conf`, entregue no [SURA-Team/SURA#58](https://github.com/SURA-Team/SURA/pull/58).
- **Registro — conflito de prefixo.** Por decisão de Eduardo Kipper em 2026-10-15, adotou-se a opção (c): nesta entrega, só as rotas do `org-api`, que já serve sob `/api/v1`, passam pelo ponto de entrada, sem reescrita de caminho e sem exceção ao [ADR-012](../../02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md). As rotas de autenticação entram depois da [TASK-AUTH-023](../backend/task-auth-023-migrar-para-camelcase-e-api-v1.md); até lá, o login continua no `auth-api`, na porta `8000`.
- **Registro — Usuários e Arquivos.** Por decisão de Eduardo Kipper em 2026-10-15, essas rotas só passam pelo ponto de entrada quando os serviços reais entrarem na composição. Até lá, respondem HTTP 404 no ponto de entrada, e nenhum cliente consome mock diretamente.
- **Registro — token do teste de ponta a ponta.** Por decisão de Eduardo Kipper em 2026-10-15, o teste usa um access token de teste sem assinatura válida, documentado no `README.md` do `SURA`: o `org-api` lê apenas a claim `sub`, e as permissões vêm dos exemplos do contrato devolvidos pelo mock.
- **Registro — CORS.** O `org-api` não declara CORS, e por isso o frontend web servido em `localhost:5173` deve ser bloqueado pelo navegador ao chamar o ponto de entrada. O comportamento não foi testado nesta entrega e fica para uma Task própria.
