---
tipo: task
status: aprovado
identificador: TASK-USER-034
modulo:
  - usuarios
  - arquivos
area: backend
atualizado_em: 2026-12-04
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/usuarios
  - modulo/arquivos
---

# TASK-USER-034 — Proteger as rotas internas com a autenticação entre serviços

## Objetivo

Implementar a autenticação entre serviços e a política de exposição das rotas internas que o ADR proposto pela TASK-DOC-074 definir, depois de aceito, para que o vínculo da foto da propriedade e da foto de perfil funcione fora do ambiente local.

## Contexto

Categoria: backend. Módulos: Usuários e Arquivos. Origem: levantamento de impactos da revisão de telas de 2026-10-28.

- A autenticação entre serviços está PENDENTE em todos os contratos e no [README dos contratos OpenAPI](../../../docs/04-contratos/openapi/README.md) (status: em revisão).
- As rotas de consumo interno do `users-api` não exigem principal (`api/routes.py:356-487`). `listPropertyManagerCandidates`, por exemplo, não é exposta no gateway de API enquanto não exigir credencial, conforme o próprio contrato.
- As rotas internas do `files-api` (`issueFileReadUrl`, `linkFile` e `unlinkFile`) respondem HTTP 404 fora de `local` e `test` (`api/routes/files.py:96-111`). Por isso, a foto da propriedade e a foto de perfil não são vinculadas em homologação e produção.

A TASK-DOC-074 propõe o ADR-031 com o mecanismo de autenticação serviço a serviço e a política de exposição por ambiente.

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviços `services/users-api` e `services/files-api` (e os serviços chamadores afetados)
- **Branch de trabalho:** `backend/task-user-034-autenticacao-entre-servicos-e-rotas-internas`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

Conforme o ADR-031 aceito:

- autenticação do serviço chamador nas rotas internas do `users-api` e do `files-api`;
- envio da credencial pelos serviços chamadores;
- remoção da restrição de ambiente do `files-api`, substituída pela política de exposição definida;
- atualização dos testes das rotas internas.

## Fora do escopo

- A definição do mecanismo, no ADR-031;
- a exposição das rotas internas no gateway de API, se o ADR-031 a tratar em Task de infraestrutura própria.

## Regras e referências

- [Contrato OpenAPI — Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml), operações com tag `Interno`;
- [Contrato OpenAPI — Arquivos](../../../docs/04-contratos/openapi/arquivos.openapi.yaml), operações `issueFileReadUrl`, `linkFile` e `unlinkFile`;
- [README dos contratos OpenAPI](../../../docs/04-contratos/openapi/README.md) (status: em revisão), seção "Responsabilidades entre serviços";
- [ADR-015 — Fotos pelo Serviço de Arquivos](../../../docs/02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md);
- [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../../docs/02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md).

## Requisitos técnicos

- Respostas de erro no envelope dos contratos;
- testes de contrato das rotas internas, com e sem a credencial de serviço.

## Dependências

- **Bloqueante:** TASK-DOC-074, com o ADR-031 aceito e os contratos atualizados.
- **Bloqueante:** [TASK-AUTH-044 — Emitir o token de serviço e proteger as rotas internas da Auth API](task-auth-044-token-de-servico-e-rotas-internas-da-auth-api.md), para os critérios 2 e 3, que ficaram abertos na primeira parte desta Task (`SURA-Team/SURA#126`): os serviços chamadores obtêm o token de serviço na Auth API. A decisão 3 do #126 deixou a emissão para essa Task, onde também ficam as rotas internas do `auth-api`.
- **Destrava** a foto de perfil de [TASK-USER-029](../../../docs/09-tasks/frontend/task-user-029-atualizar-o-autocadastro-no-primeiro-acesso.md) fora do ambiente local, e o vínculo da foto da propriedade em homologação.

## Critérios de aceite

- [ ] As rotas internas do `users-api` e do `files-api` recusam a chamada sem a credencial de serviço definida no ADR-031, com o código de erro registrado no contrato.
- [ ] Com a credencial válida, as rotas internas respondem em todos os ambientes previstos na política de exposição.
- [ ] Em homologação, o cadastro de propriedade com foto e o autocadastro com foto de perfil terminam com o arquivo vinculado, verificado por teste de integração em ambiente não local.
- [ ] Os testes de contrato cobrem chamada sem credencial, com credencial inválida e com credencial válida.

## Pendências

> **PENDENTE:** mecanismo de autenticação serviço a serviço e política de exposição das rotas internas por ambiente, a propor no ADR-031 pela TASK-DOC-074. Esta Task só começa com o ADR aceito.
