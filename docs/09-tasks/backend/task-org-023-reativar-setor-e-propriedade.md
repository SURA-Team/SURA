---
tipo: task
status: aprovado
identificador: TASK-ORG-023
modulo: estrutura-organizacional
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
  - execucao/concluida
---

# TASK-ORG-023 — Reativar setor e propriedade no org-api

## Objetivo

Implementar no `org-api` as operações `activateSector` e `activateProperty`, conforme o contrato atualizado pela TASK-DOC-047, para que setores e propriedades inativos possam voltar a ser usados.

## Contexto

Categoria: backend. Módulo: Estrutura Organizacional.

Na `dev` do `SURA`, em 2026-10-23, o `org-api` reativa cargo (`POST /job-titles/{id}/activate`, `job_title_service.activate`), mas não tem rota de reativação de setor nem de propriedade. A edição da propriedade recusa entrar e sair de `inactive` (`_ensure_status_change_allowed`, em `property_service.py`), conforme a `RN-ORG-199`. No teste manual de 2026-10-22, a equipe não conseguiu reativar um setor inativado.

As operações e seus códigos de erro ainda não existem no contrato: são definidos pela [TASK-DOC-047](../documentacao/task-doc-047-registrar-reativacao-de-setor-e-propriedade-no-contrato.md), da qual esta Task depende.

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/org-api`
- **Branch de trabalho:** `backend/task-org-023-reativar-setor-e-propriedade`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

- Implementar `activateSector` e `activateProperty` como o contrato definir, no modelo de `activateJobTitle`: verificação de permissão, controle otimista quando o contrato exigir, mudança de situação, resposta com o recurso e o `ETag`, e evento de auditoria;
- na propriedade, voltar à situação que o contrato definir;
- não restaurar vínculos, responsáveis nem convites encerrados na inativação;
- na inativação da propriedade, encerrar o responsável (`RN-ORG-21`), com o histórico do encerramento na auditoria (`RN-ORG-23`), por decisão de Eduardo Kipper de 2026-10-23;
- conferir o `managerId` no cadastro, na edição e na reativação da propriedade em `listPropertyManagerCandidates` do Serviço de Usuários (é candidato o usuário `active` com `structures.properties.manage`), com timeout, retentativa e circuit breaker, sem cache; quem não é candidato recebe HTTP 400 `VALIDATION_ERROR` em `managerId`, e, sem resposta do Serviço de Usuários, a resposta é HTTP 503 e nada é gravado, por decisão de Eduardo Kipper de 2026-10-23.

## Fora do escopo

- A definição do contrato, na TASK-DOC-047;
- as telas, na [TASK-ORG-024](../frontend/task-org-024-reativar-cargo-setor-e-propriedade-no-aplicativo.md);
- a reativação de cargo, já implementada.

## Regras e referências

- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), operações `activateSector` e `activateProperty` depois da TASK-DOC-047;
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão), `RN-ORG-10`, `RN-ORG-27` a `RN-ORG-30`, `RN-ORG-70` e `RN-ORG-71`;
- [ADR-008 — Retenção e integridade da auditoria](../../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md);
- [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md);
- [TASK-ORG-008](../../09-tasks/backend/task-org-008-implementar-cadastro-e-manutencao-de-propriedades.md) e [TASK-ORG-009](../../09-tasks/backend/task-org-009-implementar-cadastro-e-manutencao-de-setores.md), que implementaram as inativações.

## Requisitos técnicos

- Os códigos de erro, a permissão e o controle otimista seguem exatamente o contrato publicado pela TASK-DOC-047;
- a reativação gera evento de auditoria com os campos do ADR-008, como a inativação.

## Critérios de aceite

- [x] `POST /sectors/{id}/activate` com a permissão do contrato reativa um setor inativo e devolve o setor com situação ativa.
- [x] `POST /properties/{id}/activate` com a permissão do contrato reativa uma propriedade inativa e devolve a propriedade na situação definida no contrato.
- [x] Sem a permissão, as duas operações retornam HTTP 403 com `FORBIDDEN`, sem alterar nada.
- [x] Reativar um setor ou uma propriedade já ativos responde como o contrato definir.
- [x] Um identificador inexistente retorna HTTP 404 com o código de não encontrado do recurso.
- [x] Quando o contrato exigir `If-Match`, um `ETag` desatualizado retorna HTTP 412 e a ausência do cabeçalho retorna HTTP 428.
- [x] Depois da reativação, o setor não volta a nenhum tipo de propriedade nem a nenhuma propriedade de que tenha saído, e a propriedade não recupera responsáveis nem convites.
- [x] Cada reativação gera evento de auditoria.

## Pendências

> **Decidido por Eduardo Kipper em 2026-10-22:** as reativações seguem o modelo das inativações: permissão `structures.sectors.update` e `structures.properties.update`, `If-Match` obrigatório, HTTP 409 `SECTOR_ALREADY_ACTIVE` para o setor ativo e `PROPERTY_NOT_INACTIVE` para a propriedade `active` ou em `implementation`, e a propriedade volta sempre como `active`. `activateProperty` exige o responsável (`managerId`) no corpo e responde HTTP 400 `VALIDATION_ERROR` sem ele (ADR-011).

> **PENDENTE:** a implementação seguiu o contrato da TASK-DOC-047 ainda em rascunho ([docs-sura#175](https://github.com/SURA-Team/docs-sura/pull/175)). Esta cópia só pode ser aprovada depois do merge daquele PR.

> **PENDENTE:** `listPropertyManagerCandidates`, no contrato de Usuários, não busca por identificador. O `org-api` pede a lista sem `query`, com o `limit` máximo (50), e procura o `managerId` nela; quando a lista vem cheia sem o `managerId`, o resultado não é conclusivo, e a escrita responde HTTP 503. Com mais de 50 candidatos, um responsável válido pode ser recusado. Resolver com uma busca por identificador no contrato de Usuários.
