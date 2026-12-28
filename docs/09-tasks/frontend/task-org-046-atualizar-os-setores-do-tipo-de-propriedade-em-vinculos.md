---
tipo: task
status: obsoleto
identificador: TASK-ORG-046
modulo: estrutura-organizacional
area: frontend
atualizado_em: 2026-11-12
tags:
  - tipo/task
  - status/obsoleto
  - area/frontend
  - modulo/estrutura-organizacional
---

# TASK-ORG-046 — Atualizar os setores do tipo de propriedade em Vínculos conforme a revisão de telas

Substituída pela spec specs/008-vinculos/ (ADR-039).

## Objetivo

Atualizar no aplicativo as telas de Vínculos → Propriedades, com a escolha do tipo de propriedade, a seleção dos setores do tipo, os avisos e os estados, para ficar igual aos frames revisados na página REVIEW TELAS do Figma.

## Contexto

Categoria: frontend. Módulo: Estrutura Organizacional.

A [TASK-ORG-018](../../../docs/09-tasks/frontend/task-org-018-telas-de-vinculos.md) implementou o menu Vínculos no aplicativo. Depois disso, as telas foram revisadas no Figma, na página **REVIEW TELAS**, [seção VÍNCULOS → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-22796). Esta Task leva ao aplicativo a revisão destas telas:

- [VINC 03.1 · Propriedades — Tipo de propriedade](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-23035)
- [VINC 03.1.1 · Propriedades — Tipo de propriedade — Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-24365)
- [VINC 03.1.4 · Propriedades — Tipo de propriedade — Erro de carregamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-24417)
- [VINC 03.1.5 · Propriedades — Tipo de propriedade — Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-24452)
- [VINC 03.2 · Propriedades — Setores do tipo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-23113)
- [VINC 03.2.1 · Setores do tipo — Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-24487)
- [VINC 03.2.2 · Setores do tipo — Vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-24539)
- [VINC 03.2.4 · Setores do tipo — Erro de carregamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-24573)
- [VINC 03.2.5 · Setores do tipo — Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-24608)
- [VINC 09.1 · Alterações salvas — Setores do tipo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-25140)
- [VINC 10.1 · Descartar alterações — Setores do tipo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-25154)
- [VINC 11.1 · Conflito de edição — Setores do tipo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-24955)
- [VINC 12.1 · Retirada bloqueada — Setor](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-25172)
- [VINC 14 · Aviso — Alcance da troca dos setores do tipo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-25188)
- [VINC 15 · Adicionar setor — Lista completa](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-25197)

## Repositório e branch

- **Repositório:** `SURA-Team/sura-app`
- **Branch de trabalho:** `feature/task-org-046-atualizar-os-setores-do-tipo-de-propriedade-em-vinculos`
- **Branch base:** `dev`

## O que deve ser feito (escopo)

- Escolha do tipo de propriedade (Sede e Hotéis), com a quantidade de propriedades e de setores de cada tipo e a indicação **Pode editar**;
- seleção "Setores do tipo", com "X de Y selecionados", um item marcável por setor e **+ Adicionar setor**;
- barra de ação fixa com **Cancelar** e **Salvar alterações (N)**, com a quantidade de mudanças;
- aviso "Esta troca vale para todo o tipo" antes de salvar, com **Salvar troca** e **Voltar**;
- alterações salvas, descartar alterações (**Sim, descartar** e **Continuar editando**) e conflito de edição ("Esta lista foi alterada", com **Recarregar e revisar**);
- bloqueio da retirada de setor, com as pessoas e os convites pendentes que a impedem;
- estados de carregando, vazio (com **Adicionar setor**), erro de carregamento e sem permissão do tipo de propriedade e dos setores do tipo.

## O que não deve ser feito (fora do escopo)

- Cadastro de setor, aberto por **+ Adicionar setor**, tratado na TASK-ORG-049;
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

- [ ] A escolha do tipo segue o frame VINC 03.1, e a seleção dos setores segue o frame VINC 03.2.
- [ ] O botão de salvar mostra a quantidade de mudanças, e a gravação só acontece depois do aviso do frame VINC 14.
- [ ] Salvar mostra a confirmação do frame VINC 09.1, e sair com alterações não salvas pede a confirmação do frame VINC 10.1.
- [ ] Uma edição sobre versão desatualizada mostra o aviso do frame VINC 11.1 e recarrega a lista, sem sobrescrever a alteração de outra pessoa.
- [ ] A retirada bloqueada de setor mostra o aviso do frame VINC 12.1, e a lista não muda.
- [ ] Cada estado aparece na situação correspondente, como nos frames VINC 03.1.1 a 03.1.5 e VINC 03.2.1 a 03.2.5.

## Pendências

> **PENDENTE:** **Textos e dados dos avisos.** A [TASK-ORG-018](../../../docs/09-tasks/frontend/task-org-018-telas-de-vinculos.md) registrou que a fonte da quantidade de propriedades do tipo (VINC 03.1 e 14) continua pendente e que os textos do VINC 14 e do VINC 12.1 divergem da seção 4.5 do Conteúdo e Mensagens — Estrutura Organizacional. O frame VINC 12.1 revisado também troca as propriedades que impediram a retirada pelas pessoas e convites pendentes do setor. Falta confirmar a fonte da quantidade e qual texto vale.

> **PENDENTE:** **Adicionar setor pela lista completa.** Os frames VINC 15 desenham uma lista completa para marcar setores já cadastrados. A [FEAT-ORG-008](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md) leva o "adicionar" ao cadastro, e a [TASK-ORG-018](../../../docs/09-tasks/frontend/task-org-018-telas-de-vinculos.md) seguiu a FEAT-ORG-008, registrando a divergência. Falta decidir qual vale; até lá, o "adicionar" continua abrindo o cadastro.
