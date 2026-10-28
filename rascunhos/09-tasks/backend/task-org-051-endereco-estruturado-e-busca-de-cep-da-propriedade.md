---
tipo: task
status: rascunho
identificador: TASK-ORG-051
modulo: estrutura-organizacional
area: backend
atualizado_em: 2026-10-28
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-28
tags:
  - tipo/task
  - status/rascunho
  - area/backend
  - modulo/estrutura-organizacional
---

# TASK-ORG-051 — Implementar o endereço estruturado e a busca de CEP da propriedade

## Objetivo

Adequar o cadastro de propriedade no Serviço de Estrutura Organizacional ao formato de endereço e à busca de CEP que a TASK-DOC-058 definir.

## Contexto

Categoria: backend. Módulo: Estrutura Organizacional. Origem: levantamento de impactos da revisão de telas (Figma REVIEW TELAS, arquivo `3MlgOKlfzupVt9GX9dqxdw`) de 2026-10-28.

- Os frames PROP 02.2 e 04.2 voltam a mostrar "Endereço completo" em campo único, sem os estados do CEP, contra a decisão de 23/10 registrada na seção 5.2.1 da Especificação de UX/UI de Estrutura Organizacional.
- O contrato tem `zipCode`, `stateCode`, `city` e `addressLine` (schemas `Property`, `PropertyInput` e `PropertyUpdateInput`), e a tabela `properties` guarda o logradouro só em `address_line`. No `sura-app`, o formulário compõe e decompõe o texto (`property-form-model.js:187-221`).
- O aplicativo busca o CEP da propriedade em `lookupAddressByPostalCode` (`GET /users/address-lookup`), do contrato de Usuários, que exige permissão daquele serviço.

A decisão entre campo único e endereço estruturado, e o serviço e a permissão da busca de CEP para propriedade, são da TASK-DOC-058.

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/org-api`
- **Branch de trabalho:** `backend/task-org-051-endereco-estruturado-e-busca-de-cep-da-propriedade`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

Conforme decidido na TASK-DOC-058:

- campos de endereço da propriedade no modelo, nos schemas de entrada e saída e na migração do banco, com a conversão dos dados existentes em `address_line`;
- busca de CEP para o cadastro de propriedade, no serviço e com a permissão definidos.

## Fora do escopo

- A validação de formato do CEP, na TASK-ORG-055;
- as telas de cadastro e edição, nas TASK-ORG-030 e TASK-ORG-032;
- a busca de CEP do perfil do usuário (`lookupAddressByPostalCode`), que continua como está.

## Regras e referências

- [Contrato OpenAPI — Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), schemas `Property`, `PropertyInput` e `PropertyUpdateInput`;
- [Contrato OpenAPI — Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml), operação `lookupAddressByPostalCode`;
- `RN-ORG-198`, nas [Regras de Negócio — Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão);
- [Especificação de UX/UI — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), seção 5.2.1;
- [ADR-027 — Consulta de endereço por CEP com ViaCEP](../../../docs/02-arquitetura/adrs/ADR-027-consulta-de-endereco-por-cep-com-viacep.md);
- [ADR-011 — Validação HTTP 400 segura e estrita](../../../docs/02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md).

## Requisitos técnicos

- Respostas no envelope do contrato;
- campo desconhecido recusado com HTTP 400 e `VALIDATION_ERROR` (ADR-011);
- `updateProperty` mantém o controle otimista por `If-Match` previsto no contrato (ADR-017);
- alterações de cadastro geram evento de auditoria (ADR-008);
- testes de contrato de `createProperty`, `updateProperty` e `getProperty`.

## Dependências

- **Bloqueante:** TASK-DOC-058, com o contrato atualizado.
- **Relacionada:** TASK-ORG-055 (formato do CEP).
- **Destrava** a verificação contra a API real de:
  - [TASK-ORG-030](../../../docs/09-tasks/frontend/task-org-030-atualizar-o-cadastro-de-propriedade.md);
  - [TASK-ORG-032](../../../docs/09-tasks/frontend/task-org-032-atualizar-a-edicao-de-propriedade.md).

## Critérios de aceite

- [ ] `createProperty`, `updateProperty` e `getProperty` aceitam e devolvem os campos de endereço definidos na TASK-DOC-058, com a obrigatoriedade registrada no contrato.
- [ ] A migração converte os endereços já gravados em `address_line`, e nenhuma propriedade existente fica sem endereço depois dela.
- [ ] A busca de CEP para a propriedade responde no serviço e com a permissão definidos na TASK-DOC-058; sem essa permissão, a resposta é HTTP 403.
- [ ] Os testes de contrato cobrem cadastro, edição e consulta com o novo formato.

## Pendências

> **PENDENTE:** campo único ou endereço estruturado, e serviço e permissão da busca de CEP para propriedade, a decidir na TASK-DOC-058. Se a decisão mantiver o campo único e a busca atual, esta Task deve ser cancelada.

> **PENDENTE:** regra de conversão dos endereços existentes em `address_line` para o novo formato, a registrar na TASK-DOC-058.
