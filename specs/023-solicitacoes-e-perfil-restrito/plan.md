# Plano de implementação: Solicitações de conversa e perfil restrito

**Branch da spec**: `feat/SPEC-023-solicitacoes-e-perfil-restrito` | **Data**: 2026-12-04 | **Spec**: [spec.md](spec.md)

**Entrada**: especificação da funcionalidade em `specs/023-solicitacoes-e-perfil-restrito/spec.md`

**Observação**: este arquivo é do Tech Lead (ADR-039, item 4): as decisões técnicas da funcionalidade ficam aqui. Uma dúvida do dev durante a implementação indica que o plano precisa de ajuste.

## Resumo

A conversa 1 pra 1 nova passa a chegar a quem recebe em Solicitações, e algumas pessoas, como as do RH, passam a ter perfil restrito, que só recebe conversa nova de quem tem permissão (DEC-015). Tudo cresce sobre o `chat-api` da [SPEC-022](../022-conversas/spec.md) e o envio de mensagens da [SPEC-024](../024-mensagens-em-tempo-real/spec.md), as duas ainda em PR.

- **Solicitações.** Cada participação de conversa 1 pra 1 ganha o estado da conversa para aquele participante: `accepted`, `pending`, `archived` ou `deleted`. Quem abre fica com `accepted`, e o colega, com `pending`. As ações aceitar, arquivar e excluir mudam o estado de quem recebe; responder também aceita. A mensagem do colega reabre a solicitação excluída.
- **Perfil restrito.** Duas permissões do Chat, sem escopo: `chat.restrictedProfile.apply`, que marca o perfil como restrito, e `chat.restrictedProfiles.contact`, que libera conversar com ele. A regra entra na função `can_publish` da SPEC-022, que o envio da SPEC-024 já usa, e nas operações de abrir conversa e de incluir em grupo. A recusa é HTTP 403 com `requiredPermission`.
- **Permissões do colega.** O diretório interno do `users-api`, que já serve só ao Chat, passa a devolver as permissões `chat.*` de cada colaborador, calculadas na hora. As ações que recusam consultam sem cache.
- **Conversas que já existiam.** Ficam só leitura para quem não tem a permissão, até a pessoa restrita autorizar a continuação, aceitar ou escrever. É uma regra calculada, sem aviso de mudança de perfil.
- **Push e "entregue".** O Chat calcula o estado e o efeito de cada mensagem para quem recebe; a SPEC-028 e a SPEC-025 os aplicam.

As decisões de mão única estão no ADR-045, e as técnicas, com as alternativas, na [pesquisa](research.md).

## Contexto técnico

**Linguagem e versão**: Python 3.12 no backend; JavaScript (React Native com Expo 58) no aplicativo.

**Dependências principais**: as do `chat-api` e do `users-api`, sem dependência nova no backend nem no aplicativo.

**Armazenamento**: PostgreSQL, banco `sura_chat` (ADR-001). Uma migração com quatro colunas em `conversation_participants` e um índice parcial, conforme o [modelo de dados](data-model.md). Nenhuma tabela nova. No `users-api`, nenhuma mudança de banco.

**Testes**:

- `chat-api`, em `tests/unit`: transições de `request_status`, `can_publish` e os campos de `viewer` com perfil restrito, `request_effect`, normalização da busca.
- `chat-api`, em `tests/contract`: as seis operações novas e as alteradas, contra o Contrato OpenAPI de Chat.
- `chat-api`, em `tests/integration`: migração sobre conversas existentes, transições do envio na mesma transação da mensagem, envios simultâneos dos dois lados, busca e filtro com o mock de Usuários e de Estrutura, consulta sem cache nas recusas.
- `users-api`: unitários e de contrato de `chatPermissions` e `excludeChatPermission`, inclusive o `admin`, as permissões descontinuadas e a concessão com escopo.
- Aplicativo: Jest e React Native Testing Library, com o mock de cliente.

**Plataforma alvo**: `chat-api` e `users-api` em contêineres gerenciados (ADR-002); aplicativo Android, iOS e web.

**Partes afetadas**:

