# Especificação da funcionalidade: Mensagens fixadas, favoritas e categorias

**Branch da spec**: `feat/SPEC-034-mensagens-categorizadas`

**Tarefa no Suricato**: SPEC-034 — Mensagens fixadas, favoritas e categorias

**Criada em**: 2026-11-24

**Entrada**: descrição de quem pediu: "Funcionalidade 'Mensagens categorizadas' do quadro 'Chat - Mapa Mental' do Suricato: fixadas, favoritas e categoria personalizada. As categorias compartilhadas e o encaminhamento por categoria estão em laranja e ficam fora. Decisão DEC-008 q2."

**Módulo**: Chat (sigla `CHAT`, conforme a DEC-009).

## Referências do acervo

- [Decisões do Suricato](https://suricatotask.lovable.app/decisoes): **DEC-008 q2** — em grupos, o dono fixa mensagens; em canais, quem tem a permissão de gerenciar o canal. **DEC-018 q3** — quem fixa escolhe 24 horas, 7 dias ou sempre, com até 3 fixadas por conversa.
- [SPEC-022 — Conversas: 1 pra 1, grupos e canais](../022-conversas/spec.md): dono do grupo e permissão de gerenciar o canal.
- [SPEC-033 — Busca no histórico](../033-busca-no-historico/spec.md): o filtro por categoria usa as marcações desta spec.
- [SPEC-031 — Edição e exclusão de mensagens](../031-edicao-e-exclusao-de-mensagens/spec.md): mensagem apagada sai das fixadas, das favoritas e das categorias.
- [Pesquisa de dores operacionais e comunicação](../../docs/01-produto/discovery-e-pesquisas/pesquisa-de-dores-operacionais-e-comunicacao.md), seção 4.5: 56,3% relatam perda de informação.

## Esclarecimentos

### Sessão 2026-12-09

- Q: O estado vazio do CHAT 34.07 diz "O dono do grupo pode fixar até 3 mensagens importantes no topo da conversa.", mas pelo FR-001 também fixa quem gerencia o canal e, na conversa 1 pra 1, qualquer um dos dois; o que o estado vazio diz? → A: Vale a regra de quem pode fixar (FR-001, DEC-008 q2 e decisão da PO de 2026-11-26), que é de autorização e não muda por texto de tela. O texto do frame vale para o grupo; no canal, "Quem gerencia o canal pode fixar até 3 mensagens importantes no topo da conversa."; na conversa 1 pra 1, "Vocês dois podem fixar até 3 mensagens importantes no topo da conversa." (revisão dos frames do Figma, 2026-12-09).

## Dependências entre specs

Dependências declaradas neste `spec.md` com specs que ainda não têm merge na `dev`:

- SPEC-026 — Histórico persistente e rolagem: a regra de quais mensagens o colaborador pode ler, que limita favoritar e categorizar (FR-005) e mantém a favorita de um grupo de que ele saiu (confirmar na trilha de specs).

## Telas e frames do Figma

Frames da página SPEC 034 — FIXADAS, FAVORITAS E CATEGORIAS, seção Mobile, do arquivo WIREFRAME ([página](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2887-4626)). Os frames trazem os textos e os estados de cada tela; esta spec não copia propriedades visuais.

| Tela | Frames | Estados que se aplicam | Depende de |
| --- | --- | --- | --- |
| Ações da mensagem | [CHAT 34.01 · Ações da mensagem — Fixar, favoritar e categorizar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2905-4831), [CHAT 34.02 · Ações da mensagem — Sem permissão para fixar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2905-4968), [CHAT 34.03 · Fixar — Escolher por quanto tempo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2905-5098), [CHAT 34.04 · Fixar — Limite de 3 mensagens](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2905-5207) | Inicial, sem permissão, confirmação (tempo da fixação), erro (limite de 3 fixadas) | SPEC-026 (confirmar na trilha) |
| Mensagens fixadas | [CHAT 34.05 · Fixadas no topo da conversa — Preenchido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2905-5288), [CHAT 34.06 · Mensagens fixadas — Lista](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2905-5322), [CHAT 34.07 · Mensagens fixadas — Vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2905-5396) | Preenchido, vazio | — |
| Favoritas | [CHAT 34.08 · Favoritas — Preenchida](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2906-4914), [CHAT 34.09 · Favoritas — Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2906-4999), [CHAT 34.10 · Favoritas — Vazia](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2906-5062) | Carregamento, vazio, preenchido | SPEC-026 (confirmar na trilha) |
| Categorias | [CHAT 34.11 · Categorias — Preenchida](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2906-5113), [CHAT 34.12 · Categorias — Vazia](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2906-5235), [CHAT 34.13 · Nova categoria — Nome repetido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2906-5295), [CHAT 34.14 · Confirmação — Excluir categoria](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2906-5420), [CHAT 34.15 · Categorizar mensagem](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2906-5473), [CHAT 34.16 · Lista da categoria — Preenchida](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2906-5560), [CHAT 34.17 · Lista da categoria — Vazia](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2906-5627) | Vazio, preenchido, erro (nome repetido), confirmação | SPEC-026 (confirmar na trilha) |
| Sem conexão | [CHAT 34.18 · Mensagens salvas — Sem conexão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2906-5674) | Offline: listas já carregadas visíveis; marcar e desmarcar indisponíveis até reconectar | — |

Componentes do Design System: Avatar e Button. Componentes do Chat, ainda no arquivo de wireframe: `Chat / Cabeçalho da conversa`, `Chat / Campo de escrever`, `Chat / Ícone de conversa` e os ícones `ic/…` (Phosphor Regular).

> **Telas a desenhar:** renomear uma categoria (cenário 3 da história 3) e a recusa da 21ª categoria, com o aviso do limite de 20 (cenário 6 da história 3), não têm frame. A UX/UI desenha.

> **Divergência resolvida:** vale a regra de autorização do FR-001 (DEC-008 q2 e decisão da PO de 2026-11-26): o texto do CHAT 34.07 vale para o grupo, e o estado vazio troca quem pode fixar conforme o tipo de conversa, no mesmo padrão do frame (cenário 9 da história 1).

## Cenários de usuário e testes *(obrigatório)*

### História de usuário 1 - Fixar mensagens importantes no grupo ou canal (Prioridade: P1)

Quem responde pelo grupo ou canal fixa uma mensagem importante, como a escala da semana ou um procedimento. Todos os participantes a veem no topo da conversa (DEC-008 q2).

**Por que esta prioridade**: o aviso importante não se perde na rolagem, que é a dor mais citada na pesquisa.

**Teste independente**: o dono de um grupo fixa uma mensagem e todos os participantes a veem no topo; um participante comum tenta fixar e é recusado.

**Cenários de aceite**:

1. **Dado** o dono de um grupo, **quando** ele fixa uma mensagem, **então** todos os participantes a veem no topo da conversa (CHAT 34.05).
2. **Dado** um colaborador com a permissão de gerenciar um canal, **quando** ele fixa uma mensagem do canal, **então** todos os participantes a veem no topo.
3. **Dado** um participante comum de grupo ou canal, **quando** tenta fixar, **então** a opção não aparece (CHAT 34.02), e o servidor recusa a tentativa feita direto na API.
4. **Dado** uma mensagem fixada, **quando** alguém toca nela no topo ou na lista de fixadas (CHAT 34.06), **então** a conversa vai até a mensagem.
5. **Dado** uma mensagem fixada, **quando** quem pode fixar a desafixa, **então** ela sai do topo para todos (ação "Desafixar" do CHAT 34.06).
6. **Dado** uma conversa 1 pra 1, **quando** qualquer um dos dois fixa uma mensagem, **então** ela fica fixada para os dois (decisão da PO de 2026-11-26).
7. **Dado** uma conversa com 3 mensagens fixadas, **quando** alguém tenta fixar a quarta, **então** a ação é recusada com aviso, e é preciso desafixar uma antes (CHAT 34.04, decisão da PO de 2026-11-26).
8. **Dado** uma mensagem a fixar, **quando** quem fixa escolhe o tempo, **então** ela fica fixada por 24 horas, 7 dias ou sempre, e sai do topo sozinha quando o tempo acaba (CHAT 34.03, DEC-018 q3).
9. **Dado** uma conversa sem mensagens fixadas, **quando** alguém abre a lista de fixadas, **então** o estado vazio "Nenhuma mensagem fixada" diz quem pode fixar conforme o tipo de conversa, no padrão do CHAT 34.07: no grupo, "O dono do grupo pode fixar até 3 mensagens importantes no topo da conversa."; no canal, "Quem gerencia o canal pode fixar até 3 mensagens importantes no topo da conversa."; na conversa 1 pra 1, "Vocês dois podem fixar até 3 mensagens importantes no topo da conversa." (FR-001).

---

### História de usuário 2 - Favoritar mensagens para mim (Prioridade: P2)

O colaborador marca mensagens como favoritas, para achar depois. A marcação é pessoal: os outros participantes não veem. Ele vê todas as favoritas numa lista, de todas as conversas.

**Por que esta prioridade**: cada pessoa guarda o que lhe importa, como um telefone de fornecedor passado no grupo, sem depender de quem administra a conversa.

**Teste independente**: favoritar mensagens em duas conversas e conferir a lista de favoritas; conferir que outro participante não vê a marcação.

**Cenários de aceite**:

1. **Dado** uma mensagem numa conversa do colaborador, **quando** ele a favorita, **então** ela fica marcada para ele e aparece na lista de favoritas (CHAT 34.01 e 34.08).
2. **Dado** uma mensagem favoritada, **quando** outro participante a olha, **então** não vê nenhuma marcação.
3. **Dado** a lista de favoritas, **quando** o colaborador toca num item (CHAT 34.08), **então** a conversa abre na mensagem.
4. **Dado** uma mensagem favoritada, **quando** o colaborador tira a marcação, **então** ela sai da lista.
5. **Dado** uma favorita de um grupo de que o colaborador saiu, **quando** ele abre a lista, **então** a favorita continua, porque é de período em que ele participava ([SPEC-026](../026-historico-de-mensagens/spec.md)).

---

### História de usuário 3 - Categorias personalizadas (Prioridade: P3)

O colaborador cria as próprias categorias, como "Escalas" ou "Fornecedores", e marca mensagens com elas. As categorias e as marcações são pessoais. Ele vê as mensagens de cada categoria numa lista e pode usar a categoria como filtro na busca (SPEC-033).

**Por que esta prioridade**: organiza melhor quem usa muito o Chat, mas as favoritas já cobrem o essencial.

**Teste independente**: criar a categoria "Escalas", marcar duas mensagens de conversas diferentes e conferir a lista da categoria e o filtro na busca.

**Cenários de aceite**:

1. **Dado** o colaborador, **quando** ele cria uma categoria com um nome, **então** ela fica disponível só para ele (CHAT 34.11 e 34.12).
2. **Dado** uma mensagem, **quando** ele a marca com uma ou mais categorias, **então** ela aparece na lista de cada categoria (CHAT 34.15 e 34.16).
3. **Dado** uma categoria, **quando** ele a renomeia, **então** as mensagens continuam marcadas, com o nome novo.
4. **Dado** uma categoria, **quando** ele a exclui, depois de confirmar, **então** a categoria some e as mensagens perdem essa marcação, sem serem apagadas (CHAT 34.14).
5. **Dado** uma categoria com nome já usado por ele, **quando** tenta criar outra igual, **então** a criação é recusada com aviso (CHAT 34.13).
6. **Dado** um colaborador com 20 categorias, **quando** ele tenta criar a 21ª, **então** a criação é recusada com aviso do limite (decisão da PO de 2026-11-26).

---

### Casos de borda

- Mensagem apagada pelo autor ou removida pela moderação: sai das fixadas, das favoritas e das categorias de todos.
- Mensagem editada: continua fixada, favoritada e categorizada, com o texto novo.
- Mensagem apagada pelo prazo de 5 anos (DEC-007 q1): sai de todas as listas.
- Dono do grupo que sai: as fixadas continuam; o novo dono pode desafixá-las.
- Fora desta spec, por estarem em laranja no quadro: categorias compartilhadas, encaminhamento de mensagens por categoria e paginação do histórico por categoria ou favoritos.

## Requisitos *(obrigatório)*

### Requisitos funcionais

- **FR-001**: O servidor DEVE permitir fixar e desafixar mensagens só ao dono do grupo, nos canais a quem tem a permissão de gerenciar o canal (DEC-008 q2), e na conversa 1 pra 1 a qualquer um dos dois.
- **FR-002**: As mensagens fixadas DEVEM aparecer para todos os participantes da conversa, com no máximo 3 por conversa, cada uma fixada por 24 horas, 7 dias ou sempre, saindo do topo sozinha ao fim do tempo.
- **FR-003**: O colaborador DEVE poder favoritar mensagens, de forma pessoal e invisível aos outros, e ver todas as favoritas numa lista.
- **FR-004**: O colaborador DEVE poder criar até 20 categorias pessoais, renomeá-las e excluí-las, e marcar mensagens com uma ou mais delas.
- **FR-005**: O colaborador só DEVE poder favoritar ou categorizar mensagens que pode ler ([SPEC-026](../026-historico-de-mensagens/spec.md)).
- **FR-006**: Mensagens apagadas, removidas ou vencidas pelo prazo DEVEM sair das fixadas, das favoritas e das categorias.
- **FR-007**: As categorias DEVEM estar disponíveis como filtro na busca da SPEC-033.

### Entidades principais

- **Mensagem fixada**: mensagem, conversa, quem fixou e até quando (24 horas, 7 dias ou sempre).
- **Favorita**: colaborador e mensagem.
- **Categoria pessoal**: nome e dono.
- **Marcação de categoria**: categoria e mensagem.

## Critérios de sucesso *(obrigatório)*

### Resultados mensuráveis

- **SC-001**: Um participante chega a uma mensagem fixada em um toque a partir da conversa.
- **SC-002**: Nenhuma favorita ou categoria de um colaborador é visível a outro, verificado nos testes de contrato.
- **SC-003**: A lista de favoritas abre em até 2 segundos com até 500 favoritas.

## Premissas

- A permissão de gerenciar o canal é a da SPEC-022; o nome fica no `plan.md`.
- Categorias e favoritas são do Serviço de Chat.
- Fora desta spec, por estarem em laranja no quadro: categorias compartilhadas, encaminhamento por categoria e paginação do histórico por categoria ou favoritos.
