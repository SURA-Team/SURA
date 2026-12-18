# Plano de implementação: Notificações do SURA

**Branch da spec**: `feat/SPEC-040-notificacoes-do-sura` | **Data**: 2026-12-14 | **Spec**: [spec.md](spec.md)

**Entrada**: especificação da funcionalidade em `specs/040-notificacoes-do-sura/spec.md`

**Observação**: este arquivo é do Tech Lead (ADR-039, item 4): as decisões técnicas da funcionalidade ficam aqui. Uma dúvida do dev durante a implementação indica que o plano precisa de ajuste.

## Resumo

Todo aviso do SURA passa por um serviço novo, o `notifications-api`. Ele recebe o aviso dos módulos, guarda na central, envia o push e é o único lugar do estado de lido. Cada módulo continua decidindo quando avisar e quem recebe.

A abordagem, detalhada na [pesquisa](research.md):

- **Serviço próprio**, com banco `sura_notificacoes` e contrato de oito operações, sete públicas e uma interna (D1 e D2).
- **Publicação sem perda e sem fila:** o módulo grava o pedido de envio na transação do fato e o repete até o 202. A publicação é idempotente (D3 e D4).
- **Catálogo em código:** texto, destino, agrupamento e entrada na central de cada tipo ficam numa lista só. O push não recebe os dados do item (D6).
- **Um cartão por grupo** no celular, com a quantidade e um som só (D7).
- **Lido num lugar só:** o módulo lê da central a marca de novo e o contador dele (D11).
- **Aplicativo:** sino no cabeçalho comum, central, toque que abre o item e aviso de permissão desligada, sem consulta por temporizador (D12 a D14).
- **Emissores desta spec:** `users-api`, para o convite cancelado, e `files-api`, para o arquivo e a foto de perfil (D16 a D18). O Chat e Tarefas entram pelas specs deles (D20).

A spec é planejada e implementada sobre a `dev`, sem se empilhar em nenhuma outra.

## Decisão de origem

**Decisão** (Tech Lead, 2026-12-14): o registro do aparelho, o envio do push e a central ficam num serviço próprio de notificações, e não no `chat-api`.

**Motivo:** a central recebe avisos de cinco módulos. A SPEC-028 ainda não tem código, e mudar agora só custa replanejar. A SPEC-040 deixa de depender da SPEC-028, que passa a consumir a SPEC-040, assim como a SPEC-037.

**Como desfazer:** levar as tabelas e as rotas para outro serviço. Quem publica troca o endereço e o destino do token, sem mudar o contrato da operação.

