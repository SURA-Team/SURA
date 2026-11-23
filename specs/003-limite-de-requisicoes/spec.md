# Especificação da funcionalidade: Limite de requisições entre gateway e Auth API

**Branch da spec**: `docs/SPEC-003-limite-de-requisicoes`

**Tarefa no Suricato**: SPEC-003 — Limite de requisições entre gateway e Auth API

**Criada em**: 2026-11-23

**Entrada**: descrição de quem pediu: "Limite de requisições entre gateway e Auth API. Use o número 003 e o nome curto `limite-de-requisicoes` (pasta specs/003-limite-de-requisicoes/). Use como base as Tasks TASK-AUTH-022 (docs/09-tasks/) e as decisões já registradas no acervo. Descreva só o que ainda falta fazer, sem repetir o que já está entregue."

## Referências do acervo

Esta spec descreve só o que ainda falta. O comportamento já entregue está nos documentos abaixo e não é repetido aqui.

- [ADR-009 — Redis para limite de requisições e cache](../../docs/02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md): divisão do limite entre gateway (volume por origem) e Auth API (por identidade e por operação sensível) e modo *fail closed* (HTTP 503 com `AUTH_RATE_LIMIT_UNAVAILABLE`).
- [FEAT-AUTH-007 — Limite de requisições nas rotas de autenticação](../../docs/03-modulos/autenticacao-e-acessos/features/feat-auth-007-limite-de-requisicoes-nas-rotas-de-autenticacao.md): o que a Auth API já faz hoje (limite por rota, contadores compartilhados, HTTP 429 com `AUTH_RATE_LIMIT_EXCEEDED` e `Retry-After`, *fail closed*, limites configuráveis por ambiente). Os "Ajustes necessários" 1 e 2 e as duas pendências dessa Feature Spec são o ponto de partida desta spec.
- [FEAT-AUTH-001 — Login por e-mail e senha](../../docs/03-modulos/autenticacao-e-acessos/features/feat-auth-001-login-por-email-e-senha.md), [RF-AUTH-06](../../docs/03-modulos/autenticacao-e-acessos/requisitos-funcionais.md), [RN-AUTH-14 e RN-AUTH-15](../../docs/03-modulos/autenticacao-e-acessos/regras-de-negocio.md): bloqueio por tentativas inválidas, ainda não implementado e com valores pendentes.
- [ADR-005 — Ciclo de vida dos tokens e sessões](../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md), quanto ao limite da renovação.
- [ADR-014 — Recuperação de senha com código de seis dígitos](../../docs/02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md): o esgotamento das tentativas do código (HTTP 400, `PASSWORD_CODE_ATTEMPTS_EXCEEDED`) é distinto do excesso de requisições (HTTP 429).
- [Requisitos não funcionais de Autenticação e Acessos](../../docs/02-arquitetura/requisitos-nao-funcionais/autenticacao-e-acessos.md): `RNF-SEG-08`, `RNF-SEG-10` e `RNF-LGPD-01`.
- [Contrato OpenAPI de Autenticação e Acessos](../../docs/04-contratos/openapi/autenticacao-e-acessos.openapi.yaml): respostas `RateLimitExceeded` e `RateLimiterUnavailable` já registradas.
- [TASK-AUTH-022](../../docs/09-tasks/backend/task-auth-022-dividir-limite-de-requisicoes.md), substituída por esta spec, e as Tasks de infraestrutura que esta spec consome: [TASK-INFRA-002](../../docs/09-tasks/infraestrutura/task-infra-002-provisionar-elasticache-serverless.md), [TASK-INFRA-003](../../docs/09-tasks/infraestrutura/task-infra-003-compor-o-ambiente-de-desenvolvimento-local.md) e [TASK-INFRA-009](../../docs/09-tasks/infraestrutura/task-infra-009-provisionar-api-gateway-e-waf.md).

## Telas e estados

Esta funcionalidade não cria nem altera tela: não há frame do Figma a apontar. Ela muda o que a Auth API e o gateway respondem quando o volume é excessivo, e as telas de login, renovação e recuperação de senha já tratam as respostas de limite excedido e de serviço indisponível, conforme o contrato. Qualquer mudança de mensagem ou de estado nessas telas é decisão da UX/UI e fica fora desta spec.

## Cenários de usuário e testes *(obrigatório)*

### História de usuário 1 - Bloquear tentativas inválidas por identidade (Prioridade: P1)

