# Plano de implementação: Prazos e avisos

**Branch da spec**: `feat/SPEC-037-prazos-e-avisos` | **Data**: 2026-12-18 | **Spec**: [spec.md](spec.md)

**Entrada**: especificação da funcionalidade em `specs/037-prazos-e-avisos/spec.md`

**Observação**: este arquivo é do Tech Lead (ADR-039, item 4). Foi redigido em modo direto, com as decisões novas listadas para o veto dele na seção "Decisões técnicas". Uma dúvida do dev durante a implementação indica que o plano precisa de ajuste.

## Resumo

O responsável recebe avisos de prazo automáticos (véspera, dia e atraso) e as pessoas envolvidas recebem avisos do que muda na tarefa (atribuição, conclusão, devolução, troca de responsável e prazo alterado). Os avisos saem por push e aparecem como novidade no app: contador na entrada de Minhas tarefas e marca de novo no item.

A abordagem técnica, detalhada na [pesquisa](research.md):

- **Sem aviso guardado em Tarefas.** O aviso, o "lido" e o push já são do Serviço de Notificações (SPEC-040, DEC-110 q1). O `tasks-api` só publica eventos em `publishNotifications` e não grava título, descrição, aviso nem estado de lido (D1).
- **Oito tipos novos** `tasks.*` no catálogo do `notifications-api`, já no contrato de Notificações desta branch (D2).
- **Avisos de mudança:** gravados num pedido de envio (`notification_outbox`) na mesma transação da alteração e publicados logo depois do commit, com repetição até o 202 (D3).
- **Avisos de prazo:** uma rotina a cada 60 segundos lê o estado vigente das tarefas abertas e publica a etapa devida. Duas colunas novas em `tasks` (`notice_anchor_at` e `deadline_notice_stage`) evitam avisos de horário já passado e repetidos (D4 a D7).
- **Aplicativo:** o destino do toque `taskDetail`, o contador e a marca de novo lidos do que o Serviço de Notificações já expõe (`unreadItemCount` e `listUnreadNotificationItems`), a marca de lido pelo `useOpenNotificationItem` e o aviso de tarefa indisponível (D12 a D14).

## Contexto técnico

**Linguagem e versão**: Python 3.12 (`tasks-api` e `notifications-api`); JavaScript no aplicativo React Native com Expo (`apps/mobile`).

**Dependências principais**: as dos serviços atuais, mais o cliente `sura_common.notifications` da SPEC-040. Nenhuma dependência nova no backend nem no aplicativo.

**Armazenamento**: PostgreSQL do `tasks-api` (`sura_tarefas`, ADR-001). Uma migração acrescenta duas colunas e um índice em `tasks` e cria `notification_outbox` ([modelo de dados](data-model.md)). O `notifications-api` não ganha tabela: só entradas no catálogo em código.

**Testes**:

- **`tasks-api`:** pytest em `tests/unit` (regra de horários, etapas e destinatários), `tests/contract` e `tests/integration` (rotina e outbox).
- **`notifications-api`:** testes do catálogo (texto, destino, ausência de título e descrição no push).
- **Aplicativo:** Jest e React Native Testing Library.
- **Por cenário:** os casos estão em [contracts/README.md](contracts/README.md).

**Plataforma alvo**: os contêineres atuais (ADR-002); uma rotina nova no `tasks-api`, no mesmo formato das de reconciliação e expurgo. Aplicativo Android e iOS.

**Partes afetadas**:

- `services/tasks-api`: migração, domínio dos avisos, publicação nos casos de uso existentes, rotina de prazo e rotina do outbox;
- `services/notifications-api`: oito entradas no catálogo e o destino `taskDetail`;
- `apps/mobile`: destino do toque, contador, marca de novo, marca de lido no detalhe e o aviso de indisponível;
- no acervo, já alterado nesta branch: o [Contrato OpenAPI de Notificações](../../docs/04-contratos/openapi/notificacoes.openapi.yaml).

**Metas de desempenho**:

- SC-001 (aviso de prazo em até 5 minutos): rotina a cada 60 segundos, com índice parcial nas tarefas candidatas (D4).
- SC-002 (aviso de mudança em até 10 segundos): publicação logo depois do commit; o laço de 30 segundos do outbox só cobre a falha (D3).

