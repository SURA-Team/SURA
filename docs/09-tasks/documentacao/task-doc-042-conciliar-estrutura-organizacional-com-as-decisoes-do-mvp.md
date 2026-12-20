---
tipo: task
status: aprovado
identificador: TASK-DOC-042
execucao: concluida
modulo: estrutura-organizacional
area: documentacao
atualizado_em: 2026-10-13
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-13
tags:
  - tipo/task
  - status/aprovado
  - area/documentacao
  - modulo/estrutura-organizacional
  - execucao/concluida
---

# TASK-DOC-042 — Conciliar as regras, o contrato e as Tasks de Estrutura Organizacional com as decisões do MVP

## Objetivo

Registrar no acervo as decisões de Estrutura Organizacional tomadas por Eduardo Kipper em 2026-10-09 e alinhar regras, contrato, Feature Specs, especificação de UX/UI e Tasks às decisões já tomadas na [TASK-DOC-038](task-doc-038-completar-contrato-de-estrutura-para-as-features.md) e no [ADR-018 — Exportação CSV direta e localizada](../../02-arquitetura/adrs/ADR-018-exportacao-csv-direta-localizada.md). O resultado esperado é que as Tasks de backend e de frontend do módulo não tenham pendência sobre campos obrigatórios, código interno, situação da propriedade, modelo do vínculo de cargos ou exclusão de cargo.

## Contexto

Categoria: documentação. Módulo: Estrutura Organizacional.

A revisão do PR #58 ([TASK-UX-011 — Especificar as telas de Estrutura Organizacional do MVP](../ux-ui/task-ux-011-especificar-telas-de-estrutura-organizacional.md)) mostrou que várias pendências da especificação de UX/UI e das Tasks do módulo já estavam decididas em outros documentos, ou dependiam de decisões curtas. Para não ampliar o escopo da TASK-UX-011, que não decide regras de negócio, essas decisões e os ajustes decorrentes ficam nesta Task. O PR #58 recebe merge antes, e a especificação é ajustada aqui.

### Decisões de Eduardo Kipper em 2026-10-09

| Tema | Decisão |
| --- | --- |
| Campos obrigatórios da propriedade | Tipo, nome, CNPJ, endereço (CEP, UF, cidade e logradouro) e responsável. Telefone, e-mail, observações e foto são opcionais |
| Campos obrigatórios do setor | Nome e tipo do setor. O cadastro do setor não pede cargos: os cargos do setor são escolhidos no menu Vínculos, tratado na TASK-DOC-043 |
| Código interno | Gerado pelo sistema para propriedade, setor e cargo, no formato prefixo e quatro dígitos: `PRO-0001`, `SET-0001` e `CAR-0001`. Sequencial por tipo, único, permanente e nunca reutilizado. Acima de 9999, a numeração continua sem alterar os códigos anteriores. O código não aparece em nenhuma tela |
| Situação da propriedade na criação | Escolhida por quem cadastra: Ativa, para propriedade em funcionamento, ou Em implantação, para propriedade que está sendo implantada e já tem funcionários. Inativa é a propriedade que deixou de fazer parte da rede |
| Situação "Temporariamente suspensa" | Removida do acervo. As regras que tratam dela passam a descontinuadas, sem reutilização dos identificadores |
| Controle otimista de concorrência | Mantido na edição e na inativação de propriedade e de setor, como no contrato vigente. A edição e a inativação de cargo não têm controle otimista |

### Decisões de Eduardo Kipper em 2026-10-13, durante a execução

| Tema | Decisão |
| --- | --- |
| Situação no cadastro de propriedade | Obrigatória. Um cadastro com a situação Inativa é recusado com HTTP 400 `VALIDATION_ERROR`, para qualquer permissão |
| Registro nas regras | Campos obrigatórios e situação na criação em regras novas, `RN-ORG-198` a `RN-ORG-200`. `RN-ORG-14` descontinuada, por depender da suspensão temporária |
| Vínculo de cargos nas regras | `RN-ORG-79` e `RN-ORG-91` descontinuadas e substituídas pela `RN-ORG-201`. A definição 4.3 e as `RN-ORG-74` a `RN-ORG-77`, `RN-ORG-80`, `RN-ORG-105` e `RN-ORG-107` ficam para a [TASK-DOC-043](task-doc-043-documentar-o-menu-de-vinculos.md) |
| Exclusão de cargo nas regras | `RN-ORG-96` reescrita para a exclusão só do cargo que nunca entrou em uso; `RN-ORG-97` descontinuada |
| Exportação | `RN-ORG-182`: CSV no MVP, no formato do ADR-018; os formatos dos demais relatórios ficam pendentes |
| Cadastro de setor no contrato | `jobTitleIds` deixa de ser obrigatório; a retirada do campo fica para a TASK-DOC-043 |
| Exclusão de cargo na tela | A tela não oferece exclusão no MVP; o cargo sai de uso pela inativação |
| Bloqueio de inativação de propriedade | A mensagem soma `linkedUsersCount` e `pendingInvitationsCount` |
| Ajustes no backend já entregue | A TASK-ORG-008 está no `dev` do `SURA-Team/SURA`; os ajustes de campos obrigatórios, situação e código ficam na nova [TASK-ORG-014](../backend/task-org-014-ajustar-cadastro-de-propriedades-as-decisoes-do-mvp.md). O bloqueio por convites pendentes fica fora da entrega, porque o contrato de Usuários não tem operação que conte os convites de uma propriedade |
| Repositório do backend | `SURA-Team/SURA`, com base `dev`, na TASK-ORG-008 e na TASK-ORG-009 |
| Aprovação dos documentos de UX/UI | Eduardo Kipper aprova as novas versões da especificação de UX/UI, do Conteúdo e Mensagens e da TASK-UX-014; Bianca Volpato revisa no pull request |

