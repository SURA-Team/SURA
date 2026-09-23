---
tipo: indice
status: em-revisao
area: produto
atualizado_em: 2026-09-23
aprovado_por:
aprovado_em:
tags:
  - tipo/indice
  - status/em-revisao
  - area/produto
---

# Área — Produto

Reúne o que o sistema faz: overviews de módulo, Feature Specs, requisitos funcionais, regras de negócio, casos de uso e matrizes.

Busca sempre atualizada: `tag:#area/produto`

## Módulos

| Módulo | Overview | Mapa do módulo |
| --- | --- | --- |
| Autenticação e Acessos | [Overview de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/README.md) | [Módulo — Autenticação e Acessos](modulo-autenticacao-e-acessos.md) |
| Estrutura Organizacional | Ainda não possui Overview | [Módulo — Estrutura Organizacional](modulo-estrutura-organizacional.md) |

O mapa do módulo reúne tudo que pertence a ele, inclusive o que é de outras áreas: ADRs, contratos, requisitos não funcionais e documentos de UX. Esta área lista apenas o que é de Produto.

## Autenticação e Acessos

- [Requisitos funcionais de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/requisitos-funcionais.md)
- [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md)

O HLD do módulo é de arquitetura e está em [Área — Arquitetura](area-arquitetura.md).

Feature Specs:

| Feature | Situação da implementação |
| --- | --- |
| [FEAT-AUTH-001 — Login por e-mail e senha](../../03-modulos/autenticacao-e-acessos/features/feat-auth-001-login-por-email-e-senha.md) | Implementada, com ajustes |
| [FEAT-AUTH-002 — Renovação do acesso](../../03-modulos/autenticacao-e-acessos/features/feat-auth-002-renovacao-do-acesso.md) | Implementada, com ajustes |
| [FEAT-AUTH-003 — Confirmação de atividade da sessão](../../03-modulos/autenticacao-e-acessos/features/feat-auth-003-confirmacao-de-atividade-da-sessao.md) | Implementada, com ajustes |
| [FEAT-AUTH-004 — Encerramento da sessão](../../03-modulos/autenticacao-e-acessos/features/feat-auth-004-encerramento-de-sessao.md) | Implementada, com ajustes |
| [FEAT-AUTH-005 — Identidade do usuário autenticado](../../03-modulos/autenticacao-e-acessos/features/feat-auth-005-identidade-do-usuario-autenticado.md) | Implementada, com ajustes |
| [FEAT-AUTH-006 — Redefinição de senha](../../03-modulos/autenticacao-e-acessos/features/feat-auth-006-redefinicao-de-senha.md) | Implementada em duas etapas; o contrato prevê três |
| [FEAT-AUTH-007 — Limite de requisições](../../03-modulos/autenticacao-e-acessos/features/feat-auth-007-limite-de-requisicoes-nas-rotas-de-autenticacao.md) | Implementada, com ajustes |
| [FEAT-AUTH-008 — Auditoria dos eventos](../../03-modulos/autenticacao-e-acessos/features/feat-auth-008-auditoria-dos-eventos-de-autenticacao.md) | Implementada parcialmente |

## Estrutura Organizacional

- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md)
- [Casos de uso de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/casos-de-uso.md)
- [Matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md)

## Áreas vizinhas

- [Área — UX/UI](area-ux-ui.md), que detalha a experiência
- [Área — Backend](area-backend.md), que implementa o comportamento
- [Área — Arquitetura](area-arquitetura.md), que sustenta as decisões técnicas
- [Mapa das áreas](README.md)

## Pendências

> **PENDENTE:** o módulo Estrutura Organizacional não possui Overview nem HLD, embora já tenha regras, casos de uso e matriz de permissões.

> **PENDENTE:** os módulos Usuários, Arquivos, Chat e Gerenciamento de Tarefas ainda não possuem documentação.

> **PENDENTE:** validar com Produto a divisão em Feature Specs e as capacidades sem requisito.
