---
tipo: task
status: aprovado
identificador: TASK-INFRA-007
modulo:
  - autenticacao-e-acessos
  - usuarios
area: infraestrutura
atualizado_em: 2026-12-04
tags:
  - tipo/task
  - status/aprovado
  - area/infraestrutura
  - modulo/autenticacao-e-acessos
  - modulo/usuarios
---

# TASK-INFRA-007 — Definir e contratar o serviço de envio de e-mail

## Objetivo

Escolher, contratar e configurar em cada ambiente o serviço que envia o código de recuperação de senha e os dois e-mails do convite de funcionário, para que a [TASK-AUTH-027](../../09-tasks/backend/task-auth-027-recuperacao-de-senha-em-tres-etapas.md) e as Tasks do convite possam ser implementadas e verificadas.

## Contexto

Área de Infraestrutura, a serviço dos módulos de Autenticação e Acessos e de Usuários. O [ADR-014](../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md) fixa o e-mail como canal único da recuperação de senha e registra que "o envio de e-mail passa a ser dependência crítica do acesso. Sem ele, quem esquece a senha não entra, e não há canal alternativo". O ADR não escolhe o serviço de envio, e nenhum documento de `docs/` o define.

O código enviado vale por 600 segundos, com reenvio após 60 segundos. Um envio lento consome a validade antes de o usuário ler a mensagem.

Em 2026-10-06, o Tech Lead decidiu que o cadastro de funcionários passa a ser feito por convite, conforme a [TASK-DOC-041](../documentacao/task-doc-041-atualizar-acervo-para-cadastro-por-convite.md). O novo funcionário recebe dois e-mails: um com o link de download do aplicativo e outro de primeiro acesso, com uma senha temporária válida por 24 horas. Pelo ADR-026 — Convite e credencial temporária, com decisão `proposto` no PR #42, cada e-mail sai de um serviço:

| E-mail | Serviço que envia |
| --- | --- |
| Código de recuperação de senha | Auth API |
| Primeiro acesso, com a senha temporária | Auth API |
| Download do aplicativo | Serviço de Usuários |

No ambiente local, os dois e-mails do convite usam o mesmo mecanismo do e-mail de redefinição de senha: envio SMTP para o Mailpit, sem conexão externa nem credencial. Em testes, um emissor que não envia nada substitui o envio (ADR-026). Na entrega de 23/10, esses envios são feitos por esse mock.

## Escopo

- Comparar os candidatos abaixo pelos critérios desta task;
- registrar a escolha e a justificativa;
- contratar ou habilitar o serviço escolhido;
- definir o domínio e o endereço remetente e autenticá-los com SPF, DKIM e DMARC;
- configurar o serviço por ambiente, isolado conforme o [ADR-004](../../02-arquitetura/adrs/ADR-004-isolamento-dos-ambientes-na-nuvem.md), com credenciais no gerenciador de segredos para a Auth API e para o Serviço de Usuários;
- definir como o ambiente local representa o envio sem conexão e sem credencial, conforme o [ADR-022](../../02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md), mantendo para os e-mails do convite o envio SMTP para o Mailpit do ADR-026.

## Fora do escopo

- Geração, validação e envio do código pela Auth API, implementados na TASK-AUTH-027;
- geração da senha temporária e envio de cada e-mail do convite, decididos no ADR-026 e implementados nas Tasks do convite;
- texto e modelo da mensagem, definidos no Conteúdo e Mensagens — E-mails do Convite, elaborado na subtask 041.7 da TASK-DOC-041;
- envio por SMS, que o ADR-014 coloca fora do escopo do SURA;
- contratação do provedor de nuvem, tratada na [TASK-INFRA-005](task-infra-005-contratar-o-provedor-de-nuvem-e-configurar-as-contas.md).

## Regras e referências

