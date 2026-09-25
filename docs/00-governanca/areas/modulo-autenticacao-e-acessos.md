---
tipo: indice
aliases:
  - Módulo — Autenticação e Acessos
  - Mapa de Autenticação e Acessos
status: em-revisao
modulo: autenticacao-e-acessos
area: governanca
atualizado_em: 2026-09-24
aprovado_por:
aprovado_em:
tags:
  - tipo/indice
  - status/em-revisao
  - area/governanca
  - modulo/autenticacao-e-acessos
---

# Módulo — Autenticação e Acessos

Reúne todos os documentos do módulo, incluindo os que vivem fora de `docs/03-modulos/`: decisões arquiteturais, requisitos não funcionais, contratos, experiência do usuário e tasks.

Este mapa diz **onde está cada coisa**. O que o módulo é, quais são seus limites, conceitos e integrações está no [Overview de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/README.md).

Busca sempre atualizada: `tag:#modulo/autenticacao-e-acessos`

## Por onde começar

| Se você precisa | Abra |
| --- | --- |
| Entender o que o módulo faz | [Overview de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/README.md) |
| Entender como ele é construído | [HLD do módulo de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/hld-do-modulo.md) |
| Implementar uma funcionalidade | A Feature Spec correspondente, abaixo |
| Integrar um cliente | [Contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml) |
| Saber o que ainda não foi decidido | A seção de pendências de cada documento e as decisões abaixo, todas `Proposto` |

## Documentos do módulo

| Documento | Para que serve | Quando consultar |
| --- | --- | --- |
| [Overview de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/README.md) | Objetivo, limites, conceitos, funcionalidades e integrações | Primeira leitura do módulo |
| [HLD do módulo de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/hld-do-modulo.md) | Componentes, dados, fluxos macro, segurança e auditoria | Antes de mexer na arquitetura do serviço |
| [Requisitos funcionais de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/requisitos-funcionais.md) | Capacidades do sistema, de `RF-AUTH-01` a `RF-AUTH-25` | Para confirmar se uma capacidade está registrada |
| [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md) | Condições e invariáveis, de `RN-AUTH-01` a `RN-AUTH-37` | Ao implementar comportamento condicionado por regra |
| [Requisitos não funcionais de Autenticação e Acessos](../../02-arquitetura/requisitos-nao-funcionais/autenticacao-e-acessos.md) | Segurança, disponibilidade, desempenho e auditoria | Ao definir metas verificáveis ou critérios de teste |

## Feature Specs

| Feature | Situação da implementação |
| --- | --- |
| [FEAT-AUTH-001 — Login por e-mail e senha](../../03-modulos/autenticacao-e-acessos/features/feat-auth-001-login-por-email-e-senha.md) | Implementada, com ajustes |
| [FEAT-AUTH-002 — Renovação do acesso com rotação do refresh token](../../03-modulos/autenticacao-e-acessos/features/feat-auth-002-renovacao-do-acesso.md) | Implementada, com ajustes |
| [FEAT-AUTH-003 — Confirmação de atividade da sessão](../../03-modulos/autenticacao-e-acessos/features/feat-auth-003-confirmacao-de-atividade-da-sessao.md) | Implementada, com ajustes |
| [FEAT-AUTH-004 — Encerramento da sessão autenticada](../../03-modulos/autenticacao-e-acessos/features/feat-auth-004-encerramento-de-sessao.md) | Implementada, com ajustes |
| [FEAT-AUTH-005 — Identidade do usuário autenticado e janela da sessão](../../03-modulos/autenticacao-e-acessos/features/feat-auth-005-identidade-do-usuario-autenticado.md) | Implementada, com ajustes |
| [FEAT-AUTH-006 — Redefinição de senha](../../03-modulos/autenticacao-e-acessos/features/feat-auth-006-redefinicao-de-senha.md) | Implementada em duas etapas; o contrato prevê três |
| [FEAT-AUTH-007 — Limite de requisições nas rotas de autenticação](../../03-modulos/autenticacao-e-acessos/features/feat-auth-007-limite-de-requisicoes-nas-rotas-de-autenticacao.md) | Implementada, com ajustes |
| [FEAT-AUTH-008 — Auditoria dos eventos de autenticação](../../03-modulos/autenticacao-e-acessos/features/feat-auth-008-auditoria-dos-eventos-de-autenticacao.md) | Implementada parcialmente |

