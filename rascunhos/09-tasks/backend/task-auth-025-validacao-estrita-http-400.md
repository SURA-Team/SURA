---
tipo: task
status: rascunho
identificador: TASK-AUTH-025
modulo: autenticacao-e-acessos
area: backend
execucao: concluida
atualizado_em: 2026-10-18
aprovado_por: Guilherme Fischer
aprovado_em: 2026-10-18
tags:
  - tipo/task
  - status/rascunho
  - area/backend
  - modulo/autenticacao-e-acessos
  - execucao/concluida
---

# TASK-AUTH-025 — Validação estrita com HTTP 400 no envelope

## Objetivo

Converter toda falha de validação em HTTP 400 no envelope padrão, sem devolver o valor recebido, e rejeitar campos desconhecidos no corpo e nos parâmetros de consulta.

## Contexto

Módulo de Autenticação e Acessos, com efeito sobre todo serviço Python do SURA. O [ADR-011](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md) corrige dois defeitos do comportamento padrão do FastAPI: o HTTP 422 fora do envelope, que pode ecoar a entrada recebida — inclusive senha — no campo `input`, e o descarte silencioso de campos desconhecidos.

## Escopo

- Handler global que converte falha de validação em HTTP 400 com `VALIDATION_ERROR`;
- resposta que identifica o campo recusado e a razão, sem devolver o valor;
- rejeição de campos desconhecidos no corpo;
- rejeição de parâmetros de consulta desconhecidos;
- envelope JSON nas respostas de erro, mesmo quando a resposta de sucesso não for JSON.

## Fora do escopo

- Catálogo completo de códigos de erro, que depende do [ADR-019](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md), ainda não aprovado;
- validação no cliente, tratada nas tasks de frontend;
- conversão de nomes, tratada na [TASK-AUTH-023](task-auth-023-migrar-para-camelcase-e-api-v1.md).

## Regras e referências

- [ADR-011 — Validação HTTP 400 segura e estrita](../../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md);
- [ADR-006 — Proteção e armazenamento de senhas](../../02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md), quanto às mensagens da política de senha;
- [Convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md);
- [Requisitos não funcionais de Autenticação e Acessos](../../02-arquitetura/requisitos-nao-funcionais/autenticacao-e-acessos.md), `RNF-LGPD-01` e `RNF-LGPD-05`.

## Requisitos técnicos

- Schemas configurados para proibir campos extras, e o equivalente para os parâmetros de consulta;
- o handler cobre toda rota do serviço, sem exceção por endpoint;
- campo novo de entrada nasce opcional, e o backend é implantado antes do cliente que o envia;
- nenhuma resposta de erro, log ou relatório contém o valor recebido.

## Critérios de aceite

- [x] Uma requisição com corpo inválido retorna HTTP 400 com `VALIDATION_ERROR`, e não HTTP 422.
- [x] A resposta identifica o campo recusado e não contém o valor enviado.
- [x] Um login com senha inválida não devolve a senha em nenhuma parte da resposta nem do log.
- [x] Um campo desconhecido no corpo retorna HTTP 400 e a requisição não é processada.
- [x] Um parâmetro de consulta desconhecido retorna HTTP 400 e a requisição não é processada.
- [x] Uma resposta de erro de operação que devolve `text/csv` em caso de sucesso usa o envelope JSON.
- [x] Nenhum endpoint do serviço escapa do handler global, verificado sobre a lista de rotas.

## Pendências

Nenhuma.

---

**Área:** [Backend](../../00-governanca/areas/area-backend.md) · **Módulo:** [Autenticação e Acessos](../../00-governanca/areas/modulo-autenticacao-e-acessos.md)
