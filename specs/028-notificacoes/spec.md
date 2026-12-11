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

## Esclarecimentos

### Sessão 2026-12-09

- Q: O CHAT 28.03 mostra o push de solicitação com o título "Nova solicitação de conversa" e o texto "Roberto Lima quer conversar com você", e a DEC-015 q6 fala em "Nova solicitação de conversa de X"; qual texto vale? → A: O do frame: título "Nova solicitação de conversa" e texto "X quer conversar com você". É só redação: continua um push só, na primeira mensagem, com o nome de quem enviou e sem o texto da mensagem. Substitui a redação do push da DEC-015 q6 nesta spec; a decisão no Suricato precisa ser atualizada, e a SPEC-023 precisa acompanhar (revisão dos frames do Figma, 2026-12-09).

## Dependências entre specs

Dependências declaradas neste `spec.md` com specs que ainda não têm merge na `dev`:

- SPEC-023 — Solicitações de conversa e perfil restrito: as regras de Solicitações e de Solicitações Arquivadas que mudam a notificação (história de usuário 5, que "depende de Solicitações (SPEC-023) estar pronta"); nas telas, a aba Solicitações com o contador e o push de solicitação (confirmar na trilha de specs).
- SPEC-025 — Status de entrega e leitura: a leitura que zera o contador de não lidas (confirmar na trilha de specs).
- SPEC-030 — Menções, reações, citações e comandos: a menção direta e o @todos, que notificam mesmo com a conversa silenciada (confirmar na trilha de specs).

## Telas e frames do Figma

Frames da página SPEC 028 — NOTIFICAÇÕES E SILENCIAR, seção Mobile, do arquivo WIREFRAME ([página](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2887-4608)). Os frames trazem os textos e os estados de cada tela; esta spec não copia propriedades visuais.

| Tela | Frames | Estados que se aplicam | Depende de |
| --- | --- | --- | --- |
| Lista e avisos no app | [CHAT 28.01 · Lista de conversas com contadores e silenciadas](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2898-4590), [CHAT 28.02 · Aviso no app, mensagem nova em outra tela](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2898-4753) | Preenchido | SPEC-023, SPEC-025 (confirmar na trilha) |
| Push no celular | [CHAT 28.03 · Push de mensagem, grupo e solicitação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2898-4865), [CHAT 28.04 · Push de menção e @todos em conversa silenciada](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2898-4887) | Preenchido | SPEC-023, SPEC-030 (confirmar na trilha) |
| Silenciar conversa | [CHAT 28.05 · Escolher período](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2898-4951), [CHAT 28.06 · Sucesso](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2898-5093), [CHAT 28.07 · Conversa silenciada, indicação e tirar silêncio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2898-5202) | Inicial, confirmação, sucesso, silenciada | SPEC-030 (confirmar na trilha) |
| Permissão e conexão | [CHAT 28.08 · Notificações desligadas no celular](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2898-5236), [CHAT 28.09 · Lista de conversas sem conexão (último valor)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2898-5396) | Sem permissão, offline | SPEC-023, SPEC-025 (confirmar na trilha) |

Componentes do Design System: Avatar e Button. Componentes do Chat, ainda no arquivo de wireframe: `Chat / Cabeçalho da conversa`, `Chat / Linha de conversa`, `Chat / Campo de escrever`, `Chat / Ícone de conversa` e os ícones `ic/…` (Phosphor Regular).

Sem conexão, os contadores mostram o último valor conhecido e se atualizam ao reconectar (CHAT 28.09).

> **Divergência resolvida:** vale a tela: o push de solicitação tem o título "Nova solicitação de conversa" e o texto "X quer conversar com você" (CHAT 28.03). A regra da DEC-015 q6 não muda: um push só, na primeira mensagem, com o nome de quem enviou e sem o texto da mensagem; só a redação do push passa a ser a do frame.

> **Frame sem requisito:** o CHAT 28.02 propõe um aviso dentro do aplicativo quando chega mensagem e o colaborador está em outra tela (remetente e "Nova mensagem · toque para abrir", sem o texto; o toque abre a conversa). A spec não tem requisito para esse aviso: com o aplicativo aberto, cobre só os contadores da lista (história de usuário 1). A PO decide se entra.

## Cenários de usuário e testes *(obrigatório)*

### História de usuário 1 - Saber que chegou mensagem com o aplicativo aberto (Prioridade: P1)

Com o aplicativo aberto, o colaborador vê, na lista de conversas, quantas mensagens não lidas há em cada conversa e no total.

**Por que esta prioridade**: é a forma mais básica de saber que há algo novo, e não depende de serviço de push.

**Teste independente**: receber três mensagens numa conversa fechada e conferir o contador 3 nela e no total; abrir a conversa e conferir que zera.

**Cenários de aceite**:

1. **Dado** uma conversa fechada, **quando** chegam mensagens novas, **então** a conversa mostra a quantidade de não lidas, e o total do Chat soma todas (CHAT 28.01).
2. **Dado** uma conversa com não lidas, **quando** o colaborador a abre e as mensagens aparecem na tela, **então** o contador dela zera, e o total diminui.
3. **Dado** uma conversa silenciada, **quando** chegam mensagens, **então** o contador dela aumenta, mas ela não soma no total nem alerta (decisão da PO de 2026-11-26, CHAT 28.01).
4. **Dado** uma conversa em Solicitações, **quando** chegam mensagens, **então** o contador aparece em Solicitações, e não na lista principal (CHAT 28.01).