Quem administra a segurança do SURA precisa que uma conta não possa ser alvo de tentativas de senha em série. Depois de um número de tentativas inválidas consecutivas para a mesma identidade, novas tentativas de login são recusadas por um tempo limitado, qualquer que seja a instância da Auth API que atenda e qualquer que seja a origem da requisição. Hoje só existe limite de volume por rota; o bloqueio por identidade (RF-AUTH-06, RN-AUTH-14 e RN-AUTH-15) não existe.

**Por que esta prioridade**: é a única parte do ADR-009 que o gateway não consegue cumprir (ele não enxerga a identidade) e que ainda não foi entregue; sem ela, uma senha pode ser adivinhada a partir de várias origens.

**Teste independente**: pode ser testada por completo repetindo logins inválidos para a mesma identidade, alternando as instâncias da Auth API, e conferindo que o bloqueio começa no limite e termina ao fim da duração.

**Cenários de aceite**:

1. **Dado** uma identidade com tentativas inválidas consecutivas abaixo do limite, **quando** ela tenta novamente com credenciais inválidas, **então** a tentativa é contada e a resposta segue sendo a de credenciais inválidas.
2. **Dado** uma identidade que atingiu o limite de tentativas inválidas, **quando** ela tenta fazer login, mesmo com a senha correta, **então** a resposta é HTTP 429 com `AUTH_RATE_LIMIT_EXCEEDED`, sem verificar a credencial.
3. **Dado** duas instâncias da Auth API em execução, **quando** as tentativas inválidas da mesma identidade se alternam entre as instâncias, **então** o bloqueio começa no mesmo número de tentativas que começaria com uma instância só.
4. **Dado** uma identidade bloqueada, **quando** a duração do bloqueio termina, **então** ela volta a conseguir fazer login e a contagem recomeça.
5. **Dado** uma identidade que não existe, **quando** o limite de tentativas é atingido para o e-mail informado, **então** a resposta é idêntica à de uma identidade existente, sem revelar se a conta existe.
6. **Dado** uma identidade com tentativas inválidas abaixo do limite, **quando** ela faz login com sucesso, **então** a contagem de tentativas inválidas é zerada.

---

### História de usuário 2 - Respeitar a origem real e proteger dado pessoal nos contadores (Prioridade: P2)

Quem opera o SURA precisa que o limite por origem funcione atrás do API Gateway e que os contadores guardados no armazenamento compartilhado não contenham dado pessoal em claro. Hoje a Auth API considera como origem apenas o endereço que a conecta diretamente, o que, atrás do gateway, faria todas as requisições parecerem vir da mesma origem, e a chave do limite de login contém o e-mail em claro.

**Por que esta prioridade**: sem isso, o limite por origem na Auth API vira um limite global assim que o gateway entra na frente, e o e-mail em claro no armazenamento compartilhado contraria `RNF-LGPD-01`. Corrige os ajustes 1 e 2 que o FEAT-AUTH-007 já registra.

**Teste independente**: pode ser testada enviando requisições de duas origens distintas pelo gateway e conferindo que o limite de uma não afeta a outra, e inspecionando as chaves guardadas para conferir que nenhuma contém e-mail, token ou senha em claro.

**Cenários de aceite**:

1. **Dado** o gateway à frente da Auth API, **quando** duas origens distintas fazem requisições, **então** o limite por origem é contado separadamente para cada uma.
2. **Dado** uma requisição que não passou pelo gateway, **quando** ela chega à Auth API com informação de origem declarada pelo cliente, **então** essa informação não é aceita como origem e o limite usa a origem que a conectou.
3. **Dado** qualquer rota protegida por limite, **quando** os contadores são gravados, **então** nenhuma chave contém e-mail, token ou senha em claro, inclusive a do login.

---

### História de usuário 3 - Limitar por origem no API Gateway (Prioridade: P3)

Quem opera o SURA precisa que o volume bruto por origem seja recusado no gateway, antes de alcançar a Auth API, como o ADR-009 determina. A Auth API deixa de ser a primeira barreira contra volume e passa a limitar só por identidade e por operação sensível.

**Por que esta prioridade**: depende do API Gateway e do WAF de cada ambiente (TASK-INFRA-009) e do Redis (TASK-INFRA-002); só pode ser entregue e verificada nos ambientes AWS quando eles existirem.

**Teste independente**: pode ser testada, em cada ambiente com gateway, gerando volume acima do limite de uma única origem e conferindo que as requisições excedentes são recusadas no gateway e não chegam à Auth API.

**Cenários de aceite**:

1. **Dado** um ambiente com o gateway provisionado, **quando** uma única origem excede o limite por origem, **então** o gateway recusa as requisições excedentes e a Auth API não as recebe.
2. **Dado** o limite por origem do gateway, **quando** ele é aplicado, **então** não depende de identidade, e-mail ou token.
3. **Dado** ambientes distintos, **quando** o limite de um deles é alterado, **então** os demais não são afetados.

