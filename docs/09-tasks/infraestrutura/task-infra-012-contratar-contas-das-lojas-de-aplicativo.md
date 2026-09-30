---
tipo: task
status: aprovado
identificador: TASK-INFRA-012
area: infraestrutura
atualizado_em: 2026-09-29
aprovado_por: Eduardo Kipper
aprovado_em: 2026-09-29
tags:
  - tipo/task
  - status/aprovado
  - area/infraestrutura
---

# TASK-INFRA-012 — Contratar as contas de desenvolvedor das lojas de aplicativo

## Objetivo

Contratar e configurar, em nome da Rede Andrade, as contas de desenvolvedor da Apple e do Google, para que o aplicativo React Native do SURA possa ser distribuído aos colaboradores, inclusive em testes internos.

## Contexto

Área de Infraestrutura. O [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md) define o aplicativo React Native como a interface principal do sistema, na seção 5.1. Distribuí-lo em iOS e Android exige conta de desenvolvedor em cada plataforma, e as duas são pagas: a da Apple com assinatura anual, a do Google com taxa de registro.

Nenhuma conta foi contratada, e nenhum documento de `docs/` define a forma de distribuição. Nenhuma task em rascunho depende desta hoje. A dependência aparece na primeira entrega do aplicativo a colaboradores fora da equipe de desenvolvimento.

## Escopo

- Decidir, para cada plataforma, entre distribuição pública na loja e distribuição restrita aos colaboradores, e registrar a escolha;
- reunir os pré-requisitos cadastrais da organização, como o número D-U-N-S exigido pela Apple para contas de organização;
- contratar a conta Apple Developer Program e a conta Google Play Console em nome da Rede Andrade;
- configurar o acesso da equipe por convite, com papéis mínimos, sem compartilhar a credencial do titular;
- habilitar o canal de testes internos de cada loja.

## Fora do escopo

- Publicação do aplicativo e preparação das páginas nas lojas;
- pipeline de construção e assinatura do aplicativo, que depende da [TASK-INFRA-013](task-infra-013-definir-repositorio-e-ci-cd.md);
- aplicativo desktop, que é cliente futuro.

## Regras e referências

- [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md), seções 3 e 5.1.

## Candidatos

| Plataforma | Opções de distribuição |
|---|---|
| iOS | Apple Developer Program com App Store em distribuição restrita; Apple Developer Program com distribuição pública; Apple Developer Enterprise Program, sujeito aos critérios de elegibilidade da Apple |
| Android | Google Play Console com distribuição restrita a uma organização; Google Play Console com distribuição pública |

## Critérios de escolha

- Titularidade das contas em nome da Rede Andrade, e não de pessoa;
- restrição do aplicativo aos colaboradores, já que o SURA é sistema interno (seção 3 do HLD geral);
- disponibilidade de canal de testes internos antes da publicação;
- prazo de aprovação da conta e dos pré-requisitos cadastrais;
- custo anual ou taxa de registro;
- gestão de acesso da equipe sem compartilhamento de credencial;
- custódia das chaves de assinatura do aplicativo.

## Dependências

Bloqueada por: nenhuma task.

Desbloqueia: a distribuição do aplicativo React Native. Nenhuma task existente depende dela hoje.

## Registro da contratação

Preenchido na execução da task.

| Item | Registro |
|---|---|
| Forma de distribuição por plataforma | — |
| Justificativa | Avaliação das opções pelos critérios de escolha |
| Titular das contas | — |
| Responsável pela renovação | — |
| Custo anual ou taxa | — |
| Data da contratação | AAAA-MM-DD |

## Critérios de aceite

- [ ] A seção Registro da contratação está preenchida e avalia as opções de cada plataforma por todos os critérios de escolha.
- [ ] A conta da Apple e a conta do Google estão ativas e em nome da Rede Andrade.
- [ ] Uma pessoa da equipe acessa cada conta por convite próprio, com papel restrito, sem usar a credencial do titular.
- [ ] Uma versão de teste do aplicativo é instalada por um colaborador pelo canal de testes internos de cada plataforma.
- [ ] O local de custódia das chaves de assinatura está registrado, e as chaves não estão no repositório.

## Pendências

Nenhuma.
