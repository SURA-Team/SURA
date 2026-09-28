---
tipo: feature
status: aprovado
identificador: FEAT-AUTH-008
modulo: autenticacao-e-acessos
area: produto
atualizado_em: 2026-09-27
aprovado_por: Guilherme Fischer
aprovado_em: 2026-09-27
tags:
  - tipo/feature
  - status/aprovado
  - modulo/autenticacao-e-acessos
  - area/produto
---

# FEAT-AUTH-008 — Auditoria dos eventos de autenticação

## Controle do documento

| Campo | Valor |
| --- | --- |
| Status | Em revisão |
| Data da revisão | 2026-09-23 |
| Situação da implementação | Implementada parcialmente |
| Fonte da implementação | `services/auth-api` no repositório `SURA`, eventos emitidos pelo serviço de autenticação |
| Fonte do comportamento esperado | [Regras de negócio de Autenticação e Acessos](../regras-de-negocio.md) e [seção 10 do HLD do módulo de Autenticação e Acessos](../hld-do-modulo.md#10-auditoria-e-observabilidade) |

## Objetivo

Registrar, de forma estruturada e sem dados sensíveis, os eventos relevantes de autenticação, sessão, token e senha, permitindo apurar o que ocorreu sem expor credenciais.

## Atores

- Serviço de Autenticação e Acessos, como produtor dos eventos.
- Equipes de segurança, suporte e operação, como consumidoras.

## Pré-condições

- O destino dos eventos de auditoria está configurado.

## Fluxo principal

1. Uma operação de autenticação, sessão ou senha é processada.
2. O sistema monta o evento com tipo, instante, resultado e os identificadores disponíveis de usuário, sessão e refresh token.
3. O sistema remove dos metadados os campos sensíveis antes de gravar.
4. O sistema grava o evento.
5. Uma falha ao gravar o evento não interrompe nem altera o resultado da operação em andamento.

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| Falha de credencial | Evento de falha registrado com o motivo detalhado, enquanto a resposta ao cliente permanece neutra |
| Falha ao gravar o evento | A operação principal conclui normalmente |
| Metadado com campo sensível | O campo é descartado antes da gravação |

## Regras relacionadas

- `RN-AUTH-16` — Registro de cada tentativa de login.
- `RN-AUTH-20` a `RN-AUTH-23` — Auditoria das operações de senha.
- `RN-AUTH-24`, `RN-AUTH-25` e `RN-AUTH-26` — Auditoria de emissão, logout e renovação.
- `RN-AUTH-28` e `RN-AUTH-29` — Registro e classificação do acesso negado.

Requisitos: `RF-AUTH-10` e `RF-AUTH-14` a `RF-AUTH-21`.

`RN-AUTH-37` e `RF-AUTH-25`, relativos à auditoria da confirmação de atividade, foram descontinuados pelo [ADR-005](../../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md).

## Estados e validações

Eventos emitidos hoje pela implementação:

| Grupo | Eventos |
| --- | --- |
| Login | `LoginSucceeded`, `LoginFailed` |
| Sessão | `SessionCreated`, `SessionActivityConfirmed`, `SessionExpired`, `SessionLoggedOut`, `SessionRevoked`, `SessionCompromised` |
| Renovação | `TokenRefreshSucceeded`, `TokenRefreshDenied`, `RefreshTokenRotated`, `RefreshTokenReuseDetected` |
| Logout | `LogoutSucceeded`, `LogoutFailed` |
| Acesso | `AccessTokenValidationFailed` |
| Senha | `PasswordResetRequested`, `PasswordResetRequestDenied`, `PasswordResetTokenCreated`, `PasswordResetSucceeded`, `PasswordResetDenied` |

`SessionActivityConfirmed` foi descontinuado pelo ADR-005 junto com a confirmação de atividade; sua remoção da implementação está na [TASK-AUTH-015](../../../09-tasks/backend/task-auth-015-sessao-deslizante.md).

Campos do evento: identificador do evento, tipo, instante, identificador do usuário, identificador da sessão, identificador do refresh token, motivo, resultado e metadados.

Nenhum evento contém senha, token bruto, hash de token, cabeçalho de autorização, cookie ou credencial de infraestrutura.

## Critérios de aceite

- [ ] Toda tentativa de login, bem-sucedida ou não, gera um evento.
- [ ] Toda tentativa de renovação, bem-sucedida ou não, gera um evento.
- [ ] Todo logout processado, com sucesso ou falha, gera um evento.
- [ ] Toda solicitação, conclusão e falha de redefinição de senha gera um evento.
- [ ] Nenhum evento registrado contém senha, token bruto ou hash de token.
- [ ] Uma falha ao gravar o evento não altera a resposta da operação auditada.
- [ ] Cada evento permite identificar usuário e sessão quando essa informação estiver disponível na operação.

## Ajustes necessários

| # | Ajuste | Motivo | Task |
| --- | --- | --- | --- |
| 1 | O tipo de evento de falha na validação do access token existe, mas não é emitido em nenhum fluxo | `RN-AUTH-28` e `RN-AUTH-29` exigem registrar e classificar o acesso negado | Não registrada |
| 2 | Não há evento de bloqueio nem de desbloqueio por tentativas inválidas | `RF-AUTH-11`, `RF-AUTH-12`, `RN-AUTH-17` e `RN-AUTH-18` dependem do bloqueio, ainda não implementado | Não registrada |
| 3 | Não há notificação ao suporte para bloqueio nem para excesso de acessos negados | `RF-AUTH-13` e `RF-AUTH-22` não estão atendidos | Não transformado em task: canal, destinatários e limite ainda pendentes em [Regras de negócio de Autenticação e Acessos](../regras-de-negocio.md) |
| 4 | A nomenclatura dos eventos emitidos não corresponde à nomenclatura registrada na [seção 10 do HLD do módulo de Autenticação e Acessos](../hld-do-modulo.md#10-auditoria-e-observabilidade), que mistura nomes em português e em inglês | Sem contrato de eventos publicado, consumidores não têm fonte estável | Não registrada |

## Referências

- [Regras de negócio de Autenticação e Acessos](../regras-de-negocio.md)
- [HLD do módulo de Autenticação e Acessos, seção 10](../hld-do-modulo.md#10-auditoria-e-observabilidade)
- [ADR-008 — Retenção e integridade da auditoria](../../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md) (status: Aceito)
- [FEAT-AUTH-005 — Identidade do usuário autenticado](feat-auth-005-identidade-do-usuario-autenticado.md)

## Pendências

> **PENDENTE:** publicar o contrato de eventos de auditoria e unificar a nomenclatura, conforme a pendência da [seção 10 do HLD do módulo de Autenticação e Acessos](../hld-do-modulo.md#10-auditoria-e-observabilidade).

O [ADR-008](../../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md) define retenção de cinco anos para eventos de segurança e alterações de cadastro, 90 dias para logs técnicos e arquivamento de longo prazo no Amazon S3 com Object Lock em modo *compliance*.

> **PENDENTE:** confirmar o canal, os destinatários e o conteúdo mínimo das notificações ao suporte exigidas por `RF-AUTH-13` e `RF-AUTH-22`.

> **PENDENTE:** definir se os eventos devem conter origem, agente do cliente e identificador de correlação, citados na [seção 10 do HLD do módulo de Autenticação e Acessos](../hld-do-modulo.md#10-auditoria-e-observabilidade) e ausentes da implementação atual.

---

**Área:** [Produto](../../../00-governanca/areas/area-produto.md) · **Módulo:** [Autenticação e Acessos](../../../00-governanca/areas/modulo-autenticacao-e-acessos.md)
