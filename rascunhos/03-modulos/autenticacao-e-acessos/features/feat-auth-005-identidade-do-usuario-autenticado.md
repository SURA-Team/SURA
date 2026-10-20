---
tipo: feature
status: rascunho
identificador: FEAT-AUTH-005
modulo: autenticacao-e-acessos
area: produto
atualizado_em: 2026-10-19
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-19
tags:
  - tipo/feature
  - status/rascunho
  - modulo/autenticacao-e-acessos
  - area/produto
---

# FEAT-AUTH-005 — Identidade do usuário autenticado e janela da sessão

## Controle do documento

| Campo | Valor |
| --- | --- |
| Status | Em revisão |
| Data da revisão | 2026-09-23 |
| Situação da implementação | Implementada com ajustes pendentes |
| Fonte da implementação | `services/auth-api` no repositório `SURA`, rota `GET /auth/me` |
| Fonte do comportamento esperado | [Contrato OpenAPI de Autenticação e Acessos](../../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), operação `getCurrentUser` |

Os nomes de campo citados neste documento seguem o contrato OpenAPI publicado. A implementação atual usa outra convenção de nomes e ainda não possui Task registrada para o ajuste.

## Objetivo

Permitir que o cliente recupere, a partir de um access token válido, a identidade do usuário autenticado e a janela da sessão em uso, sem renovar tokens nem estender a sessão.

## Atores

- Cliente autenticado.
- Serviço de Autenticação e Acessos.

## Pré-condições

- A requisição apresenta um access token válido, vinculado a uma sessão ativa e dentro da validade.

## Fluxo principal

1. O cliente envia a requisição com o access token no cabeçalho de autorização.
2. O sistema valida o token e extrai o usuário, a sessão e os papéis nele registrados.
3. O sistema localiza a sessão e verifica se ela pertence ao mesmo usuário, está ativa e não expirou.
4. O sistema devolve a identidade do usuário e a janela da sessão, sem qualquer token.

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| Cabeçalho de autorização ausente ou fora do esquema esperado | Falha de autenticação |
| Access token inválido, expirado ou de outro tipo | Falha de autenticação |
| Refresh token apresentado no lugar do access token | Falha de autenticação |
| Sessão inexistente, de outro usuário, expirada, encerrada, revogada ou comprometida | Falha de autenticação |

Uma sessão ativa observada após sua expiração é marcada como expirada no momento da verificação.

## Regras relacionadas

- `RN-AUTH-31` e `RN-AUTH-32` — Sessão expirada, encerrada ou comprometida não sustenta o acesso.
- `RN-AUTH-28` e `RN-AUTH-29` — Registro e classificação do acesso negado.

Requisitos: ver pendência abaixo. Esta capacidade ainda não possui requisito funcional próprio.

## Estados e validações

| Elemento | Comportamento |
| --- | --- |
| Identidade devolvida | Identificador, e-mail e papéis do usuário autenticado, no mesmo objeto `User` devolvido pelo login, conforme o [ADR-013](../../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md) |
| Papéis | Sempre presentes, como lista nunca vazia, lidos do access token apresentado, conforme o ADR-013 e `RN-AUTH-12`. Usuário sem papel válido não autentica |
| E-mail | Consultado no Serviço de Usuários a cada requisição, sem cache, conforme o [ADR-025](../../../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md). Sem resposta do Serviço de Usuários, a consulta falha com HTTP 503 |
| Janela da sessão | Identificador da sessão, expiração e tempo restante. O instante da solicitação de confirmação e o indicador de confirmação necessária deixam de existir com a descontinuação da confirmação de atividade pelo [ADR-005](../../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) |
| Tokens | Nunca aparecem na resposta |
| Sessão | Não é estendida por esta operação |

## Critérios de aceite

- [ ] Uma consulta com access token válido retorna HTTP 200 com a identidade do usuário e a janela da sessão.
- [ ] A resposta inclui identificador, e-mail e papéis do usuário, conforme o schema `User` do contrato.
- [ ] A resposta não contém access token nem refresh token em nenhum campo.
- [ ] A consulta não altera o instante de expiração da sessão.
- [ ] Requisição sem cabeçalho de autorização, com esquema diferente de `Bearer` ou com token vazio retorna HTTP 401 com o código `AUTH_ACCESS_TOKEN_FAILED`.
- [ ] Access token expirado, adulterado ou vinculado a sessão não ativa retorna HTTP 401 com o mesmo código e a mesma mensagem.
- [ ] Um refresh token enviado como credencial de autorização retorna HTTP 401.

## Ajustes necessários

| # | Ajuste | Motivo | Task |
| --- | --- | --- | --- |
| 1 | A resposta devolve apenas identificador e papéis do usuário, sem o e-mail | O schema `User` do contrato exige `id`, `email` e `roles` | [TASK-AUTH-026](../../../09-tasks/backend/task-auth-026-unificar-usuario-autenticado-e-papeis.md) |
| 2 | Os nomes dos campos do payload não seguem a convenção do contrato | Divergência de convenção entre implementação e contrato publicado | [TASK-AUTH-023](../../../09-tasks/backend/task-auth-023-migrar-para-camelcase-e-api-v1.md) |
| 3 | Os papéis vêm da credencial apresentada e não são reconferidos na fonte de verdade a cada consulta | Papéis alterados durante a validade do token continuam valendo até a próxima emissão | Comportamento aceito pelos ADRs [ADR-005](../../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) e [ADR-007](../../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) |

A falha de autenticação não gera evento de auditoria nesta operação, embora o tipo de evento correspondente exista no serviço. O item é tratado em [FEAT-AUTH-008](feat-auth-008-auditoria-dos-eventos-de-autenticacao.md).

## Referências

- [Contrato OpenAPI de Autenticação e Acessos](../../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), operação `getCurrentUser`
- [Overview de Autenticação e Acessos](../README.md)
- [ADR-013 — Identidade e papéis na autenticação](../../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md) (status: Aceito)
- [ADR-019 — Respostas e erros de autorização](../../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) (status: Aceito)

## Pendências

> **PENDENTE:** validar com Produto a capacidade de consultar a identidade do usuário autenticado e criar o requisito funcional correspondente, conforme a pendência registrada em [Requisitos funcionais de Autenticação e Acessos](../requisitos-funcionais.md). A operação já está implementada e publicada no contrato.

> **Registro — raiz do recurso.** O [ADR-013](../../../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md) definiu `/auth/me` como raiz do usuário autenticado, com as permissões em `/auth/me/permissions`. O registro de `GET /auth/me` na [seção 7 do HLD do módulo de Autenticação e Acessos](../hld-do-modulo.md#7-interfaces) continua pendente naquele documento.

> **PENDENTE:** alinhar o contrato e a implementação às claims `sub`, `sessionId`, `roles`, `iat`, `exp`, `iss` e `aud` definidas no [ADR-005](../../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md), conforme a mesma seção do HLD e `TASK-AUTH-014`. O arquivo dessa Task não está presente no acervo atual.

---

**Área:** [Produto](../../../00-governanca/areas/area-produto.md) · **Módulo:** [Autenticação e Acessos](../../../00-governanca/areas/modulo-autenticacao-e-acessos.md)
