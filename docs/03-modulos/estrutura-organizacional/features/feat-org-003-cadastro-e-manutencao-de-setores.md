---
tipo: feature
status: aprovado
identificador: FEAT-ORG-003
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

# FEAT-ORG-003 — Cadastro e manutenção de setores e relatório do setor

## Objetivo

Permitir cadastrar, consultar, editar e listar os setores da Rede Andrade, e exportar o relatório de setores.

## Atores

- Recursos Humanos e Administrador, que cadastram e editam.
- Administrador, que inativa.
- Perfis com permissão de leitura de setores, que listam, consultam e exportam o relatório.

## Pré-condições

- O colaborador está autenticado e tem a permissão da ação.

## Fluxo principal

Cadastrar:

1. O colaborador informa o nome, o tipo do setor e os cargos.
2. O sistema confere se já existe setor com o mesmo nome.
3. O setor é criado ativo, ainda sem presença em propriedades.

Listar, consultar e editar:

1. O colaborador abre a lista de setores, que mostra primeiro os ativos.
2. O colaborador abre o detalhe, que mostra em quais propriedades o setor está ativo.
3. O colaborador altera os dados do setor, e a alteração fica registrada no histórico, inclusive a troca de nome.

Relatório:

1. O colaborador aplica os filtros da lista e escolhe exportar.
2. O sistema gera o relatório em CSV com os mesmos filtros, sem paginação, conforme o [ADR-018](../../../02-arquitetura/adrs/ADR-018-exportacao-csv-direta-localizada.md).
3. A exportação fica registrada na auditoria.

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| Nome já usado por outro setor, sem diferenciar maiúsculas e acentos | O cadastro é recusado, e o colaborador é informado da duplicidade |
| Inativação com vínculos ativos ou com usuários, pré-cadastros e responsabilidades pendentes | A inativação é bloqueada |
| Colaborador sem permissão de leitura de setores | O relatório não é gerado |

## Regras relacionadas

As regras abaixo estão nas [Regras de negócio de Estrutura Organizacional](../regras-de-negocio.md) (status: em revisão; numeração provisória).

| Regra | Aplicação nesta feature |
| --- | --- |
| `RB-GCA-090` a `RB-GCA-090-D` | Condições e efeitos da inativação do setor |
| `RB-GCA-091` e `RB-GCA-091-A` | Código interno único e permanente; nome único |
| `RB-GCA-091-B` e `RB-GCA-091-C` | Troca de nome permitida, com histórico |
| `RB-GCA-091-D` a `RB-GCA-091-G` | Reativação sem restaurar vínculos; sem exclusão em produção |
| `RB-GCA-094-F` | Inativar o setor inativa seus cargos |
| `RB-GCA-113-E` e `RB-GCA-113-I` | Detalhe mostra as propriedades em que o setor está ativo; listagem prioriza ativos |

## Estados e validações

| Elemento | Comportamento |
| --- | --- |
| Tipo do setor | Operacional, administrativo ou apoio, conforme o contrato |
| Situação | Ativo ou inativo; nasce ativo |
| Relatório | CSV com separador ponto e vírgula, codificação UTF-8 com BOM, datas `dd/MM/aaaa` e colunas Setor, Tipo, Presença, Propriedades, Colaboradores e Status, conforme o ADR-018 |

## Critérios de aceite

- [ ] Um setor com nome inédito é cadastrado ativo, com presença vazia.
- [ ] Um setor com nome já existente, mesmo com outra combinação de maiúsculas ou acentos, é recusado.
- [ ] A troca de nome de um setor fica registrada no histórico, com o nome anterior e o novo.
- [ ] O detalhe mostra as propriedades em que o setor está ativo.
- [ ] O relatório exportado abre no Excel em português do Brasil com as colunas do ADR-018.
- [ ] O relatório respeita os filtros aplicados na lista.
- [ ] Cada exportação fica registrada na auditoria, com usuário, instante, filtros e quantidade de linhas.

## Referências

- [Contrato OpenAPI de Estrutura Organizacional](../../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), operações `listSectors`, `createSector` e `exportSectorsReport`
- [Casos de uso de Estrutura Organizacional](../casos-de-uso.md), seção 5 (status: em revisão)
- [ADR-018 — Exportação CSV direta e localizada](../../../02-arquitetura/adrs/ADR-018-exportacao-csv-direta-localizada.md)
- [TASK-ORG-003 — Exportação CSV localizada com auditoria](../../../09-tasks/backend/task-org-003-exportacao-csv-localizada.md)

## Pendências

> **PENDENTE:** o contrato não define detalhe, edição nem inativação de setor. A pendência está registrada no próprio contrato.

> **PENDENTE:** definir os campos obrigatórios do setor e a regra de geração do código interno, conforme a seção 23.2 das Regras de negócio de Estrutura Organizacional.

> **PENDENTE:** conciliar a exportação. `RB-GCA-114-J` fala em "Excel e PDF" e a Matriz de permissões pede controle de exportação separado da visualização; o ADR-018 decide CSV com a permissão de leitura de setores.
