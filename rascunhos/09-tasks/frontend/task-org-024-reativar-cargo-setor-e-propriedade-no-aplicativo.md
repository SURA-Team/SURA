---
tipo: task
status: rascunho
identificador: TASK-ORG-024
modulo: estrutura-organizacional
area: frontend
atualizado_em: 2026-10-23
aprovado_por:
aprovado_em:
tags:
  - tipo/task
  - status/rascunho
  - area/frontend
  - modulo/estrutura-organizacional
---

# TASK-ORG-024 — Reativar cargo, setor e propriedade no aplicativo

## Objetivo

Oferecer no detalhe de um cargo, de um setor e de uma propriedade inativos a ação de reativar, chamando `activateJobTitle`, `activateSector` e `activateProperty`, com o comportamento e os textos da especificação de UX/UI.

## Contexto

Categoria: frontend. Módulo: Estrutura Organizacional.

Na `dev` do `sura-app`, em 2026-10-23, os serviços de cargo, setor e propriedade só têm a inativação (`inactivateJobTitle`, `inactivateSector` e `inactivateProperty`), e nenhuma tela oferece a reativação. No teste manual de 2026-10-22, a equipe não conseguiu reativar um setor nem um cargo inativados.

O backend já reativa cargo (`activateJobTitle`, no `org-api`). A reativação de setor e de propriedade depende da [TASK-DOC-047](../documentacao/task-doc-047-registrar-reativacao-de-setor-e-propriedade-no-contrato.md) (contrato) e da [TASK-ORG-023](../backend/task-org-023-reativar-setor-e-propriedade.md) (backend). O comportamento e os textos das telas dependem da [TASK-UX-018](../ux-ui/task-ux-018-especificar-reativacao-e-preenchimento-por-cep-em-estrutura.md).

## Repositório e branch

- **Repositório:** [`SURA-Team/sura-app`](https://github.com/SURA-Team/sura-app)
- **Branch de trabalho:** `feature/task-org-024-reativar-cargo-setor-e-propriedade`
- **Branch base:** `dev`
- **Responsável:** Eduardo Kipper

## Escopo

- Acrescentar `activateJobTitle`, `activateSector` e `activateProperty` aos serviços de cargo, setor e propriedade, nas implementações real e mock, escolhidas por `selectServiceImplementation`;
- no detalhe do item inativo (`src/app/job-titles/[id]/index.jsx`, `src/app/sectors/[id]/index.jsx` e `src/app/properties/[id]/index.jsx`), oferecer a ação de reativar a quem tem a permissão do contrato, com confirmação, sucesso, erros e o aviso de que os vínculos não são restaurados, como a TASK-UX-018 especificar;
- enviar `If-Match` quando o contrato exigir, com o tratamento de conflito da seção 4.3 da especificação;
- atualizar o detalhe e a lista depois da reativação.

## Fora do escopo

- O contrato, o backend e a especificação, nas Tasks citadas no contexto;
- a restauração de vínculos, que as regras proíbem.

## Regras e referências

- [Especificação de UX/UI — Estrutura Organizacional](../../05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), seções de reativação acrescentadas pela TASK-UX-018 e seção 4.3;
- [Mensagens de Estrutura Organizacional](../../05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-estrutura-organizacional.md);
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), `activateJobTitle` e, depois da TASK-DOC-047, `activateSector` e `activateProperty`;
- [TASK-ORG-013](../../09-tasks/frontend/task-org-013-telas-de-setores-e-cargos.md) e [TASK-ORG-012](../../09-tasks/frontend/task-org-012-telas-de-propriedades.md), que entregaram o detalhe e a inativação.

## Requisitos técnicos

- Telas e componentes não escolhem entre mock e API: usam a fachada do serviço;
- a ação só aparece para item inativo e para quem tem a permissão do contrato;
- a recusa por permissão do servidor (`FORBIDDEN`) aparece como pop-up, como na inativação.

## Critérios de aceite

- [x] No detalhe de um cargo inativo, quem tem `structures.jobTitles.update` vê a ação de reativar, e, depois da confirmação, o cargo aparece ativo no detalhe e na lista.
- [x] No detalhe de um setor inativo e de uma propriedade inativa, quem tem a permissão do contrato vê a ação de reativar, e, depois da confirmação, o item aparece ativo.
- [x] A ação não aparece para item ativo nem para quem não tem a permissão.
- [x] A confirmação mostra o aviso de que os vínculos anteriores não são restaurados.
- [x] Os erros do contrato aparecem com os textos das Mensagens de Estrutura Organizacional, e o conflito de edição concorrente segue a seção 4.3.
- [ ] Com mocks e sem mocks, o fluxo funciona; os testes automatizados cobrem sucesso, recusa por permissão e item já ativo.

## Pendências

> **PENDENTE:** o critério "com mocks e sem mocks" depende do teste manual no celular, pelo roteiro "Reativação de cargo, setor e propriedade" de `docs/testing.md` do `sura-app` ([sura-app#49](https://github.com/SURA-Team/sura-app/pull/49)). Os testes automatizados já cobrem sucesso, recusa por permissão e item já ativo. Depois do teste, o critério é marcado e a cópia recebe `execucao: concluida` e a tag `execucao/concluida`.

As dependências da pendência original foram resolvidas: TASK-UX-018, TASK-DOC-047 e TASK-ORG-023 estão concluídas na `main`.
