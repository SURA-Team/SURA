---
tipo: adr
status: aprovado
identificador: ADR-001
decisao: aceito
area: arquitetura
atualizado_em: 2026-12-04
tags:
  - tipo/adr
  - area/arquitetura
  - status/aprovado
  - decisao/aceito
---

# ADR-001 — Persistência por microsserviço

| Campo     | Valor          |
| --------- | -------------- |
| Status    | Aceito         |
| Data      | 2026-09-21     |
| Decisores | Tech Lead |

## Contexto

O SURA será organizado em microsserviços e utilizará PostgreSQL. A equipe precisa preservar a autonomia dos domínios sem criar, no estágio inicial, o custo operacional de uma instância física de banco para cada serviço.

## Decisão

Utilizar **PostgreSQL gerenciado por ambiente**, com um banco lógico e credenciais exclusivos para cada microsserviço.

- Cada serviço será o único proprietário de seu banco;
- Outro serviço não poderá consultar ou alterar esse banco diretamente;
- Integrações ocorrerão por APIs;
- Cada serviço controlará suas migrações;
- Não haverá chaves estrangeiras ou consultas entre bancos de serviços;
- Em produção, o banco utilizará alta disponibilidade entre zonas, criptografia e backups automatizados.

Revisto em 2026-12-04, por decisão de Eduardo Kipper: a decisão passa a ser descrita pela capacidade, e não pelo produto de um provedor de nuvem, conforme o [ADR-044 — Provedor de nuvem em avaliação](ADR-044-provedor-de-nuvem-em-avaliacao.md).

## Consequências

### Positivas

- Mantém isolamento lógico e propriedade clara dos dados;
- Reduz custo e complexidade em comparação com uma instância por serviço;
- Permite separar fisicamente um banco no futuro sem alterar o contrato do domínio;
- Facilita credenciais e migrações independentes.

### Negativas e riscos

- Os serviços ainda compartilham capacidade e falha da mesma instância ou cluster;
- Consultas consolidadas exigirão APIs, replicação ou solução analítica;
- A equipe deverá impedir acessos cruzados por permissões e revisão de código;
- Um serviço com consumo excessivo poderá afetar os demais.

## Alternativas consideradas

- **Banco e schema únicos compartilhados:** rejeitado por elevar o acoplamento entre serviços;
- **Instância de banco por serviço:** adiado devido ao custo e à complexidade operacional iniciais;
- **Banco não relacional como padrão:** rejeitado porque não há requisito atual que justifique abandonar PostgreSQL.

## Critérios de revisão

Reavaliar quando um serviço exigir escalabilidade, disponibilidade, segurança ou tecnologia de persistência diferente dos demais.

## Referências

- [HLD geral do SURA](../hld/hld-geral-sura.md)
- [ADR-004 — Isolamento dos ambientes na nuvem](ADR-004-isolamento-dos-ambientes-na-nuvem.md)

---

**Área:** [Arquitetura](../../00-governanca/areas/area-arquitetura.md)