### Decisões anteriores ainda não refletidas em todo o acervo

| Tema | Fonte | Decisão |
| --- | --- | --- |
| Modelo do vínculo de cargos | TASK-DOC-038, decisão de 2026-10-06 | Catálogo de cargos e lista de cargos no setor, mantida por `GET` e `PUT /sectors/{id}/job-titles`. Diverge de `RN-ORG-79` e `RN-ORG-91` |
| Exclusão de cargo em uso | TASK-DOC-038, decisão de 2026-10-06 | Recusada com `JOB_TITLE_IN_USE`; para tirar o cargo de uso, inativa-se. Diverge de `RN-ORG-96` |
| Formato da exportação | ADR-018 | CSV, com a permissão de leitura de setores. Diverge de `RN-ORG-182`, que fala em Excel e PDF |
| Convites pendentes no bloqueio de inativação | `RN-ORG-16`, `RN-ORG-58`, `RN-ORG-63` e `RN-ORG-100`, revistas na TASK-DOC-041 | Convites pendentes bloqueiam a inativação. O contrato informa `pendingInvitationsCount` em setor e cargo, mas não na propriedade |

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-042-conciliar-estrutura-organizacional`
- **Branch base:** `main`, depois do merge do PR #58
- **Responsável:** Eduardo Kipper

## O que deve ser feito (escopo)

1. [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md) (em revisão, edição no lugar):
   - marcar `RN-ORG-06`, `RN-ORG-07` e `RN-ORG-09` como descontinuadas e retirar "Temporariamente suspensa" da `RN-ORG-03`, das transições da `RN-ORG-08` e das demais regras e listas que a citam;
   - registrar o formato do código interno na `RN-ORG-02`, na `RN-ORG-66` e na `RN-ORG-88`, e que ele não aparece nas telas;
   - registrar os campos obrigatórios e a escolha da situação na criação, e fechar os itens correspondentes da seção 23.2;
   - alinhar a `RN-ORG-79`, a `RN-ORG-91`, a `RN-ORG-96` e a `RN-ORG-182` às decisões da TASK-DOC-038 e ao ADR-018.
2. [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml):
   - declarar os campos obrigatórios no cadastro de propriedade e de setor;
   - acrescentar o código interno à propriedade e ao setor, como somente leitura, e ajustar os exemplos ao formato decidido;
   - restringir a situação aceita no cadastro de propriedade a Ativa e Em implantação;
   - acrescentar `pendingInvitationsCount` ao bloqueio `PROPERTY_HAS_LINKED_USERS`.
3. [Overview de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/README.md), [FEAT-ORG-001](../../03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md), [FEAT-ORG-003](../../03-modulos/estrutura-organizacional/features/feat-org-003-cadastro-e-manutencao-de-setores.md), [FEAT-ORG-004](../../03-modulos/estrutura-organizacional/features/feat-org-004-vinculo-de-cargos-ao-setor.md) e [FEAT-ORG-005](../../03-modulos/estrutura-organizacional/features/feat-org-005-catalogo-de-cargos.md): substituir as pendências resolvidas pelas decisões e retirar a situação "Temporariamente suspensa".
4. [Especificação de UX/UI — Estrutura Organizacional](../../05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md) e [Conteúdo e Mensagens — Estrutura Organizacional](../../05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-estrutura-organizacional.md):
   - retirar as pendências que o contrato vigente já resolveu, apontadas na revisão do PR #58;
   - aplicar os campos obrigatórios, a situação na criação, a ausência de controle otimista no cargo e a retirada da situação "Temporariamente suspensa";
   - aplicar as decisões da exclusão de cargo e da exportação. O vínculo de setores, de cargos e de perfis passa para o menu Vínculos e é tratado na TASK-DOC-043.
5. Tasks:
   - [TASK-ORG-004](../backend/task-org-004-catalogo-de-cargos-em-rota-propria.md): registrar o formato `CAR-0001`;
   - [TASK-ORG-008](../backend/task-org-008-implementar-cadastro-e-manutencao-de-propriedades.md): campos obrigatórios, código, situação na criação e retirada da suspensão;
   - [TASK-ORG-009](../backend/task-org-009-implementar-cadastro-e-manutencao-de-setores.md): campos obrigatórios e código;
   - [TASK-ORG-012](../frontend/task-org-012-telas-de-propriedades.md): campos obrigatórios e situação na criação;
   - [TASK-ORG-013](../frontend/task-org-013-telas-de-setores-e-cargos.md): campos obrigatórios do setor e troca do critério que exibe o código do cargo no catálogo;
   - [TASK-UX-014](../ux-ui/task-ux-014-definir-mensagens-de-estrutura-organizacional.md): pendência dos campos obrigatórios.

Os documentos com `status: aprovado` são alterados por rascunho e promoção, conforme o [Fluxo de alteração do acervo](../../00-governanca/fluxo-de-alteracao-do-acervo.md). A especificação de UX/UI e o Conteúdo e Mensagens têm como autora Bianca Volpato, que aprova as novas versões deles.

## O que não deve ser feito (fora do escopo)

- Definir quais perfis podem inativar uma propriedade. A permissão é atribuída a perfis, que serão criados perto da entrada em produção, durante a homologação. Até lá, a documentação mantém a permissão `structures.properties.update`, sem fixar perfil;
- alterar a [TASK-DOC-038](task-doc-038-completar-contrato-de-estrutura-para-as-features.md), que está concluída e é o registro histórico das decisões de 2026-10-06;
- desenhar no Figma os frames e os estados que faltam, listados na seção 11 da especificação de UX/UI, que ficam com Bianca Volpato;
- decidir as pendências provisórias de códigos de erro e de permissões registradas na TASK-DOC-038.

## Regras e referências

- [TASK-DOC-038 — Atualizar e completar o contrato de Estrutura Organizacional para as features do MVP](task-doc-038-completar-contrato-de-estrutura-para-as-features.md), seção Pendências;
- [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md), [ADR-018 — Exportação CSV direta e localizada](../../02-arquitetura/adrs/ADR-018-exportacao-csv-direta-localizada.md), [ADR-019 — Respostas e erros de autorização](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) e [ADR-020 — Catálogo de cargos em rota própria](../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md);
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão), seção 23.2;
- [TASK-DOC-041 — Atualizar o acervo para o cadastro de funcionários por convite](task-doc-041-atualizar-acervo-para-cadastro-por-convite.md), quanto aos convites pendentes.

## Dependências

- Merge do PR #58, que traz a especificação de UX/UI de Estrutura Organizacional;
- aprovação de Bianca Volpato para as novas versões da especificação de UX/UI e do Conteúdo e Mensagens.

Desbloqueia: a execução sem pendências de campos obrigatórios e código interno da [TASK-ORG-008](../backend/task-org-008-implementar-cadastro-e-manutencao-de-propriedades.md), da [TASK-ORG-009](../backend/task-org-009-implementar-cadastro-e-manutencao-de-setores.md), da [TASK-ORG-012](../frontend/task-org-012-telas-de-propriedades.md) e da [TASK-ORG-013](../frontend/task-org-013-telas-de-setores-e-cargos.md).

## Entregáveis

- Regras de negócio e contrato de Estrutura Organizacional atualizados;
- novas versões promovidas do Overview, das Feature Specs, da especificação de UX/UI, do Conteúdo e Mensagens e das Tasks listadas no escopo;
- um pull request.

## Critérios de aceite

- [x] Uma busca por "Temporariamente suspensa" em `docs/` só encontra as regras descontinuadas `RN-ORG-06`, `RN-ORG-07`, `RN-ORG-09` e `RN-ORG-14`, a tabela de rastreabilidade e os registros históricos da TASK-DOC-038, da TASK-UX-011 e desta Task.
- [x] A seção 23.2 das Regras de negócio não tem mais pendência de campos obrigatórios, situação inicial ou código interno de propriedade e de setor.
- [x] O contrato marca como obrigatórios, no cadastro de propriedade, tipo, nome, CNPJ, CEP, UF, cidade, logradouro e responsável, e, no cadastro de setor, nome e tipo.
- [x] O contrato devolve o código interno de propriedade, de setor e de cargo, como somente leitura, com exemplos no formato `PRO-0001`, `SET-0001` e `CAR-0001`.
- [x] O cadastro de propriedade no contrato aceita somente as situações Ativa e Em implantação.
- [x] `PROPERTY_HAS_LINKED_USERS` informa `pendingInvitationsCount`.
- [x] A `RN-ORG-79`, a `RN-ORG-91`, a `RN-ORG-96` e a `RN-ORG-182` não contradizem a TASK-DOC-038 nem o ADR-018.
- [x] A TASK-ORG-008, a TASK-ORG-009, a TASK-ORG-012, a TASK-ORG-013 e a TASK-UX-014 não têm pendência sobre campos obrigatórios ou código interno.
- [x] A TASK-ORG-013 não exige que o código do cargo apareça na tela.
- [x] A especificação de UX/UI de Estrutura Organizacional não registra como pendência as operações e os códigos que o contrato vigente já declara.
- [x] O contrato passa em `npx @redocly/cli lint`.

## Pendências

Não há pendências.
