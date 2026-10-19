---
tipo: task
status: rascunho
identificador: TASK-INFRA-018
execucao:
area: infraestrutura
atualizado_em: 2026-10-19
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-19
tags:
  - tipo/task
  - status/rascunho
  - area/infraestrutura
---

# TASK-INFRA-018 — Encaminhar a autenticação e liberar o CORS no ponto de entrada local

## Objetivo

Permitir que o aplicativo, inclusive na versão web servida pelo Expo, rode contra os serviços da composição local com uma só URL base: o ponto de entrada passa a encaminhar as rotas `/api/v1/auth/...` ao `auth-api` e a responder ao CORS dos clientes de navegador, de modo que login, renovação, logout, redefinição de senha e as rotas de Estrutura Organizacional funcionem pela porta `8080`.

## Contexto

Categoria: infraestrutura. Área: ambiente de desenvolvimento local.

A [TASK-INFRA-015](../../../docs/09-tasks/infraestrutura/task-infra-015-ponto-de-entrada-unico-no-ambiente-local.md) entregou o ponto de entrada local (Nginx, porta `8080`, `infra/compose/gateway/nginx.conf`) e deixou duas pendências registradas:

- **conflito de prefixo:** só as rotas do `org-api` passaram pelo ponto de entrada; as de autenticação entrariam "depois da TASK-AUTH-023";
- **CORS:** o `org-api` não declara CORS, e o bloqueio do navegador "fica para uma Task própria".

