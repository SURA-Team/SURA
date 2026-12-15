---

description: "Lista de tarefas da SPEC-003 — Limite de requisições entre gateway e Auth API"
---

# Tarefas: Limite de requisições entre gateway e Auth API

**Entrada**: documentos de desenho em `specs/003-limite-de-requisicoes/` ([plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/README.md](contracts/README.md), [quickstart.md](quickstart.md))

**Tarefa no Suricato**: `SPEC-003 — Limite de requisições entre gateway e Auth API`. Esta lista é o checklist interno dessa tarefa e não gera tarefas no Suricato nem arquivos em `docs/09-tasks/` (ADR-039, item 5).

**Pré-requisitos**: plan.md, spec.md, research.md, data-model.md, contracts/ e o [ADR-041 — Bloqueio de login por tentativas inválidas](../../docs/02-arquitetura/adrs/ADR-041-bloqueio-de-login-por-tentativas-invalidas.md).

**Testes**: cada cenário de aceite do spec.md tem ao menos uma tarefa de teste automatizado. Quando o cenário não pode ser automatizado, a tarefa descreve a verificação manual, e o resultado vai na descrição do PR (princípio VI da constituição). A referência "USn-Ck" aponta o cenário k da história n.

**Organização**: as tarefas são agrupadas por história de usuário, para que cada história possa ser implementada e testada de forma independente.

## Formato: `[ID] [P?] [História] Descrição`

- **[P]**: pode rodar em paralelo (arquivos diferentes, sem dependências)
- **[História]**: história de usuário a que a tarefa pertence (US1 a US4)
- Os caminhos são relativos à raiz do repositório. `auth-api/` abrevia `services/auth-api/src/auth_api/`, e `tests/` abrevia `services/auth-api/tests/`.

---

## Fase 1: Preparação (infraestrutura compartilhada)

**Objetivo**: a pasta de testes de integração e as configurações novas.

