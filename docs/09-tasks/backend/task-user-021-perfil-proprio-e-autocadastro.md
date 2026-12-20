---
tipo: task
status: aprovado
identificador: TASK-USER-021
execucao: concluida
modulo: usuarios
area: backend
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

# TASK-USER-021 — Implementar o perfil próprio e o autocadastro no Serviço de Usuários

## Objetivo

Implementar no Serviço de Usuários as operações `getMyProfile` (`GET /users/me`) e `completeMyRegistration` (`POST /users/me/registration`), e a passagem de `invited` a `registration_pending` do ADR-026, para que o convidado, depois de trocar a senha temporária, chegue ao autocadastro e passe à situação ativo sem os mocks.

## Contexto

Categoria: backend. Módulo: Usuários.

No teste manual de 2026-10-23, com os mocks desligados, o convidado recebeu o e-mail no Mailpit, entrou com a senha temporária e criou a nova senha, mas o aplicativo foi para a home em vez do autocadastro. Na `dev` do `SURA`, o `users-api` não tinha `/users/me` nem `/users/me/registration`, e nada passava o usuário de `invited` a `registration_pending`. A [TASK-USER-005](../../09-tasks/backend/task-user-005-implementar-cadastro-de-usuario.md) deixou fora do escopo o primeiro acesso e o autocadastro, "que terão Tasks próprias", e nenhuma Task foi criada. O Overview de Usuários marca a FEAT-USER-013 como "Não implementada".

O [Contrato OpenAPI — Usuários](../../04-contratos/openapi/usuarios.openapi.yaml) já define as duas operações, com `x-sura-status: APROVADO_NAO_IMPLEMENTADO`. A parte do aplicativo está na [TASK-USER-022](../frontend/task-user-022-autocadastro-na-api-real.md).

