---
tipo: task
status: aprovado
identificador: TASK-DOC-015
execucao: concluida
area: documentacao
atualizado_em: 2026-12-04
aprovado_por: Eduardo Kipper
aprovado_em: 2026-09-23
tags:
  - tipo/task
  - area/documentacao
  - status/aprovado
  - execucao/concluida
---

# TASK-DOC-015 — Decidir e formalizar os ADRs propostos

## Objetivo

Conduzir a revisão e a decisão humana dos 20 Registros de Decisão Arquitetural (ADRs) do SURA, criar novos ADRs quando uma pendência representar uma decisão arquitetural autônoma, registrar os responsáveis e as evidências de cada deliberação e atualizar os documentos para que nenhuma decisão relevante permaneça indefinidamente como `proposto` ou oculta em uma pendência.

## Contexto

Categoria: documentação. Área de origem: arquitetura.

O acervo contém os ADRs `ADR-001` a `ADR-020`, todos com `status: em-revisao` e `decisao: proposto`. Portanto, as alternativas registradas ainda não constituem decisões arquiteturais firmes. O [mapa da área de Arquitetura](../../../docs/00-governanca/areas/area-arquitetura.md) registra explicitamente essa pendência.

Os ADRs `ADR-005` a `ADR-009` também mantêm a pendência explícita de definir os responsáveis pela decisão. Nos demais ADRs há papéis ou grupos decisores registrados, mas a autoridade e a participação efetiva na deliberação ainda precisam ser confirmadas.

Durante a revisão, uma pendência pode revelar uma decisão arquitetural diferente e com ciclo de vida próprio. Nesses casos, mantê-la apenas como item pendente do ADR original pode misturar assuntos, impedir uma decisão clara e dificultar sua rastreabilidade. A pendência deve ser separada em um novo ADR proposto quando não puder ser decidida de forma coesa no ADR existente.

Como todo o acervo consultado está `em-revisao`, seu conteúdo deve ser validado pelas pessoas responsáveis antes de qualquer decisão ser formalizada.

### Inventário inicial

| ADR | Situação dos decisores no documento |
| --- | --- |
| [ADR-001 — Persistência por microsserviço](../../../docs/02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md) | Papéis ou grupo indicados |
| [ADR-002 — Execução dos microsserviços em contêineres gerenciados](../../../docs/02-arquitetura/adrs/ADR-002-execucao-dos-microsservicos-em-conteineres-gerenciados.md) | Papéis ou grupo indicados |
| [ADR-003 — Armazenamento de arquivos em buckets privados](../../../docs/02-arquitetura/adrs/ADR-003-armazenamento-de-arquivos-em-buckets-privados.md) | Papéis ou grupo indicados |
| [ADR-004 — Isolamento dos ambientes na nuvem](../../../docs/02-arquitetura/adrs/ADR-004-isolamento-dos-ambientes-na-nuvem.md) | Papéis ou grupo indicados |
| [ADR-005 — Ciclo de vida dos tokens e sessões](../../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) | Lacuna inicial resolvida — Eduardo Kipper |
| [ADR-006 — Proteção e armazenamento de senhas](../../../docs/02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md) | Lacuna inicial resolvida — Eduardo Kipper |
| [ADR-007 — Modelo de autorização](../../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) | Lacuna inicial resolvida — Eduardo Kipper |
| [ADR-008 — Retenção e integridade da auditoria](../../../docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md) | Lacuna inicial resolvida — Eduardo Kipper |
| [ADR-009 — Redis para limite de requisições e cache](../../../docs/02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md) | Lacuna inicial resolvida — Eduardo Kipper |
| [ADR-010 — camelCase nos contratos públicos](../../../docs/02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md) | Papéis ou grupo indicados |
| [ADR-011 — Validação HTTP 400 segura e estrita](../../../docs/02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md) | Papéis ou grupo indicados |
| [ADR-012 — Versionamento público em /api/v1](../../../docs/02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md) | Papéis ou grupo indicados |
| [ADR-013 — Identidade e papéis na autenticação](../../../docs/02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md) | Papéis ou grupo indicados |
| [ADR-014 — Recuperação de senha com código de seis dígitos](../../../docs/02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md) | Papéis ou grupo indicados |
| [ADR-015 — Fotos pelo Serviço de Arquivos](../../../docs/02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md) | Papéis ou grupo indicados |
| [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../../docs/02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md) | Papéis ou grupo indicados |
| [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../../docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md) | Papéis ou grupo indicados |
| [ADR-018 — Exportação CSV direta e localizada](../../../docs/02-arquitetura/adrs/ADR-018-exportacao-csv-direta-localizada.md) | Papéis ou grupo indicados |
| [ADR-019 — Respostas e erros de autorização](../../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) | Papéis ou grupo indicados |
| [ADR-020 — Catálogo de cargos em rota própria](../../../docs/02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md) | Papéis ou grupo indicados |

