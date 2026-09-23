---
tipo: adr
status: em-revisao
identificador: ADR-005
decisao: proposto
modulo: autenticacao-e-acessos
area: arquitetura
atualizado_em: 2026-09-21
aprovado_por:
aprovado_em:
tags:
  - tipo/adr
  - status/em-revisao
  - decisao/proposto
  - modulo/autenticacao-e-acessos
  - area/arquitetura
---

# ADR-005 — Ciclo de vida dos tokens e sessões

| Campo | Valor |
|---|---|
| Status | Proposto |
| Data | 2026-09-21 |
| Decisores | PENDENTE |

> **PENDENTE:** definir os responsáveis pela decisão.

## Contexto

O HLD define autenticação própria com access tokens JWT de curta duração e refresh tokens controlados pelo servidor. O documento legado de requisitos do módulo propunha access token com 15 minutos, refresh token com 1 hora e vínculo com usuário e sessão, deixando em aberto rotação, vínculo com dispositivo, revogação e tratamento de comprometimento.

O documento legado `Protótipo de Alto Nível` (HLD do módulo, versão 1.0 de 05/03/2026) inclui uma atualização complementar que substitui aquela política e registra as decisões abaixo como formalizadas. Ele é considerado a referência mais recente do estado do backend, mas não há evidência de aprovação no repositório; por isso, o conteúdo está registrado como decisão proposta.

Essas escolhas afetam segurança, experiência, armazenamento de sessões, validação no API Gateway e nos serviços e capacidade de encerrar acessos.

## Decisão

### Decisão proposta

**Validades**

- Access token: 15 minutos (900 segundos).
- Refresh token: 1 dia (86400 segundos).
- Sessão: 1 hora (3600 segundos), independente da validade do refresh token.

**Access token**

- JWT assinado com HS256, validado em cada requisição protegida.
- Vinculado à sessão por `sessionId` ou claim equivalente.
- Claims mínimas: `sub`, `iat`, `exp` e, quando aplicáveis, `iss` e `aud`. A inclusão de `roles` e `perms` depende do [ADR-007](ADR-007-modelo-de-autorizacao.md).

**Refresh token**

- Valor opaco gerado por gerador criptograficamente seguro.
- Somente o hash é persistido, proposto como SHA-256 com pepper mantido em segredo gerenciado; o valor bruto nunca é salvo.
- Vinculado ao usuário e à sessão.
- Rotacionado a cada renovação bem-sucedida: o token atual é revogado ou substituído, um novo token é emitido e retornado, e `replacedByTokenId` rastreia a substituição quando o modelo suportar.
- O uso de um token já substituído é tratado como suspeita de comprometimento: a cadeia de tokens da sessão é revogada, a sessão é marcada como comprometida e um evento de segurança é registrado.

**Renovação**

- Ocorre como alternativa após expiração do access token ou HTTP 401 por token expirado, e não por temporizador.
- Exige refresh token válido, não expirado e não revogado, sessão ativa e dentro da validade e usuário em situação compatível.
- É negada quando a sessão estiver expirada, revogada ou comprometida, mesmo que o refresh token esteja dentro da validade.
- Não estende a validade da sessão.
- É protegida por limite de requisições em Redis, conforme `RNF-SEG-08` e o [ADR-009](ADR-009-redis-para-limite-de-requisicoes-e-cache.md).

**Confirmação de atividade**

- É uma operação separada da renovação.
- Estende a sessão por 1 hora a partir da confirmação, desde que a sessão ainda não tenha expirado.
- Não emite access token nem refresh token e não revoga ou substitui o refresh token atual.
- O temporizador exibido no cliente é apenas experiência de uso; o backend é a fonte de verdade.

### Itens ainda não decididos

> **PENDENTE:** aprovar a decisão proposta acima.

> **PENDENTE:** definir se haverá vínculo do refresh token com dispositivo e o escopo da revogação por usuário, sessão ou dispositivo.

> **PENDENTE:** definir a gestão e a rotação das chaves de assinatura. A fonte legada prevê RS256 ou ES256 com rotação automatizada apenas como evolução.

> **PENDENTE:** definir o comportamento quando perfil, permissões ou situação do usuário mudarem durante a sessão.

Enquanto o ADR não for aceito, os valores acima não devem ser tratados como contrato.

## Consequências

- A Auth API precisa persistir sessões e refresh tokens com situação, validade e rastreio da rotação.
- A renovação exige consulta ao banco em cada chamada; a validação do access token permanece local à assinatura.
- A rotação obriga o cliente a evitar renovações simultâneas com o mesmo refresh token, sob risco de falso positivo na detecção de reutilização.
- A separação entre renovação e confirmação de atividade permite auditar e testar cada operação isoladamente.
- A sessão limita o acesso contínuo sem confirmação a 1 hora, mesmo com refresh token válido por 1 dia.
- A assinatura simétrica HS256 exige que todos os verificadores compartilhem o mesmo segredo, o que deve ser considerado caso outros serviços validem o token.

## Alternativas consideradas

- **Refresh token de 1 hora sem rotação e com rotação somente após confirmação de atividade:** política anterior da fonte legada, substituída pela atualização complementar.
- **Renovação proativa por temporizador a cada 15 minutos:** descartada pela fonte legada; a renovação deve ocorrer somente como alternativa após expiração ou HTTP 401.
- **Assinatura assimétrica (RS256 ou ES256):** registrada pela fonte legada como evolução futura, não como alternativa rejeitada.

## Referências

- [HLD geral do SURA](../hld/hld-geral-sura.md)
- [HLD do módulo de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/hld-do-modulo.md)
- [Overview de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/README.md)
- [Requisitos funcionais de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/requisitos-funcionais.md)
- [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md)
- [Requisitos não funcionais de Autenticação e Acessos](../requisitos-nao-funcionais/autenticacao-e-acessos.md)
- [ADR-007 — Modelo de autorização](ADR-007-modelo-de-autorizacao.md)
- [ADR-009 — Redis para limite de requisições e cache](ADR-009-redis-para-limite-de-requisicoes-e-cache.md)

---

**Área:** [Arquitetura](../../00-governanca/areas/area-arquitetura.md) · **Módulo:** [Autenticação e Acessos](../../00-governanca/areas/modulo-autenticacao-e-acessos.md)
