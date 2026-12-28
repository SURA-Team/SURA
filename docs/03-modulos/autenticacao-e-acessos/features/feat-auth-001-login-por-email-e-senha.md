---
tipo: feature
status: aprovado
identificador: FEAT-AUTH-001
modulo: autenticacao-e-acessos
area: produto
atualizado_em: 2026-12-04
tags:
  - tipo/feature
  - status/aprovado
  - modulo/autenticacao-e-acessos
  - area/produto
---

# FEAT-AUTH-001 — Login por e-mail e senha

## Controle do documento

| Campo | Valor |
| --- | --- |
| Status | Em revisão |
| Data da revisão | 2026-09-23 |
| Situação da implementação | Implementada com ajustes pendentes |
| Fonte da implementação | `services/auth-api` no repositório `SURA`, rota `POST /auth/login` |
| Fonte do comportamento esperado | [Contrato OpenAPI de Autenticação e Acessos](../../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), operação `login` |

Os nomes de campo citados neste documento seguem o contrato OpenAPI publicado. A implementação atual usa outra convenção de nomes e ainda não possui Task registrada para o ajuste.

## Objetivo

Permitir que o usuário se autentique com e-mail e senha, criando uma sessão controlada pelo backend e emitindo o par de tokens vinculado a ela.

## Atores

- Usuário do SURA com credencial cadastrada.
- Serviço de Autenticação e Acessos.

## Pré-condições

- O usuário possui e-mail cadastrado e situação que permita autenticação (`RN-AUTH-01`).
- O limitador de requisições está disponível (ver [FEAT-AUTH-007](feat-auth-007-limite-de-requisicoes-nas-rotas-de-autenticacao.md)).

## Fluxo principal

1. O usuário informa e-mail e senha.
2. O sistema aplica o limite de requisições da operação antes de qualquer verificação de credencial.
3. O sistema normaliza o e-mail removendo espaços nas extremidades e convertendo para minúsculas.
4. O sistema localiza o usuário, verifica sua situação e confere a senha.
5. O sistema cria uma sessão ativa, com janela de inatividade e teto absoluto conforme o ADR-005.
6. O sistema emite o access token e o refresh token vinculados a essa sessão e persiste o refresh token somente por hash.
7. O sistema registra os eventos de auditoria de criação de sessão e de login bem-sucedido.
8. O sistema devolve os tokens, a validade da sessão e os dados do usuário autenticado.

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| E-mail vazio, senha vazia ou apenas espaços | Falha neutra de autenticação |
| Usuário inexistente | Falha neutra de autenticação |
| Usuário com situação que impede autenticação | Falha neutra de autenticação |
| Senha incorreta | Falha neutra de autenticação |
| Corpo inválido ou campo desconhecido | Erro de validação, sem devolver o valor recebido |
| Limite de requisições excedido | Bloqueio temporário com indicação do tempo de espera |
| Limitador de requisições indisponível | Operação impedida; a senha não chega a ser verificada |
| Identidade bloqueada por tentativas inválidas | HTTP 429 com o tempo de espera; a senha não chega a ser verificada |

Depois de 5 tentativas inválidas consecutivas, a identidade fica bloqueada por 5 minutos, qualquer que seja a origem ou a instância; 15 minutos sem nova tentativa inválida, o login bem-sucedido e a redefinição de senha concluída zeram a contagem, e a redefinição também encerra o bloqueio na hora. O e-mail inexistente recebe a mesma resposta. A pessoa bloqueada recebe um e-mail de aviso, no máximo um por hora, e o bloqueio e o desbloqueio são auditados. A decisão está no [ADR-041 — Bloqueio de login por tentativas inválidas](../../../02-arquitetura/adrs/ADR-041-bloqueio-de-login-por-tentativas-invalidas.md), e o detalhe, na [SPEC-003 — Limite de requisições entre gateway e Auth API](../../../../specs/003-limite-de-requisicoes/spec.md).

Todas as falhas de credencial devolvem a mesma resposta, sem revelar qual condição falhou (`RNF-SEG-07`). O motivo detalhado existe apenas na auditoria.

## Regras relacionadas

- `RN-AUTH-01` — Situação compatível com início de sessão.
- `RN-AUTH-02` — E-mail único para autenticação.
- `RN-AUTH-04` — Vínculo do refresh token com usuário e sessão.
- `RN-AUTH-14` e `RN-AUTH-15` — Bloqueio por tentativas inválidas.
- `RN-AUTH-16` — Registro de cada tentativa de login.

Requisitos: `RF-AUTH-01`, `RF-AUTH-02`, `RF-AUTH-03`, `RF-AUTH-06`, `RF-AUTH-10` e `RF-AUTH-18`.

## Estados e validações

