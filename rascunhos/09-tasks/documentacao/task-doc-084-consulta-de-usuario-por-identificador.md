---
tipo: task
status: rascunho
identificador: TASK-DOC-084
modulo:
  - usuarios
  - estrutura-organizacional
area: documentacao
atualizado_em: 2026-11-05
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - area/documentacao
  - modulo/usuarios
  - modulo/estrutura-organizacional
---

# TASK-DOC-084 — Consulta de usuário por identificador para Estrutura Organizacional

## Objetivo

Registrar no contrato de Usuários uma consulta de usuário por identificador consumida por Estrutura Organizacional. Com ela, Estrutura obtém o nome do responsável de uma propriedade e confere se ele é candidato a responsável sem depender dos primeiros resultados de `listPropertyManagerCandidates`.

## Contexto

Categoria: documentação. Módulos: Usuários e Estrutura Organizacional. Origem: decisão de Eduardo Kipper de 2026-11-05 na execução da [TASK-ORG-056 — Adequar o org-api ao contrato de Propriedades](../../../docs/09-tasks/backend/task-org-056-conformidade-do-org-api-com-o-contrato-de-propriedades.md).

Hoje, para saber algo de um usuário, Estrutura Organizacional só tem `listPropertyManagerCandidates` no [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml). A operação aceita `limit` de 1 a 50, ordena por nome e não busca por identificador. Por isso o `org-api`:

- responde HTTP 503 ao conferir um `managerId` que está fora dos 50 primeiros candidatos, embora o [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) preveja 503 só quando o Serviço de Usuários não responde (`createProperty`, `updateProperty` e `activateProperty`);
- devolve `getProperty` sem `managerName` quando o responsável está fora dos 50 primeiros candidatos, quando deixou de ser candidato (por exemplo, bloqueado ou sem `structures.properties.manage`) e quando o Serviço de Usuários não responde.

As duas lacunas estão registradas como PENDENTE na TASK-ORG-056.

Decisão de Eduardo Kipper de 2026-11-05: criar no contrato de Usuários uma consulta por identificador(es) para Estrutura Organizacional. As alternativas descartadas foram ampliar `getUserIdentity`, que hoje só a Auth API consome, e manter a lista de candidatos registrando as ausências.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-084-consulta-de-usuario-por-identificador`
- **Branch base:** `main`
- **Responsável:** PENDENTE

## Escopo

- No Contrato OpenAPI de Usuários, uma operação interna (`x-sura-consumidor: estrutura-organizacional`) que, a partir do identificador do usuário, permita a Estrutura Organizacional:
  - obter o nome do usuário, para o `managerName` de `getProperty`;
  - saber se o usuário é candidato a responsável de propriedade, pelo mesmo critério de `listPropertyManagerCandidates` (situação `active` e perfis que concedem `structures.properties.manage`).
- A operação nova com `x-sura-status: APROVADO_NAO_IMPLEMENTADO`, permissão, respostas, erros e exemplos, conforme a seção 8.5 do [Guia para agentes de IA](../../../docs/00-governanca/guia-para-agentes-de-ia.md).
- No Contrato OpenAPI de Estrutura Organizacional, a conferência do responsável em `createProperty`, `updateProperty` e `activateProperty` e a origem do `managerName` passam a citar a operação nova, e o HTTP 503 fica restrito à falta de resposta do Serviço de Usuários.

## Fora do escopo

- Implementar a operação no `users-api` e consumi-la no `org-api`. As Tasks de implementação são criadas depois da aprovação dos contratos (ver Dependências).
- Vários responsáveis por propriedade e responsáveis de setor, na TASK-DOC-083.
- A autenticação entre serviços, que depende do ADR ainda não criado (ver Pendências).

## Regras e referências

- [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml), operações `listPropertyManagerCandidates` e `getUserIdentity` e schema `PropertyManagerCandidate`;
- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), operações `createProperty`, `updateProperty`, `activateProperty` e `getProperty`;
- [TASK-ORG-056 — Adequar o org-api ao contrato de Propriedades](../../../docs/09-tasks/backend/task-org-056-conformidade-do-org-api-com-o-contrato-de-propriedades.md), seção Pendências;
- [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../../docs/02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md);
- [Fluxo de alteração do acervo](../../../docs/00-governanca/fluxo-de-alteracao-do-acervo.md).

## Dependências

- **Origem:** TASK-ORG-056. A conclusão dela está no PR SURA-Team/docs-sura#235, que registra a decisão de 2026-11-05.
- **Relacionada:** TASK-DOC-083, que permite vários responsáveis por propriedade. Ela está aprovada na branch `docs/task-doc-051-matriz-de-permissoes-da-estrutura` e ainda não chegou à `main`. Se chegar antes, a consulta precisa atender a mais de um responsável.
- **Destrava**, depois da aprovação dos contratos, duas Tasks de implementação ainda não criadas: a operação no `users-api` e o uso dela no `org-api`, na conferência do responsável e no `managerName`.

## Critérios de aceite

- [ ] O Contrato OpenAPI de Usuários tem uma operação interna, com `x-sura-consumidor: estrutura-organizacional`, que recebe o identificador do usuário e devolve o nome dele e se ele é candidato a responsável de propriedade, pelo critério de `listPropertyManagerCandidates`.
- [ ] A operação nova declara permissão ou a ausência dela, respostas de sucesso, erros com status HTTP e exemplos consistentes com o schema, e tem `x-sura-status: APROVADO_NAO_IMPLEMENTADO`.
- [ ] O Contrato OpenAPI de Estrutura Organizacional cita a operação nova na conferência do responsável de `createProperty`, `updateProperty` e `activateProperty` e na origem do `managerName`, e prevê HTTP 503 só sem resposta do Serviço de Usuários.
- [ ] Os dois contratos passam na validação OpenAPI usada no repositório.
- [ ] A alteração segue o Fluxo de alteração do acervo e está submetida ao autor de cada contrato para aprovação.

## Pendências

> **PENDENTE:** definir se a consulta recebe um identificador por chamada ou vários. A listagem de propriedades não traz `managerName` hoje porque exigiria uma chamada por página; com vários identificadores, ela poderia trazer. Decisão de quem pediu a Task, a registrar no contrato de Usuários.

> **PENDENTE:** definir os campos devolvidos além do nome e da condição de candidato (por exemplo, a situação do usuário) e se a consulta responde por qualquer usuário ou só pelos candidatos. Decisão de quem pediu a Task, a registrar no contrato de Usuários.

> **PENDENTE:** a autenticação do serviço chamador e a exposição no API Gateway dependem do ADR de autenticação entre serviços, ainda não criado, como em `listPropertyManagerCandidates` e `getUserIdentity`.
