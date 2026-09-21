# Instruções dos agentes — SURA

Este repositório contém exclusivamente a documentação do **SURA — Sistema Unificado Rede Andrade**.

Estas instruções se aplicam a todo o repositório. Arquivos `AGENTS.md` ou `AGENTS.override.md` em diretórios internos podem acrescentar regras específicas ao seu escopo, mas não devem contradizer estas regras sem uma decisão explícita do projeto.

## Leitura obrigatória

Antes de criar, editar, revisar, mover ou remover uma documentação:

1. leia o `README.md` da raiz;
2. leia integralmente `docs/00-governanca/guia-para-agentes-de-ia.md`;
3. leia o `README.md` do módulo afetado, quando existir;
4. localize e leia os requisitos, regras, contratos, ADRs, features ou tasks diretamente relacionados;
5. pesquise identificadores e termos existentes antes de criar novos itens.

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
10. Evite duplicação; prefira links relativos e referências por identificador.
11. Não renomeie, mova ou exclua arquivos sem solicitação explícita ou necessidade diretamente decorrente da tarefa.
12. Não altere documentos sem relação direta apenas para uniformizar o estilo.
13. Não apresente uma proposta ou ADR com status `Aceito` sem confirmação ou evidência de aprovação.
14. Ao encontrar fontes conflitantes, informe o conflito e os arquivos envolvidos; não escolha uma versão silenciosamente.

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
