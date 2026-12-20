---
tipo: task
status: obsoleto
identificador: TASK-DOC-065
modulo:
  - estrutura-organizacional
  - usuarios
area: documentacao
atualizado_em: 2026-11-12
tags:
  - tipo/task
  - status/obsoleto
  - area/documentacao
  - modulo/estrutura-organizacional
  - modulo/usuarios
---

# TASK-DOC-065 — Definir os dados agregados e os contadores exibidos

Substituída pela spec specs/011-contadores-das-telas/ (ADR-039).

## Objetivo

Levar ao PO a decisão sobre quais dados agregados e contadores das telas revisadas entram no MVP e registrar, para os aprovados, o serviço de origem, a operação e o campo nos contratos.

## Contexto

Categoria: documentação. Módulos: Estrutura Organizacional e Usuários. Origem: levantamento de impactos da revisão de telas de 2026-10-28.

As telas da REVIEW TELAS exibem dados sem fonte nos contratos:

- avatares de colaboradores no card da propriedade;
- indicadores de Cargos (ativos, total, inativos e colaboradores), "N vinculados" por cargo e "Propriedades" do cargo;
- "Gestão por unidade", "Responsáveis por hotel" (gerente e equipe) e colaboradores por cargo do setor;
- quantidade de propriedades por tipo (VINC 03.1 e VINC 14).

Tasks visuais afetadas:

- [TASK-ORG-041](../../../docs/09-tasks/frontend/task-org-041-atualizar-a-lista-de-cargos.md): tem critério de aceite dos indicadores, mas a pendência dela admite que não há operação;
- [TASK-ORG-043](../../../docs/09-tasks/frontend/task-org-043-atualizar-o-detalhe-e-a-inativacao-do-cargo.md): colaboradores e "Propriedades" do cargo;
- [TASK-ORG-046](../../../docs/09-tasks/frontend/task-org-046-atualizar-os-setores-do-tipo-de-propriedade-em-vinculos.md): quantidade de propriedades por tipo;
- [TASK-ORG-038](../../../docs/09-tasks/frontend/task-org-038-atualizar-o-detalhe-e-a-inativacao-do-setor.md): "Responsáveis por hotel".

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-065-dados-agregados-e-contadores`
- **Branch base:** `main`
- **Responsável:** PENDENTE

## Escopo

- Levar ao PO, dado a dado, a pergunta "entra ou não no MVP" e registrar a resposta, com quem decidiu e a data;
- para os dados aprovados, registrar o comportamento nas Feature Specs [FEAT-ORG-001](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md), [FEAT-ORG-003](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-003-cadastro-e-manutencao-de-setores.md), [FEAT-ORG-005](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-005-catalogo-de-cargos.md) e [FEAT-ORG-008](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md);
- para os dados aprovados, registrar o serviço de origem, a operação e o campo nos contratos de [Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) e de [Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml), com o valor `null` quando o Serviço de Usuários não responder, no modelo de `Sector.collaboratorsCount`;
- para os dados não aprovados, registrar na especificação que não serão exibidos;
- propor as novas versões dos documentos `aprovado` em `rascunhos/`, no caminho espelhado.

## Fora do escopo

- Escolher quais dados entram no MVP sem decisão;
- a implementação, na TASK-ORG-059;
- a revisão das Tasks visuais afetadas, na TASK-DOC-079.

## Regras e referências

- [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../../docs/02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md);
- [ADR-001 — Persistência por microsserviço](../../../docs/02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md);
- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), `Sector.collaboratorsCount` e `Property.jobTitlesCount`.

## Dependências

- Decisão do PO;
- destrava a TASK-ORG-059 (dados agregados no backend);
- afeta as Tasks visuais TASK-ORG-038, TASK-ORG-041, TASK-ORG-043 e TASK-ORG-046.

## Critérios de aceite

- [ ] Cada dado listado no Contexto está marcado como dentro ou fora do MVP, com quem decidiu e a data.
- [ ] Cada dado dentro do MVP tem serviço de origem, operação e campo descritos no contrato, sem exigir uma chamada por item da lista.
- [ ] Cada dado dentro do MVP que depende do Serviço de Usuários tem no contrato o comportamento de indisponibilidade (`null`).
- [ ] Cada dado fora do MVP está registrado na especificação como não exibido.

## Pendências

> **PENDENTE:** entrada no MVP de cada dado agregado listado no Contexto (PO). Registro nas Feature Specs citadas.

> **PENDENTE:** para os aprovados, serviço de origem e operação (Tech Lead). Registro nos contratos.
