---
tipo: feature
status: aprovado
identificador: FEAT-ORG-004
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

# FEAT-ORG-004 — Vínculo de cargos ao setor

## Objetivo

Permitir definir quais cargos pertencem a cada setor e consultar o detalhe de um cargo dentro do setor.

## Atores

- Recursos Humanos e Administrador, que vinculam cargos.
- Demais perfis, que consultam conforme a [Matriz de permissões de Estrutura Organizacional](../matriz-de-permissoes.md) (status: em revisão).

## Pré-condições

- O setor está ativo.

## Fluxo principal

1. O colaborador abre o setor e escolhe os cargos que pertencem a ele.
2. O sistema registra o vínculo.
3. O colaborador abre um cargo vinculado e vê o setor e os ocupantes do cargo.

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| Setor inativo | Não é possível vincular cargos |
| Cargo inativo | O cargo não aparece para seleção |
| Cargo já pertence a outro setor | Ver pendência |

## Regras relacionadas

As regras abaixo estão nas [Regras de negócio de Estrutura Organizacional](../regras-de-negocio.md) (status: em revisão; numeração provisória).

| Regra | Aplicação nesta feature |
| --- | --- |
| `RB-GCA-092` e `RB-GCA-092-A` | Todo cargo exige um setor |
| `RB-GCA-092-E` | O cargo pertence a um único setor |
| `RB-GCA-094-C` | O cargo não muda diretamente de setor |
| `RB-GCA-096` | O cargo só é criado em setor ativo |
| `RB-GCA-092-B` e `RB-GCA-092-F` | O usuário só ocupa cargo do setor em que está lotado |
| `RB-GCA-113-D` | Consulta dos ocupantes do cargo |

## Estados e validações

| Elemento | Comportamento |
| --- | --- |
| Cargos disponíveis | Apenas cargos ativos |
| Setor | Precisa estar ativo para receber cargos |

## Critérios de aceite

- [ ] Um cargo vinculado aparece no detalhe do setor.
- [ ] Um setor inativo não aceita novos cargos.
- [ ] Um cargo inativo não aparece para seleção.
- [ ] O detalhe do cargo no setor mostra os ocupantes do cargo.

## Referências

- [Contrato OpenAPI de Estrutura Organizacional](../../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), operação `createSector`, campo `jobTitleIds`
- [Casos de uso de Estrutura Organizacional](../casos-de-uso.md), "Vincular Cargo ao Setor" e "Consultar Cargo" (status: em revisão)
- [ADR-020 — Catálogo de cargos em rota própria](../../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md)
- [FEAT-ORG-005 — Catálogo de cargos e colaboradores do cargo](feat-org-005-catalogo-de-cargos.md)

## Pendências

> **PENDENTE:** conciliar o modelo do vínculo. As regras dizem que o cargo pertence a um único setor e não muda de setor (`RB-GCA-092-E` e `RB-GCA-094-C`); o contrato vincula cargos pelo cadastro do setor (`jobTitleIds`) e filtra o catálogo por tipo de setor; e os Fluxos principais do usuário de Estrutura Organizacional preveem "Alterar o setor vinculado" do cargo.

> **PENDENTE:** o contrato não tem operação de vínculo de cargo a um setor já existente nem de detalhe do cargo no setor.