- `services/chat-api`: permissões, domínio de solicitação e de perfil restrito, operações novas, ajustes em lista, detalhe, abertura, grupo, diretório e envio, cliente do diretório;
- `services/users-api`: `chatPermissions` e `excludeChatPermission` no diretório do Chat;
- `apps/mobile`: cliente, mock e telas;
- no acervo: o Contrato OpenAPI de Chat e o de Usuários, o README dos contratos, o ADR-045 (novo) e o ADR-007 (linha de revisão).

**Metas de desempenho**:

- SC-002 (achar uma solicitação entre 50 em menos de 15 segundos): `listConversationRequests` com p95 abaixo de 500 ms sem busca nem filtro e abaixo de 1 segundo com busca ou filtro, até 500 solicitações na pasta, com as dependências respondendo;
- `getConversationRequestsSummary`: p95 abaixo de 100 ms, só no banco do Chat;
- `listUserDirectory` e `lookupUserDirectory` com `chatPermissions`: no máximo 20% acima da medida atual, com o cálculo das permissões numa consulta por chamada;
- `sendMessage` (SPEC-024): continua com p95 abaixo de 300 ms; o perfil restrito não acrescenta chamada.

**Restrições**:

- o servidor aplica todas as regras, também na chamada direta à API (FR-007, FR-009, princípio VIII);
- quem enviou não é avisado da exclusão nem do arquivamento (FR-004, FR-005); nada vai ao histórico da conversa;
- nada é apagado ao excluir uma solicitação (DEC-007 q1);
- logs JSON com correlação, sem texto de mensagem (princípio V);
- a mudança das permissões vale na requisição seguinte nas recusas (FR-013).