**Restrições**:

- **LGPD e segurança (constituição, IV):**
  - o evento, o outbox, os logs e o push não levam título nem descrição da tarefa (FR-007, SC-003, ADR-061 item 5);
  - a chamada ao `notifications-api` usa o token de serviço do ADR-031 (`gerenciamento-de-tarefas` já é consumidor);
  - o toque no push não dá acesso: o `getTask` aplica a regra de quem vê da SPEC-035 (FR-008).
- **Falhas:** o Serviço de Notificações fora do ar não impede a ação do usuário (o pedido fica no outbox) nem perde o aviso (repetição até o 202).
- **Offline:** o detalhe aberto pelo push sem internet usa os últimos dados ou avisa que precisa de internet (TAR 37.06).

**Escala e escopo**:

- 8 tipos de aviso, 2 colunas, 1 tabela, 1 índice e 2 rotinas;
- nenhuma operação nova nem permissão nova.

## Verificação da constituição

*BLOQUEIO: precisa passar antes da pesquisa da Fase 0. Confira de novo depois do desenho da Fase 1.*

| Princípio | Situação | Como é atendido |
| --- | --- | --- |
| I. Spec primeiro | Passa | `spec.md` sem `[NEEDS CLARIFICATION]`. O que falta (fuso por propriedade, hora do aviso de atraso sem hora e contador por bloco) vai como pendência da PO e tem padrão provisório fácil de desfazer. O plano é feito sobre as bases SPEC-036 e SPEC-040 (um nível cada, ambas na `dev` ou empilhadas), conforme a regra 4 do `AGENTS.md` |
| II. Contrato primeiro e compatível | Passa | O contrato de Notificações recebeu, antes do código, os oito tipos, a tela `taskDetail` e o parâmetro `taskId`; passa no lint do Redocly. Só acrescenta valores: nenhum campo nem rota é removido ou mudado |
| III. Serviços donos dos próprios dados | Passa | O aviso e o lido ficam no `notifications-api`. O `tasks-api` só tem o outbox no próprio banco. Nome de quem agiu vem de Usuários, pelo próprio Serviço de Notificações |
| IV. Segurança, autorização e LGPD | Passa | Sem permissão nova (D2 da SPEC-040): cada colaborador vê só os avisos dele. Conteúdo mínimo por construção (D11). Segue ADR-031, ADR-060 e ADR-061 |
| V. Auditoria, histórico e observabilidade | Passa | Aviso não é histórico funcional nem auditoria (D15 da SPEC-040). Logs JSON com contagens e a correlação, sem título (D17) |
| VI. Testes em camadas | Passa | Cada cenário de aceite tem caso em [contracts/README.md](contracts/README.md) |
| VII. Telas e estados | Passa, com pendências da UX/UI | Estados e frames TAR 37.01 a 37.10 estão na spec. Pendências abaixo. A conferência com o Figma está no fim do plano |
| VIII. Clientes sem regra de negócio | Passa | Horário, destinatário, agrupamento e texto são do servidor. O app só mostra o contador e a marca que o servidor devolve |
| IX. Simplicidade | Passa | Nenhum serviço, fila, dependência nem permissão. O prazo é lido do estado, sem agendador por tarefa (D4). O outbox repete o padrão da SPEC-040 |

**Depois do desenho da Fase 1**: a verificação continua igual. O desenho acrescentou só as colunas de âncora e de etapa, que mantêm a regra "o aviso de horário passado não sai" sem fila de agendamento.

## Contratos e decisões do acervo

- **Contratos:**
  - **Alterado, neste PR:** [Contrato OpenAPI de Notificações](../../docs/04-contratos/openapi/notificacoes.openapi.yaml): os tipos `tasks.*`, a tela `taskDetail` e `taskId` no destino. O resumo está em [contracts/README.md](contracts/README.md).
  - **Sem mudança:** o [Contrato OpenAPI de Gerenciamento de Tarefas](../../docs/04-contratos/openapi/gerenciamento-de-tarefas.openapi.yaml). Nenhuma rota, campo ou código novo: a marca de novo vem de Notificações.
