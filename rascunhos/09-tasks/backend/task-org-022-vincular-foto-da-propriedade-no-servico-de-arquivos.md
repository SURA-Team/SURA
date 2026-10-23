---
tipo: task
status: aprovado
identificador: TASK-ORG-022
modulo:
  - estrutura-organizacional
  - arquivos
area: backend
execucao: concluida
atualizado_em: 2026-10-23
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-23
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/estrutura-organizacional
  - modulo/arquivos
  - execucao/concluida
---

# TASK-ORG-022 — Vincular a foto da propriedade no Serviço de Arquivos

## Objetivo

Fazer o `org-api` registrar no Serviço de Arquivos o vínculo entre a propriedade e a foto dela (`linkFile`) e desfazê-lo quando a foto for trocada ou retirada (`unlinkFile`), para que a rotina de órfãos não remova, depois de 24 horas, a foto de uma propriedade salva.

## Contexto

Categoria: backend. Módulos: Estrutura Organizacional e Arquivos.

Pelo [ADR-015 — Fotos pelo Serviço de Arquivos](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md), um arquivo nasce sem vínculo, e uma rotina diária remove os que ficarem sem vínculo por mais de 24 horas. O [Contrato OpenAPI — Arquivos](../../04-contratos/openapi/arquivos.openapi.yaml) define `linkFile` e `unlinkFile` (`PUT` e `DELETE /files/{fileId}/links/{resourceType}/{resourceId}`), já implementadas no `files-api`, e diz que "o consumidor chama esta operação ao salvar o `fileId` no próprio recurso", com `resourceType` igual a `property` para a foto da propriedade.

Na `dev` do `SURA`, em 2026-10-23, o `org-api` grava `photoFileId` e resolve `photoUrl` por `issueFileReadUrl` (`files_api_photo_url_resolver.py`), mas não chama `linkFile` nem `unlinkFile`. Nenhuma Task cobre essa chamada: a [TASK-ORG-001](../../09-tasks/backend/task-org-001-foto-da-propriedade-por-filed.md) trata só da gravação de `photoFileId` e da leitura de `photoUrl`. Assim, mesmo depois de o envio da foto funcionar (TASK-INFRA-019 e TASK-ARQ-006), a foto some da propriedade no dia seguinte.

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/org-api`
- **Branch de trabalho:** `backend/task-org-022-vincular-foto-da-propriedade`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

- No cadastro de propriedade com `photoFileId`, chamar `linkFile` com `resourceType=property` e o identificador da propriedade;
- na edição que troca a foto, chamar `linkFile` para a nova e `unlinkFile` para a anterior; na edição que retira a foto, chamar `unlinkFile` para a anterior;
- não chamar o Serviço de Arquivos quando `photoFileId` não mudar;
- aplicar timeout, retentativa e circuit breaker, como no cliente de `issueFileReadUrl`, repassando o token do usuário enquanto a autenticação entre serviços estiver pendente.

## Fora do escopo

- A foto de perfil do usuário (`userProfile`), que pertence ao Serviço de Usuários;
- a rotina de órfãos, já no `files-api`;
- telas do aplicativo.

## Regras e referências

- [ADR-015 — Fotos pelo Serviço de Arquivos](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md), seção "Arquivos órfãos";
- [Contrato OpenAPI — Arquivos](../../04-contratos/openapi/arquivos.openapi.yaml), operações `linkFile` e `unlinkFile` e parâmetro `ResourceType`;
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), `createProperty` e `updateProperty`;
- [TASK-ORG-001](../../09-tasks/backend/task-org-001-foto-da-propriedade-por-filed.md);
- [HLD geral do SURA, seção 5.4](../../02-arquitetura/hld/hld-geral-sura.md#54-comunicação-entre-serviços).

## Requisitos técnicos

- `linkFile` e `unlinkFile` são idempotentes, então a retentativa é segura;
- um arquivo inexistente ou removido recebe HTTP 404 com `FILE_NOT_FOUND` no `linkFile`; o tratamento segue a decisão registrada em Pendências;
- os testes cobrem o cliente com transporte HTTP simulado e a composição local com o `files-api` real.

## Critérios de aceite

- [x] Um cadastro com `photoFileId` registra o vínculo no Serviço de Arquivos, e a foto continua disponível depois da rotina de órfãos executada com a janela vencida. (Ponto 4, composição da branch local `teste/ponto-4` (SURA#101–#111 juntos), pelo ponto de entrada, 2026-10-23, com o `files-api` real: `POST /properties` 201 com a foto liberada gravou o vínculo `property` em `file_links`; com a janela das duas fotos de teste vencida (25 h a menos em `unlinked_at`), `python -m files_api.jobs.remove_orphan_files` removeu só a foto de controle sem vínculo (`removedCount: 1`), e a vinculada continuou `released`, com `getProperty` 200 e a `photoUrl` baixando a imagem.)
- [x] Uma edição que troca a foto vincula a nova e desfaz o vínculo da anterior.
- [x] Uma edição que retira a foto desfaz o vínculo da anterior.
- [x] Uma edição sem mudança de `photoFileId` não chama o Serviço de Arquivos.
- [x] A chamada tem timeout configurado e abre o circuito depois de falhas sucessivas.

## Pendências

> **Decidido por Eduardo Kipper em 2026-10-22:** quando `linkFile` falha (HTTP 404 `FILE_NOT_FOUND` ou Serviço de Arquivos indisponível), o `org-api` salva a propriedade, registra a falha em log estruturado e na auditoria e responde sucesso. A implementação aplica o mesmo tratamento à falha de `unlinkFile`.

> **PENDENTE:** definir se a inativação da propriedade desfaz o vínculo da foto. O contrato não trata o caso.