## Repositório e branch

- **Repositório:** [`SURA-Team/docs-sura`](https://github.com/SURA-Team/docs-sura)
- **Branch de trabalho:** `docs/decisoes-arquiteturais`
- **Branch base:** `main`

## O que deve ser feito (escopo)

- Confirmar, para cada ADR de `ADR-001` a `ADR-020`, quem possui autoridade para deliberar e quem é responsável por conduzir e registrar a decisão.
- Preencher a lacuna de decisores dos ADRs `ADR-005`, `ADR-006`, `ADR-007`, `ADR-008` e `ADR-009` sem presumir nomes ou responsabilidades.
- Revisar o contexto, a proposta, as alternativas, as consequências, as pendências e as dependências de cada ADR com as pessoas decisoras confirmadas.
- Classificar cada pendência encontrada como parte da decisão do ADR existente, decisão arquitetural autônoma ou assunto não arquitetural a ser encaminhado para o documento ou a Task adequada.
- Resolver no ADR existente as pendências que fizerem parte da mesma decisão e criar um novo ADR quando a pendência exigir uma escolha arquitetural autônoma, justificativa própria, alternativas próprias ou ciclo de vida independente.
- Criar os novos ADRs em `rascunhos/02-arquitetura/adrs/`, com o próximo identificador sequencial disponível, `status: rascunho` e `decisao: proposto`, sem presumir o resultado da deliberação humana.
- Relacionar bidirecionalmente o novo ADR e o ADR de origem, identificando qual pendência foi extraída e o efeito dessa separação sobre a decisão original.
- Resolver conflitos e pendências que impeçam a decisão ou registrar explicitamente o encaminhamento para o documento ou a entrega adequada.
- Registrar em cada ADR a decisão humana tomada, sua evidência, a data e os responsáveis, respeitando os valores e campos definidos pelas convenções do repositório.
- Atualizar, no mesmo ADR, a propriedade `decisao`, a tag `decisao/*` e a situação textual da decisão para que permaneçam consistentes.
- Identificar documentos e entregas diretamente impactados por cada decisão e registrar os ajustes necessários sem executar mudanças de implementação nesta Task.
- Atualizar o mapa da área de Arquitetura ao término da rodada de decisões, removendo a afirmação de que todas as decisões estão propostas, incluindo os novos ADRs promovidos ao acervo e preservando a situação real de cada ADR.

## O que não deve ser feito (fora do escopo)

- Escolher ou aprovar decisões arquiteturais sem participação e evidência de decisão humana.
- Implementar no código, na infraestrutura ou nos contratos as decisões formalizadas.
- Alterar requisitos, regras de negócio ou comportamento funcional que dependam de validação própria.
- Marcar documentos como `status: aprovado` ou preencher `aprovado_por` e `aprovado_em` sem a validação humana exigida pelo fluxo do repositório.
- Criar um novo ADR sem uma decisão arquitetural autônoma claramente identificada ou apenas para evitar a revisão do ADR existente.
- Tratar a criação de um ADR como resolução da pendência: o novo ADR permanece proposto até que a decisão humana seja registrada.

## Regras e referências

- [Área — Arquitetura](../../../docs/00-governanca/areas/area-arquitetura.md), com `status: em-revisao`, que relaciona os 20 ADRs e registra que nenhuma decisão foi aceita formalmente.
- [Guia para agentes de IA](../../../docs/00-governanca/guia-para-agentes-de-ia.md), com `status: em-revisao`, especialmente as regras para ADRs, pendências, rastreabilidade e aprovação humana.
- [Convenções do vault Obsidian](../../../docs/00-governanca/convencoes-do-vault-obsidian.md), com `status: em-revisao`, que diferencia `status` documental de `decisao` arquitetural e define propriedades e tags válidas.
- [Tasks](../../../docs/09-tasks/README.md), com `status: em-revisao`, para estrutura, identificação e rastreabilidade desta Task.
- [Diretório de ADRs](../../../docs/02-arquitetura/adrs/), contendo `ADR-001` a `ADR-020`, todos com `status: em-revisao` e `decisao: proposto`.
- Não existe Feature Spec de origem para esta Task; sua origem é a pendência registrada no mapa da área de Arquitetura.
- Documentos em `rascunhos/` não podem ser usados como fonte de requisitos, regras, contratos ou decisões durante a execução.
- Uma proposta só pode ser alterada para `aceito`, `substituido` ou `descontinuado` quando houver evidência de deliberação humana compatível com o resultado registrado.
- Propriedade `decisao`, tag `decisao/*` e situação textual do ADR devem expressar o mesmo resultado.
- Uma pendência que altere materialmente a escolha, suas consequências ou sua viabilidade deve ser resolvida antes da decisão; quando constituir decisão arquitetural independente, deve originar um novo ADR proposto e rastreável; quando não for arquitetural, deve ser encaminhada ao documento ou à Task adequados sem ser ocultada.
- Antes de criar um novo ADR, pesquisar os identificadores existentes e removidos para usar o próximo número sequencial válido sem reutilização.

## Dependências

- Disponibilidade das pessoas com autoridade para decidir sobre arquitetura, infraestrutura, segurança, backend, frontend e produto, conforme os papéis indicados em cada ADR.
- Definição humana da autoridade responsável pela decisão dos ADRs, ainda não estabelecida de forma geral nas fontes consultadas.
- Acesso às evidências necessárias para confirmar ou rejeitar cada proposta, inclusive contratos, HLDs, requisitos e regras referenciados pelos ADRs.

## Entregáveis

- Os 20 ADRs revisados com responsáveis pela deliberação explicitados.
- Inventário das pendências classificadas, com o encaminhamento de cada uma para o ADR existente, um novo ADR ou outro documento ou Task.
- Novos ADRs propostos criados para as decisões arquiteturais autônomas identificadas, com contexto, decisão a tomar, alternativas, consequências, referências e rastreabilidade até a pendência de origem.
- O resultado de cada decisão registrada nos ADRs existentes de forma consistente no conteúdo, nas propriedades e nas tags do ADR correspondente.
- Evidência rastreável da deliberação humana em cada ADR decidido, por exemplo referência a reunião, comentário de revisão, registro de aprovação ou outra fonte aceita pelo projeto.
- Pendências impeditivas resolvidas ou encaminhadas de forma explícita e rastreável.
- Mapa da área de Arquitetura atualizado para refletir a situação final dos ADRs existentes e dos novos ADRs promovidos ao acervo.
- Relação dos impactos documentais e das Tasks de implementação que precisem ser criadas após as decisões.

## Critérios de aceite

- [x] Cada ADR de `ADR-001` a `ADR-020` identifica os papéis ou as pessoas responsáveis pela decisão e pela condução do registro.
- [x] Os ADRs `ADR-005`, `ADR-006`, `ADR-007`, `ADR-008` e `ADR-009` não contêm mais a pendência de definir os responsáveis pela decisão.
- [x] Cada pendência revisada está classificada e possui encaminhamento explícito para o ADR existente, um novo ADR ou o documento ou a Task adequada.
- [x] Cada pendência que representa uma decisão arquitetural autônoma originou um novo ADR proposto, salvo quando a pessoa decisora registrou evidência de que o assunto deve permanecer no ADR existente.
- [x] Cada novo ADR usa um identificador sequencial válido, foi criado inicialmente em `rascunhos/02-arquitetura/adrs/`, possui `status: rascunho` e `decisao: proposto` e referencia o ADR ou a pendência que lhe deu origem.
- [x] A criação de um novo ADR não é registrada como resolução da decisão nele contida; sua conclusão depende de deliberação humana rastreável.
- [x] Cada ADR decidido contém evidência rastreável da deliberação humana e a data em que ela ocorreu.
- [x] Nenhum dos 20 ADRs existentes permanece com `decisao: proposto`; cada resultado está registrado como `aceito`, `substituido` ou `descontinuado`, conforme a deliberação humana.
- [x] Em cada ADR decidido, a propriedade `decisao`, a tag `decisao/*` e a situação descrita no corpo do documento são consistentes entre si.
- [x] Nenhuma pendência capaz de alterar materialmente a decisão permanece sem resolução ou encaminhamento explícito e rastreável.
- [x] Os conflitos entre ADRs ou entre ADRs e documentos relacionados estão resolvidos ou registrados com os arquivos envolvidos e o encaminhamento definido.
- [x] O mapa da área de Arquitetura apresenta a situação final de cada ADR no acervo e não afirma que todos permanecem propostos.
- [x] Os impactos de implementação e de documentação decorrentes das decisões estão relacionados a Tasks existentes ou marcados para criação de Tasks específicas, sem implementação indevida nesta Task.
- [x] Nenhum campo de aprovação documental foi preenchido e nenhum documento foi marcado como `status: aprovado` sem validação humana registrada.

## Autoridade e evidência de deliberação

Eduardo Kipper é a autoridade responsável por deliberar sobre os ADRs e por coordenar e registrar esta rodada de decisões. A atribuição é confirmada pelo campo **Decisores** dos 24 ADRs aceitos.

A evidência aceita pelo projeto é o registro no próprio ADR, composto por:

- propriedade `decisao: aceito` e tag `decisao/aceito`;
- tabela do ADR com `Status: Aceito`, data da decisão e Eduardo Kipper no campo **Decisores**;
- propriedades `aprovado_por: Eduardo Kipper` e `aprovado_em: 2026-09-23`, que registram a validação humana do documento.

Esses elementos devem permanecer consistentes entre si. Não é exigida ata externa quando o próprio ADR contém o registro completo acima.

## Pendências

Nenhuma.

---

**Área:** [Documentação](../../../docs/00-governanca/areas/area-documentacao.md)
