---
tipo: task
status: obsoleto
identificador: TASK-ORG-047
modulo: estrutura-organizacional
area: frontend
atualizado_em: 2026-11-12
tags:
  - tipo/task
  - status/obsoleto
  - area/frontend
  - modulo/estrutura-organizacional
---

# TASK-ORG-047 — Atualizar os cargos do setor em Vínculos conforme a revisão de telas

Substituída pela spec specs/008-vinculos/ (ADR-039).

## Objetivo

Atualizar no aplicativo as telas de Vínculos → Setores, com a lista de setores, a seleção dos cargos do setor, os avisos e os estados, para ficar igual aos frames revisados na página REVIEW TELAS do Figma.

## Contexto

Categoria: frontend. Módulo: Estrutura Organizacional.

A [TASK-ORG-018](../../../docs/09-tasks/frontend/task-org-018-telas-de-vinculos.md) implementou o menu Vínculos no aplicativo. Depois disso, as telas foram revisadas no Figma, na página **REVIEW TELAS**, [seção VÍNCULOS → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-22796). Esta Task leva ao aplicativo a revisão destas telas:

- [VINC 04.1 · Setores — Lista](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-23159)
- [VINC 04.1.1 · Setores — Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-23822)
- [VINC 04.1.2 · Setores — Vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-23883)
- [VINC 04.1.3 · Setores — Sem resultados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-23922)
- [VINC 04.1.4 · Setores — Erro de carregamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-23966)
- [VINC 04.1.5 · Setores — Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-24010)
- [VINC 04.2 · Setores — Cargos do setor](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-23341)
- [VINC 04.2.1 · Cargos do setor — Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-24643)
- [VINC 04.2.2 · Cargos do setor — Vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-24695)
- [VINC 04.2.4 · Cargos do setor — Erro de carregamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-24729)
- [VINC 04.2.5 · Cargos do setor — Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-24764)
- [VINC 09.2 · Alterações salvas — Cargos do setor](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-25147)
- [VINC 10.2 · Descartar alterações — Cargos do setor](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-25163)
- [VINC 11.2 · Conflito de edição — Cargos do setor](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-25009)
- [VINC 12.2 · Retirada bloqueada — Cargo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-25180)
- [VINC 16 · Adicionar cargo — Lista completa](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-25253)
- [VINC 16.1 · Adicionar cargo — Sem resultados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-25309)

## Repositório e branch

- **Repositório:** `SURA-Team/sura-app`
- **Branch de trabalho:** `feature/task-org-047-atualizar-os-cargos-do-setor-em-vinculos`
- **Branch base:** `dev`

## O que deve ser feito (escopo)

- Lista de setores com busca, **Filtros**, um card por setor com o nome, os tipos de propriedade do setor, a situação e a quantidade de cargos, paginação e o botão fixo **Adicionar setor**;
- seleção "Cargos do setor", com "X de Y selecionados", um item marcável por cargo e **+ Adicionar cargo**;
- barra de ação fixa com **Cancelar** e **Salvar alterações (N)**, com a quantidade de mudanças;
- alterações salvas, descartar alterações e conflito de edição ("Esta lista foi alterada", com **Recarregar e revisar**);
- bloqueio da retirada de cargo, com os ocupantes e os convites pendentes que a impedem;
- estados de carregando, vazio, sem resultados (com **Limpar busca**), erro de carregamento e sem permissão da lista de setores e dos cargos do setor.

## O que não deve ser feito (fora do escopo)

- Cadastros de setor e de cargo, abertos pelos botões de adicionar, tratados na TASK-ORG-049;
- mudanças no contrato ou no backend.

## Regras e referências

- Frames revisados na página REVIEW TELAS do Figma, listados no contexto;
- [FEAT-ORG-008](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md);
- [Fluxo do Usuário — Vínculos](../../../docs/05-experiencia-do-usuario/userflows/fluxo-de-vinculos.md);
- [Especificação de UX/UI — Vínculos](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-vinculos.md);
- [Matriz de permissões de Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/matriz-de-permissoes.md), seção 6;
- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml).

## Requisitos técnicos

- Reaproveitar os serviços, o mock de cliente e os componentes já criados na [TASK-ORG-018](../../../docs/09-tasks/frontend/task-org-018-telas-de-vinculos.md);
- o cargo é tratado como `jobTitle`, e o perfil como `role`, conforme o [ADR-020](../../../docs/02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md);
- as seleções enviam sempre a lista completa;
- textos, cores, espaçamentos e componentes conforme os frames;
- barra de ação fixa no rodapé enquanto a tela rola, onde o frame a mostra.

## Dependências

Nenhuma Task bloqueante identificada.

## Critérios de aceite

- [ ] A lista segue o frame VINC 04.1, e a seleção dos cargos segue o frame VINC 04.2.
- [ ] O botão de salvar mostra a quantidade de mudanças, e a lista enviada é a completa.
- [ ] Salvar mostra a confirmação do frame VINC 09.2, e sair com alterações não salvas pede a confirmação do frame VINC 10.2.
- [ ] Uma edição sobre versão desatualizada mostra o aviso do frame VINC 11.2 e recarrega a lista, sem sobrescrever a alteração de outra pessoa.
- [ ] A retirada bloqueada de cargo mostra o aviso do frame VINC 12.2, e a lista não muda.
- [ ] Cada estado aparece na situação correspondente, como nos frames VINC 04.1.1 a 04.1.5 e VINC 04.2.1 a 04.2.5.

## Pendências

> **PENDENTE:** **Texto da retirada bloqueada de cargo.** A [TASK-ORG-018](../../../docs/09-tasks/frontend/task-org-018-telas-de-vinculos.md) mostra os cargos que impediram a retirada; o frame VINC 12.2 revisado mostra os ocupantes e os convites pendentes do cargo. Falta confirmar se o contrato devolve esses números no bloqueio e qual texto vale.

> **PENDENTE:** **Adicionar cargo pela lista completa.** Os frames VINC 16 e 16.1 desenham uma lista completa para marcar cargos já cadastrados. A [FEAT-ORG-008](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md) leva o "adicionar" ao cadastro, e a [TASK-ORG-018](../../../docs/09-tasks/frontend/task-org-018-telas-de-vinculos.md) seguiu a FEAT-ORG-008, registrando a divergência. Falta decidir qual vale; até lá, o "adicionar" continua abrindo o cadastro.
