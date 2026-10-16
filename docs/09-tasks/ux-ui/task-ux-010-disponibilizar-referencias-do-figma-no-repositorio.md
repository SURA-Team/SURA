---
tipo: task
status: aprovado
identificador: TASK-UX-010
execucao: concluida
area: ux-ui
atualizado_em: 2026-10-16
aprovado_por: Bianca Volpato
aprovado_em: 2026-10-16
tags:
  - tipo/task
  - status/aprovado
  - area/ux-ui
  - execucao/concluida
---

# TASK-UX-010 — Disponibilizar no repositório as referências do Figma e os wireframes

## Objetivo

Trazer para o repositório as referências necessárias dos arquivos do Figma — wireframes, Design System e identidade visual —, com links diretos para cada frame, de modo que pessoas e agentes de IA possam consultar as referências no Figma.

## Contexto

Categoria: UX/UI. Área transversal, sem módulo específico.

O material visual do SURA está no Figma, em arquivos de wireframes, Design System e identidade visual. Os documentos de referência são preparados em `rascunhos/`, nos caminhos espelhados de `docs/05-experiencia-do-usuario/`.

Com isso, Feature Specs, especificações de UX/UI e Tasks não têm para onde apontar quando precisam mostrar uma tela. A [TASK-UX-009 — Especificar o desbloqueio local e remover o fluxo de confirmação de atividade](../../09-tasks/ux-ui/task-ux-009-desbloqueio-local-e-remocao-da-confirmacao.md) já registra essa ausência como pendência.

O Figma continua sendo a fonte editável e a fonte das propriedades visuais. O repositório guarda **índices com links diretos**, nomes e identificadores dos frames.

**Revisão de escopo solicitada pelo usuário em 2026-10-01:** dispensar exportações em PNG e SVG e usar somente os links do Figma. Conforme confirmação do usuário na mesma data, qualquer pessoa com o link pode visualizar os três arquivos; para editar, é necessário solicitar permissão de edição. Os links apontam para o conteúdo atual e não constituem uma cópia histórica das telas.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/referencias-do-figma`
- **Branch base:** `main`

## O que deve ser feito (escopo)

- Inventariar as páginas e os frames existentes nos três arquivos do Figma: wireframes, Design System e identidade visual;
- referenciar as telas, os logotipos e as marcas por links diretos;
- criar um documento-índice por categoria, com o link direto de cada frame;
- criar o documento de referência dos arquivos do Figma, que lista os três arquivos, seus links e o que cada um contém.

## O que não deve ser feito (fora do escopo)

- Reproduzir em texto propriedades visuais do Figma ou do Design System, como cores, tipografia, espaçamentos e tokens. Elas são referenciadas por link e pelo nome do componente, conforme o [Guia para agentes de IA](../../00-governanca/guia-para-agentes-de-ia.md#51-responsabilidades-documentais);
- criar, alterar ou redesenhar telas no Figma;
- escrever especificações de UX/UI ou fluxos de usuário, tratados em tasks próprias, como a TASK-UX-009;
- exportar ou versionar cópias das telas, dos logotipos e das marcas em PNG ou SVG;
- versionar o arquivo nativo `.fig`.

## Regras e referências

- [README do repositório](../../../README.md) (em revisão, ainda não validado), seção "Tipos de documento", que define as pastas de wireframe, Design System e Figma;
- [Guia para agentes de IA](../../00-governanca/guia-para-agentes-de-ia.md) (em revisão, ainda não validado), seções 5.1 e 8.10, sobre referenciar o Figma por link e o Design System pelo nome do componente;
- [Convenções do vault Obsidian](../../00-governanca/convencoes-do-vault-obsidian.md) (status: em revisão), para as propriedades e as tags dos documentos-índice.

## Formatos e organização

### Onde fica cada coisa

| Material | Documento-índice |
| --- | --- |
| Wireframes e telas | `docs/05-experiencia-do-usuario/figma/inventario-de-wireframes.md` |
| Design System | `docs/05-experiencia-do-usuario/design-system/design-system-do-sura.md` |
| Identidade visual | Seção própria em `referencias-do-figma.md`, com links dos logotipos e das marcas |
| Arquivos do Figma | `docs/05-experiencia-do-usuario/figma/referencias-do-figma.md` |

Durante a execução, tudo é criado em `rascunhos/`, espelhando esses caminhos, e sobe para `docs/` na promoção.

### Nomes de arquivo

Os documentos usam letras minúsculas, sem acentos, separadas por hífen, conforme a seção "Nomes de arquivos" do README. Os nomes dos frames são preservados como aparecem no Figma; o `node-id` distingue nomes repetidos.

### Links do Figma

Cada tela é referenciada pelo link direto do frame, e não pelo link do arquivo inteiro:

```text
https://www.figma.com/design/<chave-do-arquivo>/<nome>?node-id=<id-do-frame>
```

O link é obtido no Figma pela opção **Copy link to selection** com o frame selecionado. Protótipos navegáveis usam o link de apresentação, no formato `https://www.figma.com/proto/...`.

