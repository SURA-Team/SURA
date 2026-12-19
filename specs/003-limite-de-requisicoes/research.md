# Pesquisa: Limite de requisições entre gateway e Auth API

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-11-27

Cada item traz a decisão, o motivo e as alternativas avaliadas. O ponto de partida é o código atual do `auth-api`: o limitador por janela deslizante em Redis (`RedisRateLimiter`), o contador de códigos errados da recuperação de senha (`RedisPasswordCodeFailureCounter`, TASK-AUTH-027) e as rotas de `api/routes/auth.py`.

## R1. Onde e como guardar o bloqueio por identidade

**Decisão**: no Redis que já guarda os contadores do limite (ADR-009), numa porta nova `LoginLockout`, com implementação em Redis e em memória. O estado de cada identidade fica em chaves com expiração, todas pela impressão digital SHA-256 do e-mail normalizado (`strip().lower()`), igual à que a recuperação de senha já usa (`_safe_email_fingerprint`). Toda leitura e gravação que decide o bloqueio roda num script Lua atômico. As chaves estão no [data-model.md](data-model.md).

**Motivo**: o bloqueio dura 5 minutos e não precisa sobreviver ao Redis. O ADR-009 manda para o PostgreSQL só os "bloqueios persistentes", e este não é. O script atômico garante a mesma contagem com uma ou várias instâncias (FR-002, SC-002), e a impressão digital evita e-mail em claro (FR-007, `RNF-LGPD-01`).

**Alternativas**:
- *Reaproveitar o `RateLimiter.hit` com 5 em 900 segundos*: rejeitado. A janela deslizante conta requisições, não falhas seguidas, não é zerada no login bem-sucedido (FR-005) e não tem o estado "bloqueado por 5 minutos" separado da contagem.
- *Tabela no PostgreSQL da Auth API*: rejeitado. Uma migração e uma escrita no banco a cada erro, para um estado que expira sozinho em minutos. O ADR-009 já pôs esse contador no Redis.
- *Reaproveitar o `PasswordCodeFailureCounter`*: rejeitado como porta, mas mantido como modelo. Ele conta erros de outra operação, com outro limite e outra resposta (ADR-014).

## R2. Como contar sem deixar passar mais que 5 tentativas com requisições simultâneas

**Decisão**: **reservar a tentativa antes de conferir a senha.** No começo do login, um script atômico faz o seguinte:
1. se a chave de bloqueio existe, recusa com o tempo que falta;
2. senão, se a contagem já é 5 ou mais, recusa sem conferir a senha, sem gravar bloqueio e sem mexer na contagem nem na expiração dela;
3. senão, soma 1 à contagem, renova a expiração de 15 minutos e permite a tentativa.

A conferência acontece antes da soma: assim a contagem nunca passa de 5, e uma sequência de tentativas recusadas não prende a conta além do prazo da contagem. Se a pessoa estiver com as 5 vagas tomadas por tentativas em andamento, a contagem cai por um destes caminhos: o sucesso apaga a contagem, a quinta falha a troca pelo bloqueio, a devolução tira 1, e sem novas tentativas ela expira em 15 minutos.

Depois da conferência:
- **falha de credencial com contagem igual a 5:** grava o bloqueio por 300 segundos e apaga a contagem, também por script atômico;
- **login bem-sucedido:** apaga a contagem (FR-005);
- **erro que não é falha de credencial** (Serviço de Usuários ou cache de perfis indisponível, 503) **ou senha temporária correta e vencida** (`AUTH_TEMPORARY_PASSWORD_EXPIRED`): devolve a reserva, tirando 1 da contagem, porque a credencial não foi recusada.

**Motivo**: o caso de borda da spec ("a contagem não pode permitir mais tentativas do que o limite") só é garantido se a vaga for tomada antes da verificação. Com a contagem feita só depois da falha, 10 requisições simultâneas passariam todas pela checagem antes do primeiro bloqueio. A requisição que excede a vaga recebe 429 sem mudar o estado, para não prender a pessoa por um pico de concorrência em que uma das 5 tentativas reservadas pode ter tido sucesso.

