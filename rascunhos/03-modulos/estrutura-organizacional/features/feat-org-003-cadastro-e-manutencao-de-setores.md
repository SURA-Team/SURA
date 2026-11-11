---
tipo: feature
status: rascunho
identificador: FEAT-ORG-003
modulo: estrutura-organizacional
area: produto
atualizado_em: 2026-11-09
aprovado_por: Eduardo Kipper
aprovado_em: 2026-11-11
tags:
  - tipo/feature
  - status/rascunho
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

1. O colaborador informa o nome e o tipo do setor, que são obrigatórios. O cadastro não pede cargos: os cargos do setor são escolhidos em Vínculos → Setores, conforme a [FEAT-ORG-008 — Vínculos](feat-org-008-vinculos.md), e o setor nasce sem cargos.
2. O sistema confere se já existe setor com o mesmo nome.
3. O setor é criado ativo, com o código interno gerado pelo sistema e ainda sem presença em propriedades. O código não aparece nas telas.

Listar, consultar e editar:

1. O colaborador abre a lista de setores, que mostra primeiro os ativos.
2. O colaborador abre o detalhe, que mostra em quais propriedades o setor está ativo.
3. O colaborador altera os dados do setor, e a alteração fica registrada no histórico, inclusive a troca de nome. A edição não altera os cargos do setor nem os tipos de propriedade em que ele está, mantidos em Vínculos.

Relatório:

1. O colaborador aplica os filtros da lista e escolhe exportar.
2. O sistema gera o relatório em CSV com os mesmos filtros, sem paginação, conforme o [ADR-018](../../../02-arquitetura/adrs/ADR-018-exportacao-csv-direta-localizada.md).
3. A exportação fica registrada na auditoria.

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| Nome já usado por outro setor, sem diferenciar maiúsculas e acentos | O cadastro é recusado, e o colaborador é informado da duplicidade |
| Nome ou tipo ausente | O cadastro é recusado, e o colaborador é informado do campo |
| Inativação com vínculos ativos ou com usuários, convites pendentes e responsabilidades pendentes | A inativação é bloqueada |
| Colaborador sem permissão de leitura de setores | O relatório não é gerado |

## Regras relacionadas

As regras abaixo estão nas [Regras de negócio de Estrutura Organizacional](../regras-de-negocio.md) (status: em revisão).

| Regra | Aplicação nesta feature |
| --- | --- |
| ` | Condições e efeitos da inativação do setor |
| `RN-ORG-66` e `RN-ORG-67` | Código interno único e permanente, no formato `SET-0001`, gerado pelo sistema e não exibido nas telas; nome único |
| `RN-ORG-200` | Nome e tipo obrigatórios; o cadastro não pede cargos |
| `RN-ORG-182` | Exportação em CSV no MVP, no formato do ADR-018 |
| `RN-ORG-68` e `RN-ORG-69` | Troca de nome permitida, com histórico |
| ` | Reativação sem restaurar vínculos; sem exclusão em produção |
| `RN-ORG-94` (descontinuada) | A inativação do setor não inativa cargos nem altera a lista de cargos do setor |
| `RN-ORG-166` e `RN-ORG-170` | Detalhe mostra as propriedades em que o setor está ativo; listagem prioriza ativos |

## Estados e validações

| Elemento | Comportamento |
| --- | --- |
| Obrigatórios | Nome e tipo do setor |
| Código interno | Gerado pelo sistema no formato `SET-0001`, único, permanente e nunca reutilizado; não é informado no cadastro nem exibido nas telas |
| Tipo do setor | Operacional, administrativo ou apoio, conforme o contrato |
| Edição e inativação concorrentes | Recusadas quando o setor mudou depois de carregado, conforme o [ADR-017](../../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md) |
| Situação | Ativo ou inativo; nasce ativo |
| Relatório | CSV com separador ponto e vírgula, codificação UTF-8 com BOM, datas `dd/MM/aaaa` e colunas Setor, Tipo, Presença, Propriedades, Colaboradores e Status, conforme o ADR-018 |

## Critérios de aceite

- [ ] Um setor com nome inédito é cadastrado ativo, com presença vazia.
- [ ] Um setor com nome já existente, mesmo com outra combinação de maiúsculas ou acentos, é recusado.
- [ ] Um cadastro sem nome ou sem tipo é recusado.
- [ ] O cadastro e a edição do setor não pedem nem alteram cargos, e o contrato não aceita `jobTitleIds` no `createSector`.
- [ ] O setor cadastrado recebe um código interno no formato `SET-0001`, que não aparece nas telas.
- [ ] A troca de nome de um setor fica registrada no histórico, com o nome anterior e o novo.
- [ ] O detalhe mostra as propriedades em que o setor está ativo.
- [ ] O relatório exportado abre no Excel em português do Brasil com as colunas do ADR-018.
- [ ] O relatório respeita os filtros aplicados na lista.
- [ ] Cada exportação fica registrada na auditoria, com usuário, instante, filtros e quantidade de linhas.

## Referências

- [Contrato OpenAPI de Estrutura Organizacional](../../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), operações `listSectors`, `createSector`, `getSector`, `updateSector`, `inactivateSector` e `exportSectorsReport`
- [Casos de uso de Estrutura Organizacional](../casos-de-uso.md), seção 5 (status: em revisão)
- [FEAT-ORG-008 — Vínculos](feat-org-008-vinculos.md)
- [ADR-018 — Exportação CSV direta e localizada](../../../02-arquitetura/adrs/ADR-018-exportacao-csv-direta-localizada.md)
- [TASK-ORG-003 — Exportação CSV localizada com auditoria](../../../09-tasks/backend/task-org-003-exportacao-csv-localizada.md)

## Pendências

O detalhe, a edição e a inativação de setor estão no contrato desde a [TASK-DOC-038](../../../09-tasks/documentacao/task-doc-038-completar-contrato-de-estrutura-para-as-features.md). Os campos obrigatórios, o código interno e o formato da exportação foram decididos por Eduardo Kipper em 2026-10-09 e 2026-10-13 e estão registrados na [TASK-DOC-042](../../../09-tasks/documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md).

Por decisão de Eduardo Kipper de 2026-11-09, registrada na [TASK-DOC-067](../../../09-tasks/documentacao/task-doc-067-setores-filtro-por-propriedade-cargos-e-relatorio.md), diante dos frames revisados que voltavam a pedir cargos e uma tela de relatório:

- o cadastro e a edição do setor continuam sem cargos, e os cargos do setor são escolhidos só no menu Vínculos, como decidido em 2026-10-09 ([FEAT-ORG-008](feat-org-008-vinculos.md));
- o relatório continua um arquivo CSV gerado na hora e baixado direto, conforme o ADR-018, sem tela própria, sem geração em segundo plano e sem data de atualização;
- a lista de setores não tem filtro por propriedade: o filtro é por tipo de propriedade (Hotel ou Sede).

> **PENDENTE:** a Matriz de permissões (status: em revisão) pede controle de exportação separado da visualização; o ADR-018 usa a permissão de leitura de setores.
