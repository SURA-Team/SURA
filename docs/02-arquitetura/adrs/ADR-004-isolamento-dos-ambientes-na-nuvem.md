---
tipo: adr
status: aprovado
identificador: ADR-004
decisao: aceito
area: arquitetura
atualizado_em: 2026-12-04
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - area/arquitetura
---

# ADR-004 — Isolamento dos ambientes na nuvem

| Campo     | Valor          |
| --------- | -------------- |
| Status    | Aceito       |
| Data      | 2026-09-21     |
| Decisores | Tech Lead |

## Contexto

O SURA possuirá desenvolvimento, homologação e produção, tratará dados pessoais e será acessível pela internet. É necessário reduzir a possibilidade de uma ação ou credencial de não produção afetar dados e serviços produtivos, sem criar complexidade excessiva para a equipe inicial.

## Decisão

Utilizar uma **conta exclusiva para produção** e uma **conta de não produção** para desenvolvimento e homologação. Conta é a unidade de isolamento e de cobrança do provedor de nuvem, que pode ter outro nome, como projeto ou assinatura.

Na conta de não produção, desenvolvimento e homologação terão:

- redes privadas e recursos separados;
- bancos, buckets, segredos e chaves independentes;
- nomes, tags e permissões explícitos por ambiente;
- proibição de dados pessoais produtivos, salvo processo formal de anonimização.

O acesso entre contas será concedido por credenciais temporárias e auditáveis. A infraestrutura deverá ser reproduzível por código.

Revisto em 2026-12-04, por decisão de Eduardo Kipper: a decisão passa a ser descrita pela capacidade, e não pelo produto de um provedor de nuvem, conforme o [ADR-044 — Provedor de nuvem em avaliação](ADR-044-provedor-de-nuvem-em-avaliacao.md).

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
- **Produção num provedor diferente do usado pelos demais ambientes:** rejeitada por divergir da plataforma definida para o projeto.

## Critérios de revisão

Separar desenvolvimento e homologação em contas próprias quando exigido por auditoria, aumento da equipe, maior criticidade dos testes ou necessidade de limites de serviço independentes.

## Referências

- [HLD geral do SURA](../hld/hld-geral-sura.md)
- [ADR-001 — Persistência por microsserviço](ADR-001-persistencia-por-microsservico.md)
- [ADR-003 — Armazenamento de arquivos em buckets privados](ADR-003-armazenamento-de-arquivos-em-buckets-privados.md)

---

**Área:** [Arquitetura](../../00-governanca/areas/area-arquitetura.md)
