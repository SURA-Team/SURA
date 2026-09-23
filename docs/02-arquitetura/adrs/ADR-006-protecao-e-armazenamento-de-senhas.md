---
tipo: adr
status: em-revisao
identificador: ADR-006
decisao: proposto
modulo: autenticacao-e-acessos
area: arquitetura
atualizado_em: 2026-09-21
aprovado_por:
aprovado_em:
tags:
  - tipo/adr
  - status/em-revisao
  - decisao/proposto
  - modulo/autenticacao-e-acessos
  - area/arquitetura
---

# ADR-006 — Proteção e armazenamento de senhas

| Campo | Valor |
|---|---|
| Status | Proposto |
| Data | 2026-09-21 |
| Decisores | PENDENTE |

> **PENDENTE:** definir os responsáveis pela decisão.

## Contexto

O documento legado exige hash seguro e cita `bcrypt`, sem registrar parâmetros, estratégia de evolução ou tratamento de credenciais existentes. Essas lacunas impedem que a indicação seja tratada como decisão arquitetural vigente.

O documento legado `Protótipo de Alto Nível` (HLD do módulo, versão 1.0 de 05/03/2026) recomenda Argon2id como opção preferível e `bcrypt` como opção compatível, com armazenamento do hash junto aos parâmetros do algoritmo e política de tamanho mínimo e complexidade. O bloqueio de reutilização de senhas aparece apenas como evolução futura.

## Decisão

> **PENDENTE:** selecionar e aprovar:
>
> - função de derivação de senha e parâmetros mínimos;
> - formato versionado de armazenamento;
> - estratégia de evolução do algoritmo e dos parâmetros;
> - tratamento de credenciais existentes, caso existam.

Até a aprovação, as menções a Argon2id e `bcrypt` permanecem como propostas das fontes legadas, não como padrão vigente.

> **PENDENTE:** definir os parâmetros da política de senha, como tamanho mínimo e complexidade.

## Consequências

> **PENDENTE:** registrar as consequências da decisão aprovada, inclusive seus impactos sobre segurança, desempenho e eventual migração de credenciais.

## Alternativas consideradas

- **Argon2id:** indicado como preferível pelo HLD legado do módulo.
- **bcrypt:** indicado como compatível e amplamente adotado pelo HLD legado do módulo e citado pelo documento legado de requisitos.

> **PENDENTE:** registrar a comparação e a escolha dos responsáveis pela decisão.

## Referências

- [HLD do módulo de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/hld-do-modulo.md)
- [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md)
- [Requisitos não funcionais de Autenticação e Acessos](../requisitos-nao-funcionais/autenticacao-e-acessos.md)

---

**Área:** [Arquitetura](../../00-governanca/areas/area-arquitetura.md) · **Módulo:** [Autenticação e Acessos](../../00-governanca/areas/modulo-autenticacao-e-acessos.md)
