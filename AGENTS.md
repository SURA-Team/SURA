# Instruções dos agentes — SURA

Este repositório contém exclusivamente a documentação do **SURA — Sistema Unificado Rede Andrade**.

Estas instruções se aplicam a todo o repositório. Arquivos `AGENTS.md` ou `AGENTS.override.md` em diretórios internos podem acrescentar regras específicas ao seu escopo, mas não devem contradizer estas regras sem uma decisão explícita do projeto.

## Tarefas extensas e consumo de tokens

Antes de iniciar uma tarefa extensa ou com alto consumo potencial de tokens
(como baixar repositórios, instalar dependências ou processar muitos arquivos),
explique o escopo e ofereça uma alternativa mais curta. Aguarde minha
confirmação explícita antes de começar. Não crie cópias grandes de arquivos
sem essa confirmação.

## Acervo e elaboração

O repositório é dividido em duas áreas, e essa divisão precede todas as demais regras:

| Pasta        | Conteúdo                                       | Uso obrigatório                                                          |
| ------------ | ---------------------------------------------- | ------------------------------------------------------------------------ |
| `docs/`      | Acervo do projeto, sob curadoria               | **Única fonte de contexto.** Respeite o campo `status` de cada documento |
| `rascunhos/` | Documentos em elaboração, sem validação humana, apenas nas branches | **Único destino da criação** de documentos novos                         |

Regras:

1. Use como fonte apenas documentos de `docs/`. Confira o `status` no início do arquivo antes de tratar qualquer conteúdo como definitivo: só `status: aprovado` vale como decisão; `status: em-revisao` deve ser citado com a ressalva de que ainda não foi validado.
2. Nunca use um documento de `rascunhos/` como requisito, regra, contrato, decisão ou justificativa.
3. Crie todo documento novo em `rascunhos/`, na branch de trabalho, espelhando o caminho pretendido dentro de `docs/`.
4. Não mova um documento de `rascunhos/` para `docs/` por conta própria. A promoção depende de solicitação humana explícita e de validação humana já registrada nos campos não vazios `aprovado_por` e `aprovado_em` do rascunho. Quando essas condições forem atendidas, a IA pode promover o arquivo na própria branch, antes da abertura do pull request, inclusive substituindo a versão existente no caminho espelhado de `docs/`, e deve aplicar `status: aprovado`, a tag `status/aprovado` e remover qualquer outra tag `status/*` do documento promovido. Exceção: se o rascunho estiver com `status: obsoleto`, a promoção mantém `status: obsoleto` e a tag `status/obsoleto`, removendo qualquer outra tag `status/*`.
5. Em um documento de `docs/` com `status: aprovado`, a IA pode editar no lugar somente: (a) o bloco de propriedades e as tags, exceto `aprovado_por` e `aprovado_em`, respeitando a regra 8; e (b) a marcação dos itens dos critérios de aceite, sem alterar o texto deles. Qualquer outra alteração no conteúdo do documento não é feita diretamente: proponha-a em `rascunhos/`; depois que a aprovação humana estiver registrada no rascunho, a IA pode promover a nova versão conforme a regra anterior. Isso inclui a conclusão de uma Task: a IA cria em `rascunhos/` uma cópia da Task com os critérios de aceite marcados, `execucao: concluida` e a tag `execucao/concluida`, e a promove, preservando a execução, depois que o responsável pela Task preencher a aprovação.
6. Documentos de `docs/` com `status: em-revisao` ou `rascunho` podem ser editados no lugar, respeitando as demais regras deste arquivo.
7. Preencha o bloco de propriedades de todo documento criado conforme [Convenções do vault Obsidian](docs/00-governanca/convencoes-do-vault-obsidian.md). Não crie rodapés nem links para mapas de área ou de módulo: esses mapas foram descontinuados.
8. Nunca preencha `aprovado_por` ou `aprovado_em`: esses campos são exclusivamente de preenchimento humano. A IA só pode definir `status: aprovado` e sincronizar a tag correspondente durante uma promoção explicitamente solicitada quando ambos os campos de aprovação já estiverem preenchidos no rascunho; se o rascunho estiver com `status: obsoleto`, ela mantém esse status, conforme a regra 4.

## Leitura obrigatória

Antes de criar, editar, revisar, mover ou remover uma documentação:

1. leia o `README.md` da raiz;
2. leia integralmente `docs/00-governanca/guia-para-agentes-de-ia.md`;
3. leia `docs/00-governanca/convencoes-do-vault-obsidian.md`, que define as propriedades e as tags obrigatórias;
4. leia o `README.md` do módulo afetado, que é o seu Overview, e localize pelas propriedades, tags e busca textual os documentos relacionados espalhados pelas demais pastas;
5. localize e leia os requisitos, regras, contratos, ADRs, features ou tasks diretamente relacionados;
6. pesquise identificadores e termos existentes antes de criar novos itens.

