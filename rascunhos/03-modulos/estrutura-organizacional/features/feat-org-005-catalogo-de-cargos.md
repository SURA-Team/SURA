---
tipo: feature
status: rascunho
identificador: FEAT-ORG-005
modulo: estrutura-organizacional
area: produto
atualizado_em: 2026-11-09
aprovado_por: Eduardo Kipper
aprovado_em: 2026-11-09
tags:
  - tipo/feature
  - status/rascunho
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
2. Para cadastrar, o colaborador informa o nome, escolhe ao menos um perfil e, se quiser, informa a descrição; o código é gerado pelo sistema. O cargo não tem setor: os setores o escolhem no catálogo, em Vínculos → Setores. O cadastro grava em duas etapas, conforme o [ADR-030](../../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md): cria o cargo e, em seguida, grava os perfis dele no Serviço de Usuários.
3. Para editar, o colaborador altera o nome ou a descrição, e a troca de nome fica registrada no histórico. Os perfis do cargo e o cargo superior na árvore de cargos são editados em Vínculos → Cargos, conforme a [FEAT-ORG-008 — Vínculos](feat-org-008-vinculos.md).
4. Para inativar, o colaborador confirma, e o sistema verifica se o cargo não tem ocupantes ativos. Os cargos inferiores ativos não impedem a inativação: cada cargo diretamente abaixo do cargo inativado passa a ter como cargo superior o cargo superior dele (ADR-030, nova versão em rascunho). Os convites pendentes para o cargo não impedem a inativação: são cancelados automaticamente, e quem enviou cada convite é notificado no aplicativo, com o motivo. Transferências pendentes não impedem a inativação (`RN-ORG-137`).
5. Para excluir, o cargo precisa nunca ter entrado em uso: não constar da lista de cargos de nenhum setor e não ter ocupantes. O cargo em uso é inativado, e não excluído. Os cargos inferiores ativos não impedem a exclusão e herdam o cargo superior do cargo excluído, como na inativação.
6. No detalhe do cargo, o colaborador vê os colaboradores que o ocupam.

A edição e a inativação de cargo não têm controle otimista de concorrência, por decisão de Eduardo Kipper de 2026-10-09, registrada na [TASK-DOC-042](../../../09-tasks/documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md).

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| Nome já usado por outro cargo | O cadastro é recusado, e o colaborador é informado da duplicidade |
| Cadastro sem nenhum perfil | Não é possível concluir o cadastro |
| Falha ao gravar os perfis, depois de criado o cargo | O cargo fica sem perfil; a tela avisa e oferece concluir em Vínculos → Cargos. Enquanto não tiver perfil, o cargo não recebe convite (ADR-030) |
| Inativação ou exclusão de cargo com cargos inferiores ativos na árvore de cargos | Não é bloqueada: cada cargo diretamente abaixo passa a ter como cargo superior o cargo superior do cargo inativado ou excluído. Exemplo: Gerente Financeiro > Analista Financeiro > Auxiliar Financeiro, com o Analista Financeiro inativado, vira Gerente Financeiro > Auxiliar Financeiro |
| Inativação com ocupantes ativos | A inativação é bloqueada. **Ver colaboradores** abre a tela de usuários filtrada pelo cargo |
| Inativação com convites pendentes | A inativação não é bloqueada: os convites são cancelados, e quem enviou cada convite é notificado no aplicativo, com o motivo |
| Cargo inativo | Não aparece para seleção em novos vínculos e continua no histórico |
| Exclusão de cargo que consta da lista de algum setor ou tem ocupantes | A exclusão é recusada; para tirar o cargo de uso, inativa-se |
| Serviço de Usuários indisponível | Os ocupantes não são exibidos, e o restante do detalhe aparece normalmente |

## Regras relacionadas

As regras abaixo estão nas [Regras de negócio de Estrutura Organizacional](../regras-de-negocio.md) (status: em revisão).