A [TASK-AUTH-023](../../../docs/09-tasks/backend/task-auth-023-migrar-para-camelcase-e-api-v1.md) foi concluída e recebeu merge na `dev` do `SURA` em 2026-10-18 ([SURA-Team/SURA#65](https://github.com/SURA-Team/SURA/pull/65)): o `auth-api` já serve todas as rotas sob `/api/v1`. A dependência que segurava a primeira pendência deixou de existir.

Situação na `dev` do `SURA`, conferida em 2026-10-19:

| Ponto | Situação |
| --- | --- |
| `infra/compose/gateway/nginx.conf` | Encaminha só `/api/v1/(properties\|sectors\|job-titles\|property-types)`; qualquer outra rota, inclusive `/api/v1/auth/...`, devolve HTTP 404 |
| `auth-api` | Tem `CORSMiddleware`, com `CORS_ALLOWED_ORIGINS` padrão `http://localhost:5173` (origem do `apps/web`) |
| `org-api` | Não declara CORS |
| `GATEWAY_BIND` | Padrão `127.0.0.1`; o ponto de entrada aceita token de teste sem assinatura, por isso não fica exposto à rede por padrão |

Consequência: um cliente com uma só URL base consegue usar as rotas do `org-api` pelo ponto de entrada, mas não consegue fazer login por ele; e, no navegador, nenhuma chamada ao ponto de entrada passa pelo CORS.

A origem `http://localhost:5173` pertence ao frontend web `apps/web/`, cuja remoção foi decidida na [TASK-INFRA-017](../../../docs/09-tasks/infraestrutura/task-infra-017-remover-o-frontend-web-desatualizado.md). O cliente de navegador que permanece é o aplicativo Expo em modo web (`npm run web` no `sura-app`).

## Repositório e branch

- **Repositório:** `SURA-Team/SURA`
- **Branch de trabalho:** `infraestrutura/task-infra-018-autenticacao-e-cors-no-ponto-de-entrada-local`
- **Branch base:** `dev`

## O que deve ser feito (escopo)

- Encaminhar `/api/v1/auth/...` pelo ponto de entrada ao `auth-api`, sem reescrita de caminho;
- responder ao CORS dos clientes de navegador nas rotas encaminhadas pelo ponto de entrada, inclusive à requisição de preflight (`OPTIONS`), na camada definida na pendência de CORS;
- tornar as origens permitidas configuráveis por chave no arquivo de exemplo da composição, com padrão que cubra o aplicativo Expo em modo web no `localhost`;
- atualizar o `README.md` do `SURA`: URL base única do ponto de entrada para o aplicativo, como liberar uma origem por IP na rede local e o aviso sobre `GATEWAY_BIND=0.0.0.0` com o token de teste sem assinatura.

## O que não deve ser feito (fora do escopo)

- Alterações no aplicativo, inclusive o prefixo `/api/v1` nas chamadas, tratadas na [TASK-AUTH-024](../../../docs/09-tasks/frontend/task-auth-024-acompanhar-migracao-no-aplicativo.md);
- migração do frontend web `apps/web/` para `/api/v1`: a decisão vigente é removê-lo, na [TASK-INFRA-017](../../../docs/09-tasks/infraestrutura/task-infra-017-remover-o-frontend-web-desatualizado.md);
- rotas de Usuários e de Arquivos, que entram no ponto de entrada quando os serviços reais estiverem na composição, conforme a pendência da TASK-INFRA-015 e a TASK-INFRA-016;
- CORS, API Gateway e WAF nos ambientes da AWS, tratados na [TASK-INFRA-009](../../../docs/09-tasks/infraestrutura/task-infra-009-provisionar-api-gateway-e-waf.md);
- implementação de `/auth/me/permissions` no `auth-api`, tratada na [TASK-AUTH-018](../../../docs/09-tasks/backend/task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md); o `org-api` continua consultando o mock de dependência, e não o ponto de entrada.

## Regras e referências

- [TASK-INFRA-015 — Ponto de entrada único no ambiente de desenvolvimento local](../../../docs/09-tasks/infraestrutura/task-infra-015-ponto-de-entrada-unico-no-ambiente-local.md), pendências de prefixo e de CORS;
- [TASK-AUTH-023 — Migrar o auth-api para camelCase e /api/v1](../../../docs/09-tasks/backend/task-auth-023-migrar-para-camelcase-e-api-v1.md);
- [TASK-AUTH-024 — Acompanhar no aplicativo a migração para camelCase e /api/v1](../../../docs/09-tasks/frontend/task-auth-024-acompanhar-migracao-no-aplicativo.md);
- [ADR-012 — Versionamento em /api/v1](../../../docs/02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md), quanto ao prefixo único e à ausência de reescrita;
- [ADR-021 — Mocks de dependências entre serviços](../../../docs/02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md), limite 1;
- [ADR-022 — Ambiente de desenvolvimento local](../../../docs/02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md);
- [HLD geral do SURA, seção 5.2](../../../docs/02-arquitetura/hld/hld-geral-sura.md#52-camada-de-entrada);
- [Contrato de Autenticação e Acessos](../../../docs/04-contratos/openapi/autenticacao-e-acessos.openapi.yaml).

## Requisitos técnicos

- O ponto de entrada não reescreve o prefixo `/api/v1` ao encaminhar ao `auth-api`, conforme o ADR-012;
- a resposta ao navegador traz um único conjunto de cabeçalhos CORS: se o ponto de entrada responder ao CORS, o cabeçalho vindo do `auth-api` não pode ser repetido na resposta;
- nenhuma origem curinga (`*`) é aceita, porque as chamadas autenticadas levam `Authorization`;
- o padrão de `GATEWAY_BIND` continua `127.0.0.1`;
- a configuração continua restrita à composição local e não pode ser selecionada por configuração de homologação ou produção, conforme o limite 1 do ADR-021;
- o arquivo de configuração com valores não é versionado; o de exemplo é.

## Critérios de aceite

- [ ] `POST /api/v1/auth/login` pelo ponto de entrada chega ao `auth-api` com o mesmo caminho e devolve a resposta dele.
- [ ] `POST /api/v1/auth/refresh`, `POST /api/v1/auth/logout`, `POST /api/v1/auth/password/forgot` e `POST /api/v1/auth/password/reset` pelo ponto de entrada chegam ao `auth-api`.
- [ ] As rotas do `org-api` continuam funcionando pelo ponto de entrada, como na TASK-INFRA-015.
- [ ] Um preflight `OPTIONS` vindo de uma origem permitida, para uma rota de autenticação e para uma do `org-api`, recebe resposta CORS que autoriza o método e os cabeçalhos `Authorization` e `Content-Type`.
- [ ] Uma requisição vinda de origem não listada não recebe `Access-Control-Allow-Origin`.
- [ ] Nenhuma resposta pelo ponto de entrada traz `Access-Control-Allow-Origin` repetido.
- [ ] Com o aplicativo em modo web apontado para a URL base do ponto de entrada e a TASK-AUTH-024 aplicada, o login e a listagem de propriedades funcionam no navegador sem erro de CORS.
- [ ] O arquivo de exemplo da composição lista a chave de origens permitidas, sem valor real, e o `README.md` do `SURA` descreve a URL base, a liberação de origem por IP e o risco de `GATEWAY_BIND=0.0.0.0`.

## Pendências

> **PENDENTE — camada do CORS.** Decidir onde o CORS é respondido no ambiente local: (a) só no ponto de entrada, com o `auth-api` atrás dele sem emitir cabeçalho CORS para essas rotas; ou (b) em cada serviço, acrescentando CORS ao `org-api`. A opção (a) mantém a Task em uma só categoria e se aproxima de um gateway como ponto único de entrada; a (b) exige uma Task de backend para o `org-api`. Nenhum documento aprovado do `docs-sura` decide a camada. Responsável: Eduardo Kipper.

> **PENDENTE — origem padrão.** Confirmar a origem padrão do aplicativo Expo em modo web (`http://localhost:8081`, porta padrão do servidor de desenvolvimento do Expo) e se `http://localhost:5173` sai do padrão junto com a TASK-INFRA-017. Se esta Task for concluída antes da TASK-INFRA-017, as duas origens podem conviver no padrão até a remoção.

> **PENDENTE — link de redefinição de senha.** `PASSWORD_RESET_URL_BASE` aponta para `http://localhost:5173/reset-password`, rota do `apps/web`. Com a TASK-INFRA-017, o link do e-mail deixa de abrir uma tela. O destino do link no aplicativo pertence à [TASK-AUTH-033](../../../docs/09-tasks/frontend/task-auth-033-fluxo-de-redefinicao-de-senha-no-aplicativo.md); confirmar se o valor padrão da composição muda nesta Task, na TASK-INFRA-017 ou na TASK-AUTH-033.
