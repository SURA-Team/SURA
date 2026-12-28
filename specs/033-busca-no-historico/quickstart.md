# Guia de validação: Busca no histórico

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-17

Como conferir, no ambiente local, que a SPEC-033 funciona de ponta a ponta. As regras estão na [pesquisa](research.md) e no [modelo de dados](data-model.md); o contrato, no [Contrato OpenAPI de Chat](../../docs/04-contratos/openapi/chat.openapi.yaml).

## Pré-requisitos

- Ambiente local do ADR-022 de pé (`infra/compose`), com o `chat-api` e as migrações até `20261217_chat033_busca` aplicadas (`alembic upgrade head` em `services/chat-api`) e a rotina `backfill_search_text` executada uma vez.
- Quatro colaboradores ativos no Chat: A, B, C e D. Um grupo "Escala" de A, B e C; uma conversa 1 pra 1 entre A e B; uma conversa 1 pra 1 de D para A ainda em Solicitações (A não aceitou).
- Uma categoria "Escalas" de A, com uma mensagem marcada.

## Verificações automatizadas

```bash
python -m ruff check services/chat-api/src services/chat-api/tests
python -m pytest services/chat-api
npm --prefix apps/mobile run lint
npm --prefix apps/mobile test
npx --yes @redocly/cli@latest lint docs/04-contratos/openapi/chat.openapi.yaml
```

Esperado: tudo verde. Os testes de contrato conferem `searchMessages` e `listSearchPeople` contra o contrato oficial; os de integração cobrem os períodos, as solicitações, a exclusão, a edição e o desempenho (SC-001).

## Cenários de ponta a ponta

| # | Passos | Resultado esperado | Cenário da spec |
| --- | --- | --- | --- |
| 1 | B envia "Chave do Depósito na recepção" no grupo; A busca "deposito" | Um resultado, com o trecho, B como autor, a conversa "Escala" e a data (CHAT 33.03) | História 1, cenários 1 e 3 |
| 2 | A toca no resultado | A conversa abre com a mensagem em destaque (CHAT 33.07), pelo `aroundSeq` | História 1, cenário 2 |
| 3 | A busca "xyzabc" | Estado vazio (CHAT 33.04) | História 1, cenário 4 |
| 4 | Gerar 250 mensagens com a palavra "escala"; A busca "escala" e rola | Páginas de 30, das mais recentes às mais antigas, sem repetir nem pular mensagem | História 1, cenário 5 |
| 5 | C busca "deposito" antes de entrar num grupo em que a mensagem existe (C entrou depois) | Nenhum resultado dessa conversa | História 2, cenário 1 |
| 6 | C sai do grupo; B envia mais uma mensagem com "deposito"; C busca | C encontra só as anteriores à saída | História 2, cenário 2 |
| 7 | B apaga uma mensagem; edita outra trocando a palavra; A busca as duas palavras | A mensagem apagada não aparece; a editada só aparece pela palavra nova | História 2, cenários 3 e 4 |
| 8 | D envia "reunião amanhã" a A (solicitação não aceita); A busca "reuniao" | O resultado aparece marcado como solicitação (CHAT 33.03); tocar abre a solicitação sem aceitá-la | História 2, cenário 5 |
| 9 | A exclui a solicitação de D e busca de novo | Nenhum resultado dela | História 2, cenário 6 |
| 10 | Chamar `GET /chat/search/messages` direto com o `conversationId` de uma conversa de que A nunca participou | Página vazia, sem erro que revele a conversa | História 2, cenário 7 |
| 11 | A filtra por B e pela última semana, com "escala" | Só as mensagens de B no período (CHAT 33.05 e 33.06) | História 3, cenários 1 e 2 |
| 12 | A filtra por "Conversa" (o grupo) e por categoria "Escalas" | Só as mensagens do grupo; só as marcadas com "Escalas" | História 3, cenários 3 e 4 |
| 13 | Combinar filtros sem resultado e tocar em "Limpar filtros" | Estado vazio com a opção (CHAT 33.04); a lista volta ao inicial | História 3, cenário 5 |
| 14 | A abre o filtro "Pessoa" e digita "bru" | Só pessoas das conversas dela, sem quem entrou no grupo depois da saída | História 3, cenário 6 |
| 15 | Digitar uma letra; digitar "es" | Uma letra não busca; duas buscam (CHAT 33.01) | Caso de borda |
| 16 | Desligar a rede e buscar | Aviso de busca indisponível (CHAT 33.09); com o serviço fora do ar, erro com "Tentar novamente" (CHAT 33.08) | Caso de borda |
| 17 | Gerar 100 mil mensagens legíveis para A e buscar uma palavra rara e uma comum | A primeira página chega em até 2 s (anotar o tempo no PR) | SC-001 |

Os cenários 5 a 10 também são testes automatizados de integração (SC-002); o 17 tem teste de integração com medida. Os demais têm teste de contrato ou do aplicativo, e a conferência com o Figma, tela por tela, vai na descrição do PR.
