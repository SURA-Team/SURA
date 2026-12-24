<!--
Relatório de impacto da sincronização
- Versão: 6.3.0 → 7.0.0 (MAJOR), pelo ADR-065 — Specs em partes e `dev` liberada pela CI.
- Princípios alterados: I (spec só para o que muda o sistema, em partes com um PR cada), II (o contrato entra na `dev` com o plano), VI (a CI libera a `dev`; a homologação é pela jornada do grupo) e VII (telas depois do plano, conferidas por peça).
- Seções alteradas: Fluxo de desenvolvimento e Governança.
- Modelos afetados: spec, plano e tarefas, em `.specify/templates/overrides/`.
- Pendências: nenhuma. As versões anteriores deste relatório ficam no histórico do Git.
-->

# Constituição do SURA

O SURA — Sistema Unificado Rede Andrade — é o sistema interno da Rede Andrade para pessoas, estrutura organizacional, arquivos, comunicação e tarefas. É usado pela internet, mediante autenticação, por um aplicativo React Native, e o backend é feito de microsserviços Python atrás de um gateway de API, na nuvem. Trata dados pessoais de colaboradores, com criticidade alta para a LGPD, e funciona 24 horas. A arquitetura está no [HLD geral do SURA](../../docs/02-arquitetura/hld/hld-geral-sura.md).

Esta constituição é a fonte dos **princípios de engenharia** do SURA. As regras de **processo** — quando precisa de spec, quem decide, tarefas, branches e pull requests — ficam só no [AGENTS.md](../../AGENTS.md). Os termos MUST, MUST NOT, SHOULD e MAY marcam o que é obrigatório, proibido, recomendado e permitido.

## Princípios

### I. Spec primeiro

- Funcionalidade ou tela nova, e mudança em contrato, dado salvo ou permissão, MUST começar por uma spec em `specs/NNN-nome/`. Ajuste no que já existe, sem nada disso, MAY ir direto, conforme "Quando precisa de spec" no `AGENTS.md`.
- A spec MUST andar em partes, cada uma com o próprio PR: primeiro o `spec.md`; depois o `plan.md`, com o contrato e o `tasks.md`; depois o código. Uma parte SHOULD começar só quando tudo o que ela usa está pronto — na `dev`, ou no Figma, quando são as telas — e MUST NOT entrar na `dev` antes disso.
- O `tasks.md` MUST ser organizado por partes, e não por fases: cada parte com a chave, o que usa, a dificuldade e o risco.
- O plano é do Tech Lead, que MUST conferi-lo com o `/speckit-analyze` e resolver as brechas antes do merge dele.
- A spec descreve **o quê** e **por quê**; as decisões de **como** ficam no `plan.md`. O `spec.md` MUST NOT conter detalhe de implementação.
- Código que diverge da spec é bug. Se o comportamento desejado muda durante o código, o `spec.md` e o `plan.md` MUST mudar no PR da própria parte, com o ok do Tech Lead.
- Quando o trabalho novo mexe em algo que já existe, a spec MUST apontar para a página do módulo, as regras e o contrato atuais e descrever só o que muda, sem copiá-los.

**Justificativa:** o time é pequeno e escreve boa parte do código com agentes de IA. A spec escrita por PO e planejada pelo Tech Lead antes do código é o que impede o agente de inventar comportamento, e é o que o QA usa para homologar. Em partes pequenas, o que fica pronto destrava as outras specs sem esperar o resto.

### II. Contrato primeiro e compatível

