---
tipo: task
status: aprovado
identificador: TASK-USER-016
modulo: usuarios
area: backend
execucao: concluida
atualizado_em: 2026-10-23
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-23
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/usuarios
  - execucao/concluida
---

# TASK-USER-016 — Consultar endereço pelo CEP no Serviço de Usuários

## Objetivo

Implementar no Serviço de Usuários a operação `lookupAddressByPostalCode` (`GET /users/address-lookup`), que consulta o ViaCEP pelo backend, conforme o ADR-027, para que o aplicativo preencha o endereço a partir do CEP sem os mocks.

## Contexto

Categoria: backend. Módulo: Usuários.

O [ADR-027 — Consulta de endereço por CEP com ViaCEP](../../02-arquitetura/adrs/ADR-027-consulta-de-endereco-por-cep-com-viacep.md) decidiu que o aplicativo não chama o ViaCEP diretamente: o Serviço de Usuários expõe a consulta, autenticada, e chama o ViaCEP com timeout, retentativa e circuit breaker. O [Contrato OpenAPI — Usuários](../../04-contratos/openapi/usuarios.openapi.yaml) define `lookupAddressByPostalCode` com `x-sura-status: APROVADO_NAO_IMPLEMENTADO`.

Na `dev` do `SURA`, em 2026-10-23, o `users-api` não tem a rota, e nenhuma Task a cobre. A [TASK-USER-013](../../09-tasks/frontend/task-user-013-consumir-user-api-real-no-aplicativo.md) registrou que "o perfil próprio, o autocadastro e a consulta de CEP (`/users/me`, `/users/me/registration` e `/users/address-lookup`) ainda não existem no backend", e o aplicativo usa o mock da consulta nos dois modos. No teste manual de 2026-10-22, a equipe esperava o preenchimento pelo CEP no cadastro de propriedade, que hoje não tem consulta nenhuma (ver [TASK-UX-018](../ux-ui/task-ux-018-especificar-reativacao-e-preenchimento-por-cep-em-estrutura.md)).

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/users-api`
- **Branch de trabalho:** `backend/task-user-016-consultar-endereco-por-cep`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

- Implementar `GET /users/address-lookup?postalCode=...`, autenticada e sem permissão específica, conforme o contrato;
- validar o CEP (8 dígitos, com ou sem hífen) antes de chamar o ViaCEP, recusando o formato inválido com HTTP 400 e `VALIDATION_ERROR`;
- chamar o ViaCEP enviando só o CEP, com timeout, retentativa e circuit breaker da seção 5.4 do HLD geral;
- responder `ADDRESS_NOT_FOUND` (HTTP 404) quando o CEP não for encontrado, o ViaCEP não responder no tempo limite ou o circuito estiver aberto;
- no ambiente local, chamar o ViaCEP real; os testes automatizados usam um dublê (decisão de Eduardo Kipper de 2026-10-22, que substitui as respostas fixas previstas no ADR-027; revisão do ADR-027 em rascunho);
- encaminhar `/api/v1/users/address-lookup` pelo ponto de entrada local, se a TASK-INFRA-019 ainda não o fizer.

## Fora do escopo

- Cache das respostas e limite próprio de consultas: decidido que não há (ver Pendências);
- `getMyProfile` e `completeMyRegistration`, do autocadastro;
- as telas do aplicativo.

## Regras e referências

- [ADR-027 — Consulta de endereço por CEP com ViaCEP](../../02-arquitetura/adrs/ADR-027-consulta-de-endereco-por-cep-com-viacep.md);
- [Contrato OpenAPI — Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), operação `lookupAddressByPostalCode` e schema `AddressLookup`;
- [ADR-011 — Validação HTTP 400 segura e estrita](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md);
- [ADR-021 — Mocks de dependências entre serviços](../../02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md), limites de uso;
- [HLD geral do SURA, seção 5.4](../../02-arquitetura/hld/hld-geral-sura.md#54-comunicação-entre-serviços).

## Requisitos técnicos

- Nenhum dado além do CEP sai para o ViaCEP;
- a substituição do ViaCEP por respostas fixas não pode ser selecionada por configuração de homologação ou produção (limite 1 do ADR-021);
- a resposta segue o envelope e o camelCase do contrato.

## Critérios de aceite

- [x] `GET /users/address-lookup?postalCode=80010-000` autenticado devolve HTTP 200 com `postalCode`, `street`, `district`, `city` e `state`.
- [x] Sem token, a consulta retorna HTTP 401.
- [x] `postalCode=123` retorna HTTP 400 com `VALIDATION_ERROR`, sem chamada ao ViaCEP.
- [x] Um CEP que o ViaCEP não encontra retorna HTTP 404 com `ADDRESS_NOT_FOUND`.
- [x] Com o ViaCEP sem resposta no tempo limite, a consulta retorna HTTP 404 com `ADDRESS_NOT_FOUND`, e, depois das falhas seguidas, o circuito abre e o ViaCEP deixa de ser chamado.
- [x] A chamada ao ViaCEP leva só o CEP, verificado por teste com transporte HTTP simulado.

## Pendências

> **Decidido (Eduardo Kipper, 2026-10-23):** sem cache e sem limite próprio de consultas; vale só o limite do próprio ViaCEP. Substitui a decisão de 2026-10-22 (cache de 7 dias e 30 consultas por minuto). O contrato de Usuários e o ADR-027 recebem a decisão em rascunho no mesmo PR. Nenhum critério de aceite dependia de cache ou limite.

> **Decidido (Eduardo Kipper, 2026-10-22):** o ambiente local chama o ViaCEP real, e os testes automatizados usam um dublê. A decisão substitui as respostas fixas do ADR-027.

> **Decidido (Eduardo Kipper, responsável, 2026-10-23):** o critério "Na composição local, a consulta responde sem acesso à internet, com as respostas fixas" foi retirado. O ViaCEP é opcional: sem internet ou com o ViaCEP fora do ar, a consulta responde `ADDRESS_NOT_FOUND` (HTTP 404), e o aplicativo só não preenche o endereço automaticamente, sem bloquear o cadastro.

> **PENDENTE:** saída para a internet do Serviço de Usuários na composição local e na rede de homologação e produção (ADR-027, TASK-INFRA-008). Sem ela, o preenchimento automático não acontece.
