---
tipo: adr
status: rascunho
identificador: ADR-021
decisao: proposto
area: arquitetura
atualizado_em: 2026-09-23
aprovado_por:
aprovado_em:
tags:
  - tipo/adr
  - status/rascunho
  - decisao/proposto
  - area/arquitetura
---

# ADR-021 — Mocks de dependências entre serviços

| Campo | Valor |
|---|---|
| Status | Proposto |
| Data | 2026-09-23 |
| Decisores | Eduardo Kipper |

## Contexto

O [ADR-001](../../../docs/02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md) determina que cada microsserviço é o único proprietário de seu banco e que integrações entre domínios ocorrem por API. A consequência prática é que um serviço consumidor não resolve internamente o que pertence a outro domínio: ele depende de uma chamada HTTP a um serviço que pode não existir ou estar fora do ar.

Os casos são concretos. O [ADR-007](../../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) coloca a Auth API dependendo de Estrutura Organizacional para resolver autorização; o [ADR-016](../../../docs/02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md) faz Estrutura Organizacional depender do Serviço de Usuários; o [ADR-015](../../../docs/02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md) a faz depender do Serviço de Arquivos. Nenhum desses dois últimos módulos possui contrato.

Há também um precedente a evitar. Os mocks construídos a partir das telas do aplicativo divergiram do comportamento pretendido do backend, e a correção exigiu três ADRs: o ADR-015, sobre a URI local da foto; o [ADR-018](../../../docs/02-arquitetura/adrs/ADR-018-exportacao-csv-direta-localizada.md), sobre o CSV dentro de JSON; e o [ADR-020](../../../docs/02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md), sobre a renomeação de `role`. Um mock escrito à mão tende a se tornar a especificação de fato.

## Decisão

### Vocabulário

O SURA usa dois termos distintos, porque são coisas diferentes:

| Termo | O que é |
|---|---|
| **Mock de cliente** | Backend simulado consumido pelo aplicativo, construído a partir das telas |
| **Mock de dependência** | Serviço dependente simulado, consumido por outro serviço |

Este ADR trata **apenas do mock de dependência**. Os dois termos entram no glossário do vault.

### Uso

Quando um serviço dependente não estiver desenvolvido ou estiver inoperante, o serviço consumidor usa um mock de dependência nos ambientes de desenvolvimento, com prioridade para a máquina local.

### Forma

O mock é **gerado a partir do contrato OpenAPI** do serviço dependente e servido como contêiner ao lado do consumidor, pelo **Prism**.

Não se escreve mock à mão. O contrato é o único artefato humano; o mock é subproduto. Com isso o mock herda automaticamente as convenções decididas: `camelCase` do [ADR-010](../../../docs/02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md), o envelope e o HTTP 400 do [ADR-011](../../../docs/02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md), o prefixo do [ADR-012](../../../docs/02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md) e as respostas do [ADR-019](../../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md).

### Simulação de falha

O contrato declara os códigos de erro previstos, mas **não declara indisponibilidade**: timeout, queda de conexão e erro de infraestrutura não são expressáveis em schema. Por isso a simulação usa duas ferramentas, cada uma no que lhe cabe:

| Ferramenta | Simula |
|---|---|
| Prism | Respostas HTTP declaradas no contrato: 400, 403, 404, 500, 503 |
| Toxiproxy | Condições de rede: latência, timeout, desconexão e limitação de banda |

O Toxiproxy fica entre o consumidor e o mock, e foi criado exatamente para esse fim. A separação é deliberada: o que está no contrato vem do contrato, e o que não está vem de um proxy que não precisa conhecê-lo.

### Dependência sem contrato

Quando o serviço dependente ainda não tiver contrato OpenAPI, o mock e o contrato nascem na **mesma entrega**. Quem precisa do mock escreve o OpenAPI de rascunho das operações consumidas, em `rascunhos/04-contratos/openapi/`, e gera o mock a partir dele.

A revisão do contrato de rascunho acontece na **revisão do próprio PR que o origina**, pela pessoa responsável pela validação em `rascunhos/`, conforme o fluxo de aprovação descrito em [Rascunhos](../../README.md). Não existe mock sem contrato escrito e revisado.

O consumidor registra essa dependência em dois lugares: na **Task** que a consumiu e no **mapa do módulo dependente**, como pendência. É o que os mapas de [Usuários](../../../docs/00-governanca/areas/modulo-usuarios.md) e de [Arquivos](../../../docs/00-governanca/areas/modulo-arquivos.md) já fazem.

### Limites de uso

