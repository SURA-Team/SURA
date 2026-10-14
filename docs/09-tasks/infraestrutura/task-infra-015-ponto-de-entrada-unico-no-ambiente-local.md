---
tipo: task
status: aprovado
identificador: TASK-INFRA-015
area: infraestrutura
atualizado_em: 2026-10-14
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-14
tags:
  - tipo/task
  - status/aprovado
  - area/infraestrutura
---

# TASK-INFRA-015 — Ponto de entrada único no ambiente de desenvolvimento local

## Objetivo

Dar ao ambiente de desenvolvimento local um ponto de entrada HTTP único, que encaminhe cada requisição `/api/v1/...` ao serviço dono da rota, para que o aplicativo e o frontend web possam ser testados contra os serviços locais com uma só URL base, como farão com o API Gateway nos ambientes da AWS.

## Contexto

Área de Infraestrutura. A [seção 5.2 do HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md#52-camada-de-entrada) faz do API Gateway o ponto único de entrada dos clientes, e a [TASK-INFRA-009](task-infra-009-provisionar-api-gateway-e-waf.md) o provisiona na AWS. O [ADR-022](../../02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md) define o ambiente local e a [TASK-INFRA-003](task-infra-003-compor-o-ambiente-de-desenvolvimento-local.md) o entregou, mas nenhum dos dois prevê um equivalente local do gateway.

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

- API Gateway, WAF, TLS e domínio nos ambientes da AWS, tratados na [TASK-INFRA-009](task-infra-009-provisionar-api-gateway-e-waf.md);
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
- o ponto de entrada sobe sem conexão e sem credencial da AWS, conforme o ADR-022;
- o mock de Autenticação e Acessos é gerado do contrato, e não escrito à mão, conforme o ADR-021;
- a configuração do ponto de entrada e do mock não pode ser selecionada por configuração destinada a homologação ou produção, conforme o limite 1 do ADR-021;
- o arquivo de configuração com valores não é versionado; o de exemplo é.

## Critérios de aceite

- [ ] Um único comando sobe a composição com o ponto de entrada, o `org-api` e o mock de Autenticação e Acessos.
- [ ] Uma requisição a `/api/v1/properties` pelo ponto de entrada chega ao `org-api` com o mesmo caminho.
- [ ] Uma requisição a `/api/v1/sectors`, `/api/v1/job-titles` e `/api/v1/property-types/{type}/sectors` pelo ponto de entrada chega ao `org-api`.
- [ ] Com o mock de Autenticação e Acessos de pé, uma requisição autenticada a `/api/v1/properties` pelo ponto de entrada retorna a resposta do `org-api`, e não erro de resolução de permissão.
- [ ] Com o mock de Autenticação e Acessos derrubado pelo Toxiproxy, a mesma requisição recebe a resposta de indisponibilidade prevista no contrato de Estrutura Organizacional.
- [ ] Uma requisição a caminho sem serviço dono retorna HTTP 404.
- [ ] O identificador de correlação enviado pelo cliente chega ao serviço de destino.
- [ ] O arquivo de exemplo da composição lista as chaves novas, sem valor real.
- [ ] O `README.md` do `SURA` informa a porta do ponto de entrada e a URL base a usar no aplicativo e no frontend web.

## Pendências

> **PENDENTE:** escolher a ferramenta do ponto de entrada e a porta publicada. Nenhum documento aprovado define uma ferramenta para o ambiente local, e o ADR-022 não fixa ferramenta para os demais componentes.

> **PENDENTE — conflito de prefixo.** O ADR-012 proíbe reescrita de caminho no gateway, mas dois destinos locais servem as rotas sem `/api/v1`: o `auth-api`, até a TASK-AUTH-023, e os mocks do Prism, conforme a pendência registrada na TASK-INFRA-003. Encaminhar para eles exige remover o prefixo. É preciso decidir entre: (a) admitir a remoção do prefixo apenas no ambiente local e apenas para esses destinos, registrando a exceção ao ADR-012; (b) alterar o `servers` dos contratos para que o Prism sirva com o prefixo; ou (c) aguardar a TASK-AUTH-023 para as rotas de autenticação.

> **PENDENTE:** definir se as rotas de Usuários e de Arquivos passam pelo ponto de entrada já nesta Task, encaminhadas aos mocks, ou só quando os serviços reais existirem. O ADR-021 trata o mock de dependência, consumido por outro serviço, e não prevê o mock consumido diretamente por cliente. Encaminhar o aplicativo para um mock precisa ser decidido explicitamente.

> **PENDENTE:** definir de onde vem o token aceito pelo `org-api` no teste de ponta a ponta. Com o mock de Autenticação e Acessos, as permissões devolvidas são os exemplos do contrato, e o login pelo `auth-api` real depende da pendência de prefixo acima.
