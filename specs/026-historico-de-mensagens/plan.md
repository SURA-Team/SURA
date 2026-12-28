# Plano de implementação: Histórico persistente e rolagem

**Branch da spec**: `feat/SPEC-026-historico-de-mensagens` | **Data**: 2026-12-10 | **Spec**: [spec.md](spec.md)

**Entrada**: especificação da funcionalidade em `specs/026-historico-de-mensagens/spec.md`

**Observação**: este arquivo é do Tech Lead (ADR-039, item 4): as decisões técnicas da funcionalidade ficam aqui. Uma dúvida do dev durante a implementação indica que o plano precisa de ajuste. Plano feito no modo direto: as decisões técnicas novas estão aceitas de antemão pelo Tech Lead e listadas em [Decisões técnicas](#decisões-técnicas), para veto.

## Resumo

O colaborador abre uma conversa e rola o histórico até o começo, em trechos, sem perder a posição. Quem saiu, foi removido ou foi transferido continua lendo a conversa até a saída, e as mensagens com mais de 5 anos são apagadas por uma rotina diária. A spec cresce sobre o `chat-api` da [SPEC-022](../022-conversas/spec.md) (em `dev`) e as mensagens da [SPEC-024](../024-mensagens-em-tempo-real/spec.md) (PR #161, sem merge, ponta trazida para esta branch).

- **Paginação por `seq`.** `listConversationMessages` ganha `beforeSeq` (carga das antigas ao rolar) e `aroundSeq` (janela em volta de uma mensagem: primeira não lida, busca, menção, fixada), ao lado do `afterSeq` da SPEC-024, com `hasMoreBefore` e `hasMoreAfter` ([pesquisa, R2](research.md#r2-beforeseq-e-aroundseq-em-listconversationmessages-t6)).
- **Leitura por período.** Cada período de participação guarda o `seq` de entrada e de saída, gravados dentro da trava da conversa; as três leituras da conversa aceitam quem participou e mostram só os períodos dele ([R1](research.md#r1-limites-do-período-de-participação-por-seq) e [R3](research.md#r3-leitura-por-quem-saiu-ou-foi-removido-t7)).
- **Expurgo.** Rotina diária, com prazo configurável (padrão 60 meses), em lotes, com ponto de extensão para as tabelas e os anexos das outras specs ([R7](research.md#r7-expurgo-diário-dos-5-anos-t8-adr-059)).
- **Avisos.** Ação de histórico `propertyInactivated` (CHAT 22.19, DEC-038 q1) e a propriedade de destino no aviso de transferência (CHAT 26.10) ([R4](research.md#r4-aviso-de-propriedade-inativada-chat-2219-dec-036-q2-e-dec-038-q1) e [R5](research.md#r5-propriedade-de-destino-no-aviso-de-transferência-chat-2610)).
- **Aplicativo.** Abre na primeira não lida, carrega acima sem mover a leitura (`FlatList` com `maintainVisibleContentPosition`) e mostra os estados dos CHAT 26.01 a 26.13 ([R6](research.md#r6-abrir-na-primeira-não-lida-e-manter-a-posição-us1-cenários-2-3-e-5-fr-007)).

O aviso de propriedade inativada não está no `spec.md`: entra neste plano pela DEC-036 q2 e pela DEC-038 q1 (modo direto, item 6), como se estivesse no spec, e está na lista de [ajustes do `spec.md`](#ajustes-sugeridos-ao-specmd). Pelo mesmo caminho entra a conversa de que a pessoa saiu na lista de conversas, pela DEC-086 q1 ([DEC-086](#dec-086-conversa-de-que-a-pessoa-saiu-na-lista)).

## Contexto técnico

**Linguagem e versão**: Python 3.12 no `chat-api`; JavaScript (React Native 0.88 com Expo 58) no aplicativo.

**Dependências principais**: as da SPEC-022 e da SPEC-024, sem dependência nova. A rotina de expurgo segue o molde das rotinas `reconcile_members` e `register_permission_catalog`.

**Armazenamento**: PostgreSQL, banco `sura_chat` (ADR-001). Migração `chat_s026_historico` sobre a `20261202_chat002`, sem tabela nova: colunas em `conversation_participants`, `conversations` e `conversation_history`, valor novo no `CHECK` de ações e índice em `messages.created_at`, conforme o [modelo de dados](data-model.md).

**Testes**:

- `tests/unit`: faixas de `seq` dos períodos, os quatro modos de paginação (tamanho de cada lado, ordem, `hasMore*` com `items` vazio), validação dos parâmetros, `viewer` de quem não participa mais, `HistoryEntry` de `propertyInactivated` e de transferência com destino, leitura do prazo do expurgo.
- `tests/contract`: as três operações contra o contrato oficial, nos quatro modos e para quem participa, quem participou e quem nunca participou; ausência de operação de exclusão em massa (FR-005).
- `tests/integration`: conversa de 10.000 mensagens; o **teste de segurança por período** (T7: nunca participou, um período encerrado, dois períodos com intervalo, entrada depois de mensagens antigas, mensagem enviada em concorrência com a remoção, em cada modo de paginação); migração com o preenchimento de `joined_seq` e `left_seq`; expurgo em lotes, com duas execuções ao mesmo tempo e uma extensão de teste; passo de reconciliação da propriedade inativada, idempotente.
- Aplicativo: Jest e React Native Testing Library, com o mock de cliente da SPEC-024 ampliado para os modos novos.

**Plataforma alvo**: `chat-api` em contêineres gerenciados (ADR-002), com a rotina de expurgo agendada uma vez por dia pela plataforma; aplicativo Android, iOS e web.

**Partes afetadas**:

- `services/chat-api`: migração, domínio dos períodos e da janela, repositórios de mensagens, conversas e histórico, `message_service`, `conversation_queries`, `member_sync_service` (destino da transferência e `left_seq`), `member_reconciliation` (passo das propriedades), rotina nova de expurgo e `settings.py`;
- `infra/compose`: serviço da rotina de expurgo num laço diário (`CHAT_MESSAGE_PURGE_INTERVAL_SECONDS`, padrão 86400, só no Compose), como a reconciliação. O agendamento diário na nuvem fica fora, como na SPEC-024 (o repositório ainda não tem Terraform), e fica descrito no README do `chat-api` (SC-003);
- `apps/mobile`: cliente e mock de `listConversationMessages`, `useConversationMessages` com janela, `MessageArea` em `FlatList`, divisões por data e de não lidas, avisos e faixas dos CHAT 26.07 a 26.10 e 22.19, e a linha da conversa só para leitura na lista (`ConversationRow`, DEC-086);
- `.env.example`: `CHAT_MESSAGE_RETENTION_MONTHS` e `CHAT_MESSAGE_PURGE_BATCH_SIZE`;
- acervo: o Contrato OpenAPI de Chat ([contracts/README.md](contracts/README.md)).

**Metas de desempenho**: SC-001 (abrir em até 2 s com mais de 10.000 mensagens) e SC-002 (cada trecho em até 1 s): p95 de `listConversationMessages` abaixo de 300 ms em qualquer modo, com 10.000 mensagens ([R10](research.md#r10-desempenho-sc-001-e-sc-002)). SC-003: expurgo diário, no máximo 1 dia depois do prazo.

**Restrições**:

- a regra de quem vê qual parte é aplicada no servidor, em toda operação (princípio IV, FR-002, SC-004); nenhuma resposta revela mensagem, contagem ou `seq` posterior à saída;
- nada do Chat fica guardado no aparelho (DEC-017 q4);
- o texto das mensagens não vai a log nem à auditoria; o expurgo registra só quantidades (ADR-059, item 7);
- o expurgo apaga de verdade (FR-006): nenhuma gravação que impeça o `DELETE`.

**Escala e escopo**: o acervo não registra o número de colaboradores nem de mensagens. O desenho não depende do tamanho da conversa: toda leitura usa o índice `(conversation_id, seq)` e devolve no máximo 100 mensagens; o expurgo anda em lotes. São 4 operações REST alteradas (as três leituras da conversa e `listConversations`, pela DEC-086), nenhuma nova, e as telas dos CHAT 26.01 a 26.13 e 22.19, mais a linha da lista desenhada pela UX/UI.

## Verificação da constituição

*Conferida antes da Fase 0 e de novo depois do desenho da Fase 1. Sem violação.*

| Princípio | Situação | Como o plano atende |
| --- | --- | --- |
| I. Spec primeiro | Atende | `spec.md` da PO na branch; plano e contrato antes do código. O aviso de propriedade inativada entra pela DEC-038 q1, e a conversa de que a pessoa saiu na lista, pela DEC-086 q1, com ajustes pedidos ao `spec.md` |
| II. Contrato primeiro | Atende | Contrato OpenAPI de Chat alterado nesta branch, só com acréscimos, lint do Redocly sem erro. O texto de `listConversations` (DEC-086) muda antes do código da lista, pela T062 do `tasks.md`. Segue o ADR-010, o ADR-011 (400 com `details.field`), o ADR-012 e o ADR-019, revisto em 2026-12-10 pelo PR #208 (na `dev`) para as três leituras por quem participou. Nenhuma rota ou esquema atribuído a outra spec |
| III. Dados por serviço | Atende | Tudo no `sura_chat`. `target_property_id` guarda só o identificador; o nome e a situação da propriedade vêm de `lookupPropertiesByIds` na consulta, como na SPEC-022 |
| IV. Segurança e LGPD | Atende, com dependências | Leitura por período conferida no servidor, com teste de segurança por período (T7). Decisões de mão única já registradas: ADR-042, item 6 (quem lê o quê), ADR-019 revisto (PR #208, na `dev`) e ADR-059 (retenção, PR #206). O código do expurgo espera o merge do #206 |
| V. Auditoria e logs | Atende | Ler e rolar não são eventos do ADR-008. O expurgo gera uma linha de log técnico por execução, sem identificar mensagens (ADR-059, item 7). O aviso de propriedade inativada é histórico funcional (ADR-029), não auditoria |
| VI. Testes em camadas | Atende | Unitários, de contrato e de integração descritos acima; cada cenário de aceite ganha teste no `tasks.md`; SC-001 e SC-002 medidos pelo [guia de validação](quickstart.md) |
| VII. Telas e estados | Atende, com pendência da UX/UI | Estados dos CHAT 26.01 a 26.13 e 22.19 conferidos no Figma em 2026-12-10 ([Conferência com o Figma](#conferência-com-o-figma)). A linha da lista da DEC-086 ainda não tem frame nem entrada na tabela de telas do `spec.md`: o código dela (T063) espera o frame, e o registro no `spec.md` está nos [ajustes](#ajustes-sugeridos-ao-specmd) |
| VIII. Clientes sem regra | Atende | O aplicativo só pede posições e mostra o que vem; quem vê o quê é decidido no servidor |
| IX. Simplicidade | Atende | Sem tabela nova, sem serviço novo, sem dependência nova. O aviso de propriedade inativada reusa a reconciliação que já existe; o expurgo é uma rotina no molde das que já existem |

## Contratos e decisões do acervo

- **Contratos**: o [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml), com `beforeSeq`, `aroundSeq`, `hasMoreBefore` e `hasMoreAfter` em `listConversationMessages`, a leitura por quem participou em `getConversation`, `listConversationMessages` e `listConversationHistory`, o texto de `listConversations` com as conversas de que a pessoa saiu (DEC-086, T062 do `tasks.md`, ainda a aplicar), quatro campos em `ConversationViewer`, `propertyInactivated` em `HistoryAction` e `toProperty` em `HistoryItem`. O resumo está em [contracts/README.md](contracts/README.md). O [Contrato WebSocket do Chat](../../docs/04-contratos/websocket/chat.asyncapi.yaml) não muda.
- **ADRs seguidos**: ADR-001, ADR-002, ADR-005, ADR-007, ADR-008, ADR-010, ADR-011, ADR-012, [ADR-019](../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) (revisão de 2026-12-10, PR #208), ADR-021, ADR-022, ADR-029, ADR-031, [ADR-042](../../docs/02-arquitetura/adrs/ADR-042-canais-automaticos-e-participacao-no-chat.md) (item 6) e ADR-043; **ADR-059 — Retenção e exclusão das mensagens do Chat**, no PR #206, sem merge.
- **ADR novo desta branch**: nenhum.
- **Decisões do Suricato**: DEC-007 q1 a q3, DEC-015 q3 e q5, DEC-017 q2 a q4, DEC-036 q2, DEC-038 q1 e DEC-086 q1 (decidida em 2026-12-11), na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes).

## Decisões técnicas

### Do mapa de contrato do Chat (seção 9.1)

Respostas do Tech Lead às brechas do planejamento do Chat que esta spec leva ou usa.

| Id | Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10) | Motivo | Como desfazer | Nesta spec |
| --- | --- | --- | --- | --- |
| T6 | A SPEC-026 é dona de `beforeSeq` e `aroundSeq` em `listConversationMessages`, como parâmetros opcionais | Quatro specs saltam para uma mensagem; um dono evita duas formas de paginar | Parâmetros opcionais saem sem quebrar quem não os usa | Leva. Semântica em [R2](research.md#r2-beforeseq-e-aroundseq-em-listconversationmessages-t6) |
| T7 | Ex-participante lê só os períodos em que participou, conferido no servidor (ADR-042 item 6, DEC-017 q2), com teste de segurança por período | Já decidido; só a implementação fica no plano | Não se aplica | Leva. [R1](research.md#r1-limites-do-período-de-participação-por-seq) e [R3](research.md#r3-leitura-por-quem-saiu-ou-foi-removido-t7) |
| T8 | ADR-059 (PR #206): 5 anos do envio, expurgo físico diário e configurável, exclusão lógica pelo autor guardando o texto até o prazo, `unlinkFile` só no expurgo, auditoria sem texto | A DEC-007 q1 pedia ADR | Ver o ADR | Leva o expurgo e o ponto de extensão. [R7](research.md#r7-expurgo-diário-dos-5-anos-t8-adr-059) |
| T3 | Cada spec cria a migração Alembic sobre a ponta da própria base. Quem faz o segundo merge refaz o `down_revision`, sem migração de junção de cabeças | Evita reservar números para specs que podem mudar de ordem | Nenhuma ação: é só ordem de arquivo | Usa: `chat_s026_historico` sobre a `20261202_chat002` |
| T1 | A SPEC-031 é dona de `Message` e `SendMessageInput` (`kind`, `body` opcional); as demais só acrescentam valores de `kind` e campos opcionais | O app do Chat ainda não está nas lojas; com um dono só, cinco specs não disputam o mesmo schema | Voltar `body` a obrigatório antes da primeira publicação do app | Usa: esta spec não toca em `Message` |
| T2 | `message.updated` genérico é da SPEC-031; eventos próprios só onde o público muda | Um evento por mudança multiplicaria os tratadores no app | Dividir `message.updated` em eventos específicos | Usa: esta spec não cria evento |
| T5 | Recibos em tabela própria, apagada com a mensagem (ADR-059, item 3) | Atende a DEC-006 q1 e a DEC-015 q6 sem coluna nova em `messages` | Migração que apaga a tabela | Usa: a SPEC-025 liga a tabela ao expurgo pela regra de chave estrangeira de [R7](research.md#r7-expurgo-diário-dos-5-anos-t8-adr-059) |
| T20 | Busca pelo índice de texto do PostgreSQL, filtrada pelos períodos; o salto até a mensagem usa `aroundSeq` (T6) | Sem OpenSearch (princípio IX) | Trocar o motor de busca, com ADR de infraestrutura | Usa: a SPEC-033 consome `aroundSeq` e deve filtrar pelos mesmos `joined_seq` e `left_seq` |
| T21 | Fixadas: prazo conferido na consulta, limite de 3, até 20 categorias; o expurgo remove as entradas (ADR-059) | DEC-008 q2 e DEC-018 q3 | Rotina de limpeza, se a consulta ficar lenta | Usa: a SPEC-034 consome `aroundSeq` e liga as entradas ao expurgo |

### Novas desta spec (para veto)

Mão dupla pelo teste do `AGENTS.md`: nenhuma remove rota ou campo, todas se desfazem por migração de descida ou por mudança de código, e as que tocam em quem lê o quê só implementam o ADR-042, item 6.

| Id | Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10) | Motivo | Como desfazer |
| --- | --- | --- | --- |
| D1 | Limites do período por `seq` (`joined_seq`, `left_seq`), gravados dentro da trava da conversa, no lugar do filtro por data da SPEC-024 ([R1](research.md#r1-limites-do-período-de-participação-por-seq)) | O `joined_at` e o `left_at` vêm do relógio da instância, e o `created_at`, do banco; a diferença de relógio mostraria mensagem de depois da remoção (SC-004) | Migração de descida remove as colunas; a consulta volta à data |
| D2 | Semântica de R2: um modo por chamada (400 se mais de um), `afterSeq` e `beforeSeq` exclusivos, `aroundSeq` inclusivo com `floor(limit/2)` antes e o resto a partir dele, sem completar um lado com o outro, ordem crescente, sem cursor opaco, `seq` invisível vale como posição e não é erro, `hasMoreBefore` e `hasMoreAfter` em todos os modos | Uma forma só para as SPEC-028, 030, 033 e 034; nenhum código de erro novo; nada revela o que está fora dos períodos | Parâmetros e campos opcionais saem; o `hasMore` da SPEC-024 continua |
| D3 | Quem não participa mais lê `getConversation`, `listConversationMessages` e `listConversationHistory`; as demais operações continuam só para quem participa. Na conversa: `viewer.leftAt` e `leftReason`, permissões falsas, `lastSeq` e `lastMessage` recortados, `hasUnread` falso; nome, dono, `readOnly`, `property` e `participantsCount` de hoje ([R3](research.md#r3-leitura-por-quem-saiu-ou-foi-removido-t7)) | Implementa o ADR-042, item 6, sem tela nova de conversa; a contagem e o dono do momento da saída não são guardados e não são mensagem nem histórico | Voltar o filtro de participação vigente nas três leituras |
| D4 | `viewer.joinedAt` e `viewer.lastReadSeq` para quem participa; a conversa com não lidas abre com `aroundSeq = lastReadSeq + 1`, e a divisão mostra `lastSeq - lastReadSeq` mensagens não lidas ([R6](research.md#r6-abrir-na-primeira-não-lida-e-manter-a-posição-us1-cenários-2-3-e-5-fr-007)) | O aparelho precisa da posição de leitura para o CHAT 26.01 e da entrada para o CHAT 26.07; a conta é a mesma do contador da SPEC-028 (T12) | Campos opcionais saem; o aplicativo abre sempre no fim |
| D5 | `propertyInactivated` gravada pelo passo novo da reconciliação, idempotente por `conversations.property_inactivated_at`, sem item na reativação, visível a quem participou do canal em qualquer período ([R4](research.md#r4-aviso-de-propriedade-inativada-chat-2219-dec-036-q2-e-dec-038-q1)) | Estrutura não avisa o Chat, e o canal não tem participantes vigentes quando a propriedade é inativada: com o recorte por período, ninguém veria o aviso. O item não revela mais que o `property.status` já devolvido | Parar de gravar e esconder o valor no aplicativo; a coluna sai por migração |
| D6 | Propriedade de destino guardada no item de transferência e devolvida como `toProperty` só ao próprio transferido ([R5](research.md#r5-propriedade-de-destino-no-aviso-de-transferência-chat-2610)) | O CHAT 26.10 mostra o destino; a propriedade atual não serve depois de duas transferências | Campo opcional sai; o aviso fica sem o nome |
| D7 | Expurgo: `CHAT_MESSAGE_RETENTION_MONTHS` (padrão 60, mínimo 1, valor inválido impede a rotina), lotes de `CHAT_MESSAGE_PURGE_BATCH_SIZE` (padrão 500) com `FOR UPDATE SKIP LOCKED`, índice em `created_at`, chave estrangeira com `ON DELETE CASCADE` ou `SET NULL` nas tabelas das outras specs e `MessagePurgeExtension.before_delete` para o que precisa de ação fora do banco; log técnico por execução ([R7](research.md#r7-expurgo-diário-dos-5-anos-t8-adr-059)) | Prazo trocável sem código (ADR-059, item 2), sem trava longa, sem apagar tudo por configuração errada, e cada spec liga o próprio dado sem editar a rotina | Desligar o agendamento; a migração de descida remove o índice |
| D8 | Aplicativo: `FlatList` com `maintainVisibleContentPosition` no lugar do `ScrollView` da SPEC-024; trechos de 50; recuperação de lacuna só com a janela no fim; "N mensagens novas" com a janela longe do fim | FR-007 e caso de borda de milhares de mensagens, sem biblioteca nova | Voltar ao `ScrollView`, com a conversa inteira carregada |

### Decisões de 2026-12-14 (para veto)

Mão dupla pelo teste do `AGENTS.md`: só mudam a consulta e o código, sem coluna nova, e o campo devolvido já existe.

| Id | Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-14) | Motivo | Como desfazer |
| --- | --- | --- | --- |
| D9 | Na lista de conversas (DEC-086), a conversa cujo último período está encerrado é ordenada pela data da última mensagem visível para a pessoa (a mesma `lastMessage` recortada de D3) ou, sem mensagem visível, pelo `left_at` do último período; esse mesmo valor sai em `lastActivityAt` e entra no cursor `(lastActivityAt, id)`. Substitui o `LEAST(last_activity_at, left_at)` previsto antes da resposta | A DEC-086 q1 manda a conversa ficar "na posição da última mensagem que ela recebeu"; o `left_at` a poria na data da saída. O `lastActivityAt` devolvido tem de ser o valor da ordem, senão o cursor e a ordem divergem, e o `last_activity_at` da conversa revelaria atividade posterior à saída | Trocar a expressão de ordenação na consulta da lista; sem migração |

### DEC-086: conversa de que a pessoa saiu na lista

**Resposta (DEC-086 q1, UX/UI, 2026-12-11):** "Sim: a conversa continua na lista, na posição da última mensagem recebida, e ao abrir mostra o aviso do CHAT 26.08, 26.09 ou 26.10, só para leitura. A UX/UI desenha o item da lista com a marca de só leitura."

- **Servidor:** `listConversations` passa a trazer as conversas com o último período encerrado, ordenadas pela regra de D9, com o `viewer` de D3 (`leftAt`, `leftReason`, permissões falsas), `lastSeq` e `lastMessage` recortados e `hasUnread` falso. O contrato ganha o texto, sem campo novo, antes do código (T062 do `tasks.md`): hoje a descrição da operação diz que essas conversas "não aparecem".
- **Aplicativo:** a linha da conversa com a marca de só leitura. O frame dessa linha ainda não existe (nenhum frame da página SPEC 026 mostra a lista): o código da linha espera o frame da UX/UI, e o resto segue com o mock.
- Tratada no `tasks.md` como cenário "2.7", pelo plano, como o "2.6".

### Decisões da Fase 2 (Tech Lead, aceitas de antemão no modo direto, 2026-12-14)

- **Períodos anteriores ligados só nas T025 e T047.** Na Fase 2, `message_service` e `conversation_queries` passam só a faixa do período vigente, com o comportamento da SPEC-024; a `lastMessage` de quem saiu e voltou ainda ignora os períodos anteriores. **Motivo:** não invadir T025, T026 e T047. **Como desfazer:** passar `visible_ranges` completo nos dois pontos (é o que T025 e T047 fazem).
- **`hasMoreBefore` com `afterSeq` e `items` vazio** conta a própria mensagem `afterSeq` como "antes" (`seq <= afterSeq`), no `domain/message_window.py` e no mock do app. Com `items` preenchido, dá o mesmo que "menor que o ponto" do data-model. **Motivo:** a página vazia depois do ponto ainda tem o ponto para trás. **Como desfazer:** trocar para `seq < afterSeq` nos dois lados.
- **Descida da migração `chat_s026_historico`** falha se já houver `propertyInactivated` gravado, porque o histórico não aceita exclusão; está comentado na migração. **Motivo:** apagar fato do histórico violaria a regra de só inserção. **Como desfazer:** apagar esses fatos à mão antes de descer.
- **Mock do app até T046 e T063:** a conversa de que a pessoa saiu já aparece na lista sem a marca de só leitura, e abrir chama `markConversationRead`, que responde 404. **Motivo:** a marca espera o frame (T063) e a leitura, a T046. **Como desfazer:** esconder essas conversas no mock até lá.

### Decisões da Fase 3 (Tech Lead, aceitas de antemão no modo direto, 2026-12-14)

- **CHECKs fechados contra NULL.** `property_inactivated_at` exige `channel_kind IS NOT NULL AND channel_kind = 'property'`, e `ck_history_target_property` exige `reason IS NOT NULL` junto de `reason = 'transfer'` (migração `chat_s026_historico`, `models.py` e `data-model.md`). **Motivo:** no grupo, `channel_kind` é NULL e a comparação dava NULL, que o CHECK aceita; o CI acusou. **Como desfazer:** voltar à forma sem `IS NOT NULL` (deixa a brecha).
- **`list_user_participations(conversation_id, user_id)`** na porta e no repositório, fora do plano. **Motivo:** não carregar todos os períodos do canal geral para uma pessoa. **Como desfazer:** filtrar o resultado de `list_participations`.
- **Hook da janela (T027):** com a janela no fim, `goToEnd` só zera a contagem (recarrega só longe do fim); enviar longe do fim chama `goToEnd` antes; `newCount` conta só mensagens de outras pessoas, sem repetir evento; a marca de leitura ao abrir vai até a última mensagem da janela carregada. **Motivo:** o R6 não detalhava esses casos. **Como desfazer:** mudar em `useConversationMessages.js` e no teste `conversation-history.test.js`.
- **T030 junto da T029.** A lógica (`openingPointOf`, `aroundSeq`) está pronta, mas a rota só liga com a `FlatList`, que espera o Figma. **Motivo:** ligar antes abriria no meio do histórico sem como carregar o resto. **Como desfazer:** ligar a rota sozinha.
- **T017 (p95 < 300 ms)** é medido no cliente de teste do CI; se oscilar, marcar como lento ou medir só o repositório.

### Decisões da Fase 4 (Tech Lead, aceitas de antemão no modo direto, 2026-12-14)

- **Passo das propriedades antes dos colaboradores** na reconciliação: consulta toda a Estrutura antes de gravar; sem resposta, não grava nada e sai com código 1. O log ganhou campos `property*`. **Motivo:** Usuários fora do ar não pode impedir o aviso de propriedade inativada. **Como desfazer:** mover o passo para depois dos colaboradores.
- **Repositório além do plano:** `ListedConversation`, `PropertyChannel`, o novo retorno de `list_visible_page` e quatro métodos no repositório de conversas. **Motivo:** a lista precisa da ordem e do recorte de quem saiu (D9) sem consultas por linha. **Como desfazer:** voltar ao retorno antigo e recortar no caso de uso.
- **Só a lógica de T039 e T046 no app** (`history-access.js`, `readOnly` no hook): os avisos CHAT 26.07 a 26.10 e 22.19 esperam o Figma (T048). Até lá, quem saiu vê no rodapé o aviso de cadeado de quem não publica (`lockNoticeOf` só olha `canPublish`); trocar por `departureOf` junto da tela. Para os avisos 26.10 e 22.19, a tela vai carregar `listConversationHistory` também no canal de propriedade.
- **`listConversationMessages` volta a `IMPLEMENTADO` antes da rotina de expurgo.** O texto diz que mensagens com mais de 5 anos "são apagadas por uma rotina diária", que só chega com T052–T056 (#206). **Motivo:** a rotina não é parte da operação. **Como desfazer:** acrescentar "a partir do merge do #206" ao texto; conferir a frase quando a T055 entrar.
- **Decisão (Tech Lead, 2026-12-14): `leftReason: inactivated`.** O enum de `leftReason` ganha `inactivated`, para o período que terminou pela inativação do colaborador; servidor e app o tratam.
  - **Motivo:** sem ele, quem foi inativado e reativado recebia `leftAt` sem motivo.
  - **Como desfazer:** tirar o valor do enum e voltar a omitir `leftReason` nesse caso.
- **Decisão (Tech Lead, 2026-12-14): quando aparece o aviso CHAT 26.07.** No início do histórico (sem mensagens anteriores a carregar), quando `viewer.joinedAt` é posterior a `createdAt` da conversa. A lógica está pronta; o desenho espera o Figma (T046, T048).
  - **Motivo:** a regra que a spec não fixava; mostra o aviso só a quem de fato perdeu o começo.
  - **Como desfazer:** trocar a condição na função do app.

- **Respostas da UX/UI (tarefa "SPEC-026 — Pedidos à UX/UI", Suricato, concluída em 2026-12-15).** Os 8 pedidos foram respondidos no Figma: CHAT 26.14 (linha só leitura na lista, T063), 26.15, 26.16, 26.19 e 26.20 (início do histórico de grupo e canais), 26.17 e 26.21 (inativação, com a troca de dono do FR-010b da SPEC-022), 26.18 (transferência sem destino) e os textos sem gênero dos 26.09, 26.10 e 26.18. Substituem as decisões provisórias sobre esses pontos.
- **Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-15): versão reserva da remoção sem gênero.** Quando o histórico vem sem o nome de quem removeu, a linha diz "Sua participação no {grupo} foi encerrada", alinhada com a faixa do CHAT 26.09. Motivo: o frame não desenha esse caso e o app não sabe o gênero (DEC-026 q7). Como desfazer: trocar o texto em `history-presentation.js`.
- **Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-15): "Criado por" no início do histórico.** Usa quem criou, tirado do histórico; sem o histórico, usa o dono atual. Motivo: o contrato não traz o criador à parte. Como desfazer: trocar a fonte em `HistoryStart`.
- **Pendente (contrato):** o CHAT 26.19 pede "Canal automático da rede {rede}", mas o contrato não traz o nome da rede; o subtítulo fica de fora até haver o campo. A saída por `leftReason: inactivated` continua sem frame próprio na lista e na faixa.

## Dependências e o que espera merge

| Dependência | O que espera | Situação |
| --- | --- | --- |
| SPEC-024 (PR #161) | Nada além da base: a 026 reescreve `message_service`, o repositório de mensagens e o aplicativo da 024, sobre a ponta dela (ADR-039, item 3, um nível), trazida de novo sempre que mudar (T001). O PR #163 fica em rascunho até o merge da 024 | Sem merge |
| PR #206 (ADR-059) | O código do expurgo (rotina, configuração, ponto de extensão) **espera o merge do #206** | Sem merge |
| Revisão do ADR-019 (PR #208) | Nada: a seção dos códigos do Chat já diz que, nas leituras que seguem o ADR-042, item 6, o 404 é para a conversa inexistente e para quem nunca participou. T043 a T045 seguem | Com merge na `dev` (2026-12-13), trazido para esta branch |
| DEC-086 | Nada: decidida "sim" em 2026-12-11 ([DEC-086](#dec-086-conversa-de-que-a-pessoa-saiu-na-lista)) | Decidida |
| Frame da linha da lista (UX/UI, DEC-086) | Só a linha da conversa só para leitura no aplicativo (T063 do `tasks.md`) | Sem frame |
| SPEC-023 | A migração `chat003` também altera `conversation_participants`; quem fizer o segundo merge refaz o `down_revision` (T3) | Sem merge |
| SPEC-027 (PR #164), dependência declarada no `spec.md` | Só tela: o cabeçalho da conversa nos CHAT 26.01 a 26.06 e 26.11 a 26.13 e o frame CHAT 27.06 (cenário 2.4) são da página da SPEC 027. A 026 não implementa presença: usa o cabeçalho como estiver na branch e, na conferência com o Figma (T032 e T048), registra no PR o que do frame depende da 027. O teste do cenário 2.4 (T036, T039) cobre só o histórico e o "(inativo)", que já vêm da SPEC-022 (DEC-007 q2) | Sem merge |
| SPEC-031 (PR #168), dependência declarada no `spec.md` | O aviso "mensagem apagada" e a exclusão uma a uma são da 031 (T1 e T2 do mapa). A 026 devolve a `Message` como a 031 a definir, sem filtrar as apagadas, e o expurgo remove as versões anteriores pela chave estrangeira da tabela da 031 (D7). O cenário 3.3 (T051) confere só que não há exclusão em massa. Quem fizer o segundo merge roda os testes de janela (T014, T015) com as mensagens apagadas da 031 | Sem merge |
| ADR-060 | Nada nesta spec | — |

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/026-historico-de-mensagens/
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

```text
services/chat-api/
├── alembic/versions/20261210_chat_s026_historico.py   # joined_seq, left_seq, property_inactivated_at,
│                                                      # target_property_id, propertyInactivated, ix_messages_created_at
├── src/chat_api/
│   ├── settings.py                         # CHAT_MESSAGE_RETENTION_MONTHS, CHAT_MESSAGE_PURGE_BATCH_SIZE
│   ├── domain/
│   │   ├── participation.py                # joined_seq/left_seq; faixas visíveis de uma pessoa
│   │   ├── message_window.py               # novo: modos de R2, tamanhos dos lados, hasMore*
│   │   └── history.py                      # PROPERTY_INACTIVATED; destino só em participantDeparted/transfer
│   ├── application/
│   │   ├── message_service.py              # listConversationMessages com períodos e modos
│   │   ├── conversation_queries.py         # getConversation, histórico e lista para quem participou; viewer novo
│   │   ├── member_sync_service.py          # destino da transferência no item de histórico
│   │   ├── member_reconciliation.py        # + passo da situação das propriedades (D5)
│   │   ├── message_purge.py                # novo: lotes, extensões, resumo
│   │   └── ports/                          # + MessagePurgeExtension; repositórios ampliados
│   ├── api/
│   │   ├── routes/                         # messages.py, conversations.py, participants.py
│   │   └── schemas/                        # MessagesQuery com os três modos; viewer e HistoryItem
│   ├── infrastructure/
│   │   ├── postgres_message_repository.py  # consulta por faixas de seq; lote do expurgo
│   │   ├── postgres_conversation_repository.py   # joined_seq/left_seq na abertura e no fechamento
│   │   └── postgres_history_repository.py  # exceção de propertyInactivated; target_property_id
│   └── jobs/purge_expired_messages.py      # novo: chat-message-purge
└── tests/                                  # unit, contract e integration

infra/compose/docker-compose.yml            # serviço chat-message-purge

apps/mobile/src/
├── services/chat/chat-service*.js          # beforeSeq e aroundSeq (API e mock)
└── features/chat/
    ├── useConversationMessages.js          # janela: abrir na não lida, carregar antes e depois, ir ao fim
    ├── message-model.js                    # divisões por data e de não lidas
    └── components/
        ├── MessageArea/                    # FlatList com maintainVisibleContentPosition; estados 26.02–26.06, 26.11–26.13
        ├── ConversationRow/                # marca de só leitura na conversa de que a pessoa saiu (DEC-086)
        └── ChatParts/                      # avisos do sistema (26.07–26.10, 22.19) e faixa no lugar do campo de escrever
```

**Decisão de estrutura**: a regra da janela (R2) fica no domínio (`message_window.py`), sem banco, para ser testada sozinha; o repositório só traduz faixas de `seq` em consulta. O expurgo é um caso de uso com porta de extensão, chamado pela rotina, no molde da reconciliação. Nenhuma camada nova.

### Ordem de implementação sugerida

1. Migração, domínio dos períodos (D1) e da janela (D2), com os testes unitários; mock do aplicativo com os modos novos, para o aplicativo andar em paralelo.
2. `listConversationMessages` com os modos, para quem participa hoje (US1 no servidor).
3. Aplicativo: janela, não lidas, rolagem e estados (US1).
4. Destino da transferência (D6), gravação de `propertyInactivated` (D5), leitura por quem participou (D3), a visibilidade do aviso a quem saiu e o teste de segurança por período completo (US2); depois, a lista com as conversas de que a pessoa saiu (DEC-086, D9), com o texto do contrato antes do código.
5. Depois do merge do #206: expurgo (US3, D7).
6. Medições do SC-001 e do SC-002 ([guia de validação](quickstart.md)).

## Conferência com o Figma

Frames abertos pelo MCP do Figma em 2026-12-10 (página SPEC 026 — HISTÓRICO E ROLAGEM e o CHAT 22.19 da página da SPEC 022):

- CHAT 26.01 a 26.13: os estados da tabela do `spec.md` existem como descritos. O 26.01 mostra a contagem "3 mensagens não lidas" (D4); o 26.07, "Você vê as mensagens a partir de quando…" (`viewer.joinedAt`); os 26.08, 26.09 e 26.10 trocam o campo de escrever por uma faixa com a data da saída (`viewer.leftAt`, `leftReason`).
- CHAT 26.10: "Você foi transferido para o Hotel Centro em 28/11/2026" e "O canal do Hotel Centro já está nas suas conversas" pedem a propriedade de destino (D6).
- CHAT 22.19: "A propriedade Hotel Centro foi inativada. O histórico continua disponível.", sem data, e a faixa "Canal só para leitura. Não há participantes nem mensagens novas." (D5).
- Nenhum frame mostra a conversa de que a pessoa saiu na lista. A DEC-086 q1 diz que a UX/UI desenha a linha com a marca de só leitura; a T063 espera esse frame.

## Ajustes sugeridos ao `spec.md`

Para a PO, sem mudar o plano:

1. Incluir o aviso de propriedade inativada na conversa (CHAT 22.19), com um FR e um cenário na história de usuário 2, citando a DEC-036 q2 e a DEC-038 q1.
2. Registrar a resposta da DEC-086 q1 ("sim": a conversa continua na lista, na posição da última mensagem recebida, só para leitura), com um cenário na história de usuário 2 e o frame da linha da lista na tabela de telas, quando a UX/UI o desenhar (princípio VII).
3. Premissas: a DEC-017 já tem o ADR-042 (item 6), e a DEC-007, o ADR-059 (PR #206); trocar "precisa de ADR antes do código" pelos links.
4. História de usuário 2, cenário 3: citar o texto do CHAT 26.10, com a propriedade de destino.
5. História de usuário 3, teste independente: o anexo é da SPEC-029; nesta spec o teste usa uma extensão de expurgo de teste, e o ponta a ponta com anexo fica na SPEC-029.
6. Premissa "o tamanho de cada trecho e a forma de paginação ficam no `plan.md`": pode apontar para a [pesquisa, R2](research.md#r2-beforeseq-e-aroundseq-em-listconversationmessages-t6).
7. História de usuário 1, cenário 2: o CHAT 26.01 mostra a contagem "N mensagens não lidas"; o cenário fala só da "indicação de onde começam as novas". Citar a contagem, se for o desejado.
8. FR-004 e história de usuário 3: anexos e versões anteriores só existem com a SPEC-029 e a SPEC-031; a remoção deles pelo expurgo é testada nessas specs. Registrar como premissa.
9. SC-003: depende de a rotina rodar todo dia em produção; o agendamento na nuvem fica com a infraestrutura (sem Terraform no repositório). Registrar como premissa.

## Acompanhamento de complexidade

Sem violação a justificar.

### Expurgo (depois do merge do #206, 2026-12-14)

- T049, T050 e T052–T057 feitas: rotina `chat_api.jobs.purge_expired_messages`, serviço `chat-message-purge` no Compose, porta `MessagePurgeExtension` (lista vazia), lotes por transação. O ADR-059 confirma o que o tasks.md supôs. O teste de integração da T050 se chama `test_message_purge_postgres.py` (o pytest não aceita dois arquivos com o mesmo nome).
- **Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-14): prazo ou lote inválidos impedem também a subida da API**, não só a rotina.
  - **Motivo:** as variáveis ficam em `ChatSettings`, como as demais; configuração errada falha cedo, no deploy, em vez de passar despercebida até a rotina diária.
  - **Como desfazer:** ler `CHAT_MESSAGE_RETENTION_MONTHS` e `CHAT_MESSAGE_PURGE_BATCH_SIZE` só em `jobs/purge_expired_messages.py`, fora de `ChatSettings`.