Ela está registrada na DEC-113 q1 a q3 ([aba Decisões do Suricato](https://suricatotask.lovable.app/decisoes)), cuja primeira resposta, do mesmo dia, mantinha o registro e o envio na SPEC-028. O ADR-060 registra a troca.

## Contexto técnico

**Linguagem e versão**: Python 3.12 nos serviços; JavaScript no aplicativo React Native com Expo 58.

**Dependências principais**:

- `notifications-api`: as do `tasks-api` (FastAPI, SQLAlchemy 2, Alembic, psycopg 3, httpx, uvicorn e `sura-common`), com o extra `http2` do `httpx` (pacote `h2`), porque o APNs só aceita HTTP/2 (D8);
- aplicativo: `expo-notifications`, na versão do SDK 58;
- nos outros serviços, nenhuma.

**Armazenamento**: PostgreSQL, banco `sura_notificacoes`, com três tabelas. `users-api` e `files-api` ganham a tabela `notification_outbox`, cada um no próprio banco ([modelo de dados](data-model.md)).

**Testes**: pytest em `tests/unit`, `tests/contract` e `tests/integration`, com PostgreSQL pela variável `NOTIFICATIONS_TEST_POSTGRES_URL`; Jest e React Native Testing Library no aplicativo. Os casos por cenário estão em [contracts/README.md](contracts/README.md).

**Plataforma alvo**: serviço em contêiner gerenciado (ADR-002), com um processo em laço e uma rotina diária; aplicativo Android e iOS. Na web, há sino e central, sem push.

**Partes afetadas**:

- `services/notifications-api`, novo;
- `packages/python/sura-common`: o cliente de publicação (`sura_common.notifications`);
- `services/auth-api` e `services/users-api`: o identificador `notificacoes` nas listas do ADR-031;
- `services/users-api` e `services/files-api`: pedido de envio, rotina e os pontos que geram os avisos;
- `services/org-api`: `origin.resourceName` em `cancelPendingInvitations`;
- `apps/mobile`: sino, central, push, toque e textos das telas que voltam a prometer aviso;
- `infra/`: contêineres, banco, gateway, mock e Dockerfile; `.github/workflows/ci.yml`: o job do serviço.

**Metas de desempenho**: 95% dos avisos no celular em até 10 segundos (SC-002), pelo despacho imediato (D4); lista e resumo respondidos por índice, numa consulta cada.

**Restrições**:

- nenhum conteúdo do item no push, garantido pela forma do catálogo e por teste (D6);
- nenhuma consulta por temporizador no aplicativo, porque ela renovaria a inatividade do ADR-005 (D13);
- emissor simulado em `local` e `test`; as contas do FCM e do APNs são `PENDENTE` (ADR-060).

**Escala e escopo**: cinco módulos, quatro tipos nesta spec, até 500 destinatários por evento, 30 dias de guarda.

## Verificação da constituição

*BLOQUEIO: precisa passar antes da pesquisa da Fase 0. Confira de novo depois do desenho da Fase 1.*

| Princípio | Situação | Como é atendido |
| --- | --- | --- |
| I. Spec primeiro | Passa, com cinco pontos em aberto isolados | Spec, plano e contrato entram antes do código. Os cinco pontos de tela ou escopo estão em D19, marcados como `[NEEDS CLARIFICATION]`. As tarefas que dependem deles ficam separadas e não começam antes da resposta. O `tasks.md` foi gerado com esses pontos abertos, o que o "Fluxo de desenvolvimento" da constituição não permite: a exceção é do Tech Lead e está em "Acompanhamento de complexidade" |
| II. Contrato primeiro e compatível | Passa | Contrato novo e dois acréscimos já nesta branch. Dois campos opcionais esperam o merge da spec que mexe na mesma operação ([contracts/README.md](contracts/README.md)). Nenhuma rota ou campo em uso sai |
| III. Serviços donos dos próprios dados | Passa | Banco próprio; situação e nome vêm do Serviço de Usuários por API. O nome do autor e os dados do resumo são cópia do momento do aviso, sem atualização, e saem em 30 dias. `sura-common` ganha só o cliente, sem tabela. O serviço está no HLD revisto |
| IV. Segurança, autorização e LGPD | Passa | Operações públicas exigem autenticação e só alcançam o que é de quem pede (D2). A interna segue o ADR-031 e responde 404 no gateway. Push mínimo, guarda de 30 dias e dados do evento apagados no processamento estão no ADR-060 revisto, por serem de mão única |
| V. Auditoria, histórico e observabilidade | Passa | Nenhuma regra manda auditar aviso, e a ação de origem já é auditada. Logs JSON com correlação, sem token de push, e-mail, nome nem texto |
| VI. Testes em camadas | Passa | Os 27 cenários têm caso em [contracts/README.md](contracts/README.md) |
| VII. Telas e estados | Passa, com pendência da UX/UI | Os 11 frames foram abertos em 2026-12-14. As dúvidas e as divergências estão em D19 |
| VIII. Clientes sem regra de negócio | Passa | O servidor decide quem recebe, o texto, o contador e o lido. O aplicativo só decide não mostrar o push do item que está aberto |
| IX. Simplicidade | Passa, com justificativas | Um serviço, um processo em laço, uma rotina diária e duas dependências, justificados em "Acompanhamento de complexidade" |

**Depois do desenho da Fase 1**: a verificação continua igual. O desenho não criou código de erro, permissão nem fila.

## Contratos e decisões do acervo

- **Contratos alterados:** [Notificações](../../docs/04-contratos/openapi/notificacoes.openapi.yaml), novo; [Autenticação e Acessos](../../docs/04-contratos/openapi/autenticacao-e-acessos.openapi.yaml) e [Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml), com o consumidor `notificacoes`; o [README dos contratos](../../docs/04-contratos/openapi/README.md). Depois dos merges, Arquivos (#191) e Usuários de novo (#189).
- **ADRs seguidos:** ADR-001, ADR-005, ADR-007, ADR-010, ADR-011, ADR-012, ADR-019, ADR-021, ADR-022, ADR-023, ADR-031, ADR-039, ADR-050, ADR-060 e ADR-061.
- **ADRs revistos, em PR próprio** (branch `docs/SPEC-040-adr-do-servico-de-notificacoes`): [ADR-060](../../docs/02-arquitetura/adrs/ADR-060-push-do-aplicativo-por-fcm-e-apns.md), com o serviço próprio e a guarda; [ADR-061](../../docs/02-arquitetura/adrs/ADR-061-avisos-de-tarefa-e-painel-da-equipe.md), com o aviso e o visto na central; ADR-050 e [HLD geral do SURA](../../docs/02-arquitetura/hld/hld-geral-sura.md), com a referência e o serviço. **O código desta spec só recebe merge depois dele** (`AGENTS.md`, Como agir, item 2).
- **Decisões do Suricato:** DEC-006 q2, DEC-060 q1 e q2, DEC-065 q1 e q2, DEC-079 q3, DEC-082 q4, DEC-091 q1 (revista pela DEC-110), DEC-110 q1 a q3, DEC-113 q1 a q3 (veja "Decisão de origem"), DEC-115 (pendente, veja "Pontos em aberto"), DOC-066 c3, DOC-069 q2 e DOC-076 q2.

## Decisões técnicas

Todas, menos a D1, são **Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-14)**. O motivo e o modo de desfazer de cada uma estão na [pesquisa](research.md), no item de mesmo número.

| Nº | Decisão | Motivo | Como desfazer |
| --- | --- | --- | --- |
| D2 | Operações públicas só com autenticação, sem permissão nova | Todo colaborador recebe avisos e só vê os dele | Catálogo com permissão para todos os perfis |
| D3 | Pedido de envio no banco do módulo, repetido até o 202; cliente em `sura_common` | Sem mensageria, a queda entre o commit e a chamada perderia o aviso | Publicar direto e apagar a tabela |
| D4 | Resposta 202, despacho imediato e laço de 30 segundos; push no máximo uma vez e só até 15 minutos do fato | SC-002, e o aviso fica na central | Variáveis de ambiente |
| D5 | Situação conferida em `lookupUserDirectory` no despacho | Evita replicar usuários | Cópia sincronizada |
| D6 | Catálogo em código, com os dados do push separados | Conteúdo mínimo por construção | Tabela lida na subida |
| D7 | Um cartão por grupo, substituído, com um som | Não atrasa o aviso esperando a última verificação | Regra por tipo no catálogo |
| D8 | `httpx[http2]` e JWT com `cryptography`, sem SDK | Dependência pequena | Outro emissor atrás da porta |
| D9 | Um registro por aparelho, renovado na abertura, com 7 dias | ADR-060 | Prazo configurável |
| D10 | Contadores calculados na leitura | Não há contador a divergir | Contador gravado |
| D11 | Lido só na central; gancho único nas telas de item | Um estado, um lugar | Marca no módulo |
| D12 | O aplicativo esconde o push do item aberto e o marca como lido | O servidor não sabe a tela | Informar a tela ao servidor |
| D13 | Sino atualizado por eventos do aplicativo, sem temporizador nem WebSocket | Temporizador manteria a sessão viva | Evento na conexão do Chat |
| D14 | Sem permissão, sem registro; 40.11 no Chat, como no frame | É o que está desenhado | Só aplicativo |
| D15 | 30 dias, dados do evento apagados ao processar, sem auditoria | DEC-110 q3 e LGPD | Prazo configurável |
| D16 | `users-api` emite o convite cancelado, e o `org-api` só manda o nome do recurso | Quem convidou e o motivo estão em Usuários | Apagar a chamada e a tabela |
| D17 | `files-api` emite só para a biblioteca, agrupado por `uploadBatchId` | Os textos falam de "Ver arquivos" | Campo opcional; apagar a chamada |
| D18 | Foto: só a já vinculada, depois da conclusão | FR-015 | Retirar o tipo |
| D20 | O silêncio e quem recebe ficam no `chat-api` | FR-002 e FR-017 | — |

## Pontos em aberto

Estão na DEC-115, para a Bianca, nesta ordem (A é a q1 e E é a q5). Não travam o resto. Cada um tem tarefa própria no `tasks.md`, marcada com o item:

- **A:** o que o toque no aviso de convite cancelado abre. Resposta (q1): a pessoa fica na central, e o aviso fica lido;
- **B:** o que o toque no push agrupado abre. Resposta (q2): a central, com os avisos do grupo no topo;
- **C:** onde o NOTIF 40.11 aparece além do Chat. Resposta (q3): também na Tela Inicial, com o mesmo componente;
- **D:** se o acesso de emergência às pastas, do ADR-054, gera aviso nesta spec. Resposta (q4): não, entra pela spec de pastas;
- **E:** o resumo dos outros quatro motivos de cancelamento. Resposta (q5): a frase do frame 40.03, trocando só o fim.

Todos foram respondidos em 2026-12-14 na DEC-115, com a recomendação. As recomendações e o registro estão na pesquisa, D19.

## O que começa já e o que espera

| Parte | Começa na `dev` | Espera |
| --- | --- | --- |
| Serviço, contrato, banco, central, push simulado, guarda, CI e Compose | Sim | — |
| Sino, central, toque, permissão e item indisponível no aplicativo | Sim | — |
| Pedido de envio (`notification_outbox`), rotina e cliente em `users-api` e `files-api` | Sim | — |
| Emissão do convite cancelado, `resourceName` e textos das confirmações | Não | #189 (SPEC-010) |
| Emissão do arquivo, `uploadBatchId`, tela de resultado e ARQ 01.21 | Não | #191 (SPEC-001) |
| Emissão da foto recusada | Não | #191, pelo ponto de emissão, e #197 (SPEC-017), pelo vínculo e pela tela |
| Marca de novo e contador de Minhas tarefas | Só a API e o gancho | #178 (SPEC-036) e #179 (SPEC-037), que os usam |
| Mensagem comum, menção, @todos e solicitação | Só a API, testada com tipos de teste | #165 (SPEC-028), #167 (SPEC-030) e #160 (SPEC-023), que os publicam |
| Push em aparelho real | Não | Contas do FCM e do APNs (`PENDENTE`) |

Nenhum PR precisa entrar antes do começo da implementação. **Para o merge desta spec**, precisam ter entrado o PR dos ADRs, o #189, o #191 e o #197. Se algum atrasar, o PO pode levar a história dele a uma spec de continuação (`AGENTS.md`, Spec-Driven Development, regra 9), e o resto recebe merge.

### Conflitos previstos com PRs abertos

| Arquivo | PRs | Como evitar |
| --- | --- | --- |
| Migrações do `users-api` | #189 e #197 criam migrações sobre a mesma ponta | A migração de `notification_outbox` é refeita sobre a ponta da `dev` a cada merge, com uma cabeça só |
| Migrações e `quarantine.py` do `files-api` | #191 | Só a tabela e o cliente entram antes; o ponto de emissão espera |
| `internal_auth.py` do `users-api` e lista de consumidores | #160, #165, #179 e #189 | Acréscimo de uma linha; resolver no merge |
| `AuthProvider.jsx`, `app.json` e `package.json` do aplicativo | #191 e #197 | Mudanças pequenas e localizadas; trazer a `dev` antes de T051 e T052 |
| `AppHeader` e `app/_layout.jsx` | #178 e #197 | Sino e provedor são acréscimos isolados |
| `chat/index.jsx` (40.11) | #160, #165 | O aviso é um componente só, com uma linha na tela |
| Compose, `nginx.conf`, `toxiproxy.json` e README da raiz | Specs com serviço ou rota nova | Blocos próprios, sem reordenar |
| `redocly.yaml` e README dos contratos | Quase todos | Linhas ao fim das listas |

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/040-notificacoes-do-sura/
├── spec.md
├── plan.md               # Este arquivo
├── research.md           # Fase 0: decisões D1 a D20
├── data-model.md         # Fase 1: tabelas, catálogo e estados do aplicativo
├── quickstart.md         # Fase 1: guia de validação
├── contracts/README.md   # Fase 1: mudanças nos contratos e casos por cenário
├── checklists/
└── tasks.md              # Fase 2 (/speckit-tasks)
```

### Código-fonte (raiz do repositório)

```text
services/notifications-api/                      # novo (D1)
├── alembic/versions/                            # notification_events, notifications, push_devices
├── src/notifications_api/
│   ├── domain/
│   │   ├── catalog.py                           # tipos, textos, destinos e agrupamento (D6)
│   │   ├── notification.py                      # aviso, grupo e chave do cartão (D7)
│   │   └── push.py                              # mensagem de push e resultado do envio
│   ├── application/
│   │   ├── ports/                               # repositórios, diretório, emissor, identidade
│   │   ├── publish_notifications.py             # validação e idempotência (D3)
│   │   ├── dispatch_notifications.py            # despacho (D4 e D5)
│   │   ├── notification_center.py               # lista, resumo, itens e lido (D10 e D11)
│   │   └── push_devices.py                      # registro e remoção (D9)
│   ├── infrastructure/
│   │   ├── clients/                             # identidade, diretório e token de serviço
│   │   ├── database/                            # modelos e sessão
│   │   ├── postgres_*_repository.py
│   │   └── push/                                # simulado, FCM, APNs e escolha (D8)
│   ├── api/                                     # rotas, schemas, erros, internal_auth
│   ├── jobs/                                    # dispatch_pending e purge_expired
│   ├── settings.py
│   └── main.py
└── tests/unit, tests/contract, tests/integration e tests/support

packages/python/sura-common/src/sura_common/notifications/   # cliente de publicação (D3)

services/users-api/src/users_api/
├── application/invitation_notifications.py      # monta o evento do convite (D16)
├── infrastructure/postgres_notification_outbox.py
└── jobs/publish_notifications.py                # rotina em laço

services/files-api/src/files_api/
├── application/file_notifications.py            # monta os eventos de arquivo e foto (D17 e D18)
├── infrastructure/repositories/postgres_notification_outbox.py
└── jobs/publish_notifications.py

apps/mobile/src/
├── app/notifications/index.jsx                  # central
├── app/notifications/unavailable.jsx            # 40.10
├── features/notifications/                      # lista, sino, aviso de permissão, modelo e ganchos
├── providers/NotificationsProvider.jsx          # resumo, itens abertos e registro
└── services/notifications/                      # fachada real e mock, registro, canais, tratador e toque

infra/                                           # Compose, gateway, banco, mock na porta 8672, Dockerfile
.github/workflows/ci.yml                         # job do notifications-api, no modelo do chat-api
```

**Decisão de estrutura**: o serviço copia as camadas e os clientes do `tasks-api`, o mais recente. O registro e os emissores seguem o desenho que a SPEC-028 já tinha para o `chat-api`. Nenhum código existente é reorganizado.

## Ordem de entrega

1. **Preparação e Base:** serviço, banco, CI, Compose, listas do ADR-031, catálogo, publicação e registro do aparelho.
2. **História 1:** despacho, push, toque e permissão.
3. **História 2:** central, sino e lido. Com as histórias 1 e 2, as SPEC-028 e 037 já podem consumir o serviço depois do merge.
4. **Histórias 3, 4 e 5:** a parte de cada emissor que não espera ninguém; depois, o resto, na ordem em que o #189, o #191 e o #197 entrarem.
5. **Acabamento:** guarda, medição, documentação técnica e conferência final.

## Pendências que não bloqueiam o plano

- **Bianca (PO e UX/UI):** os cinco pontos em aberto, as divergências de frame de D19 e os ajustes do `spec.md` listados no PR.
- **Tech Lead:** replanejar a SPEC-028 e a SPEC-037 sobre este contrato (D20).
- **Conta da empresa (externo, `PENDENTE`):** projeto do Firebase, chave do APNs e aceite dos termos.
- **Infraestrutura:** o agendamento do laço e da rotina diária na nuvem chega com a escolha do provedor (ADR-044).
- **Fora desta spec:** o `tasks-api` não tem filtro nem job no `ci.yml`, e os testes dele não rodam no CI. É um Retoque ou tarefa técnica própria.
- **Implantação:** em cada ambiente, cadastrar o segredo de serviço de `notificacoes` na Auth API (ADR-031). Em `local` e `test`, ele é dispensado.
- **Aviso ao time, no PR:** o banco novo exige criar `sura_notificacoes` à mão ou recriar o volume local.

## Acompanhamento de complexidade

| Violação | Por que é necessária | Alternativa mais simples descartada porque |
| --- | --- | --- |
| `tasks.md` gerado com cinco `[NEEDS CLARIFICATION]` abertos | Decisão do Tech Lead para esta spec, em 2026-12-14. Os pontos são de tela ou de escopo e atingem cinco tarefas (T057, T058, T087, T088 e, por depender da T087, a T089). Para desfazer, parar a implementação até as respostas | Esperar as cinco respostas pararia as outras tarefas, que não dependem delas |
| Serviço novo (`notifications-api`) | Recebe dados de cinco módulos, e nenhum deles é o dono (D1, ADR-060) | No `chat-api`, uma parada do Chat tiraria todos os avisos, e a SPEC-040 dependeria da SPEC-028 |
| Processo em laço no serviço e nos dois emissores | Sem mensageria, é o que entrega o aviso depois de uma queda (D3 e D4) | Só a tentativa imediata perderia o aviso de convite e de arquivo, que não aparece em outro lugar |
| Tabela `notification_outbox` repetida em dois serviços | Precisa estar na transação do fato, no banco de cada um (constituição, III) | Uma tabela comum exigiria acesso ao banco de outro serviço |
| Dependência `h2`, pelo extra `http2` do `httpx` | O APNs só aceita HTTP/2 | O SDK do Firebase é maior e não dispensa a chave do APNs |
| Dependência `expo-notifications` | Permissão, token nativo, canais e toque | Não há outra forma no Expo sem código nativo próprio |
