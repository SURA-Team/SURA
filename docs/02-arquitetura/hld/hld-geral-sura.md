---
tipo: hld
status: aprovado
area: arquitetura
atualizado_em: 2026-12-14
tags:
  - tipo/hld
  - status/aprovado
  - area/arquitetura
---

# HLD Geral — SURA

## Controle do documento

| Campo        | Valor                                                          |
| ------------ | -------------------------------------------------------------- |
| Documento    | High-Level Design Geral do SURA                                |
| Versão       | 0.1                                                            |
| Status       | Em revisão                                                     |
| Data         | 21/09/2026                                                     |
| Público-alvo | Equipe de desenvolvimento, arquitetura e responsáveis técnicos |

## 1. Objetivo

Este documento apresenta a arquitetura de alto nível do **SURA — Sistema Unificado Rede Andrade**. O objetivo é fornecer uma visão comum dos componentes, responsabilidades, integrações, infraestrutura e requisitos transversais do sistema.

O HLD não descreve regras de negócio, payloads de API, modelos completos de dados ou detalhes internos de implementação. Esses conteúdos devem permanecer em Feature Specs, Tasks, OpenAPI, regras de negócio e HLDs específicos de módulo.

## 2. Escopo

### Incluído

* Aplicativo mobile desenvolvido em React Native;
* Futuro aplicativo desktop;
* Entrada centralizada por gateway de API;
* Backend organizado em microsserviços Python;
* Comunicação REST síncrona;
* Comunicação em tempo real do Chat por WebSocket;
* Push para o aplicativo, por FCM e APNs, e central de notificações, conforme o [ADR-060](../adrs/ADR-060-push-do-aplicativo-por-fcm-e-apns.md);
* Autenticação própria baseada em JWT;
* Persistência em PostgreSQL;
* Redis gerenciado, para limite de requisições e cache de autorização, conforme o [ADR-009](../adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md);
* Armazenamento de arquivos em buckets privados de armazenamento de objetos;
* Execução dos serviços em contêineres gerenciados;
* Ambiente de desenvolvimento local, na máquina de quem desenvolve, com as dependências em contêiner, conforme o [ADR-022](../adrs/ADR-022-ambiente-de-desenvolvimento-local.md);
* Ambientes hospedados num provedor de nuvem, ainda em avaliação, para desenvolvimento, homologação e produção, conforme o [ADR-044](../adrs/ADR-044-provedor-de-nuvem-em-avaliacao.md);
* Segurança, auditoria, observabilidade, disponibilidade e escalabilidade em alto nível.

### Fora do escopo

* Regras específicas de cada módulo;
* Contratos completos de endpoints;
* Estrutura detalhada de tabelas;
* Layout e navegação das interfaces;
* Configuração detalhada de pipelines e infraestrutura como código;
* Dimensionamento definitivo e estimativa de custos.

## 3. Direcionadores arquiteturais

| Direcionador                          | Implicação arquitetural                                                                                   |
| ------------------------------------- | --------------------------------------------------------------------------------------------------------- |
| Uso interno com acesso pela internet  | Todo acesso exige autenticação, autorização e comunicação criptografada.                                  |
| LGPD com criticidade alta             | Aplicação de menor privilégio, rastreabilidade, proteção de dados e segregação de produção.               |
| Disponibilidade 24 horas              | Componentes produtivos sem dependência de servidor único e com recuperação automatizada quando aplicável. |
| Crescimento de 103 para 500+ usuários | Escalabilidade horizontal dos serviços e monitoramento de capacidade.                                     |
| Equipe de desenvolvimento pequena     | Preferência por serviços gerenciados e menor carga operacional.                                           |
| Múltiplos domínios funcionais         | Separação por microsserviços com responsabilidade e persistência próprias.                                |
| Evolução para novos clientes          | APIs independentes do tipo de cliente e versionadas.                                                      |

> A operação 24 horas define a janela de funcionamento esperada, mas não representa um SLA formal. Metas de disponibilidade, RTO e RPO ainda deverão ser aprovadas.

