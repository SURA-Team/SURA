---
tipo: task
status: aprovado
identificador: TASK-DOC-057
modulo:
  - estrutura-organizacional
  - usuarios
area: documentacao
atualizado_em: 2026-10-28
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-28
tags:
  - tipo/task
  - status/aprovado
  - area/documentacao
  - modulo/estrutura-organizacional
  - modulo/usuarios
---

# TASK-DOC-057 — Definir o filtro de situação e o status múltiplo nas listagens

## Objetivo

Levar à UX e ao PO a decisão sobre as opções do filtro de situação das listas de Estrutura Organizacional e de Usuários e sobre o filtro por mais de um `status`, e registrá-la nas especificações, nas regras e nos contratos.

## Contexto

Categoria: documentação. Módulos: Estrutura Organizacional e Usuários. Origem: levantamento de impactos da revisão de telas de 2026-10-28.

- Os frames PROP 01.1, SET 01.7 e CARG 01.7 da REVIEW TELAS mostram "Todas / Ativas / Inativas", contra a decisão de Bianca Volpato de 2026-10-23, na seção 4.1 da [Especificação de UX/UI — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md): "Situação" sem a opção "Todas", com "Ativas" por padrão.
- O [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) aceita um `status` por vez, e a `RN-ORG-169` diz que, sem `status`, a lista traz as ativas e as em implantação.
- "Em implantação" sumiu do filtro e dos selos nos frames.
- Em Usuários, "Convite pendente" reúne `invited` e `invitation_expired`, e o aplicativo faz uma requisição por status e junta as páginas no cliente (`sura-app`, `users-service.api.js:52-78`).

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-057-filtro-de-situacao-nas-listagens`
- **Branch base:** `main`
- **Responsável:** PENDENTE

## Escopo

- Levar à UX e ao PO as perguntas da seção Pendências e registrar as respostas, com quem decidiu e a data;
- registrar as opções do filtro de situação por entidade na seção 4.1 da Especificação de UX/UI de Estrutura Organizacional e na [Especificação de UX/UI — Usuários](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md);
- registrar na `RN-ORG-169`, nas [Regras de Negócio — Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão), o comportamento decidido;
- registrar nos contratos de Estrutura Organizacional e de [Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml) se o parâmetro `status` aceita mais de um valor, ou a decisão de não aceitar;
- propor as novas versões dos documentos `aprovado` em `rascunhos/`, no caminho espelhado; editar as regras de negócio no lugar.

## Fora do escopo

- Escolher as opções do filtro sem decisão;
- implementar o status múltiplo, na TASK-ORG-050 e na TASK-USER-037;
- revisar as Tasks visuais afetadas, na TASK-DOC-079.

## Regras e referências

- `RN-ORG-169`, nas [Regras de Negócio — Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão);
- [Especificação de UX/UI — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), seção 4.1;
- [Especificação de UX/UI — Usuários](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md), seções 4.1 e 9;
- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) e [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml), parâmetro `status` de `listProperties`, `listSectors`, `listJobTitles` e `listUsers`.

## Dependências

- Decisão da UX e do PO;
- destrava a TASK-ORG-050 (status múltiplo no backend) e a TASK-USER-037;
- afeta as Tasks visuais [TASK-ORG-029](../../../docs/09-tasks/frontend/task-org-029-atualizar-a-lista-de-propriedades.md), [TASK-ORG-036](../../../docs/09-tasks/frontend/task-org-036-atualizar-a-lista-de-setores.md), [TASK-ORG-041](../../../docs/09-tasks/frontend/task-org-041-atualizar-a-lista-de-cargos.md) e [TASK-USER-023](../../../docs/09-tasks/frontend/task-user-023-atualizar-a-lista-de-usuarios.md), cuja revisão fica na TASK-DOC-079.

## Critérios de aceite

- [ ] As opções do filtro de situação estão registradas para propriedade, setor, cargo e usuário, indicando onde aparece "Em implantação" no filtro e nos selos.
- [ ] A presença ou ausência da opção "Todas" está registrada, com referência à decisão de 2026-10-23.
- [ ] O contrato de cada listagem citada declara se `status` aceita múltiplos valores, ou a decisão de não aceitar está registrada com a alternativa para "Convite pendente".
- [ ] A `RN-ORG-169` está coerente com a decisão.
- [ ] Cada decisão traz quem decidiu e a data; o que não foi decidido continua como `PENDENTE`.

## Pendências

> **PENDENTE:** opções do filtro de situação por entidade e presença de "Todas" (UX/PO). Registro nas especificações de UX/UI, seção 4.1.

> **PENDENTE:** onde "Em implantação" aparece no filtro e nos selos de propriedade (UX/PO).

> **PENDENTE:** aceitar ou não múltiplos valores de `status` nas listagens (PO e Tech Lead). Registro nos contratos de Estrutura Organizacional e de Usuários.
