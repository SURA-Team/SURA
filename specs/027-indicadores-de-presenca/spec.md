# Especificação da funcionalidade: Indicadores de presença

**Branch da spec**: `feat/SPEC-027-indicadores-de-presenca`

**Tarefa no Suricato**: SPEC-027 — Indicadores de presença

**Criada em**: 2026-11-24

**Entrada**: descrição de quem pediu: "Funcionalidade 'Indicadores de presença' do quadro 'Chat - Mapa Mental' do Suricato. Decisão da PO de 2026-11-24: só online e ausente, sem 'visto por último'."

**Módulo**: Chat (sigla `CHAT`, conforme a DEC-009).

## Referências do acervo

- [Decisões do Suricato](https://suricatotask.lovable.app/decisoes):
  - **DEC-017 q1** — só "online" e "ausente", sem guardar nem mostrar "visto por último", para não expor a rotina de trabalho de ninguém; sem presença para colaborador inativado.
  - **DEC-018 q2** — a presença de quem tem perfil restrito só aparece para quem tem a permissão de conversar com perfis restritos.
- [SPEC-022 — Conversas: 1 pra 1, grupos e canais](../022-conversas/spec.md): onde a presença aparece (conversa 1 pra 1, busca de colegas e participantes de grupo).
- [SPEC-024 — Envio e recebimento de mensagens em tempo real](../024-mensagens-em-tempo-real/spec.md): a conexão em tempo real, que é o que define se a pessoa está online.
- [Pesquisa de dores operacionais e comunicação](../../docs/01-produto/discovery-e-pesquisas/pesquisa-de-dores-operacionais-e-comunicacao.md), seção 4.8: 70,8% pedem restrição de acesso a informações de contato; a presença é informação sobre a pessoa e segue o mesmo cuidado.

## Dependências entre specs

Dependências declaradas neste `spec.md` com specs que ainda não têm merge na `dev`:

- SPEC-024 — Envio e recebimento de mensagens em tempo real: a conexão em tempo real, que define se a pessoa está online; nas telas da conversa, o envio e os balões (confirmar na trilha de specs).

## Telas e frames do Figma

Frames da página SPEC 027 — INDICADORES DE PRESENÇA, seção Mobile, do arquivo WIREFRAME ([página](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2887-4605)). Os frames trazem os textos e os estados de cada tela; esta spec não copia propriedades visuais.

| Tela | Frames | Estados que se aplicam | Depende de |
| --- | --- | --- | --- |
| Conversa 1 pra 1 | [CHAT 27.01 · Colega online](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2897-4645), [CHAT 27.02 · Colega ausente](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2897-4741) | Preenchido (online, ausente) | SPEC-024 (confirmar na trilha) |
| Busca e detalhes | [CHAT 27.03 · Busca de colegas, presença em cada resultado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2897-4774), [CHAT 27.04 · Detalhe do grupo, presença por participante](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2897-4878), [CHAT 27.05 · Detalhe do canal, sem indicador de presença](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2897-4989) | Preenchido, sem indicador (canal e perfil restrito) | SPEC-024 (confirmar na trilha) |
| Sem indicador | [CHAT 27.06 · Colega inativado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2897-5128), [CHAT 27.07 · Sem conexão, presença não é mostrada](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2897-5224) | Sem permissão (inativado), offline | SPEC-024 (confirmar na trilha) |

Componentes do Design System: Avatar. Componentes do Chat, ainda no arquivo de wireframe: `Chat / Cabeçalho da conversa`, `Chat / Balão de mensagem`, `Chat / Campo de escrever`, `Chat / Ícone de conversa` e os ícones `ic/…` (Phosphor Regular).

Sem conexão, a presença dos colegas não é mostrada, porque não está atualizada, e volta quando a conexão volta (CHAT 27.07). Na busca, a pessoa de perfil restrito aparece sem indicador para quem não pode conversar com ela (CHAT 27.03).

## Cenários de usuário e testes *(obrigatório)*

### História de usuário 1 - Ver se o colega está online (Prioridade: P1)

Na conversa 1 pra 1 e na busca de colegas, o colaborador vê se o colega está online (com o Chat aberto e conectado agora) ou ausente. Não aparece quando ele esteve online pela última vez.

**Por que esta prioridade**: saber se o colega está disponível ajuda a escolher entre mandar mensagem e ligar, sem expor a rotina dele.

**Teste independente**: o colega abre o aplicativo e aparece online para o colaborador; fecha o aplicativo e passa a ausente.

**Cenários de aceite**:

1. **Dado** um colega com o Chat aberto e conectado, **quando** o colaborador abre a conversa com ele, **então** vê o colega como online (CHAT 27.01).
2. **Dado** um colega com o aplicativo fechado ou sem conexão, **quando** o colaborador abre a conversa com ele, **então** vê o colega como ausente (CHAT 27.02).
3. **Dado** que o colega fecha o aplicativo, **quando** o colaborador está com a conversa aberta, **então** a presença muda para ausente sem atualizar a tela, em até 1 minuto. O aplicativo em segundo plano também conta como ausente (decisão da PO de 2026-11-26).
4. **Dado** qualquer tela do Chat, **quando** o colaborador procura a última vez em que o colega esteve online, **então** essa informação não existe.
5. **Dado** um colega inativado, **quando** o colaborador abre a conversa antiga com ele, **então** não há indicador de presença, só o nome marcado "(inativo)" (DEC-007 q2, CHAT 27.06).

---

### História de usuário 2 - Presença nos participantes de um grupo (Prioridade: P3)

No detalhe de um grupo, o colaborador vê quem dos participantes está online.

**Por que esta prioridade**: útil para saber quem do turno está disponível, mas a conversa 1 pra 1 já resolve o principal.

**Teste independente**: num grupo com cinco pessoas, duas com o aplicativo aberto, conferir que o detalhe mostra essas duas como online.

**Cenários de aceite**:

1. **Dado** o detalhe de um grupo, **quando** o colaborador abre a lista de participantes, **então** vê quem está online e quem está ausente (CHAT 27.04).
2. **Dado** o detalhe de um canal, **quando** o colaborador abre a lista de participantes, **então** não há indicador de presença, porque os canais podem ter centenas de pessoas, pelo mesmo motivo da DEC-006 q1 para a leitura (decisão da PO de 2026-11-26, CHAT 27.05).

---

### Casos de borda

- Colaborador conectado em dois aparelhos: aparece online enquanto qualquer um deles estiver conectado.
- Pessoa com perfil restrito ([SPEC-023](../023-solicitacoes-e-perfil-restrito/spec.md)): a presença dela só aparece para quem tem a permissão de conversar com perfis restritos; para os demais, não há indicador (DEC-018 q2, CHAT 27.03).
- Não há opção de ficar invisível nem de marcar "ocupado" no MVP.
- Queda rápida de conexão: não deve fazer o colaborador piscar entre online e ausente para os colegas.

## Requisitos *(obrigatório)*

### Requisitos funcionais

- **FR-001**: O sistema DEVE mostrar cada colaborador ativo como online, quando tem ao menos um aparelho conectado ao Chat, ou ausente, nos demais casos.
- **FR-002**: O sistema NÃO DEVE guardar nem mostrar a última vez em que o colaborador esteve online (DEC-017 q1).
- **FR-003**: A presença DEVE aparecer na conversa 1 pra 1 (CHAT 27.01 e 27.02), na busca de colegas (CHAT 27.03), no detalhe dos grupos (CHAT 27.04) e, só para quem está online, no avatar da lista de conversas (CHAT 22.01; AJUSTE-009), atualizada sem atualizar a tela.
- **FR-004**: A presença DEVE ser mostrada só a colaboradores autenticados e ativos.
- **FR-005**: O sistema NÃO DEVE mostrar presença de colaborador inativado.
- **FR-005a**: O servidor DEVE mostrar a presença de uma pessoa de perfil restrito só a quem tem a permissão de conversar com perfis restritos.
- **FR-005b**: O sistema NÃO DEVE mostrar presença na lista de participantes dos canais.
- **FR-006**: Quedas rápidas de conexão NÃO DEVEM gerar troca visível entre online e ausente.

### Entidades principais

- **Presença**: estado atual do colaborador no Chat (online ou ausente), derivado das conexões em tempo real abertas, sem histórico guardado.

## Critérios de sucesso *(obrigatório)*

### Resultados mensuráveis

- **SC-001**: A presença mostrada corresponde à real em pelo menos 95% das conferências, com atraso de até 1 minuto.
- **SC-002**: Nenhuma tela, rota ou registro guardado expõe a última vez em que o colaborador esteve online.

## Premissas

- A presença é informação sobre o colaborador; a DEC-017 e a DEC-018 são de mão única e precisam de ADR antes do código.
- O intervalo de atualização e a forma de detectar a saída ficam no `plan.md`.
- A conexão em tempo real é a da SPEC-024.