## 4. Visão de contexto

O aplicativo React Native e o futuro aplicativo desktop acessam o SURA pela internet. O tráfego passa por proteção de borda e pelo gateway de API, responsável por disponibilizar as interfaces REST e WebSocket. Os serviços de backend executam em rede privada e não são expostos diretamente aos clientes.

```mermaid
flowchart TB
    Mobile[Aplicativo React Native]
    Desktop[Futuro aplicativo desktop]
    Edge[WAF e gateway de API]
    Services[Microsserviços SURA]
    Data[(PostgreSQL, Redis e armazenamento de objetos)]

    Mobile --> Edge
    Desktop --> Edge
    Edge --> Services
    Services --> Data
```

## 5. Arquitetura lógica

### 5.1 Clientes

| Componente              | Responsabilidade                                                        |
| ----------------------- | ----------------------------------------------------------------------- |
| Aplicativo React Native | Interface principal para acesso às funcionalidades do SURA.             |
| Aplicativo desktop      | Cliente futuro que deverá consumir os mesmos contratos públicos de API. |

Os clientes não devem acessar bancos, buckets ou microsserviços diretamente. Operações de arquivo poderão utilizar URLs temporárias assinadas, emitidas pelo Serviço de Arquivos.

### 5.2 Camada de entrada

O gateway de API será o ponto público central de entrada e disponibilizará:

* API REST para operações síncronas;
* API WebSocket para comunicação em tempo real do Chat;
* Roteamento para os serviços responsáveis;
* Limites de requisição por origem — endereço IP e cliente — e proteção contra abuso;
* Integração com a validação de autenticação;
* Propagação de identificador de correlação para rastreamento.

Um WAF deverá proteger os endpoints públicos contra padrões conhecidos de ataque e tráfego indevido.

