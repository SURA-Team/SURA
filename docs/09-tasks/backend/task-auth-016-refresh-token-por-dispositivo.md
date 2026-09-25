---
tipo: task
status: rascunho
identificador: TASK-AUTH-016
modulo: autenticacao-e-acessos
area: backend
atualizado_em: 2026-09-23
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - area/backend
  - modulo/autenticacao-e-acessos
---

# TASK-AUTH-016 — Vincular o refresh token ao dispositivo

## Objetivo

Vincular o refresh token a um dispositivo, ampliar sua validade para 7 dias e permitir revogação por sessão, por dispositivo e por usuário.

## Contexto

Módulo de Autenticação e Acessos. O [ADR-005](../../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) vincula o refresh token a usuário, sessão e dispositivo, e estende sua validade de 1 dia para 7 dias.

A ampliação da validade aumenta a janela em que um aparelho perdido mantém acesso. A contenção passa a depender de dois mecanismos: o desbloqueio local exigido pelo aplicativo, tratado na [TASK-AUTH-019](../frontend/task-auth-019-dispositivo-e-desbloqueio-local.md), e a revogação por dispositivo, que é o escopo desta task.

## Escopo

- Receber e persistir o identificador de dispositivo enviado pelo aplicativo no login;
- vincular cada refresh token a usuário, sessão e dispositivo;
- alterar a validade do refresh token para 7 dias;
- implementar revogação por sessão, por dispositivo e por usuário;
- negar a renovação quando o dispositivo tiver sido revogado;
- manter a rotação e a detecção de reutilização já previstas.

## Fora do escopo

- Geração e guarda do identificador no aplicativo, tratadas na TASK-AUTH-019;
- tela de sessões ativas, ainda não especificada em nenhuma Feature Spec;
- verificação do desbloqueio biométrico, que o backend não realiza e não tem como realizar.

## Regras e referências

- [ADR-005 — Ciclo de vida dos tokens e sessões](../../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md), seções "Refresh token e dispositivo", "Renovação" e "Retorno sem digitar a senha";
- [Regras de negócio de Autenticação e Acessos](../../../docs/03-modulos/autenticacao-e-acessos/regras-de-negocio.md), `RN-AUTH-03` e `RN-AUTH-10`;
- [ADR-006 — Proteção e armazenamento de senhas](../../../docs/02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md), quanto à revogação após troca de senha;
- [TASK-DOC-017](../documentacao/task-doc-017-atualizar-contrato-openapi-autenticacao.md), que registra o identificador de dispositivo no contrato.

## Requisitos técnicos

- Validade do refresh token: 604800 s;
- o identificador de dispositivo é um valor opaco recebido do cliente; o backend não o interpreta nem deriva dado dele;
- somente o hash do refresh token é persistido, em SHA-256 com pepper em segredo gerenciado;
- a rotação mantém `replacedByTokenId`;
- a reutilização de um token substituído revoga a cadeia da sessão, marca a sessão como comprometida e registra evento de segurança;
- a revogação por dispositivo alcança todas as sessões e refresh tokens daquele dispositivo.

## Critérios de aceite

- [ ] Um login sem identificador de dispositivo retorna HTTP 400 com `VALIDATION_ERROR`.
- [ ] Um refresh token emitido está associado ao usuário, à sessão e ao dispositivo informados no login.
- [ ] Um refresh token com 7 dias completos retorna HTTP 401 na renovação.
- [ ] A renovação devolve um novo refresh token e invalida o anterior.
- [ ] O reuso de um refresh token já substituído revoga a cadeia da sessão e registra evento de segurança.
- [ ] Após a revogação de um dispositivo, a renovação com refresh token daquele dispositivo retorna HTTP 401, e as sessões de outros dispositivos do mesmo usuário permanecem ativas.
- [ ] Após a alteração ou redefinição da senha, todos os refresh tokens do usuário são revogados, em todos os dispositivos.
- [ ] O valor bruto do refresh token não aparece em nenhuma consulta ao banco nem em log.

## Pendências

Nenhuma.

---

**Área:** [Backend](../../../docs/00-governanca/areas/area-backend.md) · **Módulo:** [Autenticação e Acessos](../../../docs/00-governanca/areas/modulo-autenticacao-e-acessos.md)
