# Plano de implementação: Indicadores de presença

**Branch da spec**: `feat/SPEC-027-indicadores-de-presenca` | **Data**: 2026-12-10 | **Spec**: [spec.md](spec.md)

**Entrada**: especificação da funcionalidade em `specs/027-indicadores-de-presenca/spec.md`

**Observação**: este arquivo é do Tech Lead (ADR-039, item 4): as decisões técnicas da funcionalidade ficam aqui. Uma dúvida do dev durante a implementação indica que o plano precisa de ajuste.

## Resumo

O colaborador vê se o colega está online ou ausente na conversa 1 pra 1, na busca de colegas e no detalhe do grupo, atualizado sem atualizar a tela, sem "visto por último" e sem presença de inativados nem, para quem não tem a permissão, de quem tem perfil restrito (DEC-017 q1, DEC-018 q2, [ADR-050 — Presença, notificações e mensagens fixadas no Chat](../../docs/02-arquitetura/adrs/ADR-050-presenca-notificacoes-e-fixadas-no-chat.md)). A spec cresce sobre a conexão em tempo real da [SPEC-024](../024-mensagens-em-tempo-real/plan.md), empilhada nesta branch.

- **Presença das conexões.** Cada conexão WebSocket aberta vira uma linha numa tabela `UNLOGGED` do `sura_chat`, renovada pelo batimento da instância e apagada quando vence. Online é ter ao menos uma linha válida. Não há data de saída guardada.
- **Sem piscar.** A conexão fechada fica 15 s em carência antes de contar como ausente, o que cobre a troca de conexão a cada 15 minutos do ADR-043 e as quedas curtas.
- **Entre instâncias.** A mudança é avisada pelo `pg_notify` no canal `chat_realtime` da SPEC-024, só com o identificador; cada instância relê o estado e entrega às conexões que assinam aquele colega.
- **Assinatura pelo WebSocket.** O aparelho envia `presence.subscribe` com os colegas da tela em foco, até 100, e recebe `presence.updated` com o estado inicial e as mudanças. O servidor filtra por quem recebe.
- **Segundo plano.** O aplicativo fecha a conexão ao ir para o segundo plano e reconecta ao voltar.

