---
tipo: adr
status: aprovado
identificador: ADR-025
decisao: aceito
modulo:
  - autenticacao-e-acessos
  - usuarios
area: arquitetura
atualizado_em: 2026-09-28
aprovado_por: Eduardo Kipper
aprovado_em: 2026-09-28
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - modulo/autenticacao-e-acessos
  - modulo/usuarios
  - area/arquitetura
---

# ADR-025 — Dados de usuário na autenticação

| Campo | Valor |
|---|---|
| Status | Aceito |
| Data | 2026-09-28 |
| Decisores | Eduardo Kipper |

## Contexto

A Auth API precisa de três dados do usuário: o e-mail, para localizá-lo no login; a situação, para aplicar `RN-AUTH-01` no login e `RN-AUTH-03` na renovação; e o hash da senha, para verificar a credencial. A [seção 4 do HLD do módulo de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/hld-do-modulo.md#4-dados-em-alto-nível) registra esses dados na entidade `User`, atribui os dados cadastrais ao módulo de Usuários e deixa em aberto se a Auth API os consulta por API ou mantém cópia local.

O [ADR-001](ADR-001-persistencia-por-microsservico.md) impede o acesso direto ao banco de outro serviço, e a [seção 6.1 do HLD geral do SURA](../hld/hld-geral-sura.md#61-dados-relacionais) exige origem e estratégia de atualização documentadas para todo dado replicado. O [ADR-016](ADR-016-mutacoes-colaboradores-servico-usuarios.md) já resolveu um caso equivalente para Estrutura Organizacional com consulta síncrona ao Serviço de Usuários, sem réplica, e rejeitou a réplica por evento porque a mensageria está fora da arquitetura inicial.

O [ADR-007](ADR-007-modelo-de-autorizacao.md) decide a propriedade de papéis e permissões, mas não trata dos dados de identidade, situação e senha.

## Decisão

### Credencial

O hash da senha, no formato definido pelo [ADR-006](ADR-006-protecao-e-armazenamento-de-senhas.md), é persistido **no banco da Auth API**, associado ao identificador do usuário no Serviço de Usuários. Somente a Auth API grava e verifica a credencial. O Serviço de Usuários não armazena nem recebe senhas.

### Identidade e situação

O e-mail e a situação do usuário pertencem ao **Serviço de Usuários**. A Auth API os obtém por **consulta síncrona** à API desse serviço:

- no login, para localizar o usuário pelo e-mail e verificar a situação (`RN-AUTH-01`);
- na renovação, para verificar a situação (`RN-AUTH-03`);
- na solicitação de redefinição de senha, para localizar o usuário pelo e-mail.

Nada é replicado no banco da Auth API, e o resultado da consulta **não é mantido em cache**. A chamada obedece à [seção 5.4 do HLD geral do SURA](../hld/hld-geral-sura.md#54-comunicação-entre-serviços): timeout obrigatório, retentativa por ser leitura idempotente e circuit breaker.

### Indisponibilidade

Quando o Serviço de Usuários não responder, o login, a renovação e a solicitação de redefinição de senha são negados com HTTP 503, em modo *fail closed*: nenhum token é emitido e nenhum código de redefinição é enviado. É o mesmo comportamento que o ADR-007 adota quando a autorização não pode ser resolvida.

Como a falha ocorre antes da localização do usuário, a resposta HTTP 503 da solicitação de redefinição não revela se o e-mail está cadastrado.

### Código de erro

A resposta HTTP 503 usa o código transversal **`SERVICE_UNAVAILABLE`**, acrescentado ao catálogo do [ADR-019](ADR-019-respostas-autorizacao.md) na classe Transversais. O código vale para qualquer dependência indisponível, inclusive a resolução de permissões do ADR-007, porque o cliente trata todas da mesma forma: informa a indisponibilidade e permite tentar de novo depois.

`AUTH_RATE_LIMIT_UNAVAILABLE` permanece como está no catálogo.

## Consequências

- O Serviço de Usuários passa a estar no caminho do login e da renovação, ao lado de Estrutura Organizacional, que já está no caminho do login pelo ADR-007. A disponibilidade e o monitoramento dele precisam ser compatíveis com essa posição;
- uma indisponibilidade do Serviço de Usuários impede novos logins e renovações em todo o SURA. É a escolha deliberada de negar em vez de autenticar sem verificar a situação;
- a alteração de e-mail ou de situação no Serviço de Usuários vale no login ou na renovação seguintes, sem defasagem de cache;
- a carga sobre o Serviço de Usuários é limitada: cada sessão gera uma consulta no login e no máximo uma a cada 15 minutos na renovação, conforme as validades do [ADR-005](ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md);
- o contrato do Serviço de Usuários precisa expor à Auth API a consulta por e-mail e por identificador, com a situação do usuário;
- enquanto o Serviço de Usuários não existir, a Auth API usa em desenvolvimento o mock de dependência gerado a partir desse contrato, conforme o [ADR-021](ADR-021-mocks-de-dependencias-entre-servicos.md). Como o mock não alcança homologação nem produção, a Auth API com esta decisão só é promovida a esses ambientes junto do Serviço de Usuários ou depois dele;
- o catálogo do ADR-019 e as [convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md) passam a incluir `SERVICE_UNAVAILABLE`, e o contrato de Autenticação e Acessos passa a declará-lo nas respostas HTTP 503 do login, da renovação, da solicitação de redefinição de senha e das operações que dependem da resolução de permissões;
- a senha nunca trafega para o Serviço de Usuários, e a regravação do hash no login, prevista no ADR-006, permanece uma escrita local da Auth API;
- a entidade `User` da seção 4 do HLD do módulo de Autenticação e Acessos passa a representar apenas a credencial mantida pela Auth API.

## Alternativas consideradas

Sobre a origem de e-mail e situação:

- **Cópia local sincronizada na Auth API:** rejeitada por exigir origem e estratégia de atualização documentadas, conforme a seção 6.1 do HLD geral, e porque, sem mensageria, a sincronização dependeria de chamadas do Serviço de Usuários ou de varredura periódica, com risco de a Auth API aceitar um usuário já inativado;
- **Cache curto no Redis:** rejeitado porque a inativação ou a troca de e-mail poderiam levar até o tempo de vida do cache para valer, e o ganho é pequeno diante de no máximo uma consulta a cada 15 minutos por sessão.

Sobre a credencial:

- **Hash da senha no Serviço de Usuários:** rejeitado por espalhar a credencial fora do serviço que a verifica, obrigar a Auth API a ler e regravar o hash por API a cada login e expor ao Serviço de Usuários um dado de segurança que ele não utiliza.

Sobre a indisponibilidade:

- **Manter a renovação sem verificar a situação:** rejeitada por descumprir `RN-AUTH-03`, que exige situação compatível para renovar;
- **Resposta neutra de sucesso na solicitação de redefinição:** rejeitada porque o usuário aguardaria um código que não foi enviado, sem saber que deve tentar de novo.

Sobre o código de erro:

- **`AUTH_USER_SERVICE_UNAVAILABLE`:** rejeitado por contrariar a regra do ADR-019, já que o cliente trata a falha como qualquer outra indisponibilidade, e por expor a topologia interna no contrato público;
- **Reutilizar `AUTH_RATE_LIMIT_UNAVAILABLE`:** rejeitada porque o nome passaria a indicar uma causa falsa.

## Critérios de revisão

Reavaliar a consulta síncrona se a latência do login ou a carga sobre o Serviço de Usuários tornarem necessária uma réplica ou um cache. Nesse caso, a origem e a estratégia de atualização precisarão ser documentadas conforme a seção 6.1 do HLD geral.

## Referências

- [ADR-001 — Persistência por microsserviço](ADR-001-persistencia-por-microsservico.md);
- [ADR-005 — Ciclo de vida dos tokens e sessões](ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md);
- [ADR-006 — Proteção e armazenamento de senhas](ADR-006-protecao-e-armazenamento-de-senhas.md);
- [ADR-007 — Modelo de autorização](ADR-007-modelo-de-autorizacao.md);
- [ADR-016 — Mutações de colaboradores no Serviço de Usuários](ADR-016-mutacoes-colaboradores-servico-usuarios.md);
- [ADR-019 — Respostas e erros de autorização](ADR-019-respostas-autorizacao.md);
- [ADR-021 — Mocks de dependências entre serviços](ADR-021-mocks-de-dependencias-entre-servicos.md);
- [HLD geral do SURA](../hld/hld-geral-sura.md), seções 5.4 e 6.1;
- [HLD do módulo de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/hld-do-modulo.md), seção 4;
- [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md), `RN-AUTH-01` e `RN-AUTH-03`.
