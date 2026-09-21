# TASK-DOC-004 — Preparar a documentação técnica dos módulos

## Objetivo

Complementar a documentação dos módulos priorizados com a visão técnica necessária, preservando Produto como fonte do comportamento funcional e UX/UI como fonte da experiência.

## Contexto

O HLD geral prevê seis módulos, mas as respectivas pastas e documentações ainda não existem no repositório. A documentação modular deve ser criada de forma incremental, seguindo a prioridade confirmada por Produto.

## Dependências

- conclusão de [TASK-DOC-001](task-doc-001-inventariar-e-priorizar-documentacao-tecnica.md);
- [HLD geral](../../02-arquitetura/hld/hld-geral-sura.md) revisado conforme [TASK-DOC-003](task-doc-003-revisar-hld-e-registrar-adrs.md);
- entregáveis de Produto para o módulo priorizado, incluindo requisitos, regras e Feature Specs aplicáveis;
- entregáveis de UX/UI aplicáveis, produzidos pelas [tasks de UX/UI](../../05-experiencia-do-usuario/tasks/).

## Escopo

- trabalhar um módulo por vez, na ordem confirmada por Produto;
- criar ou complementar o `README.md` de cada módulo com objetivo, limites, entidades, relações, funcionalidades, integrações, documentos e pendências confirmados;
- criar HLD do módulo somente quando sua arquitetura interna exigir detalhamento além do HLD geral;
- registrar dependências, propriedade de dados, integrações e requisitos técnicos confirmados;
- conectar Overview, Feature Specs, requisitos, regras, UX/UI, contratos, ADRs e tasks por links e identificadores;
- registrar lacunas como `PENDENTE`, sem completar decisões ausentes.

## Fora do escopo

- escrever ou alterar escopo, requisitos funcionais, regras de negócio ou critérios de aceite em nome de Produto;
- especificar fluxos, estados de interface ou propriedades visuais em nome de UX/UI;
- criar HLD modular quando o HLD geral e as referências existentes já forem suficientes;
- produzir contratos ou tasks de implementação, tratados em tasks próprias.

## Critérios de aceite

- [ ] Cada módulo trabalhado possui Overview consultável no caminho previsto pelo `README.md` do repositório.
- [ ] Conteúdo funcional e de UX/UI é referenciado nas fontes responsáveis, sem duplicação integral.
- [ ] Limites, integrações e propriedade dos dados confirmados estão coerentes com o HLD e os ADRs vigentes.
- [ ] HLDs modulares existem somente onde há necessidade técnica identificada.
- [ ] Identificadores e terminologia existentes foram preservados.
- [ ] Lacunas e conflitos estão marcados como `PENDENTE` e apontam as fontes envolvidas.

## Pendências

> **PENDENTE:** confirmar a ordem dos módulos e as Feature Specs que serão documentadas primeiro.

> **PENDENTE:** registrar os links das tasks e entregáveis de Produto usados como dependência.
