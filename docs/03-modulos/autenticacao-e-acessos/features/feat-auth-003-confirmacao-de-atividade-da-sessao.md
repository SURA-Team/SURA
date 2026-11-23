---
tipo: feature
status: obsoleto
identificador: FEAT-AUTH-003
modulo: autenticacao-e-acessos
area: produto
atualizado_em: 2026-09-27
aprovado_por: Eduardo Kipper
aprovado_em: 2026-09-27
tags:
  - tipo/feature
  - status/obsoleto
  - modulo/autenticacao-e-acessos
  - area/produto
---

# FEAT-AUTH-003 — Confirmação de atividade da sessão

> **Obsoleta.** Esta feature foi descontinuada pelo [ADR-005 — Ciclo de vida dos tokens e sessões](../../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md): a sessão passa a ser deslizante, renovada pelo uso, e não existe mais confirmação de atividade. O documento é mantido apenas por histórico e não vale como especificação. O identificador `FEAT-AUTH-003` não deve ser reutilizado.

## Controle do documento

| Campo | Valor |
| --- | --- |
| Status | Obsoleto |
| Data da revisão | 2026-09-27 |
| Situação da implementação | Implementada com ajustes pendentes |
| Fonte da implementação | `services/auth-api` no repositório `SURA`, rota `POST /auth/session/confirm-activity` |
| Fonte do comportamento esperado | [Contrato OpenAPI de Autenticação e Acessos](../../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), operação `confirmSessionActivity` |

Os nomes de campo citados neste documento seguem o contrato OpenAPI publicado. A implementação atual usa outra convenção de nomes e ainda não possui Task registrada para o ajuste.

## Objetivo

Permitir que o usuário confirme explicitamente que continua ativo, estendendo a validade da sessão sem emitir, rotacionar ou revogar tokens.

## Atores

- Usuário com sessão ativa.
- Serviço de Autenticação e Acessos.

## Pré-condições

- A sessão existe, está ativa e ainda não expirou (`RN-AUTH-35`).
- O cliente detém o refresh token atual da sessão, usado apenas para identificá-la e autorizá-la.

## Fluxo principal

1. O cliente exibe a solicitação de confirmação a partir do instante indicado pela janela da sessão (`RN-AUTH-36`).
2. O usuário confirma que continua ativo.
3. O sistema aplica o limite de requisições da operação.
4. O sistema identifica a sessão a partir do refresh token apresentado e confere o vínculo entre token, usuário e sessão.
5. O sistema verifica se a sessão existe, está ativa e não expirou.
6. O sistema estende a expiração da sessão a partir do instante da confirmação e reposiciona a janela de solicitação (`RN-AUTH-34`).
7. O sistema registra o evento de auditoria da confirmação (`RN-AUTH-37`).
8. O sistema devolve a nova janela da sessão, sem tokens.

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| Sessão já expirada | Confirmação negada; a sessão não é estendida |
| Sessão encerrada, revogada ou comprometida | Confirmação negada |
| Refresh token inválido, expirado, revogado ou já substituído | Confirmação negada, sem acionar a detecção de reuso |
| Sessão pertencente a outro usuário | Confirmação negada |
| Usuário não confirma dentro da janela | A sessão expira normalmente |
| Limite de requisições excedido | Bloqueio temporário; a sessão não é estendida |
| Limitador de requisições indisponível | Operação impedida |

## Regras relacionadas

- `RN-AUTH-34` — Extensão da sessão por confirmação de atividade.
- `RN-AUTH-35` — Confirmação negada após expiração.
- `RN-AUTH-36` — Solicitação de confirmação antes do término.
- `RN-AUTH-37` — Registro da solicitação e da confirmação.

Requisitos: `RF-AUTH-23` e `RF-AUTH-25`.

## Estados e validações

| Elemento | Comportamento |
| --- | --- |
| Expiração da sessão | Recalculada a partir do instante da confirmação |
| Janela de solicitação | Reposicionada junto com a nova expiração |
| Indicador de confirmação necessária | Verdadeiro entre o instante da solicitação e a expiração, enquanto a sessão estiver ativa |
| Tokens | Não são emitidos, rotacionados nem revogados por esta operação |

