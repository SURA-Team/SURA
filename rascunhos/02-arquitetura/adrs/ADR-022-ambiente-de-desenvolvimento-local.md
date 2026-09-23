---
tipo: adr
status: rascunho
identificador: ADR-022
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

# ADR-022 — Ambiente de desenvolvimento local

| Campo | Valor |
|---|---|
| Status | Proposto |
| Data | 2026-09-23 |
| Decisores | Eduardo Kipper |

## Contexto

O repositório não documenta ambiente de desenvolvimento local em lugar nenhum. Quando os documentos citam "ambiente de desenvolvimento", referem-se ao ambiente hospedado na conta de não produção descrita pelo [ADR-004](../../../docs/02-arquitetura/adrs/ADR-004-isolamento-dos-ambientes-aws.md) e pela [seção 8.1 do HLD geral do SURA](../../../docs/02-arquitetura/hld/hld-geral-sura.md#81-organização-na-aws), não à máquina de quem desenvolve.

A lacuna deixou de ser teórica. O [ADR-021](ADR-021-mocks-de-dependencias-entre-servicos.md) dá prioridade ao ambiente local para os mocks de dependência, o [ADR-009](../../../docs/02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md) torna o Redis dependência crítica da Auth API, e o [ADR-015](../../../docs/02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md) introduz URLs assinadas de S3 no caminho do cadastro. Sem uma definição, cada pessoa monta o ambiente de um jeito.

## Decisão

### Tudo em contêiner local

O backend é executado na máquina de quem desenvolve, e **todas as suas dependências sobem em contêiner na mesma máquina**:

| Dependência | Ambiente local |
|---|---|
| PostgreSQL | Contêiner, com um banco lógico por serviço |
| Redis | Contêiner, no lugar do ElastiCache Serverless |
| Armazenamento de objetos | Contêiner compatível com a API do S3 |
| Segredos | Arquivo local de configuração, não versionado |
| Dependências entre serviços | Prism e Toxiproxy, conforme o ADR-021 |

Nenhuma estação de trabalho recebe credencial da AWS nem acessa recursos das contas de produção ou de não produção. O ambiente funciona **sem conexão**.

### Espelhamento da topologia

O PostgreSQL local reproduz o desenho do [ADR-001](../../../docs/02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md): **uma instância, um banco lógico por serviço, credenciais distintas**.

Isso não é detalhe de conveniência. Com bancos lógicos separados, uma consulta entre domínios falha na máquina de quem a escreveu, e não em homologação. A regra que proíbe `JOIN` entre serviços passa a se autofiscalizar.

### Segredos

O AWS Secrets Manager não tem substituto local. As credenciais do ambiente local vivem em arquivo de configuração não versionado, com um arquivo de exemplo versionado listando as chaves esperadas e **nenhum valor real**.

Valores do ambiente local são de desenvolvimento e não têm relação com os das contas AWS. Dado pessoal de produção não entra no ambiente local, conforme o ADR-004.

### Paridade

O ambiente local é fiel onde importa — topologia de dados, contratos, envelope e comportamento de falha — e **não é idêntico** à AWS. As diferenças conhecidas:

| Componente | Diferença |
|---|---|
| Redis | Contêiner comum, sem o comportamento de escala do ElastiCache Serverless |
| Armazenamento de objetos | Compatível com a API do S3, sem Object Lock nem políticas de ciclo de vida |
| Segredos | Arquivo local, sem rotação |
| Rede | Sem VPC, sem sub-redes privadas e sem IAM |

O que depende dessas diferenças — Object Lock do [ADR-008](../../../docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md), rotação de segredos, política de rede — é verificado no ambiente de desenvolvimento da AWS, e não localmente.

## Consequências

- Quem desenvolve sobe o ambiente inteiro sem depender de rede, de credencial ou de recurso compartilhado, e ninguém derruba o trabalho de outra pessoa;
- evita definir acesso de estações de trabalho às contas AWS, que o ADR-004 não previa como ponto de acesso;
- custo zero de nuvem para desenvolvimento;
- em troca, o ambiente local passa a ter muitos contêineres: os bancos, o cache, o armazenamento de objetos e, por dependência mockada, um Prism e um Toxiproxy. A inicialização deixa de ser instantânea e o consumo de memória é relevante;
- o que só existe na AWS não é testável localmente, e precisa de um ciclo mais lento no ambiente de desenvolvimento;
- o arquivo de exemplo versionado passa a ser o registro de quais segredos cada serviço espera, e desatualizá-lo quebra o ambiente de quem chega depois;
- a separação em bancos lógicos locais transforma a violação do ADR-001 em erro imediato, e é o principal ganho de qualidade desta decisão;
- a definição de infraestrutura como código, que o HLD geral registra como evolução, continua sendo necessária para o ambiente da AWS: esta decisão não a substitui.

## Alternativas consideradas

- **PostgreSQL e Redis locais, com S3 e Secrets Manager reais na conta de não produção:** testaria o armazenamento como ele é, e foi rejeitada por exigir credencial AWS na máquina de cada pessoa, sem regra definida pelo ADR-004;
- **Rodar apenas o código localmente, consumindo banco, cache e arquivos do ambiente de desenvolvimento na AWS:** dá paridade máxima, e foi rejeitada porque uma migração aplicada por alguém derruba o trabalho de todos os outros;
- **Uma pilha remota por pessoa na conta de não produção:** oferece isolamento e paridade ao mesmo tempo, e foi rejeitada pelo custo multiplicado por pessoa e pela dependência de infraestrutura como código, ainda inexistente;
- **Banco único local compartilhado por todos os serviços:** rejeitada por não reproduzir o ADR-001 e por permitir que uma consulta entre domínios funcione localmente e quebre depois.

## Critérios de revisão

Reavaliar quando existir infraestrutura como código, que torna a pilha remota por pessoa viável a um custo previsível. Reavaliar o armazenamento de objetos local se o comportamento de URLs assinadas divergir do S3 a ponto de produzir falso positivo.

## Referências

- [ADR-001 — Persistência por microsserviço](../../../docs/02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md);
- [ADR-002 — Execução dos microsserviços no ECS com Fargate](../../../docs/02-arquitetura/adrs/ADR-002-execucao-dos-microsservicos-no-ecs-com-fargate.md), que define a imagem Docker também usada localmente;
- [ADR-003 — Armazenamento de arquivos no Amazon S3](../../../docs/02-arquitetura/adrs/ADR-003-armazenamento-de-arquivos-no-amazon-s3.md);
- [ADR-004 — Isolamento dos ambientes AWS](../../../docs/02-arquitetura/adrs/ADR-004-isolamento-dos-ambientes-aws.md);
- [ADR-008 — Retenção e integridade da auditoria](../../../docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md);
- [ADR-009 — Redis para limite de requisições e cache](../../../docs/02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md);
- [ADR-015 — Fotos pelo Serviço de Arquivos](../../../docs/02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md);
- [ADR-021 — Mocks de dependências entre serviços](ADR-021-mocks-de-dependencias-entre-servicos.md);
- [HLD geral do SURA](../../../docs/02-arquitetura/hld/hld-geral-sura.md), seções 8.1, 8.2 e 12.

---

**Área:** [Arquitetura](../../../docs/00-governanca/areas/area-arquitetura.md)
