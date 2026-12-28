# Especificação da funcionalidade: Menções, reações, citações e comandos

**Branch da spec**: `feat/SPEC-030-mencoes-e-reacoes`

**Tarefa no Suricato**: SPEC-030 — Menções, reações, citações e comandos

**Criada em**: 2026-11-24

**Entrada**: descrição de quem pediu: "Funcionalidade 'Menções e reações' do quadro 'Chat - Mapa Mental' do Suricato: emoji, figurinhas, citação (@pessoa e @todos, respostas em thread e citação de mensagens) e comandos (criação de tarefas). 'Formatações automáticas' está em laranja e fica fora. Decisão da PO de 2026-11-24: a tarefa é criada pela ação na mensagem e pelo comando /tarefa."

**Módulo**: Chat (sigla `CHAT`, conforme a DEC-009).

## Referências do acervo

- [Decisões do Suricato](https://suricatotask.lovable.app/decisoes):
  - **DEC-008 q1** — em grupos, qualquer participante usa @todos; em canais, só quem pode publicar.
  - **DEC-008 q3** — pacote fixo de figurinhas do SURA no MVP; envio pelos usuários fica para depois.
  - **DEC-003 q2** — no canal geral, quem não publica lê e reage.
  - **DEC-006 q3** — a menção direta @pessoa notifica mesmo com a conversa silenciada.
  - **DEC-034 q1** — os cenários da SPEC-035 que descrevem comportamento do Chat passam para a história 5 desta spec: o comando /tarefa (3.2), o aviso na conversa (3.4), o link da origem (3.5 e 3.6) e a mensagem de origem apagada (3.7), com o FR-010, o FR-011 e o SC-003 de lá e os estados da origem da tarefa (frames 35.17 a 35.19).
- **Decisão da PO de 2026-11-24**, registrada nesta spec e no PR: criar tarefa a partir do Chat pela ação na mensagem e pelo comando /tarefa.
- [SPEC-024 — Envio e recebimento de mensagens em tempo real](../024-mensagens-em-tempo-real/spec.md) e [SPEC-028 — Notificações e silenciar conversa](../028-notificacoes/spec.md).
- Módulo de Gerenciamento de Tarefas: a [SPEC-035 — Criar e atribuir tarefa](../035-criar-e-atribuir-tarefa/spec.md) (PR #177) traz o formulário de criação, a origem no Chat e o contrato. A criação de tarefa depende dela.
- [SPEC-031 — Edição e exclusão de mensagens](../031-edicao-e-exclusao-de-mensagens/spec.md): os avisos "mensagem apagada" e "removida pela moderação".

## Dependências entre specs

Dependências declaradas neste `spec.md` com specs que ainda não têm merge na `dev`:

- SPEC-024 — Envio e recebimento de mensagens em tempo real: as mensagens em que se reage, menciona, cita e responde, e o envio pelo campo de escrever (confirmar na trilha de specs).
- SPEC-028 — Notificações e silenciar conversa: a notificação de cada caso, inclusive a menção e o @todos que furam o silêncio (confirmar na trilha de specs).
- SPEC-031 — Edição e exclusão de mensagens: os avisos "mensagem apagada" e "removida pela moderação", na citação e na origem da tarefa; o cenário 6 da história 5 depende dela (confirmar na trilha de specs).
- SPEC-035 — Criar e atribuir tarefa (PR #177): o formulário de criação, a origem no Chat e o contrato do Gerenciamento de Tarefas; a história 5 fica bloqueada até o merge dela (confirmar na trilha de specs).
- SPEC-023 — Solicitações de conversa e perfil restrito: a menção a pessoa de perfil restrito que participa do grupo segue a regra dela (confirmar na trilha de specs).

## Telas e frames do Figma

Frames da página SPEC 030 — MENÇÕES, REAÇÕES, CITAÇÕES E COMANDOS, seção Mobile, do arquivo WIREFRAME ([página](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2887-4614)). Os frames trazem os textos e os estados de cada tela; esta spec não copia propriedades visuais. A origem da tarefa no detalhe da tarefa usa frames da página da SPEC-035 (DEC-034), citados de propósito.

| Tela | Frames | Estados que se aplicam | Depende de |
| --- | --- | --- | --- |
| Ações e reações | [CHAT 30.01 · Ações da mensagem](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2900-4651), [CHAT 30.02 · Seletor de emojis](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2900-4807), [CHAT 30.03 · Figurinhas do SURA](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2900-4975), [CHAT 30.04 · Quem reagiu](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2900-5129), [CHAT 30.05 · Mensagem com reações](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2900-5271), [CHAT 30.22 · Figurinha enviada](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3810-1750), [Pacote de figurinhas do S.U.R.A.](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3810-1551) | Inicial, preenchido | SPEC-024 (confirmar na trilha) |
| Menções | [CHAT 30.06 · Sugestão de menção, preenchida](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2900-5381), [CHAT 30.07 · Sugestão de menção, vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2900-5481), [CHAT 30.08 · Menção e @todos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2900-5584), [CHAT 30.09 · Canal sem @todos para quem não publica](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2900-5696) | Preenchido, vazio, sem permissão (@todos no canal) | SPEC-024, SPEC-028 (confirmar na trilha) |
| Resposta com citação | [CHAT 30.10 · Escrevendo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2900-5798), [CHAT 30.11 · Enviada e citação de mensagem apagada](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2900-5911) | Preenchido, mensagem apagada | SPEC-024, SPEC-031 (confirmar na trilha) |
| Thread ("tópico" nos frames) | [CHAT 30.12 · Thread preenchida](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2901-5264), [CHAT 30.13 · Thread vazia](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2901-5342), [CHAT 30.14 · Thread carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2901-5425), [CHAT 30.15 · Contagem de respostas](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2901-5523) | Carregamento, vazio, preenchido | SPEC-024, SPEC-028 (confirmar na trilha) |
| Criar tarefa e comandos | [CHAT 30.16 · Formulário](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2901-5556), [CHAT 30.17 · Sucesso](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2901-5711), [CHAT 30.18 · Erro](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2901-5750), [CHAT 30.19 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2901-5860), [CHAT 30.20 · Comando /tarefa](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2901-5922) | Preenchido, sucesso, erro, sem permissão | SPEC-035 (confirmar na trilha) |
| Origem da tarefa (página da SPEC-035) | [TAR 35.17 · Origem sem acesso à conversa](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2979-5598), [TAR 35.18 · Origem com mensagem apagada](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2979-5717), [TAR 35.19 · Origem removida pela moderação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2979-5829) | Sem permissão ("Mensagem do Chat", sem link e sem conteúdo), mensagem apagada, removida pela moderação | SPEC-031, SPEC-035 (confirmar na trilha) |
| Sem conexão | [CHAT 30.21 · Ações da mensagem sem conexão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2901-6017) | Offline (reagir, mencionar e criar tarefa indisponíveis até reconectar) | SPEC-024 (confirmar na trilha) |

Componentes do Design System: Avatar e Button. Componentes do Chat, ainda no arquivo de wireframe: `Chat / Cabeçalho da conversa`, `Chat / Balão de mensagem`, `Chat / Campo de escrever`, `Chat / Ícone de conversa` e os ícones `ic/…` (Phosphor Regular).

> **Telas a desenhar:** o aviso "Fulano criou a tarefa X", com o link, na conversa para todos os participantes (cenários 1 e 2 da história 5; o CHAT 30.17 mostra só a confirmação "Tarefa … criada." com "Ver tarefa"), e o aviso de comando inexistente, como /tarefas, com o texto mantido no campo (cenário 5 da história 5), não têm frame. A UX/UI desenha.

> **Frame sem requisito:** o CHAT 30.01 e o CHAT 30.21 trazem a ação "Copiar texto", e o CHAT 30.02 traz "Buscar emoji"; nenhum cenário nem FR pede essas ações. A PO decide se entram na spec.

## Cenários de usuário e testes *(obrigatório)*

### História de usuário 1 - Reagir a uma mensagem com emoji (Prioridade: P1)

O colaborador reage a uma mensagem com um emoji. Todos os participantes veem as reações, com a contagem por emoji e quem reagiu.

**Por que esta prioridade**: é a forma mais rápida de confirmar um aviso, e no canal geral é a única interação de quem não publica (DEC-003 q2).

**Teste independente**: reagir a um aviso do canal geral com 👍, conferir a contagem; tirar a reação e conferir que some.

**Cenários de aceite**:

1. **Dado** uma mensagem numa conversa de que o colaborador participa, **quando** ele reage com um emoji, **então** a reação aparece para todos os participantes, com a contagem (CHAT 30.01 e 30.05).
2. **Dado** uma reação do colaborador, **quando** ele toca de novo no mesmo emoji, **então** a reação dele é retirada (CHAT 30.04).
3. **Dado** uma mensagem com reações, **quando** um participante abre a lista de reações, **então** vê quem reagiu com cada emoji (CHAT 30.04).
4. **Dado** o canal geral e um colaborador sem permissão de publicar, **quando** ele reage a uma mensagem, **então** a reação é aceita.
5. **Dado** uma mensagem com a reação do colaborador, **quando** ele reage com outro emoji, **então** a reação anterior é trocada pela nova: cada pessoa tem uma reação por mensagem (CHAT 30.04; decisão da PO de 2026-11-26).

---

### História de usuário 2 - Mencionar @pessoa e @todos (Prioridade: P1)

Ao escrever @, o colaborador escolhe um participante da conversa para mencioná-lo; a pessoa mencionada recebe notificação mesmo com a conversa silenciada (DEC-006 q3). @todos menciona todos os participantes; em grupos, qualquer participante usa @todos; em canais, só quem pode publicar (DEC-008 q1).

**Por que esta prioridade**: a menção é o que garante que o recado importante chegue à pessoa certa num grupo movimentado.

**Teste independente**: num grupo silenciado por um participante, mencioná-lo e conferir o push; usar @todos num canal sem permissão e conferir a recusa.

**Cenários de aceite**:

1. **Dado** o campo de mensagem, **quando** o colaborador digita @, **então** vê a lista dos participantes da conversa para escolher (CHAT 30.06).
2. **Dado** uma mensagem com @pessoa, **quando** ela é enviada, **então** a menção fica destacada (CHAT 30.08), e a pessoa mencionada recebe notificação, mesmo com a conversa silenciada.
3. **Dado** um grupo, **quando** qualquer participante usa @todos, **então** todos os participantes são notificados conforme a SPEC-028 (CHAT 30.06 e 30.08).
4. **Dado** um canal, **quando** quem não pode publicar tenta usar @todos, **então** a opção não aparece (CHAT 30.09), e o servidor recusa a tentativa feita direto na API.
5. **Dado** uma pessoa que não participa da conversa, **quando** o colaborador tenta mencioná-la, **então** ela não aparece na lista (CHAT 30.07), e o texto com @ não gera menção.

---

### História de usuário 3 - Responder citando uma mensagem e responder em thread (Prioridade: P2)

O colaborador responde citando uma mensagem: a resposta aparece na conversa com o trecho citado, e tocar no trecho leva à mensagem original. Ou responde em thread: as respostas ficam agrupadas abaixo da mensagem original, fora da sequência principal, com a contagem de respostas visível na conversa.

**Por que esta prioridade**: evita conversas fora de contexto (10,4% na pesquisa, seção 4.5), mas o Chat funciona sem isso.

**Teste independente**: citar uma mensagem antiga e conferir o salto até ela; abrir uma thread com duas respostas e conferir a contagem.

**Cenários de aceite**:

1. **Dado** uma mensagem, **quando** o colaborador escolhe responder citando, **então** a resposta mostra o autor e o trecho da mensagem citada (CHAT 30.10 e 30.11).
2. **Dado** uma resposta com citação, **quando** um participante toca no trecho citado, **então** a conversa vai até a mensagem original.
3. **Dado** uma mensagem citada que depois foi apagada, **quando** a resposta aparece, **então** o trecho citado mostra "mensagem apagada" (CHAT 30.11).
4. **Dado** uma mensagem, **quando** o colaborador responde em thread ("Responder em tópico", CHAT 30.01), **então** a resposta fica na thread daquela mensagem (CHAT 30.12 a 30.14), e a mensagem original mostra a quantidade de respostas (CHAT 30.15).
5. **Dado** uma thread, **quando** chega resposta nela, **então** são notificados o autor da mensagem original, quem já respondeu na thread e quem for mencionado (decisão da PO de 2026-11-26).
6. **Dado** o canal geral e um colaborador sem permissão de publicar, **quando** ele tenta responder em thread, **então** a opção não aparece, e o servidor recusa, para manter o canal geral como canal de avisos (DEC-003 q2 e decisão da PO de 2026-11-26).

---

### História de usuário 4 - Figurinhas (Prioridade: P3)

O colaborador envia uma figurinha do pacote fixo do SURA (DEC-008 q3).

**Por que esta prioridade**: aproxima as pessoas, mas não resolve dor operacional.

**Teste independente**: abrir o seletor, enviar uma figurinha e conferir que os participantes a veem.

**Cenários de aceite**:

1. **Dado** o campo de mensagem, **quando** o colaborador abre as figurinhas, **então** vê só o pacote fixo do SURA (CHAT 30.03).
2. **Dado** uma figurinha escolhida, **quando** ele a envia, **então** ela aparece para os participantes como mensagem.
3. **Dado** qualquer tela, **quando** o colaborador procura enviar figurinha própria, **então** a opção não existe no MVP.

---

### História de usuário 5 - Criar tarefa a partir do Chat (Prioridade: P3)

O colaborador cria uma tarefa no Gerenciamento de Tarefas a partir do Chat, de duas formas (decisão da PO de 2026-11-24): pela ação "Criar tarefa" numa mensagem, que abre a criação de tarefa já preenchida com o texto e com um link de volta para a mensagem; ou digitando /tarefa seguido do texto no campo de mensagem.

**Por que esta prioridade**: liga o pedido feito no Chat ao acompanhamento da demanda (54,2% esperam o Chat para isso, pesquisa, seção 4.6), mas depende do formulário de criação e do contrato do Gerenciamento de Tarefas, que vêm da [SPEC-035](../035-criar-e-atribuir-tarefa/spec.md).

**Teste independente**: com o Gerenciamento de Tarefas disponível, criar uma tarefa por cada forma e conferir o texto e o link para a mensagem.

**Cenários de aceite**:

1. **Dado** uma mensagem, **quando** o colaborador escolhe "Criar tarefa", **então** abre a criação de tarefa com o texto da mensagem preenchido e o link para ela (CHAT 30.01 e 30.16). Ao concluir, aparece na conversa o aviso "Fulano criou a tarefa X", com o link, como no cenário 2 (DEC-034; cenário 3.4 da SPEC-035).
2. **Dado** o campo de mensagem, **quando** o colaborador digita /tarefa seguido de um texto e envia, **então** abre a criação de tarefa com esse texto (CHAT 30.20 e 30.16), e nada é enviado na conversa até ele concluir ou cancelar. Ao concluir, aparece na conversa o aviso "Fulano criou a tarefa X", com o link, para todos os participantes (decisão da PO de 2026-11-26), menos no lembrete (cenário 7).
3. **Dado** uma tarefa criada a partir de uma mensagem, **quando** alguém abre a tarefa, **então** encontra o link para a mensagem de origem, que só abre para quem participa da conversa. Quem não participa vê só "Mensagem do Chat", sem link e sem o conteúdo da conversa (DEC-034; TAR 35.17).
4. **Dado** um colaborador sem permissão de criar tarefa no Gerenciamento de Tarefas, **quando** ele usa a ação ou o comando, **então** a criação é recusada com aviso (CHAT 30.19).
5. **Dado** o comando digitado errado, como /tarefas, **quando** o colaborador envia, **então** o Chat avisa que o comando não existe, não envia e mantém o texto no campo (decisão da PO de 2026-11-26).
6. **Dado** a mensagem de origem apagada ou removida pela moderação, **quando** alguém abre o link da tarefa, **então** vê o aviso "mensagem apagada" ou "removida pela moderação" da SPEC-031, e a tarefa continua, com o texto que foi copiado na criação (DEC-034; cenário 3.7 da SPEC-035; TAR 35.18 e 35.19).
7. **Dado** a criação aberta do Chat, **quando** o colaborador salva um lembrete, em que ele mesmo é o responsável, **então** nada aparece na conversa, porque só quem criou pode ver o lembrete ([ADR-047 — Quem atribui e quem vê tarefas](../../docs/02-arquitetura/adrs/ADR-047-quem-atribui-e-quem-ve-tarefas.md), item 4).

---

### Casos de borda

- Reação ou menção em mensagem apagada: a mensagem apagada não aceita reação nova, e as reações dela deixam de aparecer.
- Pessoa mencionada que sai do grupo depois: a menção continua no texto, sem nova notificação.
- Menção a uma pessoa de perfil restrito que participa do grupo: vale como qualquer menção ([SPEC-023](../023-solicitacoes-e-perfil-restrito/spec.md)).
- @todos fura o silêncio, como a menção direta, conforme a [SPEC-028](../028-notificacoes/spec.md) (decisão da PO de 2026-11-26).
- Fora desta spec, por estar em laranja no quadro: formatações automáticas por comando.

## Requisitos *(obrigatório)*

### Requisitos funcionais

- **FR-001**: O participante DEVE poder reagir a uma mensagem com um emoji, trocar ou retirar a própria reação, com uma reação por pessoa por mensagem; todos os participantes DEVEM ver as reações e quem reagiu.
- **FR-002**: Quem só lê o canal geral DEVE poder reagir (DEC-003 q2).
- **FR-003**: O sistema DEVE permitir mencionar só participantes da conversa e notificar a pessoa mencionada mesmo com a conversa silenciada (DEC-006 q3).
- **FR-004**: O servidor DEVE aceitar @todos de qualquer participante de grupo e, em canais, só de quem pode publicar (DEC-008 q1).
- **FR-005**: O participante DEVE poder responder citando uma mensagem e responder em thread, exceto quem só lê o canal geral; a resposta em thread notifica o autor da mensagem original, quem já respondeu na thread e quem for mencionado.
- **FR-006**: O sistema DEVE oferecer só o pacote fixo de figurinhas do SURA (DEC-008 q3).
- **FR-007**: O sistema DEVE permitir criar tarefa pela ação na mensagem e pelo comando /tarefa, levando o texto e o link da mensagem de origem (decisão da PO de 2026-11-24).
- **FR-008**: A criação de tarefa DEVE respeitar as permissões do Gerenciamento de Tarefas.
- **FR-009**: O link da origem da tarefa DEVE abrir a conversa só para quem participa dela. Quem não participa NÃO DEVE ver o conteúdo da conversa (DEC-034; FR-010 da SPEC-035).
- **FR-010**: A tarefa DEVE continuar quando a mensagem de origem é apagada ou removida, e o link DEVE mostrar o aviso da SPEC-031 (DEC-034; FR-011 da SPEC-035).

### Entidades principais

- **Reação**: emoji, autor e mensagem, com no máximo uma por autor em cada mensagem.
- **Menção**: pessoa (ou @todos) mencionada numa mensagem.
- **Resposta**: mensagem que cita outra, ou que pertence à thread de outra.
- **Figurinha**: item do pacote fixo do SURA.
- **Vínculo com tarefa**: a referência entre uma tarefa do Gerenciamento de Tarefas e a mensagem de origem.

## Critérios de sucesso *(obrigatório)*

### Resultados mensuráveis

- **SC-001**: A reação aparece para os participantes conectados em até 2 segundos.
- **SC-002**: Em 100% dos testes, a pessoa mencionada numa conversa silenciada recebe a notificação.
- **SC-003**: Nenhum @todos em canal é aceito de quem não pode publicar.
- **SC-004**: Criar uma tarefa a partir de uma mensagem leva menos de 30 segundos. Recebe o SC-003 da SPEC-035, que era igual (DEC-034).

## Premissas

- A criação de tarefa (história 5) depende do merge da SPEC-035, que traz o formulário e o contrato do Gerenciamento de Tarefas, e o cenário 6 depende da SPEC-031; até lá, a história 5 fica bloqueada, e as histórias 1 a 4 podem seguir.
- O pacote de figurinhas é definido pela UX/UI: 8 figurinhas num grupo só, sem categorias, entregues como componentes exportáveis em PNG na seção "Pacote de figurinhas do S.U.R.A." da página SPEC 030 do Figma ([DEC-089](https://suricatotask.lovable.app/decisoes) q2).
- A notificação de cada caso é a da SPEC-028.
- Fora desta spec, por estar em laranja no quadro: formatações automáticas.
