---
tipo: task
status: aprovado
identificador: TASK-INFRA-019
area: infraestrutura
execucao: concluida
atualizado_em: 2026-12-04
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-23
tags:
  - tipo/task
  - status/aprovado
  - area/infraestrutura
  - execucao/concluida
---

# TASK-INFRA-019 — Ligar os serviços reais entre si no ambiente local

## Objetivo

Fazer a composição local do `SURA` usar, por padrão, os serviços reais que já existem, em vez dos mocks de dependência, e expor ao aplicativo as rotas do Serviço de Usuários e o armazenamento de arquivos, para que o aplicativo rode com `EXPO_PUBLIC_USE_MOCKS=false` de ponta a ponta.

## Contexto

Categoria: infraestrutura. Área: ambiente de desenvolvimento local.

Em 2026-10-22, a equipe subiu o aplicativo contra a composição local sem os mocks e registrou falhas no cadastro de cargo, no convite, no envio da foto da propriedade e no módulo de Arquivos. A investigação na `dev` do `SURA`, em 2026-10-23, encontrou estas causas na composição (`infra/compose/docker-compose.yml` e `infra/compose/gateway/nginx.conf`):

| Ponto | Situação na `dev` | Efeito no teste manual |
| --- | --- | --- |
| Ponto de entrada | Encaminha só Estrutura Organizacional, Arquivos e Autenticação. O comentário "Usuários entra quando o serviço real existir" segue no arquivo, e `/api/v1/users`, `/roles`, `/permissions` e `/job-title-roles` caem no `location /`, que devolve 404 | O cadastro de cargo não carrega os perfis e mostra "Verifique sua conexão"; o convite não chega ao `users-api` |
| Resposta 404 do `location /` | Sai sem os cabeçalhos CORS | No modo web, o navegador bloqueia a resposta, e o aplicativo trata como falha de rede |
| `org-api` e `files-api` | `AUTH_API_BASE_URL` fixo em `http://toxiproxy:8669`, o mock da Auth API gerado pelo Prism. O exemplo de `getCurrentUserPermissions` só concede `structures.properties.read` e `structures.properties.update` com escopo | O `files-api` recusa toda operação com `FORBIDDEN`, inclusive para o administrador; o `org-api` recusa as operações que exigem outras permissões |
| `auth-api` e `org-api` | Consultam o mock de Usuários por padrão; o serviço real depende de descomentar `AUTH_USERS_API_BASE_URL` e `ORG_USERS_API_BASE_URL` no `.env` | Permissões, identidade e contagens vêm de dados fictícios do contrato |
| `users-api` | `ORG_API_BASE_URL` fixo em `http://toxiproxy:8666`, o mock de Estrutura Organizacional | O convite e os perfis do cargo validam o cargo no mock, e não nos cargos cadastrados no `org-api` |
| `auth-api` | Roda com `SURA_ENV=development`, padrão do `.env.example`. As operações internas que o `users-api` chama (`POST /auth/users/{userId}/temporary-password`, `POST /auth/authorization-cache/invalidations` e `POST /auth/users/{userId}/sessions/revoke`) só existem em `local` e `test` | O convite responde HTTP 503 depois de gravar o usuário como `invited`; com `SURA_ENV=local`, o convite respondeu 201 no teste de 2026-10-22 |
| Armazenamento S3 | Publicado só em `127.0.0.1:9000`, e `S3_PUBLIC_ENDPOINT_URL` padrão `http://localhost:9000` | No emulador Android e no aparelho físico, a URL assinada de envio aponta para o próprio aparelho, e o envio da foto falha |

O [ADR-021 — Mocks de dependências entre serviços](../../02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md) prevê o mock de dependência "quando o serviço dependente não estiver desenvolvido ou estiver inoperante". Os quatro serviços já existem na composição; os mocks continuam úteis para simular falhas com o Toxiproxy.

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA)
- **Branch de trabalho:** `infraestrutura/task-infra-019-servicos-reais-no-ambiente-local`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

