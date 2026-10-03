---
tipo: feature
status: aprovado
identificador: FEAT-ORG-005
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

# FEAT-ORG-005 — Catálogo de cargos e colaboradores do cargo

## Objetivo

Permitir listar, cadastrar, consultar, editar e inativar os cargos da Rede Andrade, e ver os colaboradores que ocupam cada cargo.

## Atores

- Recursos Humanos e Administrador, que cadastram e editam.
- Administrador, que inativa.
- Perfis com permissão de leitura de cargos, que listam e consultam.
- Serviço de Usuários, que informa os ocupantes, conforme o [ADR-016](../../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md).

## Pré-condições

- O colaborador está autenticado e tem a permissão da ação.

## Fluxo principal

1. O colaborador abre o catálogo de cargos, paginado e ordenado por nome, conforme o [ADR-020](../../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md).
2. Para cadastrar, o colaborador informa o nome, o setor e, se quiser, a descrição; o código é gerado pelo sistema.
3. Para editar, o colaborador altera o nome ou a descrição, e a troca de nome fica registrada no histórico.
4. Para inativar, o colaborador confirma, e o sistema verifica se o cargo não tem ocupantes ativos nem pré-cadastros em andamento.
5. No detalhe do cargo, o colaborador vê os colaboradores que o ocupam.

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| Nome já usado por outro cargo | O cadastro é recusado, e o colaborador é informado da duplicidade |
| Inativação com ocupantes ativos | A inativação é bloqueada |
| Inativação com pré-cadastros em andamento | A inativação é bloqueada, com alerta |
| Cargo inativo | Não aparece para seleção em novos vínculos e continua no histórico |
| Serviço de Usuários indisponível | Os ocupantes não são exibidos, e o restante do detalhe aparece normalmente |

## Regras relacionadas

As regras abaixo estão nas [Regras de negócio de Estrutura Organizacional](../regras-de-negocio.md) (status: em revisão; numeração provisória).

| Regra | Aplicação nesta feature |
| --- | --- |
| `RB-GCA-092-D` e `RB-GCA-092-G` | Nome único em todo o SURA |
| `RB-GCA-093` a `RB-GCA-093-E` | Situação ativo ou inativo; ocupantes ativos bloqueiam a inativação; reativação não restaura ocupantes |
| `RB-GCA-094` a `RB-GCA-094-B` | Código único e permanente; troca de nome com histórico |
| `RB-GCA-095` a `RB-GCA-095-F` | Sem exclusão em produção; efeitos do cargo inativo; pré-cadastros bloqueiam a inativação |
| `RB-GCA-096-A` a `RB-GCA-096-E` | Nasce ativo; campos obrigatórios; código automático e nunca reutilizado |
| `RB-GCA-113-D` | Consulta dos ocupantes |

## Estados e validações

| Elemento | Comportamento |
| --- | --- |
| Código | Gerado pelo sistema, único e nunca reutilizado |
| Obrigatórios | Código, nome e setor; descrição opcional |
| Busca | Por trecho do nome, sem diferenciar maiúsculas, conforme o ADR-020 |
| Termo | O cargo usa `jobTitle`; o termo `role` é reservado ao perfil de autorização, conforme o ADR-020 |

## Critérios de aceite

- [ ] O catálogo é paginado e ordenado por nome.
- [ ] Um cargo com nome inédito é cadastrado ativo, com código gerado pelo sistema.
- [ ] Um cargo com nome já existente é recusado.
- [ ] A troca de nome de um cargo fica registrada no histórico.
- [ ] A inativação de cargo com ocupantes ativos é bloqueada.
- [ ] Um cargo inativo não aparece para seleção em novos vínculos.
- [ ] O detalhe do cargo mostra os colaboradores que o ocupam.

## Referências

- [Contrato OpenAPI de Estrutura Organizacional](../../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), operação `listJobTitles`
- [Casos de uso de Estrutura Organizacional](../casos-de-uso.md), seção 6 (status: em revisão)
- [ADR-020 — Catálogo de cargos em rota própria](../../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md)
- [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md)
- [TASK-ORG-004 — Catálogo de cargos em rota própria com ciclo completo](../../../09-tasks/backend/task-org-004-catalogo-de-cargos-em-rota-propria.md)

## Pendências

> **PENDENTE:** o contrato está defasado em relação ao ADR-020: tem só a listagem, sem cadastro, edição, ativação, inativação, permissão, paginação e busca, e o esquema do cargo tem apenas identificador e nome.

> **PENDENTE:** conciliar a exclusão de cargo. O ADR-020 e a TASK-ORG-004 preveem excluir; `RB-GCA-095` proíbe exclusão em produção.

> **PENDENTE:** o Serviço de Usuários não tem operação para listar os ocupantes de um cargo. A TASK-USER-003 consulta vínculos por propriedade.
