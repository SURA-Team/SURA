# Guia de validação: Conversas — 1 pra 1, grupos e canais

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-01

Roteiro para conferir a entrega de ponta a ponta. As rotas, os campos e as respostas estão no [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml); as tabelas e as transições, no [modelo de dados](data-model.md).

## Pré-requisitos

- Python 3.12, Docker e o ambiente local do [ADR-022](../../docs/02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md), pelo `README.md` da raiz.
- `infra/compose/.env` com a senha do banco `sura_chat` (`CHAT_DB_PASSWORD`), como as dos demais serviços.
- Node para o aplicativo e para o `@redocly/cli`.

## 1. Contratos

```bash
npx @redocly/cli lint chat
npx @redocly/cli lint usuarios
npx @redocly/cli lint estrutura-organizacional
npx @redocly/cli lint arquivos
```

Resultado esperado: sem erro nos quatro contratos.

## 2. Testes automatizados

```bash
python -m ruff check services/chat-api/src services/chat-api/tests
python -m pytest services/chat-api
python -m pytest services/users-api
python -m pytest services/org-api
python -m pytest packages/python/sura-common
```

No aplicativo, dentro de `apps/mobile/`:

```bash
npm test
npm run lint
npx tsc --noEmit
```

Resultado esperado: tudo verde, inclusive os testes de contrato de cada operação do Chat e das operações internas novas, e os testes de integração dos índices únicos (um canal geral, um canal por propriedade, uma conversa por par, um dono vigente).

## 3. Validação manual no ambiente local

Suba o Compose pelo `README.md` da raiz, com `chat-api`, `users-api`, `org-api`, `files-api` e `auth-api`. Entre pelo gateway (`http://localhost:8080/api/v1`) com três colaboradores ativos: **A** e **B** lotados na propriedade 1 e **C** na propriedade 2. Dê `chat.channels.create` só ao perfil de **A**, em Vínculos → Perfis.

Suba o Compose com `SURA_ENV=local` no `infra/compose/.env`. O [#137](https://github.com/SURA-Team/SURA/pull/137) (SPEC-004) já está na `dev`, e a T086 voltou para esta spec pela [DEC-032](https://suricatotask.lovable.app/decisoes) q1, mas o `chat-api` ainda não envia o token de serviço do [ADR-031](../../docs/02-arquitetura/adrs/ADR-031-autenticacao-entre-servicos-e-rotas-internas.md) às rotas internas `properties/lookup` e `job-titles/lookup` do `org-api` (veja a T086 no [tasks.md](tasks.md)). Com o `SURA_ENV=development` do `.env.example`, o `org-api` responde 401, e o perfil chega sem cargo e sem propriedade, como o contrato prevê quando o serviço dono não responde. O passo "Diretório" só mostra os dois campos com `SURA_ENV=local`, que dispensa o token.

| Passo | Ação | Esperado | Cenário |
| --- | --- | --- | --- |
| Canais automáticos | **A** chama `GET /chat/conversations` | Canal geral e canal da propriedade 1, com `viewer.canPublish` falso no geral | H2-1, H2-6 |
| Diretório | **A** chama `GET /chat/directory?search=<parte do nome de B>` | **B** com nome, foto, cargo e propriedade; nenhum campo de e-mail ou telefone | H1-1, SC-003 |
| 1 pra 1 | **A** chama `POST /chat/direct-conversations` com **B**, duas vezes | 201 e depois 200, com o mesmo `id` | H1-2, H1-3 |
| Consigo mesmo | **A** abre conversa com **A** | 400 `VALIDATION_ERROR` | Casos de borda |
| Transferência | Transfira **B** para a propriedade 2 no `users-api` | Na lista de **B**, o canal da propriedade 2 no lugar do da 1, sem ação manual; no histórico do canal da 1, `participantDeparted` com `transfer` | H2-3 |
| Grupo | **A** cria grupo com **B** e **C** | 201; o grupo aparece para os três; **A** é o dono | H3-1 |
| Não dono | **B** chama `POST .../participants` no grupo | 409 `CONVERSATION_ACTION_NOT_ALLOWED` | H3-4 |
| Saída do dono | **A** chama `POST .../leave` sem `newOwnerId` | 409 `CONVERSATION_OWNER_SUCCESSOR_REQUIRED`; com `newOwnerId` de **B**, 204 e **B** dono | H3-6 |
| Sair do geral | **C** chama `POST .../leave` no canal geral | 409 `CONVERSATION_ACTION_NOT_ALLOWED` | H4-5 |
| Canal sem permissão | **B** chama `POST /chat/channels` | 403 `FORBIDDEN` com `requiredPermission: chat.channels.create` | H4-2 |
| Canal manual | **A** cria canal com **B** e **C**, `publisherIds` só com **B** | `viewer.canPublish` verdadeiro para **B** e falso para **C** | H4-1, H4-3 |
| Não participante | **C** consulta um grupo de que não participa | 404 `CONVERSATION_NOT_FOUND` | FR-012 |
| Inativação | Inative **B** no `users-api` | **B** sai do geral, do canal da propriedade e dos grupos; o grupo em que **B** era dono passa ao participante mais antigo; na conversa 1 pra 1 de **A**, `counterpart.status: inactive` e `readOnly` verdadeiro; nova conversa com **B** recebe 409 `CONVERSATION_USER_UNAVAILABLE` para quem ainda não tem conversa com **B**, como **C**; **A**, que já tem, recebe 200 com a conversa existente só leitura (`createDirectConversation`) | H2-4, H3-7, H1-4 |

## 4. Falha do Chat e reconciliação

1. Pare o `chat-api` e transfira **C** de propriedade: a transferência conclui no `users-api`, e o log dele traz `chat_member_sync_failed` com a correlação.
2. Suba o `chat-api` e faça **C** abrir a lista de conversas: o canal da propriedade já é o novo (correção no acesso, SC-002).
3. Repita o passo 1 com outro colaborador, sem que ele acesse o Chat, e aguarde uma passagem da rotina `chat-member-reconciliation` (`CHAT_RECONCILIATION_INTERVAL_SECONDS`): a participação fica corrigida, com o motivo `transfer` no histórico.
4. Reenvie um `syncChatMember` com `effectiveAt` anterior ao último aplicado: 204, sem mudança.

## 5. Gateway

`GET http://localhost:8080/api/v1/chat/members/<id>`, `/api/v1/users/directory`, `/api/v1/properties/lookup` e `/api/v1/job-titles/lookup` não são atendidos pelo gateway (ADR-031).