- Encaminhar pelo ponto de entrada, ao `users-api` e sem reescrita de caminho, as operações de cliente do contrato de Usuários: `/api/v1/users` e suas subrotas de cliente, `/api/v1/roles`, `/api/v1/permissions` e `/api/v1/job-title-roles`;
- manter fora do ponto de entrada as operações de consumo interno do contrato de Usuários (`x-sura-consumidor`): `/users/links`, `/users/link-counts`, `/users/sector-link-counts`, `/users/property-job-titles`, `/users/property-manager-candidates`, `/users/identity`, `/users/{id}/identity`, `/users/{id}/authorization` e `/permission-catalogs/{service}`, como a TASK-INFRA-018 fez com as da Auth API;
- incluir os cabeçalhos CORS da TASK-INFRA-018 na resposta 404 do caminho sem serviço dono;
- apontar, por padrão, o `org-api` e o `files-api` para a Auth API real (`http://auth-api:8000/api/v1`), o `auth-api` e o `org-api` para o `users-api` real e o `users-api` para o `org-api` real, mantendo uma variável por consumidor para voltar ao mock pelo Toxiproxy;
- rodar o `auth-api` da composição com `SURA_ENV=local`, para que as operações internas chamadas pelo `users-api` existam;
- tornar o endereço publicado do S3 configurável, como o `GATEWAY_BIND`, com padrão `127.0.0.1`, e documentar o valor de `S3_PUBLIC_ENDPOINT_URL` para emulador e aparelho físico;
- atualizar o `.env.example` e o `README.md` do `SURA` com o modo padrão, as variáveis de volta ao mock e o passo a passo para o aplicativo com `EXPO_PUBLIC_USE_MOCKS=false`.

## Fora do escopo

- O registro dos catálogos de permissões de Usuários e de Arquivos, tratados na [TASK-USER-014](../backend/task-user-014-registrar-catalogo-de-permissoes-de-usuarios.md) e na [TASK-ARQ-006](../backend/task-arq-006-registrar-catalogo-de-permissoes-de-arquivos.md);
- a carga inicial de cargos, setores e propriedades no `org-api`;
- a autenticação entre serviços, ainda sem ADR;
- Gateway de API, WAF e rede na nuvem, tratados na [TASK-INFRA-009](../../09-tasks/infraestrutura/task-infra-009-provisionar-gateway-de-api-e-waf.md) e na [TASK-INFRA-008](../../09-tasks/infraestrutura/task-infra-008-provisionar-a-rede-dos-ambientes.md).

## Regras e referências

- [TASK-INFRA-015 — Ponto de entrada único no ambiente de desenvolvimento local](../../09-tasks/infraestrutura/task-infra-015-ponto-de-entrada-unico-no-ambiente-local.md) e [TASK-INFRA-018 — Encaminhar a autenticação e liberar o CORS no ponto de entrada local](../../09-tasks/infraestrutura/task-infra-018-autenticacao-e-cors-no-ponto-de-entrada-local.md);
- [TASK-INFRA-016](../../09-tasks/infraestrutura/task-infra-016-servico-de-arquivos-no-ambiente-local.md), que pôs o Serviço de Arquivos na composição;
- [ADR-012 — Versionamento em /api/v1](../../02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md);
- [ADR-021 — Mocks de dependências entre serviços](../../02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md), seção "Uso" e limite 1;
- [ADR-022 — Ambiente de desenvolvimento local](../../02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md);
- [ADR-015 — Fotos pelo Serviço de Arquivos](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md), quanto ao envio direto do binário pela URL assinada;
- [Contrato OpenAPI — Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), campo `x-sura-consumidor`.

## Requisitos técnicos

- O ponto de entrada não reescreve o prefixo `/api/v1`, conforme o ADR-012;
- o padrão de `GATEWAY_BIND` e do novo endereço do S3 continua `127.0.0.1`;
- a configuração vale só para a composição local e não pode ser selecionada por configuração de homologação ou produção, conforme o limite 1 do ADR-021;
- os mocks e o Toxiproxy continuam na composição, para a simulação de falha.

## Critérios de aceite

