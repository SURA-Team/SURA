# Especificação da funcionalidade: Status de envio, entrega e leitura

**Branch da spec**: `feat/SPEC-025-status-de-entrega-e-leitura`

**Tarefa no Suricato**: SPEC-025 — Status de envio, entrega e leitura

**Criada em**: 2026-11-24

**Entrada**: descrição de quem pediu: "Funcionalidade 'Status de envio, entrega e leitura' do quadro 'Chat - Mapa Mental' do Suricato, com as decisões DEC-006 q1 e DEC-015 q6."

**Módulo**: Chat (sigla `CHAT`, conforme a DEC-009).

## Referências do acervo

- [Decisões do Suricato](https://suricatotask.lovable.app/decisoes):
  - **DEC-006 q1** — em grupos, a leitura aparece por participante, em "informações da mensagem"; em canais, não há indicador de leitura.
  - **DEC-015 q6** — enquanto a conversa está em Solicitações, quem envia vê só "entregue", e a leitura aparece depois que a conversa é aceita.
- [SPEC-024 — Envio e recebimento de mensagens em tempo real](../024-mensagens-em-tempo-real/spec.md): o envio da mensagem, que esta spec acompanha com o status.
- [SPEC-023 — Solicitações de conversa e perfil restrito](../023-solicitacoes-e-perfil-restrito/spec.md): o estado de solicitação que limita o status a "entregue".
- [Pesquisa de dores operacionais e comunicação](../../docs/01-produto/discovery-e-pesquisas/pesquisa-de-dores-operacionais-e-comunicacao.md), seção 4.5: 14,6% citam demora ou falta de retorno.

## Cenários de usuário e testes *(obrigatório)*

### História de usuário 1 - Status da mensagem na conversa 1 pra 1 (Prioridade: P1)

O autor vê em cada mensagem que enviou se ela foi enviada (o servidor recebeu), entregue (chegou ao aparelho de quem recebe) ou lida (quem recebe abriu a conversa e viu a mensagem).

**Por que esta prioridade**: saber que o recado chegou e foi lido evita cobranças e retrabalho, e a conversa 1 pra 1 é o uso mais comum.

**Teste independente**: enviar uma mensagem a um colega com o aplicativo fechado, conferir "enviada"; ele abre o aplicativo, conferir "entregue"; ele abre a conversa, conferir "lida".

**Cenários de aceite**:

1. **Dado** uma mensagem que o servidor confirmou, **quando** o autor olha a conversa, **então** a mensagem aparece como enviada.
2. **Dado** uma mensagem enviada, **quando** ela chega a pelo menos um aparelho de quem recebe, **então** passa a entregue.
3. **Dado** uma mensagem entregue, **quando** quem recebe abre a conversa e a mensagem aparece na tela dele, **então** passa a lida, e o autor vê a mudança sem atualizar a tela.
4. **Dado** uma mensagem ainda não confirmada pelo servidor, **quando** o autor olha a conversa, **então** ela aparece como em envio ou não enviada, conforme a SPEC-024.
5. **Dado** várias mensagens não lidas, **quando** quem recebe abre a conversa, **então** todas as que aparecem na tela passam a lidas de uma vez.

---

### História de usuário 2 - Leitura por participante nos grupos (Prioridade: P2)

Num grupo, o autor abre "informações da mensagem" e vê quem já recebeu e quem já leu, participante por participante (DEC-006 q1).

**Por que esta prioridade**: nos grupos de operação, saber quem leu um aviso ajuda a cobrar quem faltou, mas depende da história 1 pronta.

**Teste independente**: num grupo de quatro pessoas, duas leem a mensagem; o autor abre as informações e vê duas como lidas e duas como entregues ou não entregues.

**Cenários de aceite**:

1. **Dado** uma mensagem num grupo, **quando** o autor abre "informações da mensagem", **então** vê cada participante com a situação dele: entregue, lida e quando.
2. **Dado** uma mensagem num grupo, **quando** um participante lê, **então** a informação dele é atualizada.
3. **Dado** uma mensagem num grupo, **quando** quem não é o autor tenta abrir "informações da mensagem", **então** a opção não aparece, e o servidor recusa a tentativa feita direto na API: só o autor vê quem leu (decisão da PO de 2026-11-26).
4. **Dado** uma mensagem num grupo, **quando** o autor olha a conversa, **então** o status resumido é "lida" só quando todos os participantes leram e, antes disso, "entregue" quando chegou a todos (decisão da PO de 2026-11-26).
5. **Dado** um participante que entrou no grupo depois da mensagem, **quando** o autor abre as informações, **então** esse participante não aparece na lista daquela mensagem.

---

### História de usuário 3 - Sem leitura nos canais e em Solicitações (Prioridade: P2)

Nos canais, como o geral, com centenas de pessoas, não há indicador de leitura (DEC-006 q1). Enquanto a conversa está em Solicitações, quem enviou vê só "entregue" (DEC-015 q6).

**Por que esta prioridade**: são regras decididas que limitam a história 1; sem elas, o servidor faria um trabalho inútil nos canais e pressionaria quem recebe uma solicitação.

**Teste independente**: publicar no canal geral e conferir que não há status de leitura; enviar uma solicitação, quem recebe a abre sem aceitar, e o autor continua vendo "entregue".

**Cenários de aceite**:

1. **Dado** uma mensagem num canal, **quando** o autor olha a mensagem, **então** não há indicador de entrega por participante nem de leitura, nem "informações da mensagem" com leitura.
2. **Dado** uma conversa em Solicitações, **quando** quem recebe abre a solicitação sem aceitar, **então** o autor continua vendo "entregue".
3. **Dado** uma solicitação aceita, **quando** quem recebe lê as mensagens, **então** o autor passa a ver "lida", inclusive nas mensagens anteriores ao aceite que já estavam na tela.

---

### Casos de borda

- Quem recebe está inativado: as mensagens novas não são entregues, porque ninguém inicia conversa com inativado (DEC-007 q2); as antigas mantêm o último status.
- Quem recebe lê num aparelho e o outro aparelho ainda não recebeu: a mensagem já conta como lida.
- Mensagem apagada ou removida pela moderação: o status deixa de aparecer, conforme a [SPEC-031](../031-edicao-e-exclusao-de-mensagens/spec.md).
- Participante que saiu do grupo antes de ler: aparece como não lida na lista daquela mensagem, com a indicação de que saiu.
- Não há opção de desligar a confirmação de leitura no MVP, e o quadro não traz essa funcionalidade.

### Estados das telas

Frames no Figma (arquivo WIREFRAME, página **SPEC 025 — STATUS DE ENTREGA E LEITURA**, [seção Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2887-4601)), atualizados em 2026-12-01, um por estado, com o código `CHAT 25.NN` no nome. Componentes do Design System: Avatar. Componentes do Chat, ainda no arquivo de wireframe: `Chat / Cabeçalho da conversa`, `Chat / Balão de mensagem`, `Chat / Campo de escrever`, `Chat / Ícone de conversa` e os ícones `ic/…` (Phosphor Regular).

| Tela | Estado | Comportamento | Frame |
| --- | --- | --- | --- |
| Mensagem enviada (1 pra 1 e grupo) | Preenchido | Indicador de enviada, entregue ou lida junto à mensagem do autor | [25.01](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2895-4727), [25.04](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2895-5025) |
| Mensagem enviada | Erro | Não enviada, conforme a SPEC-024 | [25.02](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2895-4818) |
| Informações da mensagem (grupo) | Carregamento e preenchido | Lista de participantes com entregue, lida e horário | [25.06](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2895-5141), [25.05](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2895-5058) |
| Informações da mensagem | Sem permissão | Não disponível em canais; nos grupos, só para o autor da mensagem | [25.07](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2895-5260) |
| Mensagem num canal | Preenchido | Sem indicador de entrega e de leitura | [25.08](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2895-5389) |
| Solicitação | Preenchido | Autor vê só "entregue" até o aceite | [25.09](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2895-5484) |
| Qualquer tela | Offline | O status mostrado é o último conhecido e atualiza ao reconectar | [25.03](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2895-4925) |

## Requisitos *(obrigatório)*

### Requisitos funcionais

- **FR-001**: O sistema DEVE registrar, para cada mensagem e cada destinatário, quando ela foi entregue e quando foi lida, exceto nos canais.
- **FR-002**: O autor DEVE ver o status enviada, entregue ou lida de cada mensagem nas conversas 1 pra 1 e nos grupos, atualizado sem atualizar a tela.
- **FR-003**: Nos grupos, o sistema DEVE mostrar a leitura por participante em "informações da mensagem" (DEC-006 q1).
- **FR-004**: Nos canais, o sistema NÃO DEVE registrar nem mostrar leitura (DEC-006 q1).
- **FR-005**: Enquanto a conversa está em Solicitações para quem recebe, o sistema DEVE mostrar ao autor só "entregue" (DEC-015 q6).
- **FR-006**: A mensagem DEVE passar a lida só quando aparece na tela de quem recebe, e não ao chegar ao aparelho.
- **FR-007**: O servidor DEVE mostrar a leitura por participante só ao autor da mensagem.
- **FR-008**: Nos grupos, o status resumido DEVE ser "lida" só quando todos os participantes leram.

### Entidades principais

- **Recibo da mensagem**: para uma mensagem e um destinatário, a data e hora de entrega e a de leitura.

## Critérios de sucesso *(obrigatório)*

### Resultados mensuráveis

- **SC-001**: Em 95% dos casos, o autor vê a mudança para lida em até 3 segundos depois de quem recebe abrir a conversa.
- **SC-002**: Nenhum indicador de leitura aparece em canais nem em conversas ainda em Solicitações.
- **SC-003**: Num grupo de 50 participantes, "informações da mensagem" abre em até 2 segundos.

## Premissas

- O envio e a confirmação do servidor são os da SPEC-024; esta spec só acrescenta entregue e lida.
- A lista de não lidas por conversa e o contador ficam na [SPEC-028](../028-notificacoes/spec.md).
- O formato dos recibos no contrato do WebSocket fica no `plan.md`.
