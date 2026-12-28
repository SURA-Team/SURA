---
tipo: task
status: aprovado
identificador: TASK-INFRA-009
area: infraestrutura
atualizado_em: 2026-12-04
tags:
  - tipo/task
  - status/aprovado
  - area/infraestrutura
---

# TASK-INFRA-009 — Provisionar o gateway de API e o WAF por ambiente

## Objetivo

Provisionar, por código, o gateway de API e o WAF de cada ambiente, com a base pública `/api/v1` e integração privada com os serviços, para que os limites por origem e o roteamento possam ser configurados.

## Contexto

Área de Infraestrutura. A [seção 5.2 do HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md#52-camada-de-entrada) faz do gateway de API o ponto público central de entrada, protegido pelo WAF. O [ADR-002](../../02-arquitetura/adrs/ADR-002-execucao-dos-microsservicos-em-conteineres-gerenciados.md) define que o gateway acessa os serviços "por integração privada e balanceamento", e o [ADR-012](../../02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md) fixa `/api/v1` sem reescrita de caminho.

Nenhuma task provisiona o gateway. A [TASK-AUTH-022](../backend/task-auth-022-dividir-limite-de-requisicoes.md) inclui a configuração dos limites do gateway de API por origem e depende de o gateway existir.

## Escopo

- API REST do gateway de API por ambiente, com base `/api/v1`;
- integração privada com balanceamento interno, na rede da [TASK-INFRA-008](task-infra-008-provisionar-a-rede-dos-ambientes.md);
- WAF associado ao gateway em cada ambiente;
- propagação do identificador de correlação para os serviços;
- domínio próprio e certificado TLS, com o domínio definido na [TASK-INFRA-011](task-infra-011-definir-dominio-e-dns.md);
- registro de acesso do gateway no serviço de logs centralizado.

## Fora do escopo

- Valores dos limites por origem e rotas da Auth API, tratados na TASK-AUTH-022;
- API WebSocket do Chat, que ainda não tem contrato;
- serviços em contêineres gerenciados de cada módulo.

## Regras e referências

- [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md), seções 5.2, 7 e 8.1;
- [ADR-002 — Execução dos microsserviços em contêineres gerenciados](../../02-arquitetura/adrs/ADR-002-execucao-dos-microsservicos-em-conteineres-gerenciados.md);
- [ADR-004 — Isolamento dos ambientes na nuvem](../../02-arquitetura/adrs/ADR-004-isolamento-dos-ambientes-na-nuvem.md);
- [ADR-009 — Redis para limite de requisições e cache](../../02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md), quanto à divisão do limite entre gateway e Auth API;
- [ADR-012 — Versionamento em /api/v1](../../02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md);
- [ADR-024 — Infraestrutura como código com Terraform](../../02-arquitetura/adrs/ADR-024-infraestrutura-como-codigo-com-terraform.md).

## Dependências

Bloqueada por:

- [TASK-INFRA-005 — Contratar o provedor de nuvem e configurar as contas do SURA](task-infra-005-contratar-o-provedor-de-nuvem-e-configurar-as-contas.md);
- [TASK-INFRA-004 — Estruturar a infraestrutura em Terraform](task-infra-004-estruturar-a-infraestrutura-em-terraform.md);
- [TASK-INFRA-008 — Provisionar a rede dos ambientes na nuvem](task-infra-008-provisionar-a-rede-dos-ambientes.md);
- [TASK-INFRA-011 — Definir e registrar o domínio público e o provedor de DNS](task-infra-011-definir-dominio-e-dns.md), apenas para o domínio próprio e o certificado.

Desbloqueia:

- [TASK-AUTH-022 — Dividir o limite de requisições entre gateway e Auth API](../backend/task-auth-022-dividir-limite-de-requisicoes.md).

## Requisitos técnicos

- Os serviços não são alcançáveis pela internet sem passar pelo gateway;
- o gateway não reescreve o prefixo `/api/v1`;
- todo tráfego externo usa TLS;
- gateways de ambientes distintos não compartilham configuração, certificado nem credencial;
- a infraestrutura é reproduzível por código.

## Critérios de aceite

- [ ] Existe um gateway de API por ambiente, com o WAF associado.
- [ ] Uma requisição a `/api/v1/...` chega ao serviço de destino com o mesmo caminho.
- [ ] Um serviço não responde a requisição feita diretamente da internet, sem passar pelo gateway.
- [ ] O identificador de correlação chega ao serviço de destino.
- [ ] Uma requisição sem TLS é recusada.
- [ ] O domínio próprio de cada ambiente responde com certificado válido.
- [ ] O registro de acesso do gateway aparece no serviço de logs centralizado.
- [ ] O gateway e o WAF estão descritos em código e reproduzem o ambiente do zero.

## Pendências

> **PENDENTE:** definir o conjunto de regras do WAF. O HLD geral exige proteção "contra padrões conhecidos de ataque e tráfego indevido", sem definir as regras.