| Regra | Aplicação nesta feature |
| --- | --- |
| `RN-ORG-78` e `RN-ORG-81` | Nome único em todo o SURA |
| ` | Situação ativo ou inativo; ocupantes ativos bloqueiam a inativação; reativação não restaura ocupantes |
| `RN-ORG-88`, `RN-ORG-89` e `RN-ORG-90` | Código único e permanente, no formato `CAR-0001`, não exibido nas telas; troca de nome com histórico |
| `RN-ORG-96`, `RN-ORG-98`, `RN-ORG-99` e `RN-ORG-100` | Exclusão só do cargo que nunca entrou em uso; efeitos do cargo inativo; a `RN-ORG-100` ainda trata convites pendentes como impedimento, em conflito com a decisão de 2026-10-31 (ver Pendências) |
| ` | Nasce ativo; campos obrigatórios; código automático e nunca reutilizado |
| `RN-ORG-107` e `RN-ORG-201` | O cadastro do cargo não tem setor e exige ao menos um perfil |
| ADR-030 | Perfis do cargo como modelo para convites e transferências futuros; cargo nunca sem perfil; `admin` fora dos cargos; árvore de cargos; herança do cargo superior pelos cargos inferiores na inativação e na exclusão (nova versão em rascunho) |
| `RN-ORG-165` | Consulta dos ocupantes |
| `RN-ORG-137` | Transferências pendentes não impedem a inativação |

## Estados e validações

| Elemento | Comportamento |
| --- | --- |
| Código | Gerado pelo sistema no formato `CAR-0001`, único, permanente e nunca reutilizado; não é exibido nas telas |
| Edição e inativação concorrentes | Sem controle otimista de concorrência |
| Obrigatórios | Nome e ao menos um perfil; código gerado pelo sistema; descrição opcional. Sem setor |
| Perfis no cadastro | Qualquer perfil, exceto o `admin` |
| Busca | Por trecho do nome, sem diferenciar maiúsculas, conforme o ADR-020 |
| Termo | O cargo usa `jobTitle`; o termo `role` é reservado ao perfil de autorização, conforme o ADR-020 |

## Critérios de aceite

- [ ] O catálogo é paginado e ordenado por nome.
- [ ] Um cargo com nome inédito é cadastrado ativo, com código gerado pelo sistema no formato `CAR-0001`, que não aparece nas telas.
- [ ] Um cargo com nome já existente é recusado.
- [ ] A troca de nome de um cargo fica registrada no histórico.
- [ ] A inativação de cargo com ocupantes ativos é bloqueada.
- [ ] A inativação de cargo com convites pendentes é concluída, e esses convites passam à situação cancelado.
- [ ] No bloqueio da inativação, **Ver colaboradores** abre a tela de usuários filtrada pelo cargo.
- [ ] A inativação de um cargo com cargos inferiores ativos e sem ocupantes é concluída, e cada cargo diretamente abaixo dele passa a ter como cargo superior o cargo superior do cargo inativado.
- [ ] A exclusão de um cargo que nunca entrou em uso e tem cargos inferiores ativos é concluída, com a mesma troca de cargo superior.
- [ ] A recusa por ocupantes ativos usa `JOB_TITLE_HAS_LINKED_USERS` e informa a quantidade de ocupantes.
- [ ] Um cargo inativo não aparece para seleção em novos vínculos.
- [ ] A exclusão de um cargo que consta da lista de algum setor ou tem ocupantes é recusada.
- [ ] O detalhe do cargo mostra os colaboradores que o ocupam.
- [ ] O cadastro do cargo não tem campo de setor.
- [ ] O cadastro do cargo não é concluído sem ao menos um perfil, e o `admin` não é oferecido.
- [ ] Se a gravação dos perfis falhar depois de criado o cargo, a tela avisa e oferece concluir em Vínculos → Cargos.
- [ ] A edição do cargo não altera perfis nem cargo superior, mantidos em Vínculos → Cargos.

## Referências

