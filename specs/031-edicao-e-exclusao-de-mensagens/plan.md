# Plano de implementação: Edição e exclusão de mensagens

**Branch da spec**: `feat/SPEC-031-edicao-e-exclusao-de-mensagens` | **Data**: 2026-12-10 | **Spec**: [spec.md](spec.md)

**Entrada**: especificação da funcionalidade em `specs/031-edicao-e-exclusao-de-mensagens/spec.md`

**Observação**: este arquivo é do Tech Lead (ADR-039, item 4): as decisões técnicas da funcionalidade ficam aqui. Uma dúvida do dev durante a implementação indica que o plano precisa de ajuste. Planejado no modo direto do Tech Lead, com as respostas às brechas do Chat aceitas de antemão em 2026-12-10, e revisto em 2026-12-14 (análise depois do merge dos PRs #204, #205, #207, #208 e #209 na `dev` e das respostas da DEC-090 e da DEC-100).

## Resumo

O autor edita e exclui a própria mensagem em até 15 minutos depois do envio, e, em grupos e canais, o dono e quem tem a permissão de moderação removem mensagens de outras pessoas a qualquer tempo (DEC-004). Os participantes conectados veem "(editada)", "mensagem apagada" ou "removida pela moderação" sem atualizar a tela.

- **Duas operações REST novas** no recurso da mensagem: `editMessage` (`PATCH`) e `deleteMessage` (`DELETE`). O servidor confere o prazo pelo relógio dele e decide se a exclusão é do autor ou da moderação.
- **O formato da mensagem muda uma vez, para todas as specs do Chat.** Esta spec é dona de `Message` e `SendMessageInput` (T1): cria o discriminador `kind`, torna `body` opcional fora de `kind: text` e põe a mensagem excluída no próprio esquema (`deletion`), sem o texto.
- **Um evento genérico `message.updated`** (T2), com a mensagem completa, entregue pelo mesmo caminho do `message.created` da SPEC-024: `pg_notify` na transação e distribuição em cada instância.
- **Exclusão lógica com versões guardadas** (ADR-059): o texto e as versões anteriores ficam no banco do Chat até o expurgo da SPEC-026, e nenhuma rota os devolve. A auditoria registra só o fato.
- **Aplicativo:** ações da mensagem, modo de edição no campo de escrever, confirmações, avisos no balão e o estado sem conexão, pelos frames CHAT 31.01 a 31.11.

As decisões técnicas, com as alternativas, estão na [pesquisa](research.md).

## Contexto técnico

**Linguagem e versão**: Python 3.12 no backend; JavaScript (React Native com Expo) no aplicativo.

**Dependências principais**: as da SPEC-024, sem dependência nova no `chat-api` nem no aplicativo.

**Armazenamento**: PostgreSQL, banco `sura_chat` (ADR-001). Migração nova `20261210_chat031` sobre a `chat002` da SPEC-024: colunas novas em `messages` e a tabela `message_versions`, conforme o [modelo de dados](data-model.md).

**Testes**:

- `chat-api`, em `tests/unit`: prazo, quem edita, quem exclui, quem modera, montagem do aviso por lista fechada de campos, `canModerateMessages`, auditoria sem texto e o repositório de versões sem leitura.
- `chat-api`, em `tests/contract`: `editMessage`, `deleteMessage`, `Message` e `MessagePreview` com `kind` e `deletion`, `sendMessage` com `kind`, o `message.updated` contra o AsyncAPI e a ausência de rota de exclusão em massa.
- `chat-api`, em `tests/integration`: versões gravadas, exclusão lógica com o texto guardado, edições e exclusão simultâneas, o prazo pelo relógio do banco, o aviso `messageUpdated` só depois do commit e a distribuição com o filtro de entrada.
- Aplicativo: Jest e React Native Testing Library, com o mock de cliente e o mock da conexão em tempo real da SPEC-024.

**Plataforma alvo**: `chat-api` em contêineres gerenciados (ADR-002); aplicativo Android, iOS e web.

**Partes afetadas**:

- `services/chat-api`: domínio da mensagem, caso de uso de edição e exclusão, permissões, repositório, aviso entre instâncias, distribuição, auditoria, rotas e migração;
- `apps/mobile`: cliente REST e mock, modelo da mensagem, conversa aberta e componentes do balão, das ações e do campo de escrever;
- no acervo: o Contrato OpenAPI de Chat, o Contrato WebSocket do Chat e o README dos contratos OpenAPI, já alterados nesta branch ([contracts/README.md](contracts/README.md));
- o `README.md` do `chat-api`, com a variável `CHAT_MESSAGE_EDIT_WINDOW_SECONDS`, e o `.env.example`.

**Metas de desempenho**:

- SC-003: em 95% das edições e exclusões, entrega aos conectados em até 2 segundos, pelo mesmo caminho do SC-001 da SPEC-024.
- `editMessage` e `deleteMessage` com p95 abaixo de 300 ms com as dependências respondendo, a mesma meta do `sendMessage`.

**Restrições**:

- o prazo é conferido no servidor, pelo relógio do banco (FR-001, SC-001);
- nenhuma rota, evento, log ou auditoria leva o texto de uma mensagem excluída nem uma versão anterior (FR-002, FR-005, SC-002, ADR-059, item 6);
- a exclusão é lógica e o expurgo é da SPEC-026 (ADR-059, itens 2 e 5);
- nada do Chat fica guardado no aparelho (DEC-017 q4): sem fila de edição ou exclusão sem conexão.

**Escala e escopo**: as mesmas da SPEC-024. Uma edição ou exclusão custa o mesmo que um envio: uma gravação, um aviso e uma escrita por conexão aberta. São 2 operações REST, 1 evento, 1 permissão e os frames CHAT 31.01 a 31.11.

## Verificação da constituição

*Conferida antes da Fase 0, de novo depois do desenho da Fase 1, depois do `/speckit-analyze` e na análise de 2026-12-14. Sem violação de princípio. A DEC-090 e a DEC-100 foram decididas em 2026-12-11, e o `spec.md` recebeu as respostas (FR-008, FR-009, cenários 1.7 e 1.8, o cenário 1.6 e o caso de borda do tipo desconhecido), porque um comportamento de tela fora da spec violaria os princípios I e VII. Fica em aberto, para o Tech Lead, a divergência D-031-1 com o ADR-019 ([Pendências](#pendências-de-tela-e-escopo)), sem efeito no modelo de dados.*

| Princípio | Situação | Como o plano atende |
| --- | --- | --- |
| I. Spec primeiro | Atende | `spec.md` na branch; plano e contratos antes do código. A DEC-090 (tempo restante e "Enviar como nova mensagem") e a DEC-100 (estados sem frame) estão no `spec.md` desde 2026-12-14. A divergência D-031-1 com o ADR-019 fica com o Tech Lead ([Pendências](#pendências-de-tela-e-escopo)) |
| II. Contrato primeiro | Atende | OpenAPI e AsyncAPI alterados nesta branch, antes do código, com ADR-010 (`camelCase`), ADR-011 (400 estrito; `additionalProperties: false` mantido), ADR-012 (`/api/v1`) e ADR-019 (403 com `requiredPermission`, 404 sem revelar). `kind` obrigatório e `body` opcional não quebram o app publicado, porque o aplicativo do Chat ainda não está nas lojas (T1). Mocks pelo ADR-021 |
| III. Dados por serviço | Atende | Tudo no `sura_chat`; nenhum dado copiado de outro serviço. A permissão vem da Auth API, como as demais do Chat |
| IV. Segurança e LGPD | Atende, depende do ADR-059 e do ADR-063 | Retenção e exclusão de mão única no ADR-059 (#206); a permissão de moderação e quem modera, no ADR-063 (#210); as tarefas que dependem deles esperam o merge. Moderação conferida no servidor; a permissão nova entra no catálogo (ADR-007, ADR-030). Quem moderou não aparece na API. Texto fora de logs e auditoria |
| V. Auditoria e logs | Atende | "Alterações de cadastro", sem texto (ADR-008, ADR-059, item 7). Histórico funcional sem mudança (ADR-029). Logs JSON com correlação, levada no aviso entre instâncias |
| VI. Testes em camadas | Atende | Unitários, de contrato (REST e evento) e de integração; cada cenário de aceite com teste no `tasks.md`; SC-003 com medição manual no PR |
| VII. Telas e estados | Atende | A spec liga os estados aos frames CHAT 31.01 a 31.11. Os dois estados sem frame (edição com o texto vazio e tipo desconhecido) foram decididos pela UX/UI na DEC-100 e estão no `spec.md` |
| VIII. Clientes sem regra | Atende | O aplicativo usa `editableUntil` e `viewer.canModerateMessages`, calculados no servidor, para mostrar as ações; o servidor confere tudo de novo |
| IX. Simplicidade | Atende | Sem serviço, dependência, fila nem infraestrutura nova. Uma tabela, duas rotas, um evento genérico no lugar de um por mudança |

## Contratos e decisões do acervo

- **Contratos** (alterados nesta branch; resumo em [contracts/README.md](contracts/README.md)):
  - [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml), 0.3.0: `editMessage`, `deleteMessage`, `MessageKind`, `MessageDeletion`, `EditMessageInput`, `Message`, `MessagePreview`, `SendMessageInput`, `ConversationViewer.canModerateMessages`, `ConversationOrMessageNotFound`, `MESSAGE_WINDOW_EXPIRED` e a permissão `chat.messages.moderate`;
  - [Contrato WebSocket do Chat](../../docs/04-contratos/websocket/chat.asyncapi.yaml), 0.2.0: `message.updated`;
  - [README dos contratos OpenAPI](../../docs/04-contratos/openapi/README.md): a permissão nova na tabela do Chat.
- **ADRs seguidos**: ADR-001, ADR-007, ADR-008, ADR-010, ADR-011, ADR-012, ADR-019 (com `MESSAGE_NOT_FOUND` na classe Chat desde o merge do #208), ADR-021, ADR-029, ADR-030, ADR-042, o [ADR-062 — Mensagens do aparelho na conexão em tempo real e permissão de quem vê a presença](../../docs/02-arquitetura/adrs/ADR-062-mensagens-do-aparelho-na-conexao-e-permissao-da-presenca.md) (#209, com merge; o item 1 mantém editar e apagar pelo REST, como aqui) e, nas branches, ADR-043 (#161), ADR-059 (#206) e ADR-063 (#210). O ADR-059 fica, depois do merge, em [`docs/02-arquitetura/adrs/ADR-059-retencao-e-exclusao-de-mensagens-do-chat.md`](../../docs/02-arquitetura/adrs/ADR-059-retencao-e-exclusao-de-mensagens-do-chat.md). O #206 também traz o ADR-060 (push), sem efeito nesta spec.
- **Sem ADR novo**: as decisões de mão única desta spec (prazo de guarda, exclusão lógica, auditoria sem texto) estão no ADR-059.
- **Decisões do Suricato**: DEC-004 q1 a q4, DEC-007 q1 e q3, DEC-017 q3 e q4, DEC-090 q1, DEC-100 q1 e q2 e a decisão da PO de 2026-11-26 (moderação a qualquer tempo). Nenhuma pendente.

## Decisões do Tech Lead

As respostas às brechas do Chat que esta spec leva (mapa do Chat, seção 9).

**T1 — dono de `Message` e `SendMessageInput`.** Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10): a SPEC-031 é dona de `Message` e `SendMessageInput`. Ela cria o discriminador `kind` (valor inicial `text`) e torna `body` opcional, obrigatório só em `kind: text` não apagada. As demais specs só acrescentam valores de `kind` e campos opcionais. O app trata `kind` desconhecido como "mensagem não suportada nesta versão". Forma aplicada: [pesquisa, R1](research.md#r1-o-formato-da-mensagem-kind-body-opcional-e-o-aviso-de-excluída).
Motivo: o app do Chat ainda não está nas lojas, então tornar `body` opcional é mão dupla. Com um dono só, cinco specs não disputam o mesmo schema.
Como desfazer: voltar `body` a obrigatório antes da primeira publicação do app, com mensagens sem corpo recebendo um texto padrão.

**T2 — evento genérico.** Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10): um evento `message.updated` genérico, com a `Message` completa, criado pela 031. Eventos próprios só onde o público muda: recibo, só ao autor (025); contadores e silêncio, só aos aparelhos da pessoa (028); presença (027); fixação (034). Nenhum deles é criado aqui. Forma aplicada: [pesquisa, R6](research.md#r6-evento-messageupdated-e-a-entrega).
Motivo: um evento por mudança de mensagem multiplicaria os tratadores no app. O público diferente exige evento próprio.
Como desfazer: dividir `message.updated` em eventos específicos, mantendo o genérico por uma versão.

**T3 — migração.** Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10): cada spec cria a migração Alembic sobre a ponta da própria base. Quem faz o segundo merge refaz o `down_revision`, sem migração de junção de cabeças. Aqui: `20261210_chat031`, sobre a `20261202_chat002` ([pesquisa, R11](research.md#r11-migração)).
Motivo: evita reservar números para specs que podem mudar de ordem.
Como desfazer: nenhuma ação: é só ordem de arquivo.

**T8 — retenção e exclusão.** Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10): ADR-059 (PR #206): 5 anos do envio, expurgo físico diário e configurável, exclusão lógica pelo autor guardando o texto até o prazo, `unlinkFile` só no expurgo, auditoria sem texto. Aqui: exclusão lógica e versões guardadas; o expurgo físico é da SPEC-026 ([pesquisa, R5](research.md#r5-versões-anteriores-e-exclusão-lógica)).
Motivo: a DEC-007 q1 pedia ADR.
Como desfazer: ver o ADR-059.

**T17 — prazo, moderação, versões, mídia e auditoria.** Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10): janela de 15 minutos medida pelo relógio do servidor. A permissão de moderação tem nome no `plan.md` da 031 e entra no catálogo do Chat: **`chat.messages.moderate`**, sem escopo ([pesquisa, R9](research.md#r9-permissão-de-moderação)). Na conferência da etapa 9, o Tech Lead reclassificou a permissão nova e a regra de quem modera como de mão única, por tocar em permissões (princípio IV): estão no [ADR-063 — Moderação e fixação de mensagens no Chat](../../docs/02-arquitetura/adrs/ADR-063-moderacao-e-fixacao-de-mensagens-no-chat.md) (PR #210, sem merge), itens 1 a 3 e 5 a 7, e o código que autoriza a remoção pela moderação espera o merge dele. As versões anteriores ficam numa tabela própria, `message_versions` (ADR-059). Na mídia, só a legenda é editável: `editMessage` só troca `body`, e a spec dona de cada `kind` diz se a legenda é editável. A auditoria vai em "Alterações de cadastro", sem texto (ADR-059, item 7).
Motivo: DEC-004; relógio do app não é confiável.
Como desfazer: ajustar a janela por configuração (`CHAT_MESSAGE_EDIT_WINDOW_SECONDS`).

## Decisões técnicas novas (mão dupla, para veto do Tech Lead)

Aplicadas neste plano pela recomendação; o Tech Lead pode vetar no relatório da etapa.

| Id | Decisão | Motivo | Como desfazer |
| --- | --- | --- | --- |
| N1 | `Message` e `SendMessageInput` mantêm `additionalProperties: false`; a extensibilidade vem de cada spec acrescentar o campo ao contrato na branch dela. O app ignora campos desconhecidos ([R1](research.md#r1-o-formato-da-mensagem-kind-body-opcional-e-o-aviso-de-excluída)) | ADR-011 na entrada; na resposta, o teste de contrato pega o vazamento do texto apagado | Tirar o `false` da resposta, com um teste próprio de vazamento |
| N2 | `editableUntil` na mensagem, só para o autor ([R3](research.md#r3-prazo-de-15-minutos-pelo-relógio-do-servidor)) | O app esconde as ações e mostra o tempo restante da DEC-090 sem copiar a regra dos 15 minutos (princípio VIII) | Tirar o campo opcional; o app passa a somar 15 minutos a `createdAt` |
| N3 | Excluir a própria mensagem não exige `canPublish`; editar exige ([R4](research.md#r4-quem-edita-e-quem-exclui)) | Editar é publicar texto novo; apagar o próprio envio por engano não deve depender da liberação | Exigir `canPublish` também na exclusão, mudando uma condição no domínio |
| N4 | A própria mensagem segue sempre a regra do autor, com prazo, mesmo para o dono ou quem tem a permissão | A moderação é sobre mensagens de outros (DEC-004 q4); evita dois avisos para o mesmo caso | Permitir à moderação remover a própria mensagem depois do prazo |
| N5 | Uma operação `deleteMessage` para autor e moderação; o servidor decide pelo autor ([R2](research.md#r2-rotas-de-editar-e-excluir)) | Uma rota a menos; o autor não escolhe o tipo de aviso | Separar a rota da moderação, mantendo a atual por uma versão |
| N6 | `viewer.canModerateMessages` em `ConversationViewer` | O app não recalcula quem modera (princípio VIII) | Tirar o campo opcional |
| N7 | Códigos novos `MESSAGE_WINDOW_EXPIRED` (409) e `MESSAGE_NOT_FOUND` (404); o restante reaproveita `CONVERSATION_ACTION_NOT_ALLOWED` e `FORBIDDEN` ([R10](research.md#r10-códigos-de-erro)) | Regra de crescimento do ADR-019: o app age diferente nos dois casos novos | Trocar pelos códigos genéricos, com o app tratando pela mensagem |
| N8 | Repetição sem mudança responde 200, sem gravar, sem evento e sem auditoria | Nova tentativa depois de falha de rede não duplica versão nem auditoria | Responder 409 na repetição |
| N9 | Recuperação das mudanças ao reconectar: a página mais recente da conversa aberta; a remoção antiga aparece ao reabrir a conversa ([R6](research.md#r6-evento-messageupdated-e-a-entrega)) | A edição tem janela de 15 minutos; sem contador de mudanças nem rota nova | Acrescentar um contador de mudanças por conversa e um parâmetro de busca |
| N10 | `message.updated` só a quem entrou na conversa até o envio da mensagem | DEC-017 q3: quem entrou depois não vê a mensagem | Não se aplica: é regra já decidida, só aplicada ao evento novo |
| N11 | Migração com identificador pelo número da spec (`chat031`), e não por sequência | Duas specs em paralelo não escolhem o mesmo `chat004` | Renomear no merge |
| N12 | `kind` sem `CHECK` da lista no banco; validado no domínio | Cinco specs não disputam a mesma restrição | Acrescentar o `CHECK` numa migração |

## Pendências de tela e escopo

Decididas em 2026-12-11 e aplicadas no `spec.md` e no `tasks.md` em 2026-12-14:

- **DEC-090 q1** (escopo, decidida por Bee): o tempo restante do CHAT 31.01 e o "Enviar como nova mensagem" do CHAT 31.07 entram, com FR e cenário (FR-008, FR-009, cenários 1.7 e 1.8). Tarefas T045 e T046.
- **DEC-100 q1** (tela, decidida por Bee): na edição com o texto vazio ou só com espaços, o botão de salvar fica desabilitado, sem mensagem de erro, como no envio da SPEC-024 (cenário 1.6). Tarefa T044. O servidor continua recusando com 400.
- **DEC-100 q2** (tela, decidida por Bee): a mensagem de `kind` desconhecido usa o balão da mensagem apagada (CHAT 31.10), com "Mensagem não suportada nesta versão" e sem ações (caso de borda do `spec.md`). Tarefa T075.

**Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-14) — o tempo restante vem de `editableUntil`.** A DEC-090 q1 diz "calculado pela hora de envio que o servidor devolve". O aplicativo calcula o tempo restante por `editableUntil` (N2), que o servidor devolve já somado à janela, e não somando 15 minutos a `createdAt`.
Motivo: o mesmo valor esconde as ações (CHAT 31.02) e conta o tempo (CHAT 31.01); somar no aplicativo copiaria a regra dos 15 minutos (princípio VIII) e erraria se a janela mudar por configuração.
Como desfazer: o aplicativo passa a somar a janela a `createdAt`, sem mudar o contrato.

**Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-14) — o erro do prazo vencido fica abaixo do balão, como o CHAT 31.07.** A T042 e a T046 punham o erro e "Enviar como nova mensagem" no campo de escrever; o frame os desenha abaixo do balão da mensagem, com o campo de escrever vazio. No 409 do prazo, o campo sai do modo de edição, a `MessageArea` recebe o erro pelo `messageId` e o balão mostra o aviso e "Enviar como nova mensagem", que envia o texto da edição recusada com um `clientMessageId` novo (FR-009). O estado continua em `useMessageEditDraft.js`.
Motivo: tela e layout são do frame (item 8 de Spec-Driven Development do AGENTS.md); o plano só tinha listado os arquivos.
Como desfazer: devolver o erro ao `Composer`, mantendo o campo em edição, e tirar a propriedade de erro da `MessageArea` e do `MessageBubble`.

**D-031-1 — Que código recebe quem edita uma mensagem já excluída, e o que responde a exclusão repetida?** Decisão (Tech Lead, 2026-12-14), aceitando a recomendação:

- Editar a excluída responde 404 `MESSAGE_NOT_FOUND`, como o ADR-019 e a D-034-4. No aplicativo, esse 404 na edição fecha o modo de edição e recarrega a página mais recente, que mostra o aviso, em vez de tirar a mensagem da tela.
- A exclusão repetida continua com 200 e o aviso (N8), para a nova tentativa depois de falha de rede não virar erro; o ADR-019, na revisão do #210, registra essa exceção.
- **Motivo:** uma só regra para a excluída nas specs do Chat, sem perder a repetição segura da exclusão.
- **Como desfazer:** voltar `editMessage` a 409 `CONVERSATION_ACTION_NOT_ALLOWED` no contrato, na R4, na R10 e nas tarefas T051 e T052, e tirar a exceção do ADR-019.
- Ajustados: contrato (`editMessage`, `deleteMessage`, `MessageNotFound`, `ConversationConflict`), R4, R10, T049, T051 e T052.

**Decisões da Fase 2 (Tech Lead, aceitas de antemão no modo direto, 2026-12-14).** Cada uma com Motivo e Como desfazer:
- **`editableUntil` chega à montagem por um campo novo em `MessageView` e por `partial` nos dois eventos**, mantendo nome e assinatura de `present_message`. Motivo: menor mudança no arquivo dividido. Desfazer: passar a janela como argumento de `present_message`.
- **`kind` desconhecido é recusado no esquema (400, campo `kind`) e de novo no domínio; `body: null` e `kind: null` explícitos valem como ausentes.** Motivo: erro de validação no ponto de entrada, como o ADR-011. Desfazer: tirar a validação do esquema.
- **`docker-compose.yml` passa `CHAT_MESSAGE_EDIT_WINDOW_SECONDS` ao contêiner** (2 linhas, fora da T004). Motivo: sem elas, o valor do `.env` não chega. Desfazer: tirar as 2 linhas.
- **App em arquivos próprios:** `message-change-model.js` (no lugar de `message-model.js`, dividido), `message-change-types.js` e `realtime/message-updated-events.js`; `chat.messages.moderate` entra em `permissions-service.js` e nas fixtures, pelo item 1 do ADR-063 (#210). Motivo: menos conflito com a 032 e a 034. Desfazer: mover para os arquivos divididos.
- **T022 (menu de ações) espera o Figma e o formato das seções com a 034 (N15).** O 404 da D-031-1 na edição fecha o modo de edição na T042 (tela).

**Decisões da Fase 3 (Tech Lead, aceitas de antemão no modo direto, 2026-12-14).** Cada uma com Motivo e Como desfazer:
- **Ordem das recusas na edição:** excluída (404 `MESSAGE_NOT_FOUND`), canal geral sem permissão (403), não é o autor (409), sem `canPublish` (409), `kind` não editável (409 `CONVERSATION_ACTION_NOT_ALLOWED`, como o contrato) e prazo (409 `MESSAGE_WINDOW_EXPIRED`). Motivo: a ordem do ADR-019. Desfazer: reordenar `edit_refusal` em `domain/message.py`.
- **As tarefas que esperam o #206 são escritas antes do merge**, como o tasks.md prevê: o #206 só traz documentos (ADR-059, ADR-060, revisão do ADR-054). Só o merge do PR espera. Testes que dependem do núcleo levam a marca `requires_edit_core` (`tests/support/chat_edit.py`) até ele existir.
- **App, recusas na edição:** 404 da conversa, 403 e 409 `CONVERSATION_ACTION_NOT_ALLOWED` fecham o modo de edição e usam a mesma recusa do envio da 024. Motivo: o plano não definia; segue o envio. Desfazer: tratar cada código em `useMessageEditDraft.js`.
- **App, prazo vencido com a edição aberta:** o salvar continua habilitado, e o servidor recusa com 409 (que oferece "Enviar como nova mensagem"). Motivo: quem confere o prazo é o relógio do servidor. Desfazer: bloquear o salvar pelo relógio do aparelho em `useEditWindowRemaining.js`.
- **Repetição da edição depois do prazo:** as recusas vêm antes da repetição (ordem da T037), então a nova tentativa de uma edição já salva que chega depois do prazo recebe 409 `MESSAGE_WINDOW_EXPIRED`, e não 200. Motivo: o prazo é a regra de negócio, e o app já trata o 409 oferecendo "Enviar como nova mensagem"; o texto salvo continua lá. Desfazer: em `message_change_service.py`, responder 200 ao autor quando o texto pedido é igual ao gravado, antes de conferir o prazo.
- **Migração `20261210_chat031`:** `message_versions` ganhou um CHECK `version >= 1`, além do índice único `(message_id, version)`; a versão é `MAX + 1` com a linha da mensagem travada. Desfazer: tirar o CHECK.
- **App com só a lógica pronta, sem marcar no tasks.md** (as telas esperam o Figma e a T022): T040 (testes de comportamento), T042, T044, T045 e T046 (`useMessageEditDraft.js`, `useEditWindowRemaining.js`; `applyUpdated` e `refreshLatest` no retorno de `useConversationMessages.js`).

**Decisões da Fase 4 (Tech Lead, aceitas de antemão no modo direto, 2026-12-14).** Cada uma com Motivo e Como desfazer:
- **Ordem na exclusão:** relógio do banco, participação (404), `lock_for_change` (404 `MESSAGE_NOT_FOUND`), já excluída (200 com o aviso, sem gravar, sem evento, sem auditoria, mesmo depois do prazo — D-031-1), mensagem de outra pessoa (409) e prazo (409 `MESSAGE_WINDOW_EXPIRED`). O perfil do autor é lido depois do commit, para não segurar a trava. Desfazer: reordenar `delete_message` em `message_change_service.py`.
- **Mensagem de outra pessoa até a T069:** responde 409 `CONVERSATION_ACTION_NOT_ALLOWED` em qualquer conversa; a T069 (espera o #210) troca para 403 com `chat.messages.moderate` em grupo e canal. Motivo: a moderação só entra com o ADR-063. Desfazer: n/a (provisório).
- **`deleteMessage` declara 400 `ValidationError` no contrato** (parâmetro de consulta desconhecido, como as outras rotas com `validate_query(NoQuery)`). `removeConversationParticipant` (SPEC-022) tem a mesma lacuna, fora desta spec. Desfazer: tirar a resposta do contrato.
- **App, exclusão (`useMessageDeletion.js`):** 403 e 409 `CONVERSATION_ACTION_NOT_ALLOWED` fecham a confirmação com o erro `notAllowed` e pedem à tela que busque a conversa de novo (atualiza `viewer`), sem usar a recusa `CANNOT_WRITE` do envio (excluir não é escrever); o 404 da conversa usa a recusa `REMOVED` do envio; 404 `MESSAGE_NOT_FOUND` tira a mensagem da tela (R10); falha de rede ou 5xx deixa a confirmação aberta. Confirmar não confere o relógio do aparelho. Desfazer: mudar `deletionFailureOf`.
- **App com só a lógica pronta, sem marcar no tasks.md:** T059 (testes de comportamento), T060 e T061 (`useMessageDeletion.js`); T062 e as telas esperam o Figma e a T022.

**Fase 5 (2026-12-14): testes escritos antes do #210, sem marcar no tasks.md.** T063–T066 pulam com a marca `requires_moderation` (`tests/support/chat_moderation.py`) até o catálogo ter `chat.messages.moderate` ou existir `ChatMessageRemovedByModeration`; os dois testes do 409 provisório levam `until_moderation` e deixam de rodar quando a moderação entra. A lógica da T070 está em `message-moderation.test.js`. Para a T067–T069 (decisão aceita de antemão, desfazer = ajustar os testes): os nomes `ViewerContext.has_messages_moderate`, `ConversationViewer.can_moderate_messages`, `moderation_delete_refusal(shape, context)`, `DeleteRefusal.MISSING_PERMISSION` (403) e `DeleteRefusal.NOT_ALLOWED` (409); e cada tarefa acrescenta a novidade ao catálogo exato, a `VIEWER_KEYS` e ao `viewer` de `test_cenario_2_6`.

**Fase 6 (2026-12-14):** T076 e T077 feitas (`editMessage`, `deleteMessage` e `enviarMensagemAlterada` em `IMPLEMENTADO`, pelos testes de contrato do CI). A T074 cobre edição e exclusão (`test_edicao_e_exclusao_nao_registram_o_texto_antigo_nem_o_novo`) e fica sem marcar até a remoção pela moderação entrar com o #210 (T069), quando o teste é estendido.

## Dependências e o que espera merge

- **Empilhada na SPEC-024** (PR #161, sem merge), conforme o ADR-039, item 3: o planejamento da 024 está concluído, a base foi trazida por `git merge` e é o único nível sem merge. O PR da 031 fica em rascunho até o merge do #161. Antes do código, trazer de novo a `feat/SPEC-024-mensagens-em-tempo-real` e a `dev`.
- **ADR-059** (PR #206, sem merge): as tarefas de exclusão lógica, versões anteriores e auditoria ficam marcadas "espera o merge do #206".
- **ADR-063** (PR #210, sem merge): a permissão `chat.messages.moderate` e a regra de quem modera (T067 a T069) esperam o merge do #210; o mesmo PR põe `MESSAGE_WINDOW_EXPIRED` no catálogo do ADR-019. O PR da 031 só recebe merge depois do #210.
- **ADR-019** (#208, com merge na `dev`) e **ADR-062** (#209, com merge na `dev`): sem espera. Abriram a divergência D-031-1.
- **SPEC-023** (#160): a edição herda a regra do perfil restrito por `canPublish`; o `chat003` dela muda o `down_revision` de quem entrar depois.
- **SPEC-022** (já em `dev`): o dono do grupo e do canal manual (`role = owner`).

## Riscos com as outras specs do Chat

| Spec | Risco | Como se evita |
| --- | --- | --- |
| 023 | `chat003` e `chat031` sobre a `chat002`: duas cabeças | T3: quem fizer o segundo merge refaz o `down_revision` |
| 024 | Testes de contrato e mocks da 024 esperam `body` obrigatório e sem `kind`; o exemplo do `message.created` mudou | Tarefa de fundação atualiza `present_message`, o evento, os mocks e os testes da 024 nesta branch |
| 025 | Recibo é evento próprio, só ao autor; não deve usar `message.updated` | T2; a 025 acrescenta só a operação `receive` |
| 026 | O expurgo precisa apagar as versões; o `beforeSeq` deve devolver os avisos de excluída | `ON DELETE CASCADE` em `message_versions`; a 026 usa o mesmo montador de `Message` |
| 028 | A prévia do push e a contagem de não lidas não devem usar o texto da excluída | `MessagePreview` sem `body` na excluída; a 028 lê `deletion` |
| 029 | Legenda e anexos na mensagem excluída; edição da legenda | Lista fechada de campos no aviso; a 029 diz no plano dela se a legenda é editável e acrescenta `kind` |
| 030 | Citação, resposta e tópico de mensagem excluída; reações em excluída | A 030 lê `deletion` e mostra "mensagem apagada" (caso de borda da spec); reações ficam fora do aviso pela lista fechada |
| 032 | Prévia de link na edição (link novo ou removido) | Fica no plano da 032; `linkPreview` fica fora do aviso |
| 033 | Busca não pode achar texto excluído nem versão anterior | A 033 indexa só `body` atual de mensagem sem `deleted_at` (ADR-059) |
| 034 | Fixada ou favorita excluída | A 034 esconde a mensagem com `deletion` (caso de borda da spec) |
| 025, 034 | `MessageId`, `ConversationOrMessageNotFound` e `MESSAGE_NOT_FOUND` também criados na branch da 025 (texto um pouco diferente) e na da 034 (texto igual ao desta) | No merge, fica uma cópia só, com o texto desta spec, dona de `Message`. `MESSAGE_NOT_FOUND` já está no ADR-019 (#208, com merge); `MESSAGE_WINDOW_EXPIRED` entra pelo #210 |
| 032, 034 | Arquivos de código divididos: as duas estão em implementação sobre a mesma base e esperam esta spec (SPEC-032, Fase 5, T071 a T077; SPEC-034, T068 a T070) | [Arquivos divididos com a SPEC-032 e a SPEC-034](#arquivos-divididos-com-a-spec-032-e-a-spec-034) |
| Todas | Arquivos únicos de OpenAPI e AsyncAPI e as versões 0.3.0 e 0.2.0 | Merge com `git merge` da base; quem entrar depois sobe a versão de novo |

### Arquivos divididos com a SPEC-032 e a SPEC-034

A SPEC-032 (formatação e prévia de links, com parte já implementada na branch dela) e a SPEC-034 (mensagens categorizadas, em implementação) mudam os mesmos arquivos do `chat-api` e do aplicativo. A 034 já decidiu pôr o código dela em arquivos novos e só ligar nos arquivos divididos; a 032 já acrescentou `linkPreview` à montagem da mensagem. A Fase 5 da 032 (T071 a T077) e as T068 a T070 da 034 esperam esta spec e mexem em `message_change_service.py`, na montagem da excluída, no `MessageActions` e no modo de edição do `Composer`.

**Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-14):** o código desta spec vai para arquivos novos sempre que possível; nos arquivos divididos, só o acréscimo que liga o arquivo novo, ao fim do bloco correspondente, sem reescrever linha existente que não precise mudar. Os pontos que a 032 e a 034 vão estender ficam com um lugar claro para isso. Cada linha da tabela é a forma aplicada.
Motivo: três specs sem merge mexem nos mesmos pontos; com o código à parte, o conflito do segundo e do terceiro merge fica em poucas linhas e se resolve juntando, sem reescrever lógica.
Como desfazer: depois dos merges, mover o código dos arquivos novos para os antigos, num PR de reorganização sem regra funcional (princípio IX).

| Arquivo dividido | O que a 032 e a 034 mudam | O que esta spec faz nele |
| --- | --- | --- |
| `application/message_service.py` | 032: `linkPreviewId` no envio; 034: uma chamada a `attach_viewer_marks` em `listConversationMessages` | Só `kind` no envio (T009): a validação fica numa função pura nova em `domain/message.py`, e o serviço passa `kind` ao repositório. Sem mexer na listagem |
| `api/schemas/messages.py` | 032: `linkPreview` na montagem e `linkPreviewId` na entrada; 034: `viewerMarks` em `Message` | A montagem por lista fechada (T010) vai para `api/schemas/message_presenter.py`, novo. `present_message` mantém o nome e a assinatura e, na mensagem com `deletion`, devolve a lista fechada; na não excluída, segue o caminho atual com `kind`, `editedAt` e `editableUntil` acrescentados ao fim. `EditMessageInput` e `message_updated_event` entram ao fim do arquivo |
| `api/routes/messages.py` | 032 e 034 criam rotas em arquivos próprios | `PATCH` e `DELETE` ao fim do arquivo (T038, T058) |
| `application/message_fanout.py` | 034: uma entrada no despacho para `pinnedMessages` | Uma entrada no despacho de `on_notice` para `messageUpdated`, que chama `application/message_updated_fanout.py`, novo, com os destinatários e a montagem do evento (T016) |
| `api/realtime_runtime.py` | 034: a ligação do fanout das fixadas (poucas linhas na montagem do `MessageFanout`) | Só a ligação: o argumento `updated=` na montagem do `MessageFanout`, a janela de `editableUntil` no construtor do evento `message.created` e a função `build_message_updated_fanout` ao fim do arquivo (T016) |
| `infrastructure/database/models.py` | 032 e 034: modelos novos ao fim do arquivo | As colunas novas na classe da mensagem (T006, T033, T054) e `MessageVersion` ao fim do arquivo |
| `application/message_change_service.py` (novo aqui) | 032 (T075): a prévia na edição; 034 (T068): apagar as marcações na transação da exclusão | `edit_message` e `delete_message` com a transação no caso de uso, e a gravação, o aviso e a auditoria em passos separados e nomeados, para a 032 e a 034 acrescentarem uma chamada cada, dentro da transação, sem mexer na regra |
| `apps/mobile/src/services/chat/chat-service.*` | 032: `createLinkPreview` e `linkPreviewId`; 034: fachada própria, `saved-messages-service.js`, e só `canPinMessages` na conversa do mock | `editMessage` e `deleteMessage` ao fim dos arquivos de API, mock e fachada; no mock, `canModerateMessages` ao lado dos outros campos de `viewer` (T019) |
| `apps/mobile/src/services/chat/realtime/realtime-client.*` | 034: uma entrada no despacho para `conversation.pinnedMessagesUpdated` | Uma entrada no despacho para `message.updated` (T021) |
| `apps/mobile/src/features/chat/useConversationMessages.js` | 032: a marca da mensagem do tempo real em `applyIncoming`; 034: `patchMessage(id, patch)` mínimo para `viewerMarks` | A troca pelo `id` é uma função pura nova em `message-model.js`, chamada pelo tratador do `message.updated`; se a 034 entrar antes, a troca usa o `patchMessage` dela, em vez de criar outro. A recarga ao reconectar fica num efeito próprio no fim do hook (T021) |
| `components/MessageActions/` | 034 (N15): o menu como lista de seções, com as dela em `saved-sections.jsx` | O mesmo formato: o menu recebe as seções, e as entradas desta spec ("Editar", "Excluir", "Remover", o tempo restante e o estado sem conexão) ficam em `components/MessageActions/change-sections.jsx`, novo. Quem fizer o segundo merge junta as listas (T022, T041, T045, T060, T071) |
| `components/MessageBubble/` | 032: `FormattedText` e `LinkPreviewCard` | O aviso de apagada, de removida e de tipo desconhecido em `components/MessageBubble/MessageNotice.jsx`, novo; no balão, só a troca do conteúdo pelo aviso quando há `deletion` ou `kind` desconhecido, e o "(editada)" ao lado da hora (T043, T061, T072, T075) |
| `components/Composer/` | 032: barra de formatação, prévia antes do envio e, na Fase 5 (T077), a prévia no modo de edição | O estado do modo de edição em `features/chat/useMessageEditDraft.js`, novo; no `Composer`, só as propriedades do modo de edição (texto inicial, salvar, cancelar, erro) e o salvar desabilitado com o texto vazio (T042, T044, T046). A 032 liga a prévia ao mesmo hook |

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/031-edicao-e-exclusao-de-mensagens/
├── spec.md
├── plan.md              # Este arquivo
├── research.md          # Fase 0
├── data-model.md        # Fase 1
├── quickstart.md        # Fase 1
├── contracts/README.md  # Fase 1; os oficiais ficam em docs/04-contratos/
├── checklists/requirements.md
└── tasks.md             # Fase 2 (/speckit-tasks)
```

### Código-fonte (raiz do repositório)

Caminhos sobre a estrutura do `chat-api` da SPEC-022 e da SPEC-024.

```text
services/chat-api/
├── alembic/versions/20261210_chat031_edicao_e_exclusao.py   # novo: colunas em messages, message_versions
├── src/chat_api/
│   ├── settings.py                         # + CHAT_MESSAGE_EDIT_WINDOW_SECONDS
│   ├── domain/
│   │   ├── message.py                      # + kind, situação, prazo, regras de editar, excluir e moderar
│   │   ├── permissions.py                  # + chat.messages.moderate
│   │   ├── conversation.py                 # + can_moderate_messages no viewer
│   │   └── audit.py                        # + ChatMessageEdited, ChatMessageDeleted, ChatMessageRemovedByModeration
│   ├── application/
│   │   ├── message_service.py              # + kind no envio; montagem da mensagem com aviso
│   │   ├── message_change_service.py       # novo: editMessage e deleteMessage
│   │   ├── message_fanout.py               # + uma entrada no despacho para messageUpdated
│   │   ├── message_updated_fanout.py       # novo: destinatários (filtro de entrada) e montagem do message.updated
│   │   ├── conversation_queries.py         # + prévia com deletion, canModerateMessages
│   │   └── ports/                          # + MessageVersionRepository; RealtimeNotifier.notify_message_updated
│   ├── api/
│   │   ├── routes/messages.py              # + PATCH e DELETE /messages/{messageId}
│   │   ├── schemas/messages.py             # + EditMessageInput, message_updated_event; present_message delega a excluída
│   │   └── schemas/message_presenter.py    # novo: montagem por lista fechada de campos
│   └── infrastructure/
│       ├── postgres_message_repository.py  # + trava, edição, exclusão, kind
│       ├── postgres_message_version_repository.py  # novo: só inclusão
│       └── realtime/postgres_notifier.py   # + messageUpdated
└── tests/
    ├── unit/                               # prazo, regras, aviso, auditoria sem texto
    ├── contract/                           # editMessage, deleteMessage, message.updated, kind
    └── integration/                        # versões, exclusão lógica, concorrência, aviso, distribuição

apps/mobile/src/
├── services/chat/
│   ├── chat-service*.js                    # + editMessage, deleteMessage (API e mock)
│   └── realtime/realtime-client*.js        # + uma entrada no despacho para message.updated
├── features/chat/
│   ├── message-model.js                    # + kind, editada, excluída, prazo, ações permitidas
│   ├── useConversationMessages.js          # + tratador do message.updated e recarga da página mais recente ao reconectar
│   ├── useMessageEditDraft.js              # novo: estado do modo de edição
│   └── components/
│       ├── MessageBubble/                  # + "(editada)"; MessageNotice.jsx novo: apagada, removida, kind desconhecido
│       ├── MessageActions/                 # novo (ou da 034, N15): menu por seções; change-sections.jsx com as ações desta spec (CHAT 31.01 a 31.04, 31.11)
│       └── Composer/                       # + propriedades do modo de edição (CHAT 31.05 a 31.07)
└── app/chat/[id]/index.jsx                 # liga as ações e as confirmações (CHAT 31.08 e 31.09)
```

**Decisão de estrutura**: a edição e a exclusão ficam num caso de uso próprio (`message_change_service`), separado do envio, porque têm prazo, auditoria e versões que o envio não tem. As regras puras (prazo, quem edita, quem exclui, quem modera) ficam em `domain/message.py`, sem banco nem HTTP. A montagem da mensagem para a API e para os eventos é uma só (`present_message`), por lista fechada de campos quando excluída, e é usada por `sendMessage`, `listConversationMessages`, `editMessage`, `deleteMessage`, `message.created` e `message.updated`.

### Ordem de implementação sugerida

1. Trazer de novo a base (024 e `dev`) e conferir os testes do `chat-api` e do aplicativo.
2. Fundação: migração (`kind`, colunas e `message_versions`), domínio, `kind` no envio, `present_message` por lista fechada, `MessagePreview` com `deletion`, ajustes dos testes, mocks e cliente da 024. O mock de cliente das operações novas sai aqui, para o aplicativo andar em paralelo.
3. História 1: `editMessage`, versões, auditoria, `message.updated` (as versões e a auditoria esperam o #206).
4. História 2: `deleteMessage` do autor (espera o #206).
5. História 3: moderação, permissão e `canModerateMessages` (a gravação e a auditoria esperam o #206; a permissão e a regra de quem modera, o #210).
6. Aplicativo por história, pelos frames da spec.
7. Medição do SC-003 no ambiente local, com o resultado no PR.

## Acompanhamento de complexidade

Sem violação a justificar. A exceção de fluxo registrada antes (o plano seguir para as tarefas com `[NEEDS CLARIFICATION: DEC-090]` aberto) deixou de existir: a DEC-090 e a DEC-100 foram decididas em 2026-12-11. As esperas que continuam (#206, #210, #161 e #160) são merges de ADR e de base, e não pontos sem decisão; a divergência D-031-1 muda só o texto de uma recusa no contrato e as tarefas T049, T051 e T052.

### Moderação (depois do merge do #210, 2026-12-14)

- T063–T069 e T074 feitas no backend: `chat.messages.moderate` no catálogo; `canModerateMessages` na lista e no detalhe; remoção pela moderação a qualquer tempo, 403 com `requiredPermission` em grupo e canal, 409 na 1 pra 1; a própria mensagem de quem modera segue a regra do autor (N4). Os testes com `requires_moderation` passaram a rodar; os com `until_moderation` pulam.
- **Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-14): `canModerateMessages` continua opcional no esquema** de `ConversationViewer`, embora o servidor o mande sempre a partir desta spec.
  - **Motivo:** é a alternativa da N6: clientes e mocks de specs anteriores seguem válidos sem o campo.
  - **Como desfazer:** pôr `canModerateMessages` em `required` do `ConversationViewer` no contrato.

### Telas das histórias 2 e 3 (2026-12-14)

- T059–T061, T070–T072 e T075 feitas, com os frames CHAT 31.01–31.04 e 31.08–31.11 abertos pelo MCP do Figma. Testes de tela em arquivos novos (`message-delete-screens.test.js`, `message-moderation-screens.test.js`; o da T075 em `message-model.test.js`), porque os existentes testam só a lógica.
- **Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-14): sem frame, a recusa da exclusão (409 do prazo; 403/409 da moderação) recarrega a conversa sem texto, e a falha de rede mantém a confirmação aberta.**
  - **Motivo:** não há frame nem texto definido; recarregar mostra o estado real sem inventar mensagem. Levado à UX/UI.
  - **Como desfazer:** mostrar um aviso em `useMessageDeletion.js` quando houver frame.
- **Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-14): o balão de `kind` desconhecido não tem ícone** (a lixeira enganaria) e "Remover" sem conexão fica indisponível como "Excluir" no 31.11.
  - **Motivo:** o mínimo coerente sem frame. Levado à UX/UI.
  - **Como desfazer:** pôr o ícone em `MessageNotice.jsx` e mudar o item em `change-sections.jsx`.

### Respostas da UX/UI (2026-12-15)

Respostas da UX/UI na tarefa do Suricato 65f14020, com os frames CHAT 31.12 a 31.17 abertos pelo MCP do Figma. As duas decisões provisórias de 2026-12-14 acima foram substituídas pelos frames:

- **A recusa da exclusão não recarrega mais a conversa sem texto** (substitui a decisão provisória de 2026-12-14). No 409 `MESSAGE_WINDOW_EXPIRED`, a confirmação fecha e aparece abaixo do balão "Não foi excluída: o prazo de 15 minutos acabou" (CHAT 31.12); no 403 ou 409 da moderação, abaixo do balão da outra pessoa, "Não foi removida: você não pode mais remover mensagens aqui" (CHAT 31.13), e a conversa continua sendo buscada de novo para atualizar `viewer`. Os dois avisos têm o "x" que os dispensa. Na falha de rede ou 5xx, a confirmação continua aberta com o aviso acima dos botões (CHAT 31.14). Os textos ficam em `message-change-feedback.js`, fora dos hooks.
- **O balão de `kind` desconhecido tem o ícone de informação** (substitui a decisão provisória de 2026-12-14, que era "sem ícone"), como o CHAT 31.16. "Remover mensagem" sem conexão segue o CHAT 31.15: cinza, com "Indisponível sem internet", e a faixa "Sem internet. Remover mensagem volta quando a internet voltar.".
- O item indisponível fica cinza, sem a opacidade de 0,45 do menu (`dimmed: false` no item; o padrão do menu da SPEC-034 não muda). A confirmação desenha o círculo de fundo atrás do ícone (DEC-078 q7), por uma propriedade opcional do `AppModal` (`iconBackgroundColor`), sem mudar o padrão das outras telas.
- O nome do autor tem uma cor fixa por pessoa em todos os balões de grupo e canal, escolhida por hash estável do id na paleta dos frames (primary 600, yellow 800 e green 700; `author-color.js`).
- **Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-15): a faixa de sem conexão do menu aparece só com o menu aberto e uma ação indisponível** (CHAT 31.11 e 31.15). Motivo: os frames desenham a faixa atrás do menu e não dizem se ela fica fora dele. Como desfazer: mostrar a faixa pela conexão, fora do menu, em `MessageActions`.
- **Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-15): o círculo da confirmação usa `red[50]` do tema** (#FDECEC, o frame usa #FDECEB), para não criar uma cor nova no tema compartilhado. Como desfazer: trocar a cor passada em `iconBackgroundColor`.
