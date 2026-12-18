# Guia de validação: Notificações e silenciar conversa

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-18

## Pré-requisitos

- Ambiente local do ADR-022, com as migrações aplicadas e `SURA_ENV=local`.
- Três colaboradores ativos (A, B e C) num grupo.
- Para o bloco B, o `notifications-api` de pé, com o emissor simulado.

## Verificações automatizadas

```bash
python -m ruff check services/chat-api/src services/chat-api/tests
python -m pytest services/chat-api
python -m pytest services/notifications-api   # bloco B
npm --prefix apps/mobile test
npm --prefix apps/mobile run lint
```

## Cenários manuais

1. **Contador (bloco A):** A envia três mensagens; B vê 3 na conversa e no total, e zera ao ler.
2. **Silêncio (bloco A):** B silencia por 8 horas; o contador da conversa sobe e o total não; "Ativar avisos" volta.
3. **Solicitação (bloco A):** uma solicitação nova não soma no total.
4. **Avisos (bloco B):** com um aparelho de B registrado, o log do emissor simulado mostra o push com o nome do remetente e sem o texto; silenciado, nada sai; inativado, nada sai.
5. **Aplicativo (bloco B, *development build*):** toque abre a conversa; com o app em outra tela, aparece o aviso do CHAT 28.02. O push real depende das contas do FCM e do APNs (`PENDENTE`).