- [Contrato OpenAPI de Estrutura Organizacional](../../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), operações `listJobTitles`, `createJobTitle`, `getJobTitle`, `updateJobTitle`, `deleteJobTitle`, `activateJobTitle` e `inactivateJobTitle`
- [Casos de uso de Estrutura Organizacional](../casos-de-uso.md), seção 6 (status: em revisão)
- [ADR-020 — Catálogo de cargos em rota própria](../../../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md)
- [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md)
- [TASK-ORG-004 — Catálogo de cargos em rota própria com ciclo completo](../../../09-tasks/backend/task-org-004-catalogo-de-cargos-em-rota-propria.md)
- [Contrato OpenAPI de Usuários](../../../04-contratos/openapi/usuarios.openapi.yaml), operação `replaceJobTitleRoles`, segunda etapa do cadastro
- [FEAT-ORG-008 — Vínculos](feat-org-008-vinculos.md)

## Pendências

O ciclo completo do catálogo está no contrato desde a [TASK-DOC-038](../../../09-tasks/documentacao/task-doc-038-completar-contrato-de-estrutura-para-as-features.md). A exclusão só do cargo que nunca entrou em uso foi decidida por Eduardo Kipper em 2026-10-06, na TASK-DOC-038, e aplicada à `RN-ORG-96` na [TASK-DOC-042](../../../09-tasks/documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md). O cargo sem setor e com ao menos um perfil foi decidido por Eduardo Kipper em 2026-10-09 e registrado na [TASK-DOC-043](../../../09-tasks/documentacao/task-doc-043-documentar-o-menu-de-vinculos.md).

Com mais de um impedimento ao mesmo tempo, a inativação é recusada com um único código e as quantidades que bloquearam, por decisão de Eduardo Kipper de 2026-10-30, adotada por Guilherme Fischer em 2026-10-31 e registrada na [TASK-DOC-066](../../../09-tasks/documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md). Opção não escolhida: um código por recusa, com ordem de precedência.

Os convites pendentes para o cargo não impedem a inativação: são cancelados automaticamente, e quem enviou cada convite é notificado no aplicativo, com o motivo, por decisões de Eduardo Kipper de 2026-10-31 e de 2026-11-05, registrada na [TASK-DOC-066](../../../09-tasks/documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md). Opção não escolhida: os convites pendentes impedirem a inativação, como na `RN-ORG-100` (em revisão). A recusa usa `JOB_TITLE_HAS_LINKED_USERS`, por decisão de Eduardo Kipper de 2026-10-31. Opções não escolhidas: `JOB_TITLE_IN_USE`, ou um código próprio na retirada do cargo da lista do setor. **Ver colaboradores**, no bloqueio, abre a tela de usuários com o filtro do cargo, por decisão de Eduardo Kipper e Bianca Volpato de 2026-11-03. Opções não escolhidas: os colaboradores no detalhe do cargo, Vínculos → Cargos e o bloqueio sem ação.

Os cargos inferiores ativos não impedem a inativação nem a exclusão: herdam o cargo superior do cargo removido, por decisão de Eduardo Kipper de 2026-10-31, confirmada por ele em 2026-11-05 para a inativação e para a exclusão (TASK-DOC-066). Opções não escolhidas: herança só na inativação; cargos inferiores bloqueando a operação, como no ADR-030 (aprovado). A nova versão do ADR-030 está em `rascunhos/`, aguardando aprovação. Quando o cargo inativado ou excluído está no topo da árvore, os cargos diretamente abaixo dele passam ao topo, por decisão de Eduardo Kipper de 2026-11-09, na revisão do PR #240 (TASK-DOC-066).

> **PENDENTE:** o mecanismo de notificações no aplicativo, o texto da notificação e o serviço que a envia ainda não estão documentados.

> **PENDENTE (conflito):** as `RN-ORG-100` e `RN-ORG-101` (em revisão) ainda tratam os convites pendentes como impedimento. A conciliação fica para a TASK-DOC-052.

> **PENDENTE:** o Serviço de Usuários não tem operação para listar os ocupantes de um cargo. A TASK-USER-003 consulta vínculos por propriedade.
