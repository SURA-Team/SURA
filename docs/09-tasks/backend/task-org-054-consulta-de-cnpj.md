---
tipo: task
status: aprovado
identificador: TASK-ORG-054
modulo: estrutura-organizacional
area: backend
atualizado_em: 2026-11-15
tags:
  - tipo/task
  - status/aprovado
  - area/backend
  - modulo/estrutura-organizacional
---

# TASK-ORG-054 — Implementar a consulta de CNPJ

## Objetivo

Implementar no `org-api` a operação `lookupCompanyByDocument`, que sugere o nome da propriedade a partir do CNPJ consultando a BrasilAPI, conforme o [ADR-033 — Consulta de empresa por CNPJ com a BrasilAPI](../../../docs/02-arquitetura/adrs/ADR-033-consulta-de-empresa-por-cnpj-com-brasilapi.md) e o contrato de Estrutura Organizacional.

## Contexto

Categoria: backend. Módulo: Estrutura Organizacional. Origem: levantamento de impactos da revisão de telas (Figma REVIEW TELAS, arquivo `3MlgOKlfzupVt9GX9dqxdw`) de 2026-10-28.

O frame PROP 02.1 diz "Informe o CNPJ e preenchemos o nome". A TASK-DOC-061 (SURA-Team/docs-sura#244) levou o ponto ao PO, e as decisões do Tech Lead de 2026-11-06 e 2026-11-11, registradas na decisão DOC-061 da aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes), estão no ADR-033 e na operação `lookupCompanyByDocument` do contrato: a função fica, o provedor é a BrasilAPI, a consulta é um auxílio que não bloqueia o cadastro e sugere só o nome, sem endereço.

## Repositório e branch

- **Repositório:** [`SURA-Team/SURA`](https://github.com/SURA-Team/SURA), serviço `services/org-api`
- **Branch de trabalho:** `feat/TASK-ORG-054-consulta-de-cnpj`
- **Branch base:** `dev`
- **Responsável:** definido na tarefa do Suricato

## Escopo

Conforme o ADR-033 e a operação `lookupCompanyByDocument` do contrato:

- rota `GET /properties/company-lookup`, com a permissão `structures.properties.create`;
- cliente da BrasilAPI no `org-api`, que envia só o CNPJ e devolve só o CNPJ e o nome sugerido (nome fantasia ou, sem ele, a razão social);
- timeout, retentativa em leitura e circuit breaker, conforme a seção 5.4 do HLD geral do SURA, sem cache e sem limite próprio de consultas;
- resposta `COMPANY_NOT_FOUND` (HTTP 404) para CNPJ não encontrado, BrasilAPI sem resposta no tempo limite, com o circuito aberto, recusando por excesso de consultas ou sem acesso à internet;
- no ambiente local, chamada à BrasilAPI real; os testes automatizados usam um dublê do transporte HTTP.

## Fora do escopo

- A validação do dígito verificador do CNPJ, na TASK-ORG-055;
- o preenchimento do nome na tela, na TASK-ORG-030;
- o endereço pelo CNPJ, que vem só da consulta por CEP (ADR-033 e ADR-027).

## Regras e referências

- [Contrato OpenAPI — Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), operação `lookupCompanyByDocument`;
- [ADR-033 — Consulta de empresa por CNPJ com a BrasilAPI](../../../docs/02-arquitetura/adrs/ADR-033-consulta-de-empresa-por-cnpj-com-brasilapi.md);
- [FEAT-ORG-001 — Cadastro e manutenção de propriedades](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md);
- [ADR-021 — Mocks de dependências entre serviços](../../../docs/02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md);
- [ADR-022 — Ambiente de desenvolvimento local](../../../docs/02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md).

## Requisitos técnicos

- Respostas no envelope do contrato;
- parâmetro desconhecido ou inválido recusado com HTTP 400 e `VALIDATION_ERROR` (ADR-011);
- somente o CNPJ sai do SURA; a resposta do provedor não é gravada nem escrita em log (ADR-033);
- testes de contrato da operação, com o provedor simulado.

## Dependências

- TASK-DOC-061, concluída: ADR-033 aceito e operação no contrato.
- **Destrava** o ponto PENDENTE de CNPJ da [TASK-ORG-030](../../../docs/09-tasks/frontend/task-org-030-atualizar-o-cadastro-de-propriedade.md).

## Critérios de aceite

- [ ] Dado um CNPJ encontrado, com ou sem máscara, a operação responde 200 com o CNPJ só com os dígitos e o nome fantasia ou, sem ele, a razão social.
- [ ] Dado um CNPJ fora do formato, a operação responde 400 com `VALIDATION_ERROR`, sem consultar a BrasilAPI.
- [ ] CNPJ não encontrado, tempo limite, falha da BrasilAPI e circuito aberto respondem 404 com `COMPANY_NOT_FOUND`.
- [ ] A chamada à BrasilAPI leva só o CNPJ, e a resposta da operação não traz endereço nem outros dados do provedor.
- [ ] Os testes de contrato cobrem CNPJ encontrado, não encontrado, inválido e provedor indisponível.

## Pendências

Nenhuma. A inclusão de `COMPANY_NOT_FOUND` no catálogo do ADR-019 é pendência do contrato e não bloqueia esta Task.
