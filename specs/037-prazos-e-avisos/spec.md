# Especificação da funcionalidade: Prazos e avisos

**Branch da spec**: `feat/SPEC-037-prazos-e-avisos`

**Tarefa no Suricato**: SPEC-037 — Prazos e avisos

**Criada em**: 2026-12-02

**Entrada**: descrição de quem pediu: "Terceira spec do Gerenciamento de Tarefas. Avisos de prazo automáticos para o responsável: na véspera, no dia do prazo e quando a tarefa atrasa. Avisos de atribuição para o responsável e de conclusão para quem criou. Os avisos saem por notificação no app e por push, na mesma base da SPEC-028. O lembrete com dia e hora personalizados fica fora do MVP."

**Módulo**: Gerenciamento de Tarefas (sigla `TAR`).

## Referências do acervo

- [SPEC-035 — Criar e atribuir tarefa](../035-criar-e-atribuir-tarefa/spec.md): o modelo da tarefa, o lembrete, quem vê, o histórico e as regras de inativação e transferência (DEC-024).
- [SPEC-036 — Minhas tarefas](../036-minhas-tarefas/spec.md): o que conta como atrasada (FR-003), a conclusão, a devolução, a troca de responsável e a edição do prazo, que geram os avisos desta spec.
- [SPEC-028 — Notificações e silenciar conversa](../028-notificacoes/spec.md): a base do push no aparelho. Esta spec usa essa base e não muda as regras do Chat.
- [Decisões do Suricato](https://suricatotask.lovable.app/decisoes):
  - **DEC-006 q2**: o push do Chat não mostra o conteúdo da mensagem. O push depende de ADR (FCM/APNs). Esta spec segue a mesma linha.
  - **DEC-022 q3**: "lembrete" é só o item pessoal, e o alerta automático se chama "aviso de prazo".
  - **DEC-023**: decidida pelo Tech Lead com as respostas sugeridas pela PO e confirmada em 2026-12-04 (ADR-045). Quem vê cada tarefa segue essa decisão, como na SPEC-035.
- [Visão do Produto](../../docs/01-produto/visao-e-estrategia/visao-do-produto.md): indicador "tempo de ciclo das demandas". A operação funciona 24 horas, e as equipes usam o celular.
- [Pesquisa de dores operacionais e comunicação](../../docs/01-produto/discovery-e-pesquisas/pesquisa-de-dores-operacionais-e-comunicacao.md): 14,6% citam demora ou falta de retorno.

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

1. **Dado** uma tarefa aberta com prazo amanhã, **quando** chegam as 9h de hoje, **então** o responsável recebe o aviso de véspera.
2. **Dado** uma tarefa aberta com prazo hoje sem hora, **quando** chegam as 9h, **então** o responsável recebe o aviso do dia.
3. **Dado** uma tarefa aberta com prazo hoje às 15h, **quando** chegam as 14h, **então** o responsável recebe o aviso do dia.
4. **Dado** uma tarefa aberta, **quando** o prazo vence sem que ela esteja concluída, **então** o responsável recebe um aviso de atraso, uma vez só. A tarefa passa para Atrasadas, conforme a SPEC-036.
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

1. **Dado** uma tarefa criada para um colega, ou passada a ele, **quando** ele se torna o responsável, **então** recebe o aviso de atribuição. Isso vale também quando o sistema passa a tarefa ao gestor na inativação (SPEC-035).
2. **Dado** uma tarefa atribuída, **quando** ela é concluída pelo responsável, **então** quem criou recebe o aviso de conclusão.
3. **Dado** uma tarefa recebida, **quando** o responsável a devolve, **então** quem criou recebe o aviso de devolução, com o motivo ao abrir.
4. **Dado** uma tarefa atribuída, **quando** quem criou troca o responsável, **então** o antigo responsável recebe o aviso de que a tarefa não é mais dele. Depois disso, ele não consegue abri-la.
5. **Dado** uma tarefa atribuída, **quando** quem criou muda o prazo, **então** o responsável recebe o aviso de prazo alterado.
6. **Dado** uma ação feita pela própria pessoa, como concluir o próprio lembrete ou quem criou concluir a tarefa que enviou, **quando** ela acontece, **então** essa pessoa não é avisada da própria ação.
7. **Dado** a reabertura de uma tarefa, **quando** ela acontece, **então** nenhum aviso sai no MVP (decisão da PO de 2026-12-02). A edição do título ou da descrição também não gera aviso (premissa confirmada pela PO em 2026-12-02).

---

### História de usuário 3 - Onde os avisos aparecem (Prioridade: P2)

Os avisos chegam por push no celular e por notificação dentro do app. A notificação no app é feita de duas coisas: um contador de novidades na entrada de Minhas tarefas e uma marca de novo no item até ele ser aberto. Não há central de notificações no MVP. O push mostra só o tipo do aviso e quem fez a ação, sem o título da tarefa, como no Chat (decisão da PO de 2026-12-02). Os avisos de tarefa não podem ser desligados no MVP.

**Por que esta prioridade**: o canal do aviso importa menos do que o aviso sair. O push já existe na base da SPEC-028.

**Teste independente**: com o app fechado, receber uma atribuição e conferir que o push não mostra o título e que tocar nele abre a tarefa. Com o app aberto, conferir o contador e a marca de novo.

**Cenários de aceite**:

1. **Dado** um aviso, **quando** o aplicativo não está aberto, **então** o colaborador recebe um push, por exemplo "Fulano te enviou uma tarefa", sem o título nem a descrição.
2. **Dado** um push de tarefa, **quando** o colaborador toca nele, **então** o app abre o detalhe da tarefa. Se ele não pode mais vê-la, o app mostra que a tarefa não está mais disponível.
3. **Dado** avisos não vistos, **quando** o colaborador está no app, **então** a entrada de Minhas tarefas mostra o contador de novidades, e os itens com novidade têm a marca de novo.
4. **Dado** um item com a marca de novo, **quando** o colaborador abre o detalhe, **então** a marca some e o contador diminui, em todos os aparelhos dele.
5. **Dado** uma conversa do Chat silenciada, **quando** sai um aviso de tarefa, **então** o silêncio do Chat não vale para ele (decisão da PO de 2026-12-02).
6. **Dado** um colaborador inativado ou um aparelho cuja sessão terminou, **quando** sairia um aviso, **então** nenhum push é enviado, como na SPEC-028.

---

### Casos de borda

- **Horário do aviso já passou**: por exemplo, uma tarefa criada às 10h com prazo para amanhã perde o aviso de véspera das 9h. O aviso que já passou não sai atrasado; saem só os que ainda virão.
- **Tarefa criada com prazo no passado**: ela já nasce atrasada (SPEC-035) e recebe só o aviso de atribuição, sem aviso de atraso.
- **Tarefa devolvida**: fica sem responsável, e os avisos de prazo param até ela ser atribuída de novo.
- **Responsável transferido**: as tarefas abertas voltam para quem criou (SPEC-035, DEC-024). A partir daí, os avisos de prazo vão para quem criou, e o transferido não recebe mais avisos dessas tarefas.
- **Várias tarefas com prazo no mesmo dia**: cada uma gera o próprio aviso. Como agrupar os pushes fica para a UX/UI.
- **Sem conexão**: o push chega quando o aparelho volta a ter conexão, e o contador se atualiza ao reconectar.
- **Fora do MVP (DEC-022 e recorte da PO)**:
  - lembrete com dia e hora personalizados;
  - central de notificações;
  - ajustes para desligar avisos;
  - aviso diário de atraso;
  - aviso ao gestor.

### Estados das telas

Frames no Figma: arquivo [WIREFRAME](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME), página **SPEC 037 — PRAZOS E AVISOS**, seção Mobile (2026-12-04). Nomes dos frames: `TAR NN.MM · Tela — Estado`. Componentes do Design System: Avatar (pessoas) e Button. Componentes do módulo, na seção "COMPONENTES — TAREFAS" da página SPEC 035: `Tarefas / Item de tarefa`, `Tarefas / Selo de status`, `Tarefas / Card indicador`, `Tarefas / Pessoa da equipe` e `Tarefas / Aviso flutuante`. Do Chat: `Chat / Navbar Top` e os ícones Phosphor.

| Tela | Estado | Comportamento | Frame |
| --- | --- | --- | --- |
| Push | Preenchido | Tipo do aviso e quem fez a ação, sem título; toque abre o detalhe | [37.01](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2987-4590), [37.02](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2987-4635), [37.03](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2987-4680) |
| Entrada de Minhas tarefas | Preenchido e vazio | Contador de novidades; sem contador quando não há novidade | [37.07](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2987-4937), [37.08](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2987-5015) |
| Item da lista | Preenchido | Marca de novo até o detalhe ser aberto | [37.09](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2987-5091) |
| Detalhe aberto pelo push | Indisponível | "Esta tarefa não está mais disponível" quando a pessoa não pode mais vê-la | [37.05](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2987-4832) |
| Detalhe aberto pelo push | Offline | Abre com os dados já carregados, ou avisa que precisa de conexão | [37.06](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2987-4882) |
| Detalhe aberto pelo push | Preenchido | Abre o detalhe da tarefa, e a marca de novo some | [37.04](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2987-4707) |
| Textos dos avisos | Referência | Título e texto de cada tipo de push e a proposta de agrupamento | [37.10](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2987-5237) |

**Pedido para a UX/UI**: definir o texto de cada tipo de push, o agrupamento de vários pushes e a marca de novo.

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

- O push usa a mesma base da SPEC-028, que depende do ADR do push (FCM/APNs, DEC-006 q2). Até esse ADR, só a notificação no app pode seguir.
- O fuso de cada propriedade vem da Estrutura Organizacional. Como obtê-lo fica no `plan.md`.
- Três regras foram adotadas como premissas e confirmadas pela PO em 2026-12-02:
  - o aviso cujo horário já passou não sai atrasado;
  - a tarefa criada com prazo no passado não recebe aviso de atraso;
  - a edição do título ou da descrição não gera aviso.
- A tarefa devolvida e a regra de quem vê seguem a SPEC-036 e a SPEC-035. Os links para elas e para a SPEC-028 só resolvem depois do merge de cada uma.
