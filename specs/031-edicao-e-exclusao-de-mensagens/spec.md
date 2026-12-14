# Especificação da funcionalidade: Edição e exclusão de mensagens

**Branch da spec**: `feat/SPEC-031-edicao-e-exclusao-de-mensagens`

**Tarefa no Suricato**: SPEC-031 — Edição e exclusão de mensagens

**Criada em**: 2026-11-24

**Entrada**: descrição de quem pediu: "Funcionalidade 'Edição e exclusão de mensagens' do quadro 'Chat - Mapa Mental' do Suricato, com as decisões DEC-004 e DEC-007 q3."

**Módulo**: Chat (sigla `CHAT`, conforme a DEC-009).

## Referências do acervo

- [Decisões do Suricato](https://suricatotask.lovable.app/decisoes):
  - **DEC-004 q1** — editar e excluir só até 15 minutos depois do envio.
  - **DEC-004 q2** — a mensagem excluída deixa o aviso "mensagem apagada", com autor e hora.
  - **DEC-004 q3** — a mensagem editada mostra "(editada)"; a versão anterior fica guardada no banco do Chat, pelo prazo das mensagens (DEC-007 q1), e não aparece para os participantes; a auditoria registra só o fato (quem editou ou excluiu, qual mensagem e quando), sem o texto.
  - **DEC-004 q4** — em grupos e canais, o dono e quem tem permissão de moderação excluem mensagens de outros, com o aviso "removida pela moderação"; na conversa 1 pra 1, só o autor exclui.
  - **DEC-007 q3** — não há exclusão em massa a pedido; cada pessoa exclui as próprias mensagens no prazo da DEC-004.
- [ADR-008 — Retenção e integridade da auditoria](../../docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md): onde o fato da edição e da exclusão é registrado.
- [ADR-023 — Verificação de conteúdo e antimalware](../../docs/02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md): o mesmo princípio de registrar o evento, e não o conteúdo.
- [SPEC-024 — Envio e recebimento de mensagens em tempo real](../024-mensagens-em-tempo-real/spec.md) e [SPEC-022 — Conversas: 1 pra 1, grupos e canais](../022-conversas/spec.md): a mensagem e o dono do grupo.

## Dependências entre specs

Dependências declaradas neste `spec.md` com specs que ainda não têm merge na `dev`:

- SPEC-024 — Envio e recebimento de mensagens em tempo real: a mensagem que é editada ou excluída, e a entrega da edição e da exclusão aos participantes conectados (confirmar na trilha de specs).

## Telas e frames do Figma

Frames da página SPEC 031 — EDIÇÃO E EXCLUSÃO, seção Mobile, do arquivo WIREFRAME ([página](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2887-4617)). Os frames trazem os textos e os estados de cada tela; esta spec não copia propriedades visuais. A forma como "(editada)" e os avisos de mensagem apagada e removida aparecem está no CHAT 31.06 e no CHAT 31.10 (DEC-004 q2 e q3).

| Tela | Frames | Estados que se aplicam | Depende de |
| --- | --- | --- | --- |
| Ações da mensagem | [CHAT 31.01 · Própria mensagem, dentro do prazo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2902-4651), [CHAT 31.02 · Própria mensagem, prazo encerrado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2902-4803), [CHAT 31.03 · Mensagem de outra pessoa, moderação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2902-4928), [CHAT 31.04 · Mensagem de outra pessoa, sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2902-5054) | Inicial, sem permissão (fora do prazo ou mensagem de outra pessoa) | SPEC-024 (confirmar na trilha) |
| Edição | [CHAT 31.05 · Campo com o texto atual](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2902-5188), [CHAT 31.06 · Salva com “(editada)”](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2902-5283), [CHAT 31.07 · Erro: prazo vencido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2902-5388) | Preenchido, sucesso, erro | SPEC-024 (confirmar na trilha) |
| Exclusão e moderação | [CHAT 31.08 · Confirmar exclusão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2902-5443), [CHAT 31.09 · Confirmar remoção (moderação)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2902-5462), [CHAT 31.10 · Mensagem apagada e removida pela moderação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2902-5552) | Confirmação, mensagem apagada, removida pela moderação | SPEC-024 (confirmar na trilha) |
| Sem conexão | [CHAT 31.11 · Ações da própria mensagem sem conexão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2902-5656) | Offline (editar e excluir indisponíveis até reconectar) | SPEC-024 (confirmar na trilha) |

Componentes do Design System: Avatar e Button. Componentes do Chat, ainda no arquivo de wireframe: `Chat / Cabeçalho da conversa`, `Chat / Balão de mensagem`, `Chat / Campo de escrever`, `Chat / Ícone de conversa` e os ícones `ic/…` (Phosphor Regular).

> **Estados sem frame, decididos na DEC-100** (UX/UI, 2026-12-11): na edição com o texto vazio ou só com espaços (cenário 6 da história 1), o botão de salvar fica desabilitado, sem mensagem de erro, como no envio da SPEC-024 (q1); a mensagem de um tipo que esta versão do aplicativo não conhece usa o balão da mensagem apagada (CHAT 31.10), com "Mensagem não suportada nesta versão" e sem ações (q2).

> **Tempo restante e "Enviar como nova mensagem"** (CHAT 31.01 e 31.07): entram na spec pela DEC-090 q1 (2026-12-11), nos cenários 7 e 8 da história 1 e no FR-008 e no FR-009.

## Cenários de usuário e testes *(obrigatório)*

### História de usuário 1 - Editar a própria mensagem em até 15 minutos (Prioridade: P1)

O autor corrige o texto de uma mensagem em até 15 minutos depois do envio. A mensagem passa a mostrar "(editada)", e os participantes veem só o texto novo (DEC-004 q1 e q3).

**Por que esta prioridade**: corrigir um erro de digitação num recado operacional evita retrabalho, e a regra está decidida.

**Teste independente**: enviar, editar dentro de 15 minutos e conferir "(editada)" para os outros; tentar editar depois de 15 minutos e conferir a recusa.

**Cenários de aceite**:

1. **Dado** uma mensagem própria enviada há menos de 15 minutos, **quando** o autor a edita, **então** os participantes veem o texto novo com "(editada)", sem atualizar a tela (CHAT 31.01, 31.05 e 31.06).
2. **Dado** uma mensagem editada, **quando** um participante a olha, **então** não consegue ver a versão anterior.
3. **Dado** uma mensagem própria enviada há mais de 15 minutos, **quando** o autor tenta editar, **então** a opção não aparece (CHAT 31.02), e o servidor recusa a tentativa feita direto na API.
4. **Dado** uma mensagem de outra pessoa, **quando** o colaborador tenta editar, **então** a opção não aparece (CHAT 31.04), e o servidor recusa.
5. **Dado** uma edição, **quando** ela é salva, **então** a auditoria registra quem editou, qual mensagem e quando, sem o texto, e a versão anterior fica guardada pelo prazo da DEC-007 q1.
6. **Dado** uma edição que deixa o texto vazio, **quando** o autor tenta salvar, **então** a edição é recusada; para tirar a mensagem, ele usa excluir. No aplicativo, o botão de salvar fica desabilitado com o texto vazio ou só com espaços, sem mensagem de erro (DEC-100 q1).
7. **Dado** uma mensagem própria ainda no prazo, **quando** o autor abre as ações dela, **então** vê quanto tempo resta para editar e excluir, calculado pela hora que o servidor devolve, e o prazo continua conferido no servidor (CHAT 31.01, DEC-090 q1).
8. **Dado** uma edição recusada porque o prazo venceu, **quando** o autor escolhe "Enviar como nova mensagem", **então** o texto que ele editava é enviado como uma mensagem nova, e a original fica como estava (CHAT 31.07, DEC-090 q1).

---

### História de usuário 2 - Excluir a própria mensagem em até 15 minutos (Prioridade: P1)

O autor exclui uma mensagem em até 15 minutos depois do envio. No lugar dela fica o aviso "mensagem apagada", com autor e hora (DEC-004 q1 e q2).

**Por que esta prioridade**: tirar uma mensagem enviada por engano, como na conversa errada, é necessidade comum; o aviso mantém o histórico confiável.

**Teste independente**: enviar e excluir dentro de 15 minutos e conferir o aviso para os outros participantes.

**Cenários de aceite**:

1. **Dado** uma mensagem própria enviada há menos de 15 minutos, **quando** o autor a exclui, depois de confirmar, **então** os participantes veem "mensagem apagada", com autor e hora, no lugar dela (confirmação no CHAT 31.08; aviso no CHAT 31.10).
2. **Dado** uma mensagem própria enviada há mais de 15 minutos, **quando** o autor tenta excluir, **então** a opção não aparece (CHAT 31.02), e o servidor recusa.
3. **Dado** uma mensagem com anexo, **quando** o autor a exclui, **então** o anexo deixa de aparecer junto com ela.
4. **Dado** uma exclusão, **quando** ela é concluída, **então** a auditoria registra quem excluiu, qual mensagem e quando, sem o texto.
5. **Dado** o colaborador, **quando** procura apagar todas as suas mensagens de uma vez, **então** a opção não existe (DEC-007 q3).

---

### História de usuário 3 - Moderação em grupos e canais (Prioridade: P2)

Em grupos e canais, o dono e quem tem a permissão de moderação excluem mensagens de outras pessoas, a qualquer tempo, e no lugar fica "removida pela moderação". Na conversa 1 pra 1, só o autor exclui (DEC-004 q4).

**Por que esta prioridade**: grupos e canais precisam de alguém para tirar conteúdo indevido; depende da história 2.

**Teste independente**: o dono de um grupo exclui a mensagem de um participante e todos veem "removida pela moderação"; um participante comum tenta excluir a mensagem de outro e é recusado.

**Cenários de aceite**:

1. **Dado** o dono de um grupo, **quando** ele exclui a mensagem de outro participante, **então** todos veem "removida pela moderação" no lugar dela (CHAT 31.03, 31.09 e 31.10).
2. **Dado** um colaborador com a permissão de moderação num canal, **quando** ele exclui a mensagem de outra pessoa, **então** todos veem "removida pela moderação" (CHAT 31.09 e 31.10).
3. **Dado** um participante comum, **quando** tenta excluir a mensagem de outro, **então** a opção não aparece (CHAT 31.04), e o servidor recusa.
4. **Dado** uma conversa 1 pra 1, **quando** um dos dois tenta excluir a mensagem do outro, **então** a opção não existe.
5. **Dado** uma remoção pela moderação, **quando** ela é concluída, **então** a auditoria registra quem removeu, de quem era a mensagem e quando, sem o texto.
6. **Dado** uma mensagem antiga, **quando** o dono a remove pela moderação, **então** a remoção é aceita: o prazo de 15 minutos vale só para o autor, e a moderação remove a qualquer tempo, porque o conteúdo indevido pode ser notado depois (decisão da PO de 2026-11-26).

---

### Casos de borda

- Edição feita no minuto 14 e salva no minuto 16: vale o horário em que o servidor recebe a edição, e ela é recusada se passar dos 15 minutos (CHAT 31.07).
- Mensagem citada numa resposta e depois apagada: o trecho citado mostra "mensagem apagada" ([SPEC-030](../030-mencoes-e-reacoes/spec.md)).
- Mensagem com thread que é apagada: as respostas continuam, com o original como "mensagem apagada".
- Mensagem apagada não aparece na busca ([SPEC-033](../033-busca-no-historico/spec.md)) nem nas fixadas e favoritas ([SPEC-034](../034-mensagens-categorizadas/spec.md)).
- Edição de mensagem só com figurinha ou só com anexo: só a legenda pode ser editada.
- Edições várias vezes na mesma mensagem: todas dentro dos 15 minutos a partir do envio, e cada versão anterior fica guardada.
- Mensagem de um tipo que a versão do aplicativo não conhece: aparece no balão da mensagem apagada, com "Mensagem não suportada nesta versão" e sem ações (DEC-100 q2).

## Requisitos *(obrigatório)*

### Requisitos funcionais

- **FR-001**: O servidor DEVE permitir ao autor editar e excluir a própria mensagem só até 15 minutos depois do envio, contados pelo horário do servidor (DEC-004 q1).
- **FR-002**: A mensagem editada DEVE mostrar "(editada)", e a versão anterior DEVE ficar guardada, invisível aos participantes, pelo prazo da DEC-007 q1 (DEC-004 q3).
- **FR-003**: A mensagem excluída DEVE ser substituída pelo aviso "mensagem apagada", com autor e hora (DEC-004 q2).
- **FR-004**: Em grupos e canais, o dono e quem tem a permissão de moderação DEVEM poder excluir mensagens de outros a qualquer tempo, sem o prazo de 15 minutos, com o aviso "removida pela moderação"; na conversa 1 pra 1, só o autor exclui (DEC-004 q4 e decisão da PO de 2026-11-26).
- **FR-005**: A auditoria DEVE registrar cada edição, exclusão e remoção, com quem fez, qual mensagem e quando, sem o texto (DEC-004 q3 e ADR-008).
- **FR-006**: O sistema NÃO DEVE oferecer exclusão em massa (DEC-007 q3).
- **FR-007**: Edição e exclusão DEVEM chegar aos participantes conectados sem atualizar a tela.
- **FR-008**: As ações da própria mensagem DEVEM mostrar quanto tempo resta para editar e excluir, calculado pela hora que o servidor devolve; o prazo continua conferido no servidor (DEC-090 q1).
- **FR-009**: A edição recusada pelo prazo DEVE oferecer "Enviar como nova mensagem", que envia o texto editado como mensagem nova, sem mudar a original (DEC-090 q1).

### Entidades principais

- **Versão anterior**: o texto da mensagem antes de cada edição, com a data, guardado só no Serviço de Chat.
- **Situação da mensagem**: normal, editada, apagada pelo autor ou removida pela moderação.

## Critérios de sucesso *(obrigatório)*

### Resultados mensuráveis

- **SC-001**: Nenhuma edição ou exclusão do autor é aceita depois de 15 minutos do envio, verificado nos testes de contrato.
- **SC-002**: Nenhum registro de auditoria contém o texto da mensagem.
- **SC-003**: Os participantes conectados veem a edição ou a exclusão em até 2 segundos.

## Premissas

- A permissão de moderação é registrada pelo Serviço de Chat e vinculada aos perfis; o nome fica no `plan.md`.
- A DEC-004 está registrada como decisão de escopo; guardar a versão anterior segue o prazo da DEC-007, que é de mão única e precisa de ADR.
- O dono do grupo é o da SPEC-022.