---

### História de usuário 4 - Confirmar o comportamento com várias instâncias e com o Redis indisponível (Prioridade: P3)

Quem valida a entrega precisa de evidência, nos ambientes onde o Redis e a Auth API existem, de que os contadores são compartilhados entre instâncias e de que a indisponibilidade do Redis impede a operação em vez de liberá-la. O comportamento já foi entregue e está descrito no FEAT-AUTH-007; falta a verificação ponta a ponta com duas instâncias e a conferência nos ambientes AWS.

**Por que esta prioridade**: o comportamento existe; falta provar que continua válido com o bloqueio por identidade e com o gateway à frente.

**Teste independente**: pode ser testada com duas instâncias da Auth API e o Redis derrubado e restaurado.

**Cenários de aceite**:

1. **Dado** duas instâncias em execução, **quando** o contador de uma rota é alimentado alternando entre elas, **então** ele é compartilhado e não reinicia ao trocar de instância.
2. **Dado** o Redis indisponível, **quando** chega uma requisição a uma rota protegida (inclusive o login com bloqueio por identidade), **então** a resposta é HTTP 503 com `AUTH_RATE_LIMIT_UNAVAILABLE` e a operação não é executada.
3. **Dado** o esgotamento das tentativas do código de recuperação, **quando** ele ocorre, **então** a resposta é HTTP 400 com `PASSWORD_CODE_ATTEMPTS_EXCEEDED`, distinta do HTTP 429 da rota.

---

### Casos de borda

- Uma pessoa legítima é bloqueada porque terceiros erraram a senha da conta dela de propósito (bloqueio usado para negar acesso): o tratamento depende da decisão pendente em FR-014.
- O limite é atingido no mesmo instante por requisições simultâneas em instâncias diferentes: a contagem não pode permitir mais tentativas do que o limite.
- A identidade é informada com variações de maiúsculas, minúsculas ou espaços nas pontas: todas contam como a mesma identidade.
- O bloqueio termina enquanto o Redis está indisponível: a operação segue impedida (HTTP 503) até o Redis voltar.
- Requisição que chega à Auth API sem informação de origem confiável: usa a origem da conexão e nunca deixa de ser limitada.
- Rotas sem limite hoje (identidade do usuário autenticado, logout e verificação de disponibilidade) continuam sem limite, salvo decisão em contrário.

## Requisitos *(obrigatório)*

### Requisitos funcionais

- **FR-001**: O sistema DEVE bloquear novas tentativas de login de uma identidade depois de tentativas inválidas consecutivas, conforme RF-AUTH-06, RN-AUTH-14 e RN-AUTH-15, por uma duração limitada [NEEDS CLARIFICATION: qual é o número de tentativas inválidas consecutivas que bloqueia a identidade, como a contagem é feita (janela, zeramento), qual é a duração do bloqueio e como a identidade se recupera? A proposta legada, ainda não validada, é 5 tentativas e 5 minutos (RN-AUTH-14 e RN-AUTH-15)]
- **FR-002**: O bloqueio e a contagem de tentativas DEVEM ser compartilhados entre todas as instâncias da Auth API; nenhuma instância mantém contagem própria.
- **FR-003**: Com o bloqueio ativo, o sistema DEVE recusar o login com HTTP 429 e `AUTH_RATE_LIMIT_EXCEEDED` sem verificar a credencial e sem alterar sessão, token ou senha.
- **FR-004**: A resposta de um login bloqueado ou com credenciais inválidas NÃO DEVE revelar se a conta existe.
- **FR-005**: Um login bem-sucedido DEVE zerar a contagem de tentativas inválidas da identidade.
- **FR-006**: Quando o armazenamento dos contadores estiver indisponível, o sistema DEVE impedir a operação protegida com HTTP 503 e `AUTH_RATE_LIMIT_UNAVAILABLE`, e NUNCA permiti-la sem contagem, inclusive no bloqueio por identidade.
- **FR-007**: Nenhuma chave de contador DEVE conter e-mail, token ou senha em claro, e a chave do login DEVE passar a seguir o mesmo tratamento já dado à solicitação de redefinição de senha (`RNF-LGPD-01`).
- **FR-008**: A Auth API DEVE identificar a origem da requisição pelo endereço do cliente informado pelo gateway quando a requisição passar por ele, e NÃO DEVE aceitar origem declarada por um cliente que não passou pelo gateway.
- **FR-009**: O API Gateway de cada ambiente DEVE aplicar o limite de volume por origem (endereço e cliente), sem depender de identidade, e DEVE recusar o excesso antes de alcançar a Auth API.
- **FR-010**: Os limites e as janelas de cada rota protegida da Auth API (login, renovação, solicitação, verificação e conclusão da redefinição de senha) e do limite por origem do gateway DEVEM ser aprovados e registrados no acervo, e DEVEM continuar configuráveis por ambiente sem alteração de código.
- **FR-011**: Os valores aprovados em FR-010 DEVEM ser [NEEDS CLARIFICATION: quais são os limites e as janelas aprovados para cada rota da Auth API e para o limite por origem do gateway? Os valores atuais (por exemplo, login: 5 em 60 segundos; renovação: 30 por origem e 10 por token em 60 segundos; redefinição de senha: 5 em 300 segundos) são padrões da implementação e não constam de requisito, regra ou ADR aprovado]
- **FR-012**: O contrato de Autenticação e Acessos DEVE refletir qualquer resposta nova ou valor de `Retry-After` que o bloqueio por identidade acrescentar, no PR da spec e do plano, antes da implementação.
- **FR-013**: O esgotamento das tentativas do código de recuperação DEVE continuar sendo HTTP 400 com `PASSWORD_CODE_ATTEMPTS_EXCEEDED`, distinto do HTTP 429 da rota (ADR-014).
- **FR-014**: O bloqueio de uma identidade DEVE gerar o registro de auditoria definido para o módulo, sem gravar senha nem e-mail em claro, e DEVE tratar o risco de terceiros bloquearem a conta de propósito [NEEDS CLARIFICATION: além do bloqueio temporário, a pessoa bloqueada deve ser avisada (por exemplo, por e-mail), um administrador pode desbloquear manualmente, e o bloqueio deve levar em conta a origem para que tentativas de terceiros não bloqueiem a pessoa legítima?]

