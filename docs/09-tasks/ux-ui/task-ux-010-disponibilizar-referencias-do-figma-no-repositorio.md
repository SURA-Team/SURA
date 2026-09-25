---
tipo: task
status: aprovado
identificador: TASK-UX-010
area: ux-ui
atualizado_em: 2026-09-25
aprovado_por: Eduardo Kipper
aprovado_em: 2026-09-25
tags:
  - tipo/task
  - status/aprovado
  - area/ux-ui
---

# TASK-UX-010 — Disponibilizar no repositório as referências do Figma e os wireframes

## Objetivo

Trazer para o repositório as referências necessárias dos arquivos do Figma — wireframes, Design System e identidade visual —, com imagens das telas já existentes e links diretos para cada frame, de modo que a documentação possa citar as telas sem exigir acesso ao Figma.

## Contexto

Categoria: UX/UI. Área transversal, sem módulo específico.

Todo o material visual do SURA está hoje no Figma, na nuvem, em arquivos de wireframes, Design System e identidade visual. O repositório prevê pastas para esse material, mas elas estão vazias: `docs/05-experiencia-do-usuario/figma/`, `wireframes/` e `design-system/`, além de `assets/imagens/`.

Com isso, Feature Specs, especificações de UX/UI e Tasks não têm para onde apontar quando precisam mostrar uma tela. A [TASK-UX-009 — Especificar o desbloqueio local e remover o fluxo de confirmação de atividade](../ux-ui/task-ux-009-desbloqueio-local-e-remocao-da-confirmacao.md) já registra essa ausência como pendência.

O Figma continua sendo a fonte editável e a fonte das propriedades visuais. O repositório passa a guardar **índices com links** e **imagens exportadas das telas**, que servem de referência documental e registram como cada tela estava na data da exportação.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/referencias-do-figma`
- **Branch base:** `main`

## O que deve ser feito (escopo)

- Inventariar as páginas e os frames existentes nos três arquivos do Figma: wireframes, Design System e identidade visual;
- exportar as telas dos wireframes nos formatos e nomes definidos abaixo;
- exportar os logotipos e as marcas da identidade visual;
- criar um documento-índice por categoria, com o link direto de cada frame e as imagens exportadas;
- criar o documento de referência dos arquivos do Figma, que lista os três arquivos, seus links e o que cada um contém.

## O que não deve ser feito (fora do escopo)

- Reproduzir em texto propriedades visuais do Figma ou do Design System, como cores, tipografia, espaçamentos e tokens. Elas são referenciadas por link e pelo nome do componente, conforme o [Guia para agentes de IA](../../00-governanca/guia-para-agentes-de-ia.md#51-responsabilidades-documentais);
- criar, alterar ou redesenhar telas no Figma;
- escrever especificações de UX/UI ou fluxos de usuário, tratados em tasks próprias, como a TASK-UX-009;
- versionar o arquivo nativo `.fig`.

## Regras e referências

- [README do repositório](../../../README.md), seção "Tipos de documento", que define as pastas de wireframe, Design System e Figma;
- [Guia para agentes de IA](../../00-governanca/guia-para-agentes-de-ia.md), seções 5.1 e 8.10, sobre referenciar o Figma por link e o Design System pelo nome do componente;
- [Convenções do vault Obsidian](../../00-governanca/convencoes-do-vault-obsidian.md) (status: em revisão), para as propriedades e as tags dos documentos-índice.

## Formatos e organização

### Onde fica cada coisa

| Material | Arquivos exportados | Documento-índice |
| --- | --- | --- |
| Wireframes e telas | `docs/05-experiencia-do-usuario/wireframes/<modulo>/` | `docs/05-experiencia-do-usuario/wireframes/wireframes-<modulo>.md` |
| Design System | Nenhum: só links e nomes de componentes | `docs/05-experiencia-do-usuario/design-system/design-system-do-sura.md` |
| Identidade visual | `assets/imagens/identidade-visual/` | Seção própria em `referencias-do-figma.md` |
| Arquivos do Figma | — | `docs/05-experiencia-do-usuario/figma/referencias-do-figma.md` |

Durante a execução, tudo é criado em `rascunhos/`, espelhando esses caminhos, e sobe para `docs/` na promoção.

### Formatos de exportação

| Material | Formato | Configuração |
| --- | --- | --- |
| Tela ou estado de tela | PNG | Escala 2x, um arquivo por frame |
| Logotipo e marca | SVG | Um arquivo por variação, com PNG 2x de apoio para uso onde SVG não é aceito |
| Fluxo com várias telas | PNG | Escala 1x, um arquivo por fluxo, apenas quando o frame do fluxo já existir no Figma |

PNG é exibido direto no GitHub, no Obsidian e no VS Code, sem plugin. SVG preserva a qualidade dos logotipos em qualquer tamanho.

### Nomes de arquivo

Letras minúsculas, sem acentos, separadas por hífen, conforme a seção "Nomes de arquivos" do README:

```text
wireframes/<modulo>/<tela>.png
wireframes/<modulo>/<tela>-<estado>.png
identidade-visual/logo-<variacao>.svg
```

Exemplos: `wireframes/autenticacao-e-acessos/login.png`, `wireframes/autenticacao-e-acessos/login-erro.png`, `identidade-visual/logo-horizontal.svg`.

O `<estado>` usa os nomes do README: `carregamento`, `vazio`, `preenchido`, `sucesso`, `erro`, `indisponivel`, `sem-permissao`, `confirmacao` e `offline`. A tela sem sufixo é o estado inicial.

### Links do Figma

Cada tela é referenciada pelo link direto do frame, e não pelo link do arquivo inteiro:

```text
https://www.figma.com/design/<chave-do-arquivo>/<nome>?node-id=<id-do-frame>
```

O link é obtido no Figma pela opção **Copy link to selection** com o frame selecionado. Protótipos navegáveis usam o link de apresentação, no formato `https://www.figma.com/proto/...`.

