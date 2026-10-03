---
tipo: feature
status: aprovado
identificador: FEAT-ORG-006
modulo: estrutura-organizacional
area: produto
atualizado_em: 2026-10-02
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-03
tags:
  - tipo/feature
  - status/aprovado
  - modulo/estrutura-organizacional
  - area/produto
---

# FEAT-ORG-006 — Histórico de propriedades, setores e cargos

## Objetivo

Permitir consultar as alterações feitas em uma propriedade, em um setor ou em um cargo: o que mudou, quem mudou, quando e por quê.

## Atores

- Recursos Humanos e Administrador, que consultam todo o histórico.
- Suporte, Gestor e Direção, que consultam conforme o escopo da [Matriz de permissões de Estrutura Organizacional](../matriz-de-permissoes.md) (status: em revisão).

## Pré-condições

- O registro existe.

## Fluxo principal

1. O colaborador abre o detalhe da propriedade, do setor ou do cargo e acessa o histórico.
2. O sistema exibe as alterações em ordem cronológica, cada uma com ação, responsável, data e hora, valores anteriores e novos e motivo, quando houver.
3. O colaborador pode filtrar o histórico.

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| Colaborador sem permissão | O histórico não é exibido, e o colaborador é informado da falta de permissão |
| Tentativa de alteração bloqueada | Não aparece no histórico funcional; fica em registro técnico separado |

## Regras relacionadas

As regras abaixo estão nas [Regras de negócio de Estrutura Organizacional](../regras-de-negocio.md) (status: em revisão; numeração provisória).

| Regra | Aplicação nesta feature |
| --- | --- |
| `RB-GCA-112` a `RB-GCA-112-N` | Conteúdo, imutabilidade e retenção do histórico; consulta não gera histórico; tentativas bloqueadas ficam fora |
| `RB-GCA-113-A` | O histórico fica em área separada da situação atual |
| `RB-GCA-091-C`, `RB-GCA-094-B`, `RB-GCA-085-G` e `RB-GCA-085-J` | Trocas de nome e encerramentos de vínculo e de responsabilidade entram no histórico |

## Estados e validações

| Elemento | Comportamento |
| --- | --- |
| Item do histórico | Ação, responsável, data e hora, antes e depois e motivo |
| Imutabilidade | Itens do histórico não podem ser alterados nem apagados |

## Critérios de aceite

- [ ] O histórico de uma propriedade mostra o cadastro e cada edição, com responsável, data e hora.
- [ ] Uma edição aparece no histórico com o valor anterior e o novo.
- [ ] O histórico de um setor e o de um cargo mostram a troca de nome.
- [ ] Consultar o histórico não cria novo item no histórico.
- [ ] Um colaborador sem permissão não consegue consultar o histórico.

## Referências

- [Contrato OpenAPI de Estrutura Organizacional](../../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), campo `history` da propriedade
- [Casos de uso de Estrutura Organizacional](../casos-de-uso.md), "Consultar Histórico da Propriedade", "Consultar Histórico do Setor", "Consultar Histórico do Cargo" e "Auditar Alterações de Vínculo" (status: em revisão)
- [Fluxos principais do usuário de Estrutura Organizacional](../../../05-experiencia-do-usuario/userflows/fluxos-principais-do-usuario-estrutura-organizacional.md), seção 8
- [ADR-008 — Retenção e integridade da auditoria](../../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md)

## Pendências

> **PENDENTE:** definir se o histórico exibido é uma consulta à trilha de auditoria do ADR-008 ou um registro próprio do módulo. É o conflito C7 do inventário da TASK-DOC-032. `RB-GCA-112-K` prevê retenção indefinida; o ADR-008 define 5 anos para alterações de cadastro.

> **PENDENTE:** o contrato tem só o histórico da propriedade, com data e descrição, sem responsável, antes e depois ou motivo, e não tem histórico de setor nem de cargo.

> **PENDENTE:** conciliar os atores. A Matriz de permissões dá acesso a Recursos Humanos e Administrador; os Casos de uso citam apenas Direção, Gestor e Suporte.

> **PENDENTE:** definir os filtros do histórico.
