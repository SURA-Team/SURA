---
tipo: task
status: aprovado
identificador: TASK-USER-002
execucao: concluida
modulo:
  - usuarios
  - autenticacao-e-acessos
area: backend
atualizado_em: 2026-10-21
aprovado_por: João Emanuel Danielski
aprovado_em: 2026-10-21
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/usuarios
  - modulo/autenticacao-e-acessos
  - execucao/concluida
---

# TASK-USER-002 — Inativar usuário com revogação imediata

## Objetivo

Implementar `POST /users/{id}/inactivate` no Serviço de Usuários e concluir a operação somente quando todas as sessões e todos os refresh tokens do usuário tiverem sido revogados pela Auth API.

## Contexto

O [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../../docs/02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md) atribui a inativação ao Serviço de Usuários e exige que ela derrube o acesso imediatamente. A [TASK-USER-001 — Expor a consulta de usuário para a Auth API](../../../docs/09-tasks/backend/task-user-001-expor-consulta-de-usuario-para-a-auth-api.md) exclui corretamente as mutações de seu escopo e, por isso, não implementa esse fluxo.

A revisão aprovada do [ADR-025 — Dados de usuário na autenticação](../../../docs/02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md) define que o Serviço de Usuários orquestra a inativação e chama de forma síncrona a operação entregue pela [TASK-AUTH-031 — Expor revogação imediata por usuário](task-auth-031-expor-revogacao-imediata-por-usuario.md).

## Escopo

- Implementar `POST /users/{id}/inactivate` no Serviço de Usuários;
- aplicar as validações de inativação já documentadas para o usuário, exceto o bloqueio por integridade organizacional (ver Fora do escopo);
- persistir uma situação incompatível com login e renovação;
- solicitar de forma síncrona e idempotente à Auth API a revogação de todas as sessões e refresh tokens do usuário;
- informar sucesso somente depois que a situação estiver persistida e a Auth API confirmar a revogação;
- quando a revogação falhar ou ficar sem resposta, não apresentar a inativação como concluída e preservar ou restaurar um estado que permita repetição segura;
- registrar auditoria da inativação e do resultado da revogação.

## Fora do escopo

- Implementar o comando de revogação na Auth API, tratado na TASK-AUTH-031;
- consultas por e-mail e por identificador, tratadas na TASK-USER-001;
- transferência de propriedade ou setor;
- reativação do usuário;
- definir a autenticação entre serviços, que depende de ADR próprio ainda não criado;
- o bloqueio da inativação por integridade organizacional, como o do último responsável de propriedade (`RN-USER-85`), que depende de uma operação de Estrutura Organizacional ainda inexistente. Por decisão de Eduardo Kipper em 2026-10-21, registrada no [SURA#80](https://github.com/SURA-Team/SURA/pull/80#issuecomment-6301974520), o critério de aceite correspondente sai desta Task (ver Pendências).

## Regras e referências

- [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../../docs/02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md), seções "Responsabilidade", "Rotas" e "Efeito sobre o acesso";
- [ADR-005 — Ciclo de vida dos tokens e sessões](../../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md), seção "Mudança durante a sessão";
- [ADR-025 — Dados de usuário na autenticação](../../../docs/02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md), seção "Inativação e revogação imediata";
- [Regras de negócio de Autenticação e Acessos](../../../docs/03-modulos/autenticacao-e-acessos/regras-de-negocio.md), `RN-AUTH-03`;
- [Regras de negócio de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md), quanto aos efeitos da inativação sobre vínculos e responsabilidades (o bloqueio pelo último responsável está fora do escopo).

## Requisitos técnicos

- A solicitação enviada à Auth API inclui o identificador estável do usuário e uma chave idempotente correlacionada à inativação;
- timeout ou resposta inconclusiva da Auth API é tratado como resultado desconhecido e exige repetição com a mesma chave idempotente;
- a operação não informa sucesso enquanto não houver confirmação da Auth API;
- uma repetição não restaura a situação nem cria sessão;
- a resposta e os logs não expõem topologia interna, tokens, senha ou hash de senha;
- a estratégia de consistência entre os dois serviços deve impedir que o usuário seja apresentado ao operador como inativo enquanto a revogação permanece sem confirmação.

## Critérios de aceite

- [x] Ao inativar um usuário com duas sessões ativas, a resposta de sucesso só é enviada depois que ambas estiverem revogadas.
- [x] Imediatamente após a resposta de sucesso, requisições com access tokens anteriores do usuário retornam HTTP 401.
- [x] Imediatamente após a resposta de sucesso, renovações com refresh tokens anteriores retornam HTTP 401 com `AUTH_REFRESH_FAILED`.
- [x] Depois da inativação, login e renovação são negados pela situação persistida no Serviço de Usuários.
- [x] Se a Auth API estiver indisponível, a operação não retorna sucesso nem apresenta a inativação como concluída.
- [x] Repetir uma solicitação cujo resultado anterior ficou desconhecido converge para usuário inativo e acesso revogado, sem duplicar efeitos funcionais.
- [x] A inativação e o resultado da revogação produzem registros de auditoria correlacionáveis, sem registrar tokens.

## Pendências

> **PENDENTE:** registrar no catálogo transversal de erros o HTTP 503 com `SERVICE_UNAVAILABLE` que o contrato do Serviço de Usuários já define para a indisponibilidade da Auth API durante a inativação.

> **PENDENTE:** criar e aprovar o ADR de autenticação entre serviços antes de habilitar a integração fora do ambiente local.

> **PENDENTE:** definir no contrato de Estrutura Organizacional a operação que informa se o usuário é o último responsável de uma propriedade (`RN-USER-85`), e a Task que aplica esse bloqueio na inativação, nova ou a TASK-USER-007, que já referencia a `RN-USER-85`: uma tentativa bloqueada não altera a situação nem solicita revogação à Auth API. Até lá, `POST /users/{id}/inactivate` não aplica o bloqueio que o contrato de Usuários descreve. O critério saiu desta Task por decisão de Eduardo Kipper em 2026-10-21.