### Estrutura do documento-índice de wireframes

Cada tela ocupa uma entrada com nome, link do frame, data da exportação, Feature Spec relacionada quando existir e a imagem:

```markdown
### Login — estado de erro

- **Figma:** [Login — estado de erro](https://www.figma.com/design/<chave>/<nome>?node-id=<id>)
- **Exportado em:** 2026-09-25
- **Feature Spec:** FEAT-AUTH-001

![Login — estado de erro](autenticacao-e-acessos/login-erro.png)
```

A data da exportação indica até quando a imagem é fiel ao Figma. Quando o frame mudar, a imagem é exportada de novo e a data é atualizada.

## Dependências

- Acesso de leitura aos três arquivos do Figma para quem executar a task;
- definição da permissão de acesso dos links do Figma, registrada em Pendências.

## Entregáveis

- `referencias-do-figma.md`, com os três arquivos, seus links, o que cada um contém e a seção de identidade visual;
- um `wireframes-<modulo>.md` para cada módulo que já tiver telas no Figma, com as imagens exportadas;
- `design-system-do-sura.md`, com o link da biblioteca e a lista de componentes pelo nome usado no Figma;
- os arquivos de logotipo em `identidade-visual/`.

## Critérios de aceite

- [ ] Todo frame de tela existente no arquivo de wireframes aparece em um documento-índice, ou está listado em `referencias-do-figma.md` como fora do escopo, com o motivo.
- [ ] Toda imagem de tela é PNG em escala 2x, e todo logotipo tem SVG.
- [ ] Todo nome de arquivo segue o padrão desta task, sem acentos, espaços ou maiúsculas.
- [ ] Toda entrada de tela tem um link com `node-id` que abre o frame correspondente no Figma.
- [ ] Toda entrada de tela tem a data da exportação.
- [ ] As imagens aparecem no GitHub e no Obsidian pelos links relativos, sem imagem quebrada.
- [ ] Nenhum documento reproduz em texto valores de cor, tipografia, espaçamento ou tokens.
- [ ] Nenhuma imagem exportada contém dado pessoal real, como nome, e-mail, CPF ou foto de colaborador.
- [ ] Nenhum arquivo `.fig` foi versionado.
- [ ] Os documentos-índice têm o bloco de propriedades completo, com `tipo: ux` e `area: ux-ui`.

## Pendências

> **PENDENTE:** definir a permissão de acesso dos links do Figma — somente membros da equipe ou qualquer pessoa com o link. A escolha define se quem lê o repositório sem conta no Figma consegue abrir o frame. Responsável: equipe de UX/UI com a pessoa responsável pelo projeto.

> **PENDENTE:** definir quem executa esta task na equipe de UX/UI.

