---
tipo: task
status: aprovado
identificador: TASK-INFRA-013
area: infraestrutura
atualizado_em: 2026-12-04
tags:
  - tipo/task
  - status/aprovado
  - area/infraestrutura
---

# TASK-INFRA-013 — Definir e contratar a plataforma de repositórios e CI/CD

## Objetivo

Escolher e contratar a plataforma que hospeda os repositórios de código do SURA e executa os pipelines de integração e entrega, para que cada serviço tenha o pipeline exigido pelo HLD geral e o Terraform tenha fluxo de revisão do plano.

## Contexto

Área de Infraestrutura. A [seção 8.2 do HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md#82-entrega) exige, para cada serviço, pipeline independente que teste, construa a imagem, publique no registro privado de imagens, implante, verifique a saúde e permita reverter a implantação. A seção 12 mantém como pendência "definir infraestrutura como código e estratégia completa de CI/CD".

Nenhuma plataforma foi escolhida. A [TASK-INFRA-004](task-infra-004-estruturar-a-infraestrutura-em-terraform.md) exige um "fluxo de revisão do plano antes de aplicar, integrado ao processo de entrega", que depende dessa escolha.

## Escopo

- Comparar os candidatos abaixo pelos critérios desta task;
- registrar a escolha e a justificativa;
- contratar o plano escolhido, em nome da Rede Andrade;
- criar a organização e os repositórios iniciais, com acesso da equipe por conta nominal;
- configurar a autenticação dos pipelines no provedor de nuvem por credencial temporária, sem chave de acesso permanente;
- proteger a ramificação principal com revisão obrigatória.

## Fora do escopo

- Pipeline completo de cada serviço, que é entrega própria;
- fluxo de revisão do plano do Terraform, tratado na TASK-INFRA-004;
- repositório desta documentação, salvo decisão em contrário no Registro da escolha.

## Regras e referências

- [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md), seções 3, 8.2 e 12;
- [ADR-002 — Execução dos microsserviços em contêineres gerenciados](../../02-arquitetura/adrs/ADR-002-execucao-dos-microsservicos-em-conteineres-gerenciados.md);
- [ADR-004 — Isolamento dos ambientes na nuvem](../../02-arquitetura/adrs/ADR-004-isolamento-dos-ambientes-na-nuvem.md);
- [ADR-024 — Infraestrutura como código com Terraform](../../02-arquitetura/adrs/ADR-024-infraestrutura-como-codigo-com-terraform.md).

## Candidatos

| Candidato | Descrição |
|---|---|
| GitHub com GitHub Actions | Repositórios e pipelines na mesma plataforma, cobrados por usuário e por minutos de execução |
| GitLab com GitLab CI | Repositórios e pipelines na mesma plataforma, em nuvem ou com executores próprios |
| Pipelines gerenciados do provedor de nuvem | Pipelines na conta do provedor, com repositório hospedado em plataforma externa |

## Critérios de escolha

- Autenticação no provedor de nuvem por credencial temporária, sem chave de acesso permanente, conforme a TASK-INFRA-005;
- separação entre a implantação em não produção e em produção, com aprovação compatível com o ambiente (seção 8.2 do HLD geral);
- publicação no registro privado de imagens e implantação nos contêineres gerenciados;
- execução do plano do Terraform com registro da revisão;
- guarda de segredos fora do repositório;
- custo proporcional ao tamanho da equipe e ao volume de execuções;
- esforço de operação, considerando equipe pequena e preferência por serviços gerenciados (seção 3 do HLD geral).

## Dependências

Bloqueada por:

- [TASK-INFRA-005 — Contratar o provedor de nuvem e configurar as contas do SURA](task-infra-005-contratar-o-provedor-de-nuvem-e-configurar-as-contas.md), para a autenticação dos pipelines no provedor de nuvem.

Desbloqueia:

- [TASK-INFRA-004 — Estruturar a infraestrutura em Terraform](task-infra-004-estruturar-a-infraestrutura-em-terraform.md), no fluxo de revisão do plano;
- os pipelines por serviço da seção 8.2 do HLD geral;
- a construção do aplicativo para a [TASK-INFRA-012](task-infra-012-contratar-contas-das-lojas-de-aplicativo.md).

## Registro da escolha

Preenchido na execução da task.

| Item | Registro |
|---|---|
| Plataforma escolhida | — |
| Plano contratado | — |
| Justificativa | Avaliação de cada candidato pelos critérios de escolha |
| Titular da conta | — |
| Responsável pela decisão | — |
| Custo mensal estimado | — |
| Data | AAAA-MM-DD |

## Critérios de aceite

- [ ] A seção Registro da escolha está preenchida e avalia os três candidatos por todos os critérios de escolha.
- [ ] A conta da plataforma está em nome da Rede Andrade, e cada pessoa da equipe acessa por conta nominal.
- [ ] Um pipeline de teste obtém credencial temporária na conta de não produção sem chave de acesso armazenada.
- [ ] Um pipeline com credencial de não produção não consegue alterar recurso da conta de produção.
- [ ] Uma alteração na ramificação principal sem revisão é recusada.
- [ ] Nenhum segredo está versionado nos repositórios criados.

## Pendências

Nenhuma.
