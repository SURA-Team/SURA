---
tipo: task
status: aprovado
identificador: TASK-INFRA-003
area: infraestrutura
atualizado_em: 2026-12-04
aprovado_por: Henrique Gravi
aprovado_em: 2026-10-10
tags:
  - tipo/task
  - status/aprovado
  - area/infraestrutura
  - execucao/concluida
execucao: concluida
---

# TASK-INFRA-003 — Compor o ambiente de desenvolvimento local

## Objetivo

Entregar uma composição de contêineres que suba o ambiente de desenvolvimento local completo, incluindo os mocks de dependências ausentes, sem exigir conexão nem credencial do provedor de nuvem.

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

- Infraestrutura na nuvem, tratada na [TASK-INFRA-001](task-infra-001-arquivar-auditoria-com-retencao-imutavel.md) e na [TASK-INFRA-002](task-infra-002-provisionar-redis-gerenciado.md);
- infraestrutura como código dos ambientes hospedados, definida no [ADR-024 — Infraestrutura como código com Terraform](../../02-arquitetura/adrs/ADR-024-infraestrutura-como-codigo-com-terraform.md) e tratada na [TASK-INFRA-004](task-infra-004-estruturar-a-infraestrutura-em-terraform.md);
- escrita dos contratos OpenAPI que alimentam os mocks;
- pipeline de CI/CD.

## Regras e referências

- [ADR-022 — Ambiente de desenvolvimento local](../../02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md);
- [ADR-021 — Mocks de dependências entre serviços](../../02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md);
- [ADR-001 — Persistência por microsserviço](../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md);
- [ADR-004 — Isolamento dos ambientes na nuvem](../../02-arquitetura/adrs/ADR-004-isolamento-dos-ambientes-na-nuvem.md), quanto à proibição de dado pessoal produtivo;
- [ADR-002 — Execução dos microsserviços em contêineres gerenciados](../../02-arquitetura/adrs/ADR-002-execucao-dos-microsservicos-em-conteineres-gerenciados.md), quanto à imagem Docker também usada localmente.

## Requisitos técnicos

- O arquivo de configuração com valores reais não é versionado; o de exemplo é;
- nenhum contêiner exige credencial do provedor de nuvem nem acesso à internet para subir;
- cada serviço conecta a um banco lógico próprio, com usuário que não alcança os demais;
- o mock não pode ser alcançável a partir de configuração destinada a homologação ou produção;
- os dados de carga inicial do ambiente local são fictícios.

## Critérios de aceite

- [x] Um comando sobe o ambiente completo em máquina sem credencial do provedor de nuvem.
- [x] O ambiente sobe com a interface de rede desconectada.
- [x] Cada serviço possui banco lógico próprio, e o usuário de um serviço não consegue ler o banco de outro.
- [x] Uma consulta entre bancos de serviços diferentes falha por permissão.
- [x] O Prism responde pelo contrato de uma dependência e devolve os exemplos declarados.
- [x] O Toxiproxy aplica latência e derruba a conexão sob comando, e o consumidor exerce timeout e circuit breaker.
- [x] O armazenamento local emite e aceita URL assinada de leitura e de escrita.
- [x] O arquivo de exemplo lista todas as chaves necessárias e nenhum valor real.
- [x] O repositório não contém o arquivo de configuração com valores.
- [x] A carga inicial não contém dado pessoal real.

## Pendências

- **Registro — consumidor com timeout e circuit breaker.** O Toxiproxy aplica latência, queda e reset de conexão sob comando, e um cliente com timeout de 2 s desiste diante de latência de 3 s, conforme o teste de Eduardo Kipper no [SURA-Team/SURA#47](https://github.com/SURA-Team/SURA/pull/47). Nenhum serviço da `dev` do `SURA` consome outro serviço ainda; por decisão de Eduardo Kipper na revisão técnica, o circuit breaker do consumidor será demonstrado na primeira Task em que um serviço chamar outro.
- **PENDENTE — prefixo `/api/v1` no mock.** Os contratos declaram `servers.url: /api/v1` como caminho relativo, e o Prism serve as rotas sem o prefixo do [ADR-012](../../02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md). O comportamento está registrado no `README.md` do `SURA`; mudar o `servers` dos contratos é opcional.
- **PENDENTE — resposta 500 nos contratos.** O [ADR-021](../../02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md) atribui ao Prism a simulação de 500 e 503, mas nenhuma operação dos contratos declara 500, e o contrato de Arquivos também não declara 503. Depende de decisão: declarar essas respostas nos contratos ou ajustar o ADR-021. Não bloqueia esta Task.
- **Registro — mocks de Usuários e de Arquivos.** Com os contratos da TASK-DOC-030 e da TASK-DOC-033 na `main`, a composição sobe `mock-usuarios` e `mock-arquivos` atrás do Toxiproxy, nas portas `8667` e `8668`.
- **Registro — armazenamento compatível com S3.** A imagem comunitária do MinIO deixou de ser publicada no Docker Hub e no Quay. O ambiente usa o SeaweedFS, compatível com a API do S3, o que atende ao [ADR-022](../../02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md), que não fixa ferramenta.
