---
tipo: adr
status: aprovado
identificador: ADR-009
decisao: aceito
modulo: autenticacao-e-acessos
area: arquitetura
atualizado_em: 2026-12-04
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - modulo/autenticacao-e-acessos
  - area/arquitetura
---

# ADR-009 — Redis para limite de requisições e cache

| Campo | Valor |
|---|---|
| Status | Aceito |
| Data | 2026-09-23 |
| Decisores | Tech Lead |

## Contexto

A Auth API não mantém estado local e pode executar em várias instâncias. O bloqueio por tentativas inválidas e o limite de requisições precisam ser aplicados de forma consistente entre essas instâncias, e a verificação de autorização precisa de baixa latência.

O [ADR-007](ADR-007-modelo-de-autorizacao.md) tornou esse ponto crítico: perfis e permissões passaram a pertencer a Estrutura Organizacional, e a Auth API resolve autorização consultando aquele serviço. Sem cache, cada requisição autorizada do SURA geraria uma chamada entre serviços.

O HLD geral não previa esse componente e atribuía ao gateway de API limites de requisição genéricos.

## Decisão

### Adoção e papel

O SURA adota **Redis** como armazenamento compartilhado da Auth API, para:

- contadores de limite de requisições, incluindo o da renovação de tokens (`RNF-SEG-08`) e o bloqueio por tentativas inválidas;
- cache dos dados de autorização resolvidos em Estrutura Organizacional, conforme o ADR-007.

O Redis **não é fonte de verdade**. Sessões, tokens, bloqueios persistentes e auditoria permanecem no PostgreSQL, conforme o [ADR-001](ADR-001-persistencia-por-microsservico.md).

### Serviço e topologia

**Redis gerenciado, ou serviço compatível com o protocolo do Redis, sem servidor dimensionado pelo time, uma instância por ambiente.**

A modalidade serverless dispensa dimensionar nós e planejar capacidade, o que atende ao direcionador de equipe pequena registrado no HLD geral e evita decidir capacidade antes de existir dado de carga.

O isolamento segue o [ADR-004](ADR-004-isolamento-dos-ambientes-na-nuvem.md): produção na conta exclusiva, desenvolvimento e homologação separados entre si dentro da conta de não produção. Instâncias de ambientes distintos não compartilham dado nem credencial.

Na máquina de quem desenvolve, o Redis é um contêiner local, conforme a decisão de ambiente local — não há acesso ao Redis gerenciado a partir de estações de trabalho.

### Divisão de responsabilidades do limite

| Camada      | O que limita                                                                    |
| ----------- | ------------------------------------------------------------------------------- |
| Gateway de API | Volume por origem: endereço IP e cliente                                        |
| Auth API    | Por identidade e por operação sensível: login, renovação e recuperação de senha |

Cada camada limita o que só ela enxerga. O gateway não conhece a identidade nem o e-mail tentado, e por isso não pode aplicar o bloqueio por tentativa inválida exigido por `RNF-SEG-08`; a Auth API, por sua vez, não deve ser a primeira barreira contra volume bruto de tráfego.

### Indisponibilidade

Modo *fail closed*. Quando o Redis não responder:

- a operação protegida por limite é impedida, com HTTP 503 e o código `AUTH_RATE_LIMIT_UNAVAILABLE` já registrado no [contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml);
- a operação que dependa de autorização é impedida com HTTP 503, conforme o ADR-007.

Em nenhum caso a indisponibilidade resulta em acesso concedido por omissão.

### Invalidação

Mudança de papel, permissão ou vínculo invalida imediatamente a entrada de cache do usuário afetado. A invalidação precisa alcançar todos os usuários atingidos por uma alteração de perfil, e não apenas o registro editado.

Revisto em 2026-12-04, por decisão de Eduardo Kipper: a decisão passa a ser descrita pela capacidade, e não pelo produto de um provedor de nuvem, conforme o [ADR-044 — Provedor de nuvem em avaliação](ADR-044-provedor-de-nuvem-em-avaliacao.md).

