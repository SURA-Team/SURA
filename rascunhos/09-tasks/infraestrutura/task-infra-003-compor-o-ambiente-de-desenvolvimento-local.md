---
tipo: task
status: rascunho
identificador: TASK-INFRA-003
area: infraestrutura
atualizado_em: 2026-10-07
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - area/infraestrutura
---

# TASK-INFRA-003 — Compor o ambiente de desenvolvimento local

## Objetivo

Entregar uma composição de contêineres que suba o ambiente de desenvolvimento local completo, incluindo os mocks de dependências ausentes, sem exigir conexão nem credencial da AWS.

## Contexto

Área de Infraestrutura. O [ADR-022](../../02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md) define o ambiente local e o [ADR-021](../../02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md) define como as dependências ausentes são simuladas.

O ADR-022 define os componentes e os limites do ambiente local, mas a composição reproduzível ainda precisa ser entregue e versionada. Três decisões aprovadas já dependem dela: o Redis crítico do [ADR-009](../../02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md), as URLs assinadas do [ADR-015](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md) e os mocks do ADR-021.

## Escopo

- Composição de contêineres com PostgreSQL, Redis e armazenamento compatível com a API do S3;
- criação dos bancos lógicos por serviço, com credenciais distintas, espelhando o [ADR-001](../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md);
- Prism servindo o mock de cada dependência a partir do contrato OpenAPI correspondente;
- Toxiproxy entre o consumidor e cada mock, para simular condições de rede;
- arquivo de exemplo versionado com as chaves de configuração esperadas e nenhum valor real;
- instruções de uso no `README.md` do repositório de serviço correspondente.

## Fora do escopo

- Infraestrutura da AWS, tratada na [TASK-INFRA-001](task-infra-001-arquivar-auditoria-em-s3-com-object-lock.md) e na [TASK-INFRA-002](task-infra-002-provisionar-elasticache-serverless.md);
- infraestrutura como código dos ambientes hospedados, definida no [ADR-024 — Infraestrutura como código com Terraform](../../02-arquitetura/adrs/ADR-024-infraestrutura-como-codigo-com-terraform.md) e tratada na [TASK-INFRA-004](task-infra-004-estruturar-a-infraestrutura-em-terraform.md);
- escrita dos contratos OpenAPI que alimentam os mocks;
- pipeline de CI/CD.

## Regras e referências

- [ADR-022 — Ambiente de desenvolvimento local](../../02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md);
- [ADR-021 — Mocks de dependências entre serviços](../../02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md);
- [ADR-001 — Persistência por microsserviço](../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md);
- [ADR-004 — Isolamento dos ambientes AWS](../../02-arquitetura/adrs/ADR-004-isolamento-dos-ambientes-aws.md), quanto à proibição de dado pessoal produtivo;
- [ADR-002 — Execução dos microsserviços no ECS com Fargate](../../02-arquitetura/adrs/ADR-002-execucao-dos-microsservicos-no-ecs-com-fargate.md), quanto à imagem Docker também usada localmente.

## Requisitos técnicos

- O arquivo de configuração com valores reais não é versionado; o de exemplo é;
- nenhum contêiner exige credencial da AWS nem acesso à internet para subir;
- cada serviço conecta a um banco lógico próprio, com usuário que não alcança os demais;
- o mock não pode ser alcançável a partir de configuração destinada a homologação ou produção;
- os dados de carga inicial do ambiente local são fictícios.

## Critérios de aceite

- [x] Um comando sobe o ambiente completo em máquina sem credencial da AWS.
- [ ] O ambiente sobe com a interface de rede desconectada.
- [x] Cada serviço possui banco lógico próprio, e o usuário de um serviço não consegue ler o banco de outro.
- [x] Uma consulta entre bancos de serviços diferentes falha por permissão.
- [x] O Prism responde pelo contrato de uma dependência e devolve os exemplos declarados.
- [ ] O Toxiproxy aplica latência e derruba a conexão sob comando, e o consumidor exerce timeout e circuit breaker.
- [x] O armazenamento local emite e aceita URL assinada de leitura e de escrita.
- [x] O arquivo de exemplo lista todas as chaves necessárias e nenhum valor real.
- [x] O repositório não contém o arquivo de configuração com valores.
- [x] A carga inicial não contém dado pessoal real.

## Pendências

- **PENDENTE — consumidor com timeout e circuit breaker.** O Toxiproxy aplica latência, queda e reset de conexão sob comando, mas nenhum serviço da `dev` do `SURA` consome outro serviço. O critério "o consumidor exerce timeout e circuit breaker" só pode ser demonstrado pela primeira Task em que um serviço chame outro. Aguarda decisão de Eduardo Kipper sobre como encerrar este critério.
- **PENDENTE — subida com a interface de rede desconectada.** O ambiente subiu sem baixar nenhuma imagem (`--pull never`), mas o teste com a interface de rede desligada ainda não foi feito.
- **PENDENTE — mocks de Usuários e de Arquivos.** Dependem dos contratos da TASK-DOC-030 e da TASK-DOC-033. A composição já recebe novos mocks com um serviço `mock-<nome>` e uma entrada no `toxiproxy.json`.
- **PENDENTE — prefixo `/api/v1` no mock.** O contrato de Estrutura Organizacional declara `servers.url: /api/v1` como caminho relativo, e o Prism serve as rotas sem o prefixo do [ADR-012](../../02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md). O mock e o serviço real ficam com bases diferentes até o contrato declarar um servidor que o Prism respeite.
- **PENDENTE — respostas 500 e 503 no contrato.** O [ADR-021](../../02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md) atribui ao Prism a simulação de 500 e 503, mas a operação `GET /job-titles` não as declara, e o Prism recusa `Prefer: code=500`.
- **Registro — armazenamento compatível com S3.** A imagem comunitária do MinIO deixou de ser publicada no Docker Hub e no Quay. O ambiente usa o SeaweedFS, compatível com a API do S3, o que atende ao [ADR-022](../../02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md), que não fixa ferramenta.