**Alternativas**: *contar depois da falha*, rejeitado pelo motivo acima. *Trava distribuída por identidade durante o login*, rejeitado porque serializa os logins da mesma conta e acrescenta uma peça sem ganho sobre a reserva (princípio IX).

## R3. O que conta como tentativa inválida

**Decisão**: conta toda recusa de login por credencial, isto é, todo caminho que hoje termina em `_deny_login` com `AUTH_LOGIN_FAILED`. Isso inclui e-mail inexistente, usuário inativo, senha errada e senha vazia. Não conta:
- o 400 de validação, que nem chega ao caso de uso;
- o 503 de dependência indisponível;
- o `AUTH_TEMPORARY_PASSWORD_EXPIRED`, em que a credencial estava correta.

**Motivo**: contar também os e-mails inexistentes é o que faz a resposta ser idêntica para conta existente e inexistente (FR-004, cenário 5 da história 1), o mesmo raciocínio do contador da TASK-AUTH-027. O usuário inativo recebe a mesma resposta neutra do contrato e por isso conta igual.

## R4. Resposta do login bloqueado e `Retry-After`

**Decisão**: HTTP 429 com `AUTH_RATE_LIMIT_EXCEEDED` e a mensagem atual, sem campo novo. O `Retry-After` traz os segundos que faltam para o bloqueio acabar, lidos da expiração da chave (no mínimo 1). Quando a recusa vem da reserva excedida (R2), sem bloqueio gravado, o `Retry-After` é 300. Toda tentativa recusada com 429 pelo bloqueio ou pela reserva excedida grava `loginFailed` com `reason: blocked`, sem conferir a credencial, para cumprir a RN-AUTH-16. A recusa pelo limite por rota, que já existia, continua sem evento: é uma lacuna anterior a esta spec, registrada no PR. A checagem do bloqueio vem depois do limite atual por rota (`login`, 5 em 60 s por origem e identidade) e antes da conferência da credencial (FR-003).

**Motivo**: a premissa da spec manda usar a mesma resposta dos demais limites, e o contrato já tem o `RateLimitExceeded` com `Retry-After`. Assim nada muda para os clientes, e a alteração do contrato fica só na descrição (FR-012).

## R5. Fim do bloqueio pela redefinição de senha

**Decisão**: quando `confirm_password_reset` conclui a troca de senha (o evento `passwordResetSucceeded`), a Auth API apaga o bloqueio e a contagem da identidade do usuário (FR-015). Se havia bloqueio, grava o evento `loginUnblocked` com `reason: passwordReset`. Se o Redis falhar nesse passo, a troca de senha já feita continua valendo: a falha vai para o log técnico, só com o tipo do erro, e o bloqueio termina sozinho em até 5 minutos.

**Motivo**: a troca de senha é a operação principal e já foi gravada no PostgreSQL. Desfazê-la por causa do Redis seria pior para a pessoa do que esperar o fim do bloqueio. O *fail closed* do ADR-009 protege a *entrada* na operação limitada, não a limpeza depois dela, e a rota de conclusão já passou pelo limitador dela.

## R6. Auditoria do bloqueio e do desbloqueio

**Decisão**: dois tipos novos em `AuditEventType`, gravados como os demais (ADR-008):
- `loginBlocked`: `userId` quando a identidade existe, `reason: invalidAttempts`, `blockedUntil` e o IP de origem do contexto;
- `loginUnblocked`, com `reason` igual a `passwordReset` ou `expired`.

Como o Redis gerenciado não garante aviso quando uma chave expira, o desbloqueio por expiração é gravado de forma preguiçosa. Junto com o bloqueio, grava-se uma marca de auditoria pendente que dura 24 horas. O script de reserva (R2) confere a marca na mesma ida ao Redis: a próxima tentativa de login da identidade que encontrar a marca sem o bloqueio devolve a marca, apagada no mesmo script, e o caso de uso grava o `loginUnblocked` com `reason: expired` e o instante real do fim (`blockedUntil`). Se ninguém tentar em 24 horas, o fim do bloqueio fica registrado só pelo `blockedUntil` do `loginBlocked`. Nenhum evento leva e-mail em claro.