## Consequências

- O Redis passa a ser dependência crítica da Auth API: indisponível, o login e toda operação autorizada param. Monitoramento e alarme precisam refletir essa criticidade;
- a modalidade serverless tem custo proporcional ao uso, o que é vantajoso enquanto o volume for baixo e precisa ser reavaliado quando o uso estabilizar;
- a Auth API passa a ter duas dependências externas no caminho da autorização — Estrutura Organizacional e Redis —, e o *fail closed* vale para as duas;
- limites consistentes entre instâncias deixam de depender de estado local, o que era impossível com várias instâncias do serviço;
- o cache reduz a carga sobre Estrutura Organizacional, que de outro modo receberia uma chamada por requisição autorizada do sistema inteiro;
- a estratégia de invalidação é o ponto mais delicado da implementação: uma invalidação incompleta mantém permissão revogada valendo até o vencimento natural da entrada.

## Alternativas consideradas

Sobre o serviço e a topologia:

- **Redis gerenciado com nós dimensionados:** preterido por exigir dimensionamento antes de haver dado de carga, que o próprio HLD registra como pendência de evolução;
- **MemoryDB:** rejeitado porque oferece durabilidade e replicação multi-AZ que, para um componente que não é fonte de verdade, seriam custo sem contrapartida;
- **Redis em contêiner, operado pelo time:** rejeitado por contrariar a preferência por serviços gerenciados registrada nos direcionadores do HLD geral.

Sobre a divisão do limite:

- **Tudo no gateway de API:** rejeitado porque o gateway não conhece identidade nem e-mail tentado, e portanto não atende `RNF-SEG-08`;
- **Tudo na Auth API:** rejeitado por fazer o tráfego abusivo atravessar toda a borda antes de ser recusado;
- **Auth API limitando apenas o login:** rejeitado por deixar renovação e recuperação de senha sem proteção por identidade, contra o [ADR-005](ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) e o [ADR-014](ADR-014-recuperacao-senha-codigo-seis-digitos.md).

Sobre a indisponibilidade:

- **Aceitar cache expirado por janela curta** e **modo *fail open***: ambos rejeitados por autorizar com dado sabidamente vencido, o que na prática mantém válida uma permissão revogada durante o incidente.

## Critérios de revisão

Reavaliar a modalidade serverless quando houver medição de uso estável, e reavaliar o modo *fail closed* se a disponibilidade do conjunto Redis e Estrutura Organizacional mostrar-se incompatível com a operação de 24 horas prevista no HLD.

## Referências

- [HLD geral do SURA](../hld/hld-geral-sura.md), seções 3, 5.2 e 8.1;
- [HLD do módulo de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/hld-do-modulo.md);
- [Contrato OpenAPI de Autenticação e Acessos](../../04-contratos/openapi/autenticacao-e-acessos.openapi.yaml);
- [Requisitos não funcionais de Autenticação e Acessos](../requisitos-nao-funcionais/autenticacao-e-acessos.md), `RNF-SEG-08`;
- [ADR-001 — Persistência por microsserviço](ADR-001-persistencia-por-microsservico.md);
- [ADR-004 — Isolamento dos ambientes na nuvem](ADR-004-isolamento-dos-ambientes-na-nuvem.md);
- [ADR-005 — Ciclo de vida dos tokens e sessões](ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md);
- [ADR-007 — Modelo de autorização](ADR-007-modelo-de-autorizacao.md);
- [ADR-019 — Respostas e erros de autorização](ADR-019-respostas-autorizacao.md), quanto ao catálogo de códigos de erro.

---

**Área:** [Arquitetura](../../00-governanca/areas/area-arquitetura.md) · **Módulo:** [Autenticação e Acessos](../../00-governanca/areas/modulo-autenticacao-e-acessos.md)
