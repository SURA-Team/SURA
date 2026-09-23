---
tipo: adr
status: em-revisao
identificador: ADR-010
decisao: proposto
area: arquitetura
atualizado_em: 2026-09-22
aprovado_por:
aprovado_em:
tags:
  - tipo/adr
  - status/em-revisao
  - decisao/proposto
  - area/arquitetura
---

# ADR-010 — camelCase nos contratos públicos

| Campo | Valor |
|---|---|
| Status | Proposto |
| Data | 2026-09-22 |
| Decisores | Tech Lead, backend e frontend |

## Contexto

O `auth-api` implementado utiliza `PascalCase`, enquanto os serviços e telas novos do aplicativo trabalham internamente com `camelCase`. Manter os dois padrões exigiria normalizadores específicos por recurso e aumentaria a chance de inconsistência.

## Decisão

Adotar `camelCase` em parâmetros, corpos e respostas de todos os contratos públicos do SURA. As rotas atuais de autenticação deverão ser migradas para o mesmo padrão.

### Itens ainda não decididos

> **PENDENTE:** aprovar a decisão proposta acima. Enquanto o ADR não for aceito, a convenção não deve ser tratada como contrato.

> **PENDENTE:** definir se a convenção alcança os nomes e os campos dos eventos de auditoria e do contrato de eventos. Hoje o repositório registra `snake_case` em português e `PascalCase` em inglês na [seção 10 do HLD do módulo de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/hld-do-modulo.md#10-auditoria-e-observabilidade) e em `RNF-AUD-09`.

> **PENDENTE:** definir a estratégia temporária de compatibilidade e o prazo de migração do `auth-api` e dos consumidores atuais.

## Consequências

### Positivas

- Elimina normalizadores por recurso no frontend;
- estabelece convenção única para novos serviços;
- reduz divergências entre mocks e API real.

### Negativas e riscos

- Exige alteração coordenada do `auth-api` e dos consumidores atuais;
- requer estratégia temporária de compatibilidade durante a migração.

## Alternativas consideradas

- **Manter `PascalCase`:** rejeitada pelo custo recorrente no frontend;
- **Permitir padrão por serviço:** rejeitada por fragmentar o contrato público.

## Referências

- [Convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md) (contrato de API do SURA 1.0.0, seção 2.1);
- [HLD do módulo de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/hld-do-modulo.md), seções 7 e 10;
- [Requisitos não funcionais de Autenticação e Acessos](../requisitos-nao-funcionais/autenticacao-e-acessos.md), `RNF-AUD-09`.

---

**Área:** [Arquitetura](../../00-governanca/areas/area-arquitetura.md)