**Motivo**: RN-AUTH-17 e RN-AUTH-18 pedem eventos distintos de bloqueio e desbloqueio. Os nomes seguem o padrão em inglês do código (`loginFailed`, `tokenRefreshDeniedBlockedUser`). A [seção 10 do HLD do módulo de Autenticação e Acessos](../../docs/03-modulos/autenticacao-e-acessos/hld-do-modulo.md#10-auditoria-e-observabilidade) lista os nomes legados `usuarioBloqueado` e `usuarioDesbloqueado`, "a ser formalizada", com o idioma pendente. Esse conflito vai apontado no PR, e o HLD é atualizado na implementação (ver o plano).

**Alternativas**: *notificações de expiração de chave do Redis*, rejeitado porque nem todo Redis gerenciado as oferece e elas se perdem sem consumidor conectado. *Uma tarefa periódica que procura bloqueios vencidos*, rejeitado: acrescenta um processo agendado só para isso (princípio IX).

## R7. E-mail de aviso de bloqueio sem diferença de tempo entre conta existente e inexistente

**Decisão**: uma porta nova, `LoginLockoutEmailSender`, com remetente SMTP, modelo próprio sobre o `email_layout` atual e uma versão sem envio (*noop*). A escolha segue a mesma configuração dos demais e-mails (`PASSWORD_RESET_EMAIL_SENDER_BACKEND`, com *noop* proibido em produção). O envio:
- respeita a trava de 1 por hora, feita com `SET NX EX 3600` numa chave da impressão digital (FR-016), tomada em todo bloqueio, de conta existente ou não, para que a quinta falha faça o mesmo trabalho no Redis em qualquer caso;
- só acontece quando a trava foi tomada e a identidade pertence a usuário em situação que permite iniciar sessão (RN-AUTH-01: ativo, convidado ou cadastro pendente);
- roda depois que a resposta sai, em `BackgroundTasks` do FastAPI;
- quando falha, vai para o log técnico só com o tipo do erro, sem mudar a resposta nem desfazer o bloqueio.

O texto do e-mail vem da UX/UI, conforme a seção "Telas e estados" da spec. A Bee o entregou em 2026-12-09 no frame "EMAIL 03 · Bloqueio de login — Senha errada várias vezes", na página MODULO DE AUTENTICAÇÃO E ACESSOS do Figma, e a T021 trocou o texto provisório por ele.

**Motivo**: mandar o e-mail antes de responder deixaria a quinta tentativa mais lenta só para contas existentes, o que revelaria se a conta existe pelo tempo de resposta (FR-004, `RNF-SEG-07`). `BackgroundTasks` já vem com o FastAPI e não pede fila nem dependência nova (princípio IX).

**Alternativas**: *envio síncrono, como na recuperação de senha*, rejeitado pelo vazamento de tempo. *Fila gerenciada com um consumidor*, rejeitado por ser infraestrutura nova para um e-mail por hora no máximo por conta.

## R8. Origem real atrás do gateway sem aceitar cabeçalho forjado

**Decisão**: uma função única, `resolve_client_ip`, usada pelas chaves do limitador (`_client_ip` em `routes/auth.py`) e pelo IP da auditoria (`main.py`), e uma configuração nova, `TRUSTED_PROXY_CIDRS` (lista de redes, vazia por padrão). Quando o endereço que conectou está numa rede confiável e há `X-Forwarded-For`, a origem é o endereço mais à direita da lista que não está numa rede confiável. Nos demais casos, a origem é o endereço da conexão, e o cabeçalho é ignorado.
- **Na nuvem:** as redes confiáveis são as sub-redes privadas do balanceamento interno por onde o gateway de API chega aos serviços (TASK-INFRA-008 e TASK-INFRA-009).
- **No ambiente local:** o contêiner `gateway` (nginx) ganha IP fixo na rede do Compose, e só esse `/32` entra em `TRUSTED_PROXY_CIDRS`. O nginx já envia `X-Forwarded-For $proxy_add_x_forwarded_for`. Uma chamada direta à porta 8000 com o cabeçalho forjado chega por outro endereço, e o cabeçalho é ignorado (cenário 2 da história 2).

**Motivo**: pegar o primeiro endereço do `X-Forwarded-For` aceitaria o que o cliente escreveu. O endereço mais à direita que não é de proxy confiável é o único escrito por um salto confiável. Implementar na aplicação, em vez de depender do `--forwarded-allow-ips` do uvicorn, deixa o comportamento testável em teste de unidade e independente da versão do servidor.

**Alternativas**: *`--proxy-headers` e `--forwarded-allow-ips` do uvicorn*: viável, mas o suporte a faixas de rede e a regra de escolha mudaram entre versões, e o comportamento não fica coberto pelos testes do serviço. *Confiar sempre no cabeçalho*: rejeitado por FR-008.

## R9. Limite por origem no gateway de API

**Decisão** (Tech Lead, 2026-11-27; o valor é revisto pela medição em modo de contagem, tarefa que saiu desta spec com a história 3 e passou para a SPEC-041, DEC-120): uma regra de limite por taxa do WAF associado ao gateway de API de cada ambiente (TASK-INFRA-009), agregada pelo IP de origem. Ela vale para as rotas públicas de entrada da Auth API, as que não exigem token: `POST /api/v1/auth/login`, `/refresh`, `/password/forgot`, `/password/verify-code` e `/password/reset`.
- **Limite proposto:** 1.000 requisições por IP em 5 minutos. O valor fica em variável Terraform por ambiente (ADR-024), para mudar o limite de um ambiente sem afetar os outros (cenário 3 da história 3).
- **Resposta:** a resposta personalizada do WAF devolve HTTP 429 com `Retry-After: 300` e o mesmo corpo de `RateLimitExceeded` (`AUTH_RATE_LIMIT_EXCEEDED`), para que o cliente trate igual ao 429 da Auth API.
- **Implantação:** a regra entra em modo de contagem (*count*) em homologação, para medir o volume real por IP antes de passar a bloquear (*block*), e só passa a bloquear em produção depois dessa medição.

**Motivo**: o gateway de API não limita por IP em todos os provedores, e o WAF já está previsto ao lado dele (HLD geral, seção 5.2). Os 1.000 em 5 minutos cobrem a troca de turno de um hotel grande na mesma rede compartilhada: centenas de logins e renovações, cerca de 1 renovação por pessoa a cada 15 minutos. Ao mesmo tempo, recusam volume bruto de uma origem só, e a Auth API continua limitando por identidade (FR-011). As rotas autenticadas por JWT ficam fora da regra até haver dado de uso: um limite geral por IP nelas atingiria primeiro os hotéis atrás de uma rede só.

**Divergência a registrar no PR**: o ADR-009 fala em limite por "endereço IP e cliente". O contrato não tem cabeçalho que identifique o cliente, então a regra agrega só pelo IP, o que é mais restritivo, e o requisito do limite por origem registra isso (FR-009 desta spec até a DEC-120, hoje na SPEC-041). Agregar também pelo cliente exige um cabeçalho novo no contrato e fica para quando houver mais de um cliente.

**Alternativas**: *usage plan com chave de API embutida no app*: rejeitado, porque a chave dentro do app publicado não é segredo e não identifica a origem. *Limite no nginx local (`limit_req`)*: não adotado. O ambiente local não tem WAF (ADR-022), e a história 3 só é verificável nos ambientes na nuvem, conforme a premissa da spec.

## R10. Testes de integração com Redis real

**Decisão**: criar `services/auth-api/tests/integration/`, que ainda não existe, com testes dos scripts Lua do bloqueio contra um Redis real e descartável, apontado por `AUTH_TEST_REDIS_URL`. Sem a variável, os testes são pulados, no mesmo padrão do `ORG_TEST_POSTGRES_URL` do `org-api`. Os testes de unidade continuam com cliente falso, como `test_RedisRateLimiter.py`.

**Motivo**: o princípio VI exige teste de integração para integrações, e a atomicidade sob concorrência (SC-002) só é provada com o Redis de verdade.