As decisões técnicas, com as alternativas, estão na [pesquisa](research.md). O ponto de mão única do [R6](research.md#r6-quando-a-permissão-de-quem-recebe-é-conferida), quando a permissão de quem recebe é conferida, foi decidido pelo Tech Lead no [ADR-062](../../docs/02-arquitetura/adrs/ADR-062-mensagens-do-aparelho-na-conexao-e-permissao-da-presenca.md) (PR #209, sem merge).

## Contexto técnico

**Linguagem e versão**: Python 3.12 no backend; JavaScript (React Native com Expo) no aplicativo.

**Dependências principais**: as da SPEC-024, sem dependência nova. O `LISTEN` e o `NOTIFY` vêm do `psycopg` 3; as tarefas de batimento e de varredura usam o `asyncio`, como a verificação de prazo da SPEC-024. No aplicativo, o `AppState` do React Native e o `useFocusEffect` do Expo Router, já usados.

**Armazenamento**: PostgreSQL, banco `sura_chat` (ADR-001). Tabela nova `UNLOGGED` `chat_presence_connections`, na migração `chat_s027_presenca`, sobre a `chat002`. Coluna `realtime_tickets.can_contact_restricted`, em migração própria, depois do merge do #209 (ADR-062). Ver o [modelo de dados](data-model.md).

**Testes**:

- `chat-api`, em `tests/unit`: regra do estado (`online`, `away`, `hidden`), filtro por quem recebe, validação da assinatura, diferença entre o último estado enviado e o atual.
- `chat-api`, em `tests/contract`: `presence.subscribe` e `presence.updated` contra o [Contrato WebSocket do Chat](../../docs/04-contratos/websocket/chat.asyncapi.yaml), com JSON Schema, como os eventos da SPEC-024.
- `chat-api`, em `tests/integration`: tabela, batimento, carência, varredura, autocorreção depois de esvaziar a tabela, inativação, **duas instâncias** sobre o mesmo banco (colega conectado numa, quem assina na outra; queda de uma instância) e **segurança do filtro** (quem não tem a permissão nunca recebe `online` nem `away` de quem tem perfil restrito, nem no estado inicial nem nas mudanças).
- Aplicativo: Jest e React Native Testing Library, com o mock da conexão em tempo real.

**Plataforma alvo**: `chat-api` em contêineres gerenciados (ADR-002), atrás do gateway de API; aplicativo Android, iOS e web.

**Partes afetadas**:

- `services/chat-api`: migração, domínio da presença, repositório, registro de presença da instância (batimento, carência, varredura), assinatura na conexão, roteamento do aviso `presence`, `syncChatMember`, `createRealtimeTicket` (depois do ADR) e configurações;
- `apps/mobile`: cliente em tempo real (segundo plano e assinatura), armazenamento e gancho da presença, mock e as telas da conversa 1 pra 1, da busca e do detalhe do grupo e do canal;
- `.env.example` e `infra/compose/.env.example`: as variáveis `CHAT_PRESENCE_*`;
- no acervo: o Contrato WebSocket do Chat. O Contrato OpenAPI de Chat não muda.

**Metas de desempenho**:

- SC-001 e cenário 1.3: aplicativo fechado ou no segundo plano vira ausente em até 20 s; aparelho sem rede, em até 60 s; instância caída, em até 35 s ([pesquisa, R3](research.md#r3-abertura-fechamento-e-carência)).
- Estado inicial da assinatura em até 500 ms no p95 para 100 colegas, com o cache de perfis aquecido: uma consulta à tabela e a `chat_members`, mais o diretório para os que faltam no cache.
- Batimento: uma gravação por instância a cada 10 s; varredura: uma por instância a cada 5 s.

**Restrições**:

- nenhuma tela, rota, tabela nem log guarda ou mostra a última vez online (FR-002, SC-002, [pesquisa, R9](research.md#r9-logs-e-o-visto-por-último));
- o filtro do perfil restrito é aplicado no servidor e falha fechado: sem conferir o colega, `hidden` (ADR-050, item 2; princípio IV);
- a assinatura não consulta a Auth API e não renova a sessão (ADR-005, ADR-043, item 4);
- nada da presença fica guardado no aparelho (DEC-017 q4).

**Escala e escopo**: o acervo não registra o número de colaboradores nem de conexões simultâneas. A tabela tem uma linha por conexão aberta; o batimento cresce com as conexões da instância, numa gravação só; a entrega do aviso só alcança as conexões que assinam aquele colega. São 2 operações novas no contrato WebSocket e as telas dos frames CHAT 27.01 a 27.07.

## Verificação da constituição

*Conferida antes da Fase 0 e de novo depois do desenho da Fase 1. O ponto de mão única (R6) foi decidido no ADR-062 (PR #209, sem merge); sem violação; um item justificado em [Acompanhamento de complexidade](#acompanhamento-de-complexidade).*

| Princípio | Situação | Como o plano atende |
| --- | --- | --- |
| I. Spec primeiro | Atende | `spec.md` esclarecido e com os frames; plano e contrato antes do código, na mesma branch. A spec aponta a SPEC-022, a SPEC-023 e a SPEC-024 e descreve só a presença |
| II. Contrato primeiro | Atende | O Contrato WebSocket do Chat ganha `presence.subscribe` e `presence.updated`, só acréscimos, com `x-sura-status: APROVADO_NAO_IMPLEMENTADO` ([contracts/README.md](contracts/README.md)). Nenhuma rota REST muda; lint do Redocly do Contrato OpenAPI de Chat sem erro. Mock da conexão pelo ADR-021 |
| III. Dados por serviço | Atende | Tudo no `sura_chat`. A marcação de perfil restrito do colega vem de `lookupUserDirectory` (ADR-045, item 6), com o cache de 60 s, sem cópia guardada |
| IV. Segurança e LGPD | **Cumpre, com o ADR-062 (PR #209)** | O filtro do ADR-050, item 2, é do servidor e falha fechado. A marcação do colega segue o ADR-045, item 6. A permissão de quem recebe é resolvida no ticket e vale até o prazo da conexão (ADR-062, item 2; [R6](research.md#r6-quando-a-permissão-de-quem-recebe-é-conferida)); as tarefas dependentes esperam o merge do #209. Sem "visto por último" (ADR-050, item 1) |
| V. Auditoria e logs | Atende | Presença não é evento de auditoria (ADR-008) nem histórico funcional (ADR-029). Logs JSON com correlação, só com quantidades, sem o colaborador nem a hora de saída ([R9](research.md#r9-logs-e-o-visto-por-último)) |
| VI. Testes em camadas | Atende | Unitários, de contrato dos eventos e de integração, com duas instâncias e o teste de segurança do filtro. Cada cenário de aceite tem teste no `tasks.md`; os tempos do SC-001 têm verificação manual medida |
| VII. Telas e estados | Atende, com uma pendência de tela | Estados ligados aos frames CHAT 27.01 a 27.07. A contagem "· N online" do resumo do grupo (CHAT 27.04) não tem requisito: [decisão pendente](#decisões-pendentes-de-tela-e-escopo) |
| VIII. Clientes sem regra | Atende | O aplicativo só mostra o estado que recebe; o filtro, a carência e o estado são do servidor. O aplicativo esconde a presença sem conexão (CHAT 27.07) |
| IX. Simplicidade | Atende, com justificativa | Sem Redis, sem serviço novo, sem dependência nova; usa o banco e o canal de aviso que o Chat já tem. Uma peça nova, justificada abaixo: batimento e varredura em segundo plano em cada instância |

## Contratos e decisões do acervo

- **Contratos**:
  - alterado: o [Contrato WebSocket do Chat](../../docs/04-contratos/websocket/chat.asyncapi.yaml), com as operações `receberAssinaturaDePresenca` e `enviarPresenca`, as mensagens `presence.subscribe` e `presence.updated` e os esquemas `PresenceStatus`, `PresenceSubscribeMessage` e `PresenceUpdatedEvent`. Resumo em [contracts/README.md](contracts/README.md);
  - sem mudança: o [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml) e o [Contrato OpenAPI de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml).
- **ADRs seguidos**: ADR-001, ADR-002, ADR-005, ADR-007, ADR-008, ADR-012, ADR-021, ADR-022, ADR-029, ADR-031, ADR-042, ADR-043, ADR-044, [ADR-045 — Perfil restrito e Solicitações no Chat](../../docs/02-arquitetura/adrs/ADR-045-perfil-restrito-e-solicitacoes-no-chat.md) e [ADR-050 — Presença, notificações e mensagens fixadas no Chat](../../docs/02-arquitetura/adrs/ADR-050-presenca-notificacoes-e-fixadas-no-chat.md), que já está na `dev`.
- **ADR novo**: [ADR-062](../../docs/02-arquitetura/adrs/ADR-062-mensagens-do-aparelho-na-conexao-e-permissao-da-presenca.md) (PR #209, sem merge), escrito pelo Tech Lead para o R6: complementa o ADR-050, item 2, e revisa o texto do ADR-043, item 1 (a conexão aceita `presence.subscribe` e o `confirmDelivery` da SPEC-025).
- **Dependências de outras specs**:
  - [SPEC-024 — Envio e recebimento de mensagens em tempo real](../024-mensagens-em-tempo-real/plan.md) (sem merge): a conexão, o registro em memória, o canal `chat_realtime`, o ticket e o cliente em tempo real do aplicativo. Empilhada nesta branch (ADR-039, item 3); o PR fica em rascunho até o merge dela, e depois a base passa a ser a `dev`.
  - [SPEC-023 — Solicitações de conversa e perfil restrito](../023-solicitacoes-e-perfil-restrito/plan.md) (sem merge): `chatPermissions` no cache de perfis do `chat-api` e `contactRestricted` na busca. Até o merge dela, o filtro é testado com fixture; a ligação com o código da 023 espera o merge (C5 do mapa do G4).
  - [SPEC-022 — Conversas](../022-conversas/spec.md): `chat_members`, `syncChatMember` e as telas onde a presença aparece. Já na `dev`.
  - A seção "Dependências entre specs" e a coluna "Depende de" do `spec.md` (2026-12-10) citam só a SPEC-024, com "confirmar na trilha". Confirmado: as três linhas da tabela de telas dependem da conexão da SPEC-024. Faltam lá a SPEC-023 (FR-005a, aviso do CHAT 27.03 e a linha "Busca e detalhes") e o #209 (ADR-062); vão na lista de ajustes para a Bianca. Este plano e o `tasks.md` já tratam as duas.

### Decisões do Tech Lead (mapa do G4, seção 9.1)

- **T2 — Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10):** um `message.updated` genérico, da SPEC-031, e eventos próprios só onde o público muda. A presença tem evento próprio, `presence.updated`, filtrado por quem recebe (ADR-050). **Motivo:** um evento por mudança de mensagem multiplicaria os tratadores no aplicativo, e o público diferente exige evento próprio. **Como desfazer:** dividir `message.updated` em eventos específicos, mantendo o genérico por uma versão. Nesta spec, só `presence.updated` e a assinatura; nada de `Message`, `SendMessageInput` nem `message.updated`.
- **T3 — Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10):** cada spec cria a migração Alembic sobre a ponta da própria base, e quem faz o segundo merge refaz o `down_revision`, sem migração de junção de cabeças. **Motivo:** evita reservar números para specs que podem mudar de ordem. **Como desfazer:** nenhuma ação; é só ordem de arquivo. Aqui: `chat_s027_presenca`, com `down_revision` = `20261202_chat002`; a `chat003` da SPEC-023 e as das irmãs também saem da `chat002`.
- **T9 — Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10):** presença numa tabela `UNLOGGED` do `sura_chat`, com a conexão de cada instância renovada por batimento e expirada sozinha; a mudança é avisada entre instâncias por `pg_notify`, como a SPEC-024 faz com as mensagens; sem "visto por último" e com filtro por permissão no servidor (ADR-050). **Motivo:** sem Redis no Chat (princípio IX; o Redis do ADR-009 é da Auth API), e a SPEC-024 já usa `LISTEN` e `NOTIFY`. **Como desfazer:** trocar a tabela por Redis, o que exigiria ADR de infraestrutura. Detalhe em [R1 a R4](research.md#r1-presença-numa-tabela-unlogged-do-sura_chat-uma-linha-por-conexão).
- **T4 (da SPEC-025), usada aqui:** a confirmação de entrega vai pelo WebSocket (operação `receive`). É o mesmo tipo de mensagem do aparelho ao servidor que a assinatura de presença; as duas pedem a revisão do texto do ADR-043, item 1 ([R5](research.md#r5-assinatura-e-entrega-pelo-websocket)).
- **T12 (da SPEC-028), nota:** a SPEC-028 suprime no aplicativo o push da conversa aberta, então a 028 não depende desta spec.

### Decisões técnicas novas (mão dupla, para veto do Tech Lead)

- **D1 — Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10):** a presença chega só pelo WebSocket, por assinatura (`presence.subscribe`, até 100 identificadores, substitui a anterior) e evento (`presence.updated`, com o estado inicial e as mudanças). Sem campo de presença em `searchChatDirectory`, nos participantes nem numa consulta REST pontual. **Motivo:** sem conexão a presença não é mostrada (CHAT 27.07); o filtro fica num caminho só; `ChatProfile` e `Participant`, disputados por outras specs, não mudam. **Como desfazer:** acrescentar um campo opcional de presença em `ChatProfile` ou `Participant` (aditivo). ([R5](research.md#r5-assinatura-e-entrega-pelo-websocket))
- **D2 — Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10):** três estados, `online`, `away` e `hidden`; `hidden` é "sem indicador" e cobre inativado, desconhecido, perfil restrito sem a permissão e presença que não pôde ser conferida (falha fechada). **Motivo:** um valor só para "sem indicador" não revela o motivo, e a busca já mostra quem é restrito (`contactRestricted`). **Como desfazer:** separar os motivos em valores novos do enum (aditivo para o aplicativo, que ignora valores desconhecidos).
- **D3 — Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10):** tempos configuráveis: batimento 10 s, validade da linha aberta 30 s, carência 15 s depois do fechamento, varredura 5 s. **Motivo:** cumprem o "até 1 minuto" do cenário 1.3 e do SC-001 em todos os casos da [tabela do R3](research.md#r3-abertura-fechamento-e-carência) e evitam o pisca-pisca da troca de conexão do ADR-043 (FR-006). **Como desfazer:** mudar as variáveis `CHAT_PRESENCE_*`.
- **D4 — Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10):** o aplicativo fecha a conexão ao ir para o segundo plano e reconecta ao voltar. **Motivo:** cumpre "segundo plano conta como ausente" (decisão da PO de 2026-11-26) sem mensagem nova no contrato; no Android a conexão poderia continuar viva por minutos. **Como desfazer:** manter a conexão e acrescentar uma mensagem do aparelho que marca a conexão como ausente. ([R7](research.md#r7-segundo-plano-o-aparelho-fecha-a-conexão))
- **D5 — Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10):** uma linha por conexão, regravada pelo batimento com `INSERT ... ON CONFLICT`, para a tabela se refazer depois de uma queda do banco; o desligamento ordenado da instância põe as linhas dela em carência; a inativação apaga as linhas na transação do `syncChatMember`. **Motivo:** autocorreção sem rotina à parte e sem pisca-pisca na reimplantação. **Como desfazer:** trocar a regravação por `UPDATE` da validade. ([R2 e R3](research.md#r2-batimento-por-instância-e-autocorreção))
- **D6 — Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10):** o aviso `presence` leva só o identificador; cada instância relê o estado e só envia a cada conexão quando ele difere do último enviado a ela. `occurredAt` é a hora do envio, e os logs de presença levam só quantidades. **Motivo:** avisos repetidos ou fora de ordem não deixam estado errado, e nada vira "visto por último" (SC-002). **Como desfazer:** mandar o estado no aviso. ([R4 e R9](research.md#r4-varredura-e-aviso-da-mudança))

### Decisão de mão única (ADR-062)

- **R6 — quando a permissão de quem recebe é conferida.** Decidido no ADR-062 (PR #209), como recomendado: a Auth API resolve em `createRealtimeTicket`, o ticket guarda `can_contact_restricted`, e a conexão usa esse valor até o prazo dela (no máximo 15 minutos, ADR-043, item 3). Até o merge do #209, o padrão é `false`: a presença de quem tem perfil restrito não é enviada a ninguém, o que é o lado seguro. As tarefas marcadas "espera o merge do #209 (ADR-062)" no `tasks.md` dependem dele, e o PR não recebe merge antes disso. O item 3 do ADR-062 (falha fecha) já se cumpre pelo desenho da SPEC-024: `createRealtimeTicket` só emite o ticket com o `Principal` resolvido pela Auth API e responde 503 sem ela, então não há conexão, nem presença, sem a resolução; e um `Principal` sem a permissão gera o ticket com `can_contact_restricted` falso. O item 1 (mensagens do aparelho) vale para `presence.subscribe` como está no [R5](research.md#r5-assinatura-e-entrega-pelo-websocket).

### Decisões pendentes de tela e escopo

- **Contagem "· N online" no resumo do grupo (CHAT 27.04).** `[NEEDS CLARIFICATION: DEC-097]` (pendente, para a Bianca; recomendação: tirar a contagem do frame). O frame mostra "Grupo · 5 participantes · 3 online", que nenhum requisito pede (o FR-003 fala da presença por participante). Contar exige a presença de todos os participantes, e os grupos não têm limite de tamanho (SPEC-022); contar quem tem perfil restrito revelaria, por diferença, a presença escondida. Recomendação: tirar a contagem do frame. A tarefa do resumo está marcada "espera DEC". O rascunho da DEC está no relatório do planejamento.

### Análise (`/speckit-analyze`, 2026-12-10)

Brechas resolvidas no `tasks.md`: FR-004 sem teste explícito (T022), citação dos campos da conexão no data-model.md (T013), fechamento pelo registro sem chamar a presença (T027, agora sempre no `finally`), batimento logo depois da inativação (T022) e medição dos 95% do SC-001 e do p95 do estado inicial (T045). As brechas do `spec.md` ficaram numa lista para a Bianca, no relatório do planejamento.

Segunda passada (2026-12-10, depois do commit `579f773d` da Bianca e do ADR-062): textos que ainda tratavam o R6 como em aberto (verificação da constituição, `data-model.md` e R5 da pesquisa), item 3 do ADR-062 coberto pelo desenho da SPEC-024 e testado no T041, dependências da seção nova do `spec.md` conferidas.

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/027-indicadores-de-presenca/
├── spec.md
├── plan.md              # Este arquivo
├── research.md          # Fase 0
├── data-model.md        # Fase 1
├── quickstart.md        # Fase 1
├── contracts/README.md  # Fase 1; o oficial fica em docs/04-contratos/
├── checklists/requirements.md
└── tasks.md             # Fase 2 (/speckit-tasks)
```

### Código-fonte (raiz do repositório)

Caminhos sobre a estrutura do `chat-api` da SPEC-022 e da SPEC-024.

```text
services/chat-api/
├── alembic/versions/
│   ├── 20261210_chat_s027_presenca.py            # novo: chat_presence_connections (UNLOGGED)
│   └── 20261210_chat_s027_permissao_no_ticket.py # novo, depois do merge do #209 (ADR-062): realtime_tickets.can_contact_restricted
├── src/chat_api/
│   ├── settings.py                    # CHAT_PRESENCE_HEARTBEAT_SECONDS, _TTL_SECONDS, _GRACE_SECONDS, _SWEEP_SECONDS
│   ├── domain/
│   │   └── presence.py                # novo: PresenceStatus, estado visível a quem recebe, validação da assinatura
│   ├── application/
│   │   ├── presence_service.py        # novo: estado inicial da assinatura e entrega do aviso `presence`
│   │   ├── realtime_notice_router.py  # novo: aviso `message` -> MessageFanout; `presence` -> PresenceService
│   │   ├── member_sync_service.py     # inativação apaga as linhas e avisa; reativação avisa
│   │   ├── realtime_connection_service.py # permissão no ticket (ADR-062, item 2)
│   │   └── ports/presence.py          # novo: PresenceRepository, PresenceNotifier, RestrictedProfileLookup
│   ├── api/
│   │   ├── routes/realtime.py         # laço de recepção: `presence.subscribe`; abertura e fechamento chamam a presença
│   │   ├── realtime_runtime.py        # batimento, varredura, roteador do aviso, desligamento ordenado
│   │   └── schemas/presence.py        # novo: evento `presence.updated`
│   └── infrastructure/
│       ├── postgres_presence_repository.py # novo: gravação, regravação, carência, varredura com SKIP LOCKED, leitura
│       └── realtime/
│           ├── connection_registry.py # assinaturas por conexão e índice inverso
│           └── postgres_notifier.py   # + notify_presence
└── tests/
    ├── unit/test_presence.py
    ├── contract/test_presence_events_contract.py
    └── integration/                    # tabela, carência, varredura, autocorreção, duas instâncias, filtro

apps/mobile/src/
├── services/chat/realtime/
│   ├── realtime-client.js            # fecha no segundo plano; `subscribePresence`; reassina a cada abertura
│   └── realtime-client.mock.js       # responde a `presence.subscribe`
├── features/chat/
│   ├── presence-store.js             # novo: estado em memória, limpo sem conexão
│   ├── usePresence.js                # novo: assinatura da tela em foco
│   └── components/                   # ConversationHeader, ColleagueRow, ParticipantRow: indicador e textos dos frames
└── app/chat/                         # telas da conversa, da busca e dos detalhes (sem rota nova)
```

**Decisão de estrutura**: a regra do estado e do filtro fica no domínio (`presence.py`), sem banco nem HTTP, para o teste unitário e o de segurança. A entrega fica num caso de uso próprio, ao lado da distribuição de mensagens da SPEC-024, e um roteador separa os dois tipos de aviso, sem mexer na lógica da `MessageFanout`. A tabela fica atrás de uma porta, com o adaptador do PostgreSQL. No aplicativo, a presença é um armazenamento à parte, alimentado pelo cliente em tempo real; as telas só leem.

### Ordem de implementação sugerida

1. Trazer de novo a `feat/SPEC-024` (e a `dev`) e conferir os testes do `chat-api`. Contrato WebSocket já alterado.
2. `chat-api`: migração, domínio, repositório, batimento, carência e varredura (FR-001, FR-002, FR-006).
3. Aviso `presence`, assinatura, estado inicial e entrega entre instâncias (FR-003), inativação (FR-005).
4. Filtro do perfil restrito com fixture (FR-005a); ligação com a SPEC-023 depois do merge dela; permissão de quem recebe depois do merge do #209 (ADR-062).
5. Aplicativo: segundo plano, armazenamento, gancho e telas, pelos frames CHAT 27.01 a 27.07.
6. Medição do SC-001 no ambiente local, com o resultado no PR.

## Acompanhamento de complexidade

| Violação | Por que é necessária | Alternativa mais simples descartada porque |
|----------|----------------------|--------------------------------------------|
| Batimento e varredura em segundo plano em cada instância do `chat-api`, com uma tabela `UNLOGGED` | A conexão de um colega pode estar em outra instância, e a instância pode cair sem avisar; a validade renovada é o que faz a presença de uma instância caída vencer sozinha ([pesquisa, R1 a R4](research.md#r1-presença-numa-tabela-unlogged-do-sura_chat-uma-linha-por-conexão)) | Redis com expiração: infraestrutura nova (princípio IX) e ADR próprio. Perguntar às instâncias: não há canal de pergunta e resposta. Presença só na memória: não enxerga as outras instâncias |
