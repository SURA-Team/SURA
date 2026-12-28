# Guia de validação: Notificações do SURA

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Casos de teste**: [contracts/README.md](contracts/README.md)

## Pré-requisitos

- Ambiente local do [ADR-022](../../docs/02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md), com o Docker Compose de `infra/compose/`.
- Em `infra/compose/.env`, a senha nova `NOTIFICACOES_DB_PASSWORD`.
- O banco `sura_notificacoes`. O script de criação só roda com o volume vazio. Quem já tem o volume cria o banco à mão, com os comandos do README da raiz, ou roda `docker compose down -v`, que **apaga os dados locais de todos os serviços**.
- Python 3.12 e Node, como nos demais projetos.
- Para o push real, um aparelho com *development build* e as contas do FCM e do APNs (`PENDENTE`). Sem elas, o emissor simulado mostra o push no log.

## 1. Testes automatizados

```bash
python -m ruff check services/notifications-api/src services/notifications-api/tests
python -m pytest services/notifications-api
NOTIFICATIONS_TEST_POSTGRES_URL=postgresql+psycopg://sura_notificacoes:<senha>@127.0.0.1:5432/notifications_test \
  python -m pytest services/notifications-api/tests/integration
python -m pytest packages/python/sura-common services/auth-api services/users-api services/files-api
npx --yes @redocly/cli@latest lint
npm --prefix apps/mobile test
npm --prefix apps/mobile run lint
cd apps/mobile && npx tsc --noEmit
```

Resultado esperado: tudo verde, e os testes de integração do `notifications-api` não aparecem como pulados.

## 2. Publicação, central e lido (sem outra spec)

Com o ambiente de pé, A e B são dois colaboradores ativos, e C é um inativado. Os pedidos públicos passam pelo gateway (`http://127.0.0.1:8080/api/v1`). A publicação é feita de dentro da rede do Compose, em `http://notifications-api:8060/api/v1`.

1. **Publicar:** envie a `publishNotifications` o exemplo `arquivo` do contrato, com A como destinatário.
   - Esperado: 202 com `accepted`. Repetindo, 202 com `duplicate`.
   - Pelo gateway, a mesma rota: 404.
2. **Central:** `GET /notifications` com o token de A.
   - Esperado: o aviso, com `isRead: false`. Com o token de B, lista vazia.
   - `GET /notifications/unread-summary` de A: `unreadCount: 1`.
3. **Regras comuns:** publique um evento com A, B e C como destinatários e A como autor.
   - Esperado: só B recebe.
4. **Agrupado:** publique três avisos para B com o mesmo `groupKey`, um de cada vez.
   - Esperado no log do emissor simulado (`push_simulated`): a mesma chave de cartão (`cardKey`) e som (`withSound`) só no primeiro.
   - Os textos não vão para o log, porque trazem nomes. O texto com a quantidade a partir do segundo é conferido pelo `tests/unit/test_push_grouping.py`.
   - Sem um aparelho registrado, o despacho não chama o emissor. Para ver o log sem o aplicativo, registre o aparelho de B com `PUT /notifications/push-device`.
5. **Lido:** A chama `POST /notifications/read` com `items` do módulo `files`.
   - Esperado: `unreadCount: 0`, e a segunda chamada responde igual.
6. **Usuários fora do ar:** pare **só** o `users-api` do seu ambiente, publique um aviso e suba o `users-api` de novo.
   - Esperado: 202 na hora; o aviso aparece na central em até 5 minutos, uma vez só.
7. **Guarda:** no banco, mude `occurred_at` de um aviso para 31 dias atrás.
   - Esperado: ele some da lista na hora. `python -m notifications_api.jobs.purge_expired` o apaga.

## 3. Aplicativo, no modo mock e no real

Abra cada frame no Figma antes e compare com a tela.

1. Sino com e sem contador (40.01 e 40.02) nas telas principais, inclusive com mais de 99.
2. Central preenchida, vazia, carregando, sem conexão e com erro (40.03 a 40.07).
3. Item indisponível (40.10): toque num aviso cujo item foi apagado.
4. Permissão negada (40.11): negue nos ajustes do celular, volte ao aplicativo e abra o Chat.
5. Com dois aparelhos da mesma pessoa, leia um aviso num deles e volte ao primeiro plano no outro. Esperado: o contador igual nos dois.

## 4. Depois dos merges

| Depois de | Conferir |
| --- | --- |
| #189 (SPEC-010) | Convide três pessoas para um setor e o inative com outra conta: um push com a quantidade e três avisos com o e-mail, a propriedade e o motivo. As cinco confirmações dizem que quem convidou será avisado |
| #191 (SPEC-001) | Envie cinco arquivos, um deles recusado pela verificação, e saia da tela: um cartão com "4 liberados e 1 recusado" e cinco avisos. Repita sem sair da tela: nenhum push, e os avisos já lidos |
| #197 (SPEC-017) | Recuse a foto depois da conclusão: o push e o aviso abrem o envio de nova foto, e o pop-up USR 17.21 aparece uma vez |

## 5. Medição do SC-002

Com o push real ligado, publique 100 avisos para um aparelho com conexão e anote, para cada um, a diferença entre `occurredAt` e a chegada. Esperado: 95 ou mais em até 10 segundos. Antes das contas do FCM e do APNs, meça até a entrega ao emissor simulado e registre no PR que o trecho do fornecedor não foi medido.
