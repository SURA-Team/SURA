# chat-api — Serviço de Chat

Serviço de Chat do SURA, criado pela [SPEC-022 — Conversas: 1 pra 1, grupos e canais](../../specs/022-conversas/spec.md). Guarda as conversas e os períodos de participação de cada colaborador e expõe o [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml). As decisões técnicas estão no [plano da SPEC-022](../../specs/022-conversas/plan.md) e na [pesquisa](../../specs/022-conversas/research.md); as de mão única, no [ADR-042 — Canais automáticos e participação nas conversas do Chat](../../docs/02-arquitetura/adrs/ADR-042-canais-automaticos-e-participacao-no-chat.md).

Este README descreve só como o código funciona e como trabalhar nele.

## Situação

Entregues as histórias 1 a 4 da spec (Fases 1 a 6 do [`tasks.md`](../../specs/022-conversas/tasks.md)): canais automáticos, conversa 1 pra 1, grupos e canais manuais, com as 13 operações do [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml), inclusive a interna `syncChatMember`. As mensagens e o WebSocket são da SPEC-024.

O perfil dos colegas (nome, foto, cargo, propriedade e situação) vem do cache em memória de até 60 segundos (pesquisa R4). A correção da participação usa o momento em que o cadastro foi lido no `users-api` como `effectiveAt`, para que um cadastro guardado no cache nunca desfaça um aviso `syncChatMember` mais novo.

A participação nos canais automáticos acompanha a lotação por três caminhos: o aviso `syncChatMember` do `users-api`, a correção no acesso (antes de `listConversations`) e a rotina `chat-member-reconciliation`:

```bash
python -m chat_api.jobs.reconcile_members
```

## Camadas

```text
src/chat_api/
|-- api/             dependências (autenticação, correlação), erros, validação estrita e rotas internas
|-- application/     casos de uso, portas e o ProfileResolver (perfil exibido, com cache em memória)
|-- domain/          conversa, participação, membro, histórico e permissões, sem banco nem HTTP
|-- infrastructure/  modelos SQLAlchemy, repositórios PostgreSQL, clientes HTTP e auditoria em log
|-- jobs/            registro do catálogo de permissões e rotina de reconciliação
`-- main.py
```

- O banco é o `sura_chat`, com migrações em `alembic/`. A migração inicial cria as quatro tabelas, os índices únicos parciais e a linha do canal geral, e deixa `conversation_history` só com inclusão e leitura (REVOKE e gatilho).
- O Chat não guarda nome, foto, cargo nem propriedade dos colaboradores: o `ProfileResolver` os busca em Usuários, Estrutura Organizacional e Arquivos, com cache em memória de 60 segundos (perfis e nomes) e de 10 minutos (URL da foto).
- Os clientes HTTP (`infrastructure/clients/`) têm timeout, retentativa só de leitura, circuit breaker por serviço e propagam `X-Correlation-ID`.
- O access token é validado pela Auth API, em `getCurrentUserPermissions`, como no `org-api`. A rota interna `syncChatMember` aceita só o token de serviço do `usuarios`, dispensado em `local` e `test`.
- Com `SERVICE_CLIENT_SECRET`, o Chat envia o próprio token de serviço (ADR-031, T086) às rotas internas de Usuários, Estrutura Organizacional e Arquivos e ao registro do catálogo, um token por destino, pedido à Auth API e guardado em cache pelo `ServiceTokenProvider` do `sura-common`. No `issueFileReadUrl`, o access token de quem consulta vai então em `X-Forwarded-Authorization`. Sem o segredo, as chamadas saem sem o token, o que só `local` e `test` aceitam.

## Como rodar

Com o Compose da raiz, o serviço sobe com o banco, as migrações (`chat-api-init`), o registro do catálogo (`chat-api-catalogo`) e a rotina `chat-member-reconciliation`; o acesso é pelo gateway, em `/api/v1/chat/`. Veja o [README da raiz](../../README.md).

Fora do Docker, copie `.env.example` para `.env`, ajuste as URLs e rode:

```bash
cd services/chat-api
python -m pip install -e "../../packages/python/sura-common[dev]" -e ".[dev]"
alembic upgrade head
uvicorn chat_api.main:app --port 8040
```

O registro do catálogo de permissões (`chat.generalChannel.publish`, `chat.channels.create` e `chat.channels.manage`) roda com:

```bash
python -m chat_api.jobs.register_permission_catalog
```

## Testes

```bash
python -m ruff check services/chat-api/src services/chat-api/tests services/chat-api/alembic
python -m pytest services/chat-api
```

- `tests/unit`: domínio, `ProfileResolver` e registro do catálogo.
- `tests/contract`: respostas conferidas contra o contrato de Chat.
- `tests/integration`: banco e clientes HTTP. Rodam só com as variáveis abaixo; sem elas, ficam pulados.

| Variável | Para |
| --- | --- |
| `CHAT_TEST_POSTGRES_URL` | PostgreSQL vazio e descartável, de preferência com o usuário da aplicação, dono do banco e sem ser superusuário (ex.: `postgresql+psycopg://sura_chat:SENHA@127.0.0.1:5432/chat_test`). O esquema `public` é recriado a cada sessão. |
| `CHAT_TEST_TOXIPROXY_URL` | API de controle do Toxiproxy (`http://127.0.0.1:8474`), com os mocks de Estrutura, Usuários e Arquivos nas portas 8666, 8667 e 8668, como no Compose (`up -d toxiproxy`). |

O CI roda o lint e todos os testes, inclusive os de integração: sobe um PostgreSQL de serviço, com o usuário `sura_chat`, e os mocks Prism com o Toxiproxy, no mesmo layout de portas do Compose.
