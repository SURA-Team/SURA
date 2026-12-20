---
tipo: task
status: obsoleto
identificador: TASK-ORG-051
modulo: estrutura-organizacional
area: backend
atualizado_em: 2026-11-23
tags:
  - tipo/task
  - status/obsoleto
  - area/backend
  - modulo/estrutura-organizacional
---

# TASK-ORG-051 — Implementar a busca de CEP da propriedade

Substituída pela spec specs/005-propriedades/ (ADR-039).

## Objetivo

Implementar no Serviço de Estrutura Organizacional a consulta de endereço pelo CEP da propriedade, `lookupPropertyAddressByPostalCode`, conforme a [DOC-058](https://suricatotask.lovable.app/decisoes) do Suricato e a TASK-DOC-058.

## Contexto

Categoria: backend. Módulo: Estrutura Organizacional. Origem: levantamento de impactos da revisão de telas (Figma REVIEW TELAS, arquivo `3MlgOKlfzupVt9GX9dqxdw`) de 2026-10-28.

- Os frames PROP 02.2 e 04.2 voltam a mostrar "Endereço completo" em campo único, sem os estados do CEP, contra a decisão de 23/10 registrada na seção 5.2.1 da Especificação de UX/UI de Estrutura Organizacional.
- O contrato tem `zipCode`, `stateCode`, `city` e `addressLine` (schemas `Property`, `PropertyInput` e `PropertyUpdateInput`), e a tabela `properties` guarda o logradouro só em `address_line`. No `sura-app`, o formulário compõe e decompõe o texto (`property-form-model.js:187-221`).
- O aplicativo busca o CEP da propriedade em `lookupAddressByPostalCode` (`GET /users/address-lookup`), do contrato de Usuários, que exige apenas autenticação.

A DOC-058 decidiu o endereço dividido em partes na tela (q1) e a consulta de CEP no Serviço de Estrutura Organizacional (q2). O endereço continua guardado em `address_line`, sem migração (TASK-DOC-058).

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/org-api`
- **Branch de trabalho:** `feat/TASK-ORG-051-busca-de-cep-da-propriedade`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

Conforme a decisão [DOC-058](https://suricatotask.lovable.app/decisoes) do Suricato e a TASK-DOC-058:

- implementar `lookupPropertyAddressByPostalCode` (`GET /properties/address-lookup`) no `org-api`, que consulta o ViaCEP conforme o ADR-027, com `structures.properties.create` ou `structures.properties.update` (DOC-058, q2);
- o endereço continua guardado em `address_line`, composto pelo aplicativo a partir dos campos separados da tela, sem mudança de schema nem migração, por decisão do executor da TASK-DOC-058 de 2026-11-17.

## Fora do escopo

- A validação de formato do CEP, na TASK-ORG-055;
- as telas de cadastro e edição, nas TASK-ORG-030 e TASK-ORG-032;
- a busca de CEP do perfil do usuário (`lookupAddressByPostalCode`), que continua como está.

## Regras e referências

- [Contrato OpenAPI — Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), operação `lookupPropertyAddressByPostalCode` e schema `PropertyAddressLookup`;
- [Contrato OpenAPI — Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml), operação `lookupAddressByPostalCode`;
- `RN-ORG-198`, nas [Regras de Negócio — Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão);
- [Especificação de UX/UI — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), seção 5.2.1;
- [ADR-027 — Consulta de endereço por CEP com ViaCEP](../../../docs/02-arquitetura/adrs/ADR-027-consulta-de-endereco-por-cep-com-viacep.md);
- [ADR-011 — Validação HTTP 400 segura e estrita](../../../docs/02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md).

## Requisitos técnicos

- Respostas no envelope do contrato;
- campo desconhecido recusado com HTTP 400 e `VALIDATION_ERROR` (ADR-011);
- a operação aceita `structures.properties.create` ou `structures.properties.update`: o resolvedor de permissões precisa aceitar a combinação "uma ou outra", a primeira dos contratos (ADR-027, revisão de 2026-11-17);
- a rota fixa `/properties/address-lookup` é registrada antes de `/properties/{id}`, para não ser tratada como identificador;
- timeout, retentativa e circuit breaker da seção 5.4 do HLD geral, sem cache nem limite próprio (ADR-027);
- o `org-api` passa a precisar de saída para a internet em homologação e produção, como o `users-api` (ADR-027 e TASK-INFRA-008);
- testes de contrato de `lookupPropertyAddressByPostalCode`, com dublê do transporte HTTP do ViaCEP (ADR-027).

## Dependências

- **Bloqueante:** TASK-DOC-058, com o contrato atualizado.
- **Relacionada:** TASK-ORG-055 (formato do CEP).
- **Destrava** a verificação contra a API real de:
  - [TASK-ORG-030](../../../docs/09-tasks/frontend/task-org-030-atualizar-o-cadastro-de-propriedade.md);
  - [TASK-ORG-032](../../../docs/09-tasks/frontend/task-org-032-atualizar-a-edicao-de-propriedade.md).

## Critérios de aceite

- [ ] Dado um CEP existente, quando quem tem `structures.properties.create` ou `structures.properties.update` consulta `GET /properties/address-lookup`, então a resposta é HTTP 200 com `postalCode`, `street`, `district`, `city` e `stateCode`; sem nenhuma das duas permissões, a resposta é HTTP 403.
- [ ] CEP em formato inválido responde HTTP 400 com `VALIDATION_ERROR`, sem consulta ao ViaCEP; CEP não encontrado ou ViaCEP sem resposta, com o circuito aberto ou recusando a consulta responde HTTP 404 com `ADDRESS_NOT_FOUND`.
- [ ] Os testes de contrato cobrem a consulta, sem sair para a internet.

## Pendências

A decisão [DOC-058](https://suricatotask.lovable.app/decisoes) do Suricato definiu o endereço dividido em partes na tela (q1) e a consulta de CEP no Serviço de Estrutura Organizacional (q2). Como o endereço continua em `address_line`, esta Task não muda o schema nem migra dados, apesar do título.

> **PENDENTE:** o código `ADDRESS_NOT_FOUND` precisa entrar no catálogo do ADR-019 para Estrutura Organizacional, como está no contrato.
