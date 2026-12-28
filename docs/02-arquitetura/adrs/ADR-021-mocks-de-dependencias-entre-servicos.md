---
tipo: adr
status: aprovado
identificador: ADR-021
decisao: aceito
area: arquitetura
atualizado_em: 2026-12-24
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - area/arquitetura
---

# ADR-021 — Mocks de dependências entre serviços

| Campo | Valor |
|---|---|
| Status | Aceito |
| Data | 2026-10-07 |
| Decisores | Tech Lead |
| Revisão | Acrescenta à versão aceita em 2026-09-23 a simulação de dependências externas ao SURA cuja integração ainda não está definida |

## Contexto

O [ADR-001](ADR-001-persistencia-por-microsservico.md) determina que cada microsserviço é o único proprietário de seu banco e que integrações entre domínios ocorrem por API. A consequência prática é que um serviço consumidor não resolve internamente o que pertence a outro domínio: ele depende de uma chamada HTTP a um serviço que pode não existir ou estar fora do ar.

Os casos são concretos. O [ADR-007](ADR-007-modelo-de-autorizacao.md) coloca a Auth API dependendo de Estrutura Organizacional para resolver autorização; o [ADR-016](ADR-016-mutacoes-colaboradores-servico-usuarios.md) faz Estrutura Organizacional depender do Serviço de Usuários; o [ADR-015](ADR-015-fotos-pelo-servico-de-arquivos.md) a faz depender do Serviço de Arquivos. Nenhum desses dois últimos módulos possui contrato.

Há também um precedente a evitar. Os mocks construídos a partir das telas do aplicativo divergiram do comportamento pretendido do backend, e a correção exigiu três ADRs: o ADR-015, sobre a URI local da foto; o [ADR-018](ADR-018-exportacao-csv-direta-localizada.md), sobre o CSV dentro de JSON; e o [ADR-020](ADR-020-catalogo-cargos-rota-propria.md), sobre a renomeação de `role`. Um mock escrito à mão tende a se tornar a especificação de fato.

Em 2026-10-07, a revisão deste ADR tratou um caso que a versão de 2026-09-23 não previa: a dependência de um serviço externo ao SURA cujo fornecedor e cuja forma de integração ainda não foram escolhidos. O [ADR-023](ADR-023-verificacao-de-conteudo-e-antimalware.md) faz o Serviço de Arquivos depender de uma varredura antimalware, e a [TASK-INFRA-006](../../09-tasks/infraestrutura/task-infra-006-definir-o-servico-de-varredura-antimalware.md) ainda vai escolher entre candidatos que não se integram da mesma forma: um deles entrega o resultado por evento do provedor de nuvem, e não por resposta HTTP. A recuperação de senha depende de um serviço de envio de e-mail, que a [TASK-INFRA-007](../../09-tasks/infraestrutura/task-infra-007-definir-o-servico-de-envio-de-e-mail.md) ainda vai escolher. Nesses casos, escrever um contrato OpenAPI de rascunho para gerar o mock fixaria uma integração HTTP antes da escolha do fornecedor e faria o mock decidir a integração em silêncio, que é o risco que este ADR existe para evitar.

## Decisão

### Vocabulário

O SURA usa dois termos distintos, porque são coisas diferentes:

| Termo                   | O que é                                                                   |
| ----------------------- | ------------------------------------------------------------------------- |
| **Mock de cliente**     | Backend simulado consumido pelo aplicativo, construído a partir das telas |
| **Mock de dependência** | Serviço dependente simulado, consumido por outro serviço                  |

Este ADR trata **apenas do mock de dependência**. Os dois termos entram no glossário do vault.

### Uso

Quando um serviço dependente não estiver desenvolvido ou estiver inoperante, o serviço consumidor usa um mock de dependência nos ambientes de desenvolvimento, com prioridade para a máquina local.

### Forma

O mock é **gerado a partir do contrato OpenAPI** do serviço dependente e servido como contêiner ao lado do consumidor, pelo **Prism**.

Não se escreve mock à mão. O contrato é o único artefato humano; o mock é subproduto. Com isso o mock herda automaticamente as convenções decididas: `camelCase` do [ADR-010](ADR-010-camel-case-contratos-publicos.md), o envelope e o HTTP 400 do [ADR-011](ADR-011-validacao-http-400-segura-e-estrita.md), o prefixo do [ADR-012](ADR-012-versionamento-publico-api-v1.md) e as respostas do [ADR-019](ADR-019-respostas-autorizacao.md).

### Simulação de falha