## Critérios de aceite

- [ ] Uma confirmação válida retorna HTTP 200 com a nova janela da sessão e sem nenhum token no corpo.
- [ ] Após a confirmação, o instante de expiração da sessão é posterior ao anterior à confirmação.
- [ ] O refresh token apresentado continua válido após a confirmação e pode ser usado em uma renovação posterior.
- [ ] A confirmação sobre uma sessão expirada retorna HTTP 401 com o código `AUTH_CONFIRM_ACTIVITY_FAILED` e a sessão não é estendida.
- [ ] A confirmação com refresh token já substituído retorna HTTP 401 sem marcar a sessão como comprometida.
- [ ] O indicador de confirmação necessária é verdadeiro apenas dentro da janela definida e falso fora dela.
- [ ] Cada confirmação processada gera evento de auditoria.

## Ajustes necessários

> Os ajustes abaixo não serão executados: a [TASK-AUTH-015](../../../09-tasks/backend/task-auth-015-sessao-deslizante.md) remove a operação `confirmSessionActivity`. Mantidos apenas por histórico.

| # | Ajuste | Motivo | Task |
| --- | --- | --- | --- |
| 1 | Erros de validação do corpo devolvem a estrutura padrão do framework, em HTTP 422, e incluem o conteúdo recebido — o que expõe o refresh token enviado | Contraria o envelope de erro e a validação em HTTP 400 do contrato | Não registrada |
| 2 | Campos desconhecidos no corpo são aceitos e descartados | Diverge do schema `RefreshTokenRequest` do contrato | Não registrada |
| 3 | O limite por IP usa apenas o endereço observado pela camada de aplicação, sem considerar cabeçalhos de proxy | Atrás de balanceador, o limite por origem deixa de funcionar | Não registrada |
| 4 | Os nomes dos campos do payload não seguem a convenção do contrato | Divergência de convenção entre implementação e contrato publicado | Não registrada |

Não há evento de auditoria para a **solicitação** de confirmação, apenas para a confirmação efetivada. `RN-AUTH-37` exige os dois registros, mas a solicitação é exibida pelo cliente e ainda não existe decisão sobre como ela seria comunicada ao backend; o item permanece como pendência e não foi transformado em task.

## Referências

- [Contrato OpenAPI de Autenticação e Acessos](../../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), operação `confirmSessionActivity`
- [HLD do módulo de Autenticação e Acessos, seção 6.3](../hld-do-modulo.md#63-confirmação-de-atividade-da-sessão)
- [FEAT-AUTH-002 — Renovação do acesso](feat-auth-002-renovacao-do-acesso.md)
- [ADR-005 — Ciclo de vida dos tokens e sessões](../../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md)
- [TASK-AUTH-015 — Implementar a sessão deslizante e remover a confirmação de atividade](../../../09-tasks/backend/task-auth-015-sessao-deslizante.md)

## Pendências

As pendências abaixo foram encerradas sem decisão com a descontinuação da feature pelo ADR-005. Mantidas apenas por histórico.

- ~~Aprovar a duração da extensão da sessão (`RN-AUTH-34`) e a janela de solicitação (`RN-AUTH-36`). A implementação usa 3600 e 2700 segundos, valores iguais aos propostos no HLD legado, mas ainda sem aprovação registrada.~~
- ~~Definir como a solicitação de confirmação será registrada em auditoria para atender integralmente `RN-AUTH-37`.~~
- ~~Definir a fonte segura do nome do usuário exibido na solicitação de confirmação, conforme a [seção 6.3 do HLD do módulo de Autenticação e Acessos](../hld-do-modulo.md#63-confirmação-de-atividade-da-sessão), e documentar o fluxo, os estados e a mensagem nos artefatos de UX/UI.~~
- ~~Confirmar se a operação deve exigir access token. Hoje ela é autorizada apenas pelo refresh token, e o contrato publicado mantém a operação sem exigência de autenticação.~~

---

**Área:** [Produto](../../../00-governanca/areas/area-produto.md) · **Módulo:** [Autenticação e Acessos](../../../00-governanca/areas/modulo-autenticacao-e-acessos.md)
