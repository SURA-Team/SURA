---
tipo: adr
status: em-revisao
identificador: ADR-016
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

# ADR-016 — Mutações de colaboradores no Serviço de Usuários

| Campo | Valor |
|---|---|
| Status | Proposto |
| Data | 2026-09-22 |
| Decisores | Tech Lead e backend |

## Contexto

O contrato derivado do frontend propunha mover e inativar colaboradores por rotas de propriedades. Essas operações alteram o ciclo de vida e a lotação do usuário, não a entidade propriedade.

## Decisão

Movimentação e inativação serão executadas pelo Serviço de Usuários. Estrutura Organizacional poderá consultar vínculos e contagens, mas não exporá rotas de mutação sob `/properties/{id}/linked-users`.

### Itens ainda não decididos

> **PENDENTE:** aprovar a decisão proposta acima.

> **PENDENTE:** definir as rotas de movimentação e inativação no Serviço de Usuários.

> **PENDENTE:** definir a origem e a estratégia de atualização dos vínculos e das contagens consultados por Estrutura Organizacional, exigidas pela [seção 6.1 do HLD geral do SURA](../hld/hld-geral-sura.md#61-dados-relacionais) para dados replicados.

> **PENDENTE:** definir se a inativação do usuário deve encerrar suas sessões e refresh tokens. `RN-AUTH-03` exige situação compatível para a renovação, e o [ADR-005](ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) mantém pendente o comportamento quando a situação do usuário mudar durante a sessão.

> **PENDENTE:** o módulo Usuários ainda não possui documentação em `docs/03-modulos/`. Registrar ali os limites confirmados por esta decisão.

> **PENDENTE:** conciliar com a [matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md), que posiciona "Transferir Usuário de Propriedade", "Transferir Usuário de Setor" e "Encerrar Vínculo Organizacional" como ações da área de Estrutura Organizacional, enquanto este ADR as atribui ao Serviço de Usuários. Definir se a divergência é de responsabilidade do serviço ou apenas de agrupamento funcional na matriz.

## Consequências

### Positivas

- Mantém o dono do dado responsável pela mutação;
- evita regras de usuário duplicadas em Estrutura Organizacional;
- preserva limites dos microsserviços.

### Negativas e riscos

- A interface consumirá mais de um domínio;
- contagens e consultas precisam de estratégia de consistência;
- as rotas do Serviço de Usuários permanecem pendentes.

## Alternativas consideradas

- **Mutação pela propriedade:** rejeitada por responsabilidade incorreta;
- **Orquestração por Estrutura Organizacional:** rejeitada pelo acoplamento direto entre serviços.

## Referências

- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), operação `listPropertyLinkedUsers`, e [responsabilidades entre serviços](../../04-contratos/openapi/README.md) (contrato de API do SURA 1.0.0, seções 6.9 e 8);
- [ADR-001 — Persistência por microsserviço](ADR-001-persistencia-por-microsservico.md);
- [HLD geral do SURA](../hld/hld-geral-sura.md), seções 5.3 e 6.1;
- [Regras de negócio de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/regras-de-negocio.md), `RN-AUTH-01` e `RN-AUTH-03`.

---

**Área:** [Arquitetura](../../00-governanca/areas/area-arquitetura.md) · **Módulo:** [Estrutura Organizacional](../../00-governanca/areas/modulo-estrutura-organizacional.md)
