# TASK-DOC-009 — Validar consistência e rastreabilidade documental

## Objetivo

Verificar se a documentação atualizada pode ser localizada, relacionada e utilizada sem links inválidos, identificadores conflitantes ou decisões contraditórias.

## Contexto

Esta task encerra cada ciclo de atualização documental. Ela não substitui a revisão especializada de Produto, UX/UI, Arquitetura, Desenvolvimento, Qualidade ou Operação.

## Dependências

- conclusão das tasks deste backlog aplicáveis ao ciclo ou à release avaliada;
- disponibilidade das entregas relacionadas de Produto e UX/UI;
- definição do conjunto de módulos e features que fará parte da revisão.

## Escopo

- verificar títulos, caminhos, identificadores, links relativos e referências cruzadas;
- verificar a cadeia entre visão de Produto, módulo, Feature Spec, UX/UI, contratos, arquitetura, tasks, testes e operação, conforme aplicável;
- identificar conteúdo duplicado, conflito entre fontes e informação no tipo documental incorreto;
- confirmar que propostas, pendências e decisões aprovadas estão claramente diferenciadas;
- registrar lacunas e encaminhá-las à área e ao documento responsáveis;
- atualizar somente links e referências cuja correção seja inequívoca.

## Fora do escopo

- aprovar conteúdo em nome das áreas responsáveis;
- resolver conflitos escolhendo uma fonte sem validação;
- alterar requisitos, regras, arquitetura ou experiência para eliminar uma inconsistência;
- ampliar a revisão para documentos fora do ciclo definido sem necessidade identificada.

## Critérios de aceite

- [ ] O conjunto de documentos revisado está explicitamente delimitado.
- [ ] Links relativos e referências internas do conjunto revisado são válidos.
- [ ] Identificadores são únicos e seguem as convenções vigentes.
- [ ] Cada feature revisada aponta para as fontes complementares aplicáveis.
- [ ] Duplicidades, conflitos e conteúdos fora do tipo documental correto foram registrados.
- [ ] Pendências indicam a área e a decisão necessárias, sem solução inventada.
- [ ] As áreas responsáveis revisaram o conteúdo correspondente à sua responsabilidade.

## Pendências

> **PENDENTE:** confirmar o primeiro ciclo, os módulos e as features que participarão da validação.

> **PENDENTE:** definir quais verificações de links, identificadores e contratos serão automatizadas. Os contratos OpenAPI já possuem validação por `npx @redocly/cli lint`, configurada em [`redocly.yaml`](../../../redocly.yaml).

> **PENDENTE:** decidir a convenção de identificadores de regra de negócio. As [regras de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md) usam `RB-GCA-<NN>`, com 41 identificadores convertidos da fonte original, enquanto o [guia para agentes de IA](../guia-para-agentes-de-ia.md) e as [regras de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md) usam `RN-<MODULO>-<NN>`. Converter quebraria a rastreabilidade com o PDF e o Google Docs de origem.

> **PENDENTE:** decidir a taxonomia de módulos. Os documentos de Estrutura Organizacional tratam "Gestão de Cadastros, Acessos e Arquivos" como um módulo único, enquanto o [README](../../../README.md) e o [HLD geral](../../02-arquitetura/hld/hld-geral-sura.md) tratam Estrutura Organizacional, Usuários, Arquivos e Autenticação e Acessos como módulos separados.

> **PENDENTE:** validar a convivência entre a [matriz de permissões](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md) e os ADRs `ADR-007`, `ADR-013`, `ADR-016` e `ADR-020`, cujas divergências estão registradas nos itens não decididos de cada ADR.