O contrato declara os códigos de erro previstos, mas **não declara indisponibilidade**: timeout, queda de conexão e erro de infraestrutura não são expressáveis em schema. Por isso a simulação usa duas ferramentas, cada uma no que lhe cabe:

| Ferramenta | Simula |
|---|---|
| Prism | Respostas HTTP declaradas no contrato: 400, 403, 404, 500, 503 |
| Toxiproxy | Condições de rede: latência, timeout, desconexão e limitação de banda |

O Toxiproxy fica entre o consumidor e o mock, e foi criado exatamente para esse fim. A separação é deliberada: o que está no contrato vem do contrato, e o que não está vem de um proxy que não precisa conhecê-lo.

### Dependência sem contrato

Quando o serviço dependente ainda não tiver contrato OpenAPI, o mock e o contrato nascem na **mesma entrega**. Quem precisa do mock escreve o OpenAPI de rascunho das operações consumidas, em `rascunhos/04-contratos/openapi/`, e gera o mock a partir dele.

A revisão do contrato de rascunho acontece na **revisão do próprio PR que o origina**, pela pessoa responsável pela validação em `rascunhos/`, conforme o fluxo de aprovação de `rascunhos/`. Não existe mock sem contrato escrito e revisado.

> **Desde 2026-12-24:** a pasta `rascunhos/` não existe mais. O contrato entra na `dev` com o plano, e o mock sai dele, conforme o [ADR-065 — Specs em partes e `dev` liberada pela CI](ADR-065-specs-em-partes-e-dev-liberada-pela-ci.md).

O consumidor registra essa dependência em dois lugares: na **Task** que a consumiu e no **mapa do módulo dependente**, como pendência. É o que os mapas de [Usuários](../../00-governanca/areas/modulo-usuarios.md) e de [Arquivos](../../00-governanca/areas/modulo-arquivos.md) já fazem.

### Dependência externa sem integração definida

Esta seção vale somente para um serviço **externo ao SURA** cujo fornecedor ou cuja forma de integração **ainda não esteja definida** em documento aprovado do acervo. Para essa dependência, e só para ela, a simulação no ambiente local de desenvolvimento segue regras próprias:

1. **Interface no consumidor.** O serviço consumidor depende de uma interface definida no próprio código, que expressa o que ele pede e o resultado que recebe, sem conhecer o fornecedor.
2. **Implementação simulada selecionada por configuração.** No ambiente local, a interface é atendida por uma implementação simulada, escolhida por variável de ambiente. Trocar a implementação não altera o fluxo do consumidor.
3. **Falha simulada, além do sucesso.** A implementação simulada é configurável para produzir cada resultado que o consumidor precisa tratar, inclusive os de falha, como reprovação, ausência de resposta e indisponibilidade. A Task consumidora lista esses resultados nos critérios de aceite.
4. **Limites de uso.** Valem os limites 1 e 3 desta decisão: a implementação simulada não pode ser selecionada por configuração destinada a homologação ou produção, e o resultado obtido contra ela não satisfaz sozinho um critério que dependa do serviço real.
5. **Registro.** A Task consumidora registra a dependência externa, a implementação simulada e a Task que fará a integração com o serviço real.

Quando a forma de integração for definida, a regra muda conforme essa forma:

- se a integração for por chamada HTTP, valem a forma, a simulação de falha e a regra de dependência sem contrato desta decisão, e o mock gerado do contrato substitui a implementação simulada no ambiente local;
- se a integração não for por chamada HTTP, como na entrega do resultado por evento, a implementação simulada continua restrita ao ambiente local, e a integração é verificada contra o serviço real no ambiente de desenvolvimento na nuvem.

### Limites de uso