---

### História de usuário 2 - Push com o aplicativo fechado (Prioridade: P1)

Com o aplicativo fechado ou em segundo plano, o colaborador recebe um push no celular quando chega mensagem. O push mostra só quem enviou, sem o texto da mensagem, para nada ficar exposto na tela bloqueada (DEC-006 q2). Tocar no push abre a conversa.

**Por que esta prioridade**: sem push, o Chat não substitui o WhatsApp numa operação de 24 horas (motivo da DEC-006 q2).

**Teste independente**: fechar o aplicativo, receber uma mensagem e conferir o push com o nome do remetente e sem o texto; tocar e conferir que a conversa abre.

**Cenários de aceite**:

1. **Dado** o aplicativo fechado e a permissão de notificação concedida no celular, **quando** chega mensagem numa conversa não silenciada, **então** o colaborador recebe um push com o nome de quem enviou, sem o texto (CHAT 28.03).
2. **Dado** um push de mensagem de grupo, **quando** ele aparece, **então** mostra "Remetente em Nome da conversa", sem o texto da mensagem nem o nome de anexo (DEC-017 q5, CHAT 28.03).
3. **Dado** um push recebido, **quando** o colaborador toca nele, **então** o aplicativo abre na conversa da mensagem, depois do login se a sessão tiver expirado.
4. **Dado** o aplicativo aberto na própria conversa, **quando** chega mensagem nela, **então** não há push.
5. **Dado** que o colaborador negou a permissão de notificação no celular, **quando** chega mensagem, **então** não há push, e o Chat mostra, ao abrir, um aviso de que as notificações estão desligadas, com o caminho para ligá-las (CHAT 28.08).
6. **Dado** um colaborador inativado ou com sessão encerrada, **quando** chega mensagem numa conversa antiga, **então** o aparelho dele não recebe push.

---

### História de usuário 3 - Silenciar uma conversa (Prioridade: P2)

O colaborador silencia uma conversa por 8 horas, 1 semana ou para sempre. A conversa silenciada não gera push nem alerta, exceto quando alguém menciona a pessoa diretamente (@pessoa) (DEC-006 q3) ou usa @todos (DEC-018 q1).

**Por que esta prioridade**: grupos e canais movimentados atrapalham quem está em outro turno; silenciar evita que a pessoa desligue todas as notificações.

**Teste independente**: silenciar um grupo por 8 horas, receber mensagens sem push, receber uma menção com push, e conferir que depois do prazo os pushes voltam.

**Cenários de aceite**:

1. **Dado** uma conversa, **quando** o colaborador escolhe silenciar por 8 horas, 1 semana ou sempre, **então** a conversa fica silenciada pelo período escolhido (CHAT 28.05 e 28.06), com a indicação de silenciada até quando (CHAT 28.07).
2. **Dado** uma conversa silenciada, **quando** chega mensagem comum, **então** não há push.
3. **Dado** uma conversa silenciada, **quando** alguém menciona o colaborador com @pessoa, **então** ele recebe o push (CHAT 28.04).
4. **Dado** uma conversa silenciada, **quando** alguém usa @todos, **então** o colaborador recebe o push, como numa menção direta (DEC-018 q1, CHAT 28.04). Nos canais, só quem pode publicar usa @todos (DEC-008 q1).
5. **Dado** uma conversa silenciada por 8 horas, **quando** o prazo acaba, **então** ela volta a notificar sem ação do colaborador.
6. **Dado** uma conversa silenciada, **quando** o colaborador tira o silêncio ("Ativar avisos", CHAT 28.07), **então** ela volta a notificar na hora.
7. **Dado** o colaborador em dois aparelhos, **quando** ele silencia a conversa em um, **então** ela fica silenciada nos dois.

---

### História de usuário 4 - Notificação de solicitações (Prioridade: P3)

A conversa nova em Solicitações gera um push só, na primeira mensagem, com o título "Nova solicitação de conversa" e o texto "X quer conversar com você", sem o texto da mensagem (CHAT 28.03); as seguintes não notificam até o aceite; Solicitações Arquivadas não notificam (DEC-015 q3 e q6). O comportamento está na SPEC-023, e esta spec só garante que o serviço de notificação o respeita; a redação do push segue o CHAT 28.03 (Esclarecimentos, sessão 2026-12-09).

**Por que esta prioridade**: depende de Solicitações (SPEC-023) estar pronta.

**Teste independente**: o mesmo da história 5 da SPEC-023.

**Cenários de aceite**:

1. **Dado** uma solicitação nova, **quando** chegam três mensagens, **então** quem recebe tem um push só, com o título "Nova solicitação de conversa" e o texto "X quer conversar com você", sem o texto das mensagens (CHAT 28.03).
2. **Dado** uma solicitação arquivada, **quando** chegam mensagens, **então** não há push.

---

### Casos de borda

- Várias mensagens seguidas na mesma conversa: os pushes são agrupados por conversa no celular, sem um alerta sonoro a cada mensagem (decisão da PO de 2026-11-26, CHAT 28.03).
- Mensagem do próprio colaborador enviada de outro aparelho: não gera push para ele.
- Canal geral: quem tem a permissão de publicar notifica todos os participantes, como em qualquer conversa; quem não quer silencia o canal.
- Mensagem apagada antes de o push ser exibido: o push já enviado não é recolhido; ao abrir, aparece "mensagem apagada".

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
