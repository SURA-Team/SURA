# Especificação da funcionalidade: Minhas tarefas

**Branch da spec**: `feat/SPEC-036-minhas-tarefas`

**Tarefa no Suricato**: SPEC-036 — Minhas tarefas

**Criada em**: 2026-12-02

**Entrada**: descrição de quem pediu: "Segunda spec do Gerenciamento de Tarefas: a tela Minhas tarefas, com os blocos Lembretes, Recebidas e Enviadas (DEC-022 q2 e q3). Os itens ficam agrupados por prazo, e as concluídas ficam recolhidas. A tela permite concluir pelo círculo, abrir o detalhe, mudar o status e editar título, descrição, prazo e responsável."

**Módulo**: Gerenciamento de Tarefas (sigla `TAR`, decisão da PO de 2026-12-02 registrada na [SPEC-035](../035-criar-e-atribuir-tarefa/spec.md)).

## Referências do acervo

- [SPEC-035 — Criar e atribuir tarefa](../035-criar-e-atribuir-tarefa/spec.md): o modelo da tarefa, o lembrete, quem vê e o histórico. Esta spec usa o que está lá e descreve só o que é novo.
- [Decisões do Suricato](https://suricatotask.lovable.app/decisoes):
  - **DEC-022 q2**: quem atribuiu acompanha pelo bloco "Enviadas".
  - **DEC-022 q3**: os blocos são Lembretes, Recebidas e Enviadas.
  - **DEC-023**, mão única, decidida pelo Tech Lead com as respostas sugeridas pela PO e confirmada em 2026-12-04 ([ADR-047](../../docs/02-arquitetura/adrs/ADR-047-quem-atribui-e-quem-ve-tarefas.md)): quem vê cada tarefa, como na SPEC-035.
  - **DEC-024**, mão única, decidida pelo Tech Lead com as respostas da PO e confirmada em 2026-12-04 (ADR-046): guarda, inativação e transferência. Estas regras são da SPEC-035.
- [ADR-029 — Histórico funcional separado da auditoria](../../docs/02-arquitetura/adrs/ADR-029-historico-funcional-separado-da-auditoria.md): toda alteração desta spec entra no histórico da tarefa.
- [Pesquisa de dores operacionais e comunicação](../../docs/01-produto/discovery-e-pesquisas/pesquisa-de-dores-operacionais-e-comunicacao.md):
  - 41,7% não sabem quem conduz a demanda.
  - 56,3% relatam perda de informação.
- [Visão do Produto](../../docs/01-produto/visao-e-estrategia/visao-do-produto.md): indicador "tempo de ciclo das demandas", medido da abertura à conclusão.

## Cenários de usuário e testes *(obrigatório)*

### História de usuário 1 - Ver o que é meu numa tela só (Prioridade: P1)

O colaborador abre Minhas tarefas e encontra três blocos:

- **Lembretes**: o que ele anotou para si.
- **Recebidas**: o que outras pessoas lhe atribuíram.
- **Enviadas**: o que ele atribuiu a outras pessoas.

Em cada bloco, os itens ficam agrupados em Atrasadas, Hoje, Próximas e Sem prazo. Cada item mostra o título, o prazo e o sinal de atrasada. As concluídas dos últimos 30 dias ficam num grupo recolhido.

**Por que esta prioridade**: é o lugar onde a pessoa sabe o que tem para fazer e o que está esperando dos outros. Responde à dor de não saber quem conduz a demanda.

**Teste independente**: com lembretes, tarefas recebidas e enviadas, com e sem prazo, conferir que cada item aparece no bloco e no grupo certos.

**Cenários de aceite**:

1. **Dado** um colaborador com lembretes, tarefas recebidas e tarefas enviadas, **quando** abre Minhas tarefas, **então** vê os três blocos, e cada item aparece só no bloco que lhe cabe.
2. **Dado** os itens de um bloco, **quando** a tela abre, **então** eles aparecem agrupados em Atrasadas, Hoje, Próximas e Sem prazo, nessa ordem. Dentro de cada grupo, vêm do prazo mais próximo ao mais distante.
3. **Dado** um item com prazo vencido e não concluído, **quando** aparece na lista, **então** está no grupo Atrasadas, com o sinal de atrasada.
4. **Dado** um item no bloco Recebidas, **quando** aparece na lista, **então** mostra quem criou. No bloco Enviadas, mostra o responsável.
5. **Dado** tarefas concluídas nos últimos 30 dias, **quando** a tela abre, **então** elas ficam num grupo "Concluídas" recolhido no fim de cada bloco, que o colaborador pode abrir.
6. **Dado** uma tarefa concluída há mais de 30 dias, **quando** a tela abre, **então** ela não aparece em Minhas tarefas. Ela continua existindo e é encontrada pela busca de tarefas, em spec própria.
7. **Dado** um bloco sem itens, **quando** a tela abre, **então** o bloco mostra o estado vazio, com a opção de criar um lembrete ou uma tarefa (SPEC-035).
8. **Dado** uma tarefa atribuída a outra pessoa, **quando** um terceiro abre Minhas tarefas, **então** ela não aparece para ele, conforme a regra de quem vê da SPEC-035.

---

### História de usuário 2 - Concluir e mudar o status (Prioridade: P1)

O responsável marca o andamento da tarefa: de A fazer para Em andamento e para Concluída. Para concluir, basta tocar no círculo do item. Quem criou também pode concluir. A tarefa concluída pode ser reaberta.

**Por que esta prioridade**: concluir é o que fecha a demanda e o que mede o tempo de ciclo da Visão do Produto.

**Teste independente**: concluir uma tarefa recebida pelo círculo, conferir a data de conclusão e o histórico, e reabri-la.

**Cenários de aceite**:

1. **Dado** uma tarefa recebida, **quando** o responsável toca no círculo, **então** ela fica Concluída, com a data e a hora de conclusão, e vai para o grupo Concluídas.
2. **Dado** uma tarefa enviada, **quando** quem criou toca no círculo, **então** ela também fica Concluída (decisão da PO de 2026-12-02).
3. **Dado** o detalhe de uma tarefa, **quando** o responsável muda o status para Em andamento, **então** o status muda para quem criou e para o responsável.
4. **Dado** uma tarefa concluída, **quando** o responsável ou quem criou a reabre, **então** ela volta para A fazer, a data de conclusão é limpa, e a reabertura entra no histórico (decisão da PO de 2026-12-02).
5. **Dado** a conclusão de uma tarefa atribuída, **quando** ela acontece, **então** quem criou é avisado. O aviso é da spec Prazos e avisos.
6. **Dado** um terceiro, **quando** tenta mudar o status direto na API, **então** o servidor recusa.

---

### História de usuário 3 - Ver o detalhe e editar (Prioridade: P2)

Ao tocar num item, o colaborador vê o detalhe: título, descrição, prazo, status, quem criou, responsável, origem no Chat e datas. Quem criou edita o título, a descrição, o prazo e o responsável. O responsável muda o status e conclui. No lembrete, a mesma pessoa é as duas e edita tudo.

**Por que esta prioridade**: prazos e responsáveis mudam na operação. Sem edição, a pessoa criaria outra tarefa e perderia o histórico.

**Teste independente**: quem criou muda o prazo e o responsável de uma tarefa enviada. O responsável tenta mudar o prazo e não consegue. Conferir o histórico.

**Cenários de aceite**:

1. **Dado** um item da lista, **quando** o colaborador toca nele, **então** abre o detalhe, com todos os dados da tarefa e o link da origem no Chat, quando houver, conforme a SPEC-035.
2. **Dado** uma tarefa enviada, **quando** quem criou edita o título, a descrição ou o prazo e salva, **então** a mudança vale para os dois e entra no histórico, com o valor anterior e o novo (decisão da PO de 2026-12-02).
3. **Dado** uma tarefa recebida, **quando** o responsável abre o detalhe, **então** não pode editar o título, a descrição, o prazo nem o responsável, e o servidor recusa a tentativa feita direto na API (decisão da PO de 2026-12-02).
4. **Dado** uma tarefa enviada, **quando** quem criou escolhe outro colega como responsável, **então**:
   - o novo responsável passa a vê-la em Recebidas;
   - o anterior deixa de vê-la;
   - a troca entra no histórico.

   A escolha segue a regra de colegas da SPEC-035 (DEC-023 q1).
5. **Dado** um lembrete, **quando** quem criou escolhe um colega como responsável, **então** o lembrete vira tarefa, sai de Lembretes e vai para Enviadas. O colega passa a vê-la em Recebidas (decisão da PO de 2026-12-02).
6. **Dado** uma tarefa enviada, **quando** quem criou escolhe a si mesmo como responsável, **então** ela vira lembrete e vai para Lembretes. O antigo responsável deixa de vê-la (decisão da PO de 2026-12-02).
7. **Dado** a edição sem título, **quando** quem criou tenta salvar, **então** é recusada, como na criação.
8. **Dado** um prazo editado para o passado, **quando** quem criou salva, **então** é aceito, e a tarefa fica atrasada, como na criação (SPEC-035).

---

### História de usuário 4 - Devolver uma tarefa recebida (Prioridade: P2)

O responsável que não pode fazer a tarefa a devolve a quem criou, com um motivo obrigatório. A tarefa fica em Enviadas para quem criou, marcada "Devolvida", com o motivo e sem responsável. Quem criou pode atribuí-la a outra pessoa ou concluí-la. Quem devolveu deixa de vê-la (decisão da PO de 2026-12-02).

**Por que esta prioridade**: evita a tarefa parada com alguém que não vai fazê-la, que é um dos motivos de não saber quem conduz a demanda.

**Teste independente**: o responsável devolve com motivo. Conferir que ela some para ele e aparece como Devolvida para quem criou. Quem criou a atribui a outro colega.

**Cenários de aceite**:

1. **Dado** uma tarefa recebida, não concluída, **quando** o responsável escolhe "Devolver", escreve o motivo e confirma, **então**:
   - a tarefa fica sem responsável e marcada "Devolvida", com o status A fazer;
   - ela aparece em Enviadas para quem criou, com o motivo;
   - ela deixa de aparecer para quem devolveu.
2. **Dado** a devolução sem motivo, **quando** o responsável tenta confirmar, **então** é recusada com aviso no campo.
3. **Dado** uma tarefa devolvida, **quando** quem criou escolhe outro responsável, **então** ela deixa de estar marcada "Devolvida" e segue como tarefa atribuída.
4. **Dado** uma tarefa devolvida, **quando** quem criou escolhe a si mesmo, **então** ela vira lembrete.
5. **Dado** uma tarefa devolvida, **quando** quem criou a conclui, **então** ela fica Concluída.
6. **Dado** a devolução, **quando** ela acontece, **então** entra no histórico, com quem devolveu, o motivo, a data e a hora.
7. **Dado** um lembrete, **quando** o colaborador abre o detalhe, **então** não há a opção "Devolver".
8. **Dado** a devolução, **quando** ela acontece, **então** quem criou é avisado. O aviso é da spec Prazos e avisos.

---

### História de usuário 5 - Excluir um lembrete (Prioridade: P3)

Quem criou exclui um lembrete que não serve mais, depois de confirmar. A tarefa atribuída não se exclui: ela é concluída ou devolvida, para manter a rastreabilidade (decisão da PO de 2026-12-02).

**Por que esta prioridade**: mantém a lista limpa, mas concluir já tira o lembrete da vista.

**Teste independente**: excluir um lembrete, conferir que ele some e que o histórico continua guardado. Tentar excluir uma tarefa atribuída e conferir a recusa.

**Cenários de aceite**:

1. **Dado** um lembrete, **quando** quem criou escolhe "Excluir" e confirma, **então** o lembrete some de Minhas tarefas, e o histórico e o evento de auditoria ficam guardados até o fim do prazo de guarda da SPEC-035.
2. **Dado** a confirmação da exclusão, **quando** o colaborador cancela, **então** nada muda.
3. **Dado** uma tarefa atribuída a outra pessoa, **quando** alguém tenta excluí-la, inclusive direto na API, **então** a opção não aparece e o servidor recusa.

---

### Casos de borda

- **Prazo só com data, sem hora**: vence no fim daquele dia. Fica em Hoje durante o dia e em Atrasadas a partir do dia seguinte.
- **Tarefa devolvida**: fica sem responsável. Ela não aparece no Painel da equipe até ser atribuída de novo.
- **Duas pessoas mudando a mesma tarefa ao mesmo tempo**: por exemplo, quem criou troca o responsável enquanto o responsável conclui. A segunda alteração é recusada quando a tarefa mudou depois de aberta, com aviso e a tarefa atualizada.
- **Toque duplo no círculo**: conclui uma vez só.
- **Sem conexão**:
  - os itens já carregados continuam visíveis;
  - concluir, mudar o status, editar, devolver e excluir ficam indisponíveis, com aviso;
  - o formulário de edição mantém o que foi digitado.
- **Muitos itens**: a lista carrega aos poucos ao rolar, dentro de cada bloco.
- **Tarefa que passou ao gestor pela inativação do responsável** (SPEC-035, DEC-024): aparece em Recebidas para o gestor e continua em Enviadas para quem criou.
- **Tarefa devolvida cujo criador é inativado**: passa ao gestor organizacional de quem criou e deixa de estar devolvida. Sem gestor ativo, fica como está (revisão de 2026-12-08 do ADR-046, decisão do Tech Lead).
- **Fora desta spec, por ser de outras specs do módulo**: os avisos de conclusão, devolução, atribuição e prazo; o Painel da equipe; a busca e os filtros, inclusive das concluídas antigas.
- **Fora do MVP (DEC-022 e recorte da PO)**: quadro kanban, etiquetas, prioridades, comentários, anexos, subtarefas e vários responsáveis.

### Estados das telas

Frames no Figma: arquivo [WIREFRAME](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME), página **SPEC 036 — MINHAS TAREFAS**, seção Mobile (2026-12-04). Nomes dos frames: `TAR NN.MM · Tela — Estado`. Componentes do Design System: Avatar (pessoas) e Button. Componentes do módulo, na seção "COMPONENTES — TAREFAS" da página SPEC 035: `Tarefas / Item de tarefa`, `Tarefas / Selo de status`, `Tarefas / Card indicador`, `Tarefas / Pessoa da equipe` e `Tarefas / Aviso flutuante`. Do Chat: `Chat / Navbar Top` e os ícones Phosphor.

| Tela | Estado | Comportamento | Frame |
| --- | --- | --- | --- |
| Minhas tarefas | Carregamento | Indicação enquanto os blocos carregam | [36.05](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2983-5164) |
| Minhas tarefas | Preenchido | Lembretes, Recebidas e Enviadas, cada um com Atrasadas, Hoje, Próximas e Sem prazo e o grupo Concluídas recolhido | [36.01](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2983-4590), [36.02](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2983-4767), [36.03](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2983-4886), [36.04](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2983-5027) |
| Minhas tarefas | Vazio | Por bloco: mensagem e a opção de criar | [36.06](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2983-5245), [36.07](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2983-5306) |
| Minhas tarefas | Erro | Falha ao carregar, com tentar de novo | [36.08](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2983-5365) |
| Minhas tarefas | Offline | Itens já carregados visíveis; ações indisponíveis, com aviso | [36.09](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2983-5424) |
| Item da lista | Preenchido | Círculo para concluir, título, prazo, sinal de atrasada; quem criou em Recebidas, responsável ou "Devolvida" em Enviadas | [36.01](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2983-4590), [36.03](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2983-4886) |
| Item da lista | Sucesso | Aviso flutuante de conclusão | [36.10](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2983-5586) |
| Detalhe | Preenchido | Todos os dados, a origem no Chat e as ações que cabem a quem vê | [36.13](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2984-5442), [36.14](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2984-5547), [36.12](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2983-5862) |
| Detalhe | Sem permissão | O responsável vê título, descrição, prazo e responsável sem poder editar | [36.11](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2983-5749) |
| Detalhe | Erro | Alteração recusada porque a tarefa mudou, com a tarefa atualizada | [36.15](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2984-5649) |
| Editar | Preenchido, erro de validação e salvando | Título, descrição, prazo e responsável; título vazio recusado; salvar indisponível enquanto salva | [36.17](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2984-5865), [36.18](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2984-5959), [36.19](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2984-6055) |
| Devolver | Confirmação e erro de validação | Motivo obrigatório e confirmação | [36.21](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2984-6242), [36.22](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2984-6376) |
| Excluir lembrete | Confirmação | Confirmação antes de excluir | [36.25](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2984-6768) |
| Detalhe | Offline | Dados visíveis; concluir, mudar o status e devolver indisponíveis, com aviso | [36.16](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2984-5748) |
| Editar | Lembrete vira tarefa | Ao escolher um colega, aviso de que sai de Lembretes e vai para Enviadas (cenário 5 da história 3) | [36.20](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2984-6147) |
| Devolver | Sucesso | Aviso flutuante e a tarefa sai da lista de quem devolveu | [36.23](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2984-6514) |
| Detalhe | Devolvida | Visão de quem criou: motivo, sem responsável, atribuir a outra pessoa ou concluir | [36.24](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2984-6655) |
| Excluir lembrete | Sucesso | Aviso flutuante e o lembrete sai de Lembretes | [36.26](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2984-6773) |

**Pedidos para a UX/UI**:

- Desenhar o bloco Enviadas, a marca "Devolvida" e o detalhe da tarefa.
- Decidir como se recupera um toque por engano no círculo. A recomendação é oferecer "Desfazer" no aviso flutuante, com o mesmo efeito da reabertura.
- O pedido de decidir onde o módulo entra no app está na SPEC-035.

## Requisitos *(obrigatório)*

### Requisitos funcionais

- **FR-001**: O sistema DEVE mostrar em Minhas tarefas os blocos Lembretes, Recebidas e Enviadas (DEC-022 q2 e q3), cada um só com os itens que o colaborador pode ver (SPEC-035).
- **FR-002**: Cada bloco DEVE agrupar os itens não concluídos em Atrasadas, Hoje, Próximas e Sem prazo, nessa ordem, e dentro de cada grupo do prazo mais próximo ao mais distante.
- **FR-003**: Uma tarefa DEVE ser considerada atrasada quando o prazo passou e ela não está concluída. O prazo só com data vence no fim do dia.
- **FR-004**: As concluídas nos últimos 30 dias DEVEM aparecer num grupo recolhido no fim de cada bloco. As mais antigas NÃO DEVEM aparecer em Minhas tarefas (decisão da PO de 2026-12-02).
- **FR-005**: O responsável e quem criou DEVEM poder concluir a tarefa e reabri-la. A reabertura volta a tarefa para A fazer e limpa a data de conclusão (decisão da PO de 2026-12-02).
- **FR-006**: Só o responsável DEVE poder mudar o status entre A fazer e Em andamento.
- **FR-007**: Só quem criou DEVE poder editar o título, a descrição, o prazo e o responsável. O servidor DEVE recusar a tentativa de outra pessoa (decisão da PO de 2026-12-02).
- **FR-008**: A troca de responsável DEVE seguir a regra de colegas da SPEC-035. Escolher a si mesmo DEVE transformar a tarefa em lembrete, e escolher um colega DEVE transformar o lembrete em tarefa (decisão da PO de 2026-12-02).
- **FR-009**: O responsável DEVE poder devolver a tarefa não concluída a quem criou, com motivo obrigatório. A tarefa devolvida fica sem responsável, marcada "Devolvida", com o motivo, até quem criou atribuí-la ou concluí-la (decisão da PO de 2026-12-02). Na devolução, o status volta para A fazer (decisão do Tech Lead de 2026-12-08, no planejamento).
- **FR-010**: Quem criou DEVE poder excluir um lembrete, com confirmação. A tarefa atribuída NÃO DEVE poder ser excluída. A exclusão NÃO DEVE apagar o histórico (decisão da PO de 2026-12-02).
- **FR-011**: Toda alteração desta spec DEVE entrar no histórico da tarefa e na trilha de auditoria, como manda a SPEC-035. Isso vale para status, conclusão, reabertura, edição, troca de responsável, devolução e exclusão.
- **FR-012**: O servidor DEVE recusar a alteração feita sobre uma versão da tarefa que já mudou, e o cliente DEVE mostrar a tarefa atualizada.
### Entidades principais

Esta spec usa a **Tarefa**, o **Lembrete** e o **Registro do histórico** da SPEC-035 e acrescenta:

- **Devolução**: quem devolveu, o motivo, a data e a hora. Marca a tarefa como "Devolvida" até ela ser atribuída de novo ou concluída.

## Critérios de sucesso *(obrigatório)*

### Resultados mensuráveis

- **SC-001**: Minhas tarefas abre em até 2 segundos para um colaborador com até 200 itens não concluídos.
- **SC-002**: O responsável conclui uma tarefa em um toque a partir da lista.
- **SC-003**: Nenhuma edição, mudança de status, devolução ou exclusão feita por quem não tem direito é aceita, verificado nos testes de contrato.
- **SC-004**: 100% das alterações têm o registro no histórico, com o valor anterior e o novo.
- **SC-005**: A data de conclusão é registrada em 100% das tarefas concluídas, o que permite medir o tempo de ciclo das demandas da Visão do Produto.

## Premissas

- As regras de quem vê (SPEC-035, DEC-023, confirmada em 2026-12-04 e registrada no [ADR-047](../../docs/02-arquitetura/adrs/ADR-047-quem-atribui-e-quem-ve-tarefas.md)) valem aqui. A troca de responsável, a devolução e a passagem entre lembrete e tarefa só mudam quem vê pela mesma regra: quem criou e o responsável. Por isso não criam regra nova de permissão.
- O prazo vence no fim do dia quando não tem hora. O fuso de referência fica no `plan.md`.
- Duas regras foram adotadas como premissas e confirmadas pela PO em 2026-12-02:
  - o prazo sem hora vence no fim do dia (FR-003);
  - a alteração sobre uma versão da tarefa que já mudou é recusada (FR-012).
- A exclusão do lembrete pela pessoa é diferente da exclusão automática na inativação (DEC-024 q2) e no fim do prazo de guarda (DEC-024 q1). Nos três casos, o histórico continua guardado até o fim do prazo de guarda.
- Os avisos de conclusão e de devolução para quem criou, e o de atribuição para o novo responsável, ficam para a spec Prazos e avisos.
- A tarefa devolvida, sem responsável, não aparece no Painel da equipe. A spec do painel confirma isso.
- O link para a SPEC-035 só resolve depois do merge dela.
