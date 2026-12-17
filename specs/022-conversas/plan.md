# Plano de implementação: Conversas — 1 pra 1, grupos e canais

**Branch da spec**: `feat/SPEC-022-conversas` | **Data**: 2026-12-01 | **Spec**: [spec.md](spec.md)

**Entrada**: especificação da funcionalidade em `specs/022-conversas/spec.md`

**Observação**: este arquivo é do Tech Lead (ADR-039, item 4): as decisões técnicas da funcionalidade ficam aqui. Uma dúvida do dev durante a implementação indica que o plano precisa de ajuste.

## Resumo

Nasce o Serviço de Chat (`services/chat-api`), com banco próprio. Nesta spec ele guarda as conversas (1 pra 1, grupos, canal geral, canais das propriedades e canais manuais) e os períodos de participação de cada colaborador, e expõe o primeiro contrato REST do Chat. Mensagens e WebSocket ficam para a SPEC-024.

A participação nos canais automáticos acompanha a lotação e a situação do Serviço de Usuários por três caminhos:

- o aviso interno `syncChatMember`, que o `users-api` chama depois do autocadastro, da transferência e da inativação;
- a correção no acesso do colaborador;
- uma rotina de reconciliação.

O Chat não guarda nome, foto, cargo nem propriedade: resolve-os na consulta, por operações internas novas de Usuários, Estrutura Organizacional e Arquivos. As decisões de mão única estão no ADR-042, e as técnicas, com as alternativas, na [pesquisa](research.md).

## Contexto técnico

**Linguagem e versão**: Python 3.12 no backend; JavaScript (React Native com Expo 58) no aplicativo.

**Dependências principais**: as do `org-api`: FastAPI, SQLAlchemy 2, Alembic, psycopg 3, httpx, uvicorn e `sura-common`. Nenhuma dependência nova no backend nem no aplicativo.

**Armazenamento**: PostgreSQL, banco lógico `sura_chat`, com usuário e migrações próprios (ADR-001). As tabelas estão no [modelo de dados](data-model.md). Sem Redis nesta spec: o cache de perfis e de URLs de foto é em memória, por processo (pesquisa, R4).

**Testes**: pytest em `services/chat-api/tests/unit`, `tests/contract` e `tests/integration`, com o banco do Compose, como no `org-api`. No `users-api`, testes unitários e de contrato do aviso ao Chat e das operações de diretório. No `org-api`, testes de contrato das consultas novas. No aplicativo, Jest e React Native Testing Library, como em `features/users`.

**Plataforma alvo**: `chat-api` e a rotina `chat-member-reconciliation` em contêineres gerenciados (ADR-002), no mesmo modelo do `files-api` e do `files-quarantine`; aplicativo Android, iOS e web.

**Partes afetadas**:

- `services/chat-api`, novo;
- `services/users-api`: diretório interno e aviso ao Chat;
- `services/org-api`: consultas internas;
- `infra/compose`: banco, serviços, mock do Chat, gateway e Toxiproxy;
- `apps/mobile`: cliente, mock e telas;
- `.env.example`;
- no acervo: o contrato novo do Chat, os contratos de Usuários, Estrutura Organizacional e Arquivos, o README dos contratos, o `redocly.yaml`, o ADR-042 e o ADR-019.

O contrato de Arquivos ganha o `chat` em `x-sura-consumidor` de `issueFileReadUrl`. No código do `files-api`, a única mudança é incluir o `chat` em `INTERNAL_OPERATION_CONSUMERS` dessa operação, junto com o token de serviço (T086): sem ela, fora de `local` e `test`, a foto dos colegas no Chat recebe 403.

**Metas de desempenho**: a spec pede menos de 30 segundos para abrir uma conversa (SC-001) e a participação atualizada antes do próximo acesso (SC-002). Metas técnicas, com as dependências respondendo:

- `listConversations`: p95 abaixo de 500 ms;
- `syncChatMember`: p95 abaixo de 300 ms;
- correção no acesso: no máximo uma consulta a `lookupUserDirectory`, com cache de 60 segundos.

**Restrições**:

