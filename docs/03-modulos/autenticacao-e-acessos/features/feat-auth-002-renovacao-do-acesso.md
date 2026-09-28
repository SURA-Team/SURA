---
tipo: feature
status: aprovado
identificador: FEAT-AUTH-002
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

# FEAT-AUTH-002 — Renovação do acesso com rotação do refresh token

## Controle do documento

| Campo | Valor |
| --- | --- |
| Status | Em revisão |
| Data da revisão | 2026-09-23 |
| Situação da implementação | Implementada com ajustes pendentes |
| Fonte da implementação | `services/auth-api` no repositório `SURA`, rota `POST /auth/refresh` |
| Fonte do comportamento esperado | [Contrato OpenAPI de Autenticação e Acessos](../../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), operação `refreshSession` |

Os nomes de campo citados neste documento seguem o contrato OpenAPI publicado. A implementação atual usa outra convenção de nomes e ainda não possui Task registrada para o ajuste.

## Objetivo

Permitir que o usuário continue acessando o sistema após a expiração do access token, sem novo login, substituindo o refresh token a cada renovação e tratando o reuso como possível comprometimento da sessão.

## Atores

- Cliente autenticado que detém um refresh token válido.
- Serviço de Autenticação e Acessos.

## Pré-condições

- Existe uma sessão ativa e dentro da validade.
- O refresh token apresentado é o último emitido para essa sessão.

## Fluxo principal

1. O cliente envia o refresh token atual após a expiração do access token ou após uma resposta HTTP 401 em uma requisição protegida.
2. O sistema aplica o limite de requisições da operação.
3. O sistema valida o refresh token, localiza o registro correspondente pelo hash e confere se o vínculo com usuário e sessão coincide com o valor apresentado.
4. O sistema verifica a validade do token, a validade e o estado da sessão e a situação do usuário.
5. O sistema emite um novo access token e um novo refresh token, invalida o token apresentado e registra a substituição.
6. O sistema atualiza a última atividade da sessão sem alterar sua expiração (`RN-AUTH-33`).
7. O sistema registra os eventos de auditoria de rotação e de renovação bem-sucedida.
8. O sistema devolve o novo par de tokens e a validade da sessão, sem os dados do usuário.

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| Refresh token ausente, inválido ou adulterado | Falha neutra de renovação |
| Refresh token expirado ou revogado | Falha neutra de renovação |
| Refresh token já substituído ou já identificado como reutilizado | Falha neutra de renovação, sessão marcada como comprometida e todos os refresh tokens dela revogados |
| Sessão inexistente, expirada, encerrada ou comprometida | Falha neutra de renovação |
| Situação do usuário impede autenticação | Falha neutra de renovação |
| Renovações simultâneas com o mesmo refresh token | Apenas uma conclui; as demais falham sem emitir tokens |
| Limite de requisições excedido | Bloqueio temporário; o token não é rotacionado nem tratado como reuso |
| Limitador de requisições indisponível | Operação impedida |

## Regras relacionadas

- `RN-AUTH-03` — Situação compatível com renovação.
- `RN-AUTH-06`, `RN-AUTH-07` e `RN-AUTH-08` — Expiração, revogação e comprometimento do refresh token.
- `RN-AUTH-31` e `RN-AUTH-32` — Sessão expirada, encerrada ou comprometida impede a renovação.
- `RN-AUTH-33` — A renovação não estende a sessão.
- `RN-AUTH-26` — Registro de cada tentativa de renovação.

Requisitos: `RF-AUTH-04` e `RF-AUTH-19`.

## Estados e validações

| Elemento | Comportamento |
| --- | --- |
| Refresh token apresentado | Invalidado a cada renovação bem-sucedida, com registro do token que o substituiu |
| Refresh token emitido | Novo valor opaco, persistido apenas como hash |
| Sessão | Tem a última atividade atualizada; a expiração permanece inalterada |
| Sessão após reuso detectado | Marcada como comprometida, com revogação de todos os seus refresh tokens |

