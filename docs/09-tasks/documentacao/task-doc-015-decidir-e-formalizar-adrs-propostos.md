---
tipo: task
status: aprovado
identificador: TASK-DOC-015
area: documentacao
atualizado_em: 2026-09-23
aprovado_por: Eduardo Kipper
aprovado_em: 23/09/2026
tags:
  - tipo/task
  - area/documentacao
  - status/pendente
---

# TASK-DOC-015 — Decidir e formalizar os ADRs propostos

## Objetivo

Conduzir a revisão e a decisão humana dos 20 Registros de Decisão Arquitetural (ADRs) do SURA, registrar os responsáveis e as evidências de cada deliberação e atualizar os documentos para que nenhuma decisão permaneça indefinidamente como `proposto`.

## Contexto

Categoria: documentação. Área de origem: arquitetura.

O acervo contém os ADRs `ADR-001` a `ADR-020`, todos com `status: em-revisao` e `decisao: proposto`. Portanto, as alternativas registradas ainda não constituem decisões arquiteturais firmes. O [mapa da área de Arquitetura](../../../docs/00-governanca/areas/area-arquitetura.md) registra explicitamente essa pendência.

Os ADRs `ADR-005` a `ADR-009` também mantêm a pendência explícita de definir os responsáveis pela decisão. Nos demais ADRs há papéis ou grupos decisores registrados, mas a autoridade e a participação efetiva na deliberação ainda precisam ser confirmadas.

Como todo o acervo consultado está `em-revisao`, seu conteúdo deve ser validado pelas pessoas responsáveis antes de qualquer decisão ser formalizada.

### Inventário inicial

| ADR | Situação dos decisores no documento |
| --- | --- |
| [ADR-001 — Persistência por microsserviço](../../../docs/02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md) | Papéis ou grupo indicados |
| [ADR-002 — Execução dos microsserviços no ECS com Fargate](../../../docs/02-arquitetura/adrs/ADR-002-execucao-dos-microsservicos-no-ecs-com-fargate.md) | Papéis ou grupo indicados |
| [ADR-003 — Armazenamento de arquivos no Amazon S3](../../../docs/02-arquitetura/adrs/ADR-003-armazenamento-de-arquivos-no-amazon-s3.md) | Papéis ou grupo indicados |
| [ADR-004 — Isolamento dos ambientes AWS](../../../docs/02-arquitetura/adrs/ADR-004-isolamento-dos-ambientes-aws.md) | Papéis ou grupo indicados |
| [ADR-005 — Ciclo de vida dos tokens e sessões](../../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) | **PENDENTE:** responsáveis não definidos |
| [ADR-006 — Proteção e armazenamento de senhas](../../../docs/02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md) | **PENDENTE:** responsáveis não definidos |
| [ADR-007 — Modelo de autorização](../../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) | **PENDENTE:** responsáveis não definidos |
| [ADR-008 — Retenção e integridade da auditoria](../../../docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md) | **PENDENTE:** responsáveis não definidos |
| [ADR-009 — Redis para limite de requisições e cache](../../../docs/02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md) | **PENDENTE:** responsáveis não definidos |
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
- Resolver conflitos e pendências que impeçam a decisão ou registrar explicitamente o encaminhamento para o documento ou a entrega adequada.
- Registrar em cada ADR a decisão humana tomada, sua evidência, a data e os responsáveis, respeitando os valores e campos definidos pelas convenções do repositório.
- Atualizar, no mesmo ADR, a propriedade `decisao`, a tag `decisao/*` e a situação textual da decisão para que permaneçam consistentes.
- Identificar documentos e entregas diretamente impactados por cada decisão e registrar os ajustes necessários sem executar mudanças de implementação nesta Task.
- Atualizar o mapa da área de Arquitetura ao término da rodada de decisões, removendo a afirmação de que todas as decisões estão propostas e preservando a situação real de cada ADR.

## O que não deve ser feito (fora do escopo)