| Elemento | Comportamento |
| --- | --- |
| E-mail | Normalizado com remoção de espaços e conversão para minúsculas |
| Senha | Verificada contra o hash persistido; nunca devolvida nem registrada |
| Sessão | Criada no estado ativo, com janela de inatividade de 30 minutos e teto absoluto de 12 horas, conforme o ADR-005 |
| Access token | Credencial de curta duração vinculada à sessão |
| Refresh token | Valor opaco persistido apenas como hash, vinculado ao usuário e à sessão |

## Critérios de aceite

- [ ] Uma autenticação válida retorna HTTP 200 com os tokens, a validade da sessão e os dados do usuário definidos pela operação `login` do contrato.
- [ ] A resposta de sucesso inclui o usuário autenticado com identificador, e-mail e papéis, conforme o schema `User` do contrato.
- [ ] E-mail inexistente, situação impeditiva e senha incorreta retornam HTTP 401 com o código `AUTH_LOGIN_FAILED` e a mesma mensagem.
- [ ] Um e-mail informado com espaços nas extremidades ou em maiúsculas autentica o mesmo usuário que a forma normalizada.
- [ ] Uma requisição com corpo inválido retorna HTTP 400 com o código `VALIDATION_ERROR` e não devolve o valor recebido em nenhum campo.
- [ ] Ao exceder o limite de tentativas, a operação retorna HTTP 429 com o header `Retry-After` e nenhum token é emitido.
- [ ] Com o limitador de requisições indisponível, a operação retorna HTTP 503 com o código `AUTH_RATE_LIMIT_UNAVAILABLE` e a senha não é verificada.
- [ ] Cada tentativa de login, bem-sucedida ou não, gera evento de auditoria sem senha, token ou hash.
- [ ] Depois de 5 tentativas inválidas consecutivas para a mesma identidade, a tentativa seguinte, mesmo com a senha correta, retorna HTTP 429 com o código `AUTH_RATE_LIMIT_EXCEEDED` e o header `Retry-After`, e a senha não é verificada.

## Ajustes necessários

| # | Ajuste | Motivo | Task |
| --- | --- | --- | --- |
| 1 | Erros de validação do corpo devolvem a estrutura padrão do framework, em HTTP 422, e incluem o conteúdo recebido — o que expõe a senha enviada | Contraria o envelope de erro e a validação em HTTP 400 do contrato, e expõe credencial (`RNF-LGPD-01`) | Não registrada |
| 2 | O campo de e-mail do login aceita qualquer texto não vazio, sem formato nem tamanho máximo, e campos desconhecidos no corpo são aceitos e descartados | Diverge do schema `LoginRequest` do contrato | Não registrada |
| 4 | A resposta de sucesso devolve apenas identificador e e-mail do usuário, sem os papéis | O schema `User` do contrato exige `roles` sempre presente | Não registrada |
| 5 | Os nomes dos campos do payload não seguem a convenção do contrato | Divergência de convenção entre implementação e contrato publicado | Não registrada |

## Referências

- [Contrato OpenAPI de Autenticação e Acessos](../../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), operação `login`
- [Overview de Autenticação e Acessos](../README.md)
- [HLD do módulo de Autenticação e Acessos, seção 6.1](../hld-do-modulo.md#61-login)
- [Requisitos funcionais de Autenticação e Acessos](../requisitos-funcionais.md)
- [Regras de negócio de Autenticação e Acessos](../regras-de-negocio.md)
- [ADR-005 — Ciclo de vida dos tokens e sessões](../../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) (status: Aceito)
- [ADR-006 — Proteção e armazenamento de senhas](../../../02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md) (status: Aceito)
- [ADR-041 — Bloqueio de login por tentativas inválidas](../../../02-arquitetura/adrs/ADR-041-bloqueio-de-login-por-tentativas-invalidas.md) (status: Aceito)

## Pendências

> **PENDENTE:** validar com Produto a divisão desta funcionalidade em Feature Spec própria. A divisão adotada aqui reproduz as operações já implementadas no backend e não substitui a validação registrada no [Overview de Autenticação e Acessos](../README.md).

> **PENDENTE:** alinhar o backend às validades definidas no [ADR-005](../../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md): access token de 900 segundos, inatividade da sessão de 1800 segundos, teto absoluto de 43200 segundos e refresh token de 604800 segundos. A implementação ainda opera com 900, 86400 e 3600 segundos; a migração da sessão está encaminhada na [TASK-AUTH-015](../../../09-tasks/backend/task-auth-015-sessao-deslizante.md).

> **PENDENTE:** confirmar se o login sempre cria uma nova sessão ou pode reutilizar uma sessão existente, conforme a pendência da [seção 6.1 do HLD do módulo de Autenticação e Acessos](../hld-do-modulo.md#61-login). A implementação atual sempre cria uma nova sessão.

---

**Área:** [Produto](../../../00-governanca/areas/area-produto.md) · **Módulo:** [Autenticação e Acessos](../../../00-governanca/areas/modulo-autenticacao-e-acessos.md)