- Toda rota, campo ou evento MUST estar no contrato oficial em `docs/04-contratos/` (OpenAPI para REST; contrato próprio para o WebSocket do Chat). Quando a funcionalidade cria ou muda um deles, o contrato MUST entrar na `dev` no PR do plano, antes do código, com a marca `x-sura-status`. O PR que implementa MUST atualizar a marca. Correção descoberta durante o código MAY entrar no PR da própria parte, com o ok do Tech Lead.
- A spec MUST NOT ter cópia do contrato: a pasta `contracts/` da spec não é criada.
- O contrato MUST seguir os ADRs de convenção: [ADR-010](../../docs/02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md) (`camelCase`), [ADR-011](../../docs/02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md) (validação HTTP 400), [ADR-012](../../docs/02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md) (prefixo `/api/v1`) e [ADR-019](../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) (respostas de autorização).
- Remover ou mudar uma rota ou um campo que outro serviço ou o app publicado nas lojas usa é decisão de mão única e MUST ter ADR. Acrescentar campo opcional não conta.
- Nos testes e no ambiente local, a dependência entre serviços que ainda não existe MUST ser simulada pelos mocks gerados do contrato, conforme o [ADR-021](../../docs/02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md). O mock não muda a ordem em que as partes entram na `dev`.

**Justificativa:** o app publicado nas lojas não é atualizado junto com o backend, e cada serviço precisa ser implantado sem exigir nova versão dos outros. Com o contrato na `dev` antes do código, as outras specs já planejam sobre ele, e os testes de quem depende usam os mocks, que respondem como o serviço vai responder.

### III. Serviços donos dos próprios dados

- Cada serviço MUST ter banco lógico, credenciais e migrações próprios e MUST NOT ler nem gravar no banco de outro serviço, nem criar chave estrangeira ou consulta entre bancos, conforme o [ADR-001](../../docs/02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md). A integração entre domínios MUST acontecer por API.
- Dado replicado de outro serviço MUST ter a origem e a estratégia de atualização documentadas no plano.
- `packages/` MUST NOT receber regra de negócio de um serviço, acesso a banco de serviço nem dependência circular.
- Um serviço novo MUST estar previsto no HLD geral do SURA ou num ADR.

**Justificativa:** o SURA tem vários domínios funcionais, e cada serviço precisa evoluir e ser implantado sem quebrar os outros.

### IV. Segurança, autorização e LGPD (NÃO NEGOCIÁVEL)

- O acesso ao SURA MUST exigir autenticação por JWT, com o ciclo de vida do [ADR-005](../../docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md); só as operações de entrada no sistema, como login e recuperação de senha, ficam sem token, conforme o contrato de Autenticação e Acessos. Toda operação MUST ser autorizada pela permissão e pelo escopo (propriedade e setor) do [ADR-007](../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), e a chamada entre serviços MUST usar o token de serviço do [ADR-031](../../docs/02-arquitetura/adrs/ADR-031-autenticacao-entre-servicos-e-rotas-internas.md).
- Senha MUST seguir o [ADR-006](../../docs/02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md) e MUST NOT ser gravada, registrada em log nem devolvida em texto claro.
- A resposta pública MUST NOT expor detalhe técnico, e as mensagens de login e de recuperação de senha MUST NOT revelar se a conta existe.
- Logs e mensagens de erro MUST NOT conter senha, token completo, chave ou segredo. Segredos MUST NOT ser versionados.
- Arquivos MUST ficar em buckets privados, com URL assinada de validade curta e quarentena antes da leitura, conforme o [ADR-003](../../docs/02-arquitetura/adrs/ADR-003-armazenamento-de-arquivos-em-buckets-privados.md) e o [ADR-023](../../docs/02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md).
- Produção MUST ficar isolada dos demais ambientes, conforme o [ADR-004](../../docs/02-arquitetura/adrs/ADR-004-isolamento-dos-ambientes-na-nuvem.md).
- Toda decisão que toca segurança, autenticação, permissões ou LGPD é de mão única e MUST ter ADR.

**Justificativa:** o SURA é interno, mas acessado pela internet, e guarda dados pessoais de colaboradores. Um vazamento tem impacto legal pela LGPD e expõe pessoas da Rede Andrade.

### V. Auditoria, histórico e observabilidade

