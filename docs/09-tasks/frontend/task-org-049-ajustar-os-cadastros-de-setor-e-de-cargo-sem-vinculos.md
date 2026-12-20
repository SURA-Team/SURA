---
tipo: task
status: obsoleto
identificador: TASK-ORG-049
modulo: estrutura-organizacional
area: frontend
atualizado_em: 2026-11-12
tags:
  - tipo/task
  - status/obsoleto
  - area/frontend
  - modulo/estrutura-organizacional
---

# TASK-ORG-049 — Ajustar os cadastros de setor e de cargo sem os vínculos conforme a revisão de telas

Substituída pela spec specs/008-vinculos/ (ADR-039).

## Objetivo

Ajustar no aplicativo os cadastros de setor e de cargo, abertos também pelos botões de adicionar de Vínculos, para ficarem iguais aos frames de cadastros ajustados da página REVIEW TELAS do Figma: o setor sem a etapa de cargos e o cargo sem setor.

## Contexto

Categoria: frontend. Módulo: Estrutura Organizacional.

A [TASK-ORG-018](../../../docs/09-tasks/frontend/task-org-018-telas-de-vinculos.md) implementou o menu Vínculos no aplicativo, e a [TASK-ORG-013](../../../docs/09-tasks/frontend/task-org-013-telas-de-setores-e-cargos.md) os cadastros de setor e de cargo. Depois disso, as telas foram revisadas no Figma, na página **REVIEW TELAS**, [seção VÍNCULOS → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-22796). Esta Task leva ao aplicativo a revisão destas telas:

- [VINC 07.1 · Cadastro de setor — Dados (sem etapa de cargos)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-23594)
- [VINC 07.2 · Cadastro de setor — Revisão (sem cargos)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-23653)
- [VINC 07.3 · Cadastro de cargo — Dados (sem setor)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-23704)
- [VINC 07.4 · Cadastro de cargo — Revisão (sem setor)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-23762)

## Repositório e branch

- **Repositório:** `SURA-Team/sura-app`
- **Branch de trabalho:** `feature/task-org-049-ajustar-os-cadastros-de-setor-e-de-cargo-sem-vinculos`
- **Branch base:** `dev`

## O que deve ser feito (escopo)

- Cadastro de setor em duas etapas (Dados e Revisão), com nome e tipo do setor, sem a etapa de cargos;
- cadastro de cargo em duas etapas (Dados e Revisão), com nome e descrição do cargo, sem setor;
- indicador de etapas com "Etapa X de 2", aviso "Rascunho salvo" e barra de ação fixa, como nos frames.

## O que não deve ser feito (fora do escopo)

- Os demais estados dos cadastros (erros de validação, envio, nome duplicado, concluído e sem permissão), tratados nas TASK-ORG-037 e 042;
- mudanças no contrato ou no backend.

## Regras e referências

- Frames revisados na página REVIEW TELAS do Figma, listados no contexto;
- [FEAT-ORG-008](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md);
- [Fluxo do Usuário — Vínculos](../../../docs/05-experiencia-do-usuario/userflows/fluxo-de-vinculos.md);
- [Especificação de UX/UI — Vínculos](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-vinculos.md);
- [Matriz de permissões de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/matriz-de-permissoes.md), seção 6;
- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml).

## Requisitos técnicos

- Reaproveitar os serviços, o mock de cliente e os componentes já criados na [TASK-ORG-013](../../../docs/09-tasks/frontend/task-org-013-telas-de-setores-e-cargos.md);
- o cargo é tratado como `jobTitle`, e o perfil como `role`, conforme o [ADR-020](../../../docs/02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md);
- as seleções enviam sempre a lista completa;
- textos, cores, espaçamentos e componentes conforme os frames;
- barra de ação fixa no rodapé enquanto a tela rola, onde o frame a mostra.

## Dependências

Nenhuma Task bloqueante identificada.

## Critérios de aceite

- [ ] O cadastro de setor segue os frames VINC 07.1 e 07.2 e não pede cargos.
- [ ] O cadastro de cargo segue os frames VINC 07.3 e 07.4 e não pede setor.
- [ ] Os cadastros abertos pelos botões de adicionar de Vínculos são os mesmos abertos pelas telas de setores e de cargos.

## Pendências

> **PENDENTE:** **Frames divergentes entre as seções.** Estes frames seguem a regra atual (`RN-ORG-200` e `RN-ORG-201`), mas contrariam os frames das seções SETORES e CARGOS, que pedem os cargos no cadastro do setor e o setor no cadastro do cargo, registrados como pendência nas [TASK-ORG-037](../../../docs/09-tasks/frontend/task-org-037-atualizar-o-cadastro-de-setor.md), [TASK-ORG-039](../../../docs/09-tasks/frontend/task-org-039-atualizar-a-edicao-de-setor.md) e [TASK-ORG-042](../../../docs/09-tasks/frontend/task-org-042-atualizar-o-cadastro-de-cargo.md). Falta decidir qual vale; se valerem estes, aquelas pendências se resolvem por esta Task.

> **PENDENTE:** **Perfil no cadastro do cargo.** O frame VINC 07.3 não pede o perfil do cargo, mas a [TASK-ORG-013](../../../docs/09-tasks/frontend/task-org-013-telas-de-setores-e-cargos.md) e a [TASK-ORG-018](../../../docs/09-tasks/frontend/task-org-018-telas-de-vinculos.md) gravam um perfil no cadastro, pelo recorte do MVP. Falta decidir se o perfil sai do cadastro; até lá, ele continua sendo pedido.
