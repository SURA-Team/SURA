# Plano de implementação: Limite de requisições entre gateway e Auth API

**Branch da spec**: `docs/SPEC-003-limite-de-requisicoes` | **Data**: 2026-11-27 | **Spec**: [spec.md](spec.md)

**Entrada**: especificação da funcionalidade em `specs/003-limite-de-requisicoes/spec.md`

**Observação**: este arquivo é do Tech Lead (ADR-039, item 4): as decisões técnicas da funcionalidade ficam aqui. Uma dúvida do dev durante a implementação indica que o plano precisa de ajuste.

> A branch nasceu com o prefixo `docs/`, antes da regra de `feat/<chave>-<nome>`, e mantém o nome para não perder o PR #139.

## Resumo

A Auth API passa a bloquear o login de uma identidade por 5 minutos depois de 5 tentativas inválidas consecutivas, de qualquer origem e em qualquer instância. A contagem é zerada por sucesso, por 15 minutos sem erro e pela redefinição de senha concluída, que também encerra o bloqueio. A pessoa recebe um e-mail de aviso por hora no máximo. O estado fica no Redis do ADR-009, chaveado pela impressão digital do e-mail, com a tentativa reservada antes da conferência da senha, por script atômico.

A mesma entrega:
- corrige a chave do limite de login, que tinha e-mail em claro;
- passa a ler a origem real atrás do gateway sem aceitar cabeçalho forjado;
- aprova os limites atuais por rota (FR-011);
- define a regra de limite por taxa do WAF para o limite por origem no gateway (R9); a implementação e a verificação dessa regra saíram para a SPEC-041 ([DEC-120](https://suricatotask.lovable.app/decisoes) q1).

As decisões técnicas estão na [pesquisa](research.md), de R1 a R10, e a decisão de mão única no [ADR-041 — Bloqueio de login por tentativas inválidas](../../docs/02-arquitetura/adrs/ADR-041-bloqueio-de-login-por-tentativas-invalidas.md).

## Contexto técnico

**Linguagem e versão**: Python 3.12.

**Dependências principais**: FastAPI (inclusive `BackgroundTasks`), redis-py e o SMTP já usado pelos e-mails da `auth-api`. Nenhuma dependência nova.

**Armazenamento**: Redis da Auth API (ADR-009), com chaves que expiram ([data-model.md](data-model.md)). Nenhuma tabela nem migração no PostgreSQL.

**Testes**: pytest em `services/auth-api/tests/unit`, `tests/contract` e, novo, `tests/integration`, com Redis real via `AUTH_TEST_REDIS_URL` (R10).

**Plataforma alvo**: Auth API em contêineres gerenciados (ADR-002). WAF associado ao gateway de API de cada ambiente (TASK-INFRA-009, ADR-024).

**Partes afetadas**:
- `services/auth-api`;
- `infra/compose`: IP fixo do `gateway` e `TRUSTED_PROXY_CIDRS` da `auth-api`;
- o Terraform do gateway de API e do WAF, criado pela TASK-INFRA-009, hoje na SPEC-041 ([DEC-120](https://suricatotask.lovable.app/decisoes) q1);
- documentos de `docs/`, listados em "Documentação na implementação".

**Metas de desempenho**: no máximo 2 idas ao Redis a mais por login (reserva e resultado). O e-mail sai depois da resposta e não entra no tempo do login. A meta de login de `RNF-DESP-01` segue pendente no acervo e não muda com isto.

**Restrições**:
- *fail closed* (ADR-009);
- resposta idêntica para conta existente e inexistente, inclusive no tempo de resposta (`RNF-SEG-07`);
- nenhum e-mail, token ou senha em claro em chave, log ou auditoria (`RNF-LGPD-01`, princípio IV).

**Escala e escopo**: um conjunto de até 4 chaves por identidade com tentativa recente, todas com expiração (no máximo 24 horas). O volume por origem é o de um hotel inteiro atrás de uma rede compartilhada, o que guiou o limite do gateway (R9).

## Verificação da constituição

*Conferida antes da Fase 0 e de novo depois do desenho da Fase 1. Nenhuma violação.*

| Princípio | Situação | Como é atendido |
| --- | --- | --- |
| I. Spec primeiro | Atende | A spec está esclarecida e sem `[NEEDS CLARIFICATION]`; este plano e o contrato entram antes do código, na mesma branch |
| II. Contrato primeiro e compatível | Atende | O contrato oficial é alterado nesta branch, só em descrições (`login`, `resetPassword`, `x-sura-adrs`); nenhuma rota, campo ou código novo; a resposta 429 do WAF reproduz `RateLimitExceeded` |
| III. Serviços donos dos próprios dados | Atende | O estado fica no Redis da própria Auth API; a identidade do usuário vem do diretório que a Auth API já consulta (ADR-025); nenhum acesso a banco de outro serviço |
| IV. Segurança, autorização e LGPD | Atende | O ADR-041 registra a decisão de mão única; chaves por impressão digital; origem só de proxy confiável (R8); e-mail sem segredo e fora do tempo de resposta (R7); *fail closed* |
| V. Auditoria, histórico e observabilidade | Atende | Os eventos `loginBlocked` e `loginUnblocked` seguem o ADR-008, e o IP de origem vem do contexto já existente; as falhas do Redis no desbloqueio e do e-mail vão para o log JSON só com o tipo do erro |
| VI. Testes em camadas | Atende | Unidade para a política e a resolução da origem; contrato para 429, `Retry-After` e 503; integração com Redis real para a atomicidade; verificação manual do e-mail no PR; a da história 3 ficou com a SPEC-041 (DEC-120) |
| VII. Telas e estados | Atende | Nenhuma tela muda; o texto do e-mail é pedido à UX/UI (seção "Telas e estados" da spec) |
| VIII. Clientes sem regra de negócio | Atende | O app só trata o 429 que já trata; a regra vale no servidor |
| IX. Simplicidade | Atende | Sem fila, sem tarefa agendada e sem dependência nova; o envio usa o `BackgroundTasks` do FastAPI; o WAF já está previsto no HLD geral |

## Contratos e decisões do acervo

- **Contratos**: o [Contrato OpenAPI de Autenticação e Acessos](../../docs/04-contratos/openapi/autenticacao-e-acessos.openapi.yaml) foi alterado nesta branch. A descrição de `login` ganhou o bloqueio por identidade, `resetPassword` ganhou o fim do bloqueio, e o ADR-041 entrou em `x-sura-adrs`. O resumo está em [contracts/README.md](contracts/README.md).
- **ADRs seguidos**:
  - ADR-001, ADR-002 e ADR-004;
  - ADR-005, quanto à renovação;
  - ADR-006 e ADR-008;
  - ADR-009, quanto à divisão do limite, ao Redis e ao *fail closed*;
  - ADR-010, ADR-012 e ADR-014;
  - ADR-019, quanto aos códigos 429 e 503;
  - ADR-022 e ADR-024;
  - ADR-025, quanto ao diretório de usuários na autenticação.
- **ADR novo**: [ADR-041 — Bloqueio de login por tentativas inválidas](../../docs/02-arquitetura/adrs/ADR-041-bloqueio-de-login-por-tentativas-invalidas.md), de mão única. O PR de código depende do merge dele, que acontece no mesmo PR da spec.
- **Regras resolvidas nesta branch**: as pendências de `RN-AUTH-14` e `RN-AUTH-15`, nas [Regras de negócio de Autenticação e Acessos](../../docs/03-modulos/autenticacao-e-acessos/regras-de-negocio.md#bloqueio-por-tentativas-inválidas), agora apontam para o ADR-041.

## Desenho

### Bloqueio por identidade (histórias 1 e 4)

- **Porta nova** `application/ports/login_lockout.py` (`LoginLockout`), com as operações:
  - `reserve(fp)`: devolve permitido, bloqueado com segundos restantes, ou excedido, e também a marca de desbloqueio a auditar, se o bloqueio já acabou (a marca é apagada no mesmo script, R6);
  - `register_failure(fp, user_id)`: devolve se bloqueou e o `blockedUntil`;
  - `register_success(fp)`;
  - `release(fp)`;
  - `clear(fp)`: devolve se havia bloqueio;
  - `claim_notice(fp)`: trava do e-mail.

  Toda falha do backend vira `LoginLockoutUnavailableError`. A porta tem implementação em Redis (`infrastructure/repositories/redis_login_lockout.py`, scripts Lua de R2) e em memória, para os testes e o backend `memory`, escolhidas pela mesma configuração `RATE_LIMIT_BACKEND`.
- **No `AuthService.login`:**
  1. calcula o `fp` do e-mail normalizado;
  2. chama `reserve`; se ele devolver a marca de desbloqueio, grava `loginUnblocked(expired)`:
     - bloqueado ou excedido: grava `loginFailed` com `reason: blocked` (R4) e devolve um resultado de bloqueio com os segundos restantes;
     - permitido: segue o fluxo atual.
  3. Depois do fluxo, cada saída tem seu passo final:
     - `_deny_login` chama `register_failure`;
     - a quinta falha grava `loginBlocked`, toma a trava do aviso e pede o aviso (veja "E-mail de aviso" abaixo);
     - o sucesso chama `register_success`;
     - `AUTH_TEMPORARY_PASSWORD_EXPIRED` e as exceções de dependência indisponível chamam `release` antes de seguir.
- **Na rota `login`:** depois do limite por rota atual, que continua igual, `LoginLockoutUnavailableError` vira 503 `AUTH_RATE_LIMIT_UNAVAILABLE`, e o resultado de bloqueio vira 429 com `Retry-After` (R4). Os helpers `_rate_limit_unavailable_response` e o 429 de `_enforce_rate_limit` são reaproveitados.
- **No `AuthService.confirm_password_reset`:** depois do `passwordResetSucceeded`, chama `clear(fp)`. Se havia bloqueio, grava `loginUnblocked(passwordReset)`. Uma falha do Redis vira log, e a resposta de sucesso se mantém (R5).
- **Auditoria:** `AuditEventType.LOGIN_BLOCKED = "loginBlocked"` e `LOGIN_UNBLOCKED = "loginUnblocked"`, com os campos do [modelo de dados](data-model.md#eventos-de-auditoria-novos).
- **Configuração:** as variáveis de `LOGIN_LOCKOUT_*` do modelo de dados, em `settings.py`, com validação de inteiros positivos, no mesmo padrão das de limite atuais.

### E-mail de aviso (FR-016)

- Porta `application/ports/login_lockout_email_sender.py` (`LoginLockoutEmailSender.send_login_lockout_notice(email, blocked_until)`), com:
  - remetente SMTP (`infrastructure/email_senders/smtp_login_lockout_email_sender.py`);
  - modelo próprio (`login_lockout_email_templates.py`) sobre o `email_layout` atual;
  - versão *noop*.

  A escolha segue `PASSWORD_RESET_EMAIL_SENDER_BACKEND`, com *noop* proibido em produção, igual a `_build_password_reset_email_sender`.
- Em todo bloqueio, o caso de uso chama `claim_notice`, para conta existente ou não (R7). Ele só pede o aviso quando a trava foi tomada e o usuário está em situação que permite iniciar sessão (RN-AUTH-01: ativo, convidado ou cadastro pendente). Ele devolve à rota um pedido de envio, e a rota o agenda em `BackgroundTasks`, depois da resposta (R7). Uma falha no envio vira log só com o tipo do erro.
- O texto do modelo depende do pedido à UX/UI. Até lá, o modelo tem um texto provisório, marcado no código, e a tarefa do `tasks.md` que o substitui bloqueia a passagem do PR para revisão.

### Origem real e chaves (história 2)

- Módulo `api/client_origin.py`, com `resolve_client_ip(peer, x_forwarded_for, trusted_networks)` (R8). Ele substitui o corpo de `_client_ip` em `routes/auth.py` e o `request.client.host` do middleware de `main.py`, para que o limitador e a auditoria usem a mesma origem.
- `TRUSTED_PROXY_CIDRS` em `settings.py`, vazia por padrão, com as redes validadas na carga.
- `_login_rate_limit_key` passa a `login:{origem}:{fp}`, com a mesma impressão digital de `_safe_email_fingerprint` (FR-007). As chaves antigas expiram sozinhas em 60 segundos, sem migração.
- No `infra/compose/docker-compose.yml`, a rede padrão ganha sub-rede fixa e o `gateway` ganha IP fixo, e a `auth-api` recebe `TRUSTED_PROXY_CIDRS` com esse `/32`.

### Limite por origem no gateway (história 3)

> A implementação desta parte saiu desta spec e passou para a SPEC-041 ([DEC-120](https://suricatotask.lovable.app/decisoes) q1). A decisão continua aqui e na R9 da [pesquisa](research.md).

A regra de limite por taxa do WAF da R9 entra no Terraform do gateway de API e do WAF da TASK-INFRA-009, em variáveis por ambiente:
- `auth_rate_limit_per_ip`, padrão 1.000 em janela de 5 minutos;
- `auth_rate_limit_action`, com `count` ou `block`.

Ela usa a resposta personalizada 429, com o corpo de `RateLimitExceeded` e `Retry-After: 300`, e vale para `/api/v1/auth/login`, `/refresh`, `/password/forgot`, `/password/verify-code` e `/password/reset`. Ela começa em `count` em homologação e passa a `block` depois da medição. **Dependência:** enquanto a TASK-INFRA-009 não entregar o gateway, as tarefas da história 3 ficam bloqueadas, e as histórias 1, 2 e 4 seguem sem ela, conforme as premissas da spec.

O valor de 1.000 requisições por IP em 5 minutos e a restrição às rotas públicas da Auth API são decisão do Tech Lead de 2026-11-27, revista pela medição da tarefa T032.

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/003-limite-de-requisicoes/
├── spec.md
├── plan.md              # Este arquivo
├── research.md          # Fase 0: decisões R1 a R10
├── data-model.md        # Fase 1: chaves do Redis, estados e eventos
├── quickstart.md        # Fase 1: roteiro de validação
├── contracts/README.md  # Fase 1: resumo da alteração no contrato oficial
├── checklists/requirements.md
└── tasks.md             # Fase 2 (comando /speckit-tasks)
```

### Código-fonte (raiz do repositório)

```text
services/auth-api/
├── src/auth_api/
│   ├── api/
│   │   ├── client_origin.py                     # novo: resolve_client_ip (R8)
│   │   ├── dependencies.py                      # monta LoginLockout e o remetente do aviso
│   │   └── routes/auth.py                       # login: 429/503 do bloqueio, BackgroundTasks; chave com fp
│   ├── application/
│   │   ├── auth_service.py                      # login e confirm_password_reset
│   │   └── ports/
│   │       ├── login_lockout.py                 # novo
│   │       └── login_lockout_email_sender.py    # novo
│   ├── domain/
│   │   ├── audit.py                             # loginBlocked, loginUnblocked
│   │   └── login_lockout.py                     # novo: resultados de reserve e register_failure
│   ├── infrastructure/
│   │   ├── email_senders/
│   │   │   ├── login_lockout_email_templates.py       # novo
│   │   │   ├── smtp_login_lockout_email_sender.py     # novo
│   │   │   └── noop_login_lockout_email_sender.py     # novo
│   │   └── repositories/
│   │       ├── redis_login_lockout.py           # novo: scripts Lua
│   │       └── in_memory_login_lockout.py       # novo
│   ├── main.py                                  # IP da auditoria por resolve_client_ip
│   └── settings.py                              # LOGIN_LOCKOUT_*, TRUSTED_PROXY_CIDRS
└── tests/
    ├── unit/            # política do bloqueio, resolve_client_ip, settings, remetente, templates
    ├── contract/        # login 429 + Retry-After, 503, reset encerra bloqueio, resposta igual para inexistente
    └── integration/     # novo: Redis real, atomicidade e expiração (AUTH_TEST_REDIS_URL)

infra/compose/docker-compose.yml   # IP fixo do gateway e TRUSTED_PROXY_CIDRS
# Terraform do gateway de API e WAF: módulo da TASK-INFRA-009 (história 3, hoje na SPEC-041)
```

**Decisão de estrutura**: tudo dentro da `auth-api`, nas camadas do padrão do serviço (`AGENTS.md`). A política (contagem, reserva, transições) fica atrás da porta `LoginLockout`, e o caso de uso só decide quando chamar cada operação. Nada vai para `packages/`, porque a regra é só da Auth API (princípio III).

## Documentação na implementação

Atualizada no mesmo PR, depois do código ("documente depois do código"):
- [FEAT-AUTH-001](../../docs/03-modulos/autenticacao-e-acessos/features/feat-auth-001-login-por-email-e-senha.md): o ajuste 6 vira comportamento, e a pendência do bloqueio sai.
- [FEAT-AUTH-007](../../docs/03-modulos/autenticacao-e-acessos/features/feat-auth-007-limite-de-requisicoes-nas-rotas-de-autenticacao.md): os ajustes 1 e 2 saem, e as duas pendências são resolvidas com os valores de FR-011 e a divisão gateway/Auth API.
- [Seção 10 do HLD do módulo de Autenticação e Acessos](../../docs/03-modulos/autenticacao-e-acessos/hld-do-modulo.md#10-auditoria-e-observabilidade): `usuarioBloqueado` e `usuarioDesbloqueado` dão lugar a `loginBlocked` e `loginUnblocked` (conflito de nomes, R6).
- [Overview de Autenticação e Acessos](../../docs/03-modulos/autenticacao-e-acessos/README.md): o bloqueio sai das "capacidades previstas".
- `RN-AUTH-19` continua `PENDENTE`: o aviso ao suporte foi tirado do escopo pela spec.

## Pendências fora do time

Nenhuma. O texto do e-mail é pedido interno à UX/UI, e o gateway, que depende da TASK-INFRA-009, ficou com a SPEC-041 ([DEC-120](https://suricatotask.lovable.app/decisoes) q1).

## Acompanhamento de complexidade

Sem violações a justificar.
