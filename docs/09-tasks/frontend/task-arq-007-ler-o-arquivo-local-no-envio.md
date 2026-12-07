---
tipo: task
status: aprovado
identificador: TASK-ARQ-007
modulo: arquivos
area: frontend
execucao: concluida
atualizado_em: 2026-12-04
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-23
tags:
  - tipo/task
  - status/aprovado
  - area/frontend
  - modulo/arquivos
  - execucao/concluida
---

# TASK-ARQ-007 — Ler o arquivo local corretamente no envio pelo aplicativo

## Objetivo

Fazer o aplicativo enviar ao armazenamento o conteúdo real da imagem escolhida, com o tamanho e o `Content-Type` corretos, para que o envio da foto da propriedade e dos arquivos funcione no Android pela URL assinada.

## Contexto

Categoria: frontend. Módulo: Arquivos.

No teste de 2026-10-22, num Galaxy S24 pelo Expo Go, com o catálogo `files` registrado, `createFile` passou a responder 201, mas o envio do binário falhou. Um proxy de diagnóstico na frente do armazenamento de objetos mostrou que o aplicativo mandava um `PUT` com `Content-Type` vazio e corpo de 14 bytes, o texto `File not found`. O armazenamento recusou com `SignatureDoesNotMatch`. Do computador, o mesmo fluxo (`createFile` e `PUT` na URL assinada) respondeu 200.

A causa está em `src/services/files/local-file.js`, na `dev` do `sura-app`: `readLocalFile` faz `fetch(uri).blob()` no `file://` da imagem recortada e não confere `response.ok`. No Android, o corpo de erro volta como se fosse o arquivo, e o `sizeBytes` enviado a `createFile` também sai errado (14). A leitura é usada pela foto da propriedade e pelas telas de Arquivos ([TASK-ARQ-005](../../09-tasks/frontend/task-arq-005-telas-de-arquivos.md)).

## Repositório e branch

- **Repositório:** [`SURA-Team/sura-app`](https://github.com/SURA-Team/sura-app)
- **Branch de trabalho:** `feature/task-arq-007-leitura-do-arquivo-local`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

- Ler o arquivo local de modo que funcione no Android, no iOS e na web, conferindo o resultado da leitura e recusando a leitura que falhar com o erro `FILE_READ_FAILED` já existente;
- calcular `sizeBytes` a partir do conteúdo realmente lido;
- enviar o `PUT` da URL assinada com o `Content-Type` informado em `createFile`, como a assinatura exige;
- cobrir a leitura com testes automatizados, inclusive o caso de leitura que falha.

## Fora do escopo

- O registro do catálogo `files`, na [TASK-ARQ-006](../backend/task-arq-006-registrar-catalogo-de-permissoes-de-arquivos.md);
- o vínculo da foto no `org-api`, na [TASK-ORG-022](../backend/task-org-022-vincular-foto-da-propriedade-no-servico-de-arquivos.md);
- o acesso ao armazenamento de objetos a partir do aparelho, na [TASK-INFRA-019](../infraestrutura/task-infra-019-servicos-reais-no-ambiente-local.md).

## Regras e referências

- [ADR-015 — Fotos pelo Serviço de Arquivos](../../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md), envio em duas etapas pela URL assinada;
- [Contrato OpenAPI — Arquivos](../../04-contratos/openapi/arquivos.openapi.yaml), operação `createFile` (`sizeBytes`, `contentType` e `uploadUrl`);
- documentação versionada do Expo SDK 57, para a leitura de arquivos locais.

## Requisitos técnicos

- A escolha da API de leitura segue a documentação do Expo SDK 57; o projeto já depende de `expo-file-system`;
- uma leitura vazia ou com falha nunca é enviada ao armazenamento.

## Critérios de aceite

- [x] No Android pelo Expo Go, com os serviços reais, a foto da propriedade é enviada, e o `PUT` na URL assinada responde 200.
- [x] O `sizeBytes` enviado a `createFile` é igual ao tamanho do arquivo escolhido.
- [x] O `PUT` leva o mesmo `Content-Type` informado em `createFile`.
- [x] Uma leitura que falha mostra o erro de leitura da tela e não chama `createFile` nem o `PUT`. (Aceito pela evidência dos testes automatizados, por decisão do responsável em 2026-10-23: `local-file.test.js` (arquivo inexistente, vazio ou com erro na leitura recusado com `FILE_READ_FAILED`), "leitura que falha não chama o `createFile` nem o envio" em `files-service.api.test.js` e "mantém os dados e oferece nova tentativa na falha do envio (ARQ 02.12)" em `file-screens.test.js`, no sura-app#43.)
- [x] O envio pelas telas de Arquivos funciona no mesmo aparelho. (2026-10-23, Galaxy S24 pelo Expo Go, `admin@sura.local`, app da branch local `teste/ponto-2-app` contra a composição `teste/ponto-4`: Arquivos › Enviar arquivo com um JPEG de teste gerado para isso (6332 bytes, posto no aparelho pelo `adb` numa pasta própria e apagado logo depois), escolhido no seletor do sistema; `POST /api/v1/files` 201 com `sizeBytes` 6332, a tela mostrou "Arquivo enviado" em verificação, a quarentena liberou o arquivo (`released`) e ele apareceu na lista de Arquivos.)

## Pendências

> **PENDENTE:** confirmar o envio no iOS, que não foi testado em 2026-10-22.
>
> **Decidido (Eduardo Kipper, 2026-10-23):** a Task é aceita só com o Android. O envio no iOS fica aprovado por decisão do responsável, sem teste, porque não há iPhone disponível no momento.
