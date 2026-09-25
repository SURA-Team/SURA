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

# Convenções do vault Obsidian

Este documento define como a documentação do SURA é organizada dentro do Obsidian: onde cada documento vive, quais propriedades ele carrega, quais tags existem e o que cada cor significa.

Ele vale tanto para pessoas quanto para agentes de IA.

## 1. Separação entre acervo e elaboração

| Pasta | Conteúdo | Uso pelos agentes de IA |
| --- | --- | --- |
| `docs/` | Acervo do projeto, sob curadoria | **Única fonte de contexto.** Respeitando o `status` de cada documento |
| `rascunhos/` | Documentos em elaboração, ainda sem validação humana | **Único destino da escrita** de documentos novos. Nunca citado como decisão |

Um agente não deve tratar um documento de `rascunhos/` como requisito, regra, contrato ou decisão. O fluxo completo de aprovação está em [Rascunhos](../../rascunhos/README.md).

## 2. Propriedades obrigatórias

Todo documento Markdown começa com um bloco de propriedades. O Obsidian as exibe no painel de propriedades e as usa em buscas e tabelas.

```yaml
---
tipo: feature
status: em-revisao
identificador: FEAT-AUTH-001
modulo: autenticacao-e-acessos
area: backend
decisao: proposto
atualizado_em: 2026-09-23
aprovado_por:
aprovado_em:
tags:
  - tipo/feature
  - status/em-revisao
  - area/produto
  - modulo/autenticacao-e-acessos
---
```

| Propriedade | Obrigatória | Significado |
| --- | --- | --- |
| `tipo` | Sim | Tipo documental, do vocabulário da seção 3 |
| `status` | Sim | Situação documental, do vocabulário da seção 4 |
| `area` | Sim | Disciplina responsável pelo documento, do vocabulário da seção 5 |
| `aliases` | Quando o nome do arquivo for genérico | Nomes alternativos do documento, conforme a seção 2.1 |
| `identificador` | Quando houver | `RF-...`, `RN-...`, `FEAT-...`, `TASK-...` ou `ADR-...` |
| `modulo` | Quando aplicável | Módulo a que o documento pertence; define também a sub-área, conforme a seção 5.1 |
| `decisao` | Somente em ADR | Situação da decisão: `proposto`, `aceito`, `substituido` ou `descontinuado` |
| `execucao` | Somente em Task concluída | Resultado da execução da Task; use `concluida` quando todos os critérios de aceite tiverem evidência |
| `atualizado_em` | Sim | Data da última alteração relevante, no formato `AAAA-MM-DD` |
| `aprovado_por` | Sim | Pessoa que validou; vazio enquanto não houver aprovação |
| `aprovado_em` | Sim | Data da aprovação; vazio enquanto não houver aprovação |
| `tags` | Sim | Espelho visual das propriedades, conforme a seção 6 |

`status`, `decisao` e `execucao` são coisas diferentes: `status` diz se o **documento** foi validado; `decisao` diz se a **decisão arquitetural** registrada nele foi aceita; `execucao` diz se a entrega descrita por uma **Task** foi concluída. Uma Task aprovada ainda pode não estar concluída, e uma conclusão deve ser registrada sem alterar o significado de `status`.

### 2.1 Nomes de arquivo genéricos e `aliases`

Alguns documentos se repetem em todo módulo e, por isso, têm o mesmo nome de arquivo em pastas diferentes: `README.md`, `hld-do-modulo.md`, `requisitos-funcionais.md`, `regras-de-negocio.md`, `casos-de-uso.md` e `matriz-de-permissoes.md`. Com os seis módulos previstos documentados, o vault terá seis arquivos chamados `hld-do-modulo`.

Os nomes **não mudam**: a pasta é que diz de qual módulo o documento é, e renomear quebraria links e histórico. O que resolve a ambiguidade é a propriedade `aliases`, que o Obsidian usa no seletor rápido, no autocompletar de links e na busca:

```yaml
---
tipo: hld
aliases:
  - HLD do módulo — Autenticação e Acessos
  - HLD Auth
status: em-revisao
modulo: autenticacao-e-acessos
area: arquitetura
---
```