- Escolher ou aprovar decisões arquiteturais sem participação e evidência de decisão humana.
- Implementar no código, na infraestrutura ou nos contratos as decisões formalizadas.
- Alterar requisitos, regras de negócio ou comportamento funcional que dependam de validação própria.
- Marcar documentos como `status: aprovado` ou preencher `aprovado_por` e `aprovado_em` sem a validação humana exigida pelo fluxo do repositório.
- Criar novos ADRs para assuntos não identificados durante a revisão dos 20 documentos existentes.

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
- Uma pendência que altere materialmente a escolha, suas consequências ou sua viabilidade deve ser resolvida antes da decisão; quando constituir assunto independente, deve ser encaminhada para documento ou Task próprios sem ser ocultada.

## Dependências

- Disponibilidade das pessoas com autoridade para decidir sobre arquitetura, infraestrutura, segurança, backend, frontend e produto, conforme os papéis indicados em cada ADR.
- Definição humana da autoridade responsável pela decisão dos ADRs, ainda não estabelecida de forma geral nas fontes consultadas.
- Acesso às evidências necessárias para confirmar ou rejeitar cada proposta, inclusive contratos, HLDs, requisitos e regras referenciados pelos ADRs.

## Entregáveis

- Os 20 ADRs revisados com responsáveis pela deliberação explicitados.
- O resultado de cada decisão registrado de forma consistente no conteúdo, nas propriedades e nas tags do ADR correspondente.
- Evidência rastreável da deliberação humana em cada ADR, por exemplo referência a reunião, comentário de revisão, registro de aprovação ou outra fonte aceita pelo projeto.
- Pendências impeditivas resolvidas ou encaminhadas de forma explícita e rastreável.
- Mapa da área de Arquitetura atualizado para refletir a situação final dos ADRs.
- Relação dos impactos documentais e das Tasks de implementação que precisem ser criadas após as decisões.

## Critérios de aceite

- [ ] Cada ADR de `ADR-001` a `ADR-020` identifica os papéis ou as pessoas responsáveis pela decisão e pela condução do registro.
- [ ] Os ADRs `ADR-005`, `ADR-006`, `ADR-007`, `ADR-008` e `ADR-009` não contêm mais a pendência de definir os responsáveis pela decisão.
- [ ] Cada ADR contém evidência rastreável da deliberação humana e a data em que ela ocorreu.
- [ ] Nenhum dos 20 ADRs permanece com `decisao: proposto`; cada resultado está registrado como `aceito`, `substituido` ou `descontinuado`, conforme a deliberação humana.
- [ ] Em cada ADR, a propriedade `decisao`, a tag `decisao/*` e a situação descrita no corpo do documento são consistentes entre si.
- [ ] Nenhuma pendência capaz de alterar materialmente a decisão permanece sem resolução ou encaminhamento explícito e rastreável.
- [ ] Os conflitos entre ADRs ou entre ADRs e documentos relacionados estão resolvidos ou registrados com os arquivos envolvidos e o encaminhamento definido.
- [ ] O mapa da área de Arquitetura apresenta a situação final de cada ADR e não afirma que todos permanecem propostos.
- [ ] Os impactos de implementação e de documentação decorrentes das decisões estão relacionados a Tasks existentes ou marcados para criação de Tasks específicas, sem implementação indevida nesta Task.
- [ ] Nenhum campo de aprovação documental foi preenchido e nenhum documento foi marcado como `status: aprovado` sem validação humana registrada.

## Pendências

> **PENDENTE:** definir quem possui autoridade para deliberar sobre os ADRs e quem será responsável por coordenar esta rodada de decisões. Sem essa definição, a revisão documental pode ser preparada, mas as decisões não podem ser formalizadas.

> **PENDENTE:** definir qual tipo de evidência de deliberação o projeto aceitará e onde ela será registrada ou referenciada em cada ADR.

---

**Área:** [Documentação](../../../docs/00-governanca/areas/area-documentacao.md)
