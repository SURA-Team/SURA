---
tipo: adr
status: em-revisao
identificador: ADR-004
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

# ADR-004 — Isolamento dos ambientes AWS

| Campo | Valor |
|---|---|
| Status | Proposto |
| Data | 2026-09-21 |
| Decisores | PENDENTE — proposto: Tech Lead, infraestrutura e segurança |

## Contexto

O SURA possuirá desenvolvimento, homologação e produção, tratará dados pessoais e será acessível pela internet. É necessário reduzir a possibilidade de uma ação ou credencial de não produção afetar dados e serviços produtivos, sem criar complexidade excessiva para a equipe inicial.

## Decisão

Utilizar uma **conta AWS exclusiva para produção** e uma **conta AWS de não produção** para desenvolvimento e homologação.

Na conta de não produção, desenvolvimento e homologação terão:

- VPCs e recursos separados;
- bancos, buckets, segredos e chaves independentes;
- nomes, tags e permissões explícitos por ambiente;
- proibição de dados pessoais produtivos, salvo processo formal de anonimização.

O acesso entre contas será concedido por funções IAM temporárias e auditáveis. A infraestrutura deverá ser reproduzível por código.

## Consequências

### Positivas

- Produção fica isolada de credenciais, testes e falhas de não produção;
- Reduz o impacto de erros operacionais;
- Facilita políticas, auditoria e custos separados;
- Mantém quantidade inicial de contas administrável.

### Negativas e riscos

- Desenvolvimento e homologação ainda compartilham o limite de uma conta;
- Exige configuração de acesso entre contas e pipeline de promoção;
- Recursos e segredos não podem ser compartilhados informalmente;
- Pode ser necessário separar desenvolvimento e homologação em contas próprias no futuro.

## Alternativas consideradas

- **Uma conta para todos os ambientes:** rejeitada pelo risco de impacto sobre produção;
- **Uma conta por ambiente desde o início:** tecnicamente mais isolada, mas adiada para reduzir complexidade operacional inicial;
- **Produção fora da AWS:** rejeitada por divergir da plataforma definida para o projeto.

## Critérios de revisão

Separar desenvolvimento e homologação em contas próprias quando exigido por auditoria, aumento da equipe, maior criticidade dos testes ou necessidade de limites de serviço independentes.

## Referências

- [HLD geral do SURA](../../../docs/02-arquitetura/hld/hld-geral-sura.md)
- [ADR-001 — Persistência por microsserviço](../../../docs/02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md)
- [ADR-003 — Armazenamento de arquivos no Amazon S3](ADR-003-armazenamento-de-arquivos-no-amazon-s3.md)

---

**Área:** [Arquitetura](../../../docs/00-governanca/areas/area-arquitetura.md)
