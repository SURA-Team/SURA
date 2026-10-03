---
tipo: feature
status: aprovado
identificador: FEAT-AUTH-006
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

# FEAT-AUTH-006 — Redefinição de senha

## Controle do documento

| Campo | Valor |
| --- | --- |
| Status | Em revisão |
| Data da revisão | 2026-09-23 |
| Situação da implementação | Implementada em duas etapas; o contrato publicado prevê três |
| Fonte da implementação | `services/auth-api` no repositório `SURA`, rotas `POST /auth/password/forgot` e `POST /auth/password/reset` |
| Fonte do comportamento esperado | [Contrato OpenAPI de Autenticação e Acessos](../../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), operações `forgotPassword`, `verifyPasswordCode` e `resetPassword` |

Os nomes de campo citados neste documento seguem o contrato OpenAPI publicado. A implementação atual usa outra convenção de nomes e ainda não possui Task registrada para o ajuste.

> **Diferença de implementação registrada:** o contrato publicado e o [ADR-014](../../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md) (status: Aceito) definem três etapas, com código de seis dígitos enviado por e-mail e um token intermediário. O backend ainda implementa duas etapas, com um token opaco enviado como link por e-mail. A migração está encaminhada na [TASK-AUTH-027](../../../09-tasks/backend/task-auth-027-recuperacao-de-senha-em-tres-etapas.md), e este documento mantém as duas realidades identificadas até sua conclusão.

## Objetivo

Permitir que o usuário sem acesso à conta redefina sua senha por meio de uma comprovação enviada ao seu e-mail, invalidando os acessos anteriores ao final do processo.

## Atores

- Usuário que perdeu o acesso à conta.
- Serviço de Autenticação e Acessos.
- Serviço de envio de e-mail.

## Pré-condições

- O usuário possui e-mail cadastrado e situação que permita autenticação.
- O canal de envio de e-mail está configurado.

## Fluxo principal

### Etapa 1 — Solicitação

1. O usuário informa o e-mail.
2. O sistema aplica o limite de requisições por origem e por e-mail.
3. O sistema responde sempre da mesma forma, exista ou não o e-mail cadastrado (`RNF-SEG-07`).
4. Quando o usuário existe e está apto, o sistema invalida as comprovações anteriores, gera uma nova comprovação, persiste somente seu hash (`RNF-SEG-09`) e a envia por e-mail.
5. O sistema registra os eventos de auditoria da solicitação e da criação da comprovação.

### Etapa 2 — Conclusão

6. O usuário informa a comprovação recebida e a nova senha.
7. O sistema aplica o limite de requisições por origem e por comprovação.
8. O sistema localiza a comprovação ativa pelo hash e verifica a situação do usuário.
9. O sistema grava a nova senha, marca a comprovação como utilizada e invalida as demais comprovações ativas do usuário.
10. O sistema revoga todas as sessões e todos os refresh tokens do usuário (`RN-AUTH-10`).
11. O sistema registra o evento de auditoria da conclusão e confirma a redefinição.