- [ADR-014 — Recuperação de senha com código de seis dígitos](../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md);
- [ADR-004 — Isolamento dos ambientes na nuvem](../../02-arquitetura/adrs/ADR-004-isolamento-dos-ambientes-na-nuvem.md);
- [ADR-021 — Mocks de dependências entre serviços](../../02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md);
- [ADR-024 — Infraestrutura como código com Terraform](../../02-arquitetura/adrs/ADR-024-infraestrutura-como-codigo-com-terraform.md);
- ADR-026 — Convite e credencial temporária, no PR #42;
- [FEAT-AUTH-006 — Redefinição de senha](../../03-modulos/autenticacao-e-acessos/features/feat-auth-006-redefinicao-de-senha.md) (status: aprovado);
- FEAT-USER-012 — Convite de funcionário, aprovada pelo autor no PR #43;
- [HLD geral do SURA, seção 7](../../02-arquitetura/hld/hld-geral-sura.md#7-segurança-e-lgpd), quanto a segredos no gerenciador de segredos.

## Candidatos

| Candidato | Descrição |
|---|---|
| Serviço de envio de e-mail do provedor de nuvem | Serviço gerenciado de envio do provedor; a conta nova pode começar em modo *sandbox* e exigir solicitação de acesso de produção |
| SMTP do e-mail corporativo da Rede Andrade | Envio pela plataforma de e-mail já usada pela empresa |
| Serviço transacional de terceiro | Envio por API de fornecedor externo |

## Critérios de escolha

- Disponibilidade, já que o e-mail é dependência crítica do acesso (ADR-014);
- tempo de entrega inferior ao intervalo de reenvio de 60 segundos: acima disso, o usuário pode pedir novo código, que invalida o anterior, antes de receber o primeiro;
- entrega na caixa de entrada do e-mail corporativo, e não no spam;
- entrega na caixa de entrada do e-mail informado no convite, que pode não ser corporativo;
- retenção do conteúdo da mensagem pelo fornecedor, já que o código e a senha temporária viajam em texto claro no e-mail;
- limites de envio compatíveis com o reenvio a cada 60 segundos e até 5 pedidos em 15 minutos por usuário;
- onde os dados do destinatário são processados, considerando a criticidade LGPD;
- custo proporcional ao volume;
- isolamento por ambiente e configuração por código.

## Dependências

- Candidato do provedor de nuvem: depende da TASK-INFRA-005, que cria as contas, e da [TASK-INFRA-004](task-infra-004-estruturar-a-infraestrutura-em-terraform.md), para configurar por código;
- qualquer candidato: as credenciais ficam no gerenciador de segredos, o que também depende da TASK-INFRA-005;
- qualquer candidato: o domínio remetente é definido na [TASK-INFRA-011 — Definir e registrar o domínio público e o provedor de DNS](task-infra-011-definir-dominio-e-dns.md);
- a TASK-AUTH-027 depende desta task;
- o envio real dos e-mails do convite depende desta task e do merge do ADR-026.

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
- [ ] A credencial de envio de cada ambiente está no gerenciador de segredos e não aparece no repositório.
- [ ] Desenvolvimento, homologação e produção usam credenciais distintas.
- [ ] A Auth API e o Serviço de Usuários têm, cada um, acesso à credencial de envio do próprio ambiente.
- [ ] O ambiente local tem forma definida de capturar o e-mail enviado, sem conexão e sem credencial.
- [ ] No ambiente local, os dois e-mails do convite são capturados pelo Mailpit, sem conexão e sem credencial.
- [ ] Quando o serviço é configurado no provedor de nuvem, a configuração está em código.

## Pendências

> **PENDENTE:** o e-mail informado no convite pode ser pessoal, e não corporativo. Falta definir com qual tipo de caixa de entrada externa a entrega deve ser testada.

> **PENDENTE:** definir se a Auth API e o Serviço de Usuários usam a mesma credencial e o mesmo remetente ou credenciais e remetentes separados.