- [X] T001 Criar `services/auth-api/tests/integration/__init__.py` e `services/auth-api/tests/integration/conftest.py`, com uma fixture de cliente Redis lida de `AUTH_TEST_REDIS_URL`. Sem a variável, a fixture pula o teste, no padrão do `ORG_TEST_POSTGRES_URL` do `org-api`. A fixture apaga as chaves `auth-api:*` antes e depois de cada teste (R10 da [pesquisa](research.md)).
- [X] T002 [P] Acrescentar a `services/auth-api/src/auth_api/settings.py` as variáveis `LOGIN_LOCKOUT_MAX_FAILURES`, `LOGIN_LOCKOUT_DURATION_SECONDS`, `LOGIN_LOCKOUT_FAILURE_WINDOW_SECONDS`, `LOGIN_LOCKOUT_NOTICE_INTERVAL_SECONDS` e `TRUSTED_PROXY_CIDRS`, com os padrões da seção "Configuração nova" do [data-model.md](data-model.md#configuração-nova). Validar inteiros positivos e redes CIDR, recusando a carga com erro claro, e cobrir com testes em `services/auth-api/tests/unit/test_AuthSettings.py`.
- [X] T003 [P] Documentar as cinco variáveis novas, com os padrões e um comentário curto em português, em `infra/compose/.env.example`.

---

## Fase 2: Base (pré-requisitos que bloqueiam)

**Objetivo**: as peças que mais de uma história usa.

**⚠️ CRÍTICO**: nenhuma história de usuário começa antes de esta fase terminar.

- [X] T004 [P] Mover a impressão digital do e-mail (`_safe_email_fingerprint` de `services/auth-api/src/auth_api/api/routes/auth.py`) para `services/auth-api/src/auth_api/domain/email_fingerprint.py`, como `email_fingerprint(email)`, que normaliza com `strip().lower()` e devolve o SHA-256 em hexadecimal. As rotas atuais passam a importá-la, sem mudar as chaves de hoje. Teste de unidade em `services/auth-api/tests/unit/test_EmailFingerprint.py` (o `fp` do [data-model.md](data-model.md)).
- [X] T005 [P] Acrescentar `LOGIN_BLOCKED = "loginBlocked"` e `LOGIN_UNBLOCKED = "loginUnblocked"` a `AuditEventType` em `services/auth-api/src/auth_api/domain/audit.py`, com os campos da seção [Eventos de auditoria novos do data-model.md](data-model.md#eventos-de-auditoria-novos): `loginBlocked.userId` (opcional, só quando a identidade existe), `loginBlocked.reason`, `loginBlocked.blockedUntil`, `loginUnblocked.userId` (opcional, só quando a identidade existe), `loginUnblocked.reason` (com `passwordReset` ou `expired`) e `loginUnblocked.blockedUntil`. Acrescentar `blocked` aos motivos aceitos do `loginFailed` (R4). Cobrir em `services/auth-api/tests/unit/test_AuditDomain.py`, conferindo que nenhum dos dois aceita e-mail entre os campos.

**Ponto de verificação**: base pronta; as histórias 1, 2 e 4 já podem começar em paralelo. A história 3 depende também da TASK-INFRA-009.

---

## Fase 3: História de usuário 1 — Bloquear tentativas inválidas por identidade (Prioridade: P1) 🎯 MVP

**Objetivo**: 5 tentativas inválidas consecutivas bloqueiam a identidade por 5 minutos, em qualquer instância e de qualquer origem. A redefinição concluída encerra o bloqueio, e a pessoa recebe um e-mail de aviso por hora no máximo.

**Teste independente**: repetir logins inválidos da mesma identidade alternando instâncias e conferir que o bloqueio começa na quinta tentativa e termina ao fim dos 5 minutos ou com a redefinição concluída (bloco 1 do [quickstart.md](quickstart.md)).

### Testes da história de usuário 1 (ao menos um por cenário de aceite) ⚠️

> Escreva estes testes PRIMEIRO e confirme que eles FALHAM antes da implementação.

- [X] T006 [P] [US1] Testes de unidade da política do bloqueio sobre a implementação em memória, em `services/auth-api/tests/unit/test_InMemoryLoginLockout.py`, com relógio controlado:
  - reservas abaixo de 5 (US1-C1);
  - bloqueio na quinta falha, com os segundos restantes (US1-C2);
  - fim após 300 s com contagem zerada (US1-C4);
  - zeramento pelo sucesso (US1-C6);
  - zeramento após 900 s sem falha (US1-C7);
  - reserva com a contagem já em 5 recusada sem gravar bloqueio, sem somar e sem renovar a expiração da contagem; recusas seguidas não estendem o prazo (R2);
  - `release`;
  - `clear` informando se havia bloqueio;
  - `reserve` devolve a marca de desbloqueio só depois do fim do bloqueio, uma única vez;
  - `claim_notice` uma vez por 3.600 s (US1-C11).
- [X] T007 [P] [US1] Testes de integração dos scripts Lua contra Redis real, em `services/auth-api/tests/integration/test_RedisLoginLockout.py`:
  - duas instâncias de `RedisLoginLockout` com clientes distintos alternando falhas: o bloqueio começa na quinta (US1-C3, SC-002);
  - 20 reservas simultâneas em threads: no máximo 5 recebem permissão, e a contagem gravada nunca passa de 5;
  - com a contagem em 5, novas reservas não renovam a expiração de 900 s, e a contagem some ao fim dela;
  - as expirações das chaves seguem o [data-model.md](data-model.md#chaves-no-redis) (`Contador de limite` com 900 s renovados, `Bloqueio por identidade` com 300 s, `Marca de desbloqueio` com 86.400 s, `Trava do e-mail` com 3.600 s);
  - nenhuma chave contém o e-mail.
- [X] T008 [P] [US1] Testes de unidade do caso de uso em `services/auth-api/tests/unit/test_AuthServiceLoginLockout.py`:
  - só as recusas `AUTH_LOGIN_FAILED` contam (R3), inclusive e-mail inexistente, usuário inativo e senha errada;
  - `AUTH_TEMPORARY_PASSWORD_EXPIRED` e as exceções `UserDirectoryUnavailableError` e `AuthorizationUnavailableError` devolvem a reserva;
  - a quinta falha grava `loginBlocked` com `userId` só quando a identidade existe e com `blockedUntil`;
  - a primeira tentativa depois do fim grava `loginUnblocked` com `reason: expired` (R6);
  - o `loginFailed` continua em toda recusa, e a tentativa recusada com 429 pelo bloqueio ou pela reserva excedida grava `loginFailed` com `reason: blocked` (RN-AUTH-16);
  - nenhum evento leva o e-mail.
- [X] T009 [P] [US1] Testes de contrato do login em `services/auth-api/tests/contract/test_auth_login_lockout_contract.py`, conferidos contra o [contrato de Autenticação e Acessos](../../docs/04-contratos/openapi/autenticacao-e-acessos.openapi.yaml):
  - 4 recusas seguem 401 `AUTH_LOGIN_FAILED` (US1-C1);
  - a sexta tentativa, com a senha correta, é 429 `AUTH_RATE_LIMIT_EXCEEDED` com `Retry-After` entre 1 e 300 e sem chamar a verificação de senha (US1-C2, FR-003);
  - a mesma sequência com e-mail inexistente tem status, corpo e `Retry-After` iguais (US1-C5, FR-004);
  - sucesso, fim do bloqueio e janela de 15 minutos (US1-C4, C6, C7), com relógio controlado;
  - variações de maiúsculas e espaços contam como a mesma identidade (caso de borda);
  - `LoginLockoutUnavailableError` vira 503 `AUTH_RATE_LIMIT_UNAVAILABLE` sem tentar a credencial (FR-006).
- [X] T010 [P] [US1] Testes de contrato do e-mail de aviso em `services/auth-api/tests/contract/test_auth_login_lockout_notice_contract.py`, com um remetente falso:
  - o primeiro bloqueio de identidade existente agenda 1 envio, executado depois da resposta (US1-C10);
  - um novo bloqueio em menos de 1 hora não envia, e depois de 1 hora envia (US1-C11);
  - e-mail inexistente e usuário com convite expirado ou cancelado não recebem envio (US1-C12), mas a trava do aviso é tomada igual, para conta existente ou não (R7);
  - uma falha do remetente não muda a resposta 401 da quinta tentativa nem desfaz o bloqueio.
- [X] T011 [P] [US1] Testes de contrato da redefinição em `services/auth-api/tests/contract/test_auth_password_reset_unlock_contract.py`:
  - com a conta bloqueada, concluir `resetPassword` faz o login seguinte com a nova senha voltar 200, zera a contagem e grava `loginUnblocked` com `reason: passwordReset` (US1-C8, FR-015);
  - só solicitar (`forgotPassword`) ou errar o código (`verifyPasswordCode`) mantém o 429 (US1-C9);
  - uma falha do `LoginLockout` no `clear` mantém a resposta 200 da redefinição (R5).
- [X] T012 [P] [US1] Testes de unidade do remetente e do modelo do aviso em `services/auth-api/tests/unit/test_SmtpLoginLockoutEmailSender.py`:
  - o corpo tem o aviso do bloqueio e a orientação para redefinir a senha;
  - o corpo não tem senha, token nem código (FR-016);
  - o *noop* é recusado com `SURA_ENV=production`.

### Implementação da história de usuário 1

- [X] T013 [P] [US1] Criar os resultados da política em `services/auth-api/src/auth_api/domain/login_lockout.py`, como `dataclass(frozen=True, slots=True)`: resultado de `reserve` (permitido, bloqueado ou excedido, com `retry_after_seconds`), resultado de `register_failure` (bloqueou ou não, com `blocked_until`) e marca de desbloqueio pendente (`user_id` opcional e `blocked_until`), conforme as [chaves do data-model.md](data-model.md#chaves-no-redis).
- [X] T014 [US1] Criar a porta `LoginLockout` e a exceção `LoginLockoutUnavailableError` em `services/auth-api/src/auth_api/application/ports/login_lockout.py`, com as operações da seção "Desenho" do [plan.md](plan.md#bloqueio-por-identidade-histórias-1-e-4). Depende de T013.
- [X] T015 [P] [US1] Implementar `InMemoryLoginLockout` em `services/auth-api/src/auth_api/infrastructure/repositories/in_memory_login_lockout.py`, com relógio injetável e `RLock`, seguindo as regras de transição de [Estados da identidade no login](data-model.md#estados-da-identidade-no-login). Depende de T014.
- [X] T016 [P] [US1] Implementar `RedisLoginLockout` em `services/auth-api/src/auth_api/infrastructure/repositories/redis_login_lockout.py`:
  - scripts Lua atômicos para `reserve`, que também devolve e apaga a marca de desbloqueio vencida (R2, R6), e para `register_failure`;
  - `DEL` em `register_success` e `clear`;
  - `SET NX EX` em `claim_notice`;
  - chaves e expirações do [data-model.md](data-model.md#chaves-no-redis) (`Contador de limite`, `Bloqueio por identidade`, `Marca de desbloqueio a auditar`, `Trava do e-mail de aviso`);
  - toda exceção do cliente vira `LoginLockoutUnavailableError`, no padrão de `redis_password_code_failure_counter.py`.

  Depende de T014.
- [X] T017 [P] [US1] Criar a porta `LoginLockoutEmailSender` em `services/auth-api/src/auth_api/application/ports/login_lockout_email_sender.py`, e as implementações:
  - `services/auth-api/src/auth_api/infrastructure/email_senders/noop_login_lockout_email_sender.py`;
  - `services/auth-api/src/auth_api/infrastructure/email_senders/smtp_login_lockout_email_sender.py`, sobre `smtp_mailer.py`;
  - `services/auth-api/src/auth_api/infrastructure/email_senders/login_lockout_email_templates.py`, sobre `email_layout.py`.

  O texto é provisório e marcado com `# TEXTO PROVISÓRIO: aguardando a UX/UI (SPEC-003, T021)`. Exportar as implementações em `services/auth-api/src/auth_api/infrastructure/email_senders/__init__.py`.
- [X] T018 [US1] Montar o `LoginLockout`, pelo `RATE_LIMIT_BACKEND` (`memory` ou `redis`, compartilhando o cliente de `REDIS_URL`), e o `LoginLockoutEmailSender`, pelo `PASSWORD_RESET_EMAIL_SENDER_BACKEND` (com *noop* proibido em produção), em `services/auth-api/src/auth_api/api/dependencies.py`, e injetar os dois no `AuthService`. Depende de T015, T016 e T017.
- [X] T019 [US1] Integrar o bloqueio ao `AuthService.login` em `services/auth-api/src/auth_api/application/auth_service.py`, na ordem do [plan.md](plan.md#bloqueio-por-identidade-histórias-1-e-4):
  1. impressão digital (T004);
  2. `reserve`, gravando `loginUnblocked` se ele devolver a marca, e `loginFailed` com `reason: blocked` se recusar;
  3. fluxo atual;
  4. `register_failure` em `_deny_login`, `register_success` no sucesso e `release` nas saídas do R3.

  Na quinta falha, gravar `loginBlocked` e chamar `claim_notice` sempre (R7); se a trava foi tomada e o usuário está em situação que permite iniciar sessão (RN-AUTH-01), devolver no resultado um pedido de aviso, sem enviar. Depende de T005 e T018.
- [X] T020 [US1] Na rota `login` de `services/auth-api/src/auth_api/api/routes/auth.py`, depois do limite por rota atual:
  - converter `LoginLockoutUnavailableError` em 503 `AUTH_RATE_LIMIT_UNAVAILABLE`, por `_rate_limit_unavailable_response`;
  - converter o resultado de bloqueio em 429 com `Retry-After` (R4);
  - agendar o pedido de aviso em `BackgroundTasks`, com a falha registrada só pelo tipo do erro (R7).

  Em `AuthService.confirm_password_reset`, de `services/auth-api/src/auth_api/application/auth_service.py`, depois de `passwordResetSucceeded`, chamar `clear` e gravar `loginUnblocked` com `reason: passwordReset` quando havia bloqueio; uma falha vira log, e o sucesso se mantém (R5). Depende de T019.
- [X] T021 [US1] Trocar o texto provisório de `services/auth-api/src/auth_api/infrastructure/email_senders/login_lockout_email_templates.py` pelo texto aprovado pela UX/UI e ajustar `services/auth-api/tests/unit/test_SmtpLoginLockoutEmailSender.py`. **Bloqueia a passagem do PR para pronto para revisão.** Antes, quem executa pede o texto à UX/UI, por tarefa no Suricato ou pela aba Decisões, conforme a seção "Telas e estados" da spec. Feito em 2026-12-15 com o texto do frame "EMAIL 03 · Bloqueio de login", entregue pela Bee em 2026-12-09 na tarefa "SPEC-003 — Texto do e-mail de aviso de bloqueio de login" da lista UX/UI do Suricato: assunto, título, texto, card "COMO VOLTAR A ENTRAR" com os dois caminhos e nota de segurança.

**Ponto de verificação**: a história 1 funciona e pode ser testada sozinha (bloco 1 do quickstart, passos 1 a 8).

---

## Fase 4: História de usuário 2 — Respeitar a origem real e proteger dado pessoal nos contadores (Prioridade: P2)

**Objetivo**: a origem vem do gateway só quando ele é confiável, e nenhuma chave de contador leva e-mail, token ou senha.

**Teste independente**: requisições de duas origens pelo gateway contam separadas, o cabeçalho forjado numa chamada direta é ignorado, e nenhuma chave tem dado pessoal (bloco 2 do [quickstart.md](quickstart.md)).

### Testes da história de usuário 2 (ao menos um por cenário de aceite) ⚠️

- [X] T022 [P] [US2] Testes de unidade de `resolve_client_ip` em `services/auth-api/tests/unit/test_ClientOrigin.py`:
  - conexão de proxy confiável com `X-Forwarded-For` de um ou vários saltos devolve o endereço mais à direita que não é confiável (US2-C1);
  - conexão não confiável ignora o cabeçalho (US2-C2);
  - sem cabeçalho, ou com o cabeçalho malformado, vale o endereço da conexão;
  - IPv6;
  - `TRUSTED_PROXY_CIDRS` vazio nunca lê o cabeçalho;
  - conexão sem endereço devolve `unknown` e continua limitada (caso de borda).
- [X] T023 [P] [US2] Testes de contrato da origem em `services/auth-api/tests/contract/test_auth_client_origin_contract.py`:
  - com `TRUSTED_PROXY_CIDRS` contendo o endereço do `TestClient`, dois `X-Forwarded-For` distintos esgotam o limite de login de forma independente (US2-C1, SC-005);
  - sem a configuração, um `X-Forwarded-For` forjado não muda a chave do limite, e a auditoria grava o endereço da conexão (US2-C2).
- [X] T024 [P] [US2] Teste de contrato das chaves em `services/auth-api/tests/contract/test_auth_rate_limit_keys_contract.py`. Com um limitador e um `LoginLockout` que registram as chaves, ele percorre login, renovação, `forgotPassword`, `verifyPasswordCode`, `resetPassword` e `changePassword` e confere que nenhuma chave contém o e-mail (em qualquer caixa), o token, o `resetToken` nem a senha (US2-C3, FR-007, SC-004).

### Implementação da história de usuário 2

- [X] T025 [P] [US2] Criar `services/auth-api/src/auth_api/api/client_origin.py` com `resolve_client_ip(peer, x_forwarded_for, trusted_networks)`, conforme R8 da [pesquisa](research.md), sem dependência de framework.
- [X] T026 [US2] Usar `resolve_client_ip` com `TRUSTED_PROXY_CIDRS` em `_client_ip` de `services/auth-api/src/auth_api/api/routes/auth.py` e no middleware que chama `set_client_ip` em `services/auth-api/src/auth_api/main.py`, para que o limitador e a auditoria usem a mesma origem. Depende de T002 e T025.
- [X] T027 [US2] Trocar `_login_rate_limit_key` em `services/auth-api/src/auth_api/api/routes/auth.py` para `login:{origem}:{fp}`, com `email_fingerprint` (T004), conforme a linha "Contador de limite por rota" das [chaves do data-model.md](data-model.md#chaves-no-redis). Depende de T004.
- [X] T028 [US2] Em `infra/compose/docker-compose.yml`:
  - dar sub-rede fixa à rede padrão e IP fixo ao serviço `gateway`;
  - definir `TRUSTED_PROXY_CIDRS` da `auth-api` com esse `/32` (R8);
  - repassar `LOGIN_LOCKOUT_MAX_FAILURES`, `LOGIN_LOCKOUT_DURATION_SECONDS`, `LOGIN_LOCKOUT_FAILURE_WINDOW_SECONDS` e `LOGIN_LOCKOUT_NOTICE_INTERVAL_SECONDS` do `.env` ao `environment` da `auth-api`, com os padrões do código;
  - conferir que a chamada direta à porta 8000 chega por outro endereço.
  - Feito em 2026-12-11: a faixa automática da rede ficou em `172.30.0.128/25` (`ip_range`), porque sem ela outro serviço pegava o `172.30.0.10` antes do gateway, e o gateway não subia. Pelo gateway, a auditoria registra a origem real; direto na 8000, com `X-Forwarded-For: 203.0.113.9`, registra o endereço da conexão.

**Ponto de verificação**: as histórias 1 e 2 funcionam de forma independente.

---

## Fase 5: História de usuário 3 — Limitar por origem no gateway de API (Prioridade: P3)

**Objetivo**: o WAF de cada ambiente recusa o volume excessivo de uma origem nas rotas públicas da Auth API antes de alcançá-la.

**Teste independente**: em homologação, gerar volume acima do limite a partir de um IP e conferir o 429 do gateway sem registro na Auth API (bloco 3 do [quickstart.md](quickstart.md)).

**Dependência externa**: bloqueada até a TASK-INFRA-009 entregar o gateway de API e o WAF em Terraform. As fases 3, 4 e 6 não esperam por ela.

### Testes da história de usuário 3 (verificação manual nos ambientes na nuvem) ⚠️

- [ ] T029 [US3] **Verificação manual** de US3-C1 e SC-006 em homologação, pelo bloco 3 de `specs/003-limite-de-requisicoes/quickstart.md`: com a regra em `block`, gerar a partir de um IP mais requisições que `auth_rate_limit_per_ip` em 5 minutos contra `/api/v1/auth/login`. Conferir o 429 com o corpo de `RateLimitExceeded` e `Retry-After: 300`, e conferir que o registro de acesso da Auth API não tem as excedentes. Registrar o resultado na descrição do PR.
- [ ] T030 [US3] **Verificação manual** de US3-C2 e US3-C3: conferir no código Terraform de `infra/terraform/` que a regra agrega só por IP, sem cabeçalho de identidade, corpo ou token; mudar `auth_rate_limit_per_ip` só em homologação e mostrar, pelo `terraform plan` de desenvolvimento e de produção, que eles não mudam. Registrar na descrição do PR.

### Implementação da história de usuário 3

- [ ] T031 [US3] No módulo Terraform do gateway de API e do WAF criado pela TASK-INFRA-009 (em `infra/terraform/`), criar a regra de limite por taxa agregada por IP. Ela vale para `/api/v1/auth/login`, `/refresh`, `/password/forgot`, `/password/verify-code` e `/password/reset`, usa as variáveis por ambiente `auth_rate_limit_per_ip` (padrão 1.000 em 5 minutos) e `auth_rate_limit_action` (`count` ou `block`), e tem a resposta personalizada 429 com `Retry-After: 300` e o corpo de `RateLimitExceeded` do [contrato](../../docs/04-contratos/openapi/autenticacao-e-acessos.openapi.yaml) (R9).
- [ ] T032 [US3] Aplicar a regra em `count` em homologação, medir por pelo menos uma semana o pico de requisições por IP, incluindo as redes dos hotéis, e registrar no PR o valor observado e o valor final de `auth_rate_limit_per_ip`. Só então passar a `block` em homologação e, depois, em produção. Se o valor final diferir de 1.000, atualizar R9 em `specs/003-limite-de-requisicoes/research.md`. Depende de T031.

**Ponto de verificação**: as três primeiras histórias funcionam de forma independente.

---

## Fase 6: História de usuário 4 — Confirmar o comportamento com várias instâncias e com o Redis indisponível (Prioridade: P3)

**Objetivo**: evidência de que os contadores são compartilhados e de que a indisponibilidade do Redis impede a operação, inclusive no bloqueio por identidade.

**Teste independente**: duas instâncias da Auth API com o Redis derrubado e restaurado (bloco 4 do [quickstart.md](quickstart.md)).

### Testes da história de usuário 4 (ao menos um por cenário de aceite) ⚠️

- [X] T033 [P] [US4] Teste de integração em `services/auth-api/tests/integration/test_RedisRateLimiterSharedCounters.py`: duas instâncias de `RedisRateLimiter`, com clientes distintos sobre o mesmo Redis, alternam as requisições de uma chave de renovação; o limite é atingido no mesmo número que com uma instância e não reinicia ao trocar (US4-C1).
- [X] T034 [P] [US4] Estender `services/auth-api/tests/contract/test_auth_rate_limit_contract.py`: com o limitador e o `LoginLockout` falhando, login, renovação, `forgotPassword`, `verifyPasswordCode` e `resetPassword` respondem 503 `AUTH_RATE_LIMIT_UNAVAILABLE` e não chamam o caso de uso. Incluir o login de uma identidade cujo bloqueio já teria vencido (US4-C2, FR-006, SC-003, caso de borda).
- [X] T035 [P] [US4] Em `services/auth-api/tests/contract/test_auth_password_verify_code_contract.py`, confirmar, e acrescentar se faltar, o teste em que a sexta tentativa errada do código é 400 `PASSWORD_CODE_ATTEMPTS_EXCEEDED`, e não 429, com o limite da rota ainda livre (US4-C3, FR-013).
- [ ] T036 [US4] **Verificação manual** em homologação na nuvem, por `specs/003-limite-de-requisicoes/quickstart.md`: com duas instâncias da Auth API, repetir o passo 8 do bloco 1 e o bloco 4 do quickstart, derrubando o acesso ao Redis gerenciado por regra de rede e restaurando em seguida. Registrar o resultado na descrição do PR. Depende de T020 e da TASK-INFRA-002.

**Ponto de verificação**: todas as histórias funcionam de forma independente.

---

## Fase 7: Acabamento e assuntos transversais

**Objetivo**: acervo e contrato sincronizados com o código, e a validação final.

- [X] T037 [P] Atualizar [FEAT-AUTH-001](../../docs/03-modulos/autenticacao-e-acessos/features/feat-auth-001-login-por-email-e-senha.md) em `docs/03-modulos/autenticacao-e-acessos/features/feat-auth-001-login-por-email-e-senha.md`: o ajuste 6 vira comportamento implementado, com link para o ADR-041, e a pendência do bloqueio sai.
- [X] T038 [P] Atualizar [FEAT-AUTH-007](../../docs/03-modulos/autenticacao-e-acessos/features/feat-auth-007-limite-de-requisicoes-nas-rotas-de-autenticacao.md) em `docs/03-modulos/autenticacao-e-acessos/features/feat-auth-007-limite-de-requisicoes-nas-rotas-de-autenticacao.md`: os ajustes 1 e 2 saem, e as duas pendências são resolvidas com os valores de FR-011 e a divisão entre gateway e Auth API, citando a spec.
- [X] T039 [P] Na [seção 10 do HLD do módulo de Autenticação e Acessos](../../docs/03-modulos/autenticacao-e-acessos/hld-do-modulo.md#10-auditoria-e-observabilidade), em `docs/03-modulos/autenticacao-e-acessos/hld-do-modulo.md`, trocar `usuarioBloqueado` e `usuarioDesbloqueado` por `loginBlocked` e `loginUnblocked`, com link para o ADR-041 (R6), e registrar a troca na descrição do PR como resolução do conflito de nomes.
- [X] T040 [P] Em `docs/03-modulos/autenticacao-e-acessos/README.md`, tirar o bloqueio por tentativas inválidas (`RF-AUTH-06`) das "capacidades previstas e ainda não desenvolvidas" e acrescentá-lo à tabela de funcionalidades, apontando a FEAT-AUTH-001.
- [X] T041 Em `docs/04-contratos/openapi/autenticacao-e-acessos.openapi.yaml`, trocar "Status de implementação: APROVADO_NAO_IMPLEMENTADO (SPEC-003)" por "IMPLEMENTADO (SPEC-003)" nas descrições de `login` e `resetPassword`, depois de T020 (Definição de Pronto: contrato sincronizado com o código).
- [X] T042 Rodar `python -m ruff check services/auth-api/src services/auth-api/tests`, `python -m pytest services/auth-api` e `AUTH_TEST_REDIS_URL=... python -m pytest services/auth-api/tests/integration` e corrigir o que falhar. Os testes de integração não podem aparecer como pulados no resultado registrado no PR.
- [X] T043 Validar os blocos 1, 2 e 4 de `specs/003-limite-de-requisicoes/quickstart.md` no ambiente local, com a confirmação visual do e-mail no Mailpit, e registrar o resultado na descrição do PR, junto com o de T029, T030, T032 e T036. Feito em 2026-12-11 no Compose local, 18 de 18 itens: o passo 5 do bloco 1 conferiu o TTL de 900 s da contagem, sem esperar os 15 minutos; o passo 1 do bloco 4 ficou com o teste de integração `test_RedisRateLimiterSharedCounters`; o e-mail de bloqueio foi conferido no Mailpit, ainda com o texto provisório da T021. O resultado vai para a descrição do PR junto com os de T029, T030, T032 e T036.

---

## Dependências e ordem de execução

### Dependências entre fases

- **Preparação (Fase 1)**: sem dependências.
- **Base (Fase 2)**: depende da Preparação e bloqueia as histórias.
- **US1 (Fase 3)**, **US2 (Fase 4)** e **US4 (Fase 6)**: dependem só da Base. T024 e T034 usam o `LoginLockout` falso, então só precisam da porta (T014).
- **US3 (Fase 5)**: depende da Base e da TASK-INFRA-009 (gateway e WAF). Não bloqueia as demais.
- **Acabamento (Fase 7)**: T037 a T041 dependem de T020 e T027; T042 e T043 vêm por último.

### Dependências entre histórias de usuário

- **US1 (P1)**: independente.
- **US2 (P2)**: independente. Reaproveita a impressão digital da Base, e a origem resolvida passa a valer também no IP dos eventos da US1.
- **US3 (P3)**: independente do código; depende da infraestrutura.
- **US4 (P3)**: T034 e T036 conferem também o bloqueio da US1; os demais testes valem sozinhos.

### Dentro de cada história

- Testes antes da implementação, falhando.
- Domínio (T013) → porta (T014) → implementações (T015, T016, T017) → montagem (T018) → caso de uso (T019) → rota (T020).
- T021 (texto da UX/UI) pode entrar a qualquer momento depois de T017, mas antes do PR ir para revisão.

### Oportunidades de paralelismo

- Fase 1: T002 e T003.
- Fase 2: T004 e T005.
- US1: todos os testes, de T006 a T012; T013 junto com T017; T015 junto com T016, depois de T014.
- US2: T022, T023, T024 e T025.
- US4: T033, T034 e T035.
- Fase 7: T037 a T040.
- Com duas pessoas: uma na US1, outra na US2 e na US4, depois da Base.

---

## Exemplo de paralelismo: história de usuário 1

```bash
# Testes da US1, juntos:
Tarefa: "T006 Testes de unidade da política em tests/unit/test_InMemoryLoginLockout.py"
Tarefa: "T007 Testes de integração dos scripts Lua em tests/integration/test_RedisLoginLockout.py"
Tarefa: "T009 Testes de contrato do login em tests/contract/test_auth_login_lockout_contract.py"
Tarefa: "T011 Testes de contrato da redefinição em tests/contract/test_auth_password_reset_unlock_contract.py"

# Depois da porta (T014), as duas implementações juntas:
Tarefa: "T015 InMemoryLoginLockout em auth-api/infrastructure/repositories/in_memory_login_lockout.py"
Tarefa: "T016 RedisLoginLockout em auth-api/infrastructure/repositories/redis_login_lockout.py"
```

---

## Estratégia de implementação

### MVP primeiro (só a história de usuário 1)

1. Fases 1 e 2.
2. Fase 3 (US1), com o texto provisório do e-mail.
3. **Parar e validar**: bloco 1 do quickstart.

### Entrega incremental

1. Preparação + Base.
2. US1: o bloqueio por identidade (MVP).
3. US2: a origem real e as chaves sem dado pessoal. Isso fecha os ajustes da FEAT-AUTH-007 e vale antes do gateway existir.
4. US4: evidência de várias instâncias e do Redis indisponível (testes locais; a verificação na nuvem quando houver homologação).
5. US3: quando a TASK-INFRA-009 entregar o gateway.
6. Acabamento: acervo, contrato com o status `IMPLEMENTADO` e o quickstart.

O PR passa a pronto para revisão quando T021 estiver feita e as tarefas das fases 1 a 4, 6 e 7 estiverem concluídas. Se a TASK-INFRA-009 ainda não tiver entregue o gateway, a US3 (T029 a T032) segue como cenário travado, conforme a regra 9 da seção "Spec-Driven Development" do `AGENTS.md`: passados 3 dias úteis, sai da spec e vira spec de continuação, com a aprovação de quem responde pelo papel de PO.

## Observações

- [P] = arquivos diferentes, sem dependências.
- Cite RN-AUTH-14 a RN-AUTH-18, ADR-009, ADR-014 e ADR-041 nos commits e nas docstrings, em português (constituição, seção "Idioma").
- Nenhum log, evento ou chave leva e-mail, senha ou token em claro (princípio IV).
