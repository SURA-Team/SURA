<!--
Relatório de impacto da sincronização
- Versão: 6.3.0 → 6.4.0 (MINOR): o princípio VII é ampliado: quem implementa uma tela MUST conferi-la contra o frame do Figma apontado no `spec.md`, e cada história com tela tem uma tarefa de conferência no `tasks.md`, conforme o item 8 de Spec-Driven Development do `AGENTS.md` (PR #186). Pedido de Bianca Volpato de 2026-12-07.
- Versões anteriores: 6.2.0 → 6.3.0 (MINOR): o princípio VI é ampliado pelo item 3 revisto do ADR-039: quando o QA não puder homologar a tempo, o Tech Lead revisa e aprova o PR no lugar dele, registrando no PR Decisão / Motivo / Como desfazer, e o QA confere depois do merge. Decisão de Eduardo Kipper de 2026-12-07. 6.1.0 → 6.2.0 (MINOR): as restrições técnicas passam a descrever a infraestrutura pela capacidade, e não pelo produto de um provedor de nuvem, que ainda está em avaliação (ADR-044 — Provedor de nuvem em avaliação). Decisão de Eduardo Kipper de 2026-12-04. 6.0.0 → 6.1.0 (MINOR): o princípio II e o fluxo são ampliados pela branch empilhada do item 3 revisto do ADR-039: a spec que depende do contrato de outra ainda sem merge pode se empilhar na branch dela, em vez de esperar o merge. Decisão de Eduardo Kipper de 2026-12-04. 5.0.0 → 6.0.0 (MAJOR): o princípio I é redefinido pelo item 3 revisto do ADR-039. A passagem de bastão deixa de ser etapa obrigatória: o dev dono começa o `/speckit-implement` depois que o Tech Lead conclui o planejamento. Decisão de Eduardo Kipper de 2026-12-01. 4.0.0 → 5.0.0 (MAJOR): o princípio VI é redefinido pelo item 4 revisto do ADR-039. A revisão de código do PR da spec passa do Tech Lead ao QA, que a faz junto com a homologação; o merge espera a aprovação do QA. Decisão de Eduardo Kipper de 2026-11-27. 3.0.0 → 4.0.0 (MAJOR): o Tech Lead faz o planejamento completo (`plan.md`, `tasks.md` e `/speckit-analyze`) e passa a spec ao dev dono numa passagem de bastão, e a validação deixa de ser a revisão cruzada de outro dev. 2.1.0 → 3.0.0 (MAJOR): a spec inteira fica numa única branch e num único PR, com o `spec.md`, o `plan.md` e o contrato antes do código. 2.0.0 → 2.1.0 (MINOR): o princípio I ganha a tarefa técnica como exceção, além do Retoque. 1.0.0 → 2.0.0 (MAJOR): a constituição passa a ser a fonte dos princípios de engenharia do SURA, e os temas de processo vão para "Fluxo de desenvolvimento".
- Princípios: I. Spec primeiro; II. Contrato primeiro e compatível; III. Serviços donos dos próprios dados; IV. Segurança, autorização e LGPD (NÃO NEGOCIÁVEL); V. Auditoria, histórico e observabilidade; VI. Testes em camadas; VII. Telas e estados; VIII. Clientes sem regra de negócio; IX. Simplicidade.
- Seções alteradas: princípio VII (Telas e estados).
- Modelos afetados: `.specify/templates/overrides/tasks-template.md` (tarefa de conferência com o Figma em cada história com tela).
- Documentos afetados: `AGENTS.md` (item 8 de Spec-Driven Development, já alterado no PR #186) e o Guia de execução de tasks, que aponta para ele.
- Pendências: as specs com `tasks.md` em PR aberto recebem a tarefa de conferência na própria branch; as que ainda não têm `tasks.md` a recebem pelo modelo, depois de trazer a `dev`. Continuam valendo as pendências da 6.2.0: as specs em branches abertas que nomeiam o provedor são ajustadas na própria branch. O `plan.md` e o ADR-043 da SPEC-024 assumem a API WebSocket de um provedor específico e são revistos pelo Tech Lead antes do `/speckit-implement`. Continua valendo a pendência da 6.1.0: o `plan.md` da SPEC-024 diz que a implementação só começa depois do merge da SPEC-022, e a linha muda na branch da spec, se ela for empilhada.
-->

# Constituição do SURA

O SURA — Sistema Unificado Rede Andrade — é o sistema interno da Rede Andrade para pessoas, estrutura organizacional, arquivos, comunicação e tarefas. É usado pela internet, mediante autenticação, por um aplicativo React Native, e o backend é feito de microsserviços Python atrás de um gateway de API, na nuvem. Trata dados pessoais de colaboradores, com criticidade alta para a LGPD, e funciona 24 horas. A arquitetura está no [HLD geral do SURA](../../docs/02-arquitetura/hld/hld-geral-sura.md).

Esta constituição é a fonte dos **princípios de engenharia** do SURA. As regras de **processo** — quem decide, como se aprova, tarefas, branches e pull requests — ficam no [AGENTS.md](../../AGENTS.md) e no [ADR-032 — Quem decide e como se aprova](../../docs/02-arquitetura/adrs/ADR-032-quem-decide-e-como-se-aprova.md). Os termos MUST, MUST NOT, SHOULD e MAY marcam o que é obrigatório, proibido, recomendado e permitido.

## Princípios

### I. Spec primeiro

- Toda tarefa ou funcionalidade nova MUST começar por uma spec em `specs/NNN-nome/`, com `spec.md` e `plan.md` escritos antes do código, na mesma branch e no mesmo PR da implementação, conforme o item 3 do [ADR-039 — Spec-Driven Development com o Spec Kit](../../docs/02-arquitetura/adrs/ADR-039-spec-driven-development-com-spec-kit.md). O Retoque e a tarefa técnica, definidos nos Níveis de trabalho do `AGENTS.md`, são as exceções.
- O Tech Lead MUST gerar o `tasks.md` e conferir o plano com o `/speckit-analyze`, resolvendo as brechas no `plan.md`, antes de passar a spec ao dev dono. O dev MUST NOT começar o `/speckit-implement` antes de o Tech Lead concluir o planejamento; uma dúvida durante a implementação MUST ir ao Tech Lead como proposta de ajuste do `plan.md`.
- A spec descreve **o quê** e **por quê**; as decisões de **como** ficam no `plan.md`. O `spec.md` MUST NOT conter detalhe de implementação.
- Código que diverge da spec é bug. Se o comportamento desejado muda durante a implementação, o `spec.md` e o `plan.md` MUST ser alterados na mesma branch, antes do merge.
- Quando o trabalho novo mexe em algo que já existe, a spec MUST apontar para a Feature Spec, as regras e o contrato atuais e descrever só o que muda, sem copiá-los.

**Justificativa:** o time é pequeno e escreve boa parte do código com agentes de IA. Uma spec escrita pela PO, revisada rapidamente pelo Tech Lead ou pelo QA e planejada e conferida pelo Tech Lead antes do código é o que impede o agente de inventar comportamento e o que a revisão de código e a homologação do QA usam para conferir a entrega. Com o planejamento resolvido de uma vez, o dev júnior executa um plano já conferido, sem travar a spec. Tudo numa branch só evita revisões e merges intermediários que atrasariam o início da implementação.

### II. Contrato primeiro e compatível

- Toda rota, campo ou evento MUST estar no contrato oficial em `docs/04-contratos/` (OpenAPI para REST; contrato próprio para o WebSocket do Chat). Quando a funcionalidade cria ou muda um deles, o contrato MUST ser alterado na branch da spec, junto com o `plan.md`, antes do código.
- A pasta `contracts/` da spec MUST NOT substituir o contrato oficial.
- O contrato MUST seguir os ADRs de convenção: [ADR-010](../../docs/02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md) (`camelCase`), [ADR-011](../../docs/02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md) (validação HTTP 400), [ADR-012](../../docs/02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md) (prefixo `/api/v1`) e [ADR-019](../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) (respostas de autorização).
- Remover ou mudar uma rota ou um campo que outro serviço ou o app publicado nas lojas usa é decisão de mão única e MUST ter ADR. Acrescentar campo opcional não conta.
- Enquanto o serviço de que depende não existe, o consumidor MUST usar os mocks gerados do contrato, conforme o [ADR-021](../../docs/02-arquitetura/adrs/ADR-021-mocks-de-dependencias-entre-servicos.md).

**Justificativa:** o app publicado nas lojas não é atualizado junto com o backend, e cada serviço precisa ser implantado sem exigir nova versão dos outros. Com o contrato alterado antes do código, frontend e backend da spec trabalham em paralelo, e os mocks já respondem como o serviço vai responder. Outra spec que dependa desse contrato espera o merge ou se empilha na branch da spec, conforme o item 3 do ADR-039.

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
- Cada cenário de aceite do `spec.md` MUST ter ao menos um teste automatizado no `tasks.md`. Quando o cenário não puder ser automatizado, como um detalhe visual, a tarefa MUST descrever a verificação manual, e o resultado MUST ir na descrição do PR da spec.
- Os testes são escritos junto com a implementação de cada tarefa, e uma tarefa não está concluída sem seus testes passando. O PR MUST cumprir a [Definição de Pronto](../../docs/00-governanca/definicoes-de-pronto-e-preparado.md): testes e CI verdes e contrato sincronizado com o código.
- O PR MUST passar pela revisão de código e pela homologação do QA, que confere o código, a entrega e os testes automatizados contra os cenários de aceite. O merge MUST esperar a aprovação do QA. Quando o QA não puder homologar a tempo, o Tech Lead MAY revisar e aprovar o PR no lugar dele, registrando no PR Decisão / Motivo / Como desfazer; o QA MUST conferir depois do merge, e o que achar vira spec de continuação, conforme o item 3 do ADR-039.

**Justificativa:** os cenários de aceite são o que a spec promete; sem teste para cada um, o QA não tem o que homologar. Código gerado com IA pode funcionar e ainda assim ser sujo ou inseguro, por isso o QA revisa o código antes de homologar. Testes por camada mostram rápido se a falha é de domínio, de contrato ou de integração.

### VII. Telas e estados

- O `spec.md` MUST registrar o comportamento de cada tela e os estados que se aplicam: inicial, carregamento, vazio, preenchido, sucesso, erro, indisponível, sem permissão, confirmação e offline.
- O `spec.md` MUST apontar o frame do Figma de cada tela e os componentes do Design System pelo nome, e MUST NOT copiar propriedades visuais. As telas são consultadas pelo MCP do Figma no Claude.
- Toda tarefa que cria ou altera uma tela MUST ser conferida contra o frame apontado no `spec.md` ou na tarefa: o frame é aberto antes do código, e a tela pronta é comparada com ele antes da revisão do PR. Onde o frame contradiz uma regra, um contrato ou uma decisão registrada, vale a regra, e a divergência vai à UX/UI. O que o frame não desenha MUST NOT ser decidido por quem implementa. Cada história com tela MUST ter uma tarefa de conferência no `tasks.md`, com o resultado, tela por tela, na descrição do PR.
- Tela, fluxo e layout são decididos pela UX/UI.

**Justificativa:** o Figma e o Design System são a fonte das propriedades visuais, e um estado esquecido na spec vira bug na entrega. Sem a conferência com o frame, a tela é montada pelas tarefas e pelas decisões, e o layout fica por conta de quem implementa.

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

- **Ciclo:** `/speckit-specify` → `/speckit-clarify` (quando houver dúvida) → `/speckit-plan` → `/speckit-tasks` → `/speckit-analyze` → `/speckit-implement` → revisão de código e homologação do QA. Quem faz cada etapa está na seção "Spec-Driven Development" do `AGENTS.md`.
- **Branch e PR:** uma branch `feat/<chave>-<nome>` e um PR por spec, em rascunho desde o primeiro commit. O `spec.md`, o `plan.md` e a alteração do contrato entram antes do código, na mesma branch; o PR passa a pronto para revisão quando a implementação termina, com a revisão de código e a homologação do QA.
- **Verificação da constituição:** todo `plan.md` MUST passar pela verificação da constituição antes do `/speckit-tasks`; uma violação MUST ser corrigida ou justificada no "Acompanhamento de complexidade". Uma violação de MUST apontada pelo `/speckit-analyze` MUST ser corrigida na spec, no plano ou nas tarefas antes do `/speckit-implement`.
- **Fonte de verdade:** vale o que está em `docs/` e em `specs/` na `dev` e as respostas decididas na aba Decisões do Suricato; branch e PR aberto são propostas. A exceção é a branch da própria spec, em que o `spec.md`, o `plan.md` e a alteração do contrato guiam a implementação antes do merge (ADR-039, item 3); a spec empilhada na branch de outra também segue o `plan.md` e o contrato dela antes do merge. A spec e o plano citam pelo identificador o que já está decidido.
- **Decisão que falta:** segue a seção "Decisão que falta" do `AGENTS.md`. Nada é preenchido por suposição, e o plano não segue para as tarefas com `[NEEDS CLARIFICATION]` em aberto.
- **Idioma:** spec, plano, tarefas, código, comentários, logs, commits e PRs são escritos em português do Brasil e citam os identificadores do acervo (`FEAT-`, `RN-`, `ADR-`, `TASK-`, `DEC-`).

## Governança

- **Autoridade:** esta constituição é a fonte dos princípios de engenharia do SURA e prevalece sobre outras práticas de engenharia. As regras de processo ficam no `AGENTS.md` e no ADR-032. Esta constituição e os ADRs não podem divergir: um ADR que mude um princípio altera esta constituição no mesmo PR.
- **Alteração:** por PR, com 1 aprovação de quem não é o autor, como qualquer documento. O `/speckit-constitution` MAY ser usado para redigir a alteração, dentro desse PR.
- **Versão:** MAJOR quando um princípio é retirado ou redefinido de forma incompatível; MINOR quando um princípio ou uma seção é acrescentado ou ampliado; PATCH quando só o texto é esclarecido. Cada alteração atualiza o relatório de impacto no topo e a linha de versão.
- **Conferência:** toda revisão de spec, plano, tarefas e código MUST verificar a conformidade com estes princípios.

**Versão**: 6.4.0 | **Ratificada em**: 2026-11-23 | **Última alteração**: 2026-12-07
