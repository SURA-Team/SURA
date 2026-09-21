# TASK-DOC-002 — Completar a governança documental

## Objetivo

Disponibilizar as referências transversais necessárias para que as equipes produzam documentos consistentes, rastreáveis e sem duplicação.

## Contexto

O `README.md` prevê glossário e convenções documentais em `docs/00-governanca/`, mas esses documentos ainda não existem. O guia para agentes de IA já estabelece parte das regras e deve permanecer como fonte, sem ter seu conteúdo repetido integralmente.

## Dependências

- conclusão de [TASK-DOC-001](task-doc-001-inventariar-e-priorizar-documentacao-tecnica.md);
- terminologia confirmada nas fontes de Produto, UX/UI e Desenvolvimento;
- [`README.md` do repositório](../../../README.md);
- [Guia para agentes de IA](../guia-para-agentes-de-ia.md).

## Escopo

- criar `docs/00-governanca/glossario.md` com termos e siglas confirmados nas fontes;
- criar `docs/00-governanca/convencoes-documentais.md` com padrões de identificação, nomenclatura, status, links e rastreabilidade;
- distinguir regras vigentes de exemplos e itens ainda pendentes;
- referenciar o guia existente em vez de duplicar instruções;
- atualizar links diretamente afetados nos documentos de governança, se necessário.

## Fora do escopo

- definir termos de negócio sem validação das áreas responsáveis;
- criar requisitos, regras ou decisões arquiteturais;
- padronizar retroativamente documentos não relacionados sem demanda específica.

## Critérios de aceite

- [ ] O glossário registra somente termos e siglas encontrados em fontes identificáveis.
- [ ] Termos ambíguos ou conflitantes estão marcados como `PENDENTE` e indicam as fontes envolvidas.
- [ ] As convenções documentais definem como localizar e relacionar documentos sem repetir as regras completas do guia.
- [ ] Exemplos não são apresentados como decisões do projeto.
- [ ] Todos os links adicionados são relativos e válidos.

## Pendências

> **PENDENTE:** confirmar a área responsável por aprovar terminologia compartilhada entre Produto, UX/UI e Desenvolvimento.
