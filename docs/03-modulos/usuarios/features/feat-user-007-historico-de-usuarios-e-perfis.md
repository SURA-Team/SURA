---
tipo: feature
status: aprovado
identificador: FEAT-USER-007
modulo: usuarios
area: produto
atualizado_em: 2026-11-26
tags:
  - tipo/feature
  - status/aprovado
  - modulo/usuarios
  - area/produto
---

# FEAT-USER-007 — Histórico de usuários e perfis

## Objetivo

Permitir consultar as alterações feitas em um usuário e em um perfil: o que mudou, quem mudou, quando e por quê.

## Atores

- Colaborador com a permissão correspondente, conforme o perfil configurado (ADR-007). Não existem perfis padrão além do `admin`, e o RH é um perfil como os demais, por decisão do Tech Lead de 2026-10-06.
- Gestor, com acesso parcial, conforme a seção 14 do Mapa do Módulo (status: em revisão).
- Os perfis da versão anterior da [Matriz de permissões de Estrutura Organizacional](../../estrutura-organizacional/matriz-de-permissoes.md), como Suporte, deixaram de existir: quem consulta depende da permissão concedida ao perfil (TASK-DOC-051).

## Pré-condições

- O usuário ou o perfil existe.

## Fluxo principal

1. O colaborador abre o detalhe do usuário ou do perfil e acessa o histórico.
2. O sistema exibe as alterações em ordem cronológica, com ação, responsável, data e hora, antes e depois e motivo.

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| Colaborador sem permissão | O histórico não é exibido, e o colaborador é informado da falta de permissão |

## Regras relacionadas

| Regra | Aplicação nesta feature |
| --- | --- |
| `RN-ORG-146` a `RN-ORG-160` | Conteúdo e imutabilidade do histórico, conforme as [Regras de negócio de Estrutura Organizacional](../../estrutura-organizacional/regras-de-negocio.md) (status: em revisão) |
| ADR-008 | Alterações de cadastro na auditoria, com consulta protegida por permissão própria |

## Estados e validações

| Elemento | Comportamento |
| --- | --- |
| Usuário | Cadastro, edição, transferência, inativação, reativação e vínculo de perfil |
| Perfil | Criação, alteração das permissões e dos escopos e vínculo de usuários |

## Critérios de aceite

- [ ] O histórico do usuário mostra o cadastro, as edições, as transferências e a inativação, com responsável e data.
- [ ] O histórico do perfil mostra cada alteração de permissões, com o antes e o depois.
- [ ] Os itens aparecem em ordem cronológica e não podem ser alterados.
- [ ] Um colaborador sem permissão não consegue consultar o histórico.

## Referências

- [ADR-008 — Retenção e integridade da auditoria](../../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md)
- [Mapa do Módulo — Gestão de Cadastros, Acessos e Arquivos](../../../05-experiencia-do-usuario/sitemap/mapa-do-modulo-gestao-de-cadastros-acessos-e-arquivos.md), seções 6.2, 6.5, 14 e 16 (status: em revisão)

## Pendências

> **PENDENTE:** definir se o histórico exibido é uma consulta à trilha de auditoria do ADR-008 ou um registro próprio do módulo. É o conflito C7 do inventário da TASK-DOC-032. `RN-ORG-157` prevê retenção indefinida; o ADR-008 define 5 anos.

> **PENDENTE:** definir o que o acesso "parcial" do Gestor ao histórico inclui.
