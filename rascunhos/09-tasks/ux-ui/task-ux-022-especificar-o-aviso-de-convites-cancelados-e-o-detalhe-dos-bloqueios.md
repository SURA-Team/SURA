---
tipo: task
status: rascunho
identificador: TASK-UX-022
modulo: estrutura-organizacional
area: ux-ui
atualizado_em: 2026-11-10
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - area/ux-ui
  - modulo/estrutura-organizacional
---

# TASK-UX-022 — Especificar o aviso de convites cancelados e o detalhe dos bloqueios

## Objetivo

Definir, na especificação de UX/UI e nas mensagens, como as telas avisam que uma inativação ou retirada vai cancelar convites pendentes e notificar quem enviou cada um, e como a pessoa vê o detalhe do que bloqueou a inativação de um setor. Alinhar também aos frames as decisões da TASK-DOC-066 sobre os bloqueios de inativação e de retirada.

## Contexto

Categoria: UX/UI. Módulo: Estrutura Organizacional. Origem: [TASK-DOC-066 — Definir os bloqueios de inativação e de retirada de vínculo](../../../docs/09-tasks/documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md).

Decisões de Eduardo Kipper registradas na página de decisões da TASK-DOC-066:

- **2026-10-31 (pergunta 12):** os convites pendentes não bloqueiam mais. Em qualquer inativação ou ação que cancele convites, e não só na propriedade, a tela informa a quantidade de convites pendentes e explica que eles serão cancelados e que sai uma notificação. Ele pediu uma solicitação à UX para validar essas telas.
- **2026-10-31 (pergunta 11):** a recusa da inativação do setor traz o detalhe por tipo de propriedade. O detalhe por propriedade, também pedido nessa data, foi retirado por Eduardo Kipper em 2026-11-10, na revisão do PR #240. Ele pediu uma solicitação à UX para planejar como a pessoa vê esse detalhe, na mensagem de erro ou em um possível botão de detalhes.
- **2026-11-05 (esclarecimento 3):** a notificação vai, no aplicativo, para quem enviou cada convite.

Decisões de Guilherme Fischer de 2026-11-07, na mesma página:

- **Esclarecimento 5:** a operação de consulta prévia que dá a quantidade de convites antes da confirmação fica PENDENTE no contrato e é desenhada depois desta Task. Opções não escolhidas: propor já a operação, como desenho provisório; informar os convites só depois de concluída a ação.
- **Esclarecimento 6:** o bloqueio da inativação da propriedade mostra os usuários e, separados, os convites pendentes que seriam cancelados. Opção não escolhida: mostrar só os usuários. A contagem vem em `details.effects.pendingInvitationsCount` do 409 (esclarecimento 2).

Decisões sobre os frames dos bloqueios, registradas na mesma página:

- **Eduardo Kipper e Bianca Volpato, 2026-11-03 (perguntas 13 a 15):** nos bloqueios de inativação de propriedade, setor e cargo, a ação é **Ver colaboradores**, que abre a tela de usuários filtrada pela propriedade, pelo setor ou pelo cargo que a pessoa tentou inativar.
- **Guilherme Fischer, 2026-11-10, na revisão do PR #240:** a ação do bloqueio da inativação do setor é revista nesta Task, junto com o detalhamento por tipo de propriedade. Bianca Volpato apontou que os colaboradores não bloqueiam a inativação do setor e que **Ver colaboradores** não leva ao que resolve o bloqueio, que é remover o setor do tipo em Vínculos → Propriedades. Opção não escolhida: trocar já a ação, só no setor, por uma que leve a Vínculos → Propriedades.
- **Bianca Volpato, 2026-10-30 (pergunta 16):** o frame VINC 12.1 segue a seção 4.5 das Mensagens de Estrutura Organizacional, com a lista das propriedades que impediram a retirada.
- **Bianca Volpato, 2026-10-30 (pergunta 17):** os títulos dos bloqueios de inativação seguem as Mensagens: "Não é possível inativar".

Hoje, os frames [PROP 03.2](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-9580), [SET 03.2](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-12862), [CARG 03.2](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-15317) e [VINC 12.1](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-25172) mostram:

| Frame | Situação, conferida em 2026-10-30 |
| --- | --- |
| PROP 03.2 | Título "Não é possível inativar"; um único número de colaboradores; **Ver colaboradores** |
| SET 03.2 | Título "Não é possível inativar Financeiro"; cita "5 cargos ativos", que não impedem a inativação; **Ver vínculos** |
| CARG 03.2 | Título "Não dá para inativar Analista Financeiro"; **Ver vínculos** |
| VINC 12.1 | Total de pessoas e convites, sem a lista das propriedades; cita convites, que não impedem mais a retirada |

As ações que cancelam convites, pelas decisões de Eduardo Kipper de 2026-10-31:

| Ação | Tela atual da confirmação ou do aviso |
| --- | --- |
| Inativar propriedade | PROP 03.1 |
| Inativar setor | SET 03.1 |
| Inativar cargo | CARG 03.1 |
| Retirar setor do tipo de propriedade, em Vínculos → Propriedades | VINC 14 (aviso de alcance) |
| Retirar cargo da lista do setor, em Vínculos → Setores | Nenhuma confirmação na Especificação de UX/UI — Vínculos |

