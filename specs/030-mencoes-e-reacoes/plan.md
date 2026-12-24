# Plano de implementação: Menções, reações, citações, threads, figurinhas e criar tarefa pelo Chat

**Branch da spec**: `feat/SPEC-030-mencoes-e-reacoes` | **Data**: 2026-12-17 | **Spec**: [spec.md](spec.md)

**Entrada**: especificação da funcionalidade em `specs/030-mencoes-e-reacoes/spec.md`

**Observação**: este arquivo é do Tech Lead (ADR-039, item 4): as decisões técnicas da funcionalidade ficam aqui. Uma dúvida do dev durante a implementação indica que o plano precisa de ajuste. Plano feito no modo direto: as decisões técnicas novas estão listadas em [Decisões técnicas](#decisões-técnicas), para veto, e o que depende da PO, da UX/UI ou do Tech Lead está em [Pendências](#pendências-de-escopo-e-de-tela-para-a-po-e-a-uxui). Os frames do Figma **não foram abertos** nesta etapa.

## Resumo

O colaborador reage a uma mensagem com emoji, menciona pessoas e `@todos`, responde citando ou em thread, envia figurinhas do pacote fixo do SURA e cria tarefa a partir do Chat, pela ação na mensagem ou pelo comando `/tarefa`. A spec cresce sobre o `chat-api` já em `dev` (mensagens da [SPEC-024](../024-mensagens-em-tempo-real/spec.md), edição e exclusão da [SPEC-031](../031-edicao-e-exclusao-de-mensagens/spec.md), marcas da [SPEC-034](../034-mensagens-categorizadas/spec.md)) e sobre o formulário de tarefa da [SPEC-035](../035-criar-e-atribuir-tarefa/spec.md), já em `dev`.

- **Reação** em tabela própria, uma por pessoa por mensagem, com `PUT` e `DELETE` e um evento novo `message.reactionsUpdated` mais leve que o `message.updated` ([R1](research.md#r1-reações-tabela-regras-e-validação-do-emoji), [R2](research.md#r2-evento-de-reação-e-o-sc-001)).
- **Menção** como lista de trechos (`offset` e `length`) guardada na própria mensagem; o servidor valida participante e `@todos`, e entrega à SPEC-028 as duas entradas que ela deixou prontas ([R3](research.md#r3-menções)).
- **Citação e thread** por duas colunas de `messages`; a thread tem um nível, fica fora da lista principal e tem rota própria; a resposta em thread notifica só a plateia da spec ([R4](research.md#r4-citação), [R5](research.md#r5-thread)).
- **Figurinha** como `kind: sticker` com id de uma lista fechada no servidor; os PNG ficam no aplicativo ([R6](research.md#r6-figurinhas)).
- **Criar tarefa pelo Chat:** o formulário e o `source` já existem na SPEC-035. O Chat acrescenta `publishTaskNotice` (aviso "Fulano criou a tarefa X", conferido por uma operação interna nova do `tasks-api`, `getTaskSummary`) e `getMessageReference` (para o link da origem abrir só a quem participa). O `/tarefa` é lido no aparelho ([R7](research.md#r7-criar-tarefa-pelo-chat-aviso-e-link-da-origem), [R8](research.md#r8-o-comando-tarefa)).

## Contexto técnico

**Linguagem e versão**: Python 3.12 no `chat-api` e no `tasks-api`; JavaScript (React Native 0.88 com Expo 58) no aplicativo.

**Dependências principais**: as do `chat-api`, do `tasks-api` e do aplicativo. Nenhuma dependência nova no servidor: o emoji é validado pela biblioteca padrão ([R1](research.md#r1-reações-tabela-regras-e-validação-do-emoji)). No aplicativo, o seletor de emojis e as figurinhas usam o que o aplicativo já tem; o seletor de emoji é uma **lista própria com os 28 emojis do CHAT 30.02**, sem dependência nova (decisão do Tech Lead de 2026-12-19, pendência 3).

**Armazenamento**: PostgreSQL, banco `sura_chat` (ADR-001). Migração `20261218_chat030_mencoes_reacoes`: tabela `message_reactions`, tabela `task_notices` e seis colunas em `messages`, conforme o [modelo de dados](data-model.md). O `tasks-api` não muda de banco.

**Testes**:

- `tests/unit`: validação do emoji; validação das menções (trecho começa com `@`, participante vigente, `@todos` por tipo de conversa e por `canPublish`, limite de 50); regras de reação (troca, retirada, repetição, mensagem excluída, só leitura); plateia da thread (autor da original, quem já respondeu, mencionados, sem o autor da resposta); montagem de `replyTo` (editada, excluída, indisponível) e do excerto; lista fechada de figurinhas; `/tarefa` (análise do comando, comando desconhecido, texto mantido).
- `tests/contract`: as cinco operações novas e os campos novos de `Message`, `SendMessageInput` e `EditMessageInput` contra o contrato oficial; o evento `message.reactionsUpdated` contra o AsyncAPI; `getTaskSummary` contra o contrato de Tarefas.
- `tests/integration`: reação em conversa, no canal geral por quem só lê e em conversa só leitura; **@todos em canal recusado a quem não publica, chamado direto na API** (SC-003); menção em conversa silenciada chega ao `decide_message_push` com `mentioned_user_ids` (SC-002, de ponta a ponta, ligada à SPEC-028); thread fora da lista principal, do contador e da prévia; thread que abre depois da exclusão da original; `publishTaskNotice` com tarefa de outra pessoa, de outra conversa, antiga e repetida; `getMessageReference` para quem não participa, quem entrou depois e quem saiu; expurgo levando reações; migração.
- Aplicativo: Jest e React Native Testing Library, com o mock de cliente no formato do contrato.

**Plataforma alvo**: `chat-api` e `tasks-api` em contêineres gerenciados (ADR-002); aplicativo Android, iOS e web.

**Partes afetadas**:

- `services/chat-api`: migração, modelos, domínio (reação, menção, citação, thread, figurinha, aviso de tarefa), casos de uso, rotas e esquemas, o envio e a edição (`message_service`, `message_change_service`), a montagem de `Message` (`MessageView`), o fanout do evento novo, a leitura da lista de mensagens (filtro da thread, contador e prévia), o gancho de expurgo (`MessagePurgeExtension`) e o cliente do `tasks-api`;
- `services/tasks-api`: a operação interna `getTaskSummary`;
- `apps/mobile`: ações da mensagem, reações, seletor de emojis, menção no campo, citação, thread, figurinhas, comando `/tarefa`, aviso de tarefa criada e a origem da tarefa;
- acervo: o Contrato OpenAPI de Chat, o Contrato WebSocket do Chat e o Contrato OpenAPI de Gerenciamento de Tarefas ([contracts/README.md](contracts/README.md)).

**Metas de desempenho**: SC-001: a reação chega aos conectados em até 2 s; o plano mira p95 abaixo de 500 ms entre a gravação e a entrega ([R2](research.md#r2-evento-de-reação-e-o-sc-001)). SC-002 e SC-003 são de correção e se medem nos testes de integração. SC-004 é de uso e se confere na homologação.

**Restrições**:

- tudo que decide acesso é do servidor: quem reage, quem menciona, `@todos`, quem responde em thread, o aviso e o link da origem; o aparelho esconde o que não vale, mas o servidor recusa (princípios IV e VIII);
- o texto da mensagem, da citação e do título da tarefa nunca vai a log; o log leva só identificadores e contagens ([R10](research.md#r10-logs-auditoria-e-privacidade));
- a mensagem excluída não devolve reações, menções, citação nem figurinha, só o aviso e `threadRootId` (ADR-059, itens 5 e 6);
- o Chat só guarda do Gerenciamento de Tarefas o título da tarefa, uma vez, na criação do aviso (princípio III, [R7](research.md#r7-criar-tarefa-pelo-chat-aviso-e-link-da-origem)).

**Escala e escopo**: 5 operações REST novas, 1 interna nova no `tasks-api`, 1 evento novo, 7 campos novos em `Message` e 4 em `SendMessageInput`; as telas dos CHAT 30.01 a 30.21 e os TAR 35.17 a 35.19.

## Verificação da constituição

*Conferida antes da Fase 0 e de novo depois do desenho da Fase 1. Sem violação.*

| Princípio | Situação | Como o plano atende |
| --- | --- | --- |
| I. Spec primeiro | Atende | `spec.md` da PO na branch; plano e contratos antes do código. Os ajustes que o plano pede ao `spec.md` estão [listados](#ajustes-sugeridos-ao-specmd) |
| II. Contrato primeiro | Atende | Os três contratos oficiais foram alterados nesta branch, só com acréscimos, antes do código, com `camelCase` (ADR-010), `details.field` nas validações (ADR-011), `/api/v1` (ADR-012) e 404 para quem não participa (ADR-019). Nenhuma rota ou campo existente muda; `kind` ganha dois valores, como a própria lista prevê (T1). `contracts/` da spec só resume |
| III. Dados por serviço | Atende | Tudo no `sura_chat`. O único dado de outro serviço é o título da tarefa no aviso, com origem e estratégia no [R7](research.md#r7-criar-tarefa-pelo-chat-aviso-e-link-da-origem): copiado uma vez, na criação, e nunca atualizado. A conferência da tarefa é por API (`getTaskSummary`), nunca por banco |
| IV. Segurança e LGPD | Atende | JWT e o escopo do ADR-007; chamada entre serviços com o token do ADR-031; 404 sem revelar o que não é da pessoa (ADR-019); mensagem excluída sem conteúdo (ADR-059). **Nenhuma decisão de mão única nova** (nenhuma rota ou campo é removido, e nenhum dado salvo muda de formato), então sem ADR nesta branch |
| V. Auditoria e logs | Atende | Reagir, mencionar e responder não são eventos do ADR-008. Um log técnico por operação, em JSON, com correlação e sem texto. As reações ficam fora do histórico funcional (ADR-029) |
| VI. Testes em camadas | Atende | Unitários, de contrato e de integração descritos acima; cada cenário de aceite ganha teste no `tasks.md` |
| VII. Telas e estados | Atende, com conferência pendente | Frames e estados estão no `spec.md`; **os frames não foram abertos** ([Conferência com o Figma](#conferência-com-o-figma)); o aviso "criou a tarefa" e o aviso de comando inexistente não têm frame ([Pendências](#pendências-de-escopo-e-de-tela-para-a-po-e-a-uxui)) |
| VIII. Clientes sem regra | Atende | O aparelho manda o que a pessoa escolheu e mostra o que vem; a regra de quem reage, menciona, usa `@todos` e responde em thread é do servidor. O `/tarefa` é lido no aparelho porque é um atalho de tela, sem efeito no servidor ([R8](research.md#r8-o-comando-tarefa)) |
| IX. Simplicidade | Atende | Sem serviço novo e sem dependência nova no servidor; menção e citação são colunas, a thread usa a sequência da conversa que já existe. O evento novo da reação é a única peça acrescentada além do mínimo, justificada no [R2](research.md#r2-evento-de-reação-e-o-sc-001) |

## Contratos e decisões do acervo

- **Contratos**: [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml) (`setMessageReaction`, `removeMessageReaction`, `listMessageReactions`, `listThreadMessages`, `getMessageReference`, `publishTaskNotice`, os esquemas novos e os campos opcionais de `Message`, `SendMessageInput` e `EditMessageInput`, versão `0.6.0`); [Contrato WebSocket do Chat](../../docs/04-contratos/websocket/chat.asyncapi.yaml) (evento `message.reactionsUpdated`, versão `0.4.0`); [Contrato OpenAPI de Gerenciamento de Tarefas](../../docs/04-contratos/openapi/gerenciamento-de-tarefas.openapi.yaml) (`getTaskSummary`, versão `0.2.0`). Resumo em [contracts/README.md](contracts/README.md).
- **ADRs seguidos**: ADR-001, ADR-005, ADR-007, ADR-008, ADR-010, ADR-011, ADR-012, [ADR-019](../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md), ADR-021, ADR-029, [ADR-031](../../docs/02-arquitetura/adrs/ADR-031-autenticacao-entre-servicos-e-rotas-internas.md), [ADR-042](../../docs/02-arquitetura/adrs/ADR-042-canais-automaticos-e-participacao-no-chat.md) (item 6), [ADR-043](../../docs/02-arquitetura/adrs/ADR-043-conexao-em-tempo-real-do-chat.md), [ADR-059](../../docs/02-arquitetura/adrs/ADR-059-retencao-e-exclusao-de-mensagens-do-chat.md), [ADR-060](../../docs/02-arquitetura/adrs/ADR-060-push-do-aplicativo-por-fcm-e-apns.md).
- **ADR novo desta branch**: nenhum.
- **Decisões do Suricato**: DEC-003 q2, DEC-006 q3, DEC-008 q1 e q3, DEC-017 q2 e q3, DEC-034 e DEC-089 q2, na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes), e as respostas da PO de 2026-11-24 e 2026-11-26 registradas no `spec.md`.

## Decisões técnicas

### Do mapa de contrato do Chat

| Id | Decisão (Tech Lead, 2026-12-10) | Nesta spec |
| --- | --- | --- |
| T1 | `kind` é uma lista que cresce por acréscimo | Leva: `sticker` e `taskCreated`; o aparelho que não conhece o valor mostra "mensagem não suportada nesta versão" |
| T2 | Mudança que todos veem usa `message.updated`; a que só parte vê tem evento próprio | **Exceção, para veto: N2.** A reação todos veem, mas ganha evento próprio. O `message.updated` continua sendo usado para a contagem da thread |
| T3 | Cada spec cria a migração sobre a ponta da própria base; quem faz o segundo merge refaz o `down_revision` | Usa: `20261218_chat030_mencoes_reacoes` sobre a ponta atual (`alembic heads`) |
| C3 | Conflito de versão do contrato se resolve no segundo merge | Usa: as SPEC-029 e SPEC-033 também levam o OpenAPI de Chat para `0.6.0`; o segundo merge refaz o cabeçalho |
| C5 e C6 | A SPEC-028 testa a regra do push com menção e `@todos` por dados de teste; a SPEC-030 liga o dado real | Leva: `mentioned_user_ids` e `mentions_everyone` no resultado do envio ([R3](research.md#r3-menções)) |

### Novas desta spec (para veto)

Mão dupla pelo teste do `AGENTS.md`: nenhuma remove rota ou campo, todas se desfazem por migração de descida ou mudança de código, e as regras de quem lê o quê só repetem o ADR-042, item 6, e o ADR-019.

| Id | Decisão | Motivo | Como desfazer |
| --- | --- | --- | --- |
| N1 | Tabela `message_reactions` com chave `(message_id, user_id)`: uma reação por pessoa, `PUT` troca, `DELETE` retira. Emoji validado sem dependência: um agrupamento de até 16 pontos de código, só de símbolos e emoji ([R1](research.md#r1-reações-tabela-regras-e-validação-do-emoji)) | A chave composta garante "uma por pessoa" no banco, não só no código | Migração de descida remove a tabela |
| N2 | Evento novo `message.reactionsUpdated`, com as contagens e quem mudou, em vez de reenviar a `Message` completa ([R2](research.md#r2-evento-de-reação-e-o-sc-001)) | O canal geral terá muita reação de quem só lê; o `message.updated` monta e envia uma `Message` por destinatário, com perfis e marcas. O evento leve cabe em SC-001 sem custo | Trocar o fanout para `message.updated` e retirar o evento do AsyncAPI, sem mudar rota nem tabela |
| N3 | Menções são uma lista `{type, userId?, offset, length}` na coluna `messages.mentions` (JSONB); o servidor confere que o trecho começa com `@` e que a pessoa é participante vigente. A edição reenvia a lista e **não notifica** ([R3](research.md#r3-menções)) | O texto fica como o autor escreveu, sem marcador no corpo; o destaque não depende de adivinhar o nome | Mudar para tabela própria, se um dia for preciso listar as menções de uma pessoa |
| N4 | `@todos` (`type: everyone`) vale em grupo e canal, nunca na conversa 1 pra 1; em canal só passa quem já pode publicar (a regra do envio), e a recusa é HTTP 403 `MENTION_NOT_ALLOWED` ([R3](research.md#r3-menções)) | É a DEC-008 q1 aplicada no servidor; no canal, quem não publica nem consegue enviar mensagem, então a regra do envio já cobre SC-003 | Trocar a regra em `validate_mentions` |
| N5 | Citação: coluna `messages.reply_to_message_id`; `replyTo` é montado na leitura, com o autor e o começo do texto (120 caracteres, sem marcação). Mensagem citada excluída mostra só o aviso; de antes da entrada de quem lê, só `unavailable` ([R4](research.md#r4-citação)) | A edição e a exclusão da original aparecem na citação (cenário 3.3) sem copiar texto | Guardar cópia do trecho, o que contraria o ADR-059 |
| N6 | Thread de um nível: coluna `messages.thread_root_id`; a resposta usa o `seq` da conversa, vai por `message.created`, **não vem** em `listConversationMessages` e tem rota própria `listThreadMessages`; o aviso de contagem vai à mensagem de origem por `message.updated`. Citar e responder em thread são excludentes ([R5](research.md#r5-thread)) | Reaproveita a sequência e a recuperação por `seq` da SPEC-024 sem segunda numeração | Migração de descida remove a coluna; a thread vira citação |
| N7 | A resposta em thread **não conta** na prévia da última mensagem, no `hasUnread` nem no contador da SPEC-028, e o aviso dela vai só à plateia da spec (autor da original, quem já respondeu, mencionados). A SPEC-028 recebe uma entrada nova, `thread_audience_user_ids`, e uma condição no contador ([R5](research.md#r5-thread)) | A spec manda a thread ficar fora da sequência principal e notificar só a plateia | Contar a resposta como mensagem comum, o que dá aviso a quem não participa da thread |
| N8 | Figurinha: `kind: sticker` com `stickerId` de uma lista fechada de 8 ids no servidor; os PNG ficam no aplicativo e o servidor não os serve ([R6](research.md#r6-figurinhas)) | DEC-008 q3 e DEC-089 q2: pacote fixo, sem upload do usuário; sem bucket, sem ADR-023 | Acrescentar figurinha é acrescentar um id e um PNG |
| N9 | Aviso de tarefa criada: `kind: taskCreated`, de autoria de quem criou, gravado por `publishTaskNotice` depois de o Chat conferir a tarefa em `getTaskSummary` (token de serviço); só vale para tarefa criada pela própria pessoa nos últimos 10 minutos e, havendo origem, nesta conversa; nunca para lembrete, que só quem criou pode ver (ADR-047, item 4); um aviso por tarefa ([R7](research.md#r7-criar-tarefa-pelo-chat-aviso-e-link-da-origem)) | É a recomendação do plano da SPEC-035 (D9); impede avisar tarefa alheia ou de outra conversa | Retirar a operação; a tarefa continua sem aviso |
| N10 | Link da origem: `getMessageReference` responde só se a mensagem existe e em que situação, sem conteúdo; 404 igual para o que a pessoa não pode abrir ([R7](research.md#r7-criar-tarefa-pelo-chat-aviso-e-link-da-origem)) | FR-009 e FR-010: link só para quem participa, aviso da SPEC-031 quando apagada | Retirar a operação; a tarefa mostraria "Mensagem do Chat" sem link para todos |
| N11 | `/tarefa` e o aviso de comando desconhecido são do aparelho; o servidor não interpreta comando ([R8](research.md#r8-o-comando-tarefa)) | Atalho de tela, sem regra de negócio; "/home/pasta" continua sendo texto para quem mandar direto pela API | Interpretar no servidor, com nova validação no envio |
| N12 | Reagir exige participação vigente e conversa que aceita ação: vale para quem só lê o canal geral (DEC-003 q2); não vale na conversa só leitura nem na 1 pra 1 com a restrição de perfil restrito, como o envio ([R1](research.md#r1-reações-tabela-regras-e-validação-do-emoji)) | A spec só fala do canal geral; o resto segue a regra do envio | Afrouxar a regra em `authorize_reaction` |
| N13 | A reação de quem saiu da conversa continua na contagem; as reações de uma mensagem excluída deixam de aparecer e saem de vez no expurgo (chave estrangeira com `ON DELETE CASCADE`) ([R9](research.md#r9-excluir-expurgar-e-quem-entrou-depois)) | Caso de borda da spec e ADR-059 | Apagar as reações na exclusão, e não só no expurgo |
| N14 | Um log técnico por operação nova, sem texto, sem emoji, sem título; sem evento de auditoria ([R10](research.md#r10-logs-auditoria-e-privacidade)) | Texto de conversa e título de tarefa podem ser sensíveis | Acrescentar campos ao log |

## Pendências de escopo e de tela para a PO e a UX/UI

Não bloqueiam o plano nem o código do servidor. Cada uma vai com a resposta recomendada (`AGENTS.md`, "Como agir", itens 3 e 4); nenhuma foi preenchida por suposição.

**PO**

1. **"Copiar texto" e "Buscar emoji".** Os CHAT 30.01, 30.21 e 30.02 trazem as duas ações, sem requisito. *Recomendo:* "Copiar texto" entra (é só do aparelho, sem contrato) e "Buscar emoji" fica fora do MVP.
2. **Aviso das respostas em thread.** A spec manda notificar a plateia, mas não diz se há indicador de thread não lida no aplicativo, e a SPEC-028 não define o texto do push da thread. *Recomendo:* o push usa o texto comum da SPEC-028, e a contagem da thread na mensagem de origem é o único indicador no MVP.
3. **Reagir em conversa só leitura e na 1 pra 1 com perfil restrito.** O plano aplica a regra do envio (N12). *Recomendo manter.*
4. **Quem só lê um canal manual pode reagir?** A DEC-003 q2 cita só o canal geral. O plano deixa reagir a qualquer participante vigente de canal, que é o que já vale no canal geral. *Recomendo manter.*
5. **Editar uma mensagem com menção.** O plano mantém as menções que o autor reenviar e não notifica quem entrou na menção pela edição (N3). *Recomendo manter:* a edição só vale por 15 minutos e não gera push.
6. **Prévia de figurinha e de aviso de tarefa na lista de conversas.** O que aparece como "última mensagem" para `sticker` e `taskCreated` é texto de tela. *Recomendo:* "Figurinha" e "Fulano criou a tarefa X".
7. **Figurinha dentro de thread e como citação.** Permitidas pelo plano (a figurinha é mensagem comum). Se a PO não quiser, é uma regra a mais em `validate_send`.

**UX/UI**

1. **Aviso "Fulano criou a tarefa X" e aviso de comando inexistente:** sem frame (nota "Telas a desenhar" do `spec.md`).
2. **Figurinhas:** os PNG e os ids definitivos vêm da UX/UI (DEC-089 q2). O plano usa `sura-01` a `sura-08` até lá.
3. **Indicador de thread** (item 2 da PO) e **entrada da thread** a partir da mensagem de origem: conferir nos CHAT 30.12 a 30.15.

## Pendências para o Tech Lead

1. **Exceção ao T2 (N2).** Aprovar o evento próprio da reação ou voltar ao `message.updated`.
2. **Ajuste na SPEC-028 (N7).** A condição `thread_root_id IS NULL` no contador e a entrada `thread_audience_user_ids` em `decide_message_push` são mudanças de outra spec. *Recomendo:* o dev da SPEC-028 aplica na branch dela; até o merge, os testes da 030 usam a regra com dados de teste, como a 028 faz com a menção.
3. **Seletor de emoji (aplicativo).** *Decidido pelo Tech Lead em 2026-12-19:* lista própria com os 28 emojis do CHAT 30.02, na ordem do frame, sem dependência nova; o frame não tem busca nem categorias. *Como desfazer:* se a busca entrar, troca-se a lista por uma biblioteca num ajuste do plano; as reações gravadas continuam válidas, porque o servidor guarda o emoji.
4. **Mudança no `tasks-api` (N9).** A operação `getTaskSummary` e o cliente dela no Chat entram nesta branch, no mesmo PR, porque a SPEC-035 já está em `dev`. *Recomendo:* manter, para o contrato e o código andarem juntos.

## Dependências e o que espera merge

| Dependência | Situação | Efeito |
| --- | --- | --- |
| SPEC-024, SPEC-031, SPEC-034 e SPEC-035 | Merge na `dev` | Mensagens e tempo real; exclusão e `message.updated`; marcas (`MarksReader`); formulário de tarefa com `source` e `TaskSourceLink` |
| SPEC-023 (Solicitações) | Merge na `dev` | `readOnly` e a restrição de perfil restrito, usados em N12 |
| SPEC-028 — Notificações | Sem merge, com plano | Entradas `mentioned_user_ids` e `mentions_everyone` já previstas (R12 dela); a 030 as preenche. A plateia da thread e o contador (N7) são ajustes dela |
| SPEC-029 — Envio de arquivos | Sem merge, com plano | Também acrescenta valores a `kind` e `KIND_NOT_EDITABLE`; o segundo merge reconcilia a lista e o cabeçalho do contrato |
| SPEC-033 — Busca no histórico | Sem merge, com plano | A resposta em thread entra na busca como mensagem; o resultado deve abrir a thread. A 033 confere `threadRootId` do resultado |
| SPEC-036 e SPEC-037 | Sem merge | Só consomem a origem da tarefa; nada a fazer aqui |

Esta spec não empilha em branch de outra: as bases já têm merge, e a branch trouxe a `dev` por `git merge`.

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/030-mencoes-e-reacoes/
├── spec.md
├── plan.md              # Este arquivo
├── research.md          # R1 a R10
├── data-model.md        # tabelas, colunas e o que cada leitura lê
├── quickstart.md        # guia de validação
├── contracts/
│   └── README.md        # resumo do que muda nos contratos oficiais
└── tasks.md             # Fase 2 (/speckit-tasks)
```

### Código-fonte (raiz do repositório)

```text
services/chat-api/
├── alembic/versions/
│   └── 20261218_chat030_mencoes_reacoes.py     # message_reactions, task_notices e colunas de messages
├── src/chat_api/
│   ├── api/
│   │   ├── routes/{reactions,threads,task_notices}.py
│   │   └── schemas/{reactions,threads,task_notices}.py
│   ├── application/
│   │   ├── reaction_service.py                  # setMessageReaction, removeMessageReaction, listMessageReactions
│   │   ├── thread_service.py                    # listThreadMessages e a plateia
│   │   ├── task_notice_service.py               # publishTaskNotice e getMessageReference
│   │   ├── reaction_fanout.py                   # message.reactionsUpdated
│   │   └── ports/{repositories.py,tasks_client.py}
│   ├── domain/
│   │   ├── reaction.py                          # emoji, regras de quem reage
│   │   ├── mention.py                           # validate_mentions
│   │   ├── reply.py                             # citação, excerto e thread
│   │   └── sticker.py                           # lista fechada de ids
│   └── infrastructure/
│       ├── postgres_reaction_repository.py
│       ├── postgres_task_notice_repository.py
│       └── clients/tasks_client.py              # getTaskSummary, token de serviço
└── tests/{unit,contract,integration}/

services/tasks-api/src/tasks_api/
├── api/routes/task_summary.py                   # getTaskSummary (interno)
└── application/task_summary.py

apps/mobile/src/
├── features/chat/
│   ├── reaction-model.js, mention-model.js, reply-model.js, thread-model.js, sticker-model.js, command-model.js
│   ├── useMessageReactions.js, useThreadMessages.js, useMentionSuggestions.js, useTaskNotice.js
│   └── components/{MessageActions,ReactionBar,ReactionSheet,EmojiPicker,MentionList,ReplyQuote,ThreadScreen,StickerPicker,TaskNoticeBubble}/
├── features/tasks/components/TaskSourceLink/    # passa a consultar getMessageReference
└── services/chat/{reactions,threads,task-notices}-service{,.api,.mock}.js
```

Os pontos existentes que mudam: `application/message_service.py` (envio e resultado com menções e plateia), `application/message_change_service.py` (edição com menções), a montagem de `Message` e `MessageView`, `application/message_updated_fanout.py` (contagem da thread), `application/message_purge.py` e `MessagePurgeExtension` (reações), a leitura de `listConversationMessages` e de `listConversations` (filtro da thread), o registro das rotas em `main.py` e o mock de contrato do Chat em `infra/compose/`.

**Decisão de estrutura**: o domínio (emoji, menção, citação, figurinha) é puro, sem banco nem HTTP; os repositórios só traduzem em SQL. A reação não passa pelo `message_service`, que já é grande: tem serviço e fanout próprios, com o mesmo padrão da SPEC-034.

### Ordem de implementação sugerida

1. Contratos sincronizados com os mocks do aplicativo e do `tasks-api` (já alterados; os mocks saem primeiro para as telas andarem em paralelo).
2. Migração e a montagem de `Message` com os campos novos; reação (`PUT`, `DELETE`, lista e evento), que é a P1.
3. Menções: validação, `@todos`, o resultado do envio para a SPEC-028 e o teste de ponta a ponta (SC-002 e SC-003), que também é P1.
4. Citação e thread, com o filtro da lista, do contador e da prévia.
5. Figurinhas.
6. `getTaskSummary`, `publishTaskNotice` e `getMessageReference`; depois o `/tarefa` e o aviso no aparelho.
7. Aplicativo, tela por tela, com a conferência com o Figma; sincronia final do contrato (`x-sura-status` para `IMPLEMENTADO`) e descrição do PR.

## Conferência com o Figma

Os frames estão apontados no `spec.md` (CHAT 30.01 a 30.21 e TAR 35.17 a 35.19). **Nesta etapa os frames não foram abertos** por quem planejou; o plano usa só o que o `spec.md` descreve. O `tasks.md` terá, em cada história que cria ou altera uma tela, uma tarefa de conferência com os frames dela, e o resultado, tela por tela, vai na descrição do PR da spec (`AGENTS.md`, regra 8). O que o frame não desenha (os dois avisos) não é preenchido por quem implementa.

## Ajustes sugeridos ao `spec.md`

São da PO; o plano não os aplica.

1. **Dependências entre specs:** as SPEC-024, SPEC-031, SPEC-035 e SPEC-023 já têm merge; a SPEC-028 não tem, mas já tem plano. A seção e a premissa "a história 5 fica bloqueada até o merge da SPEC-035" estão desatualizadas.
2. **Edição com menção:** incluir um cenário (item 5 da PO).
3. **Figurinha como citação ou em thread:** dizer se vale (item 7 da PO).
4. **Casos de borda:** acrescentar "a mensagem de origem de uma tarefa que o colaborador não pode abrir mostra só 'Mensagem do Chat'", que hoje só está nos cenários da história 5.

## Acompanhamento de complexidade

| Violação | Por que é necessária | Alternativa mais simples descartada porque |
| --- | --- | --- |
| Evento novo `message.reactionsUpdated` (N2) | A reação é a ação mais frequente do canal geral, e cada uma geraria uma `Message` completa por destinatário | Reusar `message.updated`: simples, mas multiplica o custo do fanout pela audiência do canal geral |
| Mudança no `tasks-api` junto com o Chat (N9) | O aviso só pode ser publicado depois de conferir a tarefa, e o Chat não lê o banco de outro serviço | Confiar no aparelho: qualquer um avisaria "criou a tarefa" de uma tarefa que não criou |
