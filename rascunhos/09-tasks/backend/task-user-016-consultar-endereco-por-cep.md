---
tipo: task
status: rascunho
identificador: TASK-USER-016
modulo: usuarios
area: backend
atualizado_em: 2026-10-23
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - area/backend
  - modulo/usuarios
---

# TASK-USER-016 — Consultar endereço pelo CEP no Serviço de Usuários

## Objetivo

Implementar no Serviço de Usuários a operação `lookupAddressByPostalCode` (`GET /users/address-lookup`), que consulta o ViaCEP pelo backend, conforme o ADR-027, para que o aplicativo preencha o endereço a partir do CEP sem os mocks.

## Contexto

Categoria: backend. Módulo: Usuários.

O [ADR-027 — Consulta de endereço por CEP com ViaCEP](../../../docs/02-arquitetura/adrs/ADR-027-consulta-de-endereco-por-cep-com-viacep.md) decidiu que o aplicativo não chama o ViaCEP diretamente: o Serviço de Usuários expõe a consulta, autenticada, e chama o ViaCEP com timeout, retentativa e circuit breaker. O [Contrato OpenAPI — Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml) define `lookupAddressByPostalCode` com `x-sura-status: APROVADO_NAO_IMPLEMENTADO`.

Na `dev` do `SURA`, em 2026-10-23, o `users-api` não tem a rota, e nenhuma Task a cobre. A [TASK-USER-013](../../../docs/09-tasks/frontend/task-user-013-consumir-user-api-real-no-aplicativo.md) registrou que "o perfil próprio, o autocadastro e a consulta de CEP (`/users/me`, `/users/me/registration` e `/users/address-lookup`) ainda não existem no backend", e o aplicativo usa o mock da consulta nos dois modos. No teste manual de 2026-10-22, a equipe esperava o preenchimento pelo CEP no cadastro de propriedade, que hoje não tem consulta nenhuma (ver [TASK-UX-018](../ux-ui/task-ux-018-especificar-reativacao-e-preenchimento-por-cep-em-estrutura.md)).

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
- no ambiente local, substituir o ViaCEP por respostas fixas, sem conexão externa, conforme o ADR-027;
- encaminhar `/api/v1/users/address-lookup` pelo ponto de entrada local, se a TASK-INFRA-019 ainda não o fizer.

## Fora do escopo

- O cache das respostas no Redis e o limite de consultas por usuário (ver Pendências);
- `getMyProfile` e `completeMyRegistration`, do autocadastro;
- as telas do aplicativo.

## Regras e referências

- [ADR-027 — Consulta de endereço por CEP com ViaCEP](../../../docs/02-arquitetura/adrs/ADR-027-consulta-de-endereco-por-cep-com-viacep.md);
- [Contrato OpenAPI — Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml), operação `lookupAddressByPostalCode` e schema `AddressLookup`;
- [ADR-011 — Validação HTTP 400 segura e estrita](../../../docs/02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md);
- [ADR-021 — Mocks de dependências entre serviços](../../../docs/02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md), limites de uso;
- [HLD geral do SURA, seção 5.4](../../../docs/02-arquitetura/hld/hld-geral-sura.md#54-comunicação-entre-serviços).

## Requisitos técnicos

- Nenhum dado além do CEP sai para o ViaCEP;
- a substituição do ViaCEP por respostas fixas não pode ser selecionada por configuração de homologação ou produção (limite 1 do ADR-021);
- a resposta segue o envelope e o camelCase do contrato.

## Critérios de aceite

- [ ] `GET /users/address-lookup?postalCode=80010-000` autenticado devolve HTTP 200 com `postalCode`, `street`, `district`, `city` e `state`.
- [ ] Sem token, a consulta retorna HTTP 401.
- [ ] `postalCode=123` retorna HTTP 400 com `VALIDATION_ERROR`, sem chamada ao ViaCEP.
- [ ] Um CEP que o ViaCEP não encontra retorna HTTP 404 com `ADDRESS_NOT_FOUND`.
- [ ] Com o ViaCEP sem resposta no tempo limite, a consulta retorna HTTP 404 com `ADDRESS_NOT_FOUND`, e, depois das falhas seguidas, o circuito abre e o ViaCEP deixa de ser chamado.
- [ ] Na composição local, a consulta responde sem acesso à internet, com as respostas fixas.
- [ ] A chamada ao ViaCEP leva só o CEP, verificado por teste com transporte HTTP simulado.

## Pendências

> **PENDENTE:** definir a validade do cache das respostas e se há limite de consultas por usuário (`x-sura-pendencia` do contrato; ADR-027 e ADR-009).

> **PENDENTE:** definir a forma das respostas fixas do ambiente local. O ADR-021 prevê mock gerado de contrato pelo Prism para integração por HTTP, e o ViaCEP não tem contrato no acervo. Alternativa: implementação simulada escolhida por configuração.
