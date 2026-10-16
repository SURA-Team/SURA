---
tipo: task
status: rascunho
identificador: TASK-INFRA-016
modulo: arquivos
area: infraestrutura
atualizado_em: 2026-10-16
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-16
tags:
  - tipo/task
  - status/rascunho
  - area/infraestrutura
  - modulo/arquivos
  - execucao/concluida
execucao: concluida
---

# TASK-INFRA-016 — Serviço de Arquivos e rotina da quarentena no ambiente local

## Objetivo

Colocar o Serviço de Arquivos (`files-api`) na composição do ambiente de desenvolvimento local e agendar nela a rotina de verificação da quarentena, para que um arquivo enviado saia da quarentena sem nenhuma execução manual.

## Contexto

Área de Infraestrutura, módulo de Arquivos. A [TASK-ARQ-002](../../../docs/09-tasks/backend/task-arq-002-quarentena-e-verificacao-de-conteudo.md) implementou a quarentena do [ADR-023](../../../docs/02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md) e a rotina `python -m files_api.jobs.verify_quarantine`, mas nenhuma Task previa quem a executa no ambiente local. Sem a rotina, nenhum arquivo enviado sai da quarentena, e a foto da propriedade da [TASK-ORG-012](../../../docs/09-tasks/frontend/task-org-012-telas-de-propriedades.md) fica travada.

Agendar a rotina exige o `files-api` na composição: a rotina só enxerga os arquivos enviados quando os registros ficam no PostgreSQL, porque com o repositório em memória cada processo tem os próprios registros. O `files-api` também depende do mock de Autenticação e Acessos e do ponto de entrada local, entregues pela [TASK-INFRA-015](../../../docs/09-tasks/infraestrutura/task-infra-015-ponto-de-entrada-unico-no-ambiente-local.md).

