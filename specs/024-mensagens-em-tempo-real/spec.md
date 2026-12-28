# Especificação da funcionalidade: Envio e recebimento de mensagens em tempo real

**Branch da spec**: `feat/SPEC-024-mensagens-em-tempo-real`

**Tarefa no Suricato**: SPEC-024 — Envio e recebimento de mensagens em tempo real

**Criada em**: 2026-11-24

**Entrada**: descrição de quem pediu: "Funcionalidade 'Websocket (Mensagem em tempo real)' do quadro 'Chat - Mapa Mental' do Suricato: enviar uma mensagem de texto e vê-la chegar na hora a quem participa da conversa, sem atualizar a tela."

**Módulo**: Chat (sigla `CHAT`, conforme a DEC-009).

## Referências do acervo

- [HLD geral do SURA, seção 5.5](../../docs/02-arquitetura/hld/hld-geral-sura.md#55-comunicação-em-tempo-real): o Chat usa WebSocket por meio do gateway de API, e o Serviço de Chat autoriza a conexão, mantém o vínculo entre usuário e sessão e distribui as mensagens novas aos participantes. O quadro chama esta funcionalidade de "Websocket"; esta spec descreve o comportamento para o usuário, e a tecnologia fica no `plan.md`.
- [ADR-012 — Versionamento público da API em /api/v1](../../docs/02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md): a API WebSocket do Chat usa o mesmo prefixo das rotas REST.
- [Constituição do SURA](../../.specify/memory/constitution.md), princípio II: o contrato do WebSocket do Chat fica em `docs/04-contratos/websocket/`, que hoje está vazio.
- [SPEC-022 — Conversas: 1 pra 1, grupos e canais](../022-conversas/spec.md): quem participa de cada conversa e quem pode escrever nela.
- [SPEC-023 — Solicitações de conversa e perfil restrito](../023-solicitacoes-e-perfil-restrito/spec.md): bloqueio de envio a pessoa de perfil restrito.
- [Decisões do Suricato](https://suricatotask.lovable.app/decisoes): **DEC-003 q2** (no canal geral, só quem tem permissão publica) e **DEC-015 q1** (perfil restrito).
- [Pesquisa de dores operacionais e comunicação](../../docs/01-produto/discovery-e-pesquisas/pesquisa-de-dores-operacionais-e-comunicacao.md), seção 4.7: 85,4% pedem data, hora e autoria das mensagens.

## Esclarecimentos

### Sessão 2026-12-09

- Q: A mensagem escrita sem conexão fica marcada como não enviada, esperando o colaborador tocar em "Tentar novamente", ou fica "Esperando a internet" e é enviada sozinha quando a conexão volta, como no CHAT 24.09 e no CHAT 24.10? → A: É enviada sozinha, como na tela. Sem conexão, a mensagem fica como "Esperando a internet", e o aviso diz "Sem internet. As mensagens serão enviadas quando a internet voltar." (CHAT 24.09); quando a conexão volta, o aplicativo envia as mensagens que esperavam, na ordem em que foram escritas, com o mesmo `clientMessageId`, e mostra "Internet de volta. N mensagens enviadas." (CHAT 24.10). O envio automático só acontece quando a conexão em tempo real voltaria a abrir pela regra de interação do ADR-005 (ADR-043, item 4); sem interação dentro da janela de inatividade da sessão, as mensagens esperam a próxima interação. Se o envio falhar com conexão, ou se a sessão não puder ser renovada, a mensagem fica como "Não enviada · Tentar novamente" (CHAT 24.07). A mensagem que espera continua só na memória, enquanto o aplicativo está aberto (DEC-017 q4). Substitui, nesta spec, a decisão do `research.md` (R15) de que o aplicativo não reenvia sozinho; nenhuma decisão do Suricato é contrariada (revisão dos frames do Figma, 2026-12-09).

## Dependências entre specs

Specs ainda sem merge na `dev` que este `spec.md` declara como dependência (Referências do acervo e FR-003):

- SPEC-023 — Solicitações de conversa e perfil restrito: o bloqueio de envio a pessoa de perfil restrito e a conversa só leitura, que aparecem no CHAT 24.08 (confirmar na trilha de specs).

A SPEC-022 — Conversas, base dos participantes e de quem pode escrever, já está na `dev` e não entra aqui. A SPEC-025, a SPEC-026, a SPEC-028 e a SPEC-029 são citadas nas Premissas como fora desta spec, e não como dependência.

## Telas e frames do Figma

Frames da página SPEC 024 — MENSAGENS EM TEMPO REAL, seção Mobile, do arquivo WIREFRAME ([página](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2887-4596)). Os frames trazem os textos e os estados de cada tela; esta spec não copia propriedades visuais.

| Tela | Frames | Estados que se aplicam | Depende de |
| --- | --- | --- | --- |
| Conversa aberta | [CHAT 24.01 · Conversa aberta preenchida](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2894-4658), [CHAT 24.02 · Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2894-4751), [CHAT 24.03 · Vazia](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2894-4823), [CHAT 24.04 · Grupo, mensagens com autor chegando na hora](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2894-4935) | Carregamento, vazio, preenchido | — |
| Campo de escrever e envio | [CHAT 24.05 · Campo de escrever preenchido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2894-5027), [CHAT 24.06 · Mensagem enviando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2894-5128), [CHAT 24.07 · Mensagem não enviada](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2894-5233), [CHAT 24.08 · Campo de escrever sem permissão (referência)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2894-5266) | Inicial, preenchido, enviando, erro, sem permissão | SPEC-023 (confirmar na trilha) |
| Conexão | [CHAT 24.09 · Conversa sem conexão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2894-5416), [CHAT 24.10 · Conversa reconectada](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2894-5533) | Offline, reconectado | — |
| Lista de conversas | [CHAT 24.11 · Mensagem nova sobe para o topo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2894-5571) | Preenchido | — |

Componentes do Design System: Avatar e Button. Componentes do Chat, ainda no arquivo de wireframe: `Chat / Cabeçalho da conversa`, `Chat / Linha de conversa`, `Chat / Balão de mensagem`, `Chat / Campo de escrever`, `Chat / Ícone de conversa` e os ícones `ic/…` (Phosphor Regular).

No envio, o botão de enviar só fica ativo com texto no campo (CHAT 24.05), e a mensagem aparece como "Enviando…" até a confirmação do servidor (CHAT 24.06). O CHAT 24.08 é uma tela de referência: reúne os lugares onde o campo de escrever não aparece (canal geral sem permissão de publicar, pessoa de perfil restrito, conversa só leitura e grupo de que o colaborador saiu ou foi removido), cada um com o aviso que fica no lugar do campo.

> **Divergência resolvida:** vale a tela. A mensagem escrita sem conexão fica como "Esperando a internet" (CHAT 24.09) e é enviada sozinha quando a conexão volta, com o aviso "Internet de volta. N mensagens enviadas." (CHAT 24.10); o "Não enviada · Tentar novamente" (CHAT 24.07) fica para o envio que falha com conexão, e o envio automático segue a regra de sessão do ADR-005 e a idempotência do `clientMessageId` (cenários 2 e 3 da história de usuário 3, FR-010).

## Cenários de usuário e testes *(obrigatório)*

### História de usuário 1 - Enviar e receber uma mensagem de texto na hora (Prioridade: P1)

O colaborador escreve uma mensagem numa conversa e envia. Quem participa da conversa e está com o aplicativo aberto a vê chegar na hora, com autor, data e hora, sem atualizar a tela.

**Por que esta prioridade**: é o coração do Chat; sem isso nenhuma outra funcionalidade do módulo tem uso.

**Teste independente**: dois colaboradores com o aplicativo aberto na mesma conversa; um envia, o outro vê a mensagem em até 2 segundos.

**Cenários de aceite**:

1. **Dado** dois participantes com a conversa aberta, **quando** um envia uma mensagem de texto, **então** o outro a vê chegar sem atualizar a tela, com nome do autor, data e hora (CHAT 24.01; no grupo, com o autor em cada mensagem, CHAT 24.04).
2. **Dado** um participante com o aplicativo aberto em outra tela, **quando** chega mensagem numa conversa dele, **então** a lista de conversas sobe essa conversa para o topo e marca a mensagem como não lida (CHAT 24.11).
3. **Dado** que a mensagem foi enviada, **quando** o autor olha a conversa, **então** a mensagem aparece na posição definida pelo horário do servidor, e não pelo relógio do aparelho.
4. **Dado** o mesmo colaborador conectado em dois aparelhos, **quando** ele envia uma mensagem de um, **então** ela aparece também no outro.
5. **Dado** uma mensagem vazia ou só com espaços, **quando** o colaborador tenta enviar, **então** o envio não acontece.
6. **Dado** uma mensagem acima do limite de tamanho, **quando** o colaborador tenta enviar, **então** o envio é recusado com aviso do limite de 4.000 caracteres (decisão da PO de 2026-11-26).

---

### História de usuário 2 - Só envia quem pode escrever na conversa (Prioridade: P1)

O servidor só aceita a mensagem de quem participa da conversa e pode escrever nela: no canal geral, só quem tem a permissão de publicar (DEC-003 q2); para uma pessoa de perfil restrito, só quem tem a permissão (DEC-015 q1); numa conversa só leitura, ninguém do lado bloqueado.

**Por que esta prioridade**: as regras de quem escreve onde estão decididas e precisam valer no servidor, e não só na tela (constituição, princípio VIII).

**Teste independente**: enviar direto pela API uma mensagem a uma conversa de que o colaborador não participa e conferir a recusa.

**Cenários de aceite**:

1. **Dado** um colaborador que não participa da conversa, **quando** ele tenta enviar uma mensagem a ela, **então** o servidor recusa, e ninguém recebe nada.
2. **Dado** um colaborador sem a permissão de publicar no canal geral, **quando** ele tenta enviar direto na API, **então** o servidor recusa; na tela, o campo de escrever nem aparece (CHAT 24.08).
3. **Dado** um participante removido ou que saiu do grupo, **quando** ele tenta enviar, **então** o servidor recusa; na tela, o campo de escrever dá lugar ao aviso "Você não participa mais deste grupo." (CHAT 24.08).
4. **Dado** um colaborador inativado, **quando** a sessão dele tenta enviar, **então** o servidor recusa (DEC-007 q2).

---

### História de usuário 3 - Falha, sem conexão e reconexão (Prioridade: P2)

O Chat é usado no celular, em hotéis com conexão instável. Quando a conexão cai, o colaborador sabe que está sem conexão; o que ele escreveu não some e é enviado sozinho quando a conexão volta; e, ao voltar, recebe o que chegou enquanto estava fora.

**Por que esta prioridade**: sem isso, a mensagem perdida destrói a confiança no canal, que é o motivo de trocar o WhatsApp (pesquisa, seção 4.5: 56,3% relatam perda de informação).

**Teste independente**: desligar a rede do aparelho, enviar, religar e conferir o envio automático, sem duplicar, e o recebimento do que chegou no intervalo.

**Cenários de aceite**:

1. **Dado** o aparelho sem conexão, **quando** o colaborador abre o Chat, **então** vê o aviso "Sem internet. As mensagens serão enviadas quando a internet voltar." (CHAT 24.09).
2. **Dado** o aparelho sem conexão, **quando** o colaborador envia uma mensagem, **então** ela aparece na conversa como "Esperando a internet" (CHAT 24.09) e não é perdida enquanto o aplicativo estiver aberto.
3. **Dado** mensagens esperando a internet, **quando** a conexão volta, **então** o aplicativo as envia sozinho, na ordem em que foram escritas, cada uma uma única vez, sem duplicar, e mostra "Internet de volta. N mensagens enviadas." (CHAT 24.10).
4. **Dado** mensagens enviadas por outros enquanto o colaborador estava sem conexão, **quando** a conexão volta, **então** o aviso de sem conexão some e elas aparecem na conversa, na ordem certa, sem atualizar a tela (CHAT 24.10).
5. **Dado** uma falha do servidor ao receber a mensagem, com o aparelho conectado, **quando** o envio falha, **então** a mensagem fica marcada como "Não enviada", com a opção "Tentar novamente" (CHAT 24.07), que a envia uma única vez.
6. **Dado** mensagens esperando a internet e nenhuma interação do colaborador dentro da janela de inatividade da sessão (ADR-005), **quando** a conexão volta, **então** o aplicativo não as envia sozinho; na próxima interação, o fluxo de sessão do ADR-005 volta, e elas são enviadas, ou ficam como "Não enviada · Tentar novamente" (CHAT 24.07) se a sessão não puder ser renovada.

---

### Casos de borda

- Duas mensagens enviadas no mesmo instante por pessoas diferentes: todos os participantes as veem na mesma ordem.
- Toque duplo no botão de enviar: a mensagem é gravada uma vez.
- Mensagem enviada a uma conversa em que o autor acabou de ser removido: recusada, com aviso.
- Sessão expirada durante o uso: o envio é recusado, e o aplicativo segue o fluxo de sessão do [ADR-005 — Ciclo de vida dos tokens e sessões](../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md).
- Mensagem só com emoji ou com quebras de linha: é aceita e mostrada como foi escrita.
- Aplicativo fechado com mensagens esperando a internet: elas se perdem, porque nada do Chat fica guardado no aparelho (DEC-017 q4).
- Mensagem esperando a internet recusada pelo servidor quando a conexão volta (por exemplo, o autor saiu do grupo no intervalo): fica como "Não enviada", com o aviso da recusa, e as seguintes continuam sendo enviadas.

## Requisitos *(obrigatório)*

### Requisitos funcionais

- **FR-001**: O sistema DEVE entregar uma mensagem nova a todos os participantes conectados da conversa, sem que eles atualizem a tela.
- **FR-002**: Cada mensagem DEVE registrar autor, conversa e data e hora definidas pelo servidor, e o Chat DEVE exibir autor, data e hora.
- **FR-003**: O servidor DEVE aceitar a mensagem só de quem participa da conversa e pode escrever nela, conforme a SPEC-022, a SPEC-023, a DEC-003 q2 e a DEC-015 q1.
- **FR-004**: O sistema DEVE gravar cada mensagem uma única vez, mesmo quando o aparelho reenvia a mesma mensagem.
- **FR-005**: O sistema DEVE ordenar as mensagens de uma conversa da mesma forma para todos os participantes.
- **FR-006**: O sistema DEVE recusar mensagem vazia e mensagem acima de 4.000 caracteres.
- **FR-007**: Ao reconectar, o aparelho DEVE receber as mensagens que chegaram enquanto estava sem conexão.
- **FR-008**: O sistema DEVE autenticar a conexão em tempo real com a mesma sessão do usuário (ADR-005) e encerrá-la na hora quando o colaborador é inativado, e em até 15 minutos quando a sessão termina por outro motivo (logout em outro aparelho, troca de senha, inatividade).
- **FR-009**: O sistema DEVE entregar a mensagem em todos os aparelhos conectados do mesmo colaborador.
- **FR-010**: O aplicativo DEVE guardar em memória a mensagem enviada sem conexão, mostrá-la como "Esperando a internet" e enviá-la sozinho quando a conexão volta, na ordem em que foi escrita e com a mesma identificação de duplicidade, respeitando a regra de interação da sessão (ADR-005, ADR-043 item 4); o envio que falha com conexão fica como "Não enviada", com "Tentar novamente".

### Entidades principais

- **Mensagem**: texto enviado por um colaborador numa conversa, com autor, conversa, data e hora do servidor e identificação única para evitar duplicidade.
- **Conexão em tempo real**: o vínculo entre um aparelho autenticado do colaborador e o Serviço de Chat, por onde chegam as mensagens novas.

## Critérios de sucesso *(obrigatório)*

### Resultados mensuráveis

- **SC-001**: Em 95% dos envios, a mensagem chega aos participantes conectados em até 2 segundos.
- **SC-002**: Nenhuma mensagem confirmada pelo servidor deixa de aparecer para os participantes da conversa.
- **SC-003**: Nenhuma mensagem é gravada em duplicidade por reenvio do aparelho.
- **SC-004**: Depois de 10 minutos sem conexão, o colaborador vê, ao reconectar, todas as mensagens do intervalo em até 5 segundos.

## Premissas

- O contrato REST do Chat nasce na SPEC-022, com as conversas e os participantes (`docs/04-contratos/openapi/chat.openapi.yaml`), e esta spec espera o merge dela. O contrato do WebSocket do Chat é escrito pelo Tech Lead no `plan.md` desta spec, em `docs/04-contratos/websocket/`, antes do código, junto com as operações REST de mensagens que forem acrescentadas ao contrato da SPEC-022. As outras specs do Chat que dependem do WebSocket ou das mensagens esperam o merge desta.
- Os anexos ficam na [SPEC-029](../029-envio-de-arquivos/spec.md), os status de entrega e leitura na [SPEC-025](../025-status-de-entrega-e-leitura/spec.md), e o carregamento do histórico na [SPEC-026](../026-historico-de-mensagens/spec.md).
- A mensagem que espera a internet ou que não foi enviada fica guardada só enquanto o aplicativo está aberto; mensagens não ficam guardadas no aparelho no MVP (DEC-017 q4).
- Com o aplicativo fechado, o aviso chega pelo push da [SPEC-028](../028-notificacoes/spec.md).
