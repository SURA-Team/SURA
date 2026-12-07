---
tipo: task
status: aprovado
identificador: TASK-DOC-084
modulo:
  - usuarios
  - estrutura-organizacional
area: documentacao
atualizado_em: 2026-12-04
tags:
  - tipo/task
  - status/aprovado
  - area/documentacao
  - modulo/usuarios
  - modulo/estrutura-organizacional
---

# TASK-DOC-084 — Consulta de usuário por identificador para Estrutura Organizacional

## Objetivo

Registrar no contrato de Usuários uma consulta de usuário por identificador consumida por Estrutura Organizacional. Com ela, Estrutura obtém o nome do responsável de uma propriedade e confere se ele é candidato a responsável sem depender dos primeiros resultados de `listPropertyManagerCandidates`.

## Contexto

Categoria: documentação. Módulos: Usuários e Estrutura Organizacional. Origem: decisão de Eduardo Kipper de 2026-11-05 na execução da [TASK-ORG-056 — Adequar o org-api ao contrato de Propriedades](../../09-tasks/backend/task-org-056-conformidade-do-org-api-com-o-contrato-de-propriedades.md).

Hoje, para saber algo de um usuário, Estrutura Organizacional só tem `listPropertyManagerCandidates` no [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml). A operação aceita `limit` de 1 a 50, ordena por nome e não busca por identificador. Por isso o `org-api`:

- responde HTTP 503 ao conferir um `managerId` que está fora dos 50 primeiros candidatos, embora o [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml) preveja 503 só quando o Serviço de Usuários não responde (`createProperty`, `updateProperty` e `activateProperty`);
- devolve `getProperty` sem `managerName` quando o responsável está fora dos 50 primeiros candidatos, quando deixou de ser candidato (por exemplo, bloqueado ou sem `structures.properties.manage`) e quando o Serviço de Usuários não responde.

As duas lacunas estão registradas como PENDENTE na TASK-ORG-056.