### Entidades principais

- **Contador de limite**: quantidade de requisições ou tentativas numa janela, por rota e por chave (origem ou identidade protegida). Vive só no armazenamento compartilhado e nunca em claro.
- **Bloqueio por identidade**: estado temporário de uma identidade que atingiu o limite de tentativas inválidas, com início, duração e forma de término.
- **Origem**: endereço do cliente que fez a requisição, conforme informado pelo gateway.

## Critérios de sucesso *(obrigatório)*

### Resultados mensuráveis

- **SC-001**: 100% das tentativas de login de uma identidade bloqueada são recusadas durante o bloqueio, qualquer que seja a instância e a origem.
- **SC-002**: O número de tentativas inválidas aceitas antes do bloqueio é o mesmo com uma ou com duas instâncias da Auth API (desvio zero).
- **SC-003**: 100% das requisições a uma rota protegida, com o armazenamento dos contadores indisponível, são impedidas, e nenhuma é executada sem contagem.
- **SC-004**: Em inspeção dos contadores gravados, 0 chaves contêm e-mail, token ou senha em claro.
- **SC-005**: Atrás do gateway, o limite de uma origem não reduz a capacidade de outra: requisições de origens diferentes dentro do limite de cada uma são todas aceitas.
- **SC-006**: Em cada ambiente com gateway, o volume acima do limite por origem é recusado antes de alcançar a Auth API (0 requisições excedentes registradas na Auth API).

## Premissas

- O Redis de cada ambiente (TASK-INFRA-002), o ambiente local com Redis (TASK-INFRA-003) e o API Gateway com WAF de cada ambiente (TASK-INFRA-009) são entregues por essas Tasks; esta spec os consome. Os cenários que dependem dos ambientes AWS só são verificáveis depois delas.
- A divisão de responsabilidades (gateway por origem; Auth API por identidade e operação sensível), o modo *fail closed*, o HTTP 429 com `AUTH_RATE_LIMIT_EXCEEDED` e o HTTP 503 com `AUTH_RATE_LIMIT_UNAVAILABLE` já estão decididos no ADR-009 e no contrato e não são rediscutidos aqui.
- O bloqueio por identidade usa a mesma resposta HTTP 429 com `AUTH_RATE_LIMIT_EXCEEDED` dos demais limites; se for preciso um código distinto, isso é decisão do plano e do contrato.
- O que o FEAT-AUTH-007 já entrega (limite por rota, `Retry-After`, limite avaliado antes da credencial, limites configuráveis por ambiente) não é refeito: esta spec só o preserva e o verifica com o bloqueio por identidade e com o gateway.
- As regras de limite de reenvio da recuperação de senha, já fixadas pelo ADR-014, e o cache de autorização (TASK-AUTH-018) ficam fora desta spec.
- Nenhuma tela é criada ou alterada por esta funcionalidade.