- Os eventos que a regra do módulo manda auditar MUST ser registrados conforme o [ADR-008](../../docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md).
- O histórico funcional mostrado ao usuário MUST ficar separado da auditoria, conforme o [ADR-029](../../docs/02-arquitetura/adrs/ADR-029-historico-funcional-separado-da-auditoria.md).
- Os logs MUST ser JSON estruturado, e toda requisição entre serviços MUST propagar o identificador de correlação.

**Justificativa:** auditoria e histórico têm públicos, retenções e garantias diferentes, e a correlação é o que permite seguir um erro de um serviço a outro numa operação de 24 horas.

### VI. Testes em camadas

- Domínio e casos de uso MUST ter testes unitários (`tests/unit`); as respostas HTTP MUST ter testes de contrato conferidos contra o contrato oficial (`tests/contract`); banco e integrações MUST ter testes de integração controlados (`tests/integration`).
- Cada cenário de aceite do `spec.md` MUST ter ao menos um teste automatizado, na parte que o entrega. Quando o cenário não puder ser automatizado, como um detalhe visual, a tarefa MUST descrever a verificação manual, e o resultado MUST ir na descrição do PR da parte.
- Os testes são escritos junto com o código, e uma parte não está concluída sem eles passando. Para entrar na `dev`, o PR MUST ter a CI verde e o contrato igual ao código, salvo o que está marcado com `x-sura-status`.
- Antes de ir à `main`, as jornadas da versão MUST ser homologadas, e o código de risco alto MUST ser revisado pelo Tech Lead, conforme "Branches e pull requests" no `AGENTS.md`.

**Justificativa:** os cenários de aceite são o que a spec promete, e o teste de cada um é o que permite entrar na `dev` sem esperar por uma pessoa. Código gerado com IA pode funcionar e ainda assim ser inseguro, por isso o risco alto tem revisão dedicada. Testes por camada mostram rápido se a falha é de domínio, de contrato ou de integração.

### VII. Telas e estados

- O `spec.md` MUST dizer, em palavras, o que cada tela mostra e permite, inclusive a confirmação, o sucesso e os estados que só ela tem. Os estados comuns — carregando, vazio, erro, sem conexão e sem permissão — MUST usar os componentes que já existem.
- As telas são desenhadas depois do plano. O link do frame fica no `tasks.md`, e nenhum documento copia propriedades visuais.
- A conferência com o Figma MUST ser feita por peça, e não pela tela inteira, conforme "Telas" no `AGENTS.md`.
- Tela e fluxo novos são decididos pela designer. Detalhe que dá para desfazer segue com a recomendação, conforme "Decisão que falta" no `AGENTS.md`.

**Justificativa:** com as telas desenhadas depois do plano, a designer já sabe quais telas e dados existem, e não falta tela no meio do código. A conferência por peça evita tratar como erro o que é de outra spec.

### VIII. Clientes sem regra de negócio

- O aplicativo e qualquer outro cliente MUST consumir o SURA só pelas APIs públicas, conforme os contratos, e MUST NOT acessar banco, bucket ou microsserviço diretamente. Arquivos são enviados e lidos por URL assinada, emitida pelo Serviço de Arquivos.
- O cliente MUST NOT conter regra de negócio do backend; ele MAY validar para dar resposta rápida, mas a regra vale no servidor.
- O trabalho em `apps/mobile/` MUST seguir o [`apps/mobile/AGENTS.md`](../../apps/mobile/AGENTS.md), inclusive a documentação versionada do Expo.

**Justificativa:** o aplicativo desktop e outros clientes virão depois e precisam se comportar igual ao aplicativo atual. Regra que mora no cliente diverge com o tempo.

### IX. Simplicidade

- Cada entrega SHOULD começar pelo menor fluxo de ponta a ponta que gera valor.
- Serviço, abstração, dependência ou infraestrutura nova MUST NOT ser acrescentada sem a necessidade descrita na spec ou no plano; exceções MUST ser justificadas na seção "Acompanhamento de complexidade" do `plan.md`.
- Serviços gerenciados SHOULD ser preferidos a componentes operados pelo time.
- Reorganização estrutural MUST NOT ser misturada com implementação de regra funcional na mesma entrega.

