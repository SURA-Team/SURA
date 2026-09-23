---
tipo: feature
status: em-revisao
identificador: FEAT-AUTH-004
modulo: autenticacao-e-acessos
area: produto
atualizado_em: 2026-09-23
aprovado_por:
aprovado_em:
tags:
  - tipo/feature
  - status/em-revisao
  - modulo/autenticacao-e-acessos
  - area/produto
---

# FEAT-AUTH-004 — Encerramento da sessão autenticada

## Controle do documento

| Campo | Valor |
| --- | --- |
| Status | Em revisão |
| Data da revisão | 2026-09-23 |
| Situação da implementação | Implementada com ajustes pendentes |
| Fonte da implementação | `services/auth-api` no repositório `SURA`, rota `POST /auth/logout` |
| Fonte do comportamento esperado | [Contrato OpenAPI de Autenticação e Acessos](../../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), operação `logout` |

Os nomes de campo citados neste documento seguem o contrato OpenAPI publicado. A implementação atual usa outra convenção de nomes e ainda não possui Task registrada para o ajuste.

## Objetivo

Permitir que o usuário encerre a sessão em uso, impedindo novas renovações vinculadas a ela.

## Atores

- Usuário autenticado.
- Serviço de Autenticação e Acessos.

## Pré-condições

- A requisição apresenta um access token válido, vinculado a uma sessão ativa.

## Fluxo principal

1. O usuário solicita o encerramento da sessão.
2. O sistema valida o access token e identifica a sessão correspondente.
3. O sistema marca a sessão como encerrada por logout.
4. O sistema revoga todos os refresh tokens dessa sessão.
5. O sistema registra os eventos de auditoria do encerramento da sessão e do logout (`RN-AUTH-25`).
6. O sistema confirma o encerramento, informando a sessão encerrada.

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| Access token ausente, inválido ou expirado | Falha de autenticação, sem encerrar sessão |
| Sessão não encontrada ou pertencente a outro usuário | Falha neutra de logout |
| Sessão já expirada | Falha neutra de logout; a sessão é marcada como expirada |
| Sessão já encerrada, revogada ou comprometida | Falha neutra de logout |

O encerramento alcança apenas a sessão em uso. As demais sessões do mesmo usuário permanecem ativas.

## Regras relacionadas

- `RN-AUTH-05` — Invalidação da sessão no logout.
- `RN-AUTH-25` — Registro de cada logout processado.

Requisitos: `RF-AUTH-05` e `RF-AUTH-20`.

## Estados e validações

| Elemento | Comportamento |
| --- | --- |
| Sessão | Passa ao estado encerrado por logout, com instante e motivo do encerramento |
| Refresh tokens da sessão | Revogados |
| Demais sessões do usuário | Não são afetadas |
| Access token já emitido | Deixa de ser aceito porque a sessão vinculada não está mais ativa |

## Critérios de aceite

- [ ] Um logout válido retorna HTTP 200 confirmando o encerramento e o identificador da sessão encerrada.
- [ ] Após o logout, uma consulta ao usuário autenticado com o mesmo access token retorna HTTP 401.
- [ ] Após o logout, uma renovação com o refresh token da sessão encerrada retorna HTTP 401.
- [ ] Após o logout, uma confirmação de atividade da sessão encerrada retorna HTTP 401.
- [ ] Uma segunda solicitação de logout para a mesma sessão retorna HTTP 401.
- [ ] O logout de uma sessão não encerra as demais sessões ativas do mesmo usuário.
- [ ] Cada logout processado, com sucesso ou falha, gera evento de auditoria.

## Ajustes necessários

| # | Ajuste | Motivo | Task |
| --- | --- | --- | --- |
| 1 | Os nomes dos campos do payload não seguem a convenção do contrato | Divergência de convenção entre implementação e contrato publicado | Não registrada |

A operação não possui limite de requisições. Como ela exige access token válido e atua somente sobre a própria sessão, a ausência não foi tratada como ajuste; o tema permanece registrado como pendência.

## Referências

- [Contrato OpenAPI de Autenticação e Acessos](../../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), operação `logout`
- [HLD do módulo de Autenticação e Acessos, seção 6.4](../hld-do-modulo.md#64-logout)
- [FEAT-AUTH-005 — Identidade do usuário autenticado](feat-auth-005-identidade-do-usuario-autenticado.md)

## Pendências

> **PENDENTE:** definir no contrato de eventos como o resultado da invalidação da sessão será representado no evento de logout, conforme a pendência registrada em [Regras de negócio de Autenticação e Acessos](../regras-de-negocio.md).

> **PENDENTE:** confirmar se o logout deve permanecer sem limite de requisições, já que as demais operações sensíveis do módulo o aplicam.

> **PENDENTE:** confirmar se o SURA precisará de encerramento de todas as sessões do usuário. O [HLD do módulo de Autenticação e Acessos](../hld-do-modulo.md) trata a gestão avançada de sessões como evolução prevista, sem aprovação.

---

**Área:** [Produto](../../../00-governanca/areas/area-produto.md) · **Módulo:** [Autenticação e Acessos](../../../00-governanca/areas/modulo-autenticacao-e-acessos.md)
