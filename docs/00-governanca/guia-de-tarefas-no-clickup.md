---
tipo: governanca
status: obsoleto
area: governanca
atualizado_em: 2026-11-06
aprovado_por: Eduardo Kipper
aprovado_em: 2026-09-30
tags:
  - tipo/governanca
  - status/obsoleto
  - area/governanca
---

# Guia de tarefas no ClickUp

> **Obsoleto.** O ClickUp foi substituído pelo Suricato. Use o [Guia de tarefas no Suricato](guia-de-tarefas-no-suricato.md). Este guia fica só como histórico.

## 1. Objetivo

Este guia orienta o agente de IA a transformar uma Task aprovada do SURA em uma tarefa do ClickUp, usando o plugin do ClickUp. A tarefa do ClickUp:

- é atribuída à pessoa da equipe mais adequada para executá-la;
- indica quem revisa a entrega;
- reescreve a Task em linguagem simples, como uma história curta;
- traz uma brincadeira com o tema da pessoa responsável, para descontrair sem tirar o foco do trabalho;
- orienta a pessoa a criar a própria branch;
- lembra que a pessoa responsável conclui a Task e a envia no pull request, junto com a entrega.

A Task em `docs/09-tasks/` continua sendo a fonte. A execução, da branch ao encerramento, segue o [Guia de execução de tasks](guia-de-execucao-de-tasks.md). A tarefa do ClickUp é uma versão de leitura, e não substitui nem altera o documento.

## 2. Quando usar

Crie a tarefa no ClickUp somente quando a Task:

- estiver em `docs/09-tasks/<categoria>/`;
- tiver `status: aprovado`, com `aprovado_por` e `aprovado_em` preenchidos;
- não tiver `execucao: concluida`.

Não crie tarefa a partir de documentos de `rascunhos/`, de Tasks `em-revisao` ou de Tasks já concluídas. Se o pedido envolver uma delas, informe o motivo e não prossiga.

## 3. Equipe

| Pessoa            | Função                               | Nível        | Tema da brincadeira                                        |
| ----------------- | ------------------------------------ | ------------ | ---------------------------------------------------------- |
| Bianca Volpato    | Designer UX/UI e Produto             | Pleno        | Macaquinha e George, o Curioso                             |
| Eduardo Kipper    | Tech Lead e Dev Fullstack            | Tech Lead    | Homem de Ferro                                             |
| Guilherme Fischer | Code Review, Qualidade e Dev Backend | Trainee      | Pokémon e mestre Pokémon, com lembrete de tomar a ritalina |
| Henrique Gravi    | Code Review, DevOps e Dev Backend    | Trainee      | Internacional, futebol e viagem para Gravataí              |
| João Emanuel      | Dev Backend                          | Júnior/Pleno | Canadá, quarto 304, número 304 e a memória que falha       |

Nas demais seções, as pessoas são citadas pelo primeiro nome. No cabeçalho da tarefa do ClickUp, use o nome completo.

Ao atribuir a tarefa, localize a pessoa pelo nome completo na área de trabalho do ClickUp. Se houver mais de uma pessoa com o mesmo nome, ou se não houver nenhuma, pergunte antes de atribuir.

## 4. Escolha do responsável e dos revisores

### 4.1 Papéis na tarefa

| Papel | O que faz | Quantidade |
| --- | --- | --- |
| Responsável | Executa a Task e entrega o resultado | Uma pessoa |
| Revisão de código | Revisa o pull request antes do merge | Uma pessoa, diferente do responsável |
| Revisão técnica | Confere arquitetura, segurança e aderência aos ADRs | Quando a Task tocar arquitetura, segurança, autenticação ou contratos |
| Apoio e revisão de Produto/UX | Confirma comportamento, textos e experiência | Quando a Task tiver impacto em Produto ou interface |

Ninguém revisa a própria entrega.