O [ADR-009](../adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md) divide os limites: o gateway de API limita o volume por origem, e a Auth API limita por identidade e por operação sensível — login, renovação e recuperação de senha —, com contadores compartilhados no Redis, conforme a [seção 6.3](#63-cache-e-limite-de-requisições).

O [ADR-012](../adrs/ADR-012-versionamento-publico-api-v1.md) define `/api/v1` como prefixo único das rotas públicas, das APIs REST internas e da API WebSocket, sem reescrita de caminho no gateway. A API WebSocket do Chat usa o mesmo prefixo no caminho da conexão, que evolui junto com as rotas REST.

### 5.3 Microsserviços

| Serviço                  | Responsabilidade de alto nível                                                                                  |
| ------------------------ | --------------------------------------------------------------------------------------------------------------- |
| Autenticação e Acessos   | Login, emissão e renovação de tokens JWT, recuperação de acesso e exposição dos papéis e permissões efetivos do usuário. |
| Usuários                 | Cadastro, consulta, atualização, situação e dados funcionais dos usuários; propriedade de perfis, permissões registradas e vínculos de acesso. |
| Estrutura Organizacional | Gestão de propriedades, setores, cargos e seus vínculos; resolução da cadeia de gestão usada nas permissões condicionais. |
| Arquivos                 | Metadados, autorização, envio, consulta e ciclo de vida dos arquivos armazenados.                               |
| Chat                     | Conversas, participantes, mensagens, histórico e atualização em tempo real.                                     |
| Gerenciamento de Tarefas | Criação, atribuição, acompanhamento, atualização e conclusão de tarefas.                                        |
| Notificações             | Caminho único dos avisos de todos os módulos: registro do aparelho, envio do push e central de notificações de cada colaborador. |

A revisão de 2026-10-02 do [ADR-007](../adrs/ADR-007-modelo-de-autorizacao.md) torna o Serviço de Usuários, por meio do braço de Perfis e Permissões, proprietário de perfis, vínculos entre perfil e permissão e vínculos entre usuário e perfil. Cada serviço declara as próprias permissões e as registra no Serviço de Usuários na implantação. A Auth API não é proprietária desses dados: consulta-os no Serviço de Usuários, mantém cache no Redis e os expõe aos demais serviços, que consultam a Auth API e nunca o Serviço de Usuários diretamente para resolver autorização. Estrutura Organizacional resolve quais registros pertencem à cadeia de gestão (`managementChain`).

O Serviço de Notificações não decide quando avisar nem quem recebe: isso é do serviço em que o fato acontece, que publica o aviso nele por API interna. Ele é o único que fala com o FCM e o APNs e o único que guarda avisos e a situação de lido, conforme o [ADR-060](../adrs/ADR-060-push-do-aplicativo-por-fcm-e-apns.md). O silêncio de conversa e os contadores de mensagens não lidas continuam no Serviço de Chat.

Cada serviço deverá:

* possuir responsabilidade funcional clara;
* publicar contrato OpenAPI para interfaces REST;
* controlar suas próprias migrações e estruturas de dados;
* impedir acesso direto de outro serviço ao seu banco;
* validar autorização conforme a operação solicitada;
* produzir logs técnicos e registros de auditoria;
* ser implantável sem exigir nova versão dos demais serviços, sempre que houver compatibilidade contratual.

### 5.4 Comunicação entre serviços

A comunicação inicial entre microsserviços será síncrona, por APIs REST internas sobre HTTPS.

Padrões mínimos:

* JSON como formato principal de troca;
* versionamento explícito sob o prefixo único `/api/v1`, o mesmo das rotas públicas, conforme o [ADR-012](../adrs/ADR-012-versionamento-publico-api-v1.md);
* timeouts obrigatórios nas chamadas;
* retentativas somente para operações seguras ou idempotentes;
* identificador de correlação propagado entre serviços;
* resposta de erro padronizada;
* circuit breaker quando uma dependência puder causar falha em cascata.

Mensageria não faz parte da arquitetura inicial. Caso surja necessidade de processamento assíncrono, desacoplamento ou grande volume de eventos, a adoção deverá ser registrada em novo ADR.

Quando um serviço não pode perder uma chamada a outro, como a publicação de um aviso no Serviço de Notificações, ele grava o pedido no próprio banco, na mesma transação da operação, e uma rotina o repete até ser aceito. O serviço de destino trata a repetição como idempotente ([ADR-060](../adrs/ADR-060-push-do-aplicativo-por-fcm-e-apns.md), item 8).

#### Mocks de dependência

O SURA distingue dois tipos de mock, conforme o [ADR-021](../adrs/ADR-021-mocks-de-dependencias-entre-servicos.md) e o [glossário](../../00-governanca/glossario.md):

| Termo | O que é |
| --- | --- |
| **Mock de cliente** | Backend simulado consumido pelo aplicativo, construído a partir das telas |
| **Mock de dependência** | Serviço dependente simulado, consumido por outro serviço |

Quando um serviço dependente ainda não estiver desenvolvido ou estiver inoperante, o serviço consumidor usa um mock de dependência nos ambientes de desenvolvimento, com prioridade para o ambiente local da [seção 8.3](#83-ambiente-de-desenvolvimento-local):

* o mock é gerado a partir do contrato OpenAPI do serviço dependente e servido em contêiner pelo Prism; não se escreve mock à mão;
* o Toxiproxy, posicionado entre o consumidor e o mock, simula latência, timeout, desconexão e limitação de banda, para exercitar os timeouts, as retentativas e o circuit breaker exigidos nesta seção;
* quando o serviço dependente ainda não tiver contrato, o contrato de rascunho das operações consumidas e o mock nascem na mesma entrega e são revisados no mesmo pull request.

Limites de uso:

* o mock de dependência não alcança homologação nem produção, e essa exclusão precisa ser explícita e verificável na entrega;
* o mock precisa simular falha, e não apenas sucesso;
* um resultado obtido contra mock não satisfaz sozinho um critério de aceite que dependa da integração com o serviço real.

### 5.5 Comunicação em tempo real

O Chat utilizará WebSocket por meio do gateway de API. O Serviço de Chat será responsável por autorizar a conexão, manter o vínculo entre usuário e sessão e distribuir novas mensagens aos participantes.

O WebSocket é só do Chat. O push e a central de notificações não passam por ele: o push sai pelo Serviço de Notificações, e o aplicativo lê a central por REST.

O contrato WebSocket deverá definir separadamente eventos, autenticação da conexão, confirmação de entrega, reconexão e tratamento de mensagens não entregues.

## 6. Dados e armazenamento

### 6.1 Dados relacionais

O PostgreSQL será disponibilizado como serviço gerenciado. Cada microsserviço possuirá um banco lógico próprio dentro da instância ou cluster correspondente ao ambiente, além de credenciais exclusivas.

Regras de propriedade dos dados:

* somente o serviço proprietário pode ler ou escrever diretamente em seu banco;
* integrações entre domínios ocorrem por API;
* não serão permitidas consultas ou chaves estrangeiras entre bancos de serviços;
* cada serviço controla suas migrações;
* dados replicados devem possuir origem e estratégia de atualização documentadas.

Em produção, o banco deverá utilizar alta disponibilidade entre zonas, criptografia em repouso, backups automatizados e restauração para um ponto no tempo. Retenção e RPO/RTO serão definidos operacionalmente antes da entrada em produção.

### 6.2 Arquivos

Os arquivos serão armazenados em buckets privados de um serviço gerenciado de armazenamento de objetos. O Serviço de Arquivos manterá os metadados e autorizações no PostgreSQL e emitirá URLs assinadas com validade curta para upload ou download.

Os buckets deverão utilizar criptografia, versionamento quando aplicável, bloqueio de acesso público e políticas de ciclo de vida. Tipos permitidos, tamanho máximo, retenção e verificação antimalware deverão ser definidos no contrato do módulo.

### 6.3 Cache e limite de requisições

O [ADR-009](../adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md) adota o Redis como armazenamento compartilhado da Auth API, em **Redis gerenciado, ou serviço compatível com o protocolo do Redis, uma instância por ambiente**, para:

* contadores de limite de requisições, incluindo o da renovação de tokens e o bloqueio por tentativas inválidas;
* cache dos dados de autorização resolvidos pela Auth API, conforme o [ADR-007](../adrs/ADR-007-modelo-de-autorizacao.md).

Regras de uso:

* o Redis **não é fonte de verdade**: sessões, tokens e bloqueios persistentes permanecem no PostgreSQL, conforme o [ADR-001](../adrs/ADR-001-persistencia-por-microsservico.md); a auditoria segue a [seção 9](#9-observabilidade-e-auditoria), conforme o [ADR-008](../adrs/ADR-008-retencao-e-integridade-da-auditoria.md);
* instâncias de ambientes distintos não compartilham dado nem credencial, conforme o [ADR-004](../adrs/ADR-004-isolamento-dos-ambientes-na-nuvem.md);
* a indisponibilidade do Redis segue o modo *fail closed*: a operação protegida por limite ou dependente de autorização é impedida com HTTP 503, e nunca resulta em acesso concedido por omissão;
* mudança de papel, permissão ou vínculo invalida imediatamente a entrada de cache de todos os usuários afetados.

Indisponível, o Redis interrompe o login e toda operação autorizada. Por isso ele é tratado como dependência crítica no monitoramento da [seção 9](#9-observabilidade-e-auditoria).

## 7. Segurança e LGPD

* Todo tráfego externo e interno deve utilizar TLS;
* O serviço próprio de autenticação emitirá access tokens JWT de curta duração e refresh tokens controlados pelo servidor;
* O access token é assinado em RS256: somente a Auth API detém a chave privada, mantida no gerenciador de segredos, e publica a chave pública para que os demais serviços verifiquem o token sem segredo compartilhado. A rotação publica um novo par, com as duas chaves públicas válidas durante a transição, conforme o [ADR-005](../adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md);
* A autorização deverá considerar perfis, permissões e escopo da operação;
* Segredos e credenciais deverão permanecer no gerenciador de segredos, com rotação planejada a cada 90 dias;
* Dados e backups deverão utilizar criptografia em repouso;
* Serviços e pessoas receberão somente as permissões necessárias;
* Dados pessoais não devem ser gravados desnecessariamente em logs;
* Eventos críticos deverão registrar usuário, ação, recurso, resultado, data/hora e identificador de correlação;
* Logs e trilhas de auditoria deverão ter retenção e acesso controlados;
* A exclusão ou anonimização de dados deverá respeitar obrigações legais e regras de retenção.

A validação do JWT na entrada não elimina a validação de autorização dentro de cada serviço.

## 8. Arquitetura de implantação

### 8.1 Organização na nuvem

O provedor de nuvem ainda está em avaliação, conforme o [ADR-044 — Provedor de nuvem em avaliação](../adrs/ADR-044-provedor-de-nuvem-em-avaliacao.md). Esta seção descreve as capacidades exigidas, e não os produtos.

* **Conta de produção:** exclusiva para recursos e dados produtivos;
* **Conta de não produção:** contém desenvolvimento e homologação, com redes privadas, bancos, buckets, segredos e permissões separados;
* **Região principal:** no Brasil, definida com o provedor;
* **Rede:** componentes públicos limitados à borda; microsserviços e bancos em sub-redes privadas;
* **Imagens:** armazenadas num registro privado de imagens;
* **Execução:** um serviço de contêineres gerenciados para cada microsserviço;
* **Entrada privada:** integração do gateway de API com balanceamento interno e com os serviços;
* **Banco:** PostgreSQL gerenciado por ambiente;
* **Cache e limite de requisições:** Redis gerenciado, uma instância por ambiente, conforme a [seção 6.3](#63-cache-e-limite-de-requisições);
* **Arquivos:** buckets independentes por ambiente.

```mermaid
flowchart TB
    Internet[Clientes na internet]
    Gateway[WAF e gateway de API]
    LB[Integração privada e balanceamento]
    Run[Serviços em contêineres gerenciados]
    Storage[(PostgreSQL gerenciado e armazenamento de objetos)]
    Cache[(Redis gerenciado)]

    Internet --> Gateway
    Gateway --> LB
    LB --> Run
    Run --> Storage
    Run --> Cache
```

### 8.2 Entrega

Cada serviço deverá possuir pipeline independente para:

1. executar análise estática e testes;
2. construir uma imagem Docker versionada;
3. publicar a imagem no registro privado de imagens;
4. implantar no ambiente autorizado;
5. executar verificações de saúde;
6. permitir rollback para uma versão estável.

A promoção entre desenvolvimento, homologação e produção deverá utilizar o mesmo artefato versionado, mediante aprovações compatíveis com o ambiente.

### 8.3 Ambiente de desenvolvimento local

Além dos ambientes hospedados na nuvem, o SURA possui um ambiente de desenvolvimento local, definido pelo [ADR-022](../adrs/ADR-022-ambiente-de-desenvolvimento-local.md). O backend é executado na máquina de quem desenvolve, e todas as suas dependências sobem em contêiner na mesma máquina:

| Dependência | Ambiente local |
| --- | --- |
| PostgreSQL | Contêiner com uma instância, um banco lógico por serviço e credenciais distintas, espelhando o [ADR-001](../adrs/ADR-001-persistencia-por-microsservico.md) |
| Redis | Contêiner, no lugar do Redis gerenciado |
| Armazenamento de objetos | Contêiner compatível com a API do S3 |
| Segredos | Arquivo local de configuração não versionado, acompanhado de arquivo de exemplo versionado sem valores reais |
| Dependências entre serviços | Prism e Toxiproxy, conforme a [seção 5.4](#54-comunicação-entre-serviços) e o [ADR-021](../adrs/ADR-021-mocks-de-dependencias-entre-servicos.md) |

O ambiente funciona sem conexão. Nenhuma estação de trabalho recebe credencial do provedor de nuvem nem acessa recursos das contas de produção ou de não produção, e dado pessoal de produção não entra no ambiente local.

O ambiente local é fiel na topologia de dados, nos contratos, no envelope de resposta e no comportamento de falha, mas não é idêntico ao ambiente na nuvem. Ele **não reproduz**:

| Componente | O que não é reproduzido localmente |
| --- | --- |
| Armazenamento de objetos | Retenção imutável e políticas de ciclo de vida |
| Segredos | Rotação de segredos do gerenciador de segredos |
| Rede | Política de rede: rede privada, sub-redes privadas e controle de acesso do provedor |
| Cache | Escala do Redis gerenciado |

O que depende desses itens, como a retenção imutável do [ADR-008](../adrs/ADR-008-retencao-e-integridade-da-auditoria.md), é verificado no ambiente de desenvolvimento na nuvem, e não localmente.

## 9. Observabilidade e auditoria

### Logs

* Logs estruturados em JSON;
* Centralização num serviço de logs gerenciado;
* Identificador de correlação em requisições e integrações;
* Arquivamento em armazenamento de objetos conforme as categorias de retenção abaixo;
* Proibição de senhas, tokens completos e dados pessoais desnecessários.

### Retenção e integridade

O [ADR-008](../adrs/ADR-008-retencao-e-integridade-da-auditoria.md) define quatro categorias de registro:

| Categoria | Conteúdo | Retenção | Destino |
| --- | --- | --- | --- |
| Segurança | Login, falha de autenticação, sessão, renovação, autorização negada | 5 anos | Serviço de logs para consulta operacional e arquivamento com retenção imutável |
| Alterações de cadastro | Criação, edição, movimentação e inativação de registros | 5 anos | Serviço de logs para consulta operacional e arquivamento com retenção imutável |
| Acesso excepcional a arquivos | Acesso de emergência do `admin` às pastas e acesso individual a pasta ou arquivo ([ADR-054](../adrs/ADR-054-modelo-de-acesso-as-pastas-de-arquivos.md)) | 5 anos | Serviço de logs para consulta operacional e arquivamento com retenção imutável |
| Log técnico | Registro de aplicação e infraestrutura sem valor probatório | 90 dias | Somente o serviço de logs, sem arquivamento |

* O arquivamento de longo prazo usa armazenamento de objetos com **retenção imutável (WORM)**: nenhuma identidade, inclusive a conta administrativa, pode apagar ou sobrescrever o objeto antes do término do prazo. Versionamento sozinho não atende a essa exigência;
* uma rotina exporta os registros do serviço de logs para o armazenamento de objetos e verifica a gravação do objeto antes de a retenção curta expirar;
* completado o prazo, os registros são eliminados, salvo preservação formal, registrada e com responsável identificado, determinada por investigação em curso ou por obrigação legal;
* o prazo de cinco anos fica sujeito à validação jurídica e à política corporativa da Rede Andrade, que podem ajustá-lo;
* a consulta à auditoria exige permissão específica, distinta das permissões de operação, e toda consulta ou exportação de auditoria gera, ela própria, um evento de auditoria;
* senha, token bruto, código de recuperação e `resetToken` nunca são gravados, em nenhuma categoria; identificador de usuário e endereço IP são mantidos e tratados como dado pessoal para efeito da LGPD.

### Métricas e alertas

Deverão ser monitorados, no mínimo:

* disponibilidade e latência das APIs;
* taxas de respostas HTTP 4xx e 5xx;
* uso de CPU e memória dos serviços;
* quantidade de instâncias em execução de cada serviço;
* conexões e utilização do PostgreSQL;
* disponibilidade do Redis, dependência crítica da Auth API conforme o ADR-009;
* falhas de autenticação;
* conexões e erros do WebSocket;
* falhas de upload ou download;
* expiração de certificados e segredos.

### Auditoria

Cada domínio é responsável por gerar seus eventos funcionais de auditoria. A visualização consolidada poderá ser implementada posteriormente, sem permitir que sua indisponibilidade interrompa operações essenciais do sistema.

## 10. Disponibilidade, continuidade e escalabilidade

* A aplicação deverá operar 24 horas por dia;
* Serviços produtivos críticos deverão executar com mais de uma instância distribuída entre zonas de disponibilidade;
* Os serviços poderão escalar horizontalmente conforme métricas de carga;
* O banco produtivo deverá utilizar alta disponibilidade entre zonas;
* Health checks deverão remover instâncias não saudáveis do tráfego;
* Backups e restaurações deverão ser testados periodicamente;
* A arquitetura deverá suportar inicialmente 500 usuários sem alteração estrutural;
* Testes de carga deverão validar o dimensionamento antes da produção.

As metas formais de SLA, RTO e RPO deverão ser definidas antes da homologação final da infraestrutura produtiva.

## 11. Decisões arquiteturais relacionadas

| ADR                                                              | Assunto                                                                          | Status   |
| ---------------------------------------------------------------- | ------------------------------------------------------------------------------- | -------- |
| [ADR-001](../adrs/ADR-001-persistencia-por-microsservico.md)      | Persistência lógica independente por microsserviço em PostgreSQL gerenciado | Aceito |
| [ADR-002](../adrs/ADR-002-execucao-dos-microsservicos-em-conteineres-gerenciados.md) | Execução dos microsserviços em contêineres gerenciados | Aceito |
| [ADR-003](../adrs/ADR-003-armazenamento-de-arquivos-em-buckets-privados.md) | Armazenamento de arquivos em buckets privados | Aceito |
| [ADR-004](../adrs/ADR-004-isolamento-dos-ambientes-na-nuvem.md)       | Isolamento de produção em conta exclusiva | Aceito |
| [ADR-005](../adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) | Ciclo de vida, conteúdo, rotação e revogação de tokens e sessões                 | Aceito |
| [ADR-006](../adrs/ADR-006-protecao-e-armazenamento-de-senhas.md) | Proteção e armazenamento de senhas                                                | Aceito |
| [ADR-007](../adrs/ADR-007-modelo-de-autorizacao.md)              | Modelo de autorização e propriedade de perfis e permissões                       | Aceito |
| [ADR-008](../adrs/ADR-008-retencao-e-integridade-da-auditoria.md) | Retenção, acesso e integridade dos registros de auditoria                        | Aceito |
| [ADR-009](../adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md) | Redis para limite de requisições e cache de autorização          | Aceito |
| [ADR-010](../adrs/ADR-010-camel-case-contratos-publicos.md)      | `camelCase` em todo JSON do SURA: contratos públicos, APIs internas e eventos de auditoria | Aceito |
| [ADR-011](../adrs/ADR-011-validacao-http-400-segura-e-estrita.md) | Falhas de validação em HTTP 400, sem eco da entrada e com rejeição de campos desconhecidos | Aceito |
| [ADR-012](../adrs/ADR-012-versionamento-publico-api-v1.md)       | Prefixo único `/api/v1` nas rotas públicas, nas APIs REST internas e na API WebSocket | Aceito |
| [ADR-013](../adrs/ADR-013-identidade-e-papeis-na-autenticacao.md) | Objeto único de usuário autenticado e vocabulário estável de papéis            | Aceito |
| [ADR-014](../adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md) | Recuperação de senha com código de seis dígitos e `resetToken` intermediário | Aceito |
| [ADR-015](../adrs/ADR-015-fotos-pelo-servico-de-arquivos.md)     | Fotos enviadas ao Serviço de Arquivos e referenciadas por `photoFileId`         | Aceito |
| [ADR-016](../adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md) | Movimentação e inativação de colaboradores no Serviço de Usuários          | Aceito |
| [ADR-017](../adrs/ADR-017-presenca-e-vinculo-setores.md)         | Presença multivalorada do setor e substituição atômica dos vínculos             | Aceito |
| [ADR-018](../adrs/ADR-018-exportacao-csv-direta-localizada.md)   | Exportação em `text/csv` direta e localizada em português do Brasil             | Aceito |
| [ADR-019](../adrs/ADR-019-respostas-autorizacao.md)              | Envelope padrão para permissões e HTTP 403 com `FORBIDDEN`                      | Aceito |
| [ADR-020](../adrs/ADR-020-catalogo-cargos-rota-propria.md)       | Catálogo de cargos exposto em rota própria                                       | Aceito |
| [ADR-021](../adrs/ADR-021-mocks-de-dependencias-entre-servicos.md) | Mocks de dependências entre serviços gerados a partir do contrato OpenAPI | Aceito |
| [ADR-022](../adrs/ADR-022-ambiente-de-desenvolvimento-local.md) | Ambiente de desenvolvimento local com dependências em contêiner | Aceito |
| [ADR-044](../adrs/ADR-044-provedor-de-nuvem-em-avaliacao.md) | Provedor de nuvem em avaliação; infraestrutura descrita por capacidade | Aceito |
| [ADR-060](../adrs/ADR-060-push-do-aplicativo-por-fcm-e-apns.md) | Push por FCM e APNs e central de avisos, no Serviço de Notificações | Aceito |

Os ADRs `ADR-010` a `ADR-020` foram derivados da revisão do contrato de API do SURA e alcançam também os módulos de Estrutura Organizacional, Usuários e Arquivos. Estrutura Organizacional possui regras de negócio, casos de uso e matriz de permissões, mas nenhum dos três módulos possui Overview ou HLD em `docs/03-modulos/`.

A arquitetura interna do serviço de Autenticação e Acessos está detalhada no [HLD do módulo de Autenticação e Acessos](../../03-modulos/autenticacao-e-acessos/hld-do-modulo.md).

Os assuntos cuja decisão permanece `PENDENTE` não constituem definição arquitetural. Quando um ADR for aceito, rejeitado ou substituído, as seções relacionadas deverão ser revisadas.

## 12. Pendências para evolução

* Implementar e propagar as decisões dos ADRs aceitos nos documentos e componentes afetados;
* Aplicar o ciclo de vida, a rotação, a revogação e a assinatura RS256 definidos no ADR-005;
* Definir SLA, RTO e RPO;
* Definir retenção, acesso e integridade de bancos e arquivos;
* Definir limites e segurança específicos dos arquivos;
* Dimensionar os recursos após testes de carga;
* Elaborar contratos OpenAPI e WebSocket;
* Definir infraestrutura como código e estratégia completa de CI/CD;
* Criar HLDs específicos somente para módulos cuja arquitetura interna exija detalhamento adicional;
* Revisar e aprovar as [convenções dos contratos OpenAPI](../../04-contratos/openapi/README.md) para Autenticação e Acessos e Estrutura Organizacional, e elaborar os contratos de Usuários, Arquivos, Chat e Gerenciamento de Tarefas;
* Propagar aos clientes a distinção entre `papel de autorização` (`role`) e `cargo` (`jobTitle`), decidida no ADR-020;
* Criar o Overview e o HLD dos módulos de Estrutura Organizacional, Usuários e Arquivos, alcançados pelos ADRs `ADR-015` a `ADR-018` e `ADR-020`;
* Aplicar aos contratos as decisões dos ADRs `ADR-007`, `ADR-013` e `ADR-019` sobre papéis e permissões;

## 13. Critérios para aprovação do HLD

* [x] Os limites e responsáveis dos microsserviços foram validados;
* [x] Os ADRs relacionados foram aprovados ou substituídos;
* [x] O fluxo de autenticação e autorização foi validado pela equipe;
* [x] A separação entre REST e WebSocket foi validada;
* [x] Os requisitos de LGPD e auditoria foram revisados;
* [x] O documento foi aceito como referência de arquitetura geral do SURA.