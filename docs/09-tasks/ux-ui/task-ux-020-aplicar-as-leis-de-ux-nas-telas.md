---
tipo: task
status: aprovado
identificador: TASK-UX-020
execucao: concluida
modulo:
  - estrutura-organizacional
  - usuarios
  - arquivos
area: ux-ui
atualizado_em: 2026-10-28
aprovado_por: Bianca Volpato
aprovado_em: 2026-10-28
tags:
  - tipo/task
  - status/aprovado
  - area/ux-ui
  - modulo/estrutura-organizacional
  - modulo/usuarios
  - modulo/arquivos
  - execucao/concluida
---

# TASK-UX-020 — Atualizar as telas para cumprirem as leis de UX

## Objetivo

Revisar no Figma as telas do aplicativo de Propriedades, Setores, Cargos, Vínculos, Arquivos e Usuários para que cumpram as leis de UX, e reunir as telas revisadas na página **REVIEW TELAS**, como referência para as Tasks de frontend que levam a revisão ao aplicativo.

## Contexto

Categoria: UX/UI. Módulos: Estrutura Organizacional, Usuários e Arquivos.

As telas do aplicativo foram desenhadas antes de uma revisão sistemática de usabilidade. Esta Task registra a revisão das telas pelas leis de UX, feita por Bianca Volpato no arquivo WIREFRAME do Figma, na página REVIEW TELAS, organizada por seção:

| Seção | Frames | Tasks de frontend |
| --- | --- | --- |
| [Propriedades → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-7492) | PROP | TASK-ORG-029 a 035 |
| [Setores → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-11127) | SET | TASK-ORG-036 a 040 |
| [Cargos → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-13767) | CARG | TASK-ORG-041 a 044 |
| [Vínculos → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-22796) | VINC | TASK-ORG-045 a 049 |
| [Arquivos → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-15862) | ARQ | TASK-ARQ-008 a 010 |
| [Usuários → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-18290) | USR | TASK-USER-023 a 029 |

Leis consideradas na revisão: Hick, Fitts, Jakob, proximidade, Miller, Doherty, Von Restorff, efeito de posição serial, regra do pico-fim, efeito Zeigarnik, lei de Tesler, lei de Murphy, semelhança, conectividade uniforme, lei de Parkinson, carga cognitiva e efeito de gradiente de meta.

Exemplos do que os frames revisados mostram:

- cadastros em etapas, com "Etapa X de N", o tempo estimado e as etapas concluídas marcadas (gradiente de meta, Parkinson e Miller);
- aviso "Rascunho salvo" nos cadastros e nos envios, para retomar o que ficou pela metade (Zeigarnik);
- barra de ação fixa no rodapé, com a ação principal larga e ao alcance do polegar (Fitts);
- filtros recolhidos em um painel, com as opções agrupadas e os filtros aplicados visíveis e removíveis (Hick e carga cognitiva);
- ação destrutiva destacada em vermelho, separada no fim da tela, e confirmação com a opção segura em evidência (Von Restorff e pico-fim);
- estados de carregando, vazio, sem resultados, erro e sem permissão em todas as listas, com uma ação de saída em cada um (Doherty e Murphy);
- cards, campos e pop-ups com o mesmo padrão entre as seções (semelhança, conectividade uniforme e Jakob).

## Repositório e branch

- **Arquivo de design:** Figma, arquivo WIREFRAME, página REVIEW TELAS
- **Repositório da documentação:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-ux-020-leis-de-ux-nas-telas`
- **Branch base:** `main`
- **Responsável:** Bianca Volpato

## O que deve ser feito (escopo)

- Revisar pelas leis de UX as telas e os estados de Propriedades, Setores, Cargos, Vínculos, Arquivos e Usuários;
- reunir as telas revisadas na página REVIEW TELAS, em uma seção por módulo, com frames nomeados pelo prefixo da seção e pelo número da tela;
- manter os componentes do Design System nas telas revisadas.

## O que não deve ser feito (fora do escopo)

- Decidir regras de negócio, permissões ou contratos: as divergências entre os frames e as regras ficaram registradas como pendência nas Tasks de frontend de cada seção;
- implementar a revisão no aplicativo, que fica nas Tasks de frontend listadas no contexto.

## Regras e referências

- [Design System do SURA](../../../docs/05-experiencia-do-usuario/design-system/design-system-do-sura.md);
- [Referências do Figma](../../../docs/05-experiencia-do-usuario/figma/referencias-do-figma.md) e [Inventário de wireframes](../../../docs/05-experiencia-do-usuario/figma/inventario-de-wireframes.md);
- especificações de UX/UI de [Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), [Vínculos](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-vinculos.md), [Arquivos](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-arquivos.md) e [Usuários](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md).

## Dependências

Nenhuma Task bloqueante identificada.

Desbloqueia: as Tasks de frontend listadas no contexto.

## Entregáveis

- Telas revisadas no Figma, na página REVIEW TELAS, uma seção por módulo.

## Critérios de aceite

- [x] As telas de Propriedades, Setores, Cargos, Vínculos, Arquivos e Usuários estão revisadas na página REVIEW TELAS, uma seção por módulo.
- [x] Cada lista tem os estados de carregando, vazio, sem resultados, erro de carregamento e sem permissão.
- [x] Os cadastros em mais de uma etapa mostram a etapa atual, o total de etapas e o tempo estimado.
- [x] A ação principal de cada formulário fica em uma barra fixa no rodapé.
- [x] As ações destrutivas pedem confirmação e se destacam das demais.
- [x] As telas revisadas usam os componentes do Design System.

> **Registro — Task criada depois da execução.** A revisão das telas foi feita por Bianca Volpato antes da criação desta Task, que foi aberta em 2026-10-28 para registrar o trabalho. Os critérios foram marcados a partir dos frames da página REVIEW TELAS, que serviram de base para as Tasks de frontend listadas no contexto.

## Pendências

> **PENDENTE:** registrar os frames da página REVIEW TELAS no [Inventário de wireframes](../../../docs/05-experiencia-do-usuario/figma/inventario-de-wireframes.md) e nas [Referências do Figma](../../../docs/05-experiencia-do-usuario/figma/referencias-do-figma.md), com links e `node-id`.

> **PENDENTE:** os frames revisados divergem das regras atuais em alguns pontos, como o setor no cadastro do cargo, o código interno do cargo na tela e os formatos aceitos de foto. As divergências estão registradas nas Tasks de frontend de cada seção e precisam de decisão de Produto antes da implementação dessas partes.