- nenhuma tela nem resposta do Chat traz telefone, e-mail, CPF ou endereço (FR-003, SC-003);
- o servidor aplica todas as regras, também na chamada direta à API (FR-012);
- logs JSON com correlação, sem dado sensível (princípio V);
- uma falha do Chat não impede transferência nem inativação no Serviço de Usuários (pesquisa, R3).

**Escala e escopo**: o acervo não registra o número de colaboradores da Rede Andrade, e o desenho não depende dele:

- o canal geral tem uma linha de participação por colaborador ativo;
- as listas são paginadas, por cursor nas conversas e no histórico e por página no diretório e nos participantes;
- cada consulta a outro serviço vai de 1 a 100 identificadores.

São cinco telas do aplicativo (tabela de estados da spec), 13 operações no contrato do Chat e 4 operações internas em outros contratos.

## Verificação da constituição

*Conferida antes da Fase 0 e de novo depois do desenho da Fase 1. Sem violação.*

| Princípio | Situação | Como o plano atende |
| --- | --- | --- |
| I. Spec primeiro | Atende | `spec.md` esclarecido; este plano, os contratos e os ADRs entram na mesma branch antes do código. Os três pontos que a spec não cobria foram decididos em 2026-12-01 e levados ao `spec.md` ([pesquisa, R15](research.md#r15-pontos-que-a-spec-não-cobria-decididos-em-2026-12-01)) |
| II. Contrato primeiro | Atende | Contrato do Chat criado e contratos de Usuários, Estrutura Organizacional e Arquivos alterados nesta branch, só com acréscimos. Segue ADR-010, ADR-011, ADR-012 e ADR-019 (revisto nesta branch). Mocks de dependência e de cliente pelo ADR-021 |
| III. Dados por serviço | Atende | Banco próprio `sura_chat`. Nada é lido no banco de outro serviço: Usuários, Estrutura e Arquivos são consultados por API. A única cópia, situação e lotação em `chat_members`, tem a origem e a atualização no [modelo de dados](data-model.md). O `sura-common` não recebe regra do Chat. O serviço está previsto no HLD, seção 5.3 |
| IV. Segurança e LGPD | Atende | Decisões de permissão e de acesso a dados no ADR-042 (DEC-003, DEC-007 q2, DEC-017 q2 e q3). Autenticação por JWT (ADR-005), permissões pela Auth API em *fail closed* (ADR-007), token de serviço nas rotas internas (ADR-031), rotas internas fora do gateway. O perfil exibido nunca traz contato. O não participante recebe 404, sem revelar a conversa |
| V. Auditoria e logs | Atende | Histórico funcional em `conversation_history`, na mesma transação (ADR-029); evento de "Alterações de cadastro" para grupos, canais e participação manual (ADR-008); logs JSON com correlação, inclusive `chat_member_sync_failed` no `users-api` |
| VI. Testes em camadas | Atende | Unitários (regras de participação, sucessão do dono, permissões), de contrato (cada operação contra o contrato) e de integração (banco, índices únicos, concorrência na conversa 1 pra 1 e clientes HTTP contra os mocks). Cada cenário de aceite ganha teste no `tasks.md` |
| VII. Telas e estados | Atende | A spec registra os estados de cada tela e liga cada um ao seu frame do Figma (CHAT 22.01 a 22.29) |
| VIII. Clientes sem regra | Atende | O aplicativo decide só o que mostrar, por `viewer` e `readOnly`; as regras ficam no `chat-api` |
| IX. Simplicidade | Atende, com justificativa | Um serviço previsto no HLD, sem dependência nova, sem Redis e sem mensageria. A rotina de reconciliação é infraestrutura nova e está justificada em [Acompanhamento de complexidade](#acompanhamento-de-complexidade); ela repete o modelo do `files-quarantine`. A unificação dos clientes HTTP dos serviços no `sura-common` fica fora, por ser reorganização estrutural |

## Contratos e decisões do acervo

- **Contratos**: o novo [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml) e acréscimos nos contratos de [Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml), [Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) e [Arquivos](../../docs/04-contratos/openapi/arquivos.openapi.yaml). O resumo está em [contracts/README.md](contracts/README.md).
- **ADRs desta branch**:
  - [ADR-042 — Canais automáticos e participação nas conversas do Chat](../../docs/02-arquitetura/adrs/ADR-042-canais-automaticos-e-participacao-no-chat.md), novo: DEC-003, DEC-007 q2 e DEC-017 q2 e q3;
  - [ADR-019 — Respostas e erros de autorização](../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md), revisão de 2026-12-01: classe Chat e o 404 para o não participante.
- **ADRs seguidos**: ADR-001, ADR-002, ADR-005, ADR-007, ADR-008, ADR-010, ADR-011, ADR-012, ADR-015, ADR-016, ADR-021, ADR-022, ADR-026, ADR-029, ADR-030 e ADR-031.
- **Dependências de outras specs**:
  - [SPEC-004 — Token de serviço](../004-token-de-servico/spec.md): emissão do token de serviço. Até o merge dela, as rotas internas seguem a regra atual de `local` e `test`. A branch que entrar depois acrescenta `chat` ao `ServiceIdentifier` e ao cadastro da Auth API, inclui o `chat` em `INTERNAL_OPERATION_CONSUMERS` de `issueFileReadUrl` no `files-api` e corrige o `x-sura-pendencia` de `listUserDirectory`, `lookupUserDirectory`, `lookupPropertiesByIds` e `lookupJobTitlesByIds`, que ainda diz que a credencial do serviço chamador não é exigida (T086).
  - **Reativação de usuário** (ADR-034), ainda sem operação no `users-api`: quando for implementada, ela também chama `syncChatMember`.
  - **SPEC-024**: escreve só o contrato WebSocket e as mensagens, sobre o contrato REST desta spec. A premissa da SPEC-024, que pôs os dois contratos nela, precisa de ajuste no `spec.md` dela. No envio, a SPEC-024 confere no servidor se o colega da conversa 1 pra 1 continua ativo, sem usar o cache de perfis desta spec, que pode estar até 60 segundos atrasado ([pesquisa, R4](research.md#r4-nome-foto-cargo-e-propriedade-resolvidos-na-consulta)).

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/022-conversas/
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
services/chat-api/                          # novo
├── pyproject.toml                          # dependências do org-api
├── alembic.ini
├── alembic/versions/                       # 0001: tabelas, índices, canal geral e grants só de inclusão no histórico
├── src/chat_api/
│   ├── main.py
│   ├── settings.py                         # URLs de Usuários, Estrutura, Arquivos e Auth API; intervalo da reconciliação
│   ├── domain/
│   │   ├── conversation.py                 # tipos, canal geral, da propriedade e manual; regras de quem publica e gerencia
│   │   ├── participation.py                # períodos, entrada e saída, sucessão do dono
│   │   ├── member.py                       # estado do colaborador e decisão dos canais automáticos
│   │   ├── history.py                      # ações e motivos do histórico
│   │   └── permissions.py                  # chat.generalChannel.publish, chat.channels.create, chat.channels.manage
│   ├── application/
│   │   ├── conversation_queries.py         # lista, detalhe, participantes, histórico
│   │   ├── direct_conversation_service.py
│   │   ├── group_and_channel_service.py    # criação, adição, remoção, publicação, saída
│   │   ├── member_sync_service.py          # syncChatMember, correção no acesso, inativação e sucessão
│   │   ├── member_reconciliation.py        # comparação com listUserDirectory
│   │   ├── profile_resolver.py             # ChatProfile com cache em memória
│   │   └── ports/                          # repositórios e clientes
│   ├── api/
│   │   ├── routes/                         # conversas, participantes, diretório, interno
│   │   ├── schemas/                        # entradas e saídas em camelCase
│   │   ├── dependencies.py
│   │   ├── internal_auth.py                # require_internal_consumer, como no files-api
│   │   └── errors.py                       # códigos CONVERSATION_*
│   ├── infrastructure/
│   │   ├── database/                       # modelos SQLAlchemy e sessão
│   │   ├── postgres_*_repository.py
│   │   └── clients/                        # users_api_directory, org_api_structure_lookup, files_api_read_url,
│   │                                       # auth_api_permission_resolver, circuit_breaker (padrão do org-api)
│   └── jobs/
│       ├── register_permission_catalog.py  # registerPermissionCatalog com o prefixo chat
│       └── reconcile_members.py            # rotina chat-member-reconciliation
└── tests/
    ├── unit/
    ├── contract/                           # cada operação contra docs/04-contratos/openapi/chat.openapi.yaml
    └── integration/                        # banco, índices únicos, concorrência, clientes contra os mocks

services/users-api/src/users_api/
├── api/routes.py                           # listUserDirectory e lookupUserDirectory (Interno, consumidor chat)
├── api/internal_auth.py                    # consumidor chat nas duas operações
├── application/chat_directory_queries.py   # novo; não confundir com a porta UserDirectory, que já existe
├── infrastructure/postgres_chat_directory.py  # novo
├── application/ports/chat_member_sync.py   # novo
├── infrastructure/clients/chat_api_member_sync.py   # novo: aviso com retentativa e circuit breaker
└── application/{self_registration,user_transfer,user_inactivation}_service.py   # chamam o aviso depois do commit

services/org-api/src/org_api/
├── api/routes/                             # lookupPropertiesByIds e lookupJobTitlesByIds (Interno, consumidor chat)
├── api/internal_auth.py                    # novo: require_internal_consumer, como no files-api (ADR-031)
└── application/structure_lookup_queries.py # novo

infra/compose/
├── docker-compose.yml                      # chat-api-init, chat-api, chat-api-catalogo, chat-member-reconciliation,
│                                           # mock-chat (Prism) e porta 8670 no Toxiproxy
├── postgres/init/01-bancos-por-servico.sh  # banco e usuário sura_chat
├── gateway/nginx.conf                      # /api/v1/chat/ públicas; sem /chat/members, /users/directory,
│                                           # /properties/lookup e /job-titles/lookup
└── mocks/toxiproxy.json                    # proxy do mock do Chat

apps/mobile/src/
├── app/chat/                               # rotas: lista, conversa, nova conversa, criar grupo ou canal, detalhe
├── features/chat/                          # modelos de apresentação e componentes das telas
└── services/chat/                          # cliente HTTP do contrato e mock de cliente (services/mocks)
```

**Decisão de estrutura**: o `chat-api` segue as camadas do padrão dos serviços Python e copia do `org-api` os clientes HTTP, o circuit breaker e a resolução de permissões, e do `files-api` a proteção das rotas internas e a rotina em laço. As regras de participação ficam no domínio, sem banco nem HTTP, para serem testadas de forma unitária. No `users-api` e no `org-api`, as mudanças são acréscimos, sem reorganizar o que existe.

### Ordem de implementação sugerida

1. Contratos e mocks no Compose, para o backend e o aplicativo trabalharem em paralelo.
2. `chat-api`: banco, domínio e `syncChatMember`, com a reconciliação. Juntos, entregam os canais automáticos, a história 2.
3. Operações internas no `users-api` e no `org-api`, e o aviso do `users-api` ao Chat.
4. Lista, detalhe, diretório e conversa 1 pra 1 (história 1).
5. Grupos (história 3) e canais manuais (história 4), com o histórico.
6. Aplicativo: cliente e mock primeiro; depois as telas, pelos frames da tabela de estados da spec.

## Acompanhamento de complexidade

| Violação | Por que é necessária | Alternativa mais simples descartada porque |
|----------|----------------------|--------------------------------------------|
| Rotina nova `chat-member-reconciliation`: um processo a mais em contêiner, além do `chat-api` | O aviso `syncChatMember` é melhor esforço depois do commit no `users-api` (pesquisa, R3). Sem a rotina, um aviso perdido deixa o colaborador no canal da propriedade antiga até ele mesmo acessar o Chat, e os demais participantes o veem lá. A rotina também faz a carga inicial dos colaboradores já cadastrados quando o Chat entra no ar | Só a correção no acesso: não corrige o que os outros participantes veem. Tabela de saída (*outbox*) no `users-api`: exige um processo novo no `users-api` para o mesmo resultado. Fila gerenciada: mensageria exige ADR próprio (HLD, seção 5.4) |