## Critérios de aceite

- [ ] Uma renovação válida retorna HTTP 200 com novo access token e novo refresh token, diferentes dos anteriores.
- [ ] A resposta de renovação não contém os dados do usuário.
- [ ] O refresh token apresentado em uma renovação bem-sucedida deixa de ser aceito em uma nova tentativa.
- [ ] O instante de expiração da sessão na resposta é igual ao anterior à renovação, e o tempo restante diminui.
- [ ] O reuso de um refresh token já substituído retorna HTTP 401 com o código `AUTH_REFRESH_FAILED`, marca a sessão como comprometida e revoga os refresh tokens dessa sessão.
- [ ] Refresh token expirado, revogado, com vínculo divergente ou de sessão não ativa retorna HTTP 401 com o mesmo código e a mesma mensagem.
- [ ] Ao exceder o limite de requisições, a operação retorna HTTP 429 e o refresh token enviado permanece válido.
- [ ] Cada tentativa de renovação gera evento de auditoria sem o token bruto nem seu hash.

## Ajustes necessários

| # | Ajuste | Motivo | Task |
| --- | --- | --- | --- |
| 1 | Erros de validação do corpo devolvem a estrutura padrão do framework, em HTTP 422, e incluem o conteúdo recebido — o que expõe o refresh token enviado | Contraria o envelope de erro e a validação em HTTP 400 do contrato | Não registrada |
| 2 | Campos desconhecidos no corpo são aceitos e descartados | Diverge do schema `RefreshTokenRequest` do contrato | Não registrada |
| 3 | O limite por IP usa apenas o endereço observado pela camada de aplicação, sem considerar cabeçalhos de proxy | Atrás de balanceador, todas as requisições compartilham a mesma chave e o limite deixa de ser por origem | Não registrada |
| 4 | Existe um caminho interno de emissão de tokens sem sessão que não produz os campos de validade da sessão exigidos pela resposta | Qualquer montagem do serviço sem os repositórios de sessão e de refresh token resultaria em erro interno | Não registrada |
| 5 | Os nomes dos campos do payload não seguem a convenção do contrato | Divergência de convenção entre implementação e contrato publicado | Não registrada |

## Referências

- [Contrato OpenAPI de Autenticação e Acessos](../../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), operação `refreshSession`
- [HLD do módulo de Autenticação e Acessos](../hld-do-modulo.md), seções 6.2 e 6.6
- [FEAT-AUTH-001 — Login por e-mail e senha](feat-auth-001-login-por-email-e-senha.md)
- [FEAT-AUTH-003 — Confirmação de atividade da sessão](feat-auth-003-confirmacao-de-atividade-da-sessao.md)
- [ADR-005 — Ciclo de vida dos tokens e sessões](../../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) (status: Aceito)

## Pendências

O [ADR-005](../../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) aprova a rotação do refresh token e a detecção de reutilização descritas em `RN-AUTH-08`.

> **PENDENTE:** confirmar se o refresh token possui assinatura ou é validado somente por hash, conforme a pendência da [seção 6.2 do HLD do módulo de Autenticação e Acessos](../hld-do-modulo.md#62-renovação-do-acesso). A implementação assina o valor e também o localiza por hash.

> **PENDENTE:** aplicar ao hash SHA-256 do refresh token o *pepper* em segredo gerenciado exigido pelo [ADR-005](../../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md), conforme a [TASK-AUTH-016](../../../09-tasks/backend/task-auth-016-refresh-token-por-dispositivo.md). A implementação atual ainda usa SHA-256 sem *pepper*.

> **PENDENTE:** detalhar na Task de frontend correspondente a renovação única compartilhada entre requisições descrita na [seção 6.6 do HLD do módulo de Autenticação e Acessos](../hld-do-modulo.md#66-consistência-no-cliente).

---

**Área:** [Produto](../../../00-governanca/areas/area-produto.md) · **Módulo:** [Autenticação e Acessos](../../../00-governanca/areas/modulo-autenticacao-e-acessos.md)
