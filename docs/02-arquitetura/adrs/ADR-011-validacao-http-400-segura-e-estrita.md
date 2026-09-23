---
tipo: adr
status: em-revisao
identificador: ADR-011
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

# ADR-011 — Validação HTTP 400 segura e estrita

| Campo | Valor |
|---|---|
| Status | Proposto |
| Data | 2026-09-22 |
| Decisores | Tech Lead, backend e segurança |

## Contexto

O FastAPI atualmente retorna HTTP 422 fora do envelope e pode ecoar a entrada recebida, inclusive senhas. Campos desconhecidos também são descartados silenciosamente. Esse comportamento diverge do contrato do aplicativo e cria risco de exposição e erros difíceis de detectar.

## Decisão

Converter toda falha de validação em HTTP 400 no envelope padrão. O erro poderá identificar o campo recusado, mas nunca devolver o valor recebido. Campos desconhecidos no corpo serão rejeitados.

### Itens ainda não decididos

> **PENDENTE:** aprovar a decisão proposta acima.

> **PENDENTE:** definir se a rejeição de campos desconhecidos também se aplica a parâmetros de consulta e de caminho.

O código de erro das falhas de validação é `VALIDATION_ERROR`, e as respostas de erro continuam usando o envelope JSON mesmo quando a resposta de sucesso não é JSON, conforme as [convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md).

> **PENDENTE:** avaliar o impacto da rejeição estrita sobre a compatibilidade dentro de `/api/v1` ([ADR-012](ADR-012-versionamento-publico-api-v1.md)): um cliente que enviar campo introduzido posteriormente na mesma versão passa a receber HTTP 400.


## Consequências

### Positivas

- Evita eco de segredos e dados pessoais;
- oferece tratamento uniforme ao frontend;
- detecta erros de integração mais cedo.

### Negativas e riscos

- Altera testes e consumidores que esperam HTTP 422;
- exige handler global e schemas configurados para rejeitar campos extras.

## Alternativas consideradas

- **Manter HTTP 422 do framework:** rejeitada pela inconsistência e exposição do `input`;
- **Ignorar campos extras:** rejeitada por ocultar erros do consumidor.

## Referências

- [Convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md) (contrato de API do SURA 1.0.0, seção 2.3);
- [Requisitos não funcionais de Autenticação e Acessos](../requisitos-nao-funcionais/autenticacao-e-acessos.md), `RNF-LGPD-01` e `RNF-LGPD-05`;
- [ADR-019 — Respostas e erros de autorização](ADR-019-respostas-autorizacao.md).

---

**Área:** [Arquitetura](../../00-governanca/areas/area-arquitetura.md)
