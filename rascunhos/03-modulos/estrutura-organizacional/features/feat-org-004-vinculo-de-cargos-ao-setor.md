---
tipo: feature
status: rascunho
identificador: FEAT-ORG-004
modulo: estrutura-organizacional
area: produto
atualizado_em: 2026-10-13
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-13
tags:
  - tipo/feature
  - status/rascunho
  - modulo/estrutura-organizacional
  - area/produto
---

# FEAT-ORG-004 — Vínculo de cargos ao setor

## Objetivo

Permitir definir quais cargos pertencem a cada setor e consultar o detalhe de um cargo dentro do setor.

## Atores

- Recursos Humanos e Administrador, que vinculam cargos.
- Demais perfis, que consultam conforme a [Matriz de permissões de Estrutura Organizacional](../matriz-de-permissoes.md) (status: em revisão).

## Pré-condições

- O setor está ativo.

## Fluxo principal

1. O colaborador abre a lista de cargos do setor e escolhe, entre os cargos ativos do catálogo, os que constam dela. Um mesmo cargo pode constar da lista de vários setores.
2. O sistema substitui a lista de cargos do setor pela lista escolhida.
3. O colaborador abre um cargo vinculado e vê o setor e os ocupantes do cargo.

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| Setor inativo | Não é possível vincular cargos |
| Cargo inativo | O cargo não aparece para seleção |
| Cargo que já consta da lista de outro setor | O cargo pode constar também deste setor (`RN-ORG-201`) |
| Retirada de cargo com ocupantes ativos ou convites pendentes no setor | A retirada é bloqueada, e nada é alterado |
| Lista alterada por outra pessoa durante a edição | A alteração não é salva; o colaborador recarrega a lista e vê o que mudou |

## Regras relacionadas

As regras abaixo estão nas [Regras de negócio de Estrutura Organizacional](../regras-de-negocio.md) (status: em revisão).

| Regra | Aplicação nesta feature |
| --- | --- |
| `RN-ORG-74` e `RN-ORG-75` | Todo cargo exige um setor |
| `RN-ORG-201` | O cargo é do catálogo e pode constar da lista de cargos de vários setores; substitui `RN-ORG-79` e `RN-ORG-91`, descontinuadas |
| `RN-ORG-105` | O cargo só é criado em setor ativo |
| `RN-ORG-76` e `RN-ORG-80` | O usuário só ocupa cargo do setor em que está lotado |
| `RN-ORG-165` | Consulta dos ocupantes do cargo |

## Estados e validações

| Elemento | Comportamento |
| --- | --- |
| Cargos disponíveis | Apenas cargos ativos |
| Setor | Precisa estar ativo para receber cargos |

## Critérios de aceite

- [ ] Um cargo vinculado aparece no detalhe do setor.
- [ ] Um setor inativo não aceita novos cargos.
- [ ] Um cargo inativo não aparece para seleção.
- [ ] Um mesmo cargo pode constar da lista de cargos de mais de um setor.
- [ ] A retirada de um cargo com ocupantes ativos ou convites pendentes no setor é bloqueada, sem alterar a lista.
- [ ] O detalhe do cargo no setor mostra os ocupantes do cargo.

## Referências

- [Contrato OpenAPI de Estrutura Organizacional](../../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), operações `getSectorJobTitles` e `replaceSectorJobTitles`
- [Casos de uso de Estrutura Organizacional](../casos-de-uso.md), "Vincular Cargo ao Setor" e "Consultar Cargo" (status: em revisão)
- [ADR-020 — Catálogo de cargos em rota própria](../../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md)
- [FEAT-ORG-005 — Catálogo de cargos e colaboradores do cargo](feat-org-005-catalogo-de-cargos.md)

## Pendências

O modelo do vínculo foi decidido por Eduardo Kipper em 2026-10-06, na [TASK-DOC-038](../../../09-tasks/documentacao/task-doc-038-completar-contrato-de-estrutura-para-as-features.md): catálogo de cargos e lista de cargos no setor (`RN-ORG-201`).

> **PENDENTE:** as `RN-ORG-74`, `RN-ORG-75`, `RN-ORG-76`, `RN-ORG-80` e `RN-ORG-105` ainda tratam o cargo como pertencente a um setor, e os Fluxos principais do usuário de Estrutura Organizacional preveem "Alterar o setor vinculado" do cargo. O alinhamento ao catálogo e a passagem da lista de cargos para o menu Vínculos são feitos na [TASK-DOC-043](../../../09-tasks/documentacao/task-doc-043-documentar-o-menu-de-vinculos.md).

> **PENDENTE:** o contrato não tem operação de detalhe do cargo no setor.
