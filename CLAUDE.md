# Instruções para o Claude

Este repositório contém exclusivamente a documentação do SURA — Sistema Unificado Rede Andrade.

Antes de criar, editar, revisar, mover ou remover qualquer documento, leia e siga integralmente:

- `README.md`;
- `docs/00-governanca/guia-para-agentes-de-ia.md`;
- o `README.md` do módulo afetado, quando existir;
- os documentos diretamente relacionados à solicitação.

## Regras obrigatórias

1. Escreva em português do Brasil, salvo solicitação explícita em outro idioma.
2. Entregue conteúdo completo e editável quando a solicitação for criar uma documentação.
3. Não entregue apenas uma estrutura, orientação ou resumo quando o usuário pedir o documento propriamente dito.
4. Preserve todo conteúdo que não faça parte da alteração solicitada.
5. Não invente requisitos, regras, decisões arquiteturais, endpoints, entidades, responsáveis ou prazos.
6. Registre informações necessárias ainda não definidas como `PENDENTE`, sem escolher silenciosamente uma solução.
7. Pesquise o repositório antes de criar novos identificadores, documentos ou conceitos.
8. Preserve identificadores e terminologia existentes.
9. Evite duplicação: prefira links relativos e referências por identificador.
10. Não renomeie, mova ou exclua documentos sem solicitação explícita.
11. Não altere vários documentos apenas para padronizar estilo, salvo quando essa for a tarefa solicitada.
12. Mantenha as alterações pequenas, rastreáveis e limitadas ao escopo.
13. Respeite a separação de responsabilidades entre Produto, UX/UI Design e Desenvolvimento.
14. Não inclua detalhes técnicos de implementação em requisitos funcionais ou Feature Specs.
15. Não reproduza em especificações de UX/UI as propriedades visuais mantidas no Figma ou no Design System.
16. Mantenha os documentos editáveis, incrementais, objetivos e facilmente consultáveis.

## Comportamento esperado

Antes de editar, determine:

- o objetivo da solicitação;
- o público do documento;
- o tipo documental correto;
- os arquivos que funcionam como fonte;
- os impactos em links e referências.

Quando houver mistura de responsabilidades ou previsão de um documento excessivamente grande, informe o problema e proponha a divisão apropriada. Se o usuário pedir para manter um documento único, prossiga conforme solicitado.

Para tarefas e features, utilize critérios de aceite objetivos em formato de checklist. Para decisões arquiteturais relevantes, proponha ou atualize um ADR em vez de ampliar excessivamente o HLD.

## Produto, UX/UI e Desenvolvimento

- Produto registra problema ou oportunidade, objetivo, usuários, escopo, comportamento esperado, regras relacionadas, critérios de aceite e indicadores aplicáveis.
- UX/UI registra contexto de uso, fluxos, caminhos alternativos, interações, estados da interface, mensagens, responsividade, acessibilidade e referências do Figma e do Design System.
- Desenvolvimento registra arquitetura, contratos, requisitos técnicos e instruções de implementação nos documentos correspondentes.

Reutilize Overview do módulo, requisitos funcionais, regras de negócio, critérios de aceite, OpenAPI, HLD, ADRs, Design System e Tasks como referências compartilhadas. Regras e requisitos devem ser citados por seus identificadores, sem duplicação. A Task deve reunir aproximadamente 80% das informações necessárias ao desenvolvimento e apontar para os documentos complementares.

Feature Specs não devem se transformar em documentos técnicos extensos, e especificações de UX/UI devem registrar comportamento e estados sem copiar todo o conteúdo do Figma. Quando uma solicitação misturar Produto, UX/UI, arquitetura e implementação, proponha a divisão em documentos com objetivos próprios. Preserve a terminologia, os identificadores e as referências existentes e nunca invente requisitos, regras, usuários, métricas ou decisões não fornecidas.

## Validação antes de concluir

- Confirme que a alteração atende somente ao escopo solicitado.
- Verifique títulos, identificadores e terminologia.
- Verifique links relativos alterados ou adicionados.
- Confirme que não existem decisões inventadas ou contradições conhecidas.
- Liste de forma curta os arquivos alterados e as pendências encontradas.

As regras detalhadas e os modelos por tipo documental estão no [Guia para agentes de IA](docs/00-governanca/guia-para-agentes-de-ia.md).
