---
tipo: task
status: aprovado
identificador: TASK-INFRA-005
area: infraestrutura
atualizado_em: 2026-12-04
tags:
  - tipo/task
  - status/aprovado
  - area/infraestrutura
---

# TASK-INFRA-005 — Contratar o provedor de nuvem e configurar as contas do SURA

## Objetivo

Contratar o provedor de nuvem para a Rede Andrade e configurar a organização do SURA — conta de gerenciamento, conta de produção e conta de não produção —, com acesso das pessoas pelo login único (SSO) do provedor, para que as tasks que provisionam recursos possam ser executadas.

## Contexto

Área de Infraestrutura. O [ADR-004](../../02-arquitetura/adrs/ADR-004-isolamento-dos-ambientes-na-nuvem.md) define uma conta exclusiva para produção e uma conta de não produção para desenvolvimento e homologação, com acesso entre contas por credenciais temporárias e auditáveis. A [seção 8.1 do HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md#81-organização-na-nuvem) fixa a região principal no Brasil, definida com o provedor.

O provedor de nuvem **ainda não foi contratado**, e nenhuma dessas contas existe. Esta task é a primeira da cadeia de infraestrutura:

- a [TASK-INFRA-004](task-infra-004-estruturar-a-infraestrutura-em-terraform.md) precisa de um bucket de estado em cada conta, e a [TASK-INFRA-001](task-infra-001-arquivar-auditoria-com-retencao-imutavel.md) e a [TASK-INFRA-002](task-infra-002-provisionar-redis-gerenciado.md) dependem dela;
- a [TASK-ARQ-001](../backend/task-arq-001-servico-de-arquivos-envio-e-ciclo-de-vida.md) e a [TASK-AUTH-014](../backend/task-auth-014-migrar-assinatura-para-rs256.md) usam o armazenamento de objetos e o gerenciador de segredos nos ambientes na nuvem;
- a [TASK-INFRA-006](task-infra-006-definir-o-servico-de-varredura-antimalware.md) e a [TASK-INFRA-007](task-infra-007-definir-o-servico-de-envio-de-e-mail.md) dependem desta quando o candidato escolhido for um serviço do provedor de nuvem.

A estrutura foi definida em 2026-09-25: organização de contas do provedor, com uma conta de gerenciamento dedicada ao faturamento e à governança, sem recursos do SURA, mais as duas contas do ADR-004. A conta de gerenciamento não aparece no ADR-004 nem no HLD geral.

## Escopo

- Comparar a contratação direta com o provedor de nuvem e a contratação por parceiro ou revendedor, registrar a escolha e contratar;
- criar a conta de gerenciamento e habilitar a organização de contas do provedor;
- criar a conta de produção e a conta de não produção como membros da organização;
- proteger o usuário raiz de cada conta;
- habilitar o login único (SSO) do provedor, com conjuntos de permissões separados para produção e não produção;
- aplicar políticas de controle da organização às contas de produção e de não produção;
- habilitar uma trilha de auditoria do provedor na organização, cobrindo todas as contas, para tornar o acesso auditável;
- criar alerta de custo por conta.

## Fora do escopo

- Bucket de estado, redes privadas e demais recursos dos ambientes, tratados na TASK-INFRA-004 e nas tasks de provisionamento;
- separação de desenvolvimento e homologação em contas próprias, que o ADR-004 reserva para seus critérios de revisão;
- acesso de estações de trabalho às contas, que o [ADR-022](../../02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md) exclui;
- escolha dos fornecedores de antimalware e de e-mail, tratada na TASK-INFRA-006 e na TASK-INFRA-007.

## Regras e referências

- [ADR-004 — Isolamento dos ambientes na nuvem](../../02-arquitetura/adrs/ADR-004-isolamento-dos-ambientes-na-nuvem.md);
- [ADR-024 — Infraestrutura como código com Terraform](../../02-arquitetura/adrs/ADR-024-infraestrutura-como-codigo-com-terraform.md), quanto ao estado por conta;
- [ADR-022 — Ambiente de desenvolvimento local](../../02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md), quanto à ausência de credencial nas estações;
- [HLD geral do SURA, seção 8.1](../../02-arquitetura/hld/hld-geral-sura.md#81-organização-na-nuvem).

## Dependências

Bloqueada por: nenhuma task.

Desbloqueia, além das listadas no Contexto:

- [TASK-INFRA-008 — Provisionar a rede dos ambientes na nuvem](task-infra-008-provisionar-a-rede-dos-ambientes.md), [TASK-INFRA-009 — Provisionar o gateway de API e o WAF por ambiente](task-infra-009-provisionar-gateway-de-api-e-waf.md) e [TASK-INFRA-010 — Provisionar os buckets de arquivos por ambiente](task-infra-010-provisionar-buckets-de-arquivos.md);
- [TASK-INFRA-011 — Definir e registrar o domínio público e o provedor de DNS](task-infra-011-definir-dominio-e-dns.md), quando o registro ou a zona ficarem no DNS gerenciado do provedor;
- [TASK-INFRA-013 — Definir e contratar a plataforma de repositórios e CI/CD](task-infra-013-definir-repositorio-e-ci-cd.md), para a autenticação dos pipelines;
- [TASK-INFRA-014 — Definir e contratar o plano de suporte do provedor de nuvem](task-infra-014-definir-plano-de-suporte-do-provedor.md).

## Requisitos técnicos

- A conta de gerenciamento não hospeda recurso do SURA: nela ficam apenas faturamento, organização, login único e trilha de auditoria;
- o acesso de pessoas ocorre somente pelo login único, com credenciais temporárias. Nenhuma pessoa usa usuário com chave de acesso permanente;
- o usuário raiz de cada conta tem MFA, não possui chave de acesso e usa endereço de e-mail corporativo da Rede Andrade, e não pessoal;
- os conjuntos de permissões de produção são distintos dos de não produção, e o acesso a produção é atribuído nominalmente;
- as contas têm nomes e tags explícitos por ambiente, conforme o ADR-004;
- as políticas de controle da organização impedem, no mínimo, que uma conta saia da organização e que a trilha de auditoria seja desativada.

## Registro da contratação

Preenchido na execução da task.

| Item | Registro |
|---|---|
| Modalidade escolhida | Direta com o provedor ou por parceiro/revendedor |
| Justificativa | Comparação de faturamento, meio de pagamento, emissão de nota fiscal e suporte |
| Responsável pela contratação | Pessoa da Rede Andrade que assinou |
| Data da contratação | AAAA-MM-DD |

## Critérios de aceite

- [ ] A seção Registro da contratação está preenchida, com modalidade, justificativa, responsável e data.
- [ ] Existem três contas na organização: gerenciamento, produção e não produção.
- [ ] Nenhum recurso do SURA existe na conta de gerenciamento.
- [ ] O usuário raiz de cada conta tem MFA ativo e nenhuma chave de acesso.
- [ ] Uma pessoa da equipe acessa a conta de não produção pelo login único e recebe credencial temporária.
- [ ] Uma pessoa com acesso apenas à não produção não consegue acessar a conta de produção.
- [ ] Uma tentativa de desativar a trilha de auditoria a partir da conta de produção é negada pela política de controle da organização.
- [ ] Uma ação executada na conta de produção aparece na trilha da organização.
- [ ] Cada conta tem um alerta de custo configurado e testado.

## Pendências

Nenhuma.
