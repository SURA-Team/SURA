---
tipo: task
status: aprovado
identificador: TASK-INFRA-011
area: infraestrutura
atualizado_em: 2026-12-04
tags:
  - tipo/task
  - status/aprovado
  - area/infraestrutura
---

# TASK-INFRA-011 — Definir e registrar o domínio público e o provedor de DNS

## Objetivo

Escolher, registrar ou contratar o domínio público do SURA e o provedor de DNS, para que o gateway de API tenha endereço e certificado próprios e o envio de e-mail tenha domínio remetente autenticado.

## Contexto

Área de Infraestrutura. A [seção 4 do HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md#4-visão-de-contexto) estabelece acesso pela internet, e a [seção 7](../../02-arquitetura/hld/hld-geral-sura.md#7-segurança-e-lgpd) exige TLS em todo tráfego externo. A [seção 9](../../02-arquitetura/hld/hld-geral-sura.md#9-observabilidade-e-auditoria) inclui a expiração de certificados entre os itens monitorados.

Nenhum documento de `docs/` define o domínio do SURA, e as [Convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md) registram como `PENDENTE` os hosts de desenvolvimento, homologação e produção. Duas tasks dependem dessa escolha:

- a [TASK-INFRA-009](task-infra-009-provisionar-gateway-de-api-e-waf.md) precisa do domínio para o endereço e o certificado do gateway;
- a [TASK-INFRA-007](task-infra-007-definir-o-servico-de-envio-de-e-mail.md) precisa do domínio remetente para configurar SPF, DKIM e DMARC.

## Escopo

- Comparar os candidatos abaixo pelos critérios desta task;
- registrar a escolha e a justificativa;
- registrar ou contratar o domínio e o provedor de DNS, em nome da Rede Andrade;
- definir o nome de host de cada ambiente;
- definir o domínio ou subdomínio remetente de e-mail;
- registrar o responsável pela renovação.

## Fora do escopo

- Certificado TLS e associação do domínio ao gateway, tratados na TASK-INFRA-009;
- registros de SPF, DKIM e DMARC, tratados na TASK-INFRA-007;
- contratação do provedor de nuvem, tratada na [TASK-INFRA-005](task-infra-005-contratar-o-provedor-de-nuvem-e-configurar-as-contas.md).

## Regras e referências

- [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md), seções 4, 7, 8.1 e 9;
- [ADR-004 — Isolamento dos ambientes na nuvem](../../02-arquitetura/adrs/ADR-004-isolamento-dos-ambientes-na-nuvem.md);
- [ADR-024 — Infraestrutura como código com Terraform](../../02-arquitetura/adrs/ADR-024-infraestrutura-como-codigo-com-terraform.md);
- [Convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md), pendência sobre os hosts (status: em revisão; não constitui decisão aprovada).

## Candidatos

| Candidato | Descrição |
|---|---|
| Registro e DNS no provedor de nuvem | Domínio registrado e zona hospedada no DNS gerenciado do provedor |
| Registrador nacional com DNS no provedor de nuvem | Domínio `.com.br` registrado em registrador brasileiro, com a zona delegada ao DNS gerenciado do provedor |
| Subdomínio de domínio existente da Rede Andrade | Uso de subdomínio de um domínio que a empresa já possua, com delegação ao DNS escolhido |

## Critérios de escolha

- Titularidade do domínio em nome da Rede Andrade, e não de pessoa;
- disponibilidade do DNS, já que a operação é de 24 horas (seção 3 do HLD geral);
- configuração dos registros por código, conforme o ADR-024;
- separação entre os nomes de produção e de não produção, conforme o ADR-004;
- compatibilidade com certificado TLS gerenciado no provedor de nuvem;
- uso do mesmo domínio, ou de subdomínio, como remetente de e-mail autenticado;
- custo anual de registro e de hospedagem da zona;
- risco de expiração por falta de renovação.

## Dependências

Bloqueada por:

- [TASK-INFRA-005 — Contratar o provedor de nuvem e configurar as contas do SURA](task-infra-005-contratar-o-provedor-de-nuvem-e-configurar-as-contas.md), quando o registro ou a zona ficarem no DNS gerenciado do provedor.

Desbloqueia:

- [TASK-INFRA-009 — Provisionar o gateway de API e o WAF por ambiente](task-infra-009-provisionar-gateway-de-api-e-waf.md);
- [TASK-INFRA-007 — Definir e contratar o serviço de envio de e-mail](task-infra-007-definir-o-servico-de-envio-de-e-mail.md).

## Registro da escolha

Preenchido na execução da task.

| Item | Registro |
|---|---|
| Domínio e provedor de DNS escolhidos | — |
| Justificativa | Avaliação de cada candidato pelos critérios de escolha |
| Hosts por ambiente | — |
| Domínio remetente de e-mail | — |
| Titular do domínio | — |
| Responsável pela renovação | — |
| Custo anual | — |
| Data | AAAA-MM-DD |

## Critérios de aceite

- [ ] A seção Registro da escolha está preenchida e avalia os três candidatos por todos os critérios de escolha.
- [ ] O domínio está registrado em nome da Rede Andrade, com renovação automática ativa ou responsável registrado.
- [ ] O domínio resolve pelo provedor de DNS escolhido.
- [ ] Os hosts de produção e de não produção estão definidos e são distintos.
- [ ] O domínio remetente de e-mail está definido e referenciado na TASK-INFRA-007.
- [ ] Quando o DNS está no provedor de nuvem, a zona está descrita em código.

## Pendências

Nenhuma.
