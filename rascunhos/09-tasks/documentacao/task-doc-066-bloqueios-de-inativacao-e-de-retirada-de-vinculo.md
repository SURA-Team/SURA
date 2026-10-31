---
tipo: task
status: rascunho
identificador: TASK-DOC-066
modulo: estrutura-organizacional
area: documentacao
atualizado_em: 2026-10-31
aprovado_por: Guilherme Fischer
aprovado_em: 2026-10-31
tags:
  - tipo/task
  - status/rascunho
  - area/documentacao
  - modulo/estrutura-organizacional
---

# TASK-DOC-066 — Definir os bloqueios de inativação e de retirada de vínculo

## Objetivo

Levar ao PO a decisão sobre a lista fechada de impedimentos à inativação de propriedade, setor e cargo e à retirada de vínculos, e registrá-la nas regras, nas Feature Specs, nas mensagens e no contrato, com os códigos de erro e os detalhes das respostas.

## Contexto

Categoria: documentação. Módulo: Estrutura Organizacional. Origem: levantamento de impactos da revisão de telas de 2026-10-28.

| Caso | Frame da REVIEW TELAS | Acervo e código (`SURA`, `origin/dev`) |
|---|---|---|
| Propriedade | PROP 03.2 mostra um só número | A FEAT-ORG-001 pede usuários e convites separados; o backend não bloqueia por convites (`RN-ORG-16`; org-api, `property_service.py:222`) |
| Setor | SET 03.2 trata cargos ativos como impedimento | A `RN-ORG-94` está descontinuada; o backend conta usuários e convites como zero (`property_type_sector_link_inspector.py:3-6`) |
| Cargo | CARG 03.2 não cita convites nem subordinados | O backend nunca bloqueia (`job_title_usage_inspector.py:31-36`), e `JOB_TITLE_HAS_ACTIVE_SUBORDINATES` não existe |
| Retirada de vínculo | VINC 12.1 e VINC 12.2 | O backend não recusa a retirada com ocupantes (`sector_job_title_service.py:105`) |

O destino de "Ver vínculos" e "Ver colaboradores" não está definido. A [TASK-ORG-043](../../../docs/09-tasks/frontend/task-org-043-atualizar-o-detalhe-e-a-inativacao-do-cargo.md) exige que "Ver vínculos" leve "aos vínculos do cargo", tela que não existe.

Hoje é possível inativar cargo e setor com pessoas vinculadas.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-066-bloqueios-de-inativacao`
- **Branch base:** `main`
- **Responsável:** Guilherme Fischer

## Escopo

- Levar ao PO as perguntas da seção Pendências e registrar as respostas, com quem decidiu e a data;
- registrar os impedimentos no [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) e nas Feature Specs. Nas [Regras de Negócio — Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão), só entram a ressalva da `RN-ORG-137` e a regra nova da retirada de cargo do setor, sem reutilizar identificadores descontinuados. As `RN-ORG-56` a `RN-ORG-58`, `RN-ORG-61` a `RN-ORG-64`, `RN-ORG-84`, `RN-ORG-85`, `RN-ORG-100` e `RN-ORG-101` não são alteradas, e a conciliação delas fica para a [TASK-DOC-052 — Finalizar as Regras de negócio da Estrutura Organizacional](../../../docs/09-tasks/documentacao/task-doc-052-finalizar-as-regras-de-negocio-da-estrutura-organizacional.md);
- registrar o comportamento nas Feature Specs [FEAT-ORG-001](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md), [FEAT-ORG-003](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-003-cadastro-e-manutencao-de-setores.md), [FEAT-ORG-005](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-005-catalogo-de-cargos.md) e [FEAT-ORG-008](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md);
- registrar os textos nas [Conteúdo e Mensagens — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-estrutura-organizacional.md) e nas [Conteúdo e Mensagens — Vínculos](../../../docs/05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-vinculos.md);
- registrar no [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) os códigos de erro e os campos de `details` das respostas 409 de cada caso;
- registrar o destino de "Ver vínculos" e "Ver colaboradores";
- propor as novas versões dos documentos `aprovado` em `rascunhos/`, no caminho espelhado; editar as regras de negócio no lugar.

## Fora do escopo

- Escolher os impedimentos sem decisão;
- a implementação, na TASK-ORG-060;
- a revisão das Tasks visuais afetadas, na TASK-DOC-079.

## Regras e referências

- `RN-ORG-16` e `RN-ORG-94` (descontinuada), nas [Regras de Negócio — Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão);
- [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../../docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md);
- [ADR-019 — Respostas e erros de autorização](../../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md);
- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), operações de inativação e de retirada de vínculo.

## Dependências

- Decisão do PO;
- destrava a TASK-ORG-060 (bloqueios completos no backend);
- afeta as Tasks visuais [TASK-ORG-031](../../../docs/09-tasks/frontend/task-org-031-atualizar-o-detalhe-e-a-inativacao-da-propriedade.md), [TASK-ORG-038](../../../docs/09-tasks/frontend/task-org-038-atualizar-o-detalhe-e-a-inativacao-do-setor.md), [TASK-ORG-043](../../../docs/09-tasks/frontend/task-org-043-atualizar-o-detalhe-e-a-inativacao-do-cargo.md), [TASK-ORG-046](../../../docs/09-tasks/frontend/task-org-046-atualizar-os-setores-do-tipo-de-propriedade-em-vinculos.md) e [TASK-ORG-047](../../../docs/09-tasks/frontend/task-org-047-atualizar-os-cargos-do-setor-em-vinculos.md), cujos critérios de bloqueio só são verificáveis no mock enquanto a TASK-ORG-060 não for feita;
- a TASK-DOC-052 incorpora as regras criadas aqui.

## Critérios de aceite

- [ ] Existe uma lista fechada de impedimentos para a inativação de propriedade, de setor e de cargo e para a retirada de setor do tipo e de cargo do setor, com quem decidiu e a data.
- [ ] Cada impedimento tem código de erro e campos de `details` definidos na resposta 409 do contrato.
- [ ] As mensagens de bloqueio de cada caso estão registradas nas Mensagens de Estrutura Organizacional ou de Vínculos.
- [ ] O destino das ações "Ver vínculos" e "Ver colaboradores" está registrado na especificação ou na Feature Spec correspondente.
- [ ] Nenhuma regra nova reutiliza identificador descontinuado.

## Pendências

> **PENDENTE:** impedimentos à inativação de propriedade, setor e cargo, inclusive convites pendentes, cargos ativos e cargos subordinados (PO). Registro nas regras de negócio.

> **PENDENTE:** impedimentos à retirada de setor do tipo e de cargo do setor com ocupantes ou convites (PO). Registro nas regras de negócio e na FEAT-ORG-008.

> **PENDENTE:** destino de "Ver vínculos" e "Ver colaboradores" (UX/PO). Registro na especificação de UX/UI.

Decisão de Guilherme Fischer de 2026-10-31: as regras de negócio citadas no Escopo não são alteradas nesta Task. Motivo: as decisões já tomadas não contradizem o texto delas, e as que dependem de Eduardo Kipper seguem para a TASK-DOC-052. Opção não escolhida: registrar os impedimentos nessas regras.
