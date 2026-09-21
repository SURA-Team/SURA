# ADR-006 — Proteção e armazenamento de senhas

- Status: Proposto
- Data: 2026-09-21

> **PENDENTE:** definir os responsáveis pela decisão.

## Contexto

O documento legado exige hash seguro e cita `bcrypt`, sem registrar parâmetros, estratégia de evolução ou tratamento de credenciais existentes. Essas lacunas impedem que a indicação seja tratada como decisão arquitetural vigente.

## Decisão

> **PENDENTE:** selecionar e aprovar:
>
> - função de derivação de senha e parâmetros mínimos;
> - formato versionado de armazenamento;
> - estratégia de evolução do algoritmo e dos parâmetros;
> - tratamento de credenciais existentes, caso existam.

Até a aprovação, a menção a `bcrypt` permanece como proposta da fonte legada, não como padrão vigente.

## Consequências

> **PENDENTE:** registrar as consequências da decisão aprovada, inclusive seus impactos sobre segurança, desempenho e eventual migração de credenciais.

## Alternativas consideradas

> **PENDENTE:** registrar somente as alternativas efetivamente avaliadas. A fonte legada cita `bcrypt`, mas não apresenta comparação ou evidência de aprovação.

## Referências

- [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md)
- [Requisitos não funcionais do módulo](../requisitos-nao-funcionais/autenticacao-e-acessos.md)
