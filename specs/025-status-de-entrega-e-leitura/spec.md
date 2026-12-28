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

## Dependências entre specs

Specs ainda sem merge na `dev` que este `spec.md` declara como dependência (Referências do acervo e Premissas):

- SPEC-024 — Envio e recebimento de mensagens em tempo real: o envio e a confirmação do servidor, que esta spec acompanha com o status, e o "não enviada" do CHAT 25.02 (confirmar na trilha de specs).
- SPEC-023 — Solicitações de conversa e perfil restrito: o estado de solicitação que limita o status a "entregue" (CHAT 25.09) (confirmar na trilha de specs).

## Telas e frames do Figma

Frames da página SPEC 025 — STATUS DE ENTREGA E LEITURA, seção Mobile, do arquivo WIREFRAME ([página](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2887-4599)). Os frames trazem os textos e os estados de cada tela; esta spec não copia propriedades visuais.

| Tela | Frames | Estados que se aplicam | Depende de |
| --- | --- | --- | --- |
| Conversa 1 pra 1 | [CHAT 25.01 · Enviada, entregue e lida](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2895-4727), [CHAT 25.02 · Mensagem enviada com erro](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2895-4818), [CHAT 25.03 · Status sem conexão (último conhecido)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2895-4925) | Preenchido, erro, offline | SPEC-024 (confirmar na trilha) |
| Grupo, leitura por participante | [CHAT 25.04 · Status e resumo de leitura no grupo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2895-5025), [CHAT 25.05 · Informações da mensagem preenchida](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2895-5058), [CHAT 25.06 · Informações da mensagem carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2895-5141), [CHAT 25.07 · Ações em mensagem de outra pessoa, sem "Informações"](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2895-5260) | Carregamento, preenchido, sem permissão | SPEC-024 (confirmar na trilha) |
| Canais e Solicitações | [CHAT 25.08 · Canal sem indicador de entrega e leitura](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2895-5389), [CHAT 25.09 · Conversa ainda em Solicitações, autor vê só "Entregue"](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2895-5484) | Preenchido | SPEC-024, SPEC-023 (confirmar na trilha) |
| Informações da mensagem, erro e sem conexão | [CHAT 25.10 · Erro ao carregar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3257-42249), [CHAT 25.11 · Sem conexão, lista já carregada](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3257-42329), [CHAT 25.12 · Sem conexão, ainda não carregou](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3257-42403) | Erro, offline | SPEC-024 (confirmar na trilha) |

Componentes do Design System: Avatar. Componentes do Chat, ainda no arquivo de wireframe: `Chat / Cabeçalho da conversa`, `Chat / Balão de mensagem`, `Chat / Campo de escrever`, `Chat / Ícone de conversa` e os ícones `ic/…` (Phosphor Regular).

Sem conexão, o status mostrado é o último conhecido e se atualiza ao reconectar, na conversa (CHAT 25.03) e em "Informações da mensagem" (CHAT 25.11). O CHAT 25.07 mostra também reações e respostas, que são de outras specs; aqui vale só a ausência de "Informações da mensagem" na mensagem de outra pessoa.

> **Telas a desenhar:** em "Informações da mensagem", o participante a quem a mensagem ainda não foi entregue e o participante que saiu do grupo antes de ler, com a indicação de que saiu (casos de borda), não têm frame: o CHAT 25.05 mostra só "Lida por" e "Entregue a". A UX/UI desenha.

> **Frame sem requisito:** o CHAT 25.04 mostra, abaixo da mensagem do autor no grupo, o resumo "Lida por 2 de 3 · toque para ver", que abre "Informações da mensagem". A spec define só o status resumido (cenário 4 da história de usuário 2 e FR-008) e não cobre a contagem de leitores nem o toque nesse resumo. A PO decide se entra.

## Cenários de usuário e testes *(obrigatório)*

### História de usuário 1 - Status da mensagem na conversa 1 pra 1 (Prioridade: P1)

O autor vê em cada mensagem que enviou se ela foi enviada (o servidor recebeu), entregue (chegou ao aparelho de quem recebe) ou lida (quem recebe abriu a conversa e viu a mensagem).

**Por que esta prioridade**: saber que o recado chegou e foi lido evita cobranças e retrabalho, e a conversa 1 pra 1 é o uso mais comum.

**Teste independente**: enviar uma mensagem a um colega com o aplicativo fechado, conferir "enviada"; ele abre o aplicativo, conferir "entregue"; ele abre a conversa, conferir "lida".

**Cenários de aceite**:

1. **Dado** uma mensagem que o servidor confirmou, **quando** o autor olha a conversa, **então** a mensagem aparece como enviada (CHAT 25.01).
2. **Dado** uma mensagem enviada, **quando** ela chega a pelo menos um aparelho de quem recebe, **então** passa a entregue (CHAT 25.01).
3. **Dado** uma mensagem entregue, **quando** quem recebe abre a conversa e a mensagem aparece na tela dele, **então** passa a lida, e o autor vê a mudança sem atualizar a tela (CHAT 25.01).
4. **Dado** uma mensagem ainda não confirmada pelo servidor, **quando** o autor olha a conversa, **então** ela aparece como em envio ou não enviada, conforme a SPEC-024 (CHAT 25.02).
5. **Dado** várias mensagens não lidas, **quando** quem recebe abre a conversa, **então** todas as que aparecem na tela passam a lidas de uma vez.

---

### História de usuário 2 - Leitura por participante nos grupos (Prioridade: P2)

Num grupo, o autor abre "informações da mensagem" e vê quem já recebeu e quem já leu, participante por participante (DEC-006 q1).

**Por que esta prioridade**: nos grupos de operação, saber quem leu um aviso ajuda a cobrar quem faltou, mas depende da história 1 pronta.

**Teste independente**: num grupo de quatro pessoas, duas leem a mensagem; o autor abre as informações e vê duas como lidas e duas como entregues ou não entregues.

**Cenários de aceite**:

1. **Dado** uma mensagem num grupo, **quando** o autor abre "informações da mensagem", **então** vê cada participante com a situação dele: entregue, lida e quando (CHAT 25.05; enquanto carrega, CHAT 25.06; na falha, CHAT 25.10 com "Tentar de novo").
2. **Dado** uma mensagem num grupo, **quando** um participante lê, **então** a informação dele é atualizada.
3. **Dado** uma mensagem num grupo, **quando** quem não é o autor tenta abrir "informações da mensagem", **então** a opção não aparece (CHAT 25.07), e o servidor recusa a tentativa feita direto na API: só o autor vê quem leu (decisão da PO de 2026-11-26).
4. **Dado** uma mensagem num grupo, **quando** o autor olha a conversa, **então** o status resumido é "lida" só quando todos os participantes leram e, antes disso, "entregue" quando chegou a todos (decisão da PO de 2026-11-26, CHAT 25.04).
5. **Dado** um participante que entrou no grupo depois da mensagem, **quando** o autor abre as informações, **então** esse participante não aparece na lista daquela mensagem.

---

### História de usuário 3 - Sem leitura nos canais e em Solicitações (Prioridade: P2)

Nos canais, como o geral, com centenas de pessoas, não há indicador de leitura (DEC-006 q1). Enquanto a conversa está em Solicitações, quem enviou vê só "entregue" (DEC-015 q6).

**Por que esta prioridade**: são regras decididas que limitam a história 1; sem elas, o servidor faria um trabalho inútil nos canais e pressionaria quem recebe uma solicitação.

**Teste independente**: publicar no canal geral e conferir que não há status de leitura; enviar uma solicitação, quem recebe a abre sem aceitar, e o autor continua vendo "entregue".

**Cenários de aceite**:

1. **Dado** uma mensagem num canal, **quando** o autor olha a mensagem, **então** não há indicador de entrega por participante nem de leitura, nem "informações da mensagem" com leitura (CHAT 25.08).
2. **Dado** uma conversa em Solicitações, **quando** quem recebe abre a solicitação sem aceitar, **então** o autor continua vendo "entregue" (CHAT 25.09).
3. **Dado** uma solicitação aceita, **quando** quem recebe lê as mensagens, **então** o autor passa a ver "lida", inclusive nas mensagens anteriores ao aceite que já estavam na tela.

---

### Casos de borda

- Quem recebe está inativado: as mensagens novas não são entregues, porque ninguém inicia conversa com inativado (DEC-007 q2); as antigas mantêm o último status.
- Quem recebe lê num aparelho e o outro aparelho ainda não recebeu: a mensagem já conta como lida.
- Mensagem apagada ou removida pela moderação: o status deixa de aparecer, conforme a [SPEC-031](../031-edicao-e-exclusao-de-mensagens/spec.md).
- Participante que saiu do grupo antes de ler: aparece como não lida na lista daquela mensagem, com a indicação de que saiu.
- Não há opção de desligar a confirmação de leitura no MVP, e o quadro não traz essa funcionalidade.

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