O contrato publicado prevê, entre as duas etapas, uma validação explícita do código com emissão de um token de uso único. Essa etapa não existe na implementação; ver [Ajustes necessários](#ajustes-necessários).

## Fluxos alternativos e exceções

| Situação | Resultado esperado |
| --- | --- |
| E-mail não cadastrado, inativo ou bloqueado | Mesma resposta da solicitação aceita, sem envio de e-mail |
| E-mail em formato inválido ou acima do tamanho permitido | Erro de validação |
| Falha no envio do e-mail | A comprovação recém-criada é invalidada e a resposta permanece a mesma |
| Comprovação inexistente, expirada, já utilizada ou revogada | Falha na conclusão, sem revelar qual condição ocorreu |
| Usuário deixou de estar apto entre as etapas | Falha na conclusão |
| Nova senha fora do tamanho permitido | Erro de validação |
| Limite de requisições excedido | Bloqueio temporário; nenhuma comprovação é criada nem consumida |
| Limitador de requisições indisponível | Operação impedida; nenhuma senha é alterada |

## Regras relacionadas

- `RN-AUTH-09` — Validade limitada da comprovação.
- `RN-AUTH-10` — Invalidação das sessões anteriores após a redefinição.
- `RN-AUTH-11` — Uso único da comprovação.
- `RN-AUTH-20`, `RN-AUTH-21` e `RN-AUTH-23` — Auditoria da solicitação, da conclusão e da falha.

Requisitos: `RF-AUTH-07`, `RF-AUTH-08`, `RF-AUTH-14`, `RF-AUTH-15` e `RF-AUTH-17`.

## Estados e validações

| Elemento | Comportamento |
| --- | --- |
| Comprovação | Persistida somente como hash, com validade própria e uso único |
| Comprovações anteriores | Invalidadas a cada nova solicitação e ao final da redefinição |
| Senha | Gravada como hash; nunca devolvida nem registrada em auditoria |
| Sessões e refresh tokens do usuário | Todos revogados na conclusão, inclusive os da sessão em uso |
| Resposta da solicitação | Idêntica para e-mail existente e inexistente |

## Critérios de aceite

- [ ] A solicitação com e-mail cadastrado e a solicitação com e-mail inexistente retornam HTTP 200 com o mesmo corpo.
- [ ] Uma nova solicitação invalida a comprovação emitida na solicitação anterior.
- [ ] A comprovação é persistida apenas como hash e nunca aparece em resposta, log ou evento de auditoria.
- [ ] A conclusão válida retorna HTTP 200 e grava a nova senha.
- [ ] Após a conclusão, todas as sessões e refresh tokens anteriores do usuário deixam de ser aceitos.
- [ ] A mesma comprovação usada uma segunda vez é recusada.
- [ ] Uma comprovação expirada é recusada.
- [ ] A falha na conclusão retorna a resposta definida pelo contrato para a condição ocorrida, sem revelar se a conta existe.
- [ ] Falha no envio do e-mail invalida a comprovação criada e mantém a resposta neutra da solicitação.
- [ ] Cada solicitação, conclusão e falha gera evento de auditoria.

## Ajustes necessários

| # | Ajuste | Motivo | Task |
| --- | --- | --- | --- |
| 1 | A falha na conclusão devolve um código genérico em HTTP 400, sem distinguir token inválido, expirado e já utilizado | O contrato define os códigos `PASSWORD_RESET_TOKEN_INVALID`, `PASSWORD_RESET_TOKEN_EXPIRED` e `PASSWORD_RESET_TOKEN_ALREADY_USED` | Não registrada |
| 2 | Erros de validação do corpo devolvem a estrutura padrão do framework, em HTTP 422, e incluem o conteúdo recebido — o que expõe a nova senha enviada | Contraria o envelope de erro do contrato e expõe credencial (`RNF-LGPD-01`) | Não registrada |
| 3 | Campos desconhecidos no corpo são aceitos e descartados | Diverge dos schemas `ForgotPasswordRequest` e `ResetPasswordRequest` do contrato | Não registrada |
| 4 | A comprovação é um token opaco enviado como link, válido por 1800 segundos, sem etapa de validação intermediária, sem limite de tentativas e sem controle de reenvio | O contrato e o ADR-014 preveem código de seis dígitos, validade de 600 segundos, até cinco tentativas, reenvio após 60 segundos e um token intermediário de uso único | Não registrada |
| 5 | Os nomes dos campos do payload não seguem a convenção do contrato | Divergência de convenção entre implementação e contrato publicado | Não registrada |
| 6 | O limite por origem usa apenas o endereço observado pela camada de aplicação | Atrás de balanceador, o limite por origem deixa de funcionar | Não registrada |

A alteração de senha pelo usuário autenticado (`RF-AUTH-24`) não pertence a esta feature, ainda não existe no backend e não possui Task registrada.

## Referências

- [Contrato OpenAPI de Autenticação e Acessos](../../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml), operações `forgotPassword`, `verifyPasswordCode` e `resetPassword`
- [HLD do módulo de Autenticação e Acessos, seção 6.5](../hld-do-modulo.md#65-redefinição-e-alteração-de-senha)
- [ADR-006 — Proteção e armazenamento de senhas](../../../02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md) (status: Aceito)
- [ADR-014 — Recuperação de senha com código de seis dígitos](../../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md) (status: Aceito)

## Pendências

> **PENDENTE:** implementar o fluxo de três etapas definido pelo [ADR-014](../../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md) e remover o fluxo de duas etapas com link, conforme a [TASK-AUTH-027](../../../09-tasks/backend/task-auth-027-recuperacao-de-senha-em-tres-etapas.md).

> **PENDENTE:** alterar a validade implementada de 1800 para 600 segundos e distinguir o código do `resetToken`, conforme o [ADR-014](../../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md), pela [TASK-AUTH-027](../../../09-tasks/backend/task-auth-027-recuperacao-de-senha-em-tres-etapas.md).

O [ADR-014](../../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md) define o e-mail como único canal de entrega; SMS está fora do escopo e depende de novo ADR.

> **PENDENTE:** aplicar à nova senha a política do [ADR-006](../../../02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md): de 8 a 72 bytes em UTF-8, com maiúscula, minúscula, número e símbolo, sem truncagem. A implementação atual exige apenas de 8 a 128 caracteres; a correção está encaminhada na [TASK-AUTH-017](../../../09-tasks/backend/task-auth-017-bcrypt-custo-12-e-politica-de-senha.md).

> **PENDENTE:** definir os eventos de auditoria para envio e reenvio do código, validação do código e emissão do `resetToken` introduzidos pelo [ADR-014](../../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md), ainda não cobertos por `RN-AUTH-20` a `RN-AUTH-23`.

---

**Área:** [Produto](../../../00-governanca/areas/area-produto.md) · **Módulo:** [Autenticação e Acessos](../../../00-governanca/areas/modulo-autenticacao-e-acessos.md)