## Decisões arquiteturais

Decisões tomadas para este módulo. Todas estão com situação `Proposto`: nenhuma foi aceita formalmente.

| ADR | Assunto |
| --- | --- |
| [ADR-005 — Ciclo de vida dos tokens e sessões](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) | Validade, rotação e revogação de tokens e sessões |
| [ADR-006 — Proteção e armazenamento de senhas](../../02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md) | Algoritmo de hash e política de senha |
| [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) | Perfis, permissões e escopo |
| [ADR-013 — Identidade e papéis na autenticação](../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md) | Vocabulário de papéis e identidade do usuário autenticado |
| [ADR-014 — Recuperação de senha com código de seis dígitos](../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md) | Fluxo de redefinição em três etapas |
| [ADR-019 — Respostas e erros de autorização](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) | HTTP 403, envelope de erro e permissões efetivas |

Decisões transversais do SURA que este módulo aplica:

| ADR | Efeito sobre o módulo |
| --- | --- |
| [ADR-001 — Persistência por microsserviço](../../02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md) | Propriedade dos dados da Auth API |
| [ADR-002 — Execução dos microsserviços no ECS com Fargate](../../02-arquitetura/adrs/ADR-002-execucao-dos-microsservicos-no-ecs-com-fargate.md) | Arquitetura de entrada e execução do serviço |
| [ADR-004 — Isolamento dos ambientes AWS](../../02-arquitetura/adrs/ADR-004-isolamento-dos-ambientes-aws.md) | Separação de desenvolvimento, homologação e produção |
| [ADR-008 — Retenção e integridade da auditoria](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md) | Política dos eventos de auditoria do módulo |
| [ADR-009 — Redis para limite de requisições e cache](../../02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md) | Limite de requisições das rotas de autenticação |
| [ADR-010 — camelCase nos contratos públicos](../../02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md) | Convenção de nomes dos campos expostos |
| [ADR-011 — Validação HTTP 400 segura e estrita](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md) | Tratamento de erros de validação |
| [ADR-012 — Versionamento público em `/api/v1`](../../02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md) | Prefixo das rotas públicas |

## Contratos

- [Contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml)
- [Convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md)

## Experiência do usuário

> **PENDENTE:** o módulo não possui fluxos, wireframes nem especificações de UX/UI. Faltam login, recuperação e alteração de senha, confirmação de atividade da sessão e logout, conforme registrado no [Overview de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/README.md).

## Tasks

| Task | Categoria | Entrega |
| --- | --- | --- |
| [TASK-DOC-017 — Atualizar o contrato OpenAPI de Autenticação e Acessos](../../09-tasks/documentacao/task-doc-017-atualizar-contrato-openapi-autenticacao.md) | Documentação | Atualizar o contrato conforme `ADR-005` a `ADR-007`, `ADR-010` a `ADR-014` e `ADR-019` |
| [TASK-DOC-018 — Descontinuar a confirmação de atividade no acervo](../../09-tasks/documentacao/task-doc-018-descontinuar-confirmacao-de-atividade.md) | Documentação | Descontinuar a confirmação de atividade conforme `ADR-005` |

Os identificadores `TASK-AUTH-001` a `TASK-AUTH-013` pertenceram a Tasks removidas e não devem ser reutilizados.

## Arquitetura de referência

- [HLD geral do SURA](../../02-arquitetura/hld/hld-geral-sura.md)
- [Modelo de Dados Conceitual Inicial](../../02-arquitetura/diagramas/modelo-de-dados-conceitual-inicial.md)

## Mapas vizinhos

- [Módulo — Estrutura Organizacional](modulo-estrutura-organizacional.md), que mantém cargos, setores e vínculos
- [Área — Produto](area-produto.md), [Área — Arquitetura](area-arquitetura.md) e [Área — Contratos](area-contratos.md)
- [Mapa das áreas](README.md)