Criada e executada em 2026-10-23 a pedido de Eduardo Kipper, que pediu a implementação e o registro desta Task já concluída.

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/users-api`
- **Branch de trabalho:** `backend/task-user-021-perfil-proprio-e-autocadastro`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

- Implementar `GET /users/me`, que exige só autenticação e devolve o `User` do próprio usuário, com CPF, telefone, endereço e `photoFileId`;
- passar o usuário de `invited` a `registration_pending` na primeira chamada a uma das duas operações, registrando o evento de auditoria da passagem;
- implementar `POST /users/me/registration`, que valida o `RegistrationInput`, recusa o CPF já usado por outro usuário, grava os dados e passa o usuário a `active`;
- com `photoFileId`, registrar o vínculo da foto no Serviço de Arquivos (`linkFile` com o tipo `userProfile`) antes de confirmar a gravação;
- guardar no usuário CPF (único), telefone, endereço, foto e data do autocadastro, com a migration correspondente;
- registrar o evento de auditoria do autocadastro, sem CPF, telefone ou endereço em texto claro;
- configurar o endereço do Serviço de Arquivos no `users-api` e na composição local.

## Fora do escopo

- `updateMyProfile` (FEAT-USER-014);
- a exibição de CPF, endereço e foto de outros usuários com `users.personalData.read` em `getUser` e `listUsers`;
- a validação do telefone, PENDENTE na FEAT-USER-013;
- as telas do aplicativo, cobertas pela TASK-USER-022.

## Regras e referências

- [FEAT-USER-013 — Autocadastro no primeiro acesso](../../03-modulos/usuarios/features/feat-user-013-autocadastro-no-primeiro-acesso.md);
- [FEAT-AUTH-009 — Primeiro acesso com senha temporária](../../03-modulos/autenticacao-e-acessos/features/feat-auth-009-primeiro-acesso-com-senha-temporaria.md);
- [ADR-026 — Convite e credencial temporária](../../02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md), seção "Situações e transição para o cadastro pendente";
- [ADR-015 — Fotos pelo Serviço de Arquivos](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md) e [Contrato OpenAPI — Arquivos](../../04-contratos/openapi/arquivos.openapi.yaml), operação `linkFile`;
- [ADR-023 — Verificação de conteúdo e antimalware dos arquivos](../../02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md);
- [ADR-011 — Validação HTTP 400 segura e estrita](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md);
- [ADR-008 — Retenção e integridade da auditoria](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md);
- [Contrato OpenAPI — Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), operações `getMyProfile` e `completeMyRegistration` e schemas `RegistrationInput`, `Address` e `User`.

## Requisitos técnicos

- O usuário das operações é o da claim `sub` do token; sem ela, ou com um usuário que não existe no serviço, a resposta é HTTP 401;
- a sessão restrita do primeiro acesso continua recusada antes do serviço, pela Auth API, com HTTP 403 `AUTH_PASSWORD_CHANGE_REQUIRED`;
- a gravação do autocadastro e a passagem a `active` ocorrem numa só transação, e o vínculo da foto é feito antes da confirmação: se ele falhar, nada é gravado;
- `details.field` informa o caminho completo do campo recusado, como `address.postalCode`, que o aplicativo usa para voltar à etapa do campo;
- a chamada ao Serviço de Arquivos tem timeout, retentativa e circuit breaker, conforme a seção 5.4 do HLD geral, e repassa o token do usuário enquanto a autenticação entre serviços está PENDENTE no contrato de Arquivos.

## Critérios de aceite

- [x] A primeira chamada de `GET /users/me` por um usuário `invited`, com a sessão já liberada, responde HTTP 200 com `status: registration_pending` e grava a nova situação.
- [x] A passagem a `registration_pending` gera um único evento de auditoria, mesmo com chamadas repetidas.
- [x] Com a sessão restrita, `GET /users/me` responde HTTP 403 `AUTH_PASSWORD_CHANGE_REQUIRED`, e a situação continua `invited`.
- [x] `GET /users/me` sem token responde HTTP 401.
- [x] `GET /users/me` de um usuário ativo devolve CPF, telefone, endereço e `photoFileId` gravados.
- [x] `POST /users/me/registration` com nome, sobrenome, CPF, telefone e endereço válidos, sem foto, responde HTTP 200 e leva o usuário a `active`.
- [x] Número e complemento podem faltar, e um endereço que não veio do ViaCEP é aceito.
- [x] Um CPF com dígito verificador inválido, com todos os números iguais ou com máscara responde HTTP 400 `VALIDATION_ERROR` com `details.field` igual a `cpf`.
- [x] Um CPF já usado por outro usuário responde HTTP 409 `USER_CPF_ALREADY_IN_USE`, sem gravar nada.
- [x] Campo obrigatório ausente, só com espaços, fora do formato ou desconhecido responde HTTP 400 `VALIDATION_ERROR` com o caminho do campo em `details.field`.
- [x] Fora de `registration_pending`, o autocadastro responde HTTP 409 `USER_INVALID_STATE`.
- [x] Com `photoFileId`, o Serviço de Arquivos recebe `PUT /files/{fileId}/links/userProfile/{userId}` com o token do usuário; arquivo inexistente responde HTTP 400 com `details.field` igual a `photoFileId`, o serviço fora do ar responde HTTP 503, e nos dois casos nada é gravado.
- [x] O autocadastro gera o evento de auditoria `UserRegistrationCompleted` com o usuário e a data, sem CPF, telefone ou endereço.
- [x] A migration cria as colunas do autocadastro com o CPF único, e os testes de integração passam contra um PostgreSQL de verdade.

## Pendências

> **PENDENTE:** a FEAT-USER-013 não define a validação do telefone. O serviço só exige que ele não seja vazio, como o contrato.

> **PENDENTE:** o ADR-026 diz que a passagem a `registration_pending` acontece "na primeira requisição autenticada" recebida do usuário. Esta Task a faz na primeira chamada a `getMyProfile` ou `completeMyRegistration`, que é a primeira requisição do aplicativo ao serviço depois da troca da senha. Confirmar se isso basta ou se a passagem deve ocorrer em qualquer operação do serviço.

> **PENDENTE:** o contrato devolve `officialLink` e `manager` em `getMyProfile`, com os nomes vindos de Estrutura Organizacional. O convidado pode ainda não ter permissão de leitura de Estrutura. Nesse caso, ou com Estrutura fora do ar, o perfil sai sem esses dois campos, para não travar o primeiro acesso. Confirmar esse comportamento ou definir a consulta entre serviços.

> **PENDENTE:** a FEAT-USER-013 pede que a foto recusada não impeça a conclusão. Como a verificação do ADR-023 é assíncrona, o serviço vincula a foto ainda em quarentena, como na TASK-ORG-022. Uma recusa posterior não retira o `photoFileId` do usuário.

> **PENDENTE:** passar `getMyProfile` e `completeMyRegistration` a `x-sura-status: IMPLEMENTADO` no contrato de Usuários, por rascunho próprio.
