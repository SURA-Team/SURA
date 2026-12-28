---
tipo: task
status: aprovado
identificador: TASK-AUTH-027
modulo: autenticacao-e-acessos
area: backend
atualizado_em: 2026-10-22
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-22
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/autenticacao-e-acessos
  - execucao/concluida
execucao: concluida
---

# TASK-AUTH-027 — Implementar a recuperação de senha em três etapas

## Objetivo

Substituir o envio de link com token pelo fluxo de código de seis dígitos, validação explícita e `resetToken` de uso único.

## Contexto

Módulo de Autenticação e Acessos. O [ADR-014](../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md) define o fluxo aprovado para o aplicativo, que dispensa deep link e funciona igual em qualquer plataforma.

A mudança de modelo é o ponto central: a entidade `PasswordResetRequest` prevê **uma** comprovação, e o fluxo passa a ter **duas** credenciais distintas — o código e o `resetToken` —, cada uma com hash, validade e situação de uso próprios.

O envio do código depende da [TASK-INFRA-007](../infraestrutura/task-infra-007-definir-o-servico-de-envio-de-e-mail.md), que escolhe, contrata e configura o serviço de envio de e-mail.

## Escopo

- `password/forgot`: gera e envia por e-mail um código de seis dígitos;
- `password/verify-code`: valida o código e emite o `resetToken`;
- `password/reset`: aceita o `resetToken` e a nova senha;
- persistir as duas credenciais somente por hash;
- aplicar validades, limites de tentativa e de reenvio;
- revogar todas as sessões e refresh tokens do usuário na conclusão.

## Fora do escopo

- Envio por SMS, que o ADR-014 coloca fora do escopo do SURA;
- escolha, contratação e configuração do serviço de envio de e-mail, tratadas na TASK-INFRA-007;
- política de composição da senha, tratada na [TASK-AUTH-017](task-auth-017-bcrypt-custo-12-e-politica-de-senha.md);
- limite de requisições por identidade, tratado na [TASK-AUTH-022](task-auth-022-dividir-limite-de-requisicoes.md);
- telas do aplicativo.

## Regras e referências

- [ADR-014 — Recuperação de senha com código de seis dígitos](../../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md);
- [ADR-006 — Proteção e armazenamento de senhas](../../02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md);
- [ADR-005 — Ciclo de vida dos tokens e sessões](../../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md), quanto à revogação;
- [FEAT-AUTH-006 — Redefinição de senha](../../03-modulos/autenticacao-e-acessos/features/feat-auth-006-redefinicao-de-senha.md);
- [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md), `RN-AUTH-09`, `RN-AUTH-10` e `RN-AUTH-11`;
- [Requisitos não funcionais de Autenticação e Acessos](../../02-arquitetura/requisitos-nao-funcionais/autenticacao-e-acessos.md), `RNF-SEG-07`, `RNF-SEG-09` e `RNF-SEG-10`.

## Requisitos técnicos

| Credencial | Validade | Limites |
|---|---|---|
| Código de seis dígitos | 600 s | Até 5 tentativas; novo código invalida o anterior |
| `resetToken` | 600 s | Uso único |

- Reenvio permitido após 60 s, com no máximo 5 pedidos em 15 minutos;
- o código é gerado por fonte criptograficamente segura, e não por gerador previsível;
- nem o código nem o `resetToken` são gravados em texto claro, em nenhum lugar, inclusive auditoria;
- as rotas antigas `password/reset/request` e `password/reset/confirm` deixam de existir.

## Critérios de aceite

- [x] `password/forgot` para um e-mail existente e para um inexistente produzem respostas idênticas.
- [x] O código recebido tem seis dígitos e expira em 10 minutos.
- [x] Um novo pedido de código invalida o código anterior.
- [x] Um reenvio antes de 60 segundos é recusado.
- [x] A sexta tentativa de validar o código retorna HTTP 400 com `PASSWORD_CODE_ATTEMPTS_EXCEEDED`.
- [x] Código inválido, expirado e já utilizado retornam códigos de erro distintos entre si.
- [x] `password/verify-code` bem-sucedido devolve um `resetToken` que expira em 10 minutos.
- [x] Um `resetToken` usado duas vezes é recusado na segunda com `PASSWORD_RESET_TOKEN_ALREADY_USED`.
- [x] Concluída a redefinição, todas as sessões e refresh tokens do usuário são revogados, inclusive em outros dispositivos.
- [x] Uma consulta ao banco não revela o código nem o `resetToken` em texto claro.
- [x] As rotas `password/reset/request` e `password/reset/confirm` retornam HTTP 404.

## Pendências

Nenhuma.

---

**Área:** [Backend](../../00-governanca/areas/area-backend.md) · **Módulo:** [Autenticação e Acessos](../../00-governanca/areas/modulo-autenticacao-e-acessos.md)