Decisão de Eduardo Kipper de 2026-11-05: criar no contrato de Usuários uma consulta por identificador(es) para Estrutura Organizacional. As alternativas descartadas foram ampliar `getUserIdentity`, que hoje só a Auth API consome, e manter a lista de candidatos registrando as ausências.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-084-consulta-de-usuario-por-identificador`
- **Branch base:** `main`
- **Responsável:** Guilherme Fischer

## Escopo

- No Contrato OpenAPI de Usuários, uma operação interna (`x-sura-consumidor: estrutura-organizacional`) que, a partir dos identificadores dos usuários, permita a Estrutura Organizacional:
  - obter o nome do usuário, para o `managerName` de `getProperty`;
  - saber se o usuário é candidato a responsável de propriedade (`managerCandidate`), pelo mesmo critério de `listPropertyManagerCandidates` (situação `active` e perfis que concedem `structures.properties.manage`).
- A operação recebe vários identificadores por chamada, até 100, e responde por qualquer usuário, devolvendo `id`, `name` e `managerCandidate`. Identificador que não existe não gera erro: só não volta na lista. Decisões de Eduardo Kipper de 2026-11-06 (ver Decisões registradas).
- A operação nova com `x-sura-status: APROVADO_NAO_IMPLEMENTADO`, permissão, respostas, erros e exemplos, conforme a seção 8.5 do [Guia para agentes de IA](../../00-governanca/guia-para-agentes-de-ia.md).
- No Contrato OpenAPI de Estrutura Organizacional, a conferência do responsável em `createProperty`, `updateProperty` e `activateProperty` e a origem do `managerName` passam a citar a operação nova, e o HTTP 503 fica restrito à falta de resposta do Serviço de Usuários.

## Fora do escopo

- Implementar a operação no `users-api` e consumi-la no `org-api`. As Tasks de implementação são criadas depois da aprovação dos contratos (ver Dependências).
- Vários responsáveis por propriedade e responsáveis de setor, na TASK-DOC-083.
- Declarar a credencial do serviço chamador na operação nova. O [ADR-031 — Autenticação entre serviços e exposição das rotas internas](../../02-arquitetura/adrs/ADR-031-autenticacao-entre-servicos-e-rotas-internas.md) está aceito, e o [README dos contratos OpenAPI](../../04-contratos/openapi/README.md), seção "Responsabilidades entre serviços", define que as operações com a tag `Interno` não declaram essa credencial até a implementação pela TASK-USER-034.

## Regras e referências

- [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml), operações `listPropertyManagerCandidates` e `getUserIdentity` e schema `PropertyManagerCandidate`;
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), operações `createProperty`, `updateProperty`, `activateProperty` e `getProperty`;
- [TASK-ORG-056 — Adequar o org-api ao contrato de Propriedades](../../09-tasks/backend/task-org-056-conformidade-do-org-api-com-o-contrato-de-propriedades.md), seção Pendências;
- [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md);
- [ADR-031 — Autenticação entre serviços e exposição das rotas internas](../../02-arquitetura/adrs/ADR-031-autenticacao-entre-servicos-e-rotas-internas.md) e [README dos contratos OpenAPI](../../04-contratos/openapi/README.md), seção "Responsabilidades entre serviços";
- [TASK-USER-034 — Autenticação entre serviços e rotas internas](../../09-tasks/backend/task-user-034-autenticacao-entre-servicos-e-rotas-internas.md);
- [Fluxo de alteração do acervo](../../00-governanca/fluxo-de-alteracao-do-acervo.md).

## Dependências

- **Origem:** TASK-ORG-056. A decisão de 2026-11-05 está nos contratos desde o merge do SURA-Team/docs-sura#235, em 2026-11-12.
- **Relacionada:** [TASK-DOC-083 — Definir os responsáveis de propriedade e de setor](task-doc-083-definir-os-responsaveis-de-propriedade-e-de-setor.md), já na `main`, que permite vários responsáveis por propriedade. A consulta recebe vários identificadores por chamada, até 100, e por isso já atende a mais de um responsável.
- **Credencial do serviço chamador:** entra com a [TASK-USER-034 — Autenticação entre serviços e rotas internas](../../09-tasks/backend/task-user-034-autenticacao-entre-servicos-e-rotas-internas.md), que aplica o ADR-031 a todas as operações `Interno`.
- **Destrava**, depois da aprovação dos contratos, duas Tasks de implementação ainda não criadas: a operação no `users-api` e o uso dela no `org-api`, na conferência do responsável e no `managerName`.

## Critérios de aceite

- [ ] O Contrato OpenAPI de Usuários tem uma operação interna, com `x-sura-consumidor: estrutura-organizacional`, que recebe até 100 identificadores de usuário por chamada e devolve, para cada usuário existente, `id`, `name` e `managerCandidate`, pelo critério de `listPropertyManagerCandidates`; identificadores inexistentes não voltam e não geram erro, e mais de 100 identificadores retornam HTTP 400 com `VALIDATION_ERROR`.
- [ ] A operação nova declara permissão ou a ausência dela, respostas de sucesso, erros com status HTTP e exemplos consistentes com o schema, e tem `x-sura-status: APROVADO_NAO_IMPLEMENTADO`.
- [ ] A operação nova está na tag `Interno`, com `security: []`, e o contrato registra, como em `listPropertyManagerCandidates`, que ela não é exposta no gateway de API e que segue o ADR-031 como o README dos contratos o aplica hoje: sem credencial do serviço chamador declarada até a TASK-USER-034, sem `PENDENTE`.
- [ ] O Contrato OpenAPI de Estrutura Organizacional cita a operação nova na conferência do responsável de `createProperty`, `updateProperty` e `activateProperty` e na origem do `managerName`, e prevê HTTP 503 só sem resposta do Serviço de Usuários.
- [ ] Os dois contratos passam na validação OpenAPI usada no repositório.

## Decisões registradas

Por Eduardo Kipper em 2026-11-06, registradas na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes) (decisão ORG-056, itens b2 a b4):

- **Um ou vários identificadores:** vários por chamada, até 100. Identificadores que não existem não dão erro: só não voltam na lista. Motivo: o limite de 100 cobre uma página de listagem com folga.
- **Para quem responde e o que devolve:** qualquer usuário, devolvendo `id`, `name` e se é candidato a responsável (`managerCandidate`). Quem não existe não volta na lista.
- **Autenticação entre serviços:** o mesmo padrão de `listPropertyManagerCandidates`: sem credencial (`security: []`) e não exposta no gateway de API. O ADR-031 foi aceito em 2026-11-12, e o README dos contratos mantém esse padrão nas operações `Interno` até a implementação pela TASK-USER-034. Confirmado por Guilherme Fischer, executor da Task, na revisão do SURA-Team/docs-sura#236 em 2026-11-15.

## Pendências

Nenhuma.