Os rascunhos da TASK-DOC-066 já registram, como pendência com UX, que os textos de bloqueio e de retirada ainda citam convites ([Mensagens de Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-estrutura-organizacional.md), seções 4.4, 4.5, 5.2 e 6.2; [Mensagens de Vínculos](../../../docs/05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-vinculos.md), seção 5.1; [Especificação de UX/UI — Vínculos](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-vinculos.md)). Esses rascunhos ainda não estão aprovados.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `ux/task-ux-022-aviso-de-convites-e-detalhe-dos-bloqueios`
- **Branch base:** `main`
- **Responsável:** Bianca Volpato

## Escopo

- Em cada ação da tabela do Contexto, como a tela informa, antes de concluir, a quantidade de convites pendentes que serão cancelados e que quem enviou cada convite será notificado no aplicativo;
- como a tela informa, depois de concluída a ação, que os convites foram cancelados, se a UX decidir que esse aviso é necessário;
- na recusa da inativação do setor, como a pessoa vê os tipos de propriedade que bloquearam: no próprio pop-up de bloqueio ou em uma ação de detalhes;
- na recusa da inativação do setor, a ação que leva ao que resolve o bloqueio, em lugar de **Ver colaboradores** ou junto com ela;
- revisão dos textos de bloqueio e de retirada que ainda citam convites, nas Mensagens de Estrutura Organizacional e de Vínculos;
- os frames novos ou alterados, listados na seção de frames que faltam desenhar de cada especificação;
- nos frames PROP 03.2, SET 03.2 e CARG 03.2, o título "Não é possível inativar" e, no PROP 03.2 e no CARG 03.2, a ação **Ver colaboradores**; no SET 03.2, a retirada dos cargos ativos como motivo do bloqueio;
- no frame VINC 12.1, o texto da seção 4.5 das Mensagens de Estrutura Organizacional, com a lista das propriedades que impediram a retirada e sem citar convites como impedimento.

## Fora do escopo

- O texto e o mecanismo da notificação recebida por quem enviou o convite, que ainda não estão documentados;
- o contrato e a fonte da quantidade de convites antes da confirmação (ver Pendências);
- a implementação no aplicativo e no backend;
- propriedades visuais, que ficam no Figma e no Design System.

## Dependências e entregáveis

- Depende da aprovação dos rascunhos da TASK-DOC-066 para os códigos de erro, os campos de `details` e as mensagens de partida;
- depende da decisão sobre a fonte da quantidade de convites antes da confirmação (ver Pendências);
- entrega a [Especificação de UX/UI — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), a [Especificação de UX/UI — Vínculos](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-vinculos.md) e as Mensagens de Estrutura Organizacional e de Vínculos atualizadas, com os critérios de validação dos casos novos, e os frames no Figma.

## Regras e referências

- [FEAT-ORG-001](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md), [FEAT-ORG-003](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-003-cadastro-e-manutencao-de-setores.md), [FEAT-ORG-005](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-005-catalogo-de-cargos.md) e [FEAT-ORG-008](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md), com as novas versões em `rascunhos/` pela TASK-DOC-066;
- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), operações `inactivateProperty`, `inactivateSector`, `inactivateJobTitle`, `replacePropertyTypeSectors` e `replaceSectorJobTitles`, com a nova versão em `rascunhos/`;
- [FEAT-USER-012 — Convite de funcionário](../../../docs/03-modulos/usuarios/features/feat-user-012-convite-de-funcionario.md), para a definição de convite pendente.

## Critérios de aceite

- [ ] Cada ação da tabela do Contexto tem, na especificação correspondente, o comportamento da confirmação com a quantidade de convites que serão cancelados e o aviso de que quem enviou cada convite será notificado no aplicativo.
- [ ] Os textos dessas confirmações estão nas Mensagens de Estrutura Organizacional ou de Vínculos.
- [ ] A especificação define se há aviso depois da ação concluída e, se houver, o texto dele.
- [ ] A recusa da inativação do setor tem definido onde a pessoa vê os tipos de propriedade que bloquearam.
- [ ] Nenhum texto de bloqueio ou de retirada nas Mensagens cita convites como impedimento.
- [ ] Os frames novos ou alterados estão listados na seção de frames que faltam desenhar de cada especificação, ou desenhados no Figma com o link registrado.
- [ ] Os frames PROP 03.2, SET 03.2 e CARG 03.2 têm o título "Não é possível inativar", e os frames PROP 03.2 e CARG 03.2 têm a ação **Ver colaboradores**.
- [ ] A recusa da inativação do setor tem definida, na especificação e no frame SET 03.2, a ação que leva a remover o setor do tipo em Vínculos → Propriedades, ou o registro de que **Ver colaboradores** se mantém.
- [ ] O frame SET 03.2 não cita cargos ativos como motivo do bloqueio.
- [ ] O frame VINC 12.1 mostra a lista das propriedades que impediram a retirada e não cita convites como impedimento.

## Pendências

> **PENDENTE:** a operação de consulta prévia que dá a quantidade de convites antes da confirmação. Nenhuma operação que o aplicativo pode chamar devolve essa contagem: `countPropertyUserLinks` e `countSectorUserLinks`, do contrato de Usuários, são de uso interno. Por decisão de Guilherme Fischer de 2026-11-07, ela é desenhada no contrato depois desta Task; a especificação desta Task define o que a confirmação precisa mostrar.
