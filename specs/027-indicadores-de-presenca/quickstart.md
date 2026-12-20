# Guia de validação: Indicadores de presença

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-10

Roteiro para conferir a entrega de ponta a ponta no ambiente local (ADR-022). O formato dos eventos está no [Contrato WebSocket do Chat](../../docs/04-contratos/websocket/chat.asyncapi.yaml); a tabela, no [modelo de dados](data-model.md).

## Pré-requisitos

- SPEC-024 nesta branch (empilhada) e, para o perfil restrito, a SPEC-023 com merge na `dev` e a `dev` nesta branch.
- Ambiente local no ar com o `chat-api`, o gateway local e o Serviço de Usuários: `docker compose -f infra/compose/docker-compose.yml up -d` (o `README.md` da raiz traz os comandos completos).
- Colaboradores ativos: A e B sem permissão especial; R com `chat.restrictedProfile.apply`; L com `chat.restrictedProfiles.contact`; I, que será inativado. Um grupo com A, B, L e mais dois colegas. Um canal manual.
- O aplicativo em dois aparelhos ou emuladores e, para os tempos, um cliente WebSocket de linha de comando (por exemplo, `npx wscat`).

## Verificações automatizadas

```bash
python -m ruff check services/chat-api/src services/chat-api/tests
python -m pytest services/chat-api
npm --prefix apps/mobile run lint
npm --prefix apps/mobile run test
```

Os testes de integração do `chat-api` sobem duas instâncias sobre o mesmo banco (suporte da SPEC-024 em `services/chat-api/tests/support/chat_realtime.py`) e usam tempos curtos nas variáveis `CHAT_PRESENCE_*`.

## Roteiro manual

| # | Passo | Resultado esperado | Cenário |
| --- | --- | --- | --- |
| 1 | B abre o aplicativo; A abre a conversa com B | B aparece "Online" no cabeçalho | 1.1 (CHAT 27.01) |
| 2 | B fecha o aplicativo | Em até 20 s, B passa a "Ausente" na tela de A, sem atualizar | 1.3 (CHAT 27.02) |
| 3 | B abre e manda o aplicativo para o segundo plano | B passa a "Ausente" em até 20 s; volta a "Online" ao voltar ao primeiro plano | 1.3 |
| 4 | B tira a rede do aparelho sem fechar o aplicativo | B passa a "Ausente" em até 60 s | 1.2, SC-001 |
| 5 | B liga o modo avião por 3 s e volta | A não vê B piscar para "Ausente" | FR-006 |
| 6 | Esperar a troca de conexão de B (até 15 min, com interação) | B não pisca | FR-006 |
| 7 | B em dois aparelhos; fechar um | B continua "Online" | caso de borda |
| 8 | A busca "R" na busca de colegas | R sem indicador e o aviso do frame; L, na mesma busca, vê R com presença | FR-005a (CHAT 27.03); a parte de L só depois do merge do #209 (ADR-062) e do merge da SPEC-023 (T041 e T042) |
| 9 | A abre o detalhe do grupo | Presença de cada participante, inclusive "Você" | 2.1 (CHAT 27.04) |
| 10 | A abre o detalhe do canal | Nenhum indicador e o texto do frame | 2.2 (CHAT 27.05) |
| 11 | Inativar I; A abre a conversa antiga com I | Só "(inativo)", sem indicador | 1.5 (CHAT 27.06) |
| 12 | A fica sem internet com a conversa aberta | Nenhum indicador e o aviso; volta com a internet | CHAT 27.07 |
| 13 | Procurar "visto por último" em todas as telas, nas respostas REST e no banco (`\d chat_presence_connections`) e nos logs do `chat-api` | Nada expõe a última vez online | 1.4, SC-002 |
| 14 | Duas instâncias do `chat-api` atrás do gateway local; A conectado numa e B na outra | Passos 1 e 2 funcionam; derrubar a instância de B leva B a "Ausente" em até 35 s | SC-001 |

Os tempos medidos nos passos 2, 4 e 14 vão na descrição do PR (SC-001).