A criação desta Task, separada da TASK-INFRA-015, e o agendamento da rotina como serviço da composição, em laço, foram decididos pelo Tech Lead, Eduardo Kipper, em 15/10/2026, no [PR SURA-Team/SURA#63](https://github.com/SURA-Team/SURA/pull/63).

## Repositório e branch

- Repositório da entrega: `SURA-Team/SURA`, PR [#63](https://github.com/SURA-Team/SURA/pull/63), contra a `dev`;
- branch: `infraestrutura/task-infra-016-servico-de-arquivos-no-ambiente-local`, com o mesmo nome no `docs-sura`.

## Escopo

- `files-api` na composição local, com imagem própria, banco `sura_arquivos`, migrations aplicadas ao subir, buckets de quarentena e de liberados e a varredura simulada da TASK-ARQ-002;
- serviço da composição que executa a rotina de verificação da quarentena em laço, com intervalo configurável;
- roteamento de `/api/v1/files` pelo ponto de entrada local para o `files-api`;
- `org-api` apontando para o `files-api` real, no lugar do mock de Arquivos;
- chaves novas no arquivo de exemplo da composição e instruções de uso no `README.md` do `SURA` e no `README.md` do `files-api`.

## Fora do escopo

- Agendamento da rotina de limpeza de órfãos (`remove_orphan_files`);
- agendamento da rotina nos ambientes da AWS;
- integração com o serviço real de varredura, tratada fora da TASK-ARQ-002, conforme a pendência registrada nela;
- inclusão da permissão `files.files.create` no exemplo de `GET /auth/me/permissions` do [contrato de Autenticação e Acessos](../../../docs/04-contratos/openapi/autenticacao-e-acessos.openapi.yaml);
- alterações de código Python no `files-api` e no `org-api`.

## Regras e referências

- [ADR-023 — Verificação de conteúdo e antimalware dos arquivos](../../../docs/02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md), quanto à janela de 15 minutos da varredura;
- [ADR-001 — Persistência por microsserviço](../../../docs/02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md), quanto ao banco próprio do Serviço de Arquivos;
- [ADR-012 — Versionamento em /api/v1](../../../docs/02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md), quanto à ausência de reescrita de caminho;
- [ADR-021 — Mocks de dependências entre serviços](../../../docs/02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md), quanto aos limites da varredura simulada e do mock de Autenticação e Acessos;
- [ADR-022 — Ambiente de desenvolvimento local](../../../docs/02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md);
- [TASK-ARQ-002 — Quarentena e verificação de conteúdo dos arquivos](../../../docs/09-tasks/backend/task-arq-002-quarentena-e-verificacao-de-conteudo.md);
- [TASK-INFRA-015 — Ponto de entrada único no ambiente de desenvolvimento local](../../../docs/09-tasks/infraestrutura/task-infra-015-ponto-de-entrada-unico-no-ambiente-local.md).

## Dependências

Bloqueada por:

- [TASK-ARQ-002](../../../docs/09-tasks/backend/task-arq-002-quarentena-e-verificacao-de-conteudo.md), entregue no PR [SURA-Team/SURA#59](https://github.com/SURA-Team/SURA/pull/59), que implementa a rotina;
- [TASK-INFRA-015](../../../docs/09-tasks/infraestrutura/task-infra-015-ponto-de-entrada-unico-no-ambiente-local.md), entregue no PR [SURA-Team/SURA#58](https://github.com/SURA-Team/SURA/pull/58), que traz o ponto de entrada e o mock de Autenticação e Acessos.

O PR de código desta Task só recebe merge depois desses dois.

Desbloqueia o envio da foto da propriedade na [TASK-ORG-012](../../../docs/09-tasks/frontend/task-org-012-telas-de-propriedades.md), ressalvada a pendência de permissão abaixo.

## Requisitos técnicos

- O `files-api` usa o repositório em PostgreSQL, e não em memória, para que a rotina e o serviço vejam os mesmos registros;
- o intervalo da rotina é configurável e o valor padrão fica abaixo da janela de 15 minutos do ADR-023;
- uma passagem da rotina com falha não interrompe as passagens seguintes;
- o `files-api` não publica porta própria: o acesso é pelo ponto de entrada;
- o ponto de entrada não reescreve o prefixo `/api/v1` ao encaminhar para o `files-api`, conforme o ADR-012;
- a varredura simulada só é selecionada com o ambiente local, conforme a TASK-ARQ-002;
- o arquivo de configuração com valores não é versionado; o de exemplo é.

## Critérios de aceite

- [x] Um único comando sobe a composição com o `files-api`, o serviço da rotina da quarentena, o `org-api` e o ponto de entrada, todos saudáveis.
- [x] Uma requisição `POST /api/v1/files` pelo ponto de entrada responde HTTP 201, com o arquivo em `quarantined` e a URL de envio.
- [x] O envio do binário pela URL de envio responde HTTP 200.
- [x] Sem nenhuma execução manual, o arquivo enviado passa a `released`, e o log do serviço da rotina registra a verificação.
- [x] `GET /api/v1/files/{fileId}/read-url` pelo ponto de entrada devolve a URL de leitura, e a leitura por ela responde HTTP 200.
- [x] `/api/v1/properties` pelo ponto de entrada continua respondendo pelo `org-api`.
- [x] O `org-api` consulta o `files-api` real, e não o mock de Arquivos.
- [x] O arquivo de exemplo da composição lista as chaves novas, sem valor real.
- [x] O `README.md` do `SURA` explica o Serviço de Arquivos e a rotina da quarentena no ambiente local, e o `README.md` do `files-api` registra a rotina e os limites.

## Pendências

> **PENDENTE:** pelo mock de Autenticação e Acessos, `POST /api/v1/files` responde HTTP 403, porque o exemplo de `GET /auth/me/permissions` no [contrato de Autenticação e Acessos](../../../docs/04-contratos/openapi/autenticacao-e-acessos.openapi.yaml) só concede permissões de propriedades. A verificação do PR #63 usou uma cópia local do contrato com `files.files.create`, sem versioná-la. Definir se o exemplo do contrato passa a incluir a permissão ou se o envio fica bloqueado até a [TASK-AUTH-018](../../../docs/09-tasks/backend/task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md). Isso afeta a TASK-ORG-012.

> **PENDENTE:** as URLs assinadas usam `localhost:9000`, que o aplicativo no emulador Android ou em aparelho físico não alcança. O `README.md` do `SURA` documenta o ajuste manual. Definir se o ambiente local deve oferecer uma configuração própria para o aplicativo.

> **PENDENTE:** a rotina de limpeza de órfãos continua sem agendamento no ambiente local. Definir se ela entra em Task própria.