### Estrutura do documento-índice de wireframes

Conforme decisão do usuário, o `inventario-de-wireframes.md` existente atende à organização dos links de wireframes. Não serão criados índices separados por módulo. As entradas permanecem agrupadas pelas seções do Figma, com nome, link direto e `node-id`; a Feature Spec relacionada pode ser referenciada quando existir.

Exemplo de entrada:

```markdown
### Login — estado de erro

- **Figma:** [Login — estado de erro](https://www.figma.com/design/<chave>/<nome>?node-id=<id>)
- **Feature Spec:** FEAT-AUTH-001
```

Quando um frame for renomeado, removido ou substituído, revisar a entrada e seu link. O campo `atualizado_em` registra a atualização documental.

## Dependências

- Acesso de leitura aos três arquivos do Figma para quem executar a task;
- disponibilidade dos links para visualização por qualquer pessoa que os possua; edição mediante solicitação de permissão.

## Entregáveis

- `referencias-do-figma.md`, com os três arquivos, seus links, o que cada um contém e a seção de identidade visual;
- `inventario-de-wireframes.md`, como índice único de wireframes, com nomes, links diretos e IDs dos frames, organizado pelas seções do Figma;
- `design-system-do-sura.md`, com o link da biblioteca e a lista de componentes pelo nome usado no Figma;
- links diretos das variações de logotipo e marca na seção de identidade visual de `referencias-do-figma.md`.

## Critérios de aceite

- [x] Todo frame de tela existente no arquivo de wireframes aparece em `inventario-de-wireframes.md`, ou está listado em `referencias-do-figma.md` como fora do escopo, com o motivo.
- [x] Toda variação de logotipo e marca inventariada possui um link direto na seção de identidade visual.
- [x] Todo nome de arquivo segue o padrão desta task, sem acentos, espaços ou maiúsculas.
- [x] Toda entrada de tela tem um link com `node-id` que abre o frame correspondente no Figma.
- [x] Os links internos dos documentos-índice resolvem para os documentos correspondentes.
- [x] Os três arquivos do Figma permitem visualização por qualquer pessoa com o link e exigem solicitação de permissão para edição.
- [x] Nenhum documento reproduz em texto valores de cor, tipografia, espaçamento ou tokens.
- [x] A entrega contém somente referências documentais e links, sem exportações em PNG ou SVG.
- [x] Nenhum arquivo `.fig` foi versionado.
- [x] Os documentos-índice têm o bloco de propriedades completo, com `tipo: ux` e `area: ux-ui`.

## Pendências

> **PENDENTE:** definir quem executa esta task na equipe de UX/UI.

---

**Área:** [Área — UX/UI](../../00-governanca/areas/area-ux-ui.md)
