# Especificação da funcionalidade: Notificações e silenciar conversa

**Branch da spec**: `feat/SPEC-028-notificacoes`

**Tarefa no Suricato**: SPEC-028 — Notificações e silenciar conversa

**Criada em**: 2026-11-24

**Entrada**: descrição de quem pediu: "Funcionalidade 'Notificações', com 'Silenciar conversa', do quadro 'Chat - Mapa Mental' do Suricato. Decisões DEC-006 q2 e q3, DEC-008 q1 e DEC-015 q6."

**Módulo**: Chat (sigla `CHAT`, conforme a DEC-009).

## Referências do acervo

- [Decisões do Suricato](https://suricatotask.lovable.app/decisoes):
  - **DEC-006 q2** — push no aplicativo também com o app fechado; o push mostra só o remetente, sem o texto da mensagem. O push envolve FCM/APNs e deve virar ADR.
  - **DEC-006 q3** — silenciar vale por 8 horas, 1 semana ou sempre; menção direta (@pessoa) notifica mesmo com a conversa silenciada.
  - **DEC-008 q1** — quem pode usar @todos (grupos: qualquer participante; canais: só quem publica).
  - **DEC-015 q6** — conversa em Solicitações gera um push só; Solicitações Arquivadas não notifica (DEC-015 q3).
- [SPEC-023 — Solicitações de conversa e perfil restrito](../023-solicitacoes-e-perfil-restrito/spec.md) e [SPEC-030 — Menções, reações, citações e comandos](../030-mencoes-e-reacoes/spec.md): as regras de solicitação e de menção que mudam a notificação.
- [Visão do Produto do SURA](../../docs/01-produto/visao-e-estrategia/visao-do-produto.md): a operação é 24 horas, e as equipes dos hotéis usam o celular.

## Cenários de usuário e testes *(obrigatório)*

### História de usuário 1 - Saber que chegou mensagem com o aplicativo aberto (Prioridade: P1)

Com o aplicativo aberto, o colaborador vê, na lista de conversas, quantas mensagens não lidas há em cada conversa e no total.

**Por que esta prioridade**: é a forma mais básica de saber que há algo novo, e não depende de serviço de push.

**Teste independente**: receber três mensagens numa conversa fechada e conferir o contador 3 nela e no total; abrir a conversa e conferir que zera.

**Cenários de aceite**:

1. **Dado** uma conversa fechada, **quando** chegam mensagens novas, **então** a conversa mostra a quantidade de não lidas, e o total do Chat soma todas.
2. **Dado** uma conversa com não lidas, **quando** o colaborador a abre e as mensagens aparecem na tela, **então** o contador dela zera, e o total diminui.
3. **Dado** uma conversa silenciada, **quando** chegam mensagens, **então** o contador dela aumenta, mas ela não soma no total nem alerta (decisão da PO de 2026-11-26).
4. **Dado** uma conversa em Solicitações, **quando** chegam mensagens, **então** o contador aparece em Solicitações, e não na lista principal.

---

### História de usuário 2 - Push com o aplicativo fechado (Prioridade: P1)

Com o aplicativo fechado ou em segundo plano, o colaborador recebe um push no celular quando chega mensagem. O push mostra só quem enviou, sem o texto da mensagem, para nada ficar exposto na tela bloqueada (DEC-006 q2). Tocar no push abre a conversa.

**Por que esta prioridade**: sem push, o Chat não substitui o WhatsApp numa operação de 24 horas (motivo da DEC-006 q2).

**Teste independente**: fechar o aplicativo, receber uma mensagem e conferir o push com o nome do remetente e sem o texto; tocar e conferir que a conversa abre.

**Cenários de aceite**:

1. **Dado** o aplicativo fechado e a permissão de notificação concedida no celular, **quando** chega mensagem numa conversa não silenciada, **então** o colaborador recebe um push com o nome de quem enviou, sem o texto.
2. **Dado** um push de mensagem de grupo, **quando** ele aparece, **então** mostra "Remetente em Nome da conversa", sem o texto da mensagem nem o nome de anexo (DEC-017 q5).
3. **Dado** um push recebido, **quando** o colaborador toca nele, **então** o aplicativo abre na conversa da mensagem, depois do login se a sessão tiver expirado.
4. **Dado** o aplicativo aberto na própria conversa, **quando** chega mensagem nela, **então** não há push.
5. **Dado** que o colaborador negou a permissão de notificação no celular, **quando** chega mensagem, **então** não há push, e o Chat mostra, ao abrir, um aviso de que as notificações estão desligadas, com o caminho para ligá-las.
6. **Dado** um colaborador inativado ou com sessão encerrada, **quando** chega mensagem numa conversa antiga, **então** o aparelho dele não recebe push.

---

### História de usuário 3 - Silenciar uma conversa (Prioridade: P2)

O colaborador silencia uma conversa por 8 horas, 1 semana ou para sempre. A conversa silenciada não gera push nem alerta, exceto quando alguém menciona a pessoa diretamente (@pessoa) (DEC-006 q3) ou usa @todos (DEC-018 q1).

**Por que esta prioridade**: grupos e canais movimentados atrapalham quem está em outro turno; silenciar evita que a pessoa desligue todas as notificações.

**Teste independente**: silenciar um grupo por 8 horas, receber mensagens sem push, receber uma menção com push, e conferir que depois do prazo os pushes voltam.

**Cenários de aceite**:

1. **Dado** uma conversa, **quando** o colaborador escolhe silenciar por 8 horas, 1 semana ou sempre, **então** a conversa fica silenciada pelo período escolhido, com a indicação de silenciada.
2. **Dado** uma conversa silenciada, **quando** chega mensagem comum, **então** não há push.
3. **Dado** uma conversa silenciada, **quando** alguém menciona o colaborador com @pessoa, **então** ele recebe o push.
4. **Dado** uma conversa silenciada, **quando** alguém usa @todos, **então** o colaborador recebe o push, como numa menção direta (DEC-018 q1). Nos canais, só quem pode publicar usa @todos (DEC-008 q1).
5. **Dado** uma conversa silenciada por 8 horas, **quando** o prazo acaba, **então** ela volta a notificar sem ação do colaborador.
6. **Dado** uma conversa silenciada, **quando** o colaborador tira o silêncio, **então** ela volta a notificar na hora.
7. **Dado** o colaborador em dois aparelhos, **quando** ele silencia a conversa em um, **então** ela fica silenciada nos dois.

---

### História de usuário 4 - Notificação de solicitações (Prioridade: P3)

A conversa nova em Solicitações gera um push só, "Nova solicitação de conversa de X", na primeira mensagem; as seguintes não notificam até o aceite; Solicitações Arquivadas não notificam (DEC-015 q3 e q6). O comportamento está na SPEC-023, e esta spec só garante que o serviço de notificação o respeita.

**Por que esta prioridade**: depende de Solicitações (SPEC-023) estar pronta.

**Teste independente**: o mesmo da história 5 da SPEC-023.

**Cenários de aceite**:

1. **Dado** uma solicitação nova, **quando** chegam três mensagens, **então** quem recebe tem um push só.
2. **Dado** uma solicitação arquivada, **quando** chegam mensagens, **então** não há push.

---

### Casos de borda

- Várias mensagens seguidas na mesma conversa: os pushes são agrupados por conversa no celular, sem um alerta sonoro a cada mensagem (decisão da PO de 2026-11-26).
- Mensagem do próprio colaborador enviada de outro aparelho: não gera push para ele.
- Canal geral: quem tem a permissão de publicar notifica todos os participantes, como em qualquer conversa; quem não quer silencia o canal.
- Mensagem apagada antes de o push ser exibido: o push já enviado não é recolhido; ao abrir, aparece "mensagem apagada".

### Estados das telas

Frames no Figma (arquivo WIREFRAME, página **SPEC 028 — NOTIFICAÇÕES E SILENCIAR**, [seção Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2887-4610)), atualizados em 2026-12-01, um por estado, com o código `CHAT 28.NN` no nome. Componentes do Design System: Avatar e Button. Componentes do Chat, ainda no arquivo de wireframe: `Chat / Cabeçalho da conversa`, `Chat / Linha de conversa`, `Chat / Campo de escrever`, `Chat / Ícone de conversa` e os ícones `ic/…` (Phosphor Regular).

| Tela | Estado | Comportamento | Frame |
| --- | --- | --- | --- |
| Lista de conversas | Preenchido | Contador de não lidas por conversa e total; indicação de silenciada | [28.01](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2898-4590) |
| Aviso no app (aplicativo aberto em outra tela) | Preenchido | Proposta da UX/UI: aviso com o remetente e a conversa, sem o texto; toque abre a conversa | [28.02](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2898-4753) |
| Push no celular | Preenchido | Nome do remetente, sem o texto; toque abre a conversa | [28.03](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2898-4865), [28.04](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2898-4887) |
| Silenciar conversa | Inicial, confirmação e sucesso | Opções 8 horas, 1 semana e sempre; confirmação do período escolhido | [28.05](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2898-4951), [28.06](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2898-5093) |
| Conversa silenciada | Preenchido | Indicação de silenciada até quando, com opção de tirar o silêncio | [28.07](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2898-5202) |
| Notificações desligadas no celular | Sem permissão | Aviso no Chat com o caminho para ligar | [28.08](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2898-5236) |
| Qualquer tela | Offline | Os contadores mostram o último valor conhecido e atualizam ao reconectar | [28.09](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2898-5396) |

## Requisitos *(obrigatório)*

### Requisitos funcionais

- **FR-001**: O sistema DEVE manter, para cada colaborador, a quantidade de mensagens não lidas por conversa e o total.
- **FR-002**: O sistema DEVE enviar push ao celular do colaborador quando chega mensagem numa conversa não silenciada e o aplicativo não está aberto nela (DEC-006 q2).
- **FR-003**: O push NÃO DEVE conter o texto da mensagem nem o nome de anexo (DEC-006 q2).
- **FR-004**: O colaborador DEVE poder silenciar uma conversa por 8 horas, 1 semana ou sempre, e tirar o silêncio a qualquer momento (DEC-006 q3).
- **FR-005**: A menção direta @pessoa (DEC-006 q3) e o @todos (DEC-018 q1) DEVEM gerar push mesmo com a conversa silenciada.
- **FR-005a**: O push de grupo ou canal DEVE mostrar "Remetente em Nome da conversa" (DEC-017 q5).
- **FR-006**: O sistema DEVE respeitar as regras de notificação de Solicitações e de Solicitações Arquivadas (DEC-015 q3 e q6).
- **FR-007**: O sistema NÃO DEVE enviar push a colaborador inativado nem a aparelho cuja sessão terminou.
- **FR-008**: O silêncio e os contadores DEVEM valer em todos os aparelhos do colaborador.

### Entidades principais

- **Preferência de silêncio**: para um colaborador e uma conversa, até quando ela está silenciada (ou sempre).
- **Aparelho para push**: o vínculo entre o aparelho do colaborador e o serviço de push, ligado à sessão.
- **Contador de não lidas**: por colaborador e conversa.

## Critérios de sucesso *(obrigatório)*

### Resultados mensuráveis

- **SC-001**: Em 95% dos casos, o push chega ao celular em até 10 segundos depois do envio da mensagem.
- **SC-002**: Nenhum push contém o texto da mensagem, verificado nos testes de contrato.
- **SC-003**: Nenhuma conversa silenciada gera push sem menção direta ou @todos durante o período escolhido.

## Premissas

- O push usa os serviços de notificação dos sistemas do celular (FCM e APNs), o que gera dependência de fornecedor e deve virar ADR antes do código, conforme a própria DEC-006 q2.
- O registro do aparelho para push e o fim dele ao sair do aplicativo ficam no `plan.md`, seguindo o [ADR-005 — Ciclo de vida dos tokens e sessões](../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md).
- As notificações por e-mail estão fora do Chat, porque o SURA não funciona como serviço de e-mail ([Visão do Produto do SURA](../../docs/01-produto/visao-e-estrategia/visao-do-produto.md)).
- A leitura que zera o contador é a da [SPEC-025](../025-status-de-entrega-e-leitura/spec.md).
