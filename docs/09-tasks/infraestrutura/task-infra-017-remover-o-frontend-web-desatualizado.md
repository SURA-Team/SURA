---
tipo: task
status: aprovado
identificador: TASK-INFRA-017
area: infraestrutura
atualizado_em: 2026-10-18
aprovado_por:  Eduardo Kipper
aprovado_em: 2026-10-18
tags:
  - tipo/task
  - status/aprovado
  - area/infraestrutura
---

# TASK-INFRA-017 — Remover do `SURA` o frontend web desatualizado

## Objetivo

Remover do repositório `SURA` o frontend web em `apps/web/` e tudo o que existe só para construí-lo, testá-lo ou executá-lo, para que o monorepo deixe de manter um cliente que não acompanha os contratos vigentes.

## Contexto

Área de Infraestrutura. O `apps/web/` foi criado antes do acervo do `docs-sura` e não acompanhou as decisões posteriores. Ele chama as rotas sem o prefixo `/api/v1` do [ADR-012](../../../docs/02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md) e envia chaves em `PascalCase` (`Email`, `ResetToken`, `NewPassword`), contrárias ao [ADR-010](../../../docs/02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md). O login dele já não funciona contra o `auth-api`, que espera `email`, `password` e `deviceIdentifier` desde a [TASK-AUTH-016](../../../docs/09-tasks/backend/task-auth-016-refresh-token-por-dispositivo.md). Depois da [TASK-AUTH-023 — Migrar o auth-api para camelCase e /api/v1](../../../docs/09-tasks/backend/task-auth-023-migrar-para-camelcase-e-api-v1.md), nenhuma das telas dele funciona mais.

A decisão de remover, em vez de migrar, foi tomada por Eduardo Kipper em 2026-10-16, durante a execução da TASK-AUTH-023. Nenhuma Task aprovada prevê a manutenção do `apps/web/`. A [TASK-AUTH-024](../../../docs/09-tasks/frontend/task-auth-024-acompanhar-migracao-no-aplicativo.md) trata só do aplicativo React Native.

No `SURA`, a branch `dev` mantém o frontend web nos seguintes pontos:

| Ponto | O que faz |
| --- | --- |
| `apps/web/` | Código do frontend: login, esqueci a senha e redefinição de senha |
| `infra/docker/web.Dockerfile` | Imagem do frontend |
| Serviço `web` em `infra/compose/docker-compose.yml` | Executa o frontend na porta `5173` |
| Chaves `VITE_*` em `infra/compose/.env.example` | Configuração do frontend na composição |
| `.github/workflows/ci.yml` | Filtro `web`, job de lint, teste e build do frontend e build da imagem `sura-web` |
| `README.md` e `AGENTS.md` do `SURA` | Comandos `npm --prefix apps/web`, porta `5173` e a validação do frontend |

## Escopo

- Remover o diretório `apps/web/`;
- remover `infra/docker/web.Dockerfile` e o serviço `web` da composição local;
- remover do `infra/compose/.env.example` as chaves usadas só pelo frontend (`VITE_APP_TITLE`, `VITE_API_BASE_URL` e `VITE_APP_ENV`);
- remover do `.github/workflows/ci.yml` o filtro, o job e o build de imagem do frontend web, e retirar `apps/web/` do filtro de imagens Docker;
- atualizar o `README.md` e o `AGENTS.md` do `SURA`, retirando os comandos, a porta, a estrutura de diretórios e a validação do frontend web.

## Fora do escopo

- O aplicativo React Native, que fica em repositório próprio;
- a decisão de ter ou não um cliente web no futuro, que não muda com esta entrega;
- o link do e-mail de redefinição de senha e a origem de CORS do `auth-api`, ambos apontando para `http://localhost:5173`, conforme a pendência abaixo;
- a documentação legada em `docs/dev/`, cuja classificação é feita pela [TASK-DOC-028](../../../docs/09-tasks/documentacao/task-doc-028-incorporar-documentacao-do-backend-e-do-aplicativo.md);
- o comentário do modelo de e-mail do `auth-api` que cita `apps/web/src/styles/tokens/colors.css` como origem das cores. As cores estão copiadas no próprio modelo e não dependem do arquivo removido.

## Regras e referências

- [ADR-010 — camelCase nos contratos públicos](../../../docs/02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md);
- [ADR-012 — Versionamento em /api/v1](../../../docs/02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md);
- [ADR-022 — Ambiente de desenvolvimento local](../../../docs/02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md), quanto à composição local;
- [TASK-AUTH-023 — Migrar o auth-api para camelCase e /api/v1](../../../docs/09-tasks/backend/task-auth-023-migrar-para-camelcase-e-api-v1.md);
- [TASK-INFRA-003 — Compor o ambiente de desenvolvimento local](../../../docs/09-tasks/infraestrutura/task-infra-003-compor-o-ambiente-de-desenvolvimento-local.md), que incluiu o frontend na composição.

## Dependências

Não há bloqueio. A TASK-AUTH-023 já recebeu merge na `dev` pelo [SURA-Team/SURA#65](https://github.com/SURA-Team/SURA/pull/65), e o frontend web não funciona contra ela.

A [TASK-INFRA-015 — Ponto de entrada único no ambiente de desenvolvimento local](../../../docs/09-tasks/infraestrutura/task-infra-015-ponto-de-entrada-unico-no-ambiente-local.md) cita o frontend web no objetivo e em um critério de aceite. Se esta Task for concluída antes, a TASK-INFRA-015 precisa ser revista, conforme a pendência abaixo.

## Requisitos técnicos

- A remoção não altera código dos serviços Python;
- a composição local continua subindo com um único comando, sem o serviço `web`;
- o CI continua passando sem o job do frontend web.

## Critérios de aceite

- [ ] O diretório `apps/web/` e o arquivo `infra/docker/web.Dockerfile` não existem mais no `SURA`.
- [ ] A composição local sobe com um único comando, sem o serviço `web`, e o `auth-api` fica saudável.
- [ ] O `infra/compose/.env.example` não contém chave `VITE_*`.
- [ ] O `.github/workflows/ci.yml` não contém referência a `apps/web` nem à imagem `sura-web`, e o CI do pull request passa.
- [ ] Uma busca por `apps/web` no `SURA`, fora de `docs/dev/` e do comentário do modelo de e-mail do `auth-api`, não retorna ocorrência.
- [ ] O `README.md` e o `AGENTS.md` do `SURA` não citam a porta `5173` nem comandos `npm --prefix apps/web`.

## Pendências

> **PENDENTE:** definir o destino do link do e-mail de redefinição de senha. O `auth-api` monta o link com `PASSWORD_RESET_URL_BASE`, cujo padrão é `http://localhost:5173/reset-password`, a tela do frontend web removida. O [ADR-014](../../../docs/02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md) troca o link por um código de seis dígitos, implementado pela [TASK-AUTH-027](../../../docs/09-tasks/backend/task-auth-027-recuperacao-de-senha-em-tres-etapas.md). Até ela, o link do e-mail não abre nenhuma tela no ambiente local.

> **PENDENTE:** definir se o padrão de `CORS_ALLOWED_ORIGINS` do `auth-api` (`http://localhost:5173`) continua necessário sem o frontend web. O aplicativo React Native não depende de CORS. A mudança altera o `auth-api` e deve ser decidida pelo responsável pelo módulo de Autenticação e Acessos.

> **PENDENTE:** revisar a TASK-INFRA-015, que ainda menciona o frontend web no objetivo e no critério sobre a URL base no `README.md` do `SURA`. A revisão segue o fluxo de `rascunhos/` e depende de aprovação humana.
