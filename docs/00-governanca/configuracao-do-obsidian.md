---
tipo: governanca
status: em-revisao
area: governanca
atualizado_em: 2026-09-23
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

A configuração está versionada em `.obsidian/graph.json` e já vem pronta: **os sete mapas de área ganham a cor da sua disciplina e todo o resto fica com a cor da sua situação documental.**

Toda a paleta é monocromática, derivada de `#7668ff`, e segue a mesma hierarquia de contraste do texto: destaques e mapas de área saltam; a situação documental recua.

| Grupo | Consulta | Tom |
| --- | --- | --- |
| Destaques | `tag:#destaque -path:"00-governanca/areas"` | Violeta claro `#b3a8ff` |
| Tasks concluídas | `tag:#execucao/concluida -path:"00-governanca/areas" -tag:#destaque` | Índigo claro `#8d85cc` |
| Mapa de Arquitetura | `file:area-arquitetura` | Cor base `#7668ff` |
| Mapa de Produto | `file:area-produto` | Violeta-púrpura `#a46afb` |
| Mapa de Backend | `file:area-backend` | Azul-violeta `#5c7cff` |
| Mapa de Contratos | `file:area-contratos` | Orquídea `#c968f3` |
| Mapa de UX/UI | `file:area-ux-ui` | Azul vivo `#3899fa` |
| Mapa de Documentação | `file:area-documentacao` | Magenta-violeta `#de70eb` |
| Mapa de Governança | `file:area-governanca` | Azul acinzentado `#6487d8` |
| Aprovados | `tag:#status/aprovado -path:"00-governanca/areas" -tag:#destaque -tag:#execucao/concluida` | Violeta apagado |
| Em revisão | `tag:#status/em-revisao -path:"00-governanca/areas" -tag:#destaque -tag:#execucao/concluida` | Ardósia arroxeada |
| Rascunhos | `path:rascunhos/ -tag:#destaque -tag:#execucao/concluida` | Ardósia neutra |
| Obsoletos | `tag:#status/obsoleto -path:"00-governanca/areas" -tag:#destaque -tag:#execucao/concluida` | Ardósia apagada |

Os quatro grupos de situação ficam propositalmente próximos entre si e escuros: como quase todo o acervo tem a mesma situação, eles formam o fundo sobre o qual os mapas e os destaques se destacam. Entre eles, `aprovado` é o mais claro e `obsoleto` o mais apagado.

As exclusões são o que faz a regra funcionar. Sem `-path:"00-governanca/areas"`, os mapas cairiam ao mesmo tempo no grupo da área e no do status; sem `-tag:#destaque`, um favorito cairia no grupo do seu status. Em ambos os casos a cor passaria a depender da ordem da lista. Com as exclusões, cada nó pertence a exatamente um grupo e a ordem deixa de importar.

A ordem de prioridade embutida nas consultas é: **mapa de área**, depois **destaque**, depois **Task concluída**, depois **situação documental**.

### Se precisar refazer pela interface

1. Abra o **Grafo** / *Graph view* (ícone de grafo na barra lateral esquerda).
2. Clique no ícone de **configurações do grafo** (engrenagem, canto superior esquerdo do painel).
3. Abra a seção **Grupos** / *Groups*.
4. Clique em **Novo grupo** / *New group*, cole a consulta da tabela e escolha a cor.

As cores repetem as do snippet CSS de propósito: o mesmo significado, na mesma cor, no texto e no grafo.

### Outros recortes

Para trocar temporariamente o critério, substitua os grupos por um destes conjuntos. Como as consultas de cada conjunto se excluem entre si, não é preciso ajustar a ordem.

Por disciplina, para ver como o conhecimento se distribui:

`tag:#area/arquitetura`, `tag:#area/produto`, `tag:#area/backend`, `tag:#area/ux-ui`, `tag:#area/contratos`, `tag:#area/governanca`

Por tipo, para separar decisão de especificação e de execução:

`tag:#tipo/adr`, `tag:#tipo/hld`, `tag:#tipo/feature`, `tag:#tipo/task`, `tag:#tipo/contrato`

### Tags como nós

Em **Filtros** / *Filters*, a chave **Tags** faz as próprias tags virarem nós do grafo. Ligando-a, `area/arquitetura` e `tipo/adr` aparecem como círculos ligados a todos os documentos que as usam, somando-se aos mapas de área. É o recorte mais completo, e também o mais carregado.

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
- [ ] Uma busca por `tag:#status/aprovado` não traz nada de `rascunhos/`.
- [ ] O comando de inserir modelo lista os arquivos de `templates/`.
- [ ] O painel de propriedades mostra `tipo`, `status`, `area` e `atualizado_em` ao abrir qualquer documento.

## 8. Pendências

> **PENDENTE:** decidir se o uso do plugin da comunidade **Colored Tags** será adotado pela equipe, já que ele adiciona dependência externa ao vault.

> **PENDENTE:** definir se os arquivos de configuração do Obsidian, em `.obsidian/`, devem ser versionados por completo ou apenas o diretório `snippets/`.

---

**Área:** [Governança](areas/area-governanca.md)
