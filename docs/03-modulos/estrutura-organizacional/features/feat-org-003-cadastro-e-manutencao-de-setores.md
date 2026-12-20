---
tipo: feature
status: aprovado
identificador: FEAT-ORG-003
modulo: estrutura-organizacional
area: produto
atualizado_em: 2026-11-17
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
| Inativação de setor vinculado a algum tipo de propriedade | A inativação é bloqueada, e o colaborador vê os tipos de propriedade em que o setor está. **Ver colaboradores** abre a tela de usuários filtrada pelo setor |
| Inativação com convites pendentes ainda associados ao setor | A inativação não é bloqueada: os convites são cancelados, e quem enviou cada convite é notificado no aplicativo, com o motivo |
| Inativação de setor com cargos na lista de cargos do setor | Não é bloqueada: os cargos são retirados da lista do setor e continuam ativos e nas listas dos demais setores |
| Serviço de Usuários indisponível na inativação | A inativação é recusada, e nada é alterado |
| Colaborador sem permissão de leitura de setores | O relatório não é gerado |

## Regras relacionadas

As regras abaixo estão nas [Regras de negócio de Estrutura Organizacional](../regras-de-negocio.md) (status: em revisão).

| Regra | Aplicação nesta feature |
| --- | --- |
| `RN-ORG-61` a `RN-ORG-65` | Condições e efeitos da inativação do setor |
| `RN-ORG-66` e `RN-ORG-67` | Código interno único e permanente, no formato `SET-0001`, gerado pelo sistema e não exibido nas telas; nome único |
| `RN-ORG-200` | Nome e tipo obrigatórios; o cadastro não pede cargos |
| `RN-ORG-182` | Exportação em CSV no MVP, no formato do ADR-018 |
| `RN-ORG-68` e `RN-ORG-69` | Troca de nome permitida, com histórico |
| `RN-ORG-70` a `RN-ORG-73` | Reativação sem restaurar vínculos; sem exclusão em produção |
| `RN-ORG-94` (descontinuada) | A inativação do setor não inativa cargos; a retirada dos cargos da lista do setor segue a decisão de 2026-11-10, abaixo |
| `RN-ORG-137` | Transferências pendentes não impedem a inativação |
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
- [ ] A inativação de setor vinculado a algum tipo de propriedade é bloqueada, e o colaborador vê os tipos de propriedade em que ele está.
- [ ] A inativação de setor sem vínculo com tipo de propriedade é concluída, mesmo com cargos ativos na lista de cargos do setor.
- [ ] Depois da inativação, a lista de cargos do setor fica vazia, e cada cargo que estava nela continua ativo e nas listas dos demais setores.
- [ ] No bloqueio da inativação, **Ver colaboradores** abre a tela de usuários filtrada pelo setor.
- [ ] Com o Serviço de Usuários indisponível, a inativação é recusada, e o setor continua ativo.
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

A inativação do setor só é bloqueada pelo vínculo com algum tipo de propriedade. Usuários, convites e responsabilidades não são impedimentos separados, os cargos ativos da lista do setor não impedem, e as responsabilidades do setor não impedem a inativação, por decisão de Eduardo Kipper de 2026-11-09, na revisão do PR #240. Os convites pendentes ainda associados ao setor são cancelados, e quem enviou cada convite é notificado no aplicativo, com o motivo. Com o Serviço de Usuários indisponível, a inativação é recusada. Fonte: decisões de Eduardo Kipper de 2026-10-31, registradas na [TASK-DOC-066](../../../09-tasks/documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md). Opções não escolhidas: os impedimentos das `RN-ORG-61` a `RN-ORG-64`; esses impedimentos e os cargos ativos da lista do setor; manter as responsabilidades como impedimento, com a fonte da contagem pendente; concluir a inativação sem consultar o Serviço de Usuários.

**Ver colaboradores**, no bloqueio, abre a tela de usuários com o filtro do setor, por decisão de Eduardo Kipper e Bianca Volpato de 2026-11-03, registrada na [TASK-DOC-066](../../../09-tasks/documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md). Opções não escolhidas: Vínculos → Propriedades, o detalhe do setor e o bloqueio sem ação.

Os cargos da lista do setor não impedem a inativação: ao inativar o setor, eles são retirados automaticamente da lista desse setor, e cada cargo continua ativo e nas listas dos demais setores, por decisão de Eduardo Kipper de 2026-11-10, na revisão do PR #240, registrada na [TASK-DOC-066](../../../09-tasks/documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md).

A confirmação da inativação informa quantos cargos saem da lista do setor, e o bloqueio não informa, conforme a sessão de clarificação de 2026-11-27 da [SPEC-006 — Setores](../../../../specs/006-setores/spec.md).

O bloqueio detalha só os tipos de propriedade em que o setor está, por decisão de Eduardo Kipper de 2026-11-10, que substitui o detalhe por tipo e por propriedade decidido por ele em 2026-10-31. A forma de mostrar o bloqueio na tela e a ação dele ficam com a [TASK-UX-022](../../../09-tasks/ux-ui/task-ux-022-especificar-o-aviso-de-convites-cancelados-e-o-detalhe-dos-bloqueios.md).

A notificação do cancelamento dos convites vai, no aplicativo, para quem enviou cada convite, por decisão de Eduardo Kipper de 2026-11-05, registrada na [TASK-DOC-066](../../../09-tasks/documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md). Opções não escolhidas: por e-mail, ou por e-mail e no aplicativo.

> **PENDENTE:** o mecanismo de notificações no aplicativo, o texto da notificação e o serviço que a envia ainda não estão documentados.

> **PENDENTE (conflito):** as `RN-ORG-62` a `RN-ORG-64` (em revisão) ainda tratam usuários, convites e responsabilidades como impedimentos da inativação. A conciliação fica para a TASK-DOC-052. As responsabilidades do setor continuam existindo, conforme a decisão de Eduardo Kipper de 2026-10-28 (TASK-DOC-083), confirmada por ele em 2026-11-09, e não impedem a inativação.

Por decisão de Eduardo Kipper de 2026-11-09, registrada na decisão DOC-067 do Suricato, na [TASK-DOC-067](../../../09-tasks/documentacao/task-doc-067-setores-filtro-por-propriedade-cargos-e-relatorio.md), diante dos frames revisados que voltavam a pedir cargos e uma tela de relatório:

- o cadastro e a edição do setor continuam sem cargos, e os cargos do setor são escolhidos só no menu Vínculos, como decidido em 2026-10-09 ([FEAT-ORG-008](feat-org-008-vinculos.md));
- o relatório continua um arquivo CSV gerado na hora e baixado direto, conforme o ADR-018, sem tela própria, sem geração em segundo plano e sem data de atualização;
- a lista de setores não tem filtro por propriedade: o filtro é por tipo de propriedade (Hotel ou Sede).

> **PENDENTE:** a Matriz de permissões (status: em revisão) pede controle de exportação separado da visualização; o ADR-018 usa a permissão de leitura de setores.
