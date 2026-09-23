---
tipo: adr
status: em-revisao
identificador: ADR-008
decisao: proposto
area: arquitetura
atualizado_em: 2026-09-21
aprovado_por:
aprovado_em:
tags:
  - tipo/adr
  - status/em-revisao
  - decisao/proposto
  - area/arquitetura
---

# ADR-008 — Retenção e integridade da auditoria

| Campo | Valor |
|---|---|
| Status | Proposto |
| Data | 2026-09-21 |
| Decisores | PENDENTE |

> **PENDENTE:** definir os responsáveis pela decisão.

## Contexto

O HLD prevê logs estruturados no Amazon CloudWatch Logs e arquivamento no Amazon S3 quando exigido pela política de retenção. O documento legado requer retenção, controle de acesso, correlação e proteção contra alteração, mas não define prazos, categorias, mecanismo de imutabilidade, responsáveis ou processo de descarte. O HLD legado do módulo acrescenta preferência por políticas WORM ou de imutabilidade quando exigidas por conformidade, também sem definir prazos ou mecanismo.

Os eventos de autenticação podem conter identificadores, endereço IP e outros dados pessoais. A solução deve equilibrar investigação, auditoria, custo, minimização e obrigações legais.

## Decisão

> **PENDENTE:** aprovar:
>
> - categorias de eventos e respectivos prazos de retenção;
> - destino de consulta operacional e de arquivamento;
> - nível de imutabilidade exigido e mecanismo técnico aplicável;
> - perfis autorizados a consultar ou exportar e auditoria dessas operações;
> - processo de expiração, descarte e preservação por investigação;
> - tratamento dos dados pessoais presentes nos registros.

Até a aprovação, nenhuma duração ou tecnologia de imutabilidade deve ser tratada como política vigente.

## Consequências

> **PENDENTE:** registrar as consequências da decisão aprovada para investigação, privacidade, custo, acesso e descarte dos registros.

## Alternativas consideradas

> **PENDENTE:** registrar somente as alternativas efetivamente avaliadas. O HLD registra CloudWatch Logs e possível arquivamento no S3, mas não define a política de retenção ou imutabilidade.

## Referências

- [HLD geral do SURA](../hld/hld-geral-sura.md)
- [Requisitos não funcionais de Autenticação e Acessos](../requisitos-nao-funcionais/autenticacao-e-acessos.md)
- [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md)
- [ADR-004 — Isolamento dos ambientes AWS](ADR-004-isolamento-dos-ambientes-aws.md)

---

**Área:** [Arquitetura](../../00-governanca/areas/area-arquitetura.md)
