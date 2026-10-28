---
tipo: task
status: rascunho
identificador: TASK-DOC-064
modulo: estrutura-organizacional
area: documentacao
atualizado_em: 2026-10-28
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-28
tags:
  - tipo/task
  - status/rascunho
  - area/documentacao
  - modulo/estrutura-organizacional
---

# TASK-DOC-064 — Definir o histórico e o "Ver alterações" da Estrutura Organizacional

## Objetivo

Levar ao PO a decisão sobre os eventos, os campos e os atores do histórico de propriedade, setor e cargo e sobre o conteúdo de "Ver alterações", e registrá-la na FEAT-ORG-006, na especificação e no contrato de Estrutura Organizacional.

## Contexto

Categoria: documentação. Módulo: Estrutura Organizacional. Origem: levantamento de impactos da revisão de telas de 2026-10-28.

- "Histórico recente" aparece no detalhe da propriedade (PROP 03) e do cargo (CARG 03) da REVIEW TELAS.
- "Ver alterações" aparece nos conflitos de edição PROP 04.6, SET 04.6 e CARG 04.2.
- A [FEAT-ORG-006 — Histórico de propriedades, setores e cargos](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-006-historico-da-estrutura-organizacional.md) deixa pendentes o tipo do histórico, os campos, os atores e os filtros.
- O [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) não tem operações de histórico. O campo `Property.history` existe no contrato, mas o backend não o devolve (`SURA`, org-api, `api/presenters.py`).

O [ADR-029 — Histórico funcional separado da trilha de auditoria](../../../docs/02-arquitetura/adrs/ADR-029-historico-funcional-separado-da-auditoria.md), aceito em 2026-10-07, já resolve o conflito C7: o histórico é um registro próprio de cada serviço, no PostgreSQL, com no mínimo ação, registro afetado, responsável, data e hora, valores anteriores e novos e motivo. A pendência correspondente da FEAT-ORG-006 está, portanto, superada, e a retenção da Estrutura segue a `RN-ORG-157`.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-064-historico-da-estrutura`
- **Branch base:** `main`
- **Responsável:** PENDENTE

## Escopo

- Levar ao PO as perguntas da seção Pendências e registrar as respostas, com quem decidiu e a data;
- propor a nova versão da FEAT-ORG-006 em `rascunhos/`, com a pendência do C7 substituída pela referência ao ADR-029 e com os eventos, os campos exibidos, os atores e os filtros decididos;
- registrar na [Especificação de UX/UI — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md) o conteúdo de "Histórico recente" e de "Ver alterações";
- descrever no contrato as operações de histórico de propriedade, setor e cargo e o uso de `Property.history`;
- propor as novas versões dos documentos `aprovado` em `rascunhos/`, no caminho espelhado.

## Fora do escopo

- Rever a decisão do ADR-029;
- o histórico de Usuários e de Arquivos (FEAT-USER-007 e FEAT-ARQ-006);
- a implementação, na TASK-ORG-058.

## Regras e referências

- [ADR-029 — Histórico funcional separado da trilha de auditoria](../../../docs/02-arquitetura/adrs/ADR-029-historico-funcional-separado-da-auditoria.md);
- [ADR-008 — Retenção e integridade da auditoria](../../../docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md);
- `RN-ORG-147` a `RN-ORG-160`, nas [Regras de Negócio — Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão);
- [Matriz de Permissões — Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/matriz-de-permissoes.md) (status: em revisão), para os atores;
- [Especificação de UX/UI — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), seção 4.3.

## Dependências

- Decisão do PO;
- destrava a TASK-ORG-058 (operações de histórico no backend);
- afeta a Task visual [TASK-ORG-032](../../../docs/09-tasks/frontend/task-org-032-atualizar-a-edicao-de-propriedade.md), em que "Ver alterações" está indefinido.

## Critérios de aceite

- [ ] A nova versão da FEAT-ORG-006 cita o ADR-029 no lugar da pendência do C7.
- [ ] Os eventos registrados, os campos exibidos, os atores que consultam e os filtros do histórico estão definidos, com quem decidiu e a data.
- [ ] O conteúdo de "Histórico recente" e de "Ver alterações" está registrado na especificação.
- [ ] O contrato descreve as operações de histórico de propriedade, setor e cargo, ou registra a decisão de adiá-las.
- [ ] O que não foi decidido continua como `PENDENTE`, com o documento de destino.

## Pendências

> **PENDENTE:** eventos, campos exibidos e filtros do histórico de propriedade, setor e cargo (PO). Registro na FEAT-ORG-006.

> **PENDENTE:** atores que consultam o histórico: a Matriz dá acesso a Recursos Humanos e Administrador, e os Casos de uso citam Direção, Gestor e Suporte (PO). Registro na FEAT-ORG-006 e na Matriz.

> **PENDENTE:** conteúdo de "Ver alterações" no conflito de edição (UX/PO). Registro na especificação, seção 4.3.
