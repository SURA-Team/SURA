---
tipo: task
status: obsoleto
identificador: TASK-DOC-062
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

# TASK-DOC-062 — Registrar as regras de formato e validação de CNPJ, CEP e telefone

Substituída pela spec specs/021-validacao-de-cnpj-cep-e-telefone/ (ADR-039).

## Objetivo

Registrar nas regras de negócio e nos contratos as regras de formato e validação de CNPJ, CEP e telefone, com os códigos de erro, para que backend e aplicativo validem da mesma forma.

## Contexto

Categoria: documentação. Módulos: Estrutura Organizacional e Usuários. Origem: levantamento de impactos da revisão de telas de 2026-10-28.

Situação no código (`SURA` e `sura-app`, `origin/dev`):

- o backend valida o CNPJ só por expressão regular de 14 dígitos (org-api, `schemas/property.py:24`), e o aplicativo só conta os dígitos;
- no aplicativo, o CPF tem verificação do dígito verificador e o CNPJ não;
- o CEP da propriedade não tem formato no contrato;
- a validação de telefone está `PENDENTE` no users-api (`self_registration.py:102`) e no [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml) (linha 3032).

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-062-validacao-de-cnpj-cep-e-telefone`
- **Branch base:** `main`
- **Responsável:** PENDENTE

## Escopo

- Confirmar com o PO as regras listadas na seção Pendências e registrá-las, com quem decidiu e a data;
- registrar as regras nas [Regras de Negócio — Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão), que também contêm as `RN-USER`, com identificadores novos a partir do próximo número livre;
- registrar nos schemas dos contratos de [Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) e de [Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml) o padrão de cada campo e o código de erro de cada validação, conforme o [ADR-011 — Validação HTTP 400 segura e estrita](../../../docs/02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md);
- propor as novas versões dos contratos em `rascunhos/`, no caminho espelhado; editar as regras de negócio no lugar.

## Fora do escopo

- A forma de entrada do endereço (campo único ou estruturado), na TASK-DOC-058;
- a implementação, na TASK-ORG-055.

## Regras e referências

- [ADR-011 — Validação HTTP 400 segura e estrita](../../../docs/02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md);
- [Regras de Negócio — Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão);
- [FEAT-USER-013 — Autocadastro no primeiro acesso](../../../docs/03-modulos/usuarios/features/feat-user-013-autocadastro-no-primeiro-acesso.md).

## Dependências

- Confirmação do PO sobre as regras propostas;
- destrava a TASK-ORG-055 (validações de formato no backend);
- afeta a Task visual [TASK-USER-029](../../../docs/09-tasks/frontend/task-user-029-atualizar-o-autocadastro-no-primeiro-acesso.md), que depende da regra do telefone;
- a TASK-DOC-052 incorpora as regras criadas aqui.

## Critérios de aceite

- [ ] A regra do CNPJ, inclusive a exigência ou não do dígito verificador, está registrada como regra de negócio com identificador novo.
- [ ] Os formatos de CEP e de telefone estão registrados como regras de negócio com identificador novo.
- [ ] Os schemas dos contratos trazem o padrão de CNPJ, CEP e telefone e o código de erro de cada validação, sem `PENDENTE` na linha 3032 do contrato de Usuários.
- [ ] Cada regra traz quem decidiu e a data; o que não foi confirmado continua como `PENDENTE`.

## Pendências

> **PENDENTE:** confirmar se o CNPJ exige verificação do dígito verificador (PO). Proposta a confirmar: exigir.

> **PENDENTE:** confirmar o formato do CEP (PO). Proposta a confirmar: 8 dígitos.

> **PENDENTE:** confirmar o formato do telefone (PO). Proposta a confirmar: DDD seguido de 8 ou 9 dígitos.

> **PENDENTE:** códigos de erro de cada validação (Tech Lead). Registro nos contratos.