- **ADRs seguidos:** ADR-001, ADR-002, ADR-010, ADR-011, ADR-012, ADR-029, ADR-031, ADR-046, ADR-047, ADR-060 e ADR-061. O ADR-060 e o ADR-061 estão em revisão no PR #216 (SPEC-040); o merge dele precisa vir antes do desta spec.
- **Decisões do Suricato:** DEC-006 q2, DEC-022 q3, DEC-023, DEC-091 q1, DEC-110 q1 e q3 e as decisões da PO de 2026-12-02 citadas no `spec.md`, na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes).
- **Conflitos com PRs abertos** (AGENTS.md, "Como agir", item 5):
  - **#212, SPEC-040:** base desta spec. O contrato de Notificações desta branch vem dela; o merge dos dois contratos não conflita, porque 037 só acrescenta valores a listas.
  - **#178, SPEC-036:** base desta spec. A devolvida sem responsável, a reabertura e a mudança de prazo desta spec já estão lá.
  - **#216 (ADR-060 e ADR-061, SPEC-040):** o ADR-061 ainda descreve o aviso guardado em Tarefas (itens 5 e 6). Com a decisão D1, o aviso e a guarda de 30 dias são do `notifications-api`; o PR #216 já ajusta isso. Se não ajustar, este PR leva a revisão do ADR-061.
  - **#165, SPEC-028:** o silêncio do Chat não vale para tarefas (FR-009): o `notifications-api` não conhece silêncio, então não há conflito.
  - **#180 (SPEC-038) e #181 (SPEC-039):** sem efeito nesta spec. As duas citam o ADR-045 no lugar do ADR-047.

## Decisões técnicas

Todas são **proposta do Tech Lead no modo direto** (2026-12-18), listadas para veto. O motivo e o modo de desfazer de cada uma estão na [pesquisa](research.md), no item de mesmo número.

| Nº | Decisão | Motivo | Como desfazer |
| --- | --- | --- | --- |
| D1 | O `tasks-api` não guarda aviso, lido nem texto: só publica em `publishNotifications` | DEC-110 q1; um só estado de lido (SPEC-040, D11) | Tabela de avisos em Tarefas |
| D2 | Oito tipos `tasks.*` no catálogo, sem `params`; módulo `tasks`, `itemId` = tarefa | Conteúdo mínimo (FR-007); contador e marca de novo já existem em Notificações | Acrescentar `params` opcionais |
| D3 | Avisos de mudança no outbox, na transação da alteração; publicados logo após o commit; repetição por rotina de 30 s | Mesmo padrão da SPEC-040 (D3); a queda entre commit e chamada não perde aviso | Publicar direto, sem tabela |
| D4 | Aviso de prazo por rotina de 60 s sobre o estado vigente, sem fila de agendamento | Muda de prazo, conclui ou devolve sem cancelar nada (FR-002 e FR-003) | Fila de agendamento por tarefa |
| D5 | `notice_anchor_at` em `tasks`: instante em que os avisos de prazo foram "armados"; só saem horários depois dele | Casos de borda: horário que já passou, prazo no passado, reabertura | Calcular pela data de criação |
| D6 | Etapas e horários: véspera às 9h; dia às 9h (sem hora) ou 1 h antes (com hora); atraso quando vence, e às 9h do dia seguinte quando o prazo não tem hora (pendência PO). Fuso `TASKS_TIME_ZONE` (pendência PO) | Decisão da PO de 2026-12-02; o fuso por propriedade não existe em Estrutura | Constante e variável de ambiente |
| D7 | `deadline_notice_stage` em `tasks` (0 a 3) e tolerância de 2 horas: a rotina avança a etapa mesmo quando não envia | Uma passagem não repete aviso; a tarefa sai da busca | Livro de avisos enviados |
| D8 | Chave do evento `{tarefa}:{tipo}:{âncora}` (prazo) e `{tarefa}:{tipo}:{versão}` (mudança); `occurredAt` é o horário previsto ou o do fato | Idempotência em Notificações (`duplicate`) | Chave por data |
| D9 | Destinatário: o responsável no instante; devolvida, concluída ou excluída não gera aviso de prazo | FR-002 e casos de borda | — |
| D10 | `groupKey` do aviso de prazo: `{tipo}:{horário previsto}`; os de mudança não agrupam | TAR 37.03; DEC-115 q2 da SPEC-040 | Sem chave |
| D11 | Textos de push e central no catálogo, provisórios, a conferir com o TAR 37.10 | O Figma não foi aberto neste plano | Editar o catálogo |
| D12 | Destino do toque `taskDetail` com `taskId`; o app confere com `getTask` e abre o "indisponível" em 403 ou 404 | FR-008; mesmo caminho dos arquivos (SPEC-040, D12) | — |
| D13 | Contador = `unreadItemCount` do módulo `tasks`; marca de novo = `listUnreadNotificationItems(tasks)`; lido ao abrir o detalhe, por `useOpenNotificationItem` | FR-006 sem estado novo | Estado no `tasks-api` |
| D14 | Sem contador por bloco (TAR 37.09 e 37.10): fora do MVP, até a PO decidir | Nenhum requisito pede | Somar por bloco no app |
| D15 | Sem permissão nova e sem tela de ajuste: o aviso não desliga (FR-009) | SPEC-040, D2 | — |
| D16 | O silêncio do Chat não vale: o `notifications-api` não conhece conversa | FR-009; SPEC-040, FR-017 | — |
| D17 | Log da rotina: contagens por tipo e a correlação; nunca título, descrição nem nome | Princípios IV e V | — |

