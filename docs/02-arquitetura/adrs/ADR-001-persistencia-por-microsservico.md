---
tipo: adr
status: aprovado
identificador: ADR-001
decisao: aprovado
area: arquitetura
atualizado_em: 2026-09-21
aprovado_por: Eduardo Kipper
aprovado_em: 23/09/2026
tags:
  - tipo/adr
  - decisao/proposto
  - area/arquitetura
  - status/aprovado
---

# ADR-001 — Persistência por microsserviço

| Campo     | Valor          |
| --------- | -------------- |
| Status    | Aprovado       |
| Data      | 2026-09-21     |
| Decisores | Eduardo Kipper |
- Decisores: Tech Lead e equipe responsável pela arquitetura

## Contexto

O SURA será organizado em microsserviços e utilizará PostgreSQL. A equipe precisa preservar a autonomia dos domínios sem criar, no estágio inicial, o custo operacional de uma instância física de banco para cada serviço.

## Decisão

Utilizar **Amazon RDS for PostgreSQL por ambiente**, com um banco lógico e credenciais exclusivos para cada microsserviço.

- Cada serviço será o único proprietário de seu banco;
- Outro serviço não poderá consultar ou alterar esse banco diretamente;
- Integrações ocorrerão por APIs;
- Cada serviço controlará suas migrações;
- Não haverá chaves estrangeiras ou consultas entre bancos de serviços;
- Em produção, o RDS utilizará Multi-AZ, criptografia e backups automatizados.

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
- **Instância RDS por serviço:** adiado devido ao custo e à complexidade operacional iniciais;
- **Banco não relacional como padrão:** rejeitado porque não há requisito atual que justifique abandonar PostgreSQL.

## Critérios de revisão

Reavaliar quando um serviço exigir escalabilidade, disponibilidade, segurança ou tecnologia de persistência diferente dos demais.

## Referências

- [HLD geral do SURA](../hld/hld-geral-sura.md)
- [ADR-004 — Isolamento dos ambientes AWS](ADR-004-isolamento-dos-ambientes-aws.md)

---

**Área:** [Arquitetura](../../00-governanca/areas/area-arquitetura.md)