**Escala e escopo**: o acervo não registra o número de colaboradores nem o de solicitações por pessoa. O caminho sem busca pagina no banco; o caminho com busca lê a pasta inteira, com lotes de 100 ([pesquisa, R10](research.md#r10-solicitações-lista-busca-e-filtro)). São seis operações novas e seis alteradas no contrato de Chat, duas alteradas no de Usuários, e os frames CHAT 23.01 a 23.21.

## Verificação da constituição

*Conferida antes da Fase 0 e de novo depois do desenho da Fase 1. Sem violação.*

| Princípio | Situação | Como o plano atende |
| --- | --- | --- |
| I. Spec primeiro | Atende | `spec.md` esclarecido em 2026-11-26, com os frames de 2026-12-01; este plano, os contratos e o ADR-045 entram na branch antes do código. As três decisões técnicas que faltavam foram tomadas pelo Tech Lead em 2026-12-04 ([pesquisa](research.md)) |
| II. Contrato primeiro | Atende, com ordem registrada | Contratos de Chat e de Usuários alterados nesta branch, só com acréscimos, seguindo o ADR-010, o ADR-011, o ADR-012 e o ADR-019. O 403 em `sendMessage` entra no contrato na primeira tarefa, quando a operação chegar com a SPEC-024 ([contracts/README.md](contracts/README.md)). Mock de cliente pelo ADR-021 |
| III. Dados por serviço | Atende | Tudo no banco `sura_chat`. As permissões dos colegas são lidas por API no `users-api`, sem cópia; a origem e o cache estão no [modelo de dados](data-model.md). O `sura-common` não muda |
| IV. Segurança e LGPD | Atende | ADR-045 para as permissões, a regra do perfil restrito e a exceção ao ADR-007, que se limita às permissões `chat.*` de terceiros, numa rota interna fora do gateway (ADR-031). Recusas com 403 e `requiredPermission` (ADR-019) e *fail closed* sem o Serviço de Usuários. O diretório continua sem contato pessoal |
| V. Auditoria e logs | Atende | As recusas 403 entram na auditoria do acesso negado da SPEC-022; as ações de Solicitações geram eventos de log com correlação, sem texto. Nada entra no histórico da conversa, porque quem enviou não é avisado ([pesquisa, R12](research.md#r12-histórico-auditoria-e-logs)) |
| VI. Testes em camadas | Atende | Unitários, de contrato e de integração em cada serviço. Cada cenário de aceite ganha teste no `tasks.md`; os cenários 5.1 a 5.5 são testados pela regra aqui e de ponta a ponta pela SPEC-028 e pela SPEC-025 ([pesquisa, R11](research.md#r11-push-e-entregue-enquanto-está-em-solicitações)) |
| VII. Telas e estados | Atende | A spec liga cada estado ao frame CHAT 23.01 a 23.21 e cita os componentes pelo nome |
| VIII. Clientes sem regra | Atende | O aplicativo decide só o que mostrar, por `viewer.requestStatus`, `viewer.publishRestriction`, `viewer.canAuthorizeContinuation` e `contactRestricted`; as regras ficam no `chat-api` |
| IX. Simplicidade | Atende | Sem serviço, tabela, dependência ou infraestrutura nova. O estado fica na participação que já existe, e a regra das conversas antigas é calculada, sem aviso entre serviços |

## Contratos e decisões do acervo

- **Contratos**: acréscimos no [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml) (versão 0.2.0) e no [Contrato OpenAPI de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml), e o [README dos contratos](../../docs/04-contratos/openapi/README.md). O resumo está em [contracts/README.md](contracts/README.md).
- **ADRs desta branch**:
  - [ADR-045 — Perfil restrito e Solicitações no Chat](../../docs/02-arquitetura/adrs/ADR-045-perfil-restrito-e-solicitacoes-no-chat.md), novo: DEC-015 q1 a q7, as duas permissões, o `admin` restrito e a leitura das permissões `chat.*` de terceiros. É o próximo número livre: o ADR-043 está reservado pela SPEC-024, e o ADR-044 já está na `dev`;
  - [ADR-007 — Modelo de autorização](../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md): linha de revisão e a exceção do ADR-045 na resolução em tempo de requisição.
- **ADRs seguidos**: ADR-001, ADR-002, ADR-005, ADR-007, ADR-008, ADR-010, ADR-011, ADR-012, ADR-019 (com a revisão de 2026-12-01 da SPEC-022), ADR-021, ADR-029, ADR-030, ADR-031, ADR-042 e ADR-043, este ainda em PR (#161).
- **Dependências de outras specs**:
  - [SPEC-022 — Conversas](../022-conversas/spec.md): o `chat-api`, a participação, `can_publish`, o diretório e o cache de perfis. Esta branch está empilhada nela;
  - [SPEC-024 — Mensagens em tempo real](../024-mensagens-em-tempo-real/spec.md): `sendMessage`, `messages`, `seq` e `last_message_at`. **O `/speckit-implement` só começa depois do merge da SPEC-022 e com o envio da SPEC-024 nesta branch** — pelo merge da SPEC-024 ou com esta branch empilhada nela ([pesquisa, R13](research.md#r13-dependências-e-ordem-do-trabalho)). A SPEC-023 liga a regra dela ao envio, como prevê a pesquisa da SPEC-024, R11;
  - [SPEC-025 — Status de entrega e leitura](../025-status-de-entrega-e-leitura/spec.md) e [SPEC-028 — Notificações](../028-notificacoes/spec.md): aplicam o "entregue" e o push único a partir do `request_status` e do `request_effect` desta spec. Quem planejar essas specs usa o [modelo de dados](data-model.md#efeito-do-envio-para-o-push-request_effect);
  - [SPEC-004 — Token de serviço](../004-token-de-servico/spec.md): nada muda; as chamadas ao diretório já seguem o que a SPEC-022 definiu.

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/023-solicitacoes-e-perfil-restrito/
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
├── alembic/versions/                       # chat003: colunas de solicitação e de continuação,
│                                           # índice parcial e accepted nas conversas existentes
├── src/chat_api/
│   ├── domain/
│   │   ├── permissions.py                  # + RESTRICTED_PROFILE_APPLY e RESTRICTED_PROFILES_CONTACT
│   │   ├── conversation_request.py         # novo: estados, transições, request_effect (R4, R5, R11)
│   │   ├── restricted_profile.py           # novo: restrito_para, canAuthorizeContinuation (R7, R8)
│   │   ├── conversation.py                 # can_publish e ViewerContext com o perfil restrito
│   │   └── search_text.py                  # novo: normalização sem acento e sem maiúsculas (R10)
│   ├── application/
│   │   ├── conversation_request_service.py # novo: aceitar, arquivar, excluir, autorizar continuação
│   │   ├── conversation_request_queries.py # novo: lista com busca e filtro, resumo
│   │   ├── conversation_queries.py         # lista sem solicitações; viewer com os campos novos
│   │   ├── direct_conversation_service.py  # estado inicial e 403 do perfil restrito
│   │   ├── group_and_channel_service.py    # 403 ao incluir pessoa restrita em grupo
│   │   ├── directory_queries.py            # contactRestricted e excludeRestricted
│   │   ├── message_service.py              # (SPEC-024) 403, transições, autorização e request_effect
│   │   └── profile_resolver.py             # chatPermissions no perfil em cache; consulta sem cache
│   ├── api/
│   │   ├── routes/conversation_requests.py # novo
│   │   ├── routes/conversations.py         # + continuation
│   │   └── schemas/                        # ConversationRequest, viewer e ChatProfile
│   ├── infrastructure/
│   │   ├── postgres_conversation_repository.py  # estado, pastas, contagem, travas
│   │   └── clients/users_api_directory.py  # chatPermissions e excludeChatPermission
│   └── jobs/register_permission_catalog.py # catálogo com as duas permissões novas
└── tests/
    ├── unit/
    ├── contract/
    └── integration/

services/users-api/src/users_api/
├── domain/user.py                          # UserDirectoryEntry com chat_permissions
├── application/chat_directory_queries.py   # chatPermissions e excludeChatPermission
├── infrastructure/postgres_chat_directory.py  # perfis dos usuários e permissões chat.* numa consulta
└── api/                                    # parâmetro novo e campo novo na resposta

apps/mobile/src/
├── app/chat/                               # rotas de Solicitações, Arquivadas e solicitação aberta
├── features/chat/                          # telas e modelos dos frames CHAT 23.01 a 23.21
└── services/chat/                          # cliente e mock: seis operações novas e campos novos
```

**Decisão de estrutura**: as regras de solicitação e de perfil restrito ficam no domínio, sem banco nem HTTP, para serem testadas de forma unitária e aplicadas pela lista, pelo detalhe, pelas ações e pelo envio. As ações ficam num caso de uso próprio, separado das consultas, como na SPEC-022. No `users-api`, o cálculo de `chatPermissions` reaproveita a regra de `getUserAuthorization` (o `admin` recebe todas), sem reorganizar o que existe.

### Ordem de implementação sugerida

1. Depois do merge da SPEC-022 e com o envio da SPEC-024 nesta branch: a descrição de `sendMessage` no contrato ([contracts/README.md](contracts/README.md)) e o mock de cliente, para o aplicativo andar em paralelo.
2. `users-api`: `chatPermissions` e `excludeChatPermission`.
3. `chat-api`: permissões no catálogo, migração e domínio (`conversation_request`, `restricted_profile`, `can_publish`).
4. Abertura da conversa, envio e lista sem solicitações (histórias 1 e 2).
5. Operações de Solicitações, busca e filtro (histórias 1 e 3).
6. Grupos, diretório e autorização de continuação (história 4); efeito do envio para o push (história 5).
7. Aplicativo: telas pelos frames da tabela de estados da spec.

## Pendências

- **Canal manual e perfil restrito (escopo, PO):** a DEC-015 q4 e o FR-009 falam só de grupo, e este plano segue a spec. Quem tem `chat.channels.create` pode pôr uma pessoa restrita num canal manual sem `chat.restrictedProfiles.contact`. Proposta para a aba Decisões do Suricato: "Aplicar ao canal manual a regra da DEC-015 q4", com a resposta recomendada **sim**, porque é a mesma brecha que a q4 fecha nos grupos, e a mudança no servidor é a mesma checagem de `addConversationParticipants`. Nada nesta spec depende dessa resposta.

## Acompanhamento de complexidade

Sem violação a justificar.