## Pendências que não bloqueiam o plano

- **PO** (a registrar na aba Decisões do Suricato; o padrão provisório vale até a resposta):
  - **P1. Fuso.** A Estrutura Organizacional não guarda o fuso da propriedade, e o `spec.md` manda usar o dela. Recomendação: usar `TASKS_TIME_ZONE` (`America/Sao_Paulo`) para todos no MVP, como a SPEC-035 já faz no atraso, e abrir uma spec de continuação para o campo da propriedade, que muda o contrato e a tela de propriedades (UX/UI).
  - **P2. Hora do aviso de atraso sem hora no prazo.** O `spec.md` diz "quando o prazo vence", que no prazo sem hora é a meia-noite. Recomendação: às 9h do dia seguinte.
  - **P3. Contador por bloco** (TAR 37.09 e 37.10). Recomendação: fora do MVP.
- **UX/UI:**
  - os textos do push e da central de cada tipo e do agrupamento (TAR 37.10) são conferidos com o frame na implementação; o plano usa textos provisórios;
  - o TAR 37.05 (tarefa indisponível) é o NOTIF 40.10 da SPEC-040 ou uma tela própria? Recomendação: reaproveitar a de Notificações;
  - a entrada de Minhas tarefas no menu (TAR 37.07 e 37.08), pendência herdada da SPEC-035 e da SPEC-036.
- **Specs irmãs:** corrigir o ADR-045 para ADR-047 nas premissas desta spec e das SPEC-038 e SPEC-039, nos PRs #179, #180 e #181.
- **Implantação:** registrar o catálogo `tasks` no `notifications-api` e subir a rotina `publish_deadline_notices`, a cada 60 segundos, e a `publish_notifications`, a cada 30 segundos, em cada ambiente.

## Dependências