**Justificativa:** a equipe é pequena, e cada peça a mais é custo de manutenção e de operação que ela carrega sozinha.

## Restrições técnicas

As escolhas abaixo já estão decididas no HLD e nos ADRs; mudar qualquer uma delas é decisão de mão única. O provedor de nuvem ainda está em avaliação, e por isso a infraestrutura é descrita pela capacidade, e não pelo produto ([ADR-044](../../docs/02-arquitetura/adrs/ADR-044-provedor-de-nuvem-em-avaliacao.md)).

- **Backend:** microsserviços em Python 3.12 com FastAPI, um por diretório em `services/`, e migrações com Alembic.
- **Dados:** PostgreSQL gerenciado, com um banco lógico por serviço (ADR-001); Redis gerenciado para limite de requisições e cache de autorização ([ADR-009](../../docs/02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md)); arquivos em buckets privados de armazenamento de objetos (ADR-003).
- **Entrada:** gateway de API com WAF, com API REST e API WebSocket para o Chat, ambas sob `/api/v1` (ADR-012).
- **Execução:** contêineres gerenciados ([ADR-002](../../docs/02-arquitetura/adrs/ADR-002-execucao-dos-microsservicos-em-conteineres-gerenciados.md)), em contas separadas para produção e não produção (ADR-004), com a infraestrutura descrita em Terraform ([ADR-024](../../docs/02-arquitetura/adrs/ADR-024-infraestrutura-como-codigo-com-terraform.md)).
- **Aplicativo:** React Native com Expo, em `apps/mobile/`.
- **Ambiente local:** o backend roda na máquina de quem desenvolve, com as dependências em contêiner pelo Docker Compose ([ADR-022](../../docs/02-arquitetura/adrs/ADR-022-ambiente-de-desenvolvimento-local.md)).
- **Observabilidade:** logs JSON estruturados, com identificador de correlação, sem dados sensíveis.

## Fluxo de desenvolvimento

As partes da spec, as branches, a fonte de verdade e quem decide estão no `AGENTS.md`. Aqui ficam só as conferências que as skills do Spec Kit fazem:

- **Verificação da constituição:** todo `plan.md` MUST passar por ela antes do `/speckit-tasks`; uma violação MUST ser corrigida ou justificada no "Acompanhamento de complexidade". Uma violação de MUST apontada pelo `/speckit-analyze` MUST ser corrigida antes do merge do plano.
- **Decisão que falta:** segue a seção "Decisão que falta" do `AGENTS.md`. Nada é preenchido por suposição, e o plano não segue para as tarefas com `[NEEDS CLARIFICATION]` em aberto.
- **Idioma:** spec, plano, tarefas, código, comentários, logs, commits e PRs são escritos em português do Brasil e citam os identificadores do acervo (`RN-`, `ADR-`, `DEC-`).

## Governança

- **Autoridade:** esta constituição é a fonte dos princípios de engenharia do SURA e prevalece sobre outras práticas de engenharia. As regras de processo ficam no `AGENTS.md`. Esta constituição e os ADRs não podem divergir: um ADR que mude um princípio altera esta constituição no mesmo PR.
- **Alteração:** por PR, com o ok do Tech Lead. O `/speckit-constitution` MAY ser usado para redigir a alteração, dentro desse PR.
- **Versão:** MAJOR quando um princípio é retirado ou redefinido de forma incompatível; MINOR quando um princípio ou uma seção é acrescentado ou ampliado; PATCH quando só o texto é esclarecido. Cada alteração atualiza o relatório de impacto no topo e a linha de versão.
- **Conferência:** toda revisão de spec, plano, tarefas e código MUST verificar a conformidade com estes princípios.

**Versão**: 7.0.0 | **Ratificada em**: 2026-11-23 | **Última alteração**: 2026-12-24
