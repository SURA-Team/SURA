---
tipo: task
status: aprovado
identificador: TASK-INFRA-002
area: infraestrutura
atualizado_em: 2026-12-04
tags:
  - tipo/task
  - status/aprovado
  - area/infraestrutura
---

# TASK-INFRA-002 — Provisionar o Redis gerenciado por ambiente

## Objetivo

Provisionar o Redis gerenciado, uma instância por ambiente, com o isolamento e o monitoramento compatíveis com sua criticidade.

## Contexto

Área de Infraestrutura. O [ADR-009](../../02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md) adota Redis para contadores de limite de requisições e para o cache de autorização.

Depois do [ADR-007](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), esse componente deixou de ser acessório: com o modo *fail closed*, o Redis indisponível interrompe o login e toda operação autorizada do SURA. O monitoramento precisa refletir isso.

Esta task depende da [TASK-INFRA-004](task-infra-004-estruturar-a-infraestrutura-em-terraform.md), que estrutura o Terraform, e, por ela, da [TASK-INFRA-005](task-infra-005-contratar-o-provedor-de-nuvem-e-configurar-as-contas.md), que cria as contas.

## Escopo

- Uma instância de Redis gerenciado por ambiente;
- produção na conta exclusiva; desenvolvimento e homologação separados entre si na conta de não produção;
- acesso restrito às sub-redes privadas onde executam as instâncias dos serviços;
- criptografia em trânsito e em repouso, e credenciais no gerenciador de segredos;
- alarme de indisponibilidade e de latência, com severidade compatível com a interrupção que a falha provoca.

## Fora do escopo

- Uso do Redis pela aplicação, tratado na [TASK-AUTH-018](../backend/task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md) e na [TASK-AUTH-022](../backend/task-auth-022-dividir-limite-de-requisicoes.md);
- Redis da máquina local, que é contêiner e não usa o Redis gerenciado;
- dimensionamento, que não é configurado quando o Redis gerenciado for de modalidade sem servidor (*serverless*).

## Regras e referências

- [ADR-009 — Redis para limite de requisições e cache](../../02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md);
- [ADR-004 — Isolamento dos ambientes na nuvem](../../02-arquitetura/adrs/ADR-004-isolamento-dos-ambientes-na-nuvem.md);
- [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), quanto ao efeito da indisponibilidade;
- [HLD geral do SURA, seção 8.1](../../02-arquitetura/hld/hld-geral-sura.md#81-organização-na-nuvem).

## Dependências

Bloqueada por:

- [TASK-INFRA-004 — Estruturar a infraestrutura em Terraform](task-infra-004-estruturar-a-infraestrutura-em-terraform.md) e, por ela, a [TASK-INFRA-005 — Contratar o provedor de nuvem e configurar as contas do SURA](task-infra-005-contratar-o-provedor-de-nuvem-e-configurar-as-contas.md);
- [TASK-INFRA-008 — Provisionar a rede dos ambientes na nuvem](task-infra-008-provisionar-a-rede-dos-ambientes.md), que cria as sub-redes privadas às quais o acesso é restrito.

Desbloqueia:

- [TASK-AUTH-018 — Resolver permissões em Estrutura Organizacional com cache e fail closed](../backend/task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md) e [TASK-AUTH-022 — Dividir o limite de requisições entre gateway e Auth API](../backend/task-auth-022-dividir-limite-de-requisicoes.md), nos ambientes na nuvem.

## Requisitos técnicos

- Instâncias de ambientes distintos não compartilham dado, credencial nem rede;
- o Redis não recebe carga de dado que precise sobreviver a falha: sessões, tokens, bloqueios e auditoria permanecem no PostgreSQL;
- nenhum acesso é concedido a estações de trabalho;
- a infraestrutura deve ser reproduzível por código.

## Critérios de aceite

- [ ] Existe uma instância por ambiente, e produção está na conta exclusiva.
- [ ] Desenvolvimento e homologação usam instâncias distintas, com credenciais distintas.
- [ ] A instância só é alcançável a partir das sub-redes privadas dos serviços.
- [ ] A conexão exige TLS e a credencial vem do gerenciador de segredos.
- [ ] Um teste de conexão a partir de fora da rede privada falha.
- [ ] Existe alarme de indisponibilidade, e ele foi verificado com uma indisponibilidade simulada em não produção.
- [ ] O provisionamento está descrito em código e reproduz o ambiente do zero.

## Pendências

Nenhuma.