- [x] `GET /api/v1/users`, `GET /api/v1/roles`, `GET /api/v1/permissions`, `GET /api/v1/job-title-roles/{jobTitleId}` e `POST /api/v1/users/invitations` pelo ponto de entrada chegam ao `users-api` com o mesmo caminho.
- [x] `GET /api/v1/users/{id}/authorization`, `GET /api/v1/users/identity` e `PUT /api/v1/permission-catalogs/structures` pelo ponto de entrada respondem 404.
- [x] Uma rota sem serviço dono responde 404 com `Access-Control-Allow-Origin` para uma origem permitida.
- [x] Sem nenhuma variável no `.env`, o `org-api` e o `files-api` resolvem as permissões na Auth API real: o administrador local recebe do `files-api` HTTP 201 em `createFile`, depois que a TASK-ARQ-006 registrar o catálogo de Arquivos. (Ponto 2 do teste no aparelho, 2026-10-23: `.env` sem as variáveis de volta ao mock, `admin@sura.local` pelo Expo Go, `POST /api/v1/files` 201 pelo ponto de entrada; `GET /files` 200 nos Pontos 1 a 3.)
- [x] Sem nenhuma variável no `.env`, o convite feito pelo `users-api` valida o cargo no `org-api` real: um cargo cadastrado pelo aplicativo é aceito, e um identificador inexistente no `org-api` é recusado com `VALIDATION_ERROR`. (Cargo cadastrado pelo aplicativo aceito no Ponto 2. O cargo inexistente respondia 409 `JOB_TITLE_WITHOUT_ROLES`, porque o `users-api` conferia os perfis do cargo antes de consultar Estrutura; por decisão do responsável em 2026-10-23, a ordem foi corrigida no SURA#101 (commit ac2ef90). No mesmo dia, pela composição da branch local `teste/ponto-4` com esse commit, pelo ponto de entrada, o convite com `jobTitleId` inexistente respondeu 400 `VALIDATION_ERROR` com `details.field: jobTitleId`.)
- [x] Na composição padrão, um convite pelo aplicativo para um cargo com perfil responde HTTP 201, e os e-mails do convite chegam ao Mailpit. (Ponto 2, 2026-10-23: convite pelo aplicativo no aparelho para convidado.ponto2@exemplo.com com o cargo "Recepcionista Ponto 2", perfil Recepção, `POST /api/v1/users/invitations` 201 e os 2 e-mails no Mailpit; também no Ponto 1.)
- [x] Com a variável de cada consumidor apontada para o Toxiproxy, o consumidor volta a usar o mock correspondente.
- [x] Com o endereço do S3 liberado e `S3_PUBLIC_ENDPOINT_URL` apontado para o IP da máquina, o aplicativo no aparelho físico envia a foto da propriedade pela URL assinada. (Ponto 4, composição da branch local `teste/ponto-4` (SURA#101–#111 juntos), pelo ponto de entrada, 2026-10-23: com `S3_BIND=0.0.0.0` e `S3_PUBLIC_ENDPOINT_URL=http://192.168.0.73:9000`, `createFile` 201 devolveu a URL assinada no IP da máquina, o `PUT` de um JPEG de teste por essa URL, sem `adb reverse`, respondeu 200, a quarentena liberou o arquivo e a `photoUrl` da propriedade baixou a imagem pelo IP. O envio partiu do próprio computador pelo IP da rede, porque o aparelho estava sem autorização do `adb`; o envio pelo aplicativo no aparelho com `adb reverse` já tinha passado no Ponto 2.)
- [x] O `.env.example` lista as novas variáveis sem valor real, e o `README.md` do `SURA` descreve o modo padrão, a volta ao mock e a configuração do aplicativo sem mocks.

## Pendências

> **PENDENTE:** confirmar a ordem de subida da composição. O `users-api-init` roda a carga local antes de o `org-api-catalogo` registrar as permissões de Estrutura Organizacional, e a carga avisa que o perfil `gerente-de-propriedade` fica sem a permissão dele nesse caso (`seed_local.py`). Definir se a carga roda de novo depois do registro.

> **PENDENTE:** a liberação do S3 na rede local expõe o armazenamento com as credenciais do `.env`. Confirmar se o aviso no `README.md`, como o do `GATEWAY_BIND=0.0.0.0`, basta.

> **PENDENTE:** o `org-api` não tem carga inicial de cargos, setores e propriedades, enquanto a carga do `users-api` usa `job-title-receptionist`, `job-title-cook`, `sector-reception`, `sector-kitchen`, `property-1` e `property-2`. Com os serviços reais ligados, esses vínculos fictícios apontam para registros que não existem no `org-api`. Definir se uma carga local do `org-api` com esses identificadores entra nesta Task ou em outra. No teste de 2026-10-22, esses vínculos fizeram `listUsers` responder HTTP 503 inteiro, porque o `users-api` busca no `org-api` o nome de `property-1` e recebe 404.

> **PENDENTE:** um único vínculo para uma propriedade inexistente derruba `listUsers` inteiro (HTTP 503), o que também aconteceria com um dado real removido. Definir no contrato de Usuários o que a lista devolve quando o nome de uma propriedade, setor ou cargo não é encontrado, e criar a Task de backend correspondente. Esta Task resolve só o caso da carga fictícia.

> **Registro — teste no celular.** Em 2026-10-22, a equipe aplicou localmente o equivalente a esta Task (gateway com o `users-api` e consumidores apontados para os serviços reais), num Galaxy S24 pelo Expo Go com `adb reverse`, e encontrou os dois pontos acima. O relatório está nos arquivos do projeto (`relatorio-testes-sem-mocks.md`).
