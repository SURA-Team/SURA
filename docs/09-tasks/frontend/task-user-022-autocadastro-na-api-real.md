---
tipo: task
status: aprovado
identificador: TASK-USER-022
execucao: concluida
modulo: usuarios
area: frontend
atualizado_em: 2026-10-23
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-23
tags:
  - tipo/task
  - status/aprovado
  - area/frontend
  - modulo/usuarios
  - execucao/concluida
---

# TASK-USER-022 — Consumir o perfil próprio e o autocadastro reais no aplicativo

## Objetivo

Fazer o aplicativo usar a API real do perfil próprio, do autocadastro, da consulta de CEP e do envio da foto de perfil quando os mocks estiverem desligados, para que o convidado, depois de criar a nova senha, chegue ao autocadastro e o conclua.

## Contexto

Categoria: frontend. Módulo: Usuários.

Depois da troca da senha temporária, o aplicativo decide a próxima tela por `getMyProfile`: só abre o autocadastro quando o perfil volta com `registration_pending`. A [TASK-USER-013](../frontend/task-user-013-consumir-user-api-real-no-aplicativo.md) deixou `getMyProfile`, `completeMyRegistration`, `lookupAddressByPostalCode` e `uploadProfilePhoto` no mock nos dois modos, "até o backend expor as operações". Com os mocks desligados, o mock não conhecia o convidado real, respondia `active`, e o aplicativo ia para a home.

A consulta de CEP já existe no backend pela [TASK-USER-016](../backend/task-user-016-consultar-endereco-por-cep.md), e o perfil próprio e o autocadastro, pela [TASK-USER-021](../backend/task-user-021-perfil-proprio-e-autocadastro.md).

Criada e executada em 2026-10-23 a pedido de Eduardo Kipper, que pediu a implementação e o registro desta Task já concluída.

## Repositório e branch

- **Repositório:** [`SURA-Team/sura-app`](https://github.com/SURA-Team/sura-app)
- **Branch de trabalho:** `feature/task-user-022-autocadastro-na-api-real`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

- Passar `getMyProfile`, `completeMyRegistration` e `lookupAddressByPostalCode` a escolher entre a API e o mock pela fachada do Serviço de Usuários;
- na API, chamar `GET /users/me`, `POST /users/me/registration` e `GET /users/address-lookup`;
- enviar a foto de perfil ao Serviço de Arquivos em duas etapas, com `purpose: "profilePhoto"`, e informar o tipo do arquivo escolhido no seletor;
- atualizar a documentação do aplicativo que dizia que essas operações usavam o mock nos dois modos.

## Fora do escopo

- Mudanças nas telas do primeiro acesso e do autocadastro, que já seguem a [Especificação de UX/UI — Usuários](../../05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md);
- o acompanhamento da verificação assíncrona da foto depois do envio;
- o backend, coberto pela TASK-USER-021.

## Regras e referências

- [FEAT-USER-013 — Autocadastro no primeiro acesso](../../03-modulos/usuarios/features/feat-user-013-autocadastro-no-primeiro-acesso.md);
- [FEAT-AUTH-009 — Primeiro acesso com senha temporária](../../03-modulos/autenticacao-e-acessos/features/feat-auth-009-primeiro-acesso-com-senha-temporaria.md);
- [ADR-026 — Convite e credencial temporária](../../02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md);
- [ADR-015 — Fotos pelo Serviço de Arquivos](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md) e [ADR-023 — Verificação de conteúdo e antimalware dos arquivos](../../02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md);
- [Contrato OpenAPI — Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), operações `getMyProfile`, `completeMyRegistration` e `lookupAddressByPostalCode`;
- [Contrato OpenAPI — Arquivos](../../04-contratos/openapi/arquivos.openapi.yaml), operação `createFile` e o campo `purpose`.

## Requisitos técnicos

- Telas, componentes e providers continuam importando só a fachada; a escolha entre API e mock fica em `selectServiceImplementation`;
- na API, o contexto `{ userId, email }` não vai ao servidor, que obtém o usuário do token;
- o modo mock continua com o comportamento atual, inclusive os cenários do [guia de mocks do aplicativo](https://github.com/SURA-Team/sura-app/blob/dev/docs/mocks.md).

## Critérios de aceite

- [x] Com os mocks desligados, `getMyProfile` chama `GET /users/me` com o token, sem o contexto.
- [x] Com os mocks desligados, um perfil com `registration_pending` leva o primeiro acesso à etapa do autocadastro, e um perfil `active`, ao aplicativo.
- [x] Com os mocks desligados, `completeMyRegistration` envia o `RegistrationInput` em `POST /users/me/registration`.
- [x] Com os mocks desligados, `lookupAddressByPostalCode` chama `GET /users/address-lookup?postalCode=`.
- [x] Com os mocks desligados, a foto de perfil é enviada pelo `createFile` com `purpose: "profilePhoto"` e devolve o `fileId` com a verificação `pending`.
- [x] O envio de imagem sem `purpose` continua usando `general`.
- [x] Os testes do primeiro acesso no modo mock continuam passando.

## Pendências

> **PENDENTE:** a verificação da foto (ADR-023) é assíncrona. Na API, a tela mostra a foto em verificação, e uma recusa posterior não aparece no autocadastro. Definir se o aplicativo deve acompanhar o resultado, como no envio de arquivos.

> **PENDENTE:** a validação do telefone continua PENDENTE na FEAT-USER-013. O aplicativo mantém a validação que já tinha, e o backend só exige que o campo não seja vazio.
