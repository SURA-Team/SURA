# Modelo de dados: Limite de requisições entre gateway e Auth API

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Pesquisa**: [research.md](research.md)

Esta funcionalidade não cria tabela nem migração. O estado novo vive só no Redis da Auth API (ADR-009), com expiração, e não é fonte de verdade. A auditoria segue o ADR-008.

`fp` é a impressão digital SHA-256, em hexadecimal, do e-mail normalizado (`strip().lower()`), a mesma de `_safe_email_fingerprint`. Nenhuma chave leva e-mail, senha ou token em claro (FR-007).

## Chaves no Redis

| Entidade da spec | Chave | Valor | Expiração | Quem grava e quem apaga |
| --- | --- | --- | --- | --- |
| Contador de limite (tentativas inválidas) | `auth-api:login-failures:{fp}` | inteiro, de 1 a 5; a reserva com a contagem já em 5 é recusada sem somar | 900 s, renovada a cada tentativa reservada | Soma na reserva (R2); tira 1 na devolução; apagada no login bem-sucedido, no bloqueio e na redefinição concluída |
| Bloqueio por identidade | `auth-api:login-lock:{fp}` | instante do fim do bloqueio (epoch em ms) | 300 s | Gravada na quinta falha consecutiva; apagada pela redefinição concluída (FR-015) ou pela expiração |
| Marca de desbloqueio a auditar | `auth-api:login-lock-audit:{fp}` | `userId` (vazio para identidade inexistente) e instante do fim | 86.400 s | Gravada com o bloqueio; apagada pelo script de reserva que a devolve depois do fim do bloqueio, ou pela redefinição concluída (R6) |
| Trava do e-mail de aviso | `auth-api:login-lock-notice:{fp}` | `1` | 3.600 s | `SET NX EX` em todo bloqueio, de conta existente ou não (R7); o e-mail só sai se a gravação acontecer e o usuário estiver em situação que permite iniciar sessão (FR-016) |
| Contador de limite por rota (já existe) | `auth-api:rate-limit:login:{origem}:{fp}` | conjunto ordenado da janela deslizante | janela da rota | Hoje a chave é `login:{origem}:{e-mail}`; passa a usar `fp` (FR-007) |

## Estados da identidade no login

```text
          falha (contagem < 5)
         ┌─────────────┐
         ▼             │
  [Sem tentativas] ──► [Contando 1..4] ──falha nº 5──► [Bloqueada 5 min]
         ▲             │      │                         │        │
         │   sucesso   │      │ 15 min sem falha        │        │ redefinição concluída
         └─────────────┘      └──► [Sem tentativas]     │        └──► [Sem tentativas] + loginUnblocked(passwordReset)
                                                        │ 300 s
                                                        └──► [Sem tentativas] + loginUnblocked(expired), na próxima tentativa
```

Regras de transição:
- **Reserva:** cada tentativa de login reserva uma vaga antes da credencial (R2). Com a contagem já em 5, a resposta é 429 sem conferir a senha e sem mudar o estado, nem a expiração da contagem.
- **Bloqueada:** toda tentativa recebe 429 com `Retry-After` igual ao tempo que falta, mesmo com a senha correta (FR-003), e nenhuma vaga é reservada.
- **Redis indisponível:** em qualquer estado, o login é recusado com 503 `AUTH_RATE_LIMIT_UNAVAILABLE` (FR-006). Isso vale até para o fim do bloqueio: se ele vencer com o Redis fora, o login segue impedido até o Redis voltar.

## Eventos de auditoria novos

Acrescentados a `AuditEventType`, com o mesmo envelope, a mesma retenção e o mesmo destino dos eventos atuais (ADR-008). O IP de origem vem do contexto da requisição (`request_origin`), já resolvido pela regra do gateway (R8).

| Evento | Quando | Campos próprios | Regra |
| --- | --- | --- | --- |
| `loginBlocked` | Quinta falha consecutiva | `userId` (só se a identidade existe), `reason: invalidAttempts`, `blockedUntil` | RF-AUTH-11, RN-AUTH-17 |
| `loginUnblocked` | Redefinição concluída com bloqueio ativo, ou primeira tentativa depois do fim do bloqueio | `userId` (só se existe), `reason: passwordReset` ou `expired`, `blockedUntil` | RF-AUTH-12, RN-AUTH-18 |

O `loginFailed` atual continua a ser gravado em cada tentativa recusada (RN-AUTH-16), inclusive na que bloqueia. A tentativa recusada com 429 pelo bloqueio ou pela reserva excedida também grava `loginFailed`, com `reason: blocked` (R4). Nenhum evento leva o e-mail.

## Configuração nova

| Variável | Padrão | Uso |
| --- | --- | --- |
| `LOGIN_LOCKOUT_MAX_FAILURES` | `5` | Tentativas inválidas consecutivas que bloqueiam (FR-001) |
| `LOGIN_LOCKOUT_DURATION_SECONDS` | `300` | Duração do bloqueio (FR-001) |
| `LOGIN_LOCKOUT_FAILURE_WINDOW_SECONDS` | `900` | Tempo sem nova falha que zera a contagem (FR-001) |
| `LOGIN_LOCKOUT_NOTICE_INTERVAL_SECONDS` | `3600` | Intervalo mínimo entre e-mails de aviso (FR-016) |
| `TRUSTED_PROXY_CIDRS` | vazio | Redes dos proxies confiáveis para ler `X-Forwarded-For` (FR-008, R8) |

Os limites por rota de FR-011 já existem em `settings.py` com os valores aprovados e continuam configuráveis por ambiente (FR-010).
