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

| Campo     | Valor          |
| --------- | -------------- |
| Status    | Proposto       |
| Data      | 2026-09-23     |
| Decisores | Eduardo Kipper |


> **PENDENTE:** este documento está em `rascunhos/` e não vale como decisão. O destino pretendido é `docs/02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md`.

## Contexto

O [ADR-001](../../../docs/02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md) determina que cada microsserviço é o único proprietário de seu banco e que integrações entre domínios ocorrem por API. Consultas e chaves estrangeiras entre bancos de serviços não são permitidas.

A consequência prática é que um serviço consumidor não consegue mais resolver internamente o que pertence a outro domínio: ele depende de uma chamada HTTP a um serviço que pode ainda não existir ou estar fora do ar. O caso já é concreto — o [ADR-016](../../../docs/02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md) atribui ao Serviço de Usuários a movimentação e a inativação de colaboradores, de modo que Estrutura Organizacional depende de um serviço ainda não desenvolvido.

Dos seis microsserviços previstos na [seção 5.3 do HLD geral do SURA](../../../docs/02-arquitetura/hld/hld-geral-sura.md#53-microsserviços), apenas Autenticação e Acessos e Estrutura Organizacional possuem contrato OpenAPI. Usuários, Arquivos, Chat e Gerenciamento de Tarefas não possuem, conforme a [seção 12 do HLD geral do SURA](../../../docs/02-arquitetura/hld/hld-geral-sura.md#12-pendências-para-evolução). São justamente os serviços com maior chance de serem a dependência ausente.

O repositório também não documenta ambiente de desenvolvimento local. Quando os documentos citam "ambiente de desenvolvimento", referem-se ao ambiente hospedado na conta de não produção descrita pelo [ADR-004](../../../docs/02-arquitetura/adrs/ADR-004-isolamento-dos-ambientes-aws.md) e pela [seção 8.1 do HLD geral do SURA](../../../docs/02-arquitetura/hld/hld-geral-sura.md#81-organização-na-aws), não à máquina de quem desenvolve.

Há ainda um precedente relevante. Os mocks construídos a partir das telas do aplicativo divergiram do comportamento pretendido do backend, e a correção exigiu três ADRs: o [ADR-015](../../../docs/02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md), sobre a URI local da foto; o [ADR-018](../../../docs/02-arquitetura/adrs/ADR-018-exportacao-csv-direta-localizada.md), sobre o CSV devolvido dentro de JSON; e o [ADR-020](../../../docs/02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md), sobre a renomeação de `role` para `jobTitle`. Um mock escrito à mão tende a se tornar a especificação de fato.

## Decisão

### Decisão proposta

**Uso do mock**

Quando um serviço dependente não estiver desenvolvido ou estiver inoperante, o serviço consumidor deve usar um mock dessa dependência nos ambientes de desenvolvimento, com prioridade para a máquina local.

**Forma do mock**

O mock é **gerado a partir do contrato OpenAPI** do serviço dependente e servido como contêiner ao lado do serviço consumidor, tanto na máquina local quanto no ambiente de desenvolvimento.

Não se escreve mock à mão. O contrato permanece a fonte única, e o mock não pode divergir dele porque é derivado dele. Como consequência, o mock herda automaticamente as convenções já decididas: `camelCase` do [ADR-010](../../../docs/02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md), o envelope e o HTTP 400 de validação do [ADR-011](../../../docs/02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md), o prefixo do [ADR-012](../../../docs/02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md) e as respostas de autorização do [ADR-019](../../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md).

**Dependência sem contrato**

Quando o serviço dependente ainda não tiver contrato OpenAPI, o mock e o contrato correspondente nascem na **mesma entrega**. Quem precisa do mock escreve o OpenAPI de rascunho das operações consumidas, em `rascunhos/04-contratos/openapi/`, e gera o mock a partir dele.

O desenvolvimento do consumidor não fica bloqueado, mas nenhum mock existe sem um contrato escrito que o origine. O contrato de rascunho segue o fluxo de validação humana descrito em [Rascunhos](../../README.md) e não vale como decisão enquanto não for aprovado.

**Limites de uso**

1. **O mock não alcança homologação nem produção.** Ele é exclusivo dos ambientes de desenvolvimento. A separação de contas do ADR-004 não basta, porque uma configuração de mock pode acompanhar o artefato de implantação; a exclusão precisa ser explícita na configuração e verificável na entrega.
2. **O mock precisa simular falha, e não apenas sucesso.** A [seção 5.4 do HLD geral do SURA](../../../docs/02-arquitetura/hld/hld-geral-sura.md#54-comunicação-entre-serviços) exige timeouts obrigatórios, retentativas restritas a operações seguras ou idempotentes e circuit breaker. Um mock que sempre responde com sucesso não exercita nenhum desses mecanismos, e o consumidor parece pronto até a primeira indisponibilidade real.
3. **O mock não satisfaz critério de aceite sozinho.** Uma Task cujo comportamento dependa de outro serviço deve distinguir o que é verificável contra mock do que exige o serviço real. "Funciona com o mock" não demonstra integração e não atende à exigência de critério objetivo e verificável do [Guia para agentes de IA](../../../docs/00-governanca/guia-para-agentes-de-ia.md).

### Itens ainda não decididos


> **PENDENTE:** definir como o mock gerado do contrato atende ao limite 2. O OpenAPI declara os códigos de erro previstos, mas não declara indisponibilidade: timeout, queda de conexão e erro de infraestrutura não são expressáveis no schema. Definir o mecanismo de injeção de falha e se ele fica no gerador, em um proxy à frente do mock ou na configuração do cliente HTTP do consumidor.

> **PENDENTE:** escolher a ferramenta de geração do mock a partir do OpenAPI e registrar seus limites. A decisão fixa a origem — o contrato —, não o software.

> **PENDENTE:** definir como o mock é orquestrado na máquina local, o que depende do ambiente de desenvolvimento local, hoje não documentado em nenhum ponto do acervo e ausente inclusive da lista de pendências do HLD geral.

> **PENDENTE:** definir quem revisa o OpenAPI de rascunho que nasce junto do mock e em qual prazo. Sem revisão, a decisão de contrato permanece de fato com quem implementou o consumidor, o que inverte a ordem entre decisão e implementação.

> **PENDENTE:** definir como o consumidor registra que dependeu de um contrato ainda não aprovado. Pela governança, um documento de `rascunhos/` não vale como contrato; ainda assim, o código gerado a partir dele passa a existir. Definir se isso vira pendência na Task, no mapa do módulo ou em ambos.

> **PENDENTE:** nomear separadamente os dois sentidos de "mock" usados no repositório. Os ADR-015, ADR-018 e ADR-020 empregam o termo para o mock do backend consumido pelo aplicativo; este ADR o emprega para o mock de um serviço dependente consumido por outro serviço. São eixos diferentes com a mesma palavra, e a ambiguidade atrapalha principalmente quem está começando.

## Consequências

### Positivas

- Elimina a classe de erro observada nos ADR-015, ADR-018 e ADR-020: como o mock é derivado, não existe divergência entre mock e contrato;
- torna o contrato o único artefato escrito por pessoas, reduzindo o trabalho duplicado de manter mock e schema em acordo;
- permite desenvolver um consumidor antes de o serviço dependente existir, sem que o mock decida o contrato silenciosamente;
- exercita a integração por HTTP real — serialização, status e envelope —, o que um substituto interno ao código do consumidor não faria;
- torna o acoplamento visível: para mockar uma dependência é preciso primeiro declará-la em um contrato.

### Negativas e riscos

- Exige que exista um OpenAPI antes de qualquer mock, o que adiciona uma etapa ao início do trabalho do consumidor;
- a simulação de indisponibilidade não é resolvida pelo contrato e depende de mecanismo adicional ainda não definido;
- um mock gerado responde pelos exemplos do contrato, que podem não cobrir os dados necessários a um cenário específico;
- acrescenta contêineres ao ambiente local, com custo de memória e de tempo de inicialização proporcional ao número de dependências;
- cria dependência de código sobre documentos de `rascunhos/`, que por definição não valem como decisão.

## Alternativas consideradas

Para a forma do mock:

- **Stub HTTP escrito à mão, versionado junto do consumidor:** rejeitada pelo risco de divergência em relação ao contrato, já observado nos mocks do aplicativo;
- **Substituto interno ao código do consumidor, ativado por configuração:** rejeitada por não exercitar rede, serialização, timeout nem circuit breaker, contrariando o limite 2;
- **Mock central hospedado no ambiente de desenvolvimento da conta de não produção:** rejeitada por exigir infraestrutura, não funcionar sem conexão e não atender à prioridade dada ao ambiente local.

Para a dependência sem contrato:

- **Escrever primeiro um contrato mínimo, revisado antes do mock:** preserva melhor a ordem entre decisão e implementação, mas foi preterida por atrasar o início do trabalho do consumidor;
- **Permitir mock livre, registrando cada suposição como `PENDENTE`:** rejeitada por reproduzir o padrão em que o mock se torna o contrato de fato e a correção custa um ADR;
- **Bloquear o consumidor até haver contrato aprovado:** rejeitada por paralisar hoje todo trabalho que dependa de Usuários, Arquivos, Chat e Gerenciamento de Tarefas.

## Referências

- [ADR-001 — Persistência por microsserviço](../../../docs/02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md), que cria a dependência por API entre domínios;
- [ADR-004 — Isolamento dos ambientes AWS](../../../docs/02-arquitetura/adrs/ADR-004-isolamento-dos-ambientes-aws.md);
- [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../../docs/02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md), caso concreto de dependência ainda não desenvolvida;
- [HLD geral do SURA](../../../docs/02-arquitetura/hld/hld-geral-sura.md), seções 5.3, 5.4, 8.1 e 12;
- [Convenções dos contratos OpenAPI](../../../docs/04-contratos/openapi/README.md);
- [ADR-010 — camelCase nos contratos públicos](../../../docs/02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md), [ADR-011 — Validação HTTP 400 segura e estrita](../../../docs/02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md), [ADR-012 — Versionamento público em /api/v1](../../../docs/02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md) e [ADR-019 — Respostas e erros de autorização](../../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md), convenções herdadas pelo mock;
- [ADR-015 — Fotos pelo Serviço de Arquivos](../../../docs/02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md), [ADR-018 — Exportação CSV direta e localizada](../../../docs/02-arquitetura/adrs/ADR-018-exportacao-csv-direta-localizada.md) e [ADR-020 — Catálogo de cargos em rota própria](../../../docs/02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md), precedentes de divergência entre mock e contrato.

---

**Área:** [Arquitetura](../../../docs/00-governanca/areas/area-arquitetura.md)
