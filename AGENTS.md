# Instruções dos agentes — SURA

Este repositório contém exclusivamente a documentação do **SURA — Sistema Unificado Rede Andrade**.

Estas instruções se aplicam a todo o repositório. Arquivos `AGENTS.md` ou `AGENTS.override.md` em diretórios internos podem acrescentar regras específicas ao seu escopo, mas não devem contradizer estas regras sem uma decisão explícita do projeto.

## Acervo e elaboração

O repositório é dividido em duas áreas, e essa divisão precede todas as demais regras:

| Pasta        | Conteúdo                                       | Uso obrigatório                                                          |
| ------------ | ---------------------------------------------- | ------------------------------------------------------------------------ |
| `docs/`      | Acervo do projeto, sob curadoria               | **Única fonte de contexto.** Respeite o campo `status` de cada documento |
| `rascunhos/` | Documentos em elaboração, sem validação humana | **Único destino da criação** de documentos novos                         |

Regras:

1. Use como fonte apenas documentos de `docs/`. Confira o `status` no início do arquivo antes de tratar qualquer conteúdo como definitivo: só `status: aprovado` vale como decisão; `status: em-revisao` deve ser citado com a ressalva de que ainda não foi validado.
2. Nunca use um documento de `rascunhos/` como requisito, regra, contrato, decisão ou justificativa.
3. Crie todo documento novo em `rascunhos/`, espelhando o caminho pretendido dentro de `docs/`.
4. Não mova um documento de `rascunhos/` para `docs/` por conta própria. A promoção depende de solicitação humana explícita e de validação humana já registrada nos campos não vazios `aprovado_por` e `aprovado_em` do rascunho. Quando essas condições forem atendidas, a IA pode promover o arquivo, inclusive substituindo a versão existente no caminho espelhado de `docs/`, e deve aplicar `status: aprovado`, a tag `status/aprovado` e remover qualquer outra tag `status/*` do documento promovido. Exceção: se o rascunho estiver com `status: obsoleto`, a promoção mantém `status: obsoleto` e a tag `status/obsoleto`, removendo qualquer outra tag `status/*`.
5. Não altere diretamente um documento de `docs/` com `status: aprovado`. Proponha a alteração em `rascunhos/`; depois que a aprovação humana estiver registrada no rascunho, a IA pode promover a nova versão conforme a regra anterior.
6. Documentos de `docs/` com `status: em-revisao` ou `rascunho` podem ser editados no lugar, respeitando as demais regras deste arquivo.
7. Preencha o bloco de propriedades de todo documento criado e encerre-o com o rodapé que aponta para o mapa da sua área e, quando o documento tratar de um módulo específico, para o mapa do módulo, conforme [Convenções do vault Obsidian](docs/00-governanca/convencoes-do-vault-obsidian.md).
8. Nunca preencha `aprovado_por` ou `aprovado_em`: esses campos são exclusivamente de preenchimento humano. A IA só pode definir `status: aprovado` e sincronizar a tag correspondente durante uma promoção explicitamente solicitada quando ambos os campos de aprovação já estiverem preenchidos no rascunho; se o rascunho estiver com `status: obsoleto`, ela mantém esse status, conforme a regra 4.

## Leitura obrigatória

Antes de criar, editar, revisar, mover ou remover uma documentação:

1. leia o `README.md` da raiz;
2. leia integralmente `docs/00-governanca/guia-para-agentes-de-ia.md`;
3. leia `docs/00-governanca/convencoes-do-vault-obsidian.md`, que define as propriedades e as tags obrigatórias;
4. leia o `README.md` do módulo afetado, que é o seu Overview, e o mapa do módulo em `docs/00-governanca/areas/modulo-<modulo>.md`, que lista os documentos do módulo espalhados pelas demais pastas;
5. localize e leia os requisitos, regras, contratos, ADRs, features ou tasks diretamente relacionados;
6. pesquise identificadores e termos existentes antes de criar novos itens.

O Overview e o mapa do módulo não se substituem: o Overview diz o que o módulo é; o mapa diz onde está cada documento dele. Ler apenas o Overview deixa de fora os ADRs, os contratos, os requisitos não funcionais e os documentos de UX do módulo.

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
11. Não substitua um apontamento por indireção. Uma enumeração do que existe pode ser consolidada no mapa do módulo, mas o vínculo entre uma afirmação e a fonte dela permanece onde a afirmação está.
12. Não renomeie, mova ou exclua arquivos sem solicitação explícita ou necessidade diretamente decorrente da tarefa. Nomes de arquivo repetidos entre módulos, como `hld-do-modulo.md`, são esperados: quem os distingue é a pasta, a propriedade `aliases` e o mapa do módulo.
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

## Validação antes de concluir

- Confirme que o conteúdo atende ao objetivo e ao público do documento.
- Verifique títulos, identificadores e terminologia.
- Verifique links relativos adicionados ou afetados.
- Confirme que não foram introduzidas decisões sem fonte.
- Verifique contradições com documentos relacionados.
- Confirme que pendências estão visíveis.
- Informe resumidamente os arquivos criados ou alterados e as pendências encontradas.

As instruções detalhadas, o contexto conhecido do SURA e os modelos por tipo documental estão em `docs/00-governanca/guia-para-agentes-de-ia.md`.
