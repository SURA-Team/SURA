---
tipo: adr
status: em-revisao
identificador: ADR-012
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

# ADR-012 — Versionamento público em /api/v1

| Campo | Valor |
|---|---|
| Status | Proposto |
| Data | 2026-09-22 |
| Decisores | Tech Lead e backend |

## Contexto

As rotas atuais são expostas sem versão. O SURA terá múltiplos clientes e serviços, tornando necessário evoluir contratos sem substituir todas as integrações simultaneamente.

## Decisão

O API Gateway exporá as rotas públicas sob `/api/v1`. O versionamento é aplicado uma vez no gateway, antes do domínio, por exemplo `/api/v1/auth/login`.

### Itens ainda não decididos

> **PENDENTE:** aprovar a decisão proposta acima.

> **PENDENTE:** conciliar com a [seção 5.4 do HLD geral do SURA](../hld/hld-geral-sura.md#54-comunicação-entre-serviços), que prevê versionamento explícito iniciando por `/v1` para as APIs REST internas entre serviços. Definir se o prefixo interno permanece independente do prefixo público.

> **PENDENTE:** definir se o versionamento também se aplica à API WebSocket exposta pelo API Gateway, prevista na [seção 5.2 do HLD geral do SURA](../hld/hld-geral-sura.md#52-camada-de-entrada).

> **PENDENTE:** definir a política de descontinuação de versões e o prazo de migração das rotas atuais de autenticação, hoje registradas sem prefixo na [seção 7 do HLD do módulo de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/hld-do-modulo.md#7-interfaces).

## Consequências

### Positivas

- Permite evolução controlada para futuras versões;
- cria endereço público consistente entre serviços;
- separa rotas públicas dos caminhos internos.

### Negativas e riscos

- Exige migração das URLs atuais;
- versões simultâneas aumentam custo operacional quando forem necessárias.

## Alternativas consideradas

- **Sem versão no caminho:** rejeitada pela dificuldade de mudanças incompatíveis;
- **Versão por serviço:** rejeitada por permitir versões públicas fragmentadas.

## Referências

- [Convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md) (contrato de API do SURA 1.0.0, seções 1 e 3);
- [HLD geral do SURA](../hld/hld-geral-sura.md), seções 5.2 e 5.4;
- [HLD do módulo de Autenticação e Acessos, seção 7](../../03-modulos/autenticacao-e-acessos/hld-do-modulo.md#7-interfaces)

---

**Área:** [Arquitetura](../../00-governanca/areas/area-arquitetura.md)
