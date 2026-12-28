---
tipo: task
status: obsoleto
identificador: TASK-ORG-055
modulo:
  - estrutura-organizacional
  - usuarios
area: backend
atualizado_em: 2026-11-12
tags:
  - tipo/task
  - status/obsoleto
  - area/backend
  - modulo/estrutura-organizacional
  - modulo/usuarios
---

# TASK-ORG-055 — Validar CNPJ, CEP e telefone no backend

Substituída pela spec specs/021-validacao-de-cnpj-cep-e-telefone/ (ADR-039).

## Objetivo

Aplicar no Serviço de Estrutura Organizacional e no Serviço de Usuários as regras de formato e validação de CNPJ, CEP e telefone registradas pela TASK-DOC-062.

## Contexto

Categoria: backend. Módulos: Estrutura Organizacional e Usuários. Origem: levantamento de impactos da revisão de telas (Figma REVIEW TELAS, arquivo `3MlgOKlfzupVt9GX9dqxdw`) de 2026-10-28.

- O `org-api` valida o CNPJ só por expressão regular de 14 dígitos (`org-api schemas/property.py:24`), sem dígito verificador.
- `zipCode` da propriedade não tem formato no contrato.
- A validação de telefone está PENDENTE no `users-api` (`self_registration.py:102`) e no contrato de Usuários.
- No `sura-app`, o CPF tem dígito verificador e o CNPJ não.

As regras e os códigos de erro são registrados na TASK-DOC-062.

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviços `services/org-api` e `services/users-api`
- **Branch de trabalho:** `backend/task-org-055-validacoes-de-formato-no-backend`
- **Branch base:** `dev`
- **Responsável:** PENDENTE

## Escopo

Conforme decidido na TASK-DOC-062:

- dígito verificador do CNPJ em `createProperty` e `updateProperty`;
- formato do CEP da propriedade e do endereço do usuário;
- formato do telefone da propriedade e do usuário;
- códigos de erro e `details` registrados no contrato.

## Fora do escopo

- A consulta de CNPJ em provedor externo, na TASK-ORG-054;
- o endereço estruturado da propriedade, na TASK-ORG-051;
- as validações no aplicativo.

## Regras e referências

- [Contrato OpenAPI — Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), schemas `PropertyInput` e `PropertyUpdateInput`;
- [Contrato OpenAPI — Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml), operações `completeMyRegistration` e `updateMyProfile`;
- [Regras de Negócio — Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão), que também contém as `RN-USER`;
- [ADR-011 — Validação HTTP 400 segura e estrita](../../../docs/02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md).

## Requisitos técnicos

- Erro de validação com HTTP 400, `VALIDATION_ERROR` e `details.field` (ADR-011), salvo código próprio definido na TASK-DOC-062;
- testes unitários dos validadores e testes de contrato das operações afetadas.

## Dependências

- **Bloqueante:** TASK-DOC-062, com as regras e os contratos atualizados.
- **Destrava** o critério de telefone de [TASK-USER-029](../../../docs/09-tasks/frontend/task-user-029-atualizar-o-autocadastro-no-primeiro-acesso.md).
- **Relacionada:** TASK-ORG-051 (campos de endereço da propriedade).

## Critérios de aceite

- [ ] CNPJ com dígito verificador inválido em `createProperty` ou `updateProperty` retorna HTTP 400 com o código e o `details` definidos na TASK-DOC-062.
- [ ] CEP fora do formato definido retorna HTTP 400 no `org-api` e no `users-api`.
- [ ] Telefone fora do formato definido retorna HTTP 400 no `org-api` e no `users-api`.
- [ ] Valores válidos nos formatos definidos são aceitos e gravados sem alteração além da normalização registrada.
- [ ] Testes unitários cobrem os validadores de CNPJ, CEP e telefone com casos válidos e inválidos.

## Pendências

> **PENDENTE:** regra do dígito verificador do CNPJ, formatos de CEP e telefone, normalização e códigos de erro, a registrar na TASK-DOC-062.

> **PENDENTE:** tratamento dos registros já gravados que não atendem às novas regras, a decidir na TASK-DOC-062.