O Overview diz o que o módulo é, mas não substitui a busca pelos ADRs, contratos, requisitos não funcionais e documentos de UX relacionados. Use as propriedades `modulo`, `area`, as tags correspondentes e os identificadores citados para localizar essas fontes.

Não inicie uma alteração documental antes dessas verificações. Se algum arquivo obrigatório não existir, prossiga somente com as fontes disponíveis e registre a ausência como pendência quando ela afetar a qualidade ou a segurança da alteração.

## Regras fundamentais

1. Escreva em português do Brasil, salvo solicitação explícita em outro idioma.
2. Quando o usuário solicitar uma documentação, entregue o conteúdo completo e editável — não apenas estrutura, orientação ou resumo.
3. Preserve todo conteúdo que não faça parte da mudança solicitada.
4. Limite as alterações ao objetivo informado pelo usuário.
5. Não invente requisitos, regras de negócio, decisões arquiteturais, endpoints, entidades, responsáveis, prazos ou aprovações.
6. Identifique informações necessárias ainda não definidas como `PENDENTE`.
7. Não escolha silenciosamente uma solução para eliminar uma pendência.
8. Preserve identificadores, terminologia e referências existentes.
9. Não reutilize identificadores removidos ou descontinuados.
10. Evite duplicação; prefira links relativos e referências por identificador. O texto de um link nomeia o documento de destino, não o papel dele na frase — "HLD do módulo de Autenticação e Acessos", nunca "HLD do módulo". Sempre que a informação referenciada tiver identificador, cite-o no texto, com ou sem link. A seção 7 das [Convenções do vault Obsidian](docs/00-governanca/convencoes-do-vault-obsidian.md) traz as formas canônicas.
11. Não substitua um apontamento por indireção. O vínculo entre uma afirmação e a fonte dela permanece onde a afirmação está.
12. Não renomeie, mova ou exclua arquivos sem solicitação explícita ou necessidade diretamente decorrente da tarefa. Nomes de arquivo repetidos entre módulos, como `hld-do-modulo.md`, são esperados: quem os distingue é a pasta e a propriedade `aliases`.
13. Não altere documentos sem relação direta apenas para uniformizar o estilo.
14. Não apresente uma proposta ou ADR com status `Aceito` sem confirmação ou evidência de aprovação.
15. Ao encontrar fontes conflitantes, informe o conflito e os arquivos envolvidos; não escolha uma versão silenciosamente.

## Hierarquia documental

Considere a seguinte relação:

```text
HLD
└── Overview do módulo
    └── Feature Spec
        └── Task
            └── Desenvolvimento
```

Requisitos funcionais, regras de negócio, OpenAPI, ADRs, testes e materiais de design são referências laterais.

Um desenvolvedor deve compreender aproximadamente 80% do que precisa executar apenas pela Task. Os demais documentos devem aprofundar o assunto, sem obrigá-lo a ler toda a documentação do projeto.

## Seleção do documento correto

- Use **HLD** para arquitetura de alto nível.
- Use **ADR** para registrar uma decisão arquitetural relevante, seu contexto e suas consequências.
- Use **Overview do módulo** para objetivo, responsabilidades, entidades, relações e funcionalidades principais.
- Use **Feature Spec** para comportamento de uma funcionalidade específica.
- Use **Task** para uma entrega curta, executável e verificável.
- Use **Requisito Funcional** para registrar uma capacidade objetiva do sistema.
- Use **Regra de Negócio** para uma regra pequena, independente e identificável.
- Use **OpenAPI ou contrato equivalente** como fonte de integração entre clientes e backend.

Não misture esses objetivos em um único documento sem solicitação explícita.

## Tamanho e separação

- Documentos operacionais e de desenvolvimento: preferencialmente entre 1 e 5 páginas.
- Documentos estruturais ou arquiteturais: preferencialmente até 10 páginas.

Quando o conteúdo previsto ultrapassar esses limites, verifique se existem assuntos ou responsabilidades diferentes sendo misturados. Proponha uma divisão antes de continuar. Se o usuário solicitar explicitamente um documento único, respeite a decisão.

## Tasks, features e critérios de aceite

Tasks e Feature Specs devem possuir critérios de aceite em checklist. Cada critério deve ser:

- objetivo;
- verificável;
- diretamente relacionado ao escopo;
- independente de interpretação subjetiva;
- compatível com as regras e contratos vigentes.