- **SPEC-036 e SPEC-040:** bases deste planejamento, cada uma em um nível, trazidas por `git merge`. O PR desta spec fica em rascunho até o merge das duas.
- **SPEC-028:** só o push no aparelho, que a SPEC-040 já usa.
- **ADR-060 e ADR-061 revistos (PR #216):** o merge vem antes do desta spec.

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/037-prazos-e-avisos/
├── spec.md
├── plan.md               # Este arquivo
├── research.md           # Fase 0: motivos e alternativas de D1 a D17
├── data-model.md         # Fase 1: colunas, outbox, etapas e catálogo
├── quickstart.md         # Fase 1: guia de validação
├── contracts/
│   └── README.md         # Fase 1: mudança no contrato e casos de teste por cenário
├── checklists/
│   └── requirements.md
└── tasks.md              # Fase 2 (/speckit-tasks)
```

### Código-fonte (raiz do repositório)

```text
services/tasks-api/
├── alembic/versions/20261218_tar003a_deadline_notices.py   # colunas, índice e notification_outbox
├── src/tasks_api/
│   ├── domain/
│   │   ├── deadline_notices.py      # horários das etapas e a etapa devida (D6 e D7)
│   │   └── task_notices.py          # tipo, destinatário e ator de cada mudança (D8 e D9)
│   ├── application/
│   │   ├── notice_publisher.py      # monta eventos e grava no outbox (D3)
│   │   ├── notification_outbox.py   # publicação, repetição e expurgo, como no files-api
│   │   ├── publish_deadline_notices.py  # a passagem da rotina de prazo (D4)
│   │   ├── create_task.py, update_task.py, change_task_status.py, return_task.py,
│   │   │   reconcile_assignees.py   # passam a enfileirar os avisos e a rearmar a âncora
│   │   └── ports/notification_outbox.py
│   ├── infrastructure/
│   │   ├── clients/notifications_api_publisher.py   # `send` do cliente comum, com token de serviço
│   │   ├── database/models.py       # colunas novas e `NotificationOutboxModel`
│   │   └── postgres_task_repository.py  # candidatas ao aviso de prazo, com reserva
│   └── jobs/
│       ├── publish_deadline_notices.py  # a cada 60 s
│       └── publish_notifications.py     # a cada 30 s
└── tests/unit, tests/contract e tests/integration

services/notifications-api/src/notifications_api/
├── domain/catalog.py                # oito entradas `tasks.*` e a tela `taskDetail`
└── api/schemas.py                   # valor novo de `NotificationScreen`

apps/mobile/src/
├── services/notifications/notification-types.js     # tipos e `TASK_DETAIL`
├── services/notifications/notification-targets.js   # destino `taskDetail`, com `getTask`
├── services/notifications/notification-routes.js    # rota do detalhe da tarefa
├── features/tasks/useTasksNews.js                   # contador e itens novos de Notificações
├── features/tasks/components/TaskListItem/          # marca de novo
└── app/tasks/[id]/index.jsx                         # `useOpenNotificationItem("tasks", [id])`
```

**Decisão de estrutura**:

- Nada de reorganização: os arquivos novos seguem as camadas de cada serviço.
- O horário das etapas e a etapa devida ficam em `domain/deadline_notices.py`, sem banco nem relógio, para serem testados de forma unitária.
- O outbox é copiado do `files-api`, e não movido para o `sura-common`, porque `packages/` não acessa banco (constituição, III) e a abstração não se justifica ainda (IX).

## Ordem de implementação

Tudo nesta branch e neste PR (ADR-039, item 3):

1. **Base:** SPEC-036 e SPEC-040 trazidas por `git merge`. O `/speckit-implement` só começa depois do merge do PR #216.
2. **Fundação:** migração, modelos, outbox e rotina do outbox no `tasks-api`, e as oito entradas do catálogo no `notifications-api`.
3. **História 2 (P1), avisos do que muda:** publicação nos casos de uso existentes. É o menor fluxo de ponta a ponta (constituição, IX).
4. **História 1 (P1), avisos de prazo:** domínio das etapas, âncora e rotina de 60 segundos.
5. **História 3 (P2), onde aparecem:** destino `taskDetail`, contador, marca de novo, lido no detalhe e o "indisponível".
6. **Conferência com o Figma** de cada tela, com o resultado no PR.

## Conferência com o Figma

Os frames não foram abertos neste planejamento. Na implementação, cada tarefa de tela abre pelo MCP do Figma os frames da tabela de telas do `spec.md` (TAR 37.01 a 37.10) e confere a tela pronta contra eles. O TAR 37.10 é a fonte dos textos do catálogo (D11). O resultado, tela por tela, vai na descrição do PR.

## Ajustes sugeridos ao `spec.md`

- Trocar ADR-045 por ADR-047 nas referências e premissas (PR #179).
- Citar o fuso `TASKS_TIME_ZONE` e a hora do aviso de atraso sem hora quando a PO responder a P1 e a P2.

## Acompanhamento de complexidade

Nenhuma violação a justificar. A única repetição consciente é o outbox, copiado do `files-api` (D3).