1. **O mock não alcança homologação nem produção.** É exclusivo dos ambientes de desenvolvimento. A separação de contas do [ADR-004](ADR-004-isolamento-dos-ambientes-na-nuvem.md) não basta, porque uma configuração de mock pode acompanhar o artefato de implantação: a exclusão precisa ser explícita e verificável na entrega.
2. **O mock precisa simular falha, e não apenas sucesso.** A [seção 5.4 do HLD geral do SURA](../hld/hld-geral-sura.md#54-comunicação-entre-serviços) exige timeouts, retentativas restritas a operações idempotentes e circuit breaker. Um mock que sempre responde com sucesso não exercita nada disso.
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
- cria dependência de código sobre documentos de `rascunhos/`, que por definição não valem como decisão. O registro na Task e no mapa do módulo é o que mantém isso visível;
- permite desenvolver no ambiente local o consumidor de um serviço externo antes da escolha do fornecedor, sem fixar a integração antes dela;
- na dependência externa sem integração definida, a simulação não exercita rede, serialização, timeout nem circuit breaker. Esses comportamentos só são verificados quando a integração real for implementada, o que adia essa descoberta para a Task da integração;
- a implementação simulada é código do consumidor, e não subproduto de contrato. Ela precisa acompanhar a interface, e a exclusão de homologação e produção passa a ser verificada também nela.

## Alternativas consideradas

Sobre a forma:

- **Stub HTTP escrito à mão, versionado junto do consumidor:** rejeitada pelo risco de divergência em relação ao contrato, já observado nos mocks do aplicativo;
- **Substituto interno ao código do consumidor, ativado por configuração:** rejeitada por não exercitar rede, serialização, timeout nem circuit breaker. Continua rejeitada para dependências entre serviços do SURA e para dependências externas com integração definida; é admitida apenas na dependência externa sem integração definida, nas condições desta decisão;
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

Sobre a dependência externa sem integração definida:

- **Contrato OpenAPI de rascunho para o serviço externo, com Prism e Toxiproxy:** rejeitada por fixar uma integração HTTP antes da escolha do fornecedor, o que faria o mock decidir a integração em silêncio e ficaria errado se o fornecedor escolhido entregar o resultado por evento;
- **Simulador em contêiner escrito à mão:** rejeitada pelo mesmo motivo do stub HTTP escrito à mão, e por também fixar uma integração por rede antes da escolha;
- **Bloquear o consumidor até a escolha e a contratação do serviço:** rejeitada por paralisar o desenvolvimento de fluxos que não dependem do fornecedor, como a quarentena do ADR-023.

## Critérios de revisão

Reavaliar a escolha do Prism se o contrato passar a exigir cenários que ele não sirva a partir dos exemplos. Reavaliar a regra de contrato no mesmo PR se a revisão mostrar-se um gargalo, ou se a ordem entre decisão e implementação passar a ser invertida na prática. Reavaliar a regra da dependência externa sem integração definida se uma implementação simulada permanecer em uso depois da escolha do fornecedor sem Task de integração planejada.

## Referências

- [ADR-001 — Persistência por microsserviço](ADR-001-persistencia-por-microsservico.md), que cria a dependência por API entre domínios;
- [ADR-004 — Isolamento dos ambientes na nuvem](ADR-004-isolamento-dos-ambientes-na-nuvem.md);
- [ADR-007 — Modelo de autorização](ADR-007-modelo-de-autorizacao.md), [ADR-015 — Fotos pelo Serviço de Arquivos](ADR-015-fotos-pelo-servico-de-arquivos.md) e [ADR-016 — Mutações de colaboradores no Serviço de Usuários](ADR-016-mutacoes-colaboradores-servico-usuarios.md), dependências concretas hoje sem contrato;
- [ADR-022 — Ambiente de desenvolvimento local](ADR-022-ambiente-de-desenvolvimento-local.md), que define onde os mocks são orquestrados;
- [ADR-023 — Verificação de conteúdo e antimalware dos arquivos](ADR-023-verificacao-de-conteudo-e-antimalware.md), primeira dependência externa sem integração definida;
- [HLD geral do SURA](../hld/hld-geral-sura.md), seções 5.3, 5.4 e 12;
- [Convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md);
- [ADR-018 — Exportação CSV direta e localizada](ADR-018-exportacao-csv-direta-localizada.md) e [ADR-020 — Catálogo de cargos em rota própria](ADR-020-catalogo-cargos-rota-propria.md), precedentes de divergência entre mock e contrato;
- [TASK-DOC-023 — Criar o glossário do vault](../../09-tasks/documentacao/task-doc-023-criar-glossario-do-vault.md), que registra os dois sentidos de "mock";
- [TASK-INFRA-006 — Definir e contratar o serviço de varredura antimalware](../../09-tasks/infraestrutura/task-infra-006-definir-o-servico-de-varredura-antimalware.md) e [TASK-INFRA-007 — Definir e contratar o serviço de envio de e-mail](../../09-tasks/infraestrutura/task-infra-007-definir-o-servico-de-envio-de-e-mail.md), que escolhem os fornecedores;
- [TASK-ARQ-002 — Quarentena e verificação de conteúdo dos arquivos](../../09-tasks/backend/task-arq-002-quarentena-e-verificacao-de-conteudo.md), que aplica a seção de dependência externa sem integração definida.
