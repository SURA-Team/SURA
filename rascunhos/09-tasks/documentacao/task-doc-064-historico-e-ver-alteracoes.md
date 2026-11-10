---
tipo: task
status: rascunho
identificador: TASK-DOC-064
execucao: concluida
modulo: estrutura-organizacional
area: documentacao
atualizado_em: 2026-11-09
aprovado_por: Henrique Gravi
aprovado_em: 2026-11-10
tags:
  - tipo/task
  - status/rascunho
  - execucao/concluida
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
- **Responsável:** Henrique Gravi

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

- [x] A nova versão da FEAT-ORG-006 cita o ADR-029 no lugar da pendência do C7.
- [x] Os eventos registrados, os campos exibidos, os atores que consultam e os filtros do histórico estão definidos, com quem decidiu e a data.
- [x] O conteúdo de "Histórico recente" e de "Ver alterações" está registrado na especificação.
- [x] O contrato descreve as operações de histórico de propriedade, setor e cargo, ou registra a decisão de adiá-las.
- [x] O que não foi decidido continua como `PENDENTE`, com o documento de destino.

## Decisões registradas

Por Eduardo Kipper em 2026-11-06:

- **Eventos, campos e filtros:** cadastro, edição, inativação, reativação, troca de responsáveis e vínculos. Cada item mostra data e hora, quem fez, ação, campos com o valor anterior e o novo, e motivo. O detalhe mostra as 5 alterações mais recentes. Filtros: período e tipo de ação. Registro na FEAT-ORG-006, na especificação (4.4) e no contrato.
- **Atores:** permissão própria `structures.history.read`, com escopo `property`; no MVP, só o Administrador. Registro na FEAT-ORG-006, na Matriz de permissões e no contrato.
- **"Ver alterações":** mostra os campos que a outra pessoa alterou, com o valor anterior e o novo, quem e quando, e oferece descartar as próprias mudanças ou revisá-las sobre a versão atual, com os campos em conflito destacados. Registro na especificação (4.3).

A pendência do C7 foi substituída pela referência ao [ADR-029 — Histórico funcional separado da trilha de auditoria](../../../docs/02-arquitetura/adrs/ADR-029-historico-funcional-separado-da-auditoria.md) na FEAT-ORG-006.

## Pendências

> **PENDENTE:** como o escopo `property` de `structures.history.read` se aplica ao histórico do setor e ao do cargo. Registro na FEAT-ORG-006 e na Matriz de permissões.

> **PENDENTE:** de onde o aplicativo lê as alterações de "Ver alterações", já que a edição também é feita por Recursos Humanos e o histórico, no MVP, só pelo Administrador. Registro na especificação e no contrato.

> **PENDENTE:** quais vínculos de cada registro entram na ação "Vínculos" (`linksChanged`). Registro na FEAT-ORG-006 e no contrato.

> **PENDENTE:** se o nome de quem fez a alteração é gravado no item ou consultado no Serviço de Usuários. Registro no contrato.

> **PENDENTE:** textos de "Ver alterações" e frames do histórico completo, dos filtros e do "Histórico recente" do setor. Registro no Conteúdo e Mensagens de Estrutura Organizacional e na seção 11 da especificação.