Regras:

- o primeiro alias é **igual ao título H1** do documento, que já é único em todo o acervo;
- o segundo é a forma curta usada na conversa do dia a dia, quando existir;
- dois documentos nunca compartilham o mesmo alias;
- `aliases` não substitui o texto do link, definido na seção 7.

O `aliases` melhora o seletor e a busca, mas **não muda o rótulo do nó no grafo**, que continua sendo o nome do arquivo. Quem dá contexto ao grafo é a sub-área da seção 5.1.

## 3. Vocabulário de `tipo`

| Valor | Usado em |
| --- | --- |
| `governanca` | Documentos de `docs/00-governanca/` |
| `produto` | Documentos de `docs/01-produto/` |
| `hld` | HLD geral e HLDs de módulo |
| `adr` | Registros de decisão arquitetural |
| `requisito` | Requisitos funcionais de um módulo |
| `requisito-nao-funcional` | Requisitos não funcionais |
| `regra` | Regras de negócio |
| `overview` | `README.md` de um módulo |
| `feature` | Feature Specs |
| `task` | Tasks de qualquer categoria |
| `contrato` | Contratos e suas convenções |
| `ux` | Documentos de `docs/05-experiencia-do-usuario/` |
| `referencia` | Matrizes, casos de uso, diagramas e material de apoio |
| `indice` | Documentos cuja função é apontar para outros |
| `modelo` | Modelos reutilizáveis de `templates/` |

Os tipos se agrupam assim na leitura do dia a dia:

| Agrupamento | Tipos |
| --- | --- |
| Decisão e arquitetura | `adr`, `hld` |
| Produto | `feature`, `requisito`, `requisito-nao-funcional`, `regra`, `overview`, `produto` |
| Execução e integração | `task`, `contrato` |
| Experiência | `ux` |
| Apoio | `referencia`, `indice`, `modelo`, `governanca` |

## 4. Vocabulário de `status`

| Valor | Significado | Onde vive |
| --- | --- | --- |
| `aprovado` | Validado por pessoa responsável; vale como contexto e como decisão | `docs/` |
| `em-revisao` | Está no acervo, mas ainda não foi validado | `docs/` |
| `rascunho` | Em elaboração; não vale como decisão | `rascunhos/` |
| `obsoleto` | Substituído ou descontinuado; mantido por histórico | `docs/` |

Hoje **nenhum** documento do repositório está `aprovado`. O acervo inteiro está `em-revisao` porque foi importado de fontes legadas e ainda depende de validação. Um agente que precise de uma decisão firme deve verificar o `status` antes de tratar o conteúdo como definitivo.

## 5. Vocabulário de `area`

A `area` responde "de quem é este documento". Ela agrupa por disciplina, atravessando módulos e tipos: permite ver, de uma vez, tudo que é de arquitetura ou tudo que é de backend.

| Valor | Reúne |
| --- | --- |
| `arquitetura` | ADRs, HLDs, requisitos não funcionais e diagramas |
| `produto` | Overviews de módulo, Feature Specs, requisitos funcionais, regras de negócio, casos de uso e matrizes |
| `ux-ui` | Pesquisas, fluxos, wireframes, especificações de interface e conteúdo |
| `contratos` | OpenAPI, contratos de eventos e suas convenções |
| `backend` | Tasks de implementação de serviços |
| `frontend` | Tasks de implementação de interfaces |
| `testes` | Estratégia, cenários e evidências de qualidade |
| `infraestrutura` | Ambientes, entrega, monitoramento e operação |
| `documentacao` | Trabalho sobre a própria documentação técnica |
| `governanca` | Regras do repositório, índices e modelos |

`documentacao` e `governanca` são próximas, mas distintas: `documentacao` é o trabalho de escrever e revisar a documentação; `governanca` são as regras que definem como o repositório funciona.

### 5.1 Sub-áreas por módulo

A `area` responde "de quem é o documento"; a **sub-área** responde "de que módulo ele é". São dois eixos independentes, e todo documento que tratar de um módulo específico pertence aos dois:

| Eixo | Propriedade | Pergunta | Exemplo |
| --- | --- | --- | --- |
| Área | `area` | De qual disciplina é? | `arquitetura` |
| Sub-área | `modulo` | De qual parte do produto é? | `autenticacao-e-acessos` |

A sub-área existe por três motivos:

1. **dá a cada módulo um nó de nome único.** A tag `modulo/autenticacao-e-acessos` é inconfundível no grafo e agrupa em torno de si os arquivos de nome genérico da seção 2.1;
2. **mantém a `area` limpa.** Sem ela, o HLD de um módulo precisa escolher entre a disciplina e o módulo. Com ela, o HLD é `area: arquitetura` e sub-área `autenticacao-e-acessos`, sem exceções nem notas de desvio nos mapas;
3. **reúne o que o Overview não alcança.** Os documentos de um módulo estão espalhados por `02-arquitetura/` (ADRs e requisitos não funcionais), `03-modulos/`, `04-contratos/`, `05-experiencia-do-usuario/` e `09-tasks/`. O mapa do módulo é o único lugar que os lista juntos.

Preencha `modulo` sempre que o documento tratar de um módulo específico, inclusive fora de `03-modulos/`. Um ADR cuja decisão vale para todo o SURA permanece **sem** `modulo`; um ADR que decide algo de um módulo recebe o dele. Quando o documento pertencer a mais de um módulo, liste todos:

```yaml
modulo:
  - estrutura-organizacional
  - usuarios
```

### 5.2 Mapas de área e de módulo

Os mapas ficam em [`docs/00-governanca/areas/`](areas/README.md), em duas famílias: `area-<disciplina>.md` e `modulo-<modulo>.md`. Todo documento termina com um rodapé apontando para os mapas a que pertence. Isso produz dois efeitos:

- na leitura, um clique leva de qualquer documento ao panorama da sua disciplina ou do seu módulo;
- no painel de backlinks de um mapa, a lista do módulo se mantém sozinha, sem depender de edição manual.

