---
tipo: governanca
status: em-revisao
area: governanca
atualizado_em: 2026-09-25
aprovado_por:
aprovado_em:
tags:
  - tipo/governanca
  - status/em-revisao
  - area/governanca
---

# Configuração do Obsidian

Passo a passo para deixar o vault do SURA com as cores, os filtros e as visões descritos em [Convenções do vault Obsidian](convencoes-do-vault-obsidian.md).

Faça uma vez por máquina. Os nomes dos menus aparecem em português e em inglês, porque dependem do idioma configurado no aplicativo.

## 1. Ativar as cores das tags

O arquivo já está versionado em `.obsidian/snippets/sura-tags.css`.

1. Abra **Configurações** (ícone de engrenagem, canto inferior esquerdo).
2. Vá em **Aparência** / *Appearance*.
3. Role até **Trechos CSS** / *CSS snippets*.
4. Clique no ícone de **recarregar** (setas em círculo) para o Obsidian encontrar o arquivo.
5. Ative a chave ao lado de **sura-tags**.

As cores aparecem no **modo de leitura**. Para conferir, abra um documento e alterne para leitura com `Ctrl+E`.

> O Obsidian não permite colorir por CSS as tags do editor em *Live Preview* nem as etiquetas do painel de propriedades: o nome da tag não chega ao seletor CSS. Se quiser cor também no editor, instale o plugin da comunidade **Colored Tags** — nesse caso, configure as mesmas cores da [seção 6 das Convenções do vault Obsidian](convencoes-do-vault-obsidian.md#6-tags), para não criar dois significados.

## 2. Usar o painel de tags como índice

As tags são hierárquicas: o Obsidian agrupa sozinho tudo que vem antes da barra. Sem configurar nada, o painel já funciona como um índice navegável.

1. Abra o **painel de tags** / *Tags* na barra lateral direita. Se ele não estiver visível, use `Ctrl+P` → **Abrir painel de tags** / *Open tags view*.
2. Recolha tudo e você verá seis grupos: `area`, `decisao`, `execucao`, `modulo`, `status` e `tipo`.
3. Expanda `tipo` para ver quantos ADRs, Feature Specs e tasks existem; expanda `area` para ver o volume por disciplina.
4. Clique em qualquer tag para abrir a busca já filtrada por ela.

Esse é o caminho mais rápido para a leitura humana: `area/arquitetura` reúne ADRs, HLDs e requisitos não funcionais mesmo estando em pastas diferentes, e `tipo/adr` reúne todos os ADRs independentemente do módulo.

## 3. Colorir o grafo

A configuração está versionada em `.obsidian/graph.json` e já vem pronta: **cada documento ganha a cor do grupo a que pertence pelo `tipo`; o que saiu de uso fica cinza.** A situação documental (`aprovado`, `em-revisao`, `rascunho`) não muda a cor — ela continua visível nas tags e no painel de propriedades.

O grafo liga os documentos pelas **tags**, que aparecem como nós em índigo escuro `#540d6e`: servem só de ligação e não disputam atenção com as cores dos documentos. Os mapas de `docs/00-governanca/areas/` ficam fora do grafo pelo filtro `-path:"docs/00-governanca/areas"`: eles continuam existindo para a leitura e para os agentes, mas deixam de ser o centro de gravidade da visualização.

A paleta usa sete cores bem distintas, uma por grupo, para que se saiba o que cada documento é só pela cor:

| Cor | Grupo | Tipos |
| --- | --- | --- |
| Violeta `#7668ff` | Decisão | `adr` |
| Azul-acinzentado `#6375b3` | Arquitetura | `hld`, `requisito-nao-funcional` |
| Azul-céu `#72ddf7` | Produto | `overview`, `produto`, `feature`, `requisito`, `regra` |
| Verde `#7cdf64` | Tasks | `task` |
| Verde-água `#77deae` | Integração e experiência | `contrato`, `ux` |
| Melancia `#ee4266` | Destaque | Qualquer documento com a tag `destaque` |
| Cinza-claro `#c8c8d0` | Apoio | `indice`, `governanca`, `referencia`, `modelo` |
| Índigo `#540d6e` | Tags | Nós de etiqueta |

Grupos, na ordem configurada:

| Ordem | Grupo | Consulta | Tom |
| --- | --- | --- | --- |
| 1 | Obsoletos | `tag:#status/obsoleto` | Cinza `#6b6b75` |
| 2 | Tasks concluídas | `tag:#execucao/concluida` | Cinza escuro `#55555e` |
| 3 | Destaques | `tag:#destaque` | Melancia `#ee4266` |
| 4 | Tasks em rascunho | `tag:#tipo/task path:rascunhos/` | Verde apagado `#509141` |
| 5 | Tasks ativas | `tag:#tipo/task` | Verde `#7cdf64` |
| 6 | Decisão | `tag:#tipo/adr` | Violeta `#7668ff` |
| 7 | Arquitetura | `tag:#tipo/hld OR tag:#tipo/requisito-nao-funcional` | Azul-acinzentado `#6375b3` |
| 8 | Produto | `tag:#tipo/overview OR tag:#tipo/produto OR tag:#tipo/feature OR tag:#tipo/requisito OR tag:#tipo/regra` | Azul-céu `#72ddf7` |
| 9 | Integração e experiência | `tag:#tipo/contrato OR tag:#tipo/ux` | Verde-água `#77deae` |
| 10 | Apoio | `tag:#tipo/indice OR tag:#tipo/governanca OR tag:#tipo/referencia OR tag:#tipo/modelo` | Cinza-claro `#c8c8d0` |

**A ordem importa**: o Obsidian pinta cada nó com o primeiro grupo que o reconhece. Por isso os cinzas vêm primeiro — um ADR obsoleto ou uma Task concluída ficam cinza, independentemente do tipo — e a Task em rascunho vem antes da ativa. Uma Task ativa é a que está em `docs/` sem `execucao/concluida`. A categoria da Task (backend, frontend etc.) não muda a cor: ela está nas tags `area/`.

A cor dos nós de tag está no fim de `.obsidian/snippets/sura-tags.css`, que precisa estar ativo, conforme a seção 1.

### Se precisar refazer pela interface

1. Abra o **Grafo** / *Graph view* (ícone de grafo na barra lateral esquerda).
2. Clique no ícone de **configurações do grafo** (engrenagem, canto superior esquerdo do painel).
3. Abra a seção **Grupos** / *Groups*.
4. Clique em **Novo grupo** / *New group*, cole a consulta da tabela e escolha a cor.

Mantenha o Obsidian fechado ao editar `.obsidian/graph.json` à mão: com o grafo aberto, o aplicativo regrava o arquivo com a configuração que tem em memória.

### Outros recortes

Para trocar temporariamente o critério, substitua os grupos por um destes conjuntos. Como as consultas de cada conjunto se excluem entre si, não é preciso ajustar a ordem.

Por disciplina, para ver como o conhecimento se distribui:

`tag:#area/arquitetura`, `tag:#area/produto`, `tag:#area/backend`, `tag:#area/ux-ui`, `tag:#area/contratos`, `tag:#area/governanca`

Por tipo, para separar decisão de especificação e de execução:

`tag:#tipo/adr`, `tag:#tipo/hld`, `tag:#tipo/feature`, `tag:#tipo/task`, `tag:#tipo/contrato`

### Tags como nós

Em **Filtros** / *Filters*, a chave **Etiquetas** / *Tags* faz as próprias tags virarem nós do grafo, e ela vem ligada. `area/arquitetura` e `tipo/adr` aparecem como círculos em índigo ligados a todos os documentos que as usam; são eles que agrupam o grafo no lugar dos mapas de área.

Para voltar a ver os mapas, apague o conteúdo do campo de busca dos **Filtros**.

## 4. Tirar os rascunhos da frente nas buscas

1. Abra **Configurações** → **Arquivos e links** / *Files and links*.
2. Em **Arquivos excluídos** / *Excluded files*, clique em **Gerenciar** / *Manage*.
3. Adicione `rascunhos`.

Os documentos em elaboração passam a aparecer no fim dos resultados e com menos destaque. Eles continuam acessíveis: a configuração reduz a prioridade, não esconde o conteúdo.

## 5. Apontar a pasta de modelos

1. Abra **Configurações** → **Modelos** / *Templates*.
2. Em **Local da pasta de modelos** / *Template folder location*, informe `templates`.

Depois disso, o comando **Inserir modelo** / *Insert template* passa a oferecer os modelos do repositório.

## 6. Criar a visão de situação documental

O plugin nativo **Bases** já está ativo neste vault e monta tabelas a partir das propriedades.

1. Abra a paleta de comandos com `Ctrl+P`.
2. Procure por **Bases** e escolha o comando de criar uma nova base.
3. Salve o arquivo como `docs/09-tasks/situacao.base` ou na raiz do vault, conforme preferir.
4. Adicione um **filtro** pela propriedade `status`.
5. Adicione as **colunas** `tipo`, `modulo`, `identificador`, `atualizado_em` e `aprovado_por`.

Sugestões de visões:

| Visão | Filtro | Serve para |
| --- | --- | --- |
| Pronto para uso | `status` é `aprovado` | Saber o que pode ser citado como fonte |
| Fila de validação | `status` é `em-revisao` | Priorizar o que precisa de revisão humana |
| Em elaboração | `status` é `rascunho` | Acompanhar o que está sendo escrito |
| Tasks de backend | `tipo` é `task` e `area` é `backend` | Backlog técnico do módulo |

Os rótulos exatos dos menus de Bases mudam entre versões do Obsidian; se algum não bater com o descrito aqui, procure pelo campo equivalente na mesma tela.

## 7. Conferência final

- [ ] Um documento em modo de leitura mostra as tags coloridas, com `status` em versalete, `tipo` preenchido e `area` em contorno.
- [ ] Ao acrescentar a tag `destaque` a um documento, ela aparece com estrela e anel, mais visível que todas as outras.
- [ ] O painel de tags mostra os cinco grupos `area`, `decisao`, `modulo`, `status` e `tipo`.
- [ ] Clicar em `tipo/adr` no painel de tags lista todos os ADRs.
- [ ] Clicar em `area/arquitetura` lista ADRs, HLDs e requisitos não funcionais juntos.
- [ ] O grafo separa por cor o grupo escolhido na seção 3.
- [ ] No grafo, os nós de tag aparecem em índigo `#540d6e`, cada grupo de documentos tem a sua cor da seção 3, Tasks concluídas e documentos obsoletos aparecem em cinza, e os mapas de área e de módulo não aparecem.
- [ ] Uma busca por `tag:#status/aprovado` não traz nada de `rascunhos/`.
- [ ] O comando de inserir modelo lista os arquivos de `templates/`.
- [ ] O painel de propriedades mostra `tipo`, `status`, `area` e `atualizado_em` ao abrir qualquer documento.

## 8. Pendências

> **PENDENTE:** decidir se o uso do plugin da comunidade **Colored Tags** será adotado pela equipe, já que ele adiciona dependência externa ao vault.

> **PENDENTE:** definir se os arquivos de configuração do Obsidian, em `.obsidian/`, devem ser versionados por completo ou apenas o diretório `snippets/`.

---

**Área:** [Governança](areas/area-governanca.md)
