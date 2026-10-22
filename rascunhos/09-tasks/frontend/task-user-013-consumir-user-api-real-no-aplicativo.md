---
tipo: task
status: rascunho
identificador: TASK-USER-013
execucao: concluida
modulo: usuarios
area: frontend
atualizado_em: 2026-10-22
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-22
tags:
  - tipo/task
  - status/rascunho
  - area/frontend
  - modulo/usuarios
  - execucao/concluida
---

# TASK-USER-013 — Consumir no aplicativo o Serviço de Usuários real

## Objetivo

Fazer o aplicativo chamar o Serviço de Usuários real nas telas de usuários quando o modo mock estiver desligado (`EXPO_PUBLIC_USE_MOCKS=false`), mantendo o mock de cliente (ADR-021) para o desenvolvimento sem backend.

## Contexto

Categoria: frontend. Módulo: Usuários.

A [TASK-USER-008](../../../docs/09-tasks/frontend/task-user-008-telas-de-usuarios.md) entregou as telas de convite, convites pendentes, lista, detalhe e inativação de usuários sobre o mock, porque o backend ainda não expunha as operações. A fachada `src/services/users/users-service.js` reexportava o mock nos dois modos, então, mesmo com os mocks desligados, as telas não chegavam à API.

As operações de consulta, inativação e convite já existem no `users-api` do repositório `SURA`, na `dev`, entregues pela [TASK-USER-005](../../../docs/09-tasks/backend/task-user-005-implementar-cadastro-de-usuario.md), pela [TASK-USER-006](../../../docs/09-tasks/backend/task-user-006-implementar-listagem-detalhe-e-busca-de-usuarios.md) e pela [TASK-USER-007](../../../docs/09-tasks/backend/task-user-007-registrar-motivo-na-inativacao.md). O perfil próprio, o autocadastro e a consulta de CEP (`/users/me`, `/users/me/registration` e `/users/address-lookup`) ainda não existem no backend.

## Repositório e branch

- **Repositório:** `SURA-Team/sura-app`
- **Branch de trabalho:** `feature/task-user-013-consumir-user-api-real`
- **Branch base:** `dev`

## O que deve ser feito (escopo)

- Implementação real do Serviço de Usuários no aplicativo para `listUsers`, `getUser`, `inactivateUser`, `inviteUser`, `listInvitations`, `resendInvitation` e `cancelInvitation`, conforme o contrato de Usuários;
- escolha entre a API e o mock na fachada, pelo ponto único `selectServiceImplementation`, como nos demais serviços;
- filtro "Convite pendente" da lista de usuários, que reúne duas situações, funcionando com o contrato, que aceita uma situação por vez;
- opções dos filtros da lista e do vínculo no convite, que não existem no contrato, montadas no modo real a partir das operações de Estrutura Organizacional;
- testes automatizados das chamadas reais e documentação do aplicativo atualizada.

## O que não deve ser feito (fora do escopo)

- Perfil próprio, autocadastro, consulta de CEP e envio da foto de perfil (`getMyProfile`, `completeMyRegistration`, `lookupAddressByPostalCode` e `uploadProfilePhoto`), que continuam no mock nos dois modos até o backend expor as operações;
- consulta do escopo da permissão de convite, que depende de decisão registrada em Pendências;
- alterações nas telas e nos textos da TASK-USER-008;
- perfis e permissões do perfil (`/roles` e `/permissions`), já consumidos por `job-title-roles-service.js`.

## Regras e referências

- [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml), operações `listUsers`, `getUser`, `inactivateUser`, `inviteUser`, `listInvitations`, `resendInvitation` e `cancelInvitation`;
- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), operações `listProperties`, `listSectors`, `listJobTitles`, `getPropertyTypeSectors` e `getSectorJobTitles`;
- [FEAT-USER-004](../../../docs/03-modulos/usuarios/features/feat-user-004-consulta-e-edicao-de-usuarios.md), [FEAT-USER-006](../../../docs/03-modulos/usuarios/features/feat-user-006-inativacao-de-usuario.md), [FEAT-USER-008](../../../docs/03-modulos/usuarios/features/feat-user-008-busca-de-usuarios-e-perfis.md) e [FEAT-USER-012](../../../docs/03-modulos/usuarios/features/feat-user-012-convite-de-funcionario.md);
- [Especificação de UX/UI — Usuários](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md), seções 5.1 e 9;
- [ADR-007](../../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), [ADR-011](../../../docs/02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md), [ADR-012](../../../docs/02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md), [ADR-017](../../../docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md) e [ADR-021](../../../docs/02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md).

## Requisitos técnicos

- Os papéis e o identificador de quem pergunta não vão para o servidor, que os deriva do access token; o contexto das operações só serve ao mock;
- nenhum parâmetro de consulta é repetido nem enviado vazio, porque o servidor recusa parâmetro repetido ou desconhecido (ADR-011);
- telas, componentes e hooks não decidem entre mock e API;
- com os mocks ligados, nenhuma chamada de rede acontece.

## Critérios de aceite

- [x] Com `EXPO_PUBLIC_USE_MOCKS=false`, `listUsers`, `getUser`, `inactivateUser`, `inviteUser`, `listInvitations`, `resendInvitation` e `cancelInvitation` chamam as rotas do contrato de Usuários sob `/api/v1`, autenticadas, com a query e o corpo do contrato.
- [x] Com `EXPO_PUBLIC_USE_MOCKS=true`, as mesmas operações usam o mock, sem chamada de rede.
- [x] O filtro "Convite pendente" faz uma chamada por situação, sem repetir `status`, e junta os itens por nome, com o total somado.
- [x] As opções dos filtros da lista trazem propriedades, setores e cargos de Estrutura Organizacional, percorrendo todas as páginas.
- [x] As opções do convite trazem as propriedades não inativas, os setores do tipo de cada uma e os cargos ativos de cada setor, sem campo travado.
- [x] Perfil próprio, autocadastro, consulta de CEP e envio de foto continuam no mock nos dois modos.
- [x] As chamadas reais têm testes automatizados, e `npm test` e `npx tsc --noEmit` passam.
- [x] `docs/api-contract.md`, `docs/mocks.md` e `docs/product-status.md` do aplicativo descrevem o novo comportamento.

## Pendências

> **PENDENTE — herdado da Especificação de UX/UI — Usuários (seção 5.1):** o contrato de Usuários não tem operação para consultar o escopo da permissão de convite. No modo real, nenhum campo do convite é travado e o servidor recusa com `FORBIDDEN` o que estiver fora do escopo.

> **PENDENTE — herdado da Especificação de UX/UI — Usuários (seção 9):** o filtro "Convite pendente" reúne duas situações que o contrato filtra separadamente. A solução desta Task faz uma chamada por situação, e uma página pode trazer até `pageSize` itens por situação. Definir se o contrato passa a aceitar mais de uma situação.

> **PENDENTE:** as opções dos filtros e do convite não existem no contrato de Usuários e são montadas pelo aplicativo com várias chamadas a Estrutura Organizacional. Definir se o contrato passa a ter essas operações.

> **PENDENTE — sem validação:** a integração não foi exercitada contra o `users-api` em execução, só por testes automatizados com o cliente HTTP simulado.