1. **O mock não alcança homologação nem produção.** É exclusivo dos ambientes de desenvolvimento. A separação de contas do [ADR-004](../../../docs/02-arquitetura/adrs/ADR-004-isolamento-dos-ambientes-aws.md) não basta, porque uma configuração de mock pode acompanhar o artefato de implantação: a exclusão precisa ser explícita e verificável na entrega.
2. **O mock precisa simular falha, e não apenas sucesso.** A [seção 5.4 do HLD geral do SURA](../../../docs/02-arquitetura/hld/hld-geral-sura.md#54-comunicação-entre-serviços) exige timeouts, retentativas restritas a operações idempotentes e circuit breaker. Um mock que sempre responde com sucesso não exercita nada disso.
3. **O mock não satisfaz critério de aceite sozinho.** Uma Task cujo comportamento dependa de outro serviço distingue o que é verificável contra mock do que exige o serviço real. "Funciona com o mock" não demonstra integração.

## Consequências

- Elimina a classe de erro observada nos ADR-015, ADR-018 e ADR-020: como o mock é derivado, não há divergência entre mock e contrato;
- torna o contrato o único artefato escrito por pessoas, e acabar com o mock escrito à mão elimina o trabalho de manter dois artefatos em acordo;
- permite desenvolver um consumidor antes de o serviço dependente existir, sem que o mock decida o contrato em silêncio;
- exercita a integração por HTTP real — serialização, status e envelope —, o que um substituto interno ao código não faria;
- torna o acoplamento visível: para mockar uma dependência é preciso primeiro declará-la em contrato;
- exige que exista um OpenAPI antes de qualquer mock, o que acrescenta uma etapa ao início do trabalho do consumidor;
- acrescenta dois contêineres por dependência mockada — o Prism e o Toxiproxy —, com custo de memória e de inicialização no ambiente local;
- um mock gerado responde pelos exemplos do contrato, que podem não cobrir os dados de um cenário específico. Cenário rico exige enriquecer o contrato, e não o mock;
- cria dependência de código sobre documentos de `rascunhos/`, que por definição não valem como decisão. O registro na Task e no mapa do módulo é o que mantém isso visível.

## Alternativas consideradas

Sobre a forma:

- **Stub HTTP escrito à mão, versionado junto do consumidor:** rejeitada pelo risco de divergência em relação ao contrato, já observado nos mocks do aplicativo;
- **Substituto interno ao código do consumidor, ativado por configuração:** rejeitada por não exercitar rede, serialização, timeout nem circuit breaker;
- **Mock central hospedado na conta de não produção:** rejeitada por exigir infraestrutura, não funcionar sem conexão e não atender à prioridade do ambiente local.

Sobre a ferramenta:

- **WireMock com stubs gerados do contrato:** tem controle fino de cenário e de falha, e foi preterido pela etapa adicional de geração e pelo risco de stubs editados à mão divergirem;
- **MockServer:** preterido por ser mais pesado do que o necessário para devolver respostas de exemplo;
- **Gerador próprio:** rejeitado por criar mais software interno para manter, sem ganho sobre o que já existe pronto.

Sobre a simulação de falha:

- **Usar apenas os recursos do Prism:** rejeitada porque o controle por cabeçalho não cobre queda de conexão nem latência;
- **Simular a falha no cliente HTTP do consumidor:** rejeitada por testar o tratamento de erro sem testar a chamada real, que é onde o timeout acontece;
- **Exercitar falha apenas contra o serviço real:** rejeitada por adiar a descoberta de timeout e circuit breaker mal configurados para depois da integração.

Sobre a dependência sem contrato:

- **Escrever primeiro um contrato mínimo, revisado antes do mock:** preserva melhor a ordem entre decisão e implementação, e foi preterida por atrasar o início do trabalho do consumidor;
- **Mock livre, registrando cada suposição como pendência:** rejeitada por reproduzir o padrão em que o mock se torna o contrato de fato;
- **Bloquear o consumidor até haver contrato aprovado:** rejeitada por paralisar todo trabalho que dependa de Usuários, Arquivos, Chat e Gerenciamento de Tarefas.

## Critérios de revisão

Reavaliar a escolha do Prism se o contrato passar a exigir cenários que ele não sirva a partir dos exemplos. Reavaliar a regra de contrato no mesmo PR se a revisão mostrar-se um gargalo, ou se a ordem entre decisão e implementação passar a ser invertida na prática.

## Referências

- [ADR-001 — Persistência por microsserviço](../../../docs/02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md), que cria a dependência por API entre domínios;
- [ADR-004 — Isolamento dos ambientes AWS](../../../docs/02-arquitetura/adrs/ADR-004-isolamento-dos-ambientes-aws.md);
- [ADR-007 — Modelo de autorização](../../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), [ADR-015 — Fotos pelo Serviço de Arquivos](../../../docs/02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md) e [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../../docs/02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md), dependências concretas hoje sem contrato;
- [ADR-022 — Ambiente de desenvolvimento local](ADR-022-ambiente-de-desenvolvimento-local.md), que define onde os mocks são orquestrados;
- [HLD geral do SURA](../../../docs/02-arquitetura/hld/hld-geral-sura.md), seções 5.3, 5.4 e 12;
- [Convenções dos contratos OpenAPI](../../../docs/04-contratos/openapi/README.md);
- [ADR-018 — Exportação CSV direta e localizada](../../../docs/02-arquitetura/adrs/ADR-018-exportacao-csv-direta-localizada.md) e [ADR-020 — Catálogo de cargos em rota própria](../../../docs/02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md), precedentes de divergência entre mock e contrato;
- [TASK-DOC-023 — Criar o glossário do vault](../../09-tasks/documentacao/task-doc-023-criar-glossario-do-vault.md), que registra os dois sentidos de "mock".

---

**Área:** [Arquitetura](../../../docs/00-governanca/areas/area-arquitetura.md)
