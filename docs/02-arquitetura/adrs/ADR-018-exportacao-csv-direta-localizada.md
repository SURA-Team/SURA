---
tipo: adr
status: em-revisao
identificador: ADR-018
decisao: proposto
modulo: estrutura-organizacional
area: arquitetura
atualizado_em: 2026-09-22
aprovado_por:
aprovado_em:
tags:
  - tipo/adr
  - status/em-revisao
  - decisao/proposto
  - modulo/estrutura-organizacional
  - area/arquitetura
---

# ADR-018 — Exportação CSV direta e localizada

| Campo | Valor |
|---|---|
| Status | Proposto |
| Data | 2026-09-22 |
| Decisores | Tech Lead, produto, backend e frontend |

## Contexto

O mock devolve o CSV dentro de JSON. Esse formato aumenta o corpo, exige conversão no cliente e não representa um download HTTP convencional. O relatório é destinado a usuários em português do Brasil.

## Decisão

`GET /sectors/report` responderá diretamente `text/csv; charset=utf-8`, com `Content-Disposition`. Cabeçalhos e valores serão traduzidos para português do Brasil e as colunas usarão ponto e vírgula.

### Itens ainda não decididos

> **PENDENTE:** aprovar a decisão proposta acima.

As respostas de erro deste endpoint continuam usando o envelope JSON, conforme as [convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md); somente a resposta de sucesso usa `text/csv`.

> **PENDENTE:** definir a autenticação do download quando ele for acionado diretamente pelo navegador, sem cabeçalho `Authorization`.

> **PENDENTE:** definir o delimitador, as regras de escape e aspas, o separador decimal, o formato de data e a codificação efetivamente necessária para abertura direta no Excel em português do Brasil. `charset=utf-8` sem marca de ordem de byte não garante a leitura correta de acentos nessa configuração.

A permissão exigida é `structures.sectors.read`, registrada no contrato.

> **PENDENTE:** definir se a exportação deve gerar evento de auditoria, considerando as diretrizes de LGPD da [seção 7 do HLD geral do SURA](../hld/hld-geral-sura.md#7-segurança-e-lgpd).

## Consequências

### Positivas

- Permite download e abertura direta no Excel;
- evita transportar conteúdo textual dentro de JSON;
- entrega relatório pronto para o público atual.

### Negativas e riscos

- O cliente HTTP precisa aceitar respostas não JSON;
- localização fica vinculada ao relatório, não aos valores canônicos da API;
- outros idiomas exigirão nova estratégia.

## Alternativas consideradas

- **CSV dentro de JSON:** rejeitada por sobrecarga e tratamento artificial;
- **URL temporária:** adiada por não haver necessidade de processamento assíncrono definida.

## Referências

- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), operação `exportSectorsReport` (contrato de API do SURA 1.0.0, seção 7.7);
- [ADR-011 — Validação HTTP 400 segura e estrita](ADR-011-validacao-http-400-segura-e-estrita.md);
- [ADR-019 — Respostas e erros de autorização](ADR-019-respostas-autorizacao.md);
- [HLD geral do SURA, seção 7](../hld/hld-geral-sura.md#7-segurança-e-lgpd)

---

**Área:** [Arquitetura](../../00-governanca/areas/area-arquitetura.md) · **Módulo:** [Estrutura Organizacional](../../00-governanca/areas/modulo-estrutura-organizacional.md)
