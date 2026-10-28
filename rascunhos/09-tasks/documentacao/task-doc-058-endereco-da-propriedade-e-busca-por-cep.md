---
tipo: task
status: rascunho
identificador: TASK-DOC-058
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

# TASK-DOC-058 — Definir o endereço da propriedade e a busca por CEP

## Objetivo

Levar à UX e ao PO a decisão sobre o formato do endereço da propriedade — campo único ou estruturado — e sobre o serviço e a permissão da busca por CEP, e registrá-la na especificação, nas regras e no contrato de Estrutura Organizacional.

## Contexto

Categoria: documentação. Módulo: Estrutura Organizacional. Origem: levantamento de impactos da revisão de telas de 2026-10-28.

- Os frames PROP 02.2 e PROP 04.2 da REVIEW TELAS voltam a "Endereço completo" em campo único, sem os estados do CEP, contra a decisão de 2026-10-23 registrada na seção 5.2.1 da [Especificação de UX/UI — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md) e contra a [TASK-ORG-025](../../../docs/09-tasks/frontend/task-org-025-preencher-endereco-da-propriedade-pelo-cep.md), já concluída.
- O backend guarda só `address_line`, e o aplicativo compõe e decompõe o texto (`sura-app`, `property-form-model.js:187-221`).
- O CEP da propriedade usa `/users/address-lookup`, que exige permissão do Serviço de Usuários.
- `zipCode` aceita qualquer texto de 1 a 16 caracteres no contrato.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-058-endereco-da-propriedade`
- **Branch base:** `main`
- **Responsável:** PENDENTE

## Escopo

- Levar à UX e ao PO as perguntas da seção Pendências e registrar as respostas, com quem decidiu e a data;
- registrar a decisão na seção 5.2.1 da Especificação de UX/UI de Estrutura Organizacional e na `RN-ORG-198`;
- se o endereço for estruturado, registrar no schema `Property` do [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) os campos, a obrigatoriedade e o formato;
- registrar no contrato o serviço e a permissão da busca de CEP usada no cadastro de propriedade;
- propor as novas versões dos documentos `aprovado` em `rascunhos/`, no caminho espelhado; editar as regras de negócio no lugar.

## Fora do escopo

- Escolher o formato do endereço sem decisão;
- o formato e a validação do CEP como regra, na TASK-DOC-062;
- a implementação, na TASK-ORG-051.

## Regras e referências

- `RN-ORG-198`, nas [Regras de Negócio — Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão);
- [ADR-027 — Consulta de endereço por CEP com ViaCEP](../../../docs/02-arquitetura/adrs/ADR-027-consulta-de-endereco-por-cep-com-viacep.md);
- [Especificação de UX/UI — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), seção 5.2.1;
- [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml), operação de consulta de endereço.

## Dependências

- Decisão da UX e do PO;
- destrava a TASK-ORG-051 (endereço estruturado e busca de CEP no backend);
- afeta as Tasks visuais [TASK-ORG-030](../../../docs/09-tasks/frontend/task-org-030-atualizar-o-cadastro-de-propriedade.md) e [TASK-ORG-032](../../../docs/09-tasks/frontend/task-org-032-atualizar-a-edicao-de-propriedade.md), cuja revisão fica na TASK-DOC-079.

## Critérios de aceite

- [ ] A decisão entre campo único e endereço estruturado está registrada na seção 5.2.1 da especificação e na `RN-ORG-198`, com quem decidiu e a data.
- [ ] Se o endereço for estruturado, o schema `Property` lista os campos, a obrigatoriedade e o formato de cada um.
- [ ] O contrato indica o serviço e a permissão exigida pela busca de CEP no cadastro de propriedade.
- [ ] O conflito entre os frames PROP 02.2 e 04.2 e a TASK-ORG-025 está registrado como resolvido, ou como `PENDENTE` com destino.

## Pendências

> **PENDENTE:** campo único "Endereço completo" ou endereço estruturado com preenchimento pelo CEP (UX/PO). Registro na seção 5.2.1 da especificação e na `RN-ORG-198`.

> **PENDENTE:** serviço e permissão da busca de CEP para propriedade, hoje dependente de permissão do Serviço de Usuários (PO e Tech Lead). Registro no Contrato OpenAPI de Estrutura Organizacional.
