# Especificação da funcionalidade: Histórico persistente e rolagem

**Branch da spec**: `feat/SPEC-026-historico-de-mensagens`

**Tarefa no Suricato**: SPEC-026 — Histórico persistente e rolagem

**Criada em**: 2026-11-24

**Entrada**: descrição de quem pediu: "Funcionalidade 'Histórico persistente' do quadro 'Chat - Mapa Mental' do Suricato, com 'Rolagem'. A paginação por categoria e favoritos, as categorias compartilhadas e o encaminhamento por categoria estão em laranja e ficam fora. Decisões DEC-007 e DEC-015."

**Módulo**: Chat (sigla `CHAT`, conforme a DEC-009).

## Referências do acervo

- [Decisões do Suricato](https://suricatotask.lovable.app/decisoes):
  - **DEC-007 q1** — mensagens, anexos e versões anteriores ficam guardados por 5 anos e são apagados automaticamente depois. O prazo depende de validação do jurídico ou do DPO.
  - **DEC-007 q2** — as conversas de um colaborador inativado continuam, com o nome marcado "(inativo)".
  - **DEC-007 q3** — não há exclusão em massa a pedido; pedidos de titular ficam com o DPO, caso a caso.
  - **DEC-015 q3 e q5** — a solicitação excluída não apaga a mensagem; a conversa que ficou só leitura mantém o histórico visível.
- **DEC-017 q2, q3 e q4** — histórico e busca nas conversas em que a pessoa participa ou participou, até a saída; quem entra não vê as mensagens anteriores à entrada; mensagens não ficam guardadas no aparelho no MVP.
- [ADR-008 — Retenção e integridade da auditoria](../../docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md): o prazo de 5 anos da DEC-007 q1 se alinha ao de "alterações de cadastro", mas o armazenamento das mensagens precisa permitir apagar, ao contrário da auditoria.
- [SPEC-022 — Conversas: 1 pra 1, grupos e canais](../022-conversas/spec.md) e [SPEC-024 — Envio e recebimento de mensagens em tempo real](../024-mensagens-em-tempo-real/spec.md).
- [Pesquisa de dores operacionais e comunicação](../../docs/01-produto/discovery-e-pesquisas/pesquisa-de-dores-operacionais-e-comunicacao.md), seções 4.5 e 4.7: 33,3% citam falta de histórico e 75% pedem histórico permanente.

## Dependências entre specs

Dependências declaradas neste `spec.md` com specs que ainda não têm merge na `dev`:

- SPEC-024 — Envio e recebimento de mensagens em tempo real: a mensagem, com a data e a hora usadas para o prazo de guarda, é definida na SPEC-024; nas telas, o envio, os balões e a chegada de mensagem nova (confirmar na trilha de specs).
- SPEC-027 — Indicadores de presença: a conversa com colega inativado (cenário 4 da história de usuário 2) usa o frame CHAT 27.06, da página da SPEC 027 (confirmar na trilha de specs).
- SPEC-031 — Edição e exclusão de mensagens: o aviso "mensagem apagada" no histórico e a exclusão de mensagens uma a uma seguem a SPEC-031 (confirmar na trilha de specs).

## Telas e frames do Figma

Frames da página SPEC 026 — HISTÓRICO E ROLAGEM, seção Mobile, do arquivo WIREFRAME ([página](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2887-4602)). Os frames trazem os textos e os estados de cada tela; esta spec não copia propriedades visuais.

| Tela | Frames | Estados que se aplicam | Depende de |
| --- | --- | --- | --- |
| Conversa e rolagem | [CHAT 26.01 · Divisão por data e início das não lidas](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2896-4669), [CHAT 26.02 · Carregando ao abrir](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2896-4762), [CHAT 26.03 · Carregando mensagens antigas ao rolar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2896-4870), [CHAT 26.04 · Início do histórico](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2896-4970), [CHAT 26.05 · Mensagem nova durante a leitura](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2896-5080), [CHAT 26.06 · Vazia](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2896-5157) | Carregamento, vazio, preenchido, início do histórico, mensagem nova durante a leitura | SPEC-024, SPEC-027 (confirmar na trilha) |
| Quem vê qual parte do histórico | [CHAT 26.07 · Participante novo vê a partir da entrada](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2896-5265), [CHAT 26.08 · Você saiu do grupo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2896-5355), [CHAT 26.09 · Você foi removido do grupo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2896-5434), [CHAT 26.10 · Canal da propriedade antiga após transferência](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2896-5529) | Preenchido, sem permissão (só leitura até a saída) | SPEC-024 (confirmar na trilha) |
| Erro e sem conexão | [CHAT 26.11 · Erro ao carregar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2896-5614), [CHAT 26.12 · Sem conexão, só o que já estava na tela](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2896-5716), [CHAT 26.13 · Erro ao carregar mensagens antigas](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2896-5819) | Erro, offline | SPEC-024, SPEC-027 (confirmar na trilha) |

Componentes do Design System: Avatar e Button. Componentes do Chat, ainda no arquivo de wireframe: `Chat / Cabeçalho da conversa`, `Chat / Balão de mensagem`, `Chat / Campo de escrever`, `Chat / Ícone de conversa` e os ícones `ic/…` (Phosphor Regular).

A conversa 1 pra 1 com colega inativado (cenário 4 da história de usuário 2) não tem frame nesta página: a tela, com o nome marcado "(inativo)" e o histórico visível, é o [CHAT 27.06 · Colega inativado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2897-5128) da página da SPEC 027, citado aqui de propósito.

## Cenários de usuário e testes *(obrigatório)*

### História de usuário 1 - Abrir a conversa e rolar o histórico (Prioridade: P1)

O colaborador abre uma conversa e vê as mensagens mais recentes. Ao rolar para cima, as mais antigas vão sendo carregadas, até o começo da conversa.

**Por que esta prioridade**: o histórico é o que torna o Chat um registro oficial, motivo citado por 62,5% na pesquisa.

**Teste independente**: numa conversa com 500 mensagens, abrir e rolar até a primeira, conferindo que nenhuma falta e que a ordem se mantém.

**Cenários de aceite**:

1. **Dado** uma conversa sem mensagens não lidas, **quando** o colaborador a abre, **então** vê as mensagens mais recentes, com a última no fim, depois do carregamento (CHAT 26.02); se a conversa não tem mensagens, vê o estado vazio (CHAT 26.06).
2. **Dado** uma conversa com mensagens não lidas, **quando** o colaborador a abre, **então** a conversa abre na primeira mensagem não lida, com a indicação de onde começam as novas e a divisão por data (decisão da PO de 2026-11-26, CHAT 26.01).
3. **Dado** a conversa aberta, **quando** o colaborador rola até o topo do que está carregado, **então** o próximo trecho de mensagens antigas é carregado sem perder a posição da leitura (CHAT 26.03; na falha, CHAT 26.13, com "Tentar novamente").
4. **Dado** que o colaborador chegou à primeira mensagem, **quando** rola mais para cima, **então** vê a indicação de início da conversa, e nada mais é carregado (CHAT 26.04).
5. **Dado** que chega uma mensagem nova enquanto o colaborador lê mensagens antigas, **quando** ela chega, **então** a posição dele não muda, e ele vê a indicação de mensagem nova com a opção de ir ao fim (CHAT 26.05).

---

### História de usuário 2 - Quem vê qual parte do histórico (Prioridade: P1)

Quem participa vê o histórico da conversa. Quem saiu ou foi removido de um grupo ou canal continua vendo o histórico até a data da saída, sem as mensagens seguintes. O histórico das conversas com um colega inativado continua disponível (DEC-007 q2).

**Por que esta prioridade**: é regra de acesso a mensagens, que toca LGPD e permissões; precisa estar certa antes de qualquer tela.

**Teste independente**: remover um participante de um grupo, enviar novas mensagens e conferir que ele vê o grupo só até a remoção.

**Cenários de aceite**:

1. **Dado** um participante atual de uma conversa, **quando** ele abre o histórico, **então** vê só as mensagens a partir da data em que entrou, sem as anteriores, inclusive no canal da propriedade ao ser contratado ou transferido (DEC-017 q3, CHAT 26.07).
2. **Dado** um colaborador que saiu ou foi removido de um grupo ou canal, **quando** ele abre essa conversa, **então** vê o histórico até a data de saída, sem campo de escrever e sem as mensagens posteriores (CHAT 26.08, quando saiu, e CHAT 26.09, quando foi removido).
3. **Dado** um colaborador transferido de propriedade, **quando** ele abre o canal da propriedade antiga, **então** vê o histórico até a data da transferência, sem campo de escrever (CHAT 26.10).
4. **Dado** uma conversa 1 pra 1 com um colega inativado, **quando** o colaborador a abre, **então** vê todo o histórico, com o nome do colega marcado "(inativo)" (CHAT 27.06, da SPEC-027).
5. **Dado** um colaborador que nunca participou da conversa, **quando** ele tenta ler o histórico direto na API, **então** o servidor recusa.

---

### História de usuário 3 - Guarda por 5 anos e exclusão automática (Prioridade: P2)

Mensagens, anexos e versões anteriores ficam guardados por 5 anos e são apagados automaticamente depois desse prazo (DEC-007 q1). Não há exclusão em massa a pedido do colaborador (DEC-007 q3).

**Por que esta prioridade**: não muda o uso no dia a dia do MVP, mas precisa existir desde o início para não acumular dados fora do prazo.

**Teste independente**: com uma mensagem com data de mais de 5 anos num ambiente de teste, rodar a rotina de exclusão e conferir que ela e o anexo dela deixaram de existir.

**Cenários de aceite**:

1. **Dado** uma mensagem com mais de 5 anos, **quando** a rotina de exclusão roda, **então** a mensagem, os anexos dela e as versões anteriores dela são apagados.
2. **Dado** uma mensagem apagada pelo prazo, **quando** alguém abre a conversa, **então** ela não aparece mais.
3. **Dado** um colaborador, **quando** ele procura uma opção de apagar todas as suas mensagens, **então** ela não existe; ele só exclui mensagens uma a uma, no prazo da [SPEC-031](../031-edicao-e-exclusao-de-mensagens/spec.md).

---

### Casos de borda

- Conversa com milhares de mensagens: a abertura não carrega o histórico inteiro, só o trecho visível e o próximo.
- Mensagem apagada pelo autor: aparece o aviso "mensagem apagada", conforme a SPEC-031.
- Solicitação excluída por quem recebeu: some da caixa dele, mas a mensagem fica guardada pelo prazo (DEC-015 q3).
- Sem conexão: as mensagens não ficam guardadas no aparelho no MVP; o colaborador vê só o que já estava na tela, com o aviso de sem conexão (DEC-017 q4, CHAT 26.12). Guardar no aparelho pode voltar depois, com ADR sobre criptografia local e apagamento ao sair.
- Conversa só leitura por perfil restrito (DEC-015 q5): o histórico continua visível.

## Requisitos *(obrigatório)*

### Requisitos funcionais

- **FR-001**: O sistema DEVE guardar todas as mensagens das conversas e carregá-las em trechos, das mais recentes para as mais antigas, conforme o colaborador rola.
- **FR-002**: O servidor DEVE mostrar o histórico só a quem participa ou participou da conversa, limitado ao período em que participou.
- **FR-003**: O sistema DEVE manter disponível o histórico das conversas com colaborador inativado, com o nome marcado "(inativo)" (DEC-007 q2).
- **FR-004**: O sistema DEVE apagar automaticamente mensagens, anexos e versões anteriores com mais de 5 anos (DEC-007 q1).
- **FR-005**: O sistema NÃO DEVE oferecer exclusão em massa das mensagens a pedido do colaborador (DEC-007 q3).
- **FR-006**: O armazenamento das mensagens DEVE permitir apagar, sem gravação que impeça a exclusão (DEC-007 q1).
- **FR-007**: O carregamento de um trecho do histórico NÃO DEVE mudar a posição de leitura do colaborador.

### Entidades principais

- **Mensagem**: definida na SPEC-024, com data e hora usadas para o prazo de guarda.
- **Período de participação**: datas de entrada e de saída do colaborador na conversa, definidas na SPEC-022, que limitam o histórico visível.

## Critérios de sucesso *(obrigatório)*

### Resultados mensuráveis

- **SC-001**: Uma conversa abre com as mensagens visíveis em até 2 segundos, mesmo com mais de 10.000 mensagens.
- **SC-002**: Cada trecho de mensagens antigas aparece em até 1 segundo depois de chegar ao topo.
- **SC-003**: Nenhuma mensagem fica guardada mais de 5 anos e 30 dias depois do envio.
- **SC-004**: Nenhum colaborador lê mensagens de período em que não participava da conversa, verificado nos testes de contrato e de integração.

## Premissas

- **DEC-017 q2**: a pessoa busca e lê as conversas em que participa ou participou, até a data de saída; quem nunca participou não vê nada. A regra vale para o histórico e para a busca ([SPEC-033](../033-busca-no-historico/spec.md)). A DEC-017 é de mão única e precisa de ADR antes do código.
- A DEC-007 é de mão única e precisa de ADR antes do código; o prazo de 5 anos ainda depende do jurídico ou do DPO (`PENDENTE` externo).
- O tamanho de cada trecho carregado e a forma de paginação ficam no `plan.md`.
- Fora desta spec, por estarem em laranja no quadro: paginação por categoria ou favoritos, categorias compartilhadas e encaminhamento de mensagens por categoria.
