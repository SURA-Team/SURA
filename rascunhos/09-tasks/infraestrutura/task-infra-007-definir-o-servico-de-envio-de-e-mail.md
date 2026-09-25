---
tipo: task
status: rascunho
identificador: TASK-INFRA-007
modulo: autenticacao-e-acessos
area: infraestrutura
atualizado_em: 2026-09-25
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - area/infraestrutura
  - modulo/autenticacao-e-acessos
---

# TASK-INFRA-007 — Definir e contratar o serviço de envio de e-mail

## Objetivo

Escolher, contratar e configurar em cada ambiente o serviço que envia o código de recuperação de senha, para que a [TASK-AUTH-027](../../../docs/09-tasks/backend/task-auth-027-recuperacao-de-senha-em-tres-etapas.md) possa ser implementada e verificada.

## Contexto

Área de Infraestrutura, a serviço do módulo de Autenticação e Acessos. O [ADR-014](../../../docs/02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md) fixa o e-mail como canal único da recuperação de senha e registra que "o envio de e-mail passa a ser dependência crítica do acesso. Sem ele, quem esquece a senha não entra, e não há canal alternativo". O ADR não escolhe o serviço de envio, e nenhum documento de `docs/` o define.

O código enviado vale por 600 segundos, com reenvio após 60 segundos. Um envio lento consome a validade antes de o usuário ler a mensagem.

## Escopo

- Comparar os candidatos abaixo pelos critérios desta task;
- registrar a escolha e a justificativa;
- contratar ou habilitar o serviço escolhido;
- definir o domínio e o endereço remetente e autenticá-los com SPF, DKIM e DMARC;
- configurar o serviço por ambiente, isolado conforme o [ADR-004](../../../docs/02-arquitetura/adrs/ADR-004-isolamento-dos-ambientes-aws.md), com credenciais no AWS Secrets Manager;
- definir como o ambiente local representa o envio sem conexão e sem credencial, conforme o [ADR-022](../../../docs/02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md).

## Fora do escopo

- Geração, validação e envio do código pela Auth API, implementados na TASK-AUTH-027;
- texto e modelo da mensagem;
- envio por SMS, que o ADR-014 coloca fora do escopo do SURA;
- contratação da AWS, tratada na [TASK-INFRA-005](task-infra-005-contratar-a-aws-e-configurar-as-contas.md).

## Regras e referências

- [ADR-014 — Recuperação de senha com código de seis dígitos](../../../docs/02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md);
- [ADR-004 — Isolamento dos ambientes AWS](../../../docs/02-arquitetura/adrs/ADR-004-isolamento-dos-ambientes-aws.md);
- [ADR-024 — Infraestrutura como código com Terraform](../../../docs/02-arquitetura/adrs/ADR-024-infraestrutura-como-codigo-com-terraform.md);
- [FEAT-AUTH-006 — Redefinição de senha](../../../docs/03-modulos/autenticacao-e-acessos/features/feat-auth-006-redefinicao-de-senha.md) (status: em revisão);
- [HLD geral do SURA, seção 7](../../../docs/02-arquitetura/hld/hld-geral-sura.md#7-segurança-e-lgpd), quanto a segredos no Secrets Manager.

## Candidatos

| Candidato | Descrição |
|---|---|
| Amazon SES | Serviço de envio da AWS; a conta nova começa em modo *sandbox* e exige solicitação de acesso de produção |
| SMTP do e-mail corporativo da Rede Andrade | Envio pela plataforma de e-mail já usada pela empresa |
| Serviço transacional de terceiro | Envio por API de fornecedor externo |

## Critérios de escolha

- Disponibilidade, já que o e-mail é dependência crítica do acesso (ADR-014);
- tempo de entrega inferior ao intervalo de reenvio de 60 segundos: acima disso, o usuário pode pedir novo código, que invalida o anterior, antes de receber o primeiro;
- entrega na caixa de entrada do e-mail corporativo, e não no spam;
- retenção do conteúdo da mensagem pelo fornecedor, já que o código viaja em texto claro no e-mail;
- limites de envio compatíveis com o reenvio a cada 60 segundos e até 5 pedidos em 15 minutos por usuário;
- onde os dados do destinatário são processados, considerando a criticidade LGPD;
- custo proporcional ao volume;
- isolamento por ambiente e configuração por código.

## Dependências

- Candidato da AWS: depende da TASK-INFRA-005, que cria as contas, e da [TASK-INFRA-004](task-infra-004-estruturar-a-infraestrutura-em-terraform.md), para configurar por código;
- qualquer candidato: as credenciais ficam no Secrets Manager, o que também depende da TASK-INFRA-005;
- a TASK-AUTH-027 depende desta task.

## Registro da escolha

Preenchido na execução da task.

| Item | Registro |
|---|---|
| Serviço escolhido | — |
| Justificativa | Avaliação de cada candidato pelos critérios de escolha |
| Domínio e endereço remetente | — |
| Tempo medido de entrega | — |
| Responsável pela decisão | — |
| Data | AAAA-MM-DD |

## Critérios de aceite

- [ ] A seção Registro da escolha está preenchida e avalia os três candidatos por todos os critérios de escolha.
- [ ] O domínio remetente passa na verificação de SPF, DKIM e DMARC.
- [ ] Uma mensagem de teste enviada em não produção chega à caixa de entrada de um e-mail corporativo da Rede Andrade, e não ao spam.
- [ ] O tempo de entrega, medido em não produção, está registrado e é inferior a 60 segundos.
- [ ] A credencial de envio de cada ambiente está no Secrets Manager e não aparece no repositório.
- [ ] Desenvolvimento, homologação e produção usam credenciais distintas.
- [ ] O ambiente local tem forma definida de capturar o e-mail enviado, sem conexão e sem credencial.
- [ ] Quando o serviço é configurado na AWS, a configuração está em código.

## Pendências

Nenhuma.

---

**Área:** [Infraestrutura](../../../docs/00-governanca/areas/area-infraestrutura.md) · **Módulo:** [Autenticação e Acessos](../../../docs/00-governanca/areas/modulo-autenticacao-e-acessos.md)