O responsável aprova os documentos que produz, preenchendo `aprovado_por` e `aprovado_em`. Os revisores aprovam o pull request, e é essa aprovação que libera o merge, conforme o [Fluxo de alteração do acervo](fluxo-de-alteracao-do-acervo.md#3-papéis-e-aprovações). O merge e a resolução de conflitos cabem ao revisor de código ou, na falta dele, ao revisor seguinte da tabela, conforme a [seção 5.7 do Fluxo de alteração do acervo](fluxo-de-alteracao-do-acervo.md#57-fazer-o-merge).

### 4.2 Indicação padrão por categoria

| Categoria da Task          | Responsável indicado                                                                                                                                  | Revisão de código                                    | Revisão técnica                                             | Produto/UX                                       |
| -------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------- | ----------------------------------------------------------- | ------------------------------------------------ |
| `backend/`                 | João ou Eduardo; Guilherme ou Henrique quando o escopo for pequeno e bem delimitado                                                                   | João, quando o responsável for Eduardo; Guilherme ou Henrique, quando o responsável for João; um revisa o outro, quando o responsável for Guilherme ou Henrique | Eduardo, quando não for o responsável                       | Bianca, quando houver impacto visível ao usuário |
| `frontend/`                | Eduardo                                                                                                                                               | Guilherme ou Henrique                                | —                                                           | Bianca                                           |
| `testes/`                  | Guilherme                                                                                                                                             | Henrique                                             | Eduardo, quando necessário                                  | —                                                |
| `infraestrutura/`          | Henrique                                                                                                                                              | Guilherme                                            | Eduardo                                                     | —                                                |
| `ux-ui/`                   | Bianca                                                                                                                                                | —                                                    | Eduardo, quando a entrega afetar contratos ou implementação | Eduardo                                          |
| `documentacao/` de Produto | Bianca                                                                                                                                                | —                                                    | Eduardo                                                     | Eduardo                                          |
| `documentacao/` técnica    | Pessoa cujo papel corresponde ao assunto: arquitetura e contratos com Eduardo, infraestrutura com Henrique, qualidade com Guilherme, backend com João | João, quando não for o responsável; Guilherme ou Henrique, quando João for o responsável | Eduardo, quando não for o responsável; Bianca, quando Eduardo for o responsável | —                                                |

### 4.3 Critérios de desempate

1. **Complexidade:** Tasks que decidem arquitetura, segurança, criptografia, autorização ou contratos entre serviços vão para Eduardo ou para João com revisão técnica de Eduardo. Trainees recebem Tasks de escopo delimitado e critérios de aceite claros.
2. **Continuidade:** prefira quem executou Tasks da mesma cadeia de dependências.
3. **Carga atual:** consulte no ClickUp as tarefas abertas de cada pessoa e prefira quem estiver menos ocupado.
4. **Aprendizado:** quando dois nomes forem igualmente adequados, prefira o trainee e registre Eduardo como revisão técnica.

Registre na prévia, em uma frase, por que a pessoa foi escolhida. Se a Task exigir contratação ou pagamento de serviço, não escolha o responsável: marque `PENDENTE` e pergunte.

Quando Bianca for a responsável, a revisão de Produto é feita por Eduardo.

## 5. Estrutura da tarefa no ClickUp

### 5.1 Nome

Use o identificador e o título da Task, sem brincadeira:

```text
TASK-DOC-016 — Elaborar a Visão do Produto do SURA
```

### 5.2 Descrição

Siga este modelo. As seções com `<personagem>` recebem o tema do responsável, conforme a seção 7.

```markdown
**Responsável:** <nome> — <função>
**Revisão de código:** <nome ou "não se aplica">
**Revisão técnica:** <nome ou "não se aplica">
**Apoio e revisão de Produto/UX:** <nome, "não se aplica" ou PENDENTE>
**Identificação:** <categoria> <módulo-ou-área> <slug-da-task>
**Documento da task:** <link para o arquivo no GitHub>

## A história
Duas ou três frases com o tema da pessoa, seguidas do problema real e do objetivo da Task.

## O que <personagem> precisa fazer
Passos numerados, cada um com um título curto em negrito e uma explicação de uma a três frases.

**Regra de ouro:** o que ninguém confirmou vira PENDENTE.

## Como saber que terminou
Checklist com os critérios de aceite da Task, seguida da frase: "Ao terminar, marque estes critérios na própria Task, registre a conclusão e envie a Task concluída no pull request, junto com a entrega."

## Arquivos que precisam ser entregues

## Repositório e branch

## Dependências

## O que NÃO é trabalho de <personagem>

## Pendências
```

### 5.3 Campos do ClickUp

| Campo | Preenchimento |
| --- | --- |
| Nome | Conforme a seção 5.1 |
| Descrição | Conforme a seção 5.2 |
| Responsável (assignee) | Pessoa escolhida na seção 4 |
| Observadores (watchers) | Todos os revisores da tarefa, que também continuam nomeados, com seus papéis, no cabeçalho da descrição |
| Checklist | Um item por critério de aceite da Task |
| Tags | Categoria, módulo ou área, e slug da Task |
| Prazo e prioridade | Somente se informados pela pessoa que pediu a criação. Nunca inventar |
| Dependências | Relacionar a tarefa bloqueadora quando ela já existir no ClickUp |

O ClickUp acompanha a execução da tarefa, e o documento da Task não é alterado pelo agente:

- a conclusão da tarefa no ClickUp não gera atualização automática da Task. O responsável marca os critérios de aceite, registra `execucao: concluida` e envia a Task concluída no pull request, conforme a [seção 8 do Guia de execução de tasks](guia-de-execucao-de-tasks.md#8-conclusão-da-task);
- o responsável fecha a tarefa no ClickUp depois do merge;
- o link da tarefa do ClickUp não é registrado no documento da Task. A tarefa é localizada no ClickUp pelo identificador da Task.

### 5.4 Lista de destino

As tarefas são criadas no espaço do SURA no ClickUp, organizado nestas pastas e listas:

| Pasta | Listas |
| --- | --- |
| 00 — Produto e Descoberta | Solicitações, Discovery e Refinamento, Roadmap, UX/UI Design |
| 01 — Desenvolvimento | Sprints |
| 02 — Qualidade e Releases | Defeitos, Planos de Teste, Releases |
| 03 — Gestão Técnica | Dívida Técnica, Arquitetura e Decisões, Infraestrutura e DevOps, Segurança e Observabilidade |
| 04 — Sustentação | Incidentes, Solicitações de Suporte, Análises de Causa |

Não existe lista fixa por categoria de Task. A cada tarefa, o agente:

1. apresenta na prévia as listas acima e pergunta em qual a tarefa deve ser criada;
2. quando a escolha for uma sprint, usa a sprint cujo período inclui a data de hoje;
3. se não houver exatamente uma sprint nessa condição, lista as sprints existentes e pergunta qual usar.

O agente não cria listas, pastas nem sprints.

## 6. Adaptação do texto

A tarefa do ClickUp precisa ser entendida por quem está chegando agora. Ao reescrever:

- use frases curtas e voz ativa, falando diretamente com a pessoa;
- explique siglas e termos técnicos na primeira vez em que aparecerem;
- transforme o escopo em passos numerados, na ordem em que o trabalho acontece;
- mantenha literalmente identificadores, caminhos de arquivo, nomes de endpoints, comandos e valores;
- copie os critérios de aceite sem alterar o sentido; eles são o que será verificado;
- mantenha todos os itens de `Fora do escopo`, `Dependências` e `Pendências`;
- aponte para os documentos de referência pelo link, sem copiar seu conteúdo.

O agente **não** pode:

- acrescentar requisito, regra, prazo, meta, prioridade ou responsável que não esteja na Task;
- resolver uma pendência da Task no texto do ClickUp;
- omitir um critério de aceite, uma dependência ou uma pendência para encurtar o texto.

## 7. Brincadeiras

### 7.1 Regras

- O tema da tarefa é o do **responsável**. Revisores podem ganhar, no máximo, uma menção curta com o próprio tema.
- A brincadeira aparece na história, nos títulos das seções e em comentários curtos entre os passos. Ela **nunca** entra em identificadores, caminhos, comandos, critérios de aceite ou pendências.
- Cada passo precisa continuar compreensível se a brincadeira for removida.
- Use no máximo uma piada por passo. O conteúdo técnico ocupa a maior parte do texto.
- O humor é afetuoso e dirigido à equipe. Não use tema de uma pessoa para constranger outra.

### 7.2 Temas por pessoa

| Pessoa | Personagem nas seções | Vocabulário |
| --- | --- | --- |
| Bianca | "a macaquinha" | Bando, árvore, galhos, bananas, George, o Curioso, curiosidade, o homem do chapéu amarelo |
| Eduardo | "o Homem de Ferro" | Armadura, J.A.R.V.I.S., reator arc, laboratório da Stark, "Eu sou o Homem de Ferro", versões Mark I, Mark II |
| Guilherme | "o mestre Pokémon" | Pokédex, pokébola, ginásio, insígnia, evolução, batalha, "temos que pegar" |
| Henrique | "o camisa 10 do Inter" | Colorado, Beira-Rio, escalação, vestiário, VAR, gol, viagem para Gravataí |
| João | "o João" | Canadá, alce, maple, hóquei, quarto 304, número 304, HTTP 304 Not Modified, "não lembro o que aconteceu ontem", "por isso está tudo anotado aqui" |

### 7.3 Regra específica do Guilherme

Sempre que Guilherme for responsável ou revisor, a tarefa traz **pelo menos um** lembrete bem-humorado de tomar a ritalina, de preferência no início. O lembrete é um toque de descontração, sem orientação sobre dose ou uso de medicamento.

Exemplo:

> Antes de entrar no ginásio: ritalina tomada? Nenhum mestre Pokémon ganha insígnia distraído.

### 7.4 Exemplos de abertura

| Pessoa | Abertura |
| --- | --- |
| Bianca | "Todo bando de macacos precisa saber por que existe a árvore. E ninguém é mais curioso que o George para descobrir." |
| Eduardo | "J.A.R.V.I.S. detectou uma falha na armadura: a sessão do usuário ainda não sabe em qual dispositivo nasceu." |
| Guilherme | "Um Pokémon selvagem apareceu: um teste que ninguém escreveu. Ritalina tomada? Então prepare a pokébola." |
| Henrique | "O Inter não entra em campo sem escalação, e a AWS não sobe sem rede. Antes da viagem para Gravataí, tem jogo." |
| João | "Ninguém sabe exatamente o que aconteceu no quarto 304. Por isso, desta vez, está tudo anotado aqui." |

## 8. Repositório e branch

A pessoa responsável **cria a própria branch**. O agente:

- não cria a branch pelo plugin do ClickUp, pela integração do ClickUp com o GitHub, pelo `git` ou pela API do GitHub;
- não ativa a criação automática de branch ao criar a tarefa;
- informa o repositório, a branch base e o nome da branch.

A seção da tarefa segue este formato:

````markdown
## Repositório e branch

- **Repositório:** SURA-Team/docs-sura
- **Branch base:** main
- **Nome da branch:** docs/visao-do-produto

A branch não é criada automaticamente. Crie a sua antes de começar:

```bash
git checkout main
git pull
git checkout -b docs/visao-do-produto
```
````

Quando a Task informar o nome da branch, use-o. Quando não informar, siga a convenção:

| Categoria | Formato | Exemplo |
| --- | --- | --- |
| `documentacao/` | `docs/<assunto>` | `docs/visao-do-produto` |
| Demais categorias | `<categoria>/<nome-do-arquivo-da-task-sem-extensao>` | `backend/task-org-005-consulta-de-vinculos-e-contagens` |

Se a Task não informar o repositório ou a branch base, pergunte na prévia. Não suponha o repositório pela categoria.

Quando a entrega acontecer em repositório externo, como `SURA` ou `sura-app`, a conclusão da Task segue para o `docs-sura` em um pull request irmão, conforme a [seção 7 do Guia de execução de tasks](guia-de-execucao-de-tasks.md#7-etapa-3--execução-em-repositório-externo). A seção informa os dois repositórios, com o mesmo nome de branch:

````markdown
## Repositório e branch

- **Repositório da entrega:** <repositório externo informado na Task>
- **Repositório da Task:** SURA-Team/docs-sura
- **Branch base:** dev no repositório da entrega e main no `docs-sura`
- **Nome da branch:** backend/task-org-005-consulta-de-vinculos-e-contagens, nos dois repositórios

As branches não são criadas automaticamente. Crie as duas antes de começar, com o mesmo nome: a do repositório da entrega a partir da `dev` e a do `docs-sura` a partir da `main`. O código vai em um pull request contra a `dev` no repositório da entrega, e a Task concluída vai em um pull request irmão no `docs-sura`. Cada pull request traz o link do outro, e o do `docs-sura` só recebe merge depois do merge do código.
````

## 9. Fluxo do agente

1. Receba o identificador da Task, como `TASK-ORG-005`.
2. Leia a Task em `docs/09-tasks/` e confira as condições da seção 2.
3. Leia as referências principais da Task o suficiente para contar a história, sem acrescentar conteúdo a ela.
4. Pesquise o identificador no ClickUp. Se já existir uma tarefa, não crie outra: informe o link e pergunte se ela deve ser atualizada.
5. Escolha o responsável e os revisores, conforme a seção 4.
6. Redija o nome, a descrição, a checklist e as tags, conforme as seções 5 a 8.
7. Mostre a prévia completa à pessoa que pediu, com a justificativa da escolha do responsável e a pergunta sobre a lista de destino, conforme a seção 5.4, e aguarde a confirmação.
8. Crie a tarefa no ClickUp somente após a confirmação.
9. Informe o link da tarefa criada e as pendências que ficaram registradas.

## 10. Verificação antes de criar

- [ ] A Task está em `docs/09-tasks/`, com `status: aprovado`, e não está concluída.
- [ ] Não existe tarefa no ClickUp com o mesmo identificador.
- [ ] O responsável é uma única pessoa, e nenhum revisor é o próprio responsável.
- [ ] Todos os revisores estão como observadores e nomeados no cabeçalho da descrição.
- [ ] Todos os critérios de aceite da Task estão na checklist, sem alteração de sentido.
- [ ] Todos os itens de `Fora do escopo`, `Dependências` e `Pendências` da Task estão na descrição.
- [ ] Identificadores, caminhos, comandos e valores estão iguais aos da Task.
- [ ] Nenhuma brincadeira aparece em identificador, caminho, comando, critério de aceite ou pendência.
- [ ] Se Guilherme for responsável ou revisor, há pelo menos um lembrete da ritalina.
- [ ] A seção de branch diz que a pessoa cria a própria branch, e a criação automática não foi usada.
- [ ] Quando a entrega for em repositório externo, a seção de branch informa o repositório da entrega e o `docs-sura`, com o mesmo nome de branch.
- [ ] A seção "Como saber que terminou" pede que a Task concluída seja enviada no pull request.
- [ ] Prazo e prioridade só foram preenchidos se informados pela pessoa que pediu.
- [ ] A lista de destino, e a sprint quando for o caso, foi escolhida pela pessoa que pediu.
- [ ] A pessoa que pediu confirmou a prévia.

## 11. Exemplo

Tarefa gerada a partir da [TASK-DOC-016 — Elaborar a Visão do Produto do SURA](../09-tasks/documentacao/task-doc-016-elaborar-visao-do-produto-do-sura.md). O exemplo é ilustrativo e não define responsáveis reais para essa Task.

**Nome:** TASK-DOC-016 — Elaborar a Visão do Produto do SURA

````markdown
**Responsável:** Bianca Volpato — Designer UX/UI e Produto
**Revisão de código:** não se aplica
**Revisão técnica:** Eduardo Kipper
**Apoio e revisão de Produto:** Eduardo Kipper
**Identificação:** documentacao produto visao-do-produto
**Documento da task:** https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/documentacao/task-doc-016-elaborar-visao-do-produto-do-sura.md

## A história

Todo bando de macacos precisa saber por que existe a árvore: para que ela serve, quem mora nela, até onde vão os galhos e como saber se ela está dando boas bananas.

O SURA ainda não tem esse documento. Ele se chama Visão do Produto e fica no topo de toda a documentação. É dele que os módulos (Autenticação, Usuários, Chat...) herdam o sentido. Hoje a pasta `docs/01-produto/` tem só arquivos `.gitkeep` vazios, e ninguém escreveu essa história ainda.

A tarefa é escrever a primeira Visão do Produto do SURA. Curiosidade de George liberada.

## O que a macaquinha precisa fazer

1. **Juntar as bananas que já existem.** Ler o que já está em `docs/` e anotar de onde veio cada informação e qual é o status de cada arquivo. O que estiver `em-revisao` serve de pista, mas não é verdade confirmada.
2. **Perguntar para quem responde por Produto.** Mostrar o que encontrou e perguntar: "isto está certo?". Anotar o que foi confirmado, o que está errado e o que ninguém sabe.
3. **Escrever a Visão do Produto** em `rascunhos/01-produto/visao-e-estrategia/visao-do-produto.md`, com `status: rascunho`, falando de: problema, contexto, públicos, proposta de valor, objetivos, escopo, capacidades, indicadores, riscos, premissas e pendências.
4. **Apontar para os módulos.** Colocar links para os overviews dos módulos que já existem, sem copiar o conteúdo deles.
5. **Mostrar para Produto de novo e ajustar.** Registrar que a revisão aconteceu, sem dizer que o documento foi aprovado.

**Regra de ouro:** o que ninguém confirmou vira PENDENTE. Nada de inventar metas, prazos, prioridades nem quem é responsável por quê.

## Como saber que terminou

- [ ] A Visão do Produto foi criada no local definido, com `status: rascunho` e propriedades obrigatórias.
- [ ] O documento apresenta problema, público, proposta de valor, objetivos, escopo, capacidades, indicadores, riscos e pendências.
- [ ] As informações do acervo citam suas fontes e respectivos status.
- [ ] Informações não confirmadas estão marcadas como `PENDENTE`, sem decisões inventadas.
- [ ] Os links foram verificados e a revisão de Produto foi registrada.

Ao terminar, marque estes critérios na própria Task, registre a conclusão e envie a Task concluída no pull request, junto com a entrega.

## Arquivos que precisam ser entregues

1. Visão do Produto em `rascunhos/01-produto/visao-e-estrategia/visao-do-produto.md`.
2. Mapa das fontes: caminho, status e informação extraída de cada fonte.
3. Registro das definições: o que foi confirmado, os conflitos e os itens `PENDENTE`.
4. Registro da revisão de Produto, sem antecipar a aprovação.

## Repositório e branch

- **Repositório:** SURA-Team/docs-sura
- **Branch base:** main
- **Nome da branch:** docs/visao-do-produto

A branch não é criada automaticamente. Crie a sua antes de começar:

```bash
git checkout main
git pull
git checkout -b docs/visao-do-produto
```

## Dependências

- Quem responde por Produto precisa confirmar as definições e revisar o rascunho.
- As evidências de negócio precisam sustentar problema, proposta de valor, objetivos e indicadores; o que não estiver confirmado permanece `PENDENTE`.
- É preciso definir quem revisa e aprova o documento.

## O que NÃO é trabalho da macaquinha

- Perfis de usuário, jornadas, pesquisas, métricas detalhadas e validações de produto.
- Mexer em overviews, Feature Specs, requisitos, regras, UX, contratos ou arquitetura.
- Inventar roadmap, metas, prazos ou responsáveis.
- Mover o documento para `docs/` ou preencher `aprovado_por` e `aprovado_em`.

## Pendências

- PENDENTE: identificar as evidências de negócio que sustentam o problema, a proposta de valor, os objetivos e os indicadores do SURA.
````

**Tags:** `documentacao`, `produto`, `visao-do-produto`

## 12. Referências

- [Tasks do SURA](../09-tasks/README.md)
- [Guia de execução de tasks](guia-de-execucao-de-tasks.md)
- [Fluxo de alteração do acervo](fluxo-de-alteracao-do-acervo.md)
- [Guia para agentes de IA](guia-para-agentes-de-ia.md)
- [Convenções do vault Obsidian](convencoes-do-vault-obsidian.md)

## 13. Pendências

Não há pendências abertas.
