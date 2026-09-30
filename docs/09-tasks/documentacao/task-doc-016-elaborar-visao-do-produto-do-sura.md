---
tipo: task
status: aprovado
identificador: TASK-DOC-016
area: documentacao
atualizado_em: 2026-09-30
aprovado_por: Bianca Volpato
aprovado_em: 2026-09-30
tags:
  - tipo/task
  - area/documentacao
  - status/aprovado
---

# TASK-DOC-016 — Elaborar a Visão do Produto do SURA

## Objetivo

Produzir a primeira Visão do Produto do SURA, revisada por uma pessoa responsável por Produto, para registrar o problema atendido, o direcionamento e os limites do produto e servir de referência superior para os overviews de módulo e os demais documentos da hierarquia.

## Contexto

Categoria: documentação. Área relacionada: Produto.

No início da Task, o diretório `docs/01-produto/` não possuía documentos: suas categorias continham somente arquivos `.gitkeep`. A ausência incluía a Visão do Produto, que ocupa o topo da hierarquia documental definida pelo repositório. Essa lacuna foi encerrada com a elaboração, revisão e promoção da Visão do Produto.

O acervo atual está com `status: em-revisao`. Ele pode apoiar o levantamento, mas suas informações devem ser apresentadas à pessoa responsável por Produto para confirmação, sem serem tratadas como decisões validadas.

## Repositório e branch

- **Repositório:** [`SURA-Team/docs-sura`](https://github.com/SURA-Team/docs-sura)
- **Branch de trabalho:** `docs/visao-do-produto`
- **Branch base:** `main`

## O que deve ser feito (escopo)

- **Levantar fontes:** consultar `docs/` e registrar o arquivo e o status de cada fonte utilizada.
- **Validar informações:** confirmar com Produto o que está correto e identificar divergências e lacunas.
- **Criar a Visão do Produto:** produzir `rascunhos/01-produto/visao-e-estrategia/visao-do-produto.md` com `status: rascunho`.
- **Cobrir o conteúdo essencial:** problema, contexto, públicos, proposta de valor, objetivos, escopo, capacidades, indicadores, riscos, premissas e pendências.
- **Relacionar os módulos:** incluir links para os overviews existentes, sem duplicar outros documentos.
- **Revisar:** submeter o rascunho a Produto e incorporar os ajustes solicitados.

## O que não deve ser feito (fora do escopo)

- **Documentos complementares:** perfis, jornadas, pesquisas, métricas detalhadas e validações de produto.
- **Outros níveis documentais:** overviews, Feature Specs, requisitos, regras, UX/UI, contratos e arquitetura.
- **Decisões não confirmadas:** prioridades, responsáveis, prazos, roadmap, metas ou métricas.
- **Aprovação e promoção:** mover o documento para `docs/` ou preencher os campos de aprovação.

## Regras e referências

- [README do repositório](../../../README.md), com `status: em-revisao`, para a finalidade e a hierarquia documental declaradas pelo projeto.
- [Guia para agentes de IA](../../../docs/00-governanca/guia-para-agentes-de-ia.md), com `status: em-revisao`, especialmente as regras de fonte, hierarquia e documentos de Produto.
- [Convenções do vault Obsidian](../../../docs/00-governanca/convencoes-do-vault-obsidian.md), com `status: em-revisao`, para propriedades, tags, localização e fluxo de aprovação.
- [Área — Produto](../../../docs/00-governanca/areas/area-produto.md), com `status: em-revisao`, para localizar os documentos funcionais atualmente disponíveis e suas pendências.
- [Tasks](../../../docs/09-tasks/README.md), com `status: em-revisao`, para estrutura, identificação e rastreabilidade desta Task.
- Não existe Feature Spec de origem para esta Task; sua origem é a lacuna documental de `docs/01-produto/`.
- Documentos em `rascunhos/` não podem ser usados como fonte de requisitos, regras, contratos ou decisões durante a elaboração.

## Dependências

- **Responsável por Produto:** fornecer ou confirmar as definições.
- **Evidências de negócio:** sustentar o problema, a proposta de valor, os objetivos e os indicadores.
- **Revisão humana:** definir quem revisará e aprovará o documento.

## Entregáveis

1. **Visão do Produto:** rascunho completo e editável em `rascunhos/01-produto/visao-e-estrategia/visao-do-produto.md`.
2. **Mapa das fontes:** lista com caminho, status e informação extraída de cada fonte consultada.
3. **Registro das definições:** informações confirmadas, conflitos encontrados e itens `PENDENTE` destacados no documento.
4. **Registro da revisão:** evidência da revisão por Produto, sem antecipar a aprovação formal.

## Critérios de aceite

- [x] A Visão do Produto foi criada no local definido, com `status: rascunho` e propriedades obrigatórias.
- [x] O documento apresenta problema, público, proposta de valor, objetivos, escopo, capacidades, indicadores, riscos e pendências.
- [x] As informações do acervo citam suas fontes e respectivos status.
- [x] Informações não confirmadas estão marcadas como `PENDENTE`, sem decisões inventadas.
- [x] Os links foram verificados e a revisão de Produto foi registrada.

### Evidências da verificação

- a Visão foi elaborada no fluxo de `rascunhos/`, revisada por Produto e posteriormente promovida para [Visão do Produto — SURA](../../../docs/01-produto/visao-e-estrategia/visao-do-produto.md), com `status: aprovado`;
- as seções obrigatórias, o mapa das fontes, o registro das definições, os conflitos e as pendências estão presentes na versão promovida;
- as decisões confirmadas e a revisão de Produto estão registradas no documento;
- os links foram verificados; a ausência do mapa `Área — Produto` permanece registrada como lacuna do acervo.

## Pendências

> **RESOLVIDO em 2026-09-30:** as evidências de negócio foram identificadas no briefing, na pesquisa fornecida por Produto e nas confirmações registradas durante a revisão. A metodologia, os participantes, os resultados agregados e as limitações da pesquisa foram documentados, e as evidências utilizadas constam no mapa de fontes da Visão do Produto.

---

**Área:** [Documentação](../../../docs/00-governanca/areas/area-documentacao.md)
