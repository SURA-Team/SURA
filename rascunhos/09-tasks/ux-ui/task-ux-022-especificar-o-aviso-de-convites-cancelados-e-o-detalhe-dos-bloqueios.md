---
tipo: task
status: rascunho
identificador: TASK-UX-022
modulo: estrutura-organizacional
area: ux-ui
atualizado_em: 2026-11-06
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

Definir, na especificação de UX/UI e nas mensagens, como as telas avisam que uma inativação ou retirada vai cancelar convites pendentes e notificar quem enviou cada um, e como a pessoa vê o detalhe do que bloqueou a inativação de um setor.

## Contexto

Categoria: UX/UI. Módulo: Estrutura Organizacional. Origem: [TASK-DOC-066 — Definir os bloqueios de inativação e de retirada de vínculo](../../../docs/09-tasks/documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md).

Decisões de Eduardo Kipper registradas na página de decisões da TASK-DOC-066:

- **2026-10-31 (pergunta 12):** os convites pendentes não bloqueiam mais. Em qualquer inativação ou ação que cancele convites, e não só na propriedade, a tela informa a quantidade de convites pendentes e explica que eles serão cancelados e que sai uma notificação. Ele pediu uma solicitação à UX para validar essas telas.
- **2026-10-31 (pergunta 11):** a recusa da inativação do setor traz o detalhe por tipo de propriedade e por propriedade. Ele pediu uma solicitação à UX para planejar como a pessoa vê esse detalhe, na mensagem de erro ou em um possível botão de detalhes.
- **2026-11-05 (esclarecimento 3):** a notificação vai, no aplicativo, para quem enviou cada convite.

As ações que cancelam convites, pelas decisões de Eduardo Kipper de 2026-10-31:

| Ação | Tela atual da confirmação ou do aviso |
| --- | --- |
| Inativar propriedade | PROP 03.1 |
| Inativar setor | SET 03.1 |
| Inativar cargo | CARG 03.1 |
| Retirar setor do tipo de propriedade, em Vínculos → Propriedades | VINC 14 (aviso de alcance) |
| Retirar cargo da lista do setor, em Vínculos → Setores | Nenhuma confirmação na Especificação de UX/UI — Vínculos |

Os rascunhos da TASK-DOC-066 já registram, como pendência com UX, que os textos de bloqueio e de retirada ainda citam convites ([Mensagens de Estrutura Organizacional](../../../rascunhos/05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-estrutura-organizacional.md), seções 4.4, 4.5, 5.2 e 6.2; [Mensagens de Vínculos](../../../rascunhos/05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-vinculos.md), seção 5.1; [Especificação de UX/UI — Vínculos](../../../rascunhos/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-vinculos.md)). Esses rascunhos ainda não estão aprovados.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `ux/task-ux-022-aviso-de-convites-e-detalhe-dos-bloqueios`
- **Branch base:** `main`
- **Responsável:** PENDENTE

## Escopo

- Em cada ação da tabela do Contexto, como a tela informa, antes de concluir, a quantidade de convites pendentes que serão cancelados e que quem enviou cada convite será notificado no aplicativo;
- como a tela informa, depois de concluída a ação, que os convites foram cancelados, se a UX decidir que esse aviso é necessário;
- na recusa da inativação do setor, como a pessoa vê os tipos de propriedade e as propriedades que bloquearam: no próprio pop-up de bloqueio ou em uma ação de detalhes;
- revisão dos textos de bloqueio e de retirada que ainda citam convites, nas Mensagens de Estrutura Organizacional e de Vínculos;
- os frames novos ou alterados, listados na seção de frames que faltam desenhar de cada especificação.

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
- [ ] A recusa da inativação do setor tem definido onde a pessoa vê os tipos de propriedade e as propriedades que bloquearam.
- [ ] Nenhum texto de bloqueio ou de retirada nas Mensagens cita convites como impedimento.
- [ ] Os frames novos ou alterados estão listados na seção de frames que faltam desenhar de cada especificação, ou desenhados no Figma com o link registrado.

## Pendências

> **PENDENTE:** a fonte da quantidade de convites antes da confirmação. Nenhuma operação que o aplicativo pode chamar devolve essa contagem: `countPropertyUserLinks` e `countSectorUserLinks`, do contrato de Usuários, são de uso interno. A decisão está no esclarecimento 5 da TASK-DOC-066, ainda sem resposta.

> **PENDENTE:** o que o bloqueio da inativação da propriedade mostra, se só usuários ou também os convites que seriam cancelados. A decisão está no esclarecimento 6 da TASK-DOC-066, ainda sem resposta.

> **PENDENTE:** responsável pela Task. Pelo [Guia de tarefas no ClickUp](../../../docs/00-governanca/guia-de-tarefas-no-clickup.md), as Tasks de `ux-ui/` costumam ficar com Bianca Volpato; a atribuição depende de quem aprova esta Task.