Os mapas ficam fora do grafo: quem agrupa os documentos ali são as tags `area/` e `modulo/`, conforme a [seção 3 da Configuração do Obsidian](configuracao-do-obsidian.md#3-colorir-o-grafo).

Ao criar um documento, mantenha o rodapé. Sem módulo:

```markdown
---

**Área:** [Arquitetura](<caminho-relativo>/00-governanca/areas/area-arquitetura.md)
```

Com módulo, os dois eixos na mesma linha, separados por `·`:

```markdown
---

**Área:** [Arquitetura](<caminho-relativo>/00-governanca/areas/area-arquitetura.md) · **Módulo:** [Autenticação e Acessos](<caminho-relativo>/00-governanca/areas/modulo-autenticacao-e-acessos.md)
```

O caminho é relativo à pasta do documento. Se a área ou o módulo ainda não tiver mapa, crie-o a partir de um dos existentes e registre-o em [Mapa das áreas](areas/README.md).

O mapa do módulo é um índice (`tipo: indice`) e não repete conteúdo: ele diz **onde está cada coisa**, enquanto o `README.md` do módulo, que é o Overview, diz **o que o módulo é**.

## 6. Tags

As tags espelham as propriedades e existem para a leitura visual: cor, painel de tags, busca e grafo. São seis famílias, cada uma respondendo a uma pergunta:

| Família | Pergunta | Exemplos |
| --- | --- | --- |
| `status/` | Posso usar como fonte? | `status/aprovado`, `status/em-revisao`, `status/rascunho`, `status/obsoleto` |
| `tipo/` | O que este documento é? | `tipo/adr`, `tipo/feature`, `tipo/task`, `tipo/hld` |
| `area/` | De quem é? | `area/arquitetura`, `area/backend`, `area/produto`, `area/ux-ui` |
| `modulo/` | De que parte do produto? É a sub-área da seção 5.1 | `modulo/autenticacao-e-acessos` |
| `decisao/` | A decisão foi aceita? | `decisao/proposto`, `decisao/aceito` |
| `execucao/` | A entrega da Task foi concluída? | `execucao/concluida` |

Ao alterar uma propriedade, altere a tag correspondente na mesma edição. Propriedade e tag divergentes tornam a busca não confiável.

### Destaque

Fora das cinco famílias existe uma tag avulsa, `destaque`, para favoritar um documento:

```yaml
tags:
  - destaque
  - tipo/feature
  - status/em-revisao
  - area/produto
  - modulo/autenticacao-e-acessos
```

Ela responde a outra pergunta: **vale a pena olhar este antes dos outros?** Use-a para o que está em foco agora — o documento de uma decisão que precisa sair, a feature em discussão, a task que destrava o resto.

Regras de uso:

- `destaque` não substitui nenhuma outra tag: um documento em destaque continua tendo seu tipo, sua situação e sua área;
- é temporária. Ao sair do foco, remova a tag, em vez de deixá-la acumular;
- não altera o valor do documento. Um rascunho em destaque continua sendo um rascunho e não vale como fonte;
- mantenha poucos documentos em destaque ao mesmo tempo. Se tudo está em destaque, nada está.

Para filtrar em tabelas do Bases, acrescente também a propriedade `destaque: true`.

### Cores

A paleta parte da cor base do SURA:

```text
#7668ff = hsl(246, 100%, 70%)
```

Ela se divide em duas faixas, conforme o papel de cada família:

- **faixa viva**, usada por `destaque` e `area/`: tons saturados em torno da cor base, com o matiz variando entre 210° e 294°. São cores irmãs de `#7668ff`, próximas o bastante para parecerem da mesma família e distantes o bastante para se distinguirem entre si;
- **faixa apagada**, usada por `tipo/`, `modulo/`, `status/` e `decisao/`: matiz fixo em 246°, com saturação baixa. Mesma origem, mas recuada.

Não há cor quente nas tags. O grafo segue uma paleta própria, de sete cores distintas, descrita na [seção 3 da Configuração do Obsidian](configuracao-do-obsidian.md#3-colorir-o-grafo).

Como o matiz é único, a leitura se apoia em três sinais combinados:

1. **o tratamento da pílula**, que identifica a família;
2. **o contraste**, que define a ordem de leitura;
3. **o próprio texto da tag**, que continua sendo a informação definitiva.

### Hierarquia de contraste

O contraste é o que decide o que o olho encontra primeiro. A ordem é deliberada:

| Ordem | Família | Tratamento | Por quê |
| --- | --- | --- | --- |
| 1 | `destaque` | Pílula clara com anel e estrela | É o que você marcou para olhar primeiro |
| 2 | `area/` | Contorno grosso em tom vivo | Diz de quem é o documento, o corte mais usado na navegação |
| 3 | `tipo/` | Pílula sólida em tom médio | Diz o que o documento é |
| 4 | `execucao/` | Pílula com marca de conclusão | Destaca entregas encerradas sem confundir execução e aprovação |
| 5 | `modulo/` | Contorno fino | Classificação secundária |
| 6 | `status/` e `decisao/` | Pílula e contorno quase neutros | Informam sem competir: quase todo documento tem a mesma situação |

A situação documental fica de propósito no fim da escala. Como praticamente todo o acervo está `em-revisao`, destacá-la faria o vault inteiro gritar a mesma informação.

Dentro de `status/` o contraste também é ordenado, do mais firme ao mais apagado:

```text
aprovado  >  em-revisao  >  rascunho  >  obsoleto
```

Assim, um documento aprovado se sobressai entre os demais status sem disputar atenção com a área ou com o destaque.

As famílias `tipo/` e `area/` ocupam faixas próximas da escala, e é o tratamento que as separa: `tipo/` é preenchido, `area/` é contornado.

Cores por valor:

| Tag | Tom no tema escuro | Contraste |
| --- | --- | --- |
| `destaque` | Preenchido em violeta claro `#b3a8ff`, anel na cor base e estrela | Máximo |
| `area/arquitetura` | Cor base `#7668ff` | Alto |
| `area/produto` | Violeta-púrpura `#a46afb` | Alto |
| `area/backend` | Azul-violeta `#5c7cff` | Alto |
| `area/contratos` | Orquídea `#c968f3` | Alto |
| `area/ux-ui` | Azul vivo `#3899fa` | Alto |
| `area/documentacao` | Magenta-violeta `#de70eb` | Alto |
| `area/frontend` | Violeta claro `#a58fff` | Alto |
| `area/testes` | Azul-índigo `#3942ef` | Alto |
| `area/governanca` | Azul acinzentado `#6487d8` | Médio-alto |
| `area/infraestrutura` | Púrpura média `#9a59cf` | Médio-alto |
| `tipo/adr` e `tipo/hld` | Índigo saturado | Médio |
| `tipo/feature`, `tipo/requisito`, `tipo/regra` | Índigo médio | Médio |
| `tipo/task`, `tipo/contrato` e `tipo/ux` | Violeta médio | Médio |
| `tipo/referencia`, `tipo/indice`, `tipo/modelo`, `tipo/governanca` | Ardósia | Médio-baixo |
| `modulo/*` | Lilás acinzentado, contorno fino | Baixo |
| `status/aprovado` | Índigo escuro com texto lilás claro | Baixo, o maior entre os status |
| `status/em-revisao` | Ardósia arroxeada | Mais baixo |
| `status/rascunho` | Ardósia neutra | Ainda mais baixo |
| `status/obsoleto` | Ardósia apagada, riscado | Mínimo |
| `decisao/*` | Contorno tracejado quase neutro | Mínimo |
| `execucao/concluida` | Índigo claro com marca de conclusão | Médio-alto |

A definição está em `.obsidian/snippets/sura-tags.css`. O arquivo traz um bloco próprio para o tema claro, em que a hierarquia é a mesma, mas invertida em luminosidade: o que precisa de contraste escurece e o que precisa recuar clareia.

No grafo, as tags viram nós em índigo escuro, e os documentos são coloridos pelo grupo do seu tipo, não pela situação documental. A paleta do grafo está na [seção 3 da Configuração do Obsidian](configuracao-do-obsidian.md#3-colorir-o-grafo).

## 7. Links e referências

O acervo é lido por pessoas e por agentes de IA, e os dois resolvem uma referência de maneiras diferentes: a pessoa clica no link; o agente busca o identificador no repositório. Um apontamento bem escrito serve aos dois ao mesmo tempo.

### 7.1 O texto do link nomeia o alvo

O texto visível diz **qual documento é**, não qual é o papel dele naquele parágrafo. "HLD do módulo" some num resultado de busca ou num painel de backlinks; "HLD do módulo de Autenticação e Acessos" continua dizendo o que é. A regra vale inclusive para links dentro do próprio módulo, porque o texto viaja para fora do arquivo em que foi escrito.

| Tipo do alvo | Forma canônica do texto |
| --- | --- |
| Overview do módulo | `Overview de <Módulo>` |
| HLD do módulo | `HLD do módulo de <Módulo>` |
| HLD geral | `HLD geral do SURA` |
| Requisitos funcionais | `Requisitos funcionais de <Módulo>` |
| Regras de negócio | `Regras de negócio de <Módulo>` |
| Requisitos não funcionais | `Requisitos não funcionais de <Módulo>` |
| Contrato OpenAPI | `Contrato OpenAPI de <Módulo>` |
| Feature Spec | `FEAT-<MODULO>-<NNN> — <Título>` |
| Task | `TASK-<MODULO>-<NNN> — <Título>` |
| ADR | `ADR-<NNN> — <Título>` na primeira citação do documento; `ADR-<NNN>` nas seguintes |
| Casos de uso e matrizes | `<Documento> de <Módulo>` |
| Mapa de área ou de módulo | `Área — <Disciplina>` ou `Módulo — <Módulo>` |

Nunca use o caminho do arquivo como texto do link.

### 7.2 O identificador acompanha a referência

Links dependem de o caminho estar correto; identificadores, não. `RF-AUTH-24`, `RN-AUTH-09`, `ADR-014` e `FEAT-AUTH-006` são chaves únicas e localizáveis por busca em todo o repositório, e é assim que um agente de IA chega à fonte.

Por isso, sempre que a informação referenciada tiver identificador, cite-o no texto, com ou sem link. Citar `ADR-014` sem link é aceitável; escrever "conforme o ADR correspondente" não é.

### 7.3 Referência a uma seção aponta para a seção

Se o apontamento é para um trecho específico de um documento longo, o link leva ao trecho, e o texto continua nomeando a seção:

```markdown
conforme a [seção 6.1 do HLD do módulo de Autenticação e Acessos](../hld-do-modulo.md#61-login)
```

Assim o leitor cai no parágrafo certo, e o agente sabe qual seção ler sem carregar o documento inteiro. O texto repete o número da seção de propósito: se a âncora falhar, a informação continua lá.

Os títulos numerados do acervo produzem âncoras no formato do GitHub e do VS Code: minúsculas, sem pontuação, palavras separadas por hífen, acentos preservados — `### 6.1 Login` vira `#61-login`. No Obsidian a âncora pode não ser encontrada e o documento abre no topo, que é o comportamento de hoje; nada piora.

> **PENDENTE:** confirmar se a equipe prefere âncoras no formato do GitHub, como adotado acima, ou no formato do Obsidian (`#6.1 Login`). Os dois não são compatíveis entre si, e a escolha determina em qual ferramenta o salto funciona.

### 7.4 Links relativos, sempre

Todo link interno usa caminho relativo, como `../regras-de-negocio.md`. Não use `[[wikilinks]]`: eles resolvem apenas dentro do Obsidian e não informam o caminho a quem lê o arquivo fora dele.

### 7.5 Catálogo e proveniência

Duas coisas diferentes recebem tratamentos diferentes:

- **proveniência** é o vínculo entre uma afirmação e a fonte dela — "esta validade vem do `ADR-005`". Nunca remova, nunca substitua por indireção;
- **catálogo** é a enumeração do que existe. Pode ser consolidado num único lugar, e o lugar do catálogo de um módulo é o mapa do módulo.

Ao consolidar um catálogo, verifique item a item se aquele apontamento aparece em outro lugar do documento. Se for a única ocorrência, ele não é catálogo: é proveniência, e fica.

## 8. Buscas úteis

Situação:

| Objetivo | Consulta |
| --- | --- |
| Documentos em destaque | `tag:#destaque` |
| Tudo que pode ser usado como fonte | `tag:#status/aprovado` |
| O que ainda depende de validação | `tag:#status/em-revisao` |
| O que está em elaboração | `path:rascunhos/` |
| Documentos com pendência aberta | `"**PENDENTE:**"` |
| Conflitos registrados | `"Conflito de fontes"` |

Agrupamentos:

| Objetivo | Consulta |
| --- | --- |
| Todos os ADRs | `tag:#tipo/adr` |
| Todas as Feature Specs | `tag:#tipo/feature` |
| Tudo de arquitetura | `tag:#area/arquitetura` |
| Tudo de backend | `tag:#area/backend` |
| Tudo do módulo de autenticação | `tag:#modulo/autenticacao-e-acessos` |
| Decisões ainda não aceitas | `tag:#decisao/proposto` |
| Tasks concluídas | `tag:#tipo/task tag:#execucao/concluida` |

Cruzamentos:

| Objetivo | Consulta |
| --- | --- |
| Tasks de backend do módulo | `tag:#tipo/task tag:#area/backend tag:#modulo/autenticacao-e-acessos` |
| Arquitetura já validada | `tag:#area/arquitetura tag:#status/aprovado` |
| Features que ainda dependem de validação | `tag:#tipo/feature tag:#status/em-revisao` |
| Contratos do módulo de autenticação | `tag:#area/contratos tag:#modulo/autenticacao-e-acessos` |

## 9. Configuração manual no Obsidian

O passo a passo está em [Configuração do Obsidian](configuracao-do-obsidian.md).

## 10. Pendências

> **PENDENTE:** definir quem são as pessoas responsáveis por aprovar documentos por área, informação exigida pelo campo `aprovado_por`.

> **PENDENTE:** decidir se o acervo atual, hoje inteiro `em-revisao`, será validado documento a documento ou em lotes por área.

> **PENDENTE:** confirmar se `rascunhos/` deve ser versionado no Git junto com `docs/` ou mantido fora do controle de versão.

---

**Área:** [Governança](areas/area-governanca.md)