Evite critérios como “funcionar corretamente”, “estar bem documentado” ou “possuir boa performance” sem definir uma condição verificável.

## Alterações incrementais

Quando a solicitação for localizada:

1. altere somente a seção ou informação solicitada;
2. preserve o restante do documento;
3. atualize apenas referências diretamente afetadas;
4. não reescreva o arquivo inteiro por preferência de estilo;
5. informe impactos encontrados em outros documentos;
6. não amplie automaticamente o escopo quando a atualização adicional depender de decisão humana.

## Consulta de tarefas

1. Para consultar as tarefas de uma pessoa, use o Suricato (conector do gestor de tarefas do time, ferramentas como `buscar_tarefas` e `ver_tarefa`), e não o ClickUp.
2. Para listar as tarefas da pessoa conectada, use `buscar_tarefas` com `minhas: true`. Por padrão, a busca traz só as tarefas abertas, sem subtarefas e no máximo 50; ajuste `somente_abertas`, `incluir_subtarefas` e `limite` quando a pergunta pedir mais.
3. Exceção: durante a criação de uma tarefa no ClickUp, as consultas previstas no [Guia de tarefas no ClickUp](docs/00-governanca/guia-de-tarefas-no-clickup.md) — a carga atual de cada pessoa ([seção 4.3](docs/00-governanca/guia-de-tarefas-no-clickup.md#43-critérios-de-desempate)) e a busca pelo identificador da Task ([seções 9](docs/00-governanca/guia-de-tarefas-no-clickup.md#9-fluxo-do-agente) e [10](docs/00-governanca/guia-de-tarefas-no-clickup.md#10-verificação-antes-de-criar)) — continuam sendo feitas no ClickUp.

## Tarefas no ClickUp

Ao criar tarefas no ClickUp a partir das Tasks do repositório, siga o [Guia de tarefas no ClickUp](docs/00-governanca/guia-de-tarefas-no-clickup.md). Em resumo:

1. Crie tarefas somente a partir de Tasks de `docs/09-tasks/` com `status: aprovado` e sem `execucao: concluida`.
2. A Task do repositório é a fonte; a tarefa do ClickUp apenas a reescreve em linguagem simples, sem acrescentar, omitir ou alterar requisitos, critérios de aceite, dependências e pendências.
3. Escolha o responsável e os revisores conforme o guia e justifique a escolha.
4. Nunca crie a branch: não use a criação automática do ClickUp, a integração com o GitHub, o `git` nem a API do GitHub. A tarefa informa o repositório, a branch base e o nome da branch, e a pessoa responsável cria a própria branch.
5. Mostre a prévia da tarefa, pergunte em qual lista do ClickUp ela deve ser criada e só a crie após a confirmação de quem pediu.

## Branches e pull requests

Todo documento chega à `main` por pull request, conforme o [Fluxo de alteração do acervo](docs/00-governanca/fluxo-de-alteracao-do-acervo.md), e toda Task é executada conforme o [Guia de execução de tasks](docs/00-governanca/guia-de-execucao-de-tasks.md). Em resumo:

1. A `main` só recebe documentos aprovados em `docs/`, além das edições no lugar de documentos `em-revisao`, que continuam `em-revisao`, e das edições no lugar permitidas pela regra 5 de [Acervo e elaboração](#acervo-e-elaboração). Na `main`, `rascunhos/` guarda somente o próprio README.
2. Quem aprova um documento é o autor dele e, em uma Task, o responsável por ela. Os revisores aprovam o pull request, e o revisor de merge resolve os conflitos com a `main`, quando houver, e faz o merge depois que todos aprovarem.
3. A promoção acontece na branch, antes do pull request, para que o diff mostre a alteração no arquivo de `docs/`.
4. O responsável pela Task marca os critérios de aceite, registra a conclusão e envia a Task concluída no mesmo pull request da entrega.
5. Quando a entrega for em repositório externo, a Task concluída vai para o `docs-sura` em um pull request irmão, com o mesmo nome de branch, que só recebe merge depois do merge do código.
6. A IA não faz merge.

## Validação antes de concluir

- Confirme que o conteúdo atende ao objetivo e ao público do documento.
- Verifique títulos, identificadores e terminologia.
- Verifique links relativos adicionados ou afetados.
- Confirme que não foram introduzidas decisões sem fonte.
- Verifique contradições com documentos relacionados.
- Confirme que pendências estão visíveis.
- Informe resumidamente os arquivos criados ou alterados e as pendências encontradas.

As instruções detalhadas, o contexto conhecido do SURA e os modelos por tipo documental estão em `docs/00-governanca/guia-para-agentes-de-ia.md`.
