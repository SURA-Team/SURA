# Especificação da funcionalidade: Prazos e avisos

**Branch da spec**: `feat/SPEC-037-prazos-e-avisos`

**Tarefa no Suricato**: SPEC-037 — Prazos e avisos

**Criada em**: 2026-12-02

**Entrada**: descrição de quem pediu: "Terceira spec do Gerenciamento de Tarefas. Avisos de prazo automáticos para o responsável: na véspera, no dia do prazo e quando a tarefa atrasa. Avisos de atribuição para o responsável e de conclusão para quem criou. Os avisos saem por notificação no app e por push, na mesma base da SPEC-028. O lembrete com dia e hora personalizados fica fora do MVP."

**Módulo**: Gerenciamento de Tarefas (sigla `TAR`).

## Referências do acervo

- [SPEC-035 — Criar e atribuir tarefa](../035-criar-e-atribuir-tarefa/spec.md): o modelo da tarefa, o lembrete, quem vê, o histórico e as regras de inativação e transferência (DEC-024).
- [SPEC-036 — Minhas tarefas](../036-minhas-tarefas/spec.md): o que conta como atrasada (FR-003), a conclusão, a devolução, a troca de responsável e a edição do prazo, que geram os avisos desta spec.
- [SPEC-040 — Notificações do SURA](../040-notificacoes-do-sura/spec.md): o caminho único de envio de todos os avisos, o push, a notificação no app e a central de notificações. Os avisos desta spec saem por esse caminho (DEC-110 q1). Esta spec continua dona dos tipos, de quem recebe, dos horários e dos textos.
- [SPEC-028 — Notificações e silenciar conversa](../028-notificacoes/spec.md): o push no aparelho e as regras do Chat. Esta spec não muda as regras do Chat.
- [Decisões do Suricato](https://suricatotask.lovable.app/decisoes):
  - **DEC-006 q2**: o push do Chat não mostra o conteúdo da mensagem. O push depende de ADR (FCM/APNs). Esta spec segue a mesma linha.
  - **DEC-022 q3**: "lembrete" é só o item pessoal, e o alerta automático se chama "aviso de prazo".
  - **DEC-091 q1** e **DEC-110 q1** (2026-12-14): a DEC-091 q1 deixava esta spec enviar o push pela rota da SPEC-028. A DEC-110 q1 reviu esse ponto: os avisos desta spec saem pelo caminho único da SPEC-040, e esta spec é planejada depois do plano da SPEC-040.
  - **DEC-023**: decidida pelo Tech Lead com as respostas sugeridas pela PO e confirmada em 2026-12-04 (ADR-047). Quem vê cada tarefa segue essa decisão, como na SPEC-035.
- [Visão do Produto](../../docs/01-produto/visao-e-estrategia/visao-do-produto.md): indicador "tempo de ciclo das demandas". A operação funciona 24 horas, e as equipes usam o celular.
- [Pesquisa de dores operacionais e comunicação](../../docs/01-produto/discovery-e-pesquisas/pesquisa-de-dores-operacionais-e-comunicacao.md): 14,6% citam demora ou falta de retorno.

## Dependências entre specs

Dependências declaradas neste `spec.md` com specs que ainda não têm merge na `dev`:

- SPEC-040 — Notificações do SURA: o caminho único de envio, o push e a central, que os avisos desta spec usam. O plano desta spec vem depois do plano da SPEC-040 (DEC-110 q1) (confirmar na trilha de specs).
- SPEC-028 — Notificações e silenciar conversa: o push no aparelho, que a SPEC-040 usa (confirmar na trilha de specs).
- SPEC-035 — Criar e atribuir tarefa: o modelo da tarefa, quem vê, o histórico e as regras de inativação e transferência (DEC-024) (confirmar na trilha de specs).
- SPEC-036 — Minhas tarefas: o que conta como atrasada, a conclusão, a devolução, a troca de responsável e a edição do prazo, que geram os avisos, e a tela Minhas tarefas e o detalhe que o push abre (confirmar na trilha de specs).

## Telas e frames do Figma

Frames da página SPEC 037 — PRAZOS E AVISOS, seção Mobile, do arquivo WIREFRAME ([página](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2975-4596)). Os frames trazem os textos e os estados de cada tela; esta spec não copia propriedades visuais.

| Tela | Frames | Estados que se aplicam | Depende de |
| --- | --- | --- | --- |
| Push no celular | [TAR 37.01 · Push — Avisos de atribuição e de prazo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2987-4590), [TAR 37.02 · Push — Avisos do que muda na tarefa](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2987-4635), [TAR 37.03 · Push — Vários avisos de prazo agrupados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2987-4680) | Preenchido, agrupado | SPEC-040 e SPEC-028 (confirmar na trilha) |
| Aberto pelo push | [TAR 37.04 · Detalhe aberto pelo push — Tarefa recebida](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2987-4707), [TAR 37.05 · Tarefa indisponível](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2987-4832), [TAR 37.06 · Sem conexão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2987-4882) | Preenchido, indisponível, offline | SPEC-040, SPEC-028, SPEC-035 e SPEC-036 (confirmar na trilha) |
| No app | [TAR 37.07 · Menu — Entrada de Minhas tarefas com contador](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2987-4937), [TAR 37.08 · Menu — Entrada sem novidades](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2987-5015), [TAR 37.09 · Minhas tarefas — Itens com marca de novo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2987-5091), [TAR 37.10 · Textos dos avisos (referência para a UX/UI)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2987-5237) | Preenchido (com novidades), vazio (sem novidades); o 37.10 é a referência dos textos de cada tipo de push e do agrupamento | SPEC-036 (confirmar na trilha) |

Componentes do Design System: Avatar (pessoas) e Button. Componentes do módulo, na seção "COMPONENTES — TAREFAS" da página SPEC 035: `Tarefas / Item de tarefa`, `Tarefas / Selo de status`, `Tarefas / Card indicador`, `Tarefas / Pessoa da equipe` e `Tarefas / Aviso flutuante`. Do Chat: `Chat / Navbar Top` e os ícones Phosphor.

O título e o texto de cada tipo de push estão no TAR 37.10. O agrupamento dos avisos de prazo do mesmo tipo e do mesmo horário num push só (TAR 37.03) está marcado no frame como proposta da UX/UI.

> **Frame sem requisito:** o TAR 37.09 e o TAR 37.10 mostram, além do contador na entrada de Minhas tarefas e da marca de novo no item (FR-006), um contador de novidades em cada bloco (Recebidas, Enviadas). Nenhum requisito pede esse contador; a PO decide se ele entra.

## Cenários de usuário e testes *(obrigatório)*

### História de usuário 1 - Avisos de prazo para o responsável (Prioridade: P1)

O responsável recebe avisos de prazo automáticos: um na véspera, outro no dia do prazo e outro quando a tarefa atrasa. Os lembretes também recebem esses avisos. Os horários seguem a decisão da PO de 2026-12-02:

- a véspera é às 9h;
- no dia do prazo, o aviso sai às 9h quando o prazo não tem hora, ou 1 hora antes quando tem;
- o atraso é avisado uma vez só, quando o prazo vence.

Os horários usam o fuso da propriedade do responsável.

**Por que esta prioridade**: é o que faz o prazo ser cumprido sem que alguém precise cobrar. Ataca a demora no retorno e o tempo de ciclo.

**Teste independente**: criar uma tarefa com prazo amanhã sem hora e outra com prazo amanhã às 15h. Conferir os avisos da véspera, do dia e do atraso, nos horários certos.

**Cenários de aceite**:

1. **Dado** uma tarefa aberta com prazo amanhã, **quando** chegam as 9h de hoje, **então** o responsável recebe o aviso de véspera (TAR 37.01).
2. **Dado** uma tarefa aberta com prazo hoje sem hora, **quando** chegam as 9h, **então** o responsável recebe o aviso do dia.
3. **Dado** uma tarefa aberta com prazo hoje às 15h, **quando** chegam as 14h, **então** o responsável recebe o aviso do dia (TAR 37.01).
4. **Dado** uma tarefa aberta, **quando** o prazo vence sem que ela esteja concluída, **então** o responsável recebe um aviso de atraso, uma vez só (TAR 37.01). A tarefa passa para Atrasadas, conforme a SPEC-036.
5. **Dado** um lembrete com prazo, **quando** chegam os horários, **então** quem criou recebe os mesmos três avisos.
6. **Dado** uma tarefa concluída antes do horário de um aviso, **quando** o horário chega, **então** o aviso não sai.
7. **Dado** uma tarefa cujo prazo foi mudado, **quando** chegam os horários, **então** os avisos seguem o prazo novo, e os do prazo antigo não saem.
8. **Dado** uma tarefa sem prazo, **quando** o tempo passa, **então** nenhum aviso de prazo sai.
9. **Dado** uma tarefa reaberta com o prazo ainda no futuro, **quando** chegam os horários, **então** os avisos de prazo voltam a sair.

---

### História de usuário 2 - Avisos do que muda na tarefa (Prioridade: P1)

Cada pessoa é avisada do que muda numa tarefa que é dela ou que ela enviou (decisão da PO de 2026-12-02):

| Quando | Quem é avisado |
| --- | --- |
| A tarefa é atribuída | O novo responsável |
| A tarefa é concluída | Quem criou |
| A tarefa é devolvida, com o motivo | Quem criou |
| O responsável é trocado | O antigo responsável |
| O prazo muda | O responsável |

**Por que esta prioridade**: sem aviso, quem recebe uma tarefa só a descobre se abrir o app, e quem pediu não sabe que foi feita. Essa é a dor de não saber quem conduz a demanda.

**Teste independente**: atribuir uma tarefa, mudar o prazo, trocar o responsável, devolver e concluir. Conferir quem recebe cada aviso.

**Cenários de aceite**:

1. **Dado** uma tarefa criada para um colega, ou passada a ele, **quando** ele se torna o responsável, **então** recebe o aviso de atribuição (TAR 37.01). Isso vale também quando o sistema passa a tarefa ao gestor na inativação (SPEC-035).
2. **Dado** uma tarefa atribuída, **quando** ela é concluída pelo responsável, **então** quem criou recebe o aviso de conclusão (TAR 37.02).
3. **Dado** uma tarefa recebida, **quando** o responsável a devolve, **então** quem criou recebe o aviso de devolução, com o motivo ao abrir (TAR 37.02).
4. **Dado** uma tarefa atribuída, **quando** quem criou troca o responsável, **então** o antigo responsável recebe o aviso de que a tarefa não é mais dele (TAR 37.02). Depois disso, ele não consegue abri-la.
5. **Dado** uma tarefa atribuída, **quando** quem criou muda o prazo, **então** o responsável recebe o aviso de prazo alterado (TAR 37.02).
6. **Dado** uma ação feita pela própria pessoa, como concluir o próprio lembrete ou quem criou concluir a tarefa que enviou, **quando** ela acontece, **então** essa pessoa não é avisada da própria ação.
7. **Dado** a reabertura de uma tarefa, **quando** ela acontece, **então** nenhum aviso sai no MVP (decisão da PO de 2026-12-02). A edição do título ou da descrição também não gera aviso (premissa confirmada pela PO em 2026-12-02).

---

### História de usuário 3 - Onde os avisos aparecem (Prioridade: P2)

Os avisos chegam por push no celular e por notificação dentro do app. A notificação no app é feita de duas coisas: um contador de novidades na entrada de Minhas tarefas e uma marca de novo no item até ele ser aberto. Os avisos também aparecem na central de notificações da SPEC-040, que não faz parte desta spec. O push mostra só o tipo do aviso e quem fez a ação, sem o título da tarefa, como no Chat (decisão da PO de 2026-12-02). Os avisos de tarefa não podem ser desligados no MVP.

**Por que esta prioridade**: o canal do aviso importa menos do que o aviso sair. O envio e o push vêm da SPEC-040 (DEC-110 q1).

**Teste independente**: com o app fechado, receber uma atribuição e conferir que o push não mostra o título e que tocar nele abre a tarefa. Com o app aberto, conferir o contador e a marca de novo.

**Cenários de aceite**:

1. **Dado** um aviso, **quando** o aplicativo não está aberto, **então** o colaborador recebe um push, por exemplo "Fulano te enviou uma tarefa", sem o título nem a descrição (TAR 37.01, 37.02 e 37.10).
2. **Dado** um push de tarefa, **quando** o colaborador toca nele, **então** o app abre o detalhe da tarefa (TAR 37.04). Se ele não pode mais vê-la, o app mostra que a tarefa não está mais disponível (TAR 37.05).
3. **Dado** avisos não vistos, **quando** o colaborador está no app, **então** a entrada de Minhas tarefas mostra o contador de novidades, e os itens com novidade têm a marca de novo (TAR 37.07 e 37.09).
4. **Dado** um item com a marca de novo, **quando** o colaborador abre o detalhe, **então** a marca some e o contador diminui, em todos os aparelhos dele (TAR 37.04 e 37.08).
5. **Dado** uma conversa do Chat silenciada, **quando** sai um aviso de tarefa, **então** o silêncio do Chat não vale para ele (decisão da PO de 2026-12-02).
6. **Dado** um colaborador inativado ou um aparelho cuja sessão terminou, **quando** sairia um aviso, **então** nenhum push é enviado, como na SPEC-028.

---

### Casos de borda

- **Horário do aviso já passou**: por exemplo, uma tarefa criada às 10h com prazo para amanhã perde o aviso de véspera das 9h. O aviso que já passou não sai atrasado; saem só os que ainda virão.
- **Tarefa criada com prazo no passado**: ela já nasce atrasada (SPEC-035) e recebe só o aviso de atribuição, sem aviso de atraso.
- **Tarefa devolvida**: fica sem responsável, e os avisos de prazo param até ela ser atribuída de novo.
- **Responsável transferido**: as tarefas abertas voltam para quem criou (SPEC-035, DEC-024). A partir daí, os avisos de prazo vão para quem criou, e o transferido não recebe mais avisos dessas tarefas.
- **Várias tarefas com prazo no mesmo dia**: cada uma gera o próprio aviso. Os avisos de prazo do mesmo tipo e do mesmo horário chegam num push só, como no TAR 37.03.
- **Sem conexão**: o push chega quando o aparelho volta a ter conexão, e o contador se atualiza ao reconectar. O detalhe aberto pelo push sem conexão abre com os últimos dados carregados, ou avisa que precisa de internet (TAR 37.06).
- **Fora do MVP (DEC-022 e recorte da PO)**:
  - lembrete com dia e hora personalizados;
  - ajustes para desligar avisos;
  - aviso diário de atraso;
  - aviso ao gestor.

## Requisitos *(obrigatório)*

### Requisitos funcionais

- **FR-001**: O sistema DEVE avisar o responsável de cada tarefa aberta com prazo, inclusive os lembretes:
  - na véspera, às 9h;
  - no dia do prazo, às 9h quando o prazo não tem hora, ou 1 hora antes quando tem;
  - uma vez quando o prazo vence.

  Os horários usam o fuso da propriedade do responsável (decisão da PO de 2026-12-02).
- **FR-002**: O sistema NÃO DEVE enviar aviso de prazo de tarefa concluída, devolvida ou sem prazo, nem aviso cujo horário já passou.
- **FR-003**: Quando o prazo muda ou a tarefa é reaberta, os avisos de prazo DEVEM seguir o prazo vigente.
- **FR-004**: O sistema DEVE enviar os avisos da tabela da história 2 (decisão da PO de 2026-12-02):
  - atribuição, ao novo responsável;
  - conclusão, a quem criou;
  - devolução, a quem criou;
  - troca de responsável, ao antigo responsável;
  - prazo alterado, ao responsável.
- **FR-005**: O sistema NÃO DEVE avisar uma pessoa da própria ação.
- **FR-006**: Cada aviso DEVE sair por push, quando o app não está aberto, e por notificação no app: o contador de novidades na entrada de Minhas tarefas e a marca de novo no item, que somem ao abrir o detalhe, em todos os aparelhos.
- **FR-007**: O push NÃO DEVE conter o título nem a descrição da tarefa. Ele mostra só o tipo do aviso e quem fez a ação (decisão da PO de 2026-12-02, na linha da DEC-006 q2).
- **FR-008**: Tocar no push DEVE abrir o detalhe da tarefa, ou o aviso de que ela não está mais disponível. O servidor aplica a regra de quem vê da SPEC-035.
- **FR-009**: Os avisos de tarefa NÃO DEVEM poder ser desligados no MVP. O silêncio das conversas do Chat NÃO DEVE valer para eles.
- **FR-010**: O sistema NÃO DEVE enviar push a colaborador inativado nem a aparelho cuja sessão terminou.

### Entidades principais

- **Aviso de tarefa**:
  - tipo: véspera, dia do prazo, atraso, atribuição, conclusão, devolução, troca de responsável ou prazo alterado;
  - tarefa;
  - destinatário;
  - quem fez a ação, quando houver;
  - data e hora;
  - se já foi visto.

## Critérios de sucesso *(obrigatório)*

### Resultados mensuráveis

- **SC-001**: Em 95% dos casos, o aviso de prazo chega ao celular em até 5 minutos depois do horário previsto.
- **SC-002**: Em 95% dos casos, o aviso de atribuição, conclusão, devolução, troca ou prazo alterado chega em até 10 segundos depois da ação, como no Chat.
- **SC-003**: Nenhum push contém o título ou a descrição da tarefa, verificado nos testes de contrato.
- **SC-004**: Nenhum aviso de prazo sai para tarefa concluída, devolvida ou sem prazo, verificado nos testes.
- **SC-005**: Até o 6º mês, a mediana do tempo de ciclo das tarefas atribuídas cai pelo menos 20% em relação à linha de base da Visão do Produto.

## Premissas

- Os avisos saem pelo caminho único da SPEC-040 (DEC-110 q1), que usa o push da SPEC-028. O push depende do ADR do push (FCM/APNs, DEC-006 q2). Até esse ADR, só a notificação no app pode seguir.
- O fuso de cada propriedade vem da Estrutura Organizacional. Como obtê-lo fica no `plan.md`.
- Três regras foram adotadas como premissas e confirmadas pela PO em 2026-12-02:
  - o aviso cujo horário já passou não sai atrasado;
  - a tarefa criada com prazo no passado não recebe aviso de atraso;
  - a edição do título ou da descrição não gera aviso.
- A tarefa devolvida e a regra de quem vê seguem a SPEC-036 e a SPEC-035. Os links para elas, para a SPEC-028 e para a SPEC-040 só resolvem depois do merge de cada uma.
