---
tipo: indice
aliases:
  - Tasks
  - Tasks do SURA
status: aprovado
area: governanca
atualizado_em: 2026-10-28
aprovado_por: Eduardo Kipper
aprovado_em: 2026-10-20
tags:
  - tipo/indice
  - status/aprovado
  - area/governanca
---

# Tasks

Este diretório concentra **todas as tasks do SURA**, independentemente do módulo ou da área que as originou. A separação é feita por **categoria de execução**, em subdiretórios.

Uma Task é o documento curto, executável e verificável que orienta uma entrega. O desenvolvedor deve compreender aproximadamente 80% do trabalho apenas lendo a Task; os demais documentos servem como aprofundamento.

O `status` informa se o documento foi validado. Quando a entrega estiver comprovadamente encerrada, registre também `execucao: concluida` e a tag `execucao/concluida`; essa classificação permite localizar e colorir Tasks concluídas no grafo sem confundir execução com aprovação documental.

Quem registra a conclusão é o responsável pela Task, que marca os critérios de aceite e envia a Task concluída no pull request da entrega. Quando a entrega for em repositório externo, a Task concluída segue em um pull request irmão no `docs-sura`. O ciclo completo está no [Guia de execução de tasks](../00-governanca/guia-de-execucao-de-tasks.md).

## Categorias

| Categoria | Diretório | Quando utilizar |
|---|---|---|
| Backend | [`backend/`](backend/) | Implementação de serviços, APIs, regras e persistência no backend em Python |
| Frontend | [`frontend/`](frontend/) | Implementação de interfaces no frontend React e no aplicativo React Native |
| Testes | [`testes/`](testes/) | Automação e execução de testes unitários, de integração e de aceite |
| Infraestrutura | [`infraestrutura/`](infraestrutura/) | Ambientes, CI/CD, deploy, monitoramento e observabilidade |
| UX/UI | [`ux-ui/`](ux-ui/) | Preparação de documentação ou ativos compartilhados de UX/UI |
| Documentação | [`documentacao/`](documentacao/) | Preparação, revisão e validação de documentação técnica compartilhada |

Uma task pertence a uma única categoria. Quando uma entrega exigir trabalho em mais de uma categoria, crie uma task por categoria e conecte-as por identificador e link relativo.

## Índice

| Task | Categoria | Entrega | Situação |
| --- | --- | --- | --- |
| [TASK-ARQ-001](backend/task-arq-001-servico-de-arquivos-envio-e-ciclo-de-vida.md) | Backend | Envio e ciclo de vida no Serviço de Arquivos | `aprovado` · execução `concluida` |
| [TASK-ARQ-002](backend/task-arq-002-quarentena-e-verificacao-de-conteudo.md) | Backend | Quarentena e verificação de conteúdo dos arquivos | `aprovado` · execução `concluida` |
| [TASK-ARQ-003](backend/task-arq-003-registrar-detalhes-e-liberar-pre-visualizacao.md) | Backend | Registrar os detalhes do arquivo e liberar a pré-visualização | `aprovado` · execução `concluida` |
| [TASK-ARQ-004](backend/task-arq-004-implementar-busca-de-arquivos.md) | Backend | Implementar a busca de arquivos | `aprovado` · execução `concluida` |
| [TASK-ARQ-005](frontend/task-arq-005-telas-de-arquivos.md) | Frontend | Implementar as telas de arquivos | `aprovado` · execução `concluida` |
| [TASK-ARQ-006](backend/task-arq-006-registrar-catalogo-de-permissoes-de-arquivos.md) | Backend | Registrar o catálogo de permissões de Arquivos | `aprovado` · execução `concluida` |
| [TASK-ARQ-007](frontend/task-arq-007-ler-o-arquivo-local-no-envio.md) | Frontend | Ler o arquivo local corretamente no envio pelo aplicativo | `aprovado` · execução `concluida` |
| [TASK-ARQ-008](frontend/task-arq-008-atualizar-a-lista-e-a-busca-de-arquivos.md) | Frontend | Atualizar a lista e a busca de arquivos conforme a revisão de telas | `aprovado` |
| [TASK-ARQ-009](frontend/task-arq-009-atualizar-o-envio-de-arquivo.md) | Frontend | Atualizar o envio de arquivo conforme a revisão de telas | `aprovado` |
| [TASK-ARQ-010](frontend/task-arq-010-atualizar-a-pre-visualizacao-de-arquivo.md) | Frontend | Atualizar a pré-visualização de arquivo conforme a revisão de telas | `aprovado` |
| [TASK-ARQ-011](backend/task-arq-011-responsavel-pelo-envio-e-disparo-da-verificacao.md) | Backend | Expor o responsável pelo envio e disparar a verificação ao fim do envio | `aprovado` |
| [TASK-ARQ-012](frontend/task-arq-012-emitir-o-progresso-e-permitir-nova-tentativa-do-envio.md) | Frontend | Emitir o progresso do envio de arquivo e permitir nova tentativa | `aprovado` |
| [TASK-AUTH-014](backend/task-auth-014-migrar-assinatura-para-rs256.md) | Backend | Migrar a assinatura do access token para RS256 | `aprovado` |
| [TASK-AUTH-015](backend/task-auth-015-sessao-deslizante.md) | Backend | Implementar a sessão deslizante e remover a confirmação de atividade | `aprovado` · execução `concluida` |
| [TASK-AUTH-016](backend/task-auth-016-refresh-token-por-dispositivo.md) | Backend | Vincular o refresh token ao dispositivo | `aprovado` · execução `concluida` |
| [TASK-AUTH-017](backend/task-auth-017-bcrypt-custo-12-e-politica-de-senha.md) | Backend | Aplicar bcrypt com custo 12 e a política de composição de senha | `aprovado` · execução `concluida` |
| [TASK-AUTH-018](backend/task-auth-018-resolucao-de-permissoes-com-cache-e-fail-closed.md) | Backend | Resolver permissões no Serviço de Usuários com cache e fail closed | `aprovado` · execução `concluida` |
| [TASK-AUTH-019](frontend/task-auth-019-dispositivo-e-desbloqueio-local.md) | Frontend | Identificador de dispositivo e desbloqueio local no aplicativo | `aprovado` · execução `concluida` |
| [TASK-AUTH-020](frontend/task-auth-020-remover-confirmacao-e-politica-de-senha-na-interface.md) | Frontend | Remover a confirmação de atividade e aplicar a política de senha na interface | `aprovado` · execução `concluida` |
| [TASK-AUTH-021](backend/task-auth-021-eventos-de-auditoria-e-consulta-protegida.md) | Backend | Emitir os eventos de auditoria e proteger a consulta | `aprovado` |
| [TASK-AUTH-022](backend/task-auth-022-dividir-limite-de-requisicoes.md) | Backend | Dividir o limite de requisições entre gateway e Auth API | `aprovado` |
| [TASK-AUTH-023](backend/task-auth-023-migrar-para-camelcase-e-api-v1.md) | Backend | Migrar o auth-api para camelCase e /api/v1 | `aprovado` · execução `concluida` |
| [TASK-AUTH-024](frontend/task-auth-024-acompanhar-migracao-no-aplicativo.md) | Frontend | Acompanhar no aplicativo a migração para camelCase e /api/v1 | `aprovado` · execução `concluida` |
| [TASK-AUTH-025](backend/task-auth-025-validacao-estrita-http-400.md) | Backend | Validação estrita com HTTP 400 no envelope | `aprovado` · execução `concluida` |
| [TASK-AUTH-026](backend/task-auth-026-unificar-usuario-autenticado-e-papeis.md) | Backend | Unificar o objeto do usuário autenticado e o vocabulário de papéis | `aprovado` · execução `concluida` |
| [TASK-AUTH-027](backend/task-auth-027-recuperacao-de-senha-em-tres-etapas.md) | Backend | Implementar a recuperação de senha em três etapas | `aprovado` · execução `concluida` |
| [TASK-AUTH-028](backend/task-auth-028-padronizar-401-403-e-catalogo-de-erros.md) | Backend | Padronizar 401, 403 e o catálogo de códigos de erro | `aprovado` · execução `concluida` |
| [TASK-AUTH-029](backend/task-auth-029-consumir-servico-de-usuarios-por-mock.md) | Backend | Consumir o Serviço de Usuários por mock de dependência | `aprovado` · execução `concluida` |
| [TASK-AUTH-030](backend/task-auth-030-separar-credencial-e-consultar-servico-de-usuarios.md) | Backend | Separar a credencial e consultar o Serviço de Usuários | `aprovado` · execução `concluida` |
| [TASK-AUTH-031](backend/task-auth-031-expor-revogacao-imediata-por-usuario.md) | Backend | Expor revogação imediata por usuário | `aprovado` · execução `concluida` |
| [TASK-AUTH-032](backend/task-auth-032-alterar-senha-autenticada.md) | Backend | Implementar a alteração de senha autenticada | `aprovado` · execução `concluida` |
| [TASK-AUTH-033](frontend/task-auth-033-fluxo-de-redefinicao-de-senha-no-aplicativo.md) | Frontend | Implementar no aplicativo a redefinição de senha em três etapas | `aprovado` · execução `concluida` |
| [TASK-AUTH-034](backend/task-auth-034-gravar-auditoria-em-log-estruturado.md) | Backend | Gravar a auditoria em log estruturado, e não no PostgreSQL | `aprovado` · execução `concluida` |
| [TASK-AUTH-036](backend/task-auth-036-devolver-password-change-required-no-login-e-no-refresh.md) | Backend | Devolver `passwordChangeRequired` no login e na renovação | `aprovado` · execução `concluida` |
| [TASK-AUTH-037](backend/task-auth-037-emitir-e-revogar-credencial-temporaria.md) | Backend | Emitir e revogar a credencial temporária do convite | `aprovado` · execução `concluida` |
| [TASK-AUTH-038](backend/task-auth-038-propagar-correlacao-nas-consultas-de-identidade.md) | Backend | Propagar o identificador de correlação nas consultas de identidade e de autorização | `aprovado` · execução `concluida` |
| [TASK-AUTH-039](backend/task-auth-039-concluir-a-troca-de-senha-no-primeiro-acesso.md) | Backend | Concluir a troca de senha no primeiro acesso | `aprovado` · execução `concluida` |
| [TASK-AUTH-040](frontend/task-auth-040-consumir-permissoes-efetivas-no-aplicativo.md) | Frontend | Consumir no aplicativo as permissões efetivas da Auth API | `aprovado` · execução `concluida` |
| [TASK-AUTH-041](backend/task-auth-041-enviar-e-mail-unico-do-convite.md) | Backend | Enviar o convite em um único e-mail pela Auth API | `aprovado` · execução `concluida` |
| [TASK-AUTH-042](backend/task-auth-042-senha-temporaria-curta-e-facil-de-copiar.md) | Backend | Gerar a senha temporária do convite curta e fácil de copiar | `aprovado` · execução `concluida` |
| [TASK-AUTH-043](backend/task-auth-043-e-mails-no-visual-do-figma.md) | Backend | Aplicar o visual do Figma aos e-mails da Auth API | `aprovado` · execução `concluida` |
| [TASK-DOC-015](documentacao/task-doc-015-decidir-e-formalizar-adrs-propostos.md) | Documentação | Decidir e formalizar os ADRs propostos | `aprovado` · execução `concluida` |
| [TASK-DOC-016](documentacao/task-doc-016-elaborar-visao-do-produto-do-sura.md) | Documentação | Elaborar a Visão do Produto do SURA | `rascunho` |
| [TASK-DOC-017](documentacao/task-doc-017-atualizar-contrato-openapi-autenticacao.md) | Documentação | Atualizar o contrato OpenAPI de Autenticação e Acessos | `aprovado` |
| [TASK-DOC-018](documentacao/task-doc-018-descontinuar-confirmacao-de-atividade.md) | Documentação | Descontinuar a confirmação de atividade no acervo | `aprovado` |
| [TASK-DOC-019](documentacao/task-doc-019-corrigir-hlds-conforme-adr-005-e-adr-007.md) | Documentação | Corrigir os HLDs conforme o ADR-005 e o ADR-007 | `aprovado` · execução `concluida` |
| [TASK-DOC-020](documentacao/task-doc-020-corrigir-acervo-conforme-adr-010-e-adr-012.md) | Documentação | Corrigir o acervo conforme o ADR-010 e o ADR-012 | `aprovado` · execução `concluida` |
| [TASK-DOC-021](documentacao/task-doc-021-registrar-adr-013-014-e-019-no-acervo.md) | Documentação | Registrar no acervo o que o ADR-013, o ADR-014 e o ADR-019 alteram | `aprovado` |
| [TASK-DOC-022](documentacao/task-doc-022-atualizar-contrato-estrutura-organizacional.md) | Documentação | Atualizar o contrato OpenAPI de Estrutura Organizacional | `obsoleto` |
| [TASK-DOC-023](documentacao/task-doc-023-criar-glossario-do-vault.md) | Documentação | Criar o glossário do vault | `aprovado` · execução `concluida` |
| [TASK-DOC-024](documentacao/task-doc-024-registrar-ambiente-local-e-mocks-no-hld.md) | Documentação | Registrar o ambiente local e os mocks no HLD geral | `aprovado` · execução `concluida` |
| [TASK-DOC-025](documentacao/task-doc-025-corrigir-plataforma-de-execucao-no-hld-do-modulo.md) | Documentação | Corrigir a plataforma de execução no HLD do módulo | `aprovado` · execução `concluida` |
| [TASK-DOC-026](documentacao/task-doc-026-unificar-taxonomia-de-identificadores.md) | Documentação | Unificar a taxonomia de identificadores | `aprovado` · execução `concluida` |
| [TASK-DOC-027](documentacao/task-doc-027-revisar-anotacoes-e-pendencias-obsoletas.md) | Documentação | Revisar 44 anotações e tratar 18 pendências obsoletas | `aprovado` · execução `concluida` |
| [TASK-DOC-028](documentacao/task-doc-028-incorporar-documentacao-do-backend-e-do-aplicativo.md) | Documentação | Incorporar a documentação do backend e do aplicativo ao `docs-sura` | `aprovado` |
| [TASK-DOC-030](documentacao/task-doc-030-elaborar-contrato-openapi-de-usuarios.md) | Documentação | Elaborar o contrato OpenAPI do Serviço de Usuários | `aprovado` · execução `concluida` |
| [TASK-DOC-031](documentacao/task-doc-031-registrar-papeis-e-permissoes-no-contrato-de-estrutura.md) | Documentação | Registrar perfis e permissões no contrato de Usuários | `aprovado` · execução `concluida` |
| [TASK-DOC-032](documentacao/task-doc-032-definir-funcionalidades-de-usuarios-estrutura-e-arquivos.md) | Documentação | Definir as funcionalidades de Usuários, Estrutura Organizacional e Arquivos, incluindo a busca | `aprovado` · execução `concluida` |
| [TASK-DOC-033](documentacao/task-doc-033-elaborar-contrato-openapi-de-arquivos.md) | Documentação | Elaborar o contrato OpenAPI do Serviço de Arquivos | `aprovado` · execução `concluida` |
| [TASK-DOC-034](documentacao/task-doc-034-elaborar-overview-de-estrutura-organizacional.md) | Documentação | Elaborar o Overview de Estrutura Organizacional | `aprovado` |
| [TASK-DOC-035](documentacao/task-doc-035-elaborar-overview-de-usuarios.md) | Documentação | Elaborar o Overview de Usuários | `aprovado` · execução `concluida` |
| [TASK-DOC-036](documentacao/task-doc-036-elaborar-overview-de-arquivos.md) | Documentação | Elaborar o Overview de Arquivos | `aprovado` · execução `concluida` |
| [TASK-DOC-037](documentacao/task-doc-037-propagar-perfis-no-modulo-de-usuarios.md) | Documentação | Registrar no acervo o que as revisões do ADR-007 e do ADR-013 alteram | `aprovado` |
| [TASK-DOC-038](documentacao/task-doc-038-completar-contrato-de-estrutura-para-as-features.md) | Documentação | Atualizar e completar o contrato de Estrutura Organizacional para as features do MVP | `aprovado` · execução `concluida` |
| [TASK-DOC-039](documentacao/task-doc-039-completar-contrato-de-usuarios-para-as-features.md) | Documentação | Completar o contrato de Usuários para as features do MVP | `aprovado` · execução `concluida` |
| [TASK-DOC-040](documentacao/task-doc-040-completar-contrato-de-arquivos-para-as-features.md) | Documentação | Completar o contrato de Arquivos para as features do MVP | `aprovado` · execução `concluida` |
| [TASK-DOC-041](documentacao/task-doc-041-atualizar-acervo-para-cadastro-por-convite.md) | Documentação | Atualizar o acervo para o cadastro de funcionários por convite | `aprovado` · execução `concluida` |
| [TASK-DOC-042](documentacao/task-doc-042-conciliar-estrutura-organizacional-com-as-decisoes-do-mvp.md) | Documentação | Conciliar as regras, o contrato e as Tasks de Estrutura Organizacional com as decisões do MVP | `aprovado` · execução `concluida` |
| [TASK-DOC-043](documentacao/task-doc-043-documentar-o-menu-de-vinculos.md) | Documentação | Documentar o menu de Vínculos e tirar os vínculos dos cadastros | `aprovado` · execução `concluida` |
| [TASK-DOC-045](documentacao/task-doc-045-renomear-permissoes-aninhadas.md) | Documentação | Renomear as permissões de recurso aninhado para três partes | `aprovado` · execução `concluida` |
| [TASK-DOC-046](documentacao/task-doc-046-declarar-contagem-de-vinculos-por-setor.md) | Documentação | Declarar nos contratos de Usuários e de Estrutura Organizacional a contagem de vínculos por setor e os cargos distintos por propriedade | `aprovado` · execução `concluida` |
| [TASK-DOC-047](documentacao/task-doc-047-registrar-reativacao-de-setor-e-propriedade-no-contrato.md) | Documentação | Registrar no contrato a reativação de setor e de propriedade | `aprovado` · execução `concluida` |
| [TASK-DOC-048](documentacao/task-doc-048-unificar-o-convite-em-um-e-mail.md) | Documentação | Unificar o convite em um e-mail, como no Figma | `aprovado` · execução `concluida` |
| [TASK-DOC-049](documentacao/task-doc-049-finalizar-o-modelo-de-dados-conceitual-inicial.md) | Documentação | Finalizar o Modelo de dados conceitual inicial | `aprovado` |
| [TASK-DOC-050](documentacao/task-doc-050-finalizar-os-casos-de-uso-da-estrutura-organizacional.md) | Documentação | Finalizar os Casos de uso da Estrutura Organizacional | `aprovado` |
| [TASK-DOC-051](documentacao/task-doc-051-finalizar-a-matriz-de-permissoes-da-estrutura-organizacional.md) | Documentação | Finalizar a Matriz de permissões da Estrutura Organizacional | `aprovado` · execução `concluida` |
| [TASK-DOC-052](documentacao/task-doc-052-finalizar-as-regras-de-negocio-da-estrutura-organizacional.md) | Documentação | Finalizar as Regras de negócio da Estrutura Organizacional | `aprovado` |
| [TASK-DOC-053](documentacao/task-doc-053-finalizar-o-readme-dos-contratos-openapi.md) | Documentação | Finalizar o README dos contratos OpenAPI | `aprovado` |
| [TASK-DOC-054](documentacao/task-doc-054-finalizar-o-mapa-do-modulo-de-cadastros-acessos-e-arquivos.md) | Documentação | Finalizar o Mapa do módulo Gestão de cadastros, acessos e arquivos | `aprovado` |
| [TASK-DOC-055](documentacao/task-doc-055-finalizar-os-fluxos-principais-da-estrutura-organizacional.md) | Documentação | Finalizar os Fluxos principais do usuário da Estrutura Organizacional | `aprovado` |
| [TASK-DOC-056](documentacao/task-doc-056-padroes-transversais-das-telas-revisadas.md) | Documentação | Registrar os padrões transversais das telas revisadas | `aprovado` |
| [TASK-DOC-057](documentacao/task-doc-057-filtro-de-situacao-e-status-multiplo-nas-listagens.md) | Documentação | Definir o filtro de situação e o status múltiplo nas listagens | `aprovado` |
| [TASK-DOC-058](documentacao/task-doc-058-endereco-da-propriedade-e-busca-por-cep.md) | Documentação | Definir o endereço da propriedade e a busca por CEP | `aprovado` |
| [TASK-DOC-059](documentacao/task-doc-059-situacao-inicial-e-transicoes-da-propriedade.md) | Documentação | Definir a situação inicial e as transições da propriedade | `aprovado` |
| [TASK-DOC-060](documentacao/task-doc-060-vocabulario-de-regiao.md) | Documentação | Definir o vocabulário de região | `aprovado` |
| [TASK-DOC-061](documentacao/task-doc-061-nome-sugerido-pelo-cnpj.md) | Documentação | Definir o nome sugerido pelo CNPJ | `aprovado` |
| [TASK-DOC-062](documentacao/task-doc-062-formato-e-validacao-de-cnpj-cep-e-telefone.md) | Documentação | Registrar as regras de formato e validação de CNPJ, CEP e telefone | `aprovado` |
| [TASK-DOC-063](documentacao/task-doc-063-formatos-de-imagem-aceitos.md) | Documentação | Unificar os formatos de imagem aceitos | `aprovado` |
| [TASK-DOC-064](documentacao/task-doc-064-historico-e-ver-alteracoes.md) | Documentação | Definir o histórico e o "Ver alterações" da Estrutura Organizacional | `aprovado` |
| [TASK-DOC-065](documentacao/task-doc-065-dados-agregados-e-contadores-exibidos.md) | Documentação | Definir os dados agregados e os contadores exibidos | `aprovado` |
| [TASK-DOC-066](documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md) | Documentação | Definir os bloqueios de inativação e de retirada de vínculo | `aprovado` |
| [TASK-DOC-067](documentacao/task-doc-067-setores-filtro-por-propriedade-cargos-e-relatorio.md) | Documentação | Definir o filtro por propriedade, os cargos no cadastro e o relatório de setores | `aprovado` |
| [TASK-DOC-068](documentacao/task-doc-068-decidir-as-acoes-do-setor-na-propriedade.md) | Documentação | Decidir as ações do setor dentro da propriedade | `aprovado` |
| [TASK-DOC-069](documentacao/task-doc-069-decidir-a-transferencia-em-lote-e-o-vinculo-do-colaborador.md) | Documentação | Decidir a transferência em lote e a cardinalidade do vínculo do colaborador | `aprovado` |
| [TASK-DOC-070](documentacao/task-doc-070-resolver-as-divergencias-das-telas-de-cargos.md) | Documentação | Resolver as divergências das telas de Cargos | `aprovado` |
| [TASK-DOC-071](documentacao/task-doc-071-resolver-as-divergencias-das-telas-de-vinculos.md) | Documentação | Resolver as divergências das telas de Vínculos | `aprovado` |
| [TASK-DOC-072](documentacao/task-doc-072-decidir-a-edicao-e-a-reativacao-de-usuario.md) | Documentação | Decidir a edição de usuário por terceiros e a reativação | `aprovado` |
| [TASK-DOC-073](documentacao/task-doc-073-descrever-as-operacoes-de-opcoes-de-usuarios.md) | Documentação | Descrever no contrato as operações de opções de filtro, convite e transferência de Usuários | `aprovado` |
| [TASK-DOC-074](documentacao/task-doc-074-propor-o-adr-031-de-autenticacao-entre-servicos.md) | Documentação | Propor o ADR-031 de autenticação entre serviços e rotas internas | `aprovado` |
| [TASK-DOC-075](documentacao/task-doc-075-definir-a-avaliacao-do-escopo-das-permissoes.md) | Documentação | Definir a avaliação do escopo das permissões no backend e no aplicativo | `aprovado` |
| [TASK-DOC-076](documentacao/task-doc-076-resolver-as-divergencias-das-telas-de-arquivos.md) | Documentação | Resolver as divergências das telas de Arquivos | `aprovado` |
| [TASK-DOC-077](documentacao/task-doc-077-atualizar-as-referencias-do-figma-para-a-review-telas.md) | Documentação | Atualizar as referências do Figma para a página REVIEW TELAS | `aprovado` |
| [TASK-DOC-078](documentacao/task-doc-078-sincronizar-x-sura-status-dos-contratos-com-o-codigo.md) | Documentação | Sincronizar o `x-sura-status` dos contratos com o código | `aprovado` |
| [TASK-DOC-079](documentacao/task-doc-079-rever-as-tasks-visuais-com-pendencias-ou-conflitos.md) | Documentação | Rever as Tasks visuais aprovadas com pendências resolvidas ou conflitantes | `aprovado` |
| [TASK-DOC-080](documentacao/task-doc-080-higiene-do-acervo.md) | Documentação | Corrigir a higiene do acervo | `aprovado` |
| [TASK-DOC-081](documentacao/task-doc-081-registrar-os-escopos-aceitos-nos-contratos.md) | Documentação | Registrar os escopos aceitos nos contratos de Usuários e de Estrutura Organizacional | `aprovado` |
| [TASK-DOC-082](documentacao/task-doc-082-definir-o-acesso-por-pastas-em-arquivos.md) | Documentação | Definir o acesso por pastas em Arquivos | `aprovado` |
| [TASK-DOC-083](documentacao/task-doc-083-definir-os-responsaveis-de-propriedade-e-de-setor.md) | Documentação | Definir os responsáveis de propriedade e de setor | `aprovado` |
| [TASK-INFRA-001](infraestrutura/task-infra-001-arquivar-auditoria-em-s3-com-object-lock.md) | Infraestrutura | Arquivar a auditoria no S3 com Object Lock | `aprovado` |
| [TASK-INFRA-002](infraestrutura/task-infra-002-provisionar-elasticache-serverless.md) | Infraestrutura | Provisionar o ElastiCache Serverless por ambiente | `aprovado` |
| [TASK-INFRA-003](infraestrutura/task-infra-003-compor-o-ambiente-de-desenvolvimento-local.md) | Infraestrutura | Compor o ambiente de desenvolvimento local | `aprovado` · execução `concluida` |
| [TASK-INFRA-004](infraestrutura/task-infra-004-estruturar-a-infraestrutura-em-terraform.md) | Infraestrutura | Estruturar a infraestrutura em Terraform | `aprovado` |
| [TASK-INFRA-005](infraestrutura/task-infra-005-contratar-a-aws-e-configurar-as-contas.md) | Infraestrutura | Contratar a AWS e configurar as contas do SURA | `aprovado` |
| [TASK-INFRA-006](infraestrutura/task-infra-006-definir-o-servico-de-varredura-antimalware.md) | Infraestrutura | Definir e contratar o serviço de varredura antimalware | `aprovado` |
| [TASK-INFRA-007](infraestrutura/task-infra-007-definir-o-servico-de-envio-de-e-mail.md) | Infraestrutura | Definir e contratar o serviço de envio de e-mail | `aprovado` |
| [TASK-INFRA-008](infraestrutura/task-infra-008-provisionar-a-rede-dos-ambientes.md) | Infraestrutura | Provisionar a rede dos ambientes AWS | `aprovado` |
| [TASK-INFRA-009](infraestrutura/task-infra-009-provisionar-api-gateway-e-waf.md) | Infraestrutura | Provisionar o API Gateway e o WAF por ambiente | `aprovado` |
| [TASK-INFRA-010](infraestrutura/task-infra-010-provisionar-buckets-de-arquivos.md) | Infraestrutura | Provisionar os buckets de arquivos por ambiente | `aprovado` |
| [TASK-INFRA-011](infraestrutura/task-infra-011-definir-dominio-e-dns.md) | Infraestrutura | Definir e registrar o domínio público e o provedor de DNS | `aprovado` |
| [TASK-INFRA-012](infraestrutura/task-infra-012-contratar-contas-das-lojas-de-aplicativo.md) | Infraestrutura | Contratar as contas de desenvolvedor das lojas de aplicativo | `aprovado` |
| [TASK-INFRA-013](infraestrutura/task-infra-013-definir-repositorio-e-ci-cd.md) | Infraestrutura | Definir e contratar a plataforma de repositórios e CI/CD | `aprovado` |
| [TASK-INFRA-014](infraestrutura/task-infra-014-definir-plano-de-suporte-aws.md) | Infraestrutura | Definir e contratar o plano de suporte da AWS | `aprovado` |
| [TASK-INFRA-015](infraestrutura/task-infra-015-ponto-de-entrada-unico-no-ambiente-local.md) | Infraestrutura | Ponto de entrada único no ambiente de desenvolvimento local | `aprovado` · execução `concluida` |
| [TASK-INFRA-016](infraestrutura/task-infra-016-servico-de-arquivos-no-ambiente-local.md) | Infraestrutura | Serviço de Arquivos e rotina da quarentena no ambiente local | `aprovado` · execução `concluida` |
| [TASK-INFRA-017](infraestrutura/task-infra-017-remover-o-frontend-web-desatualizado.md) | Infraestrutura | Remover do `SURA` o frontend web desatualizado | `aprovado` |
| [TASK-INFRA-018](infraestrutura/task-infra-018-autenticacao-e-cors-no-ponto-de-entrada-local.md) | Infraestrutura | Encaminhar a autenticação e liberar o CORS no ponto de entrada local | `aprovado` · execução `concluida` |
| [TASK-INFRA-019](infraestrutura/task-infra-019-servicos-reais-no-ambiente-local.md) | Infraestrutura | Ligar os serviços reais entre si no ambiente local | `aprovado` · execução `concluida` |
| [TASK-ORG-001](backend/task-org-001-foto-da-propriedade-por-filed.md) | Backend | Vincular a foto da propriedade por `photoFileId` | `aprovado` |
| [TASK-ORG-002](backend/task-org-002-controle-otimista-e-vinculo-de-setores.md) | Backend | Controle otimista e vínculo atômico de setores | `aprovado` |
| [TASK-ORG-003](backend/task-org-003-exportacao-csv-localizada.md) | Backend | Exportação CSV localizada com auditoria | `aprovado` |
| [TASK-ORG-004](backend/task-org-004-catalogo-de-cargos-em-rota-propria.md) | Backend | Catálogo de cargos em rota própria com ciclo completo | `aprovado` |
| [TASK-ORG-005](backend/task-org-005-consulta-de-vinculos-e-contagens.md) | Backend | Consultar vínculos e contagens no Serviço de Usuários | `aprovado` · execução `concluida` |
| [TASK-ORG-006](frontend/task-org-006-ajustes-do-aplicativo-de-estrutura.md) | Frontend | Ajustar o aplicativo às decisões de Estrutura Organizacional | `aprovado` · execução `concluida` |
| [TASK-ORG-007](backend/task-org-007-expor-papeis-e-permissoes-a-auth-api.md) | Backend | Expor à Auth API os papéis e as permissões do usuário | `obsoleto` |
| [TASK-ORG-008](backend/task-org-008-implementar-cadastro-e-manutencao-de-propriedades.md) | Backend | Implementar o cadastro e a manutenção de propriedades | `aprovado` · execução `concluida` |
| [TASK-ORG-009](backend/task-org-009-implementar-cadastro-e-manutencao-de-setores.md) | Backend | Implementar o cadastro e a manutenção de setores | `aprovado` · execução `concluida` |
| [TASK-ORG-010](backend/task-org-010-implementar-vinculo-de-cargos-ao-setor.md) | Backend | Implementar o vínculo de cargos ao setor | `aprovado` · execução `concluida` |
| [TASK-ORG-011](backend/task-org-011-implementar-busca-na-estrutura-organizacional.md) | Backend | Implementar a busca de propriedades, setores e cargos | `aprovado` |
| [TASK-ORG-012](frontend/task-org-012-telas-de-propriedades.md) | Frontend | Implementar as telas de propriedades | `aprovado` · execução `concluida` |
| [TASK-ORG-013](frontend/task-org-013-telas-de-setores-e-cargos.md) | Frontend | Implementar as telas de setores e cargos | `aprovado` · execução `concluida` |
| [TASK-ORG-014](backend/task-org-014-ajustar-cadastro-de-propriedades-as-decisoes-do-mvp.md) | Backend | Ajustar o cadastro de propriedades às decisões do MVP | `aprovado` · execução `concluida` |
| [TASK-ORG-015](backend/task-org-015-integrar-setores-tipos-de-propriedade-e-cargos.md) | Backend | Integrar setores, tipos de propriedade e cargos no serviço de Estrutura Organizacional | `aprovado` |
| [TASK-ORG-017](backend/task-org-017-filtro-sectortype-pelos-setores-do-cargo.md) | Backend | Filtro `sectorType` do catálogo de cargos pelos setores que listam o cargo | `aprovado` · execução `concluida` |
| [TASK-ORG-018](frontend/task-org-018-telas-de-vinculos.md) | Frontend | Implementar as telas de Vínculos | `aprovado` · execução `concluida` |
| [TASK-ORG-019](backend/task-org-019-gerar-codigo-interno-do-setor.md) | Backend | Gerar o código interno do setor | `aprovado`  · execução `concluida` |
| [TASK-ORG-020](backend/task-org-020-opcoes-do-formulario-e-responsaveis-de-propriedade.md) | Backend | Implementar as opções do formulário e a busca de responsáveis de propriedade | `aprovado` · execução `concluida` |
| [TASK-ORG-021](backend/task-org-021-retirar-cargos-do-cadastro-de-setor.md) | Backend | Retirar os cargos do cadastro de setor no `org-api` | `aprovado` · execução `concluida` |
| [TASK-ORG-022](backend/task-org-022-vincular-foto-da-propriedade-no-servico-de-arquivos.md) | Backend | Vincular a foto da propriedade no Serviço de Arquivos | `aprovado` · execução `concluida` |
| [TASK-ORG-023](backend/task-org-023-reativar-setor-e-propriedade.md) | Backend | Reativar setor e propriedade no org-api | `aprovado` · execução `concluida` |
| [TASK-ORG-024](frontend/task-org-024-reativar-cargo-setor-e-propriedade-no-aplicativo.md) | Frontend | Reativar cargo, setor e propriedade no aplicativo | `aprovado` · execução `concluida` |
| [TASK-ORG-025](frontend/task-org-025-preencher-endereco-da-propriedade-pelo-cep.md) | Frontend | Preencher o endereço da propriedade pelo CEP no aplicativo | `aprovado` · execução `concluida` |
| [TASK-ORG-026](backend/task-org-026-contagem-de-colaboradores-e-ranking-de-presenca-dos-setores.md) | Backend | Contar colaboradores dos setores e expor o ranking de presença | `aprovado` · execução `concluida` |
| [TASK-ORG-027](frontend/task-org-027-ajustes-do-aplicativo-vistos-no-teste-sem-mocks.md) | Frontend | Ajustes do aplicativo de Estrutura vistos no teste sem mocks | `aprovado` · execução `concluida` |
| [TASK-ORG-029](frontend/task-org-029-atualizar-a-lista-de-propriedades.md) | Frontend | Atualizar a lista de propriedades conforme a revisão de telas | `aprovado` |
| [TASK-ORG-030](frontend/task-org-030-atualizar-o-cadastro-de-propriedade.md) | Frontend | Atualizar o cadastro de propriedade conforme a revisão de telas | `aprovado` |
| [TASK-ORG-031](frontend/task-org-031-atualizar-o-detalhe-e-a-inativacao-da-propriedade.md) | Frontend | Atualizar o detalhe e a inativação de propriedade conforme a revisão de telas | `aprovado` |
| [TASK-ORG-032](frontend/task-org-032-atualizar-a-edicao-de-propriedade.md) | Frontend | Atualizar a edição de propriedade conforme a revisão de telas | `aprovado` |
| [TASK-ORG-033](frontend/task-org-033-atualizar-os-setores-do-tipo-de-propriedade.md) | Frontend | Atualizar a tela de setores do tipo de propriedade conforme a revisão de telas | `aprovado` |
| [TASK-ORG-034](frontend/task-org-034-atualizar-colaboradores-vinculados-e-transferencia.md) | Frontend | Atualizar os colaboradores vinculados e a transferência conforme a revisão de telas | `aprovado` |
| [TASK-ORG-035](frontend/task-org-035-atualizar-o-setor-na-propriedade.md) | Frontend | Atualizar as telas de setor na propriedade conforme a revisão de telas | `aprovado` |
| [TASK-ORG-036](frontend/task-org-036-atualizar-a-lista-de-setores.md) | Frontend | Atualizar a lista de setores conforme a revisão de telas | `aprovado` |
| [TASK-ORG-037](frontend/task-org-037-atualizar-o-cadastro-de-setor.md) | Frontend | Atualizar o cadastro de setor conforme a revisão de telas | `aprovado` |
| [TASK-ORG-038](frontend/task-org-038-atualizar-o-detalhe-e-a-inativacao-do-setor.md) | Frontend | Atualizar o detalhe e a inativação de setor conforme a revisão de telas | `aprovado` |
| [TASK-ORG-039](frontend/task-org-039-atualizar-a-edicao-de-setor.md) | Frontend | Atualizar a edição de setor conforme a revisão de telas | `aprovado` |
| [TASK-ORG-040](frontend/task-org-040-atualizar-o-relatorio-de-setores.md) | Frontend | Atualizar o relatório de setores conforme a revisão de telas | `aprovado` |
| [TASK-ORG-041](frontend/task-org-041-atualizar-a-lista-de-cargos.md) | Frontend | Atualizar a lista de cargos conforme a revisão de telas | `aprovado` |
| [TASK-ORG-042](frontend/task-org-042-atualizar-o-cadastro-de-cargo.md) | Frontend | Atualizar o cadastro de cargo conforme a revisão de telas | `aprovado` |
| [TASK-ORG-043](frontend/task-org-043-atualizar-o-detalhe-e-a-inativacao-do-cargo.md) | Frontend | Atualizar o detalhe e a inativação de cargo conforme a revisão de telas | `aprovado` |
| [TASK-ORG-044](frontend/task-org-044-atualizar-a-edicao-de-cargo.md) | Frontend | Atualizar a edição de cargo conforme a revisão de telas | `aprovado` |
| [TASK-ORG-045](frontend/task-org-045-atualizar-o-menu-e-os-tipos-de-vinculo.md) | Frontend | Atualizar o menu e os tipos de vínculo conforme a revisão de telas | `aprovado` |
| [TASK-ORG-046](frontend/task-org-046-atualizar-os-setores-do-tipo-de-propriedade-em-vinculos.md) | Frontend | Atualizar os setores do tipo de propriedade em Vínculos conforme a revisão de telas | `aprovado` |
| [TASK-ORG-047](frontend/task-org-047-atualizar-os-cargos-do-setor-em-vinculos.md) | Frontend | Atualizar os cargos do setor em Vínculos conforme a revisão de telas | `aprovado` |
| [TASK-ORG-048](frontend/task-org-048-atualizar-o-cargo-superior-em-vinculos.md) | Frontend | Atualizar o cargo superior em Vínculos conforme a revisão de telas | `aprovado` |
| [TASK-ORG-049](frontend/task-org-049-ajustar-os-cadastros-de-setor-e-de-cargo-sem-vinculos.md) | Frontend | Ajustar os cadastros de setor e de cargo sem os vínculos conforme a revisão de telas | `aprovado` |
| [TASK-ORG-050](backend/task-org-050-status-multiplo-nas-listagens.md) | Backend | Aceitar status múltiplo nas listagens | `aprovado` |
| [TASK-ORG-051](backend/task-org-051-endereco-estruturado-e-busca-de-cep-da-propriedade.md) | Backend | Implementar o endereço estruturado e a busca de CEP da propriedade | `aprovado` |
| [TASK-ORG-052](backend/task-org-052-transicao-de-situacao-da-propriedade.md) | Backend | Implementar a transição de situação da propriedade | `aprovado` |
| [TASK-ORG-053](backend/task-org-053-vocabulario-de-regiao.md) | Backend | Aplicar o vocabulário de região da propriedade | `aprovado` |
| [TASK-ORG-054](backend/task-org-054-consulta-de-cnpj.md) | Backend | Implementar a consulta de CNPJ | `aprovado` |
| [TASK-ORG-055](backend/task-org-055-validacoes-de-formato-no-backend.md) | Backend | Validar CNPJ, CEP e telefone no backend | `aprovado` |
| [TASK-ORG-056](backend/task-org-056-conformidade-do-org-api-com-o-contrato-de-propriedades.md) | Backend | Adequar o org-api ao contrato de Propriedades | `aprovado` |
| [TASK-ORG-057](backend/task-org-057-arvore-de-cargos.md) | Backend | Implementar a árvore de cargos | `aprovado` |
| [TASK-ORG-058](backend/task-org-058-operacoes-de-historico.md) | Backend | Implementar o histórico de propriedades, setores e cargos | `aprovado` |
| [TASK-ORG-059](backend/task-org-059-dados-agregados-e-contadores.md) | Backend | Disponibilizar os dados agregados e os contadores das telas | `aprovado` |
| [TASK-ORG-060](backend/task-org-060-bloqueios-de-inativacao-e-retirada.md) | Backend | Completar os bloqueios de inativação e de retirada de vínculo | `aprovado` |
| [TASK-ORG-061](backend/task-org-061-filtro-por-propriedade-e-relatorio-de-setores.md) | Backend | Implementar o filtro por propriedade e o relatório de setores decididos | `aprovado` |
| [TASK-ORG-062](backend/task-org-062-coluna-propriedades-no-csv-de-setores.md) | Backend | Preencher a coluna Propriedades no CSV de setores | `aprovado` |
| [TASK-ORG-063](backend/task-org-063-setor-na-propriedade.md) | Backend | Implementar as operações do setor na propriedade | `aprovado` |
| [TASK-ORG-064](frontend/task-org-064-implementar-o-mecanismo-de-rascunho-dos-formularios.md) | Frontend | Implementar o mecanismo de rascunho dos formulários | `aprovado` |
| [TASK-ORG-065](frontend/task-org-065-remover-mocks-e-vocabularios-fixos-do-codigo-de-producao.md) | Frontend | Remover dependências de mock e vocabulários fixos do código de produção | `aprovado` |
| [TASK-ORG-066](frontend/task-org-066-integrar-o-setor-na-propriedade-com-a-api.md) | Frontend | Integrar o setor na propriedade com a API real | `aprovado` |
| [TASK-ORG-067](frontend/task-org-067-excluir-descendentes-do-seletor-de-cargo-superior.md) | Frontend | Excluir o próprio cargo e os descendentes do seletor de cargo superior | `aprovado` |
| [TASK-USER-003](backend/task-user-003-consulta-de-vinculos-e-contagens.md) | Backend | Expor a consulta de vínculos e contagens no Serviço de Usuários | `aprovado` · execução `concluida` |
| [TASK-USER-004](backend/task-user-004-manter-perfis-e-expor-a-auth-api.md) | Backend | Manter perfis e expô-los à Auth API | `aprovado` · execução `concluida` |
| [TASK-USER-005](backend/task-user-005-implementar-cadastro-de-usuario.md) | Backend | Implementar o convite de funcionário com vínculo oficial | `aprovado` · execução `concluida` |
| [TASK-USER-006](backend/task-user-006-implementar-listagem-detalhe-e-busca-de-usuarios.md) | Backend | Implementar a listagem, o detalhe e a busca de usuários | `aprovado` · execução `concluida` |
| [TASK-USER-007](backend/task-user-007-registrar-motivo-na-inativacao.md) | Backend | Registrar o motivo na inativação de usuário | `aprovado` · execução `concluida` |
| [TASK-USER-008](frontend/task-user-008-telas-de-usuarios.md) | Frontend | Implementar as telas de usuários | `aprovado` · execução `concluida` |
| [TASK-USER-010](backend/task-user-010-manter-perfis-do-cargo.md) | Backend | Manter os perfis do cargo | `aprovado` · execução `concluida` |
| [TASK-USER-011](backend/task-user-011-buscar-candidatos-a-responsavel-de-propriedade.md) | Backend | Expor a busca de candidatos a responsável de propriedade no Serviço de Usuários | `aprovado` · execução `concluida` |
| [TASK-USER-012](backend/task-user-012-contar-vinculos-por-setor.md) | Backend | Contar usuários e convites por setor, consultar os cargos distintos por propriedade e bloquear a retirada de setor do tipo | `aprovado` · execução `concluida` |
| [TASK-USER-013](frontend/task-user-013-consumir-user-api-real-no-aplicativo.md) | Frontend | Consumir no aplicativo o Serviço de Usuários real | `aprovado` · execução `concluida` |
| [TASK-USER-014](backend/task-user-014-registrar-catalogo-de-permissoes-de-usuarios.md) | Backend | Registrar o catálogo de permissões de Usuários | `aprovado` · execução `concluida` |
| [TASK-USER-015](backend/task-user-015-consultar-perfis-e-substituir-permissoes.md) | Backend | Consultar perfis e substituir as permissões do perfil | `aprovado` · execução `concluida` |
| [TASK-USER-016](backend/task-user-016-consultar-endereco-por-cep.md) | Backend | Consultar endereço pelo CEP no Serviço de Usuários | `aprovado` · execução `concluida` |
| [TASK-USER-017](backend/task-user-017-transferir-usuario.md) | Backend | Transferir usuário de propriedade ou de setor | `aprovado` · execução `concluida` |
| [TASK-USER-018](frontend/task-user-018-transferir-usuario-no-aplicativo.md) | Frontend | Transferir usuário no aplicativo | `aprovado` · execução `concluida` |
| [TASK-USER-019](frontend/task-user-019-tratar-cargo-sem-perfil-no-convite.md) | Frontend | Tratar no convite a recusa por cargo sem perfil | `aprovado` · execução `concluida` |
| [TASK-USER-020](backend/task-user-020-deixar-de-enviar-o-e-mail-de-download.md) | Backend | Deixar de enviar o e-mail de download no convite | `aprovado` · execução `concluida` |
| [TASK-USER-021](backend/task-user-021-perfil-proprio-e-autocadastro.md) | Backend | Implementar o perfil próprio e o autocadastro no Serviço de Usuários | `aprovado` · execução `concluida` |
| [TASK-USER-022](frontend/task-user-022-autocadastro-na-api-real.md) | Frontend | Consumir o perfil próprio e o autocadastro reais no aplicativo | `aprovado` · execução `concluida` |
| [TASK-USER-023](frontend/task-user-023-atualizar-a-lista-de-usuarios.md) | Frontend | Atualizar a lista de usuários conforme a revisão de telas | `aprovado` |
| [TASK-USER-024](frontend/task-user-024-atualizar-o-convite-de-colaborador.md) | Frontend | Atualizar o convite de colaborador conforme a revisão de telas | `aprovado` |
| [TASK-USER-025](frontend/task-user-025-atualizar-os-convites-pendentes.md) | Frontend | Atualizar os convites pendentes conforme a revisão de telas | `aprovado` |
| [TASK-USER-026](frontend/task-user-026-atualizar-o-detalhe-do-usuario.md) | Frontend | Atualizar o detalhe do usuário conforme a revisão de telas | `aprovado` |
| [TASK-USER-027](frontend/task-user-027-implementar-a-edicao-do-usuario.md) | Frontend | Implementar a edição do usuário conforme a revisão de telas | `aprovado` |
| [TASK-USER-028](frontend/task-user-028-atualizar-a-inativacao-do-usuario.md) | Frontend | Atualizar a inativação do usuário conforme a revisão de telas | `aprovado` |
| [TASK-USER-029](frontend/task-user-029-atualizar-o-autocadastro-no-primeiro-acesso.md) | Frontend | Atualizar o autocadastro no primeiro acesso conforme a revisão de telas | `aprovado` |
| [TASK-USER-030](backend/task-user-030-transferencia-em-lote.md) | Backend | Implementar a transferência em lote | `aprovado` |
| [TASK-USER-031](backend/task-user-031-edicao-e-reativacao-de-usuario.md) | Backend | Implementar a edição e a reativação de usuário | `aprovado` |
| [TASK-USER-032](backend/task-user-032-conformidade-do-users-api-com-o-contrato-de-usuarios.md) | Backend | Adequar o users-api ao contrato de Usuários | `aprovado` |
| [TASK-USER-033](backend/task-user-033-operacoes-de-opcoes-de-filtro-convite-e-transferencia.md) | Backend | Implementar as opções de filtro, de convite e de transferência | `aprovado` |
| [TASK-USER-034](backend/task-user-034-autenticacao-entre-servicos-e-rotas-internas.md) | Backend | Proteger as rotas internas com a autenticação entre serviços | `aprovado` |
| [TASK-USER-035](backend/task-user-035-avaliacao-do-escopo-das-permissoes.md) | Backend | Avaliar o escopo das permissões no org-api e no users-api | `aprovado` |
| [TASK-USER-036](frontend/task-user-036-aplicar-permissoes-e-escopo-no-aplicativo.md) | Frontend | Aplicar as permissões e o escopo no aplicativo | `aprovado` |
| [TASK-USER-037](frontend/task-user-037-usar-as-operacoes-de-opcoes-e-o-status-multiplo.md) | Frontend | Usar as operações de opções e o status múltiplo do servidor | `aprovado` |
| [TASK-USER-038](frontend/task-user-038-integrar-a-edicao-e-a-reativacao-de-usuario.md) | Frontend | Integrar a edição e a reativação de usuário | `aprovado` |
| [TASK-UX-009](ux-ui/task-ux-009-desbloqueio-local-e-remocao-da-confirmacao.md) | UX/UI | Especificar o desbloqueio local e remover o fluxo de confirmação de atividade | `aprovado` |
| [TASK-UX-010](ux-ui/task-ux-010-disponibilizar-referencias-do-figma-no-repositorio.md) | UX/UI | Disponibilizar no repositório as referências do Figma e os wireframes | `aprovado` · execução `concluida` |
| [TASK-UX-011](ux-ui/task-ux-011-especificar-telas-de-estrutura-organizacional.md) | UX/UI | Especificar as telas de Estrutura Organizacional do MVP | `aprovado` · execução `concluida` |
| [TASK-UX-012](ux-ui/task-ux-012-especificar-telas-de-usuarios.md) | UX/UI | Especificar as telas de Usuários do MVP | `aprovado` |
| [TASK-UX-013](ux-ui/task-ux-013-especificar-telas-de-arquivos.md) | UX/UI | Especificar as telas de Arquivos do MVP | `aprovado` |
| [TASK-UX-014](ux-ui/task-ux-014-definir-mensagens-de-estrutura-organizacional.md) | UX/UI | Definir o conteúdo e as mensagens das telas de Estrutura Organizacional | `aprovado` |
| [TASK-UX-015](ux-ui/task-ux-015-criar-as-telas-de-vinculos-em-alta-fidelidade.md) | UX/UI | Criar as telas de Vínculos em alta fidelidade | `aprovado` |
| [TASK-UX-016](ux-ui/task-ux-016-especificar-as-telas-de-vinculos.md) | UX/UI | Especificar as telas de Vínculos | `aprovado` |
| [TASK-UX-017](ux-ui/task-ux-017-wireframe-do-e-mail-do-codigo-de-recuperacao.md) | UX/UI | Criar o wireframe do e-mail do código de recuperação de senha | `aprovado` · execução `concluida` |
| [TASK-UX-018](ux-ui/task-ux-018-especificar-reativacao-e-preenchimento-por-cep-em-estrutura.md) | UX/UI | Especificar a reativação e o preenchimento do endereço pelo CEP em Estrutura Organizacional | `aprovado` |
| [TASK-UX-019](ux-ui/task-ux-019-especificar-a-transferencia-de-usuario.md) | UX/UI | Especificar a transferência de usuário | `aprovado` |
| [TASK-UX-020](ux-ui/task-ux-020-aplicar-as-leis-de-ux-nas-telas.md) | UX/UI | Atualizar as telas para cumprirem as leis de UX | `aprovado` · execução `concluida` |
| [TASK-UX-021](ux-ui/task-ux-021-criar-as-telas-posteriores-ao-mvp.md) | UX/UI | Criar as telas posteriores ao MVP | `aprovado` · execução `concluida` |

As Tasks com `status: rascunho` estão em elaboração em `rascunhos/` e não valem como requisito ou decisão até sua validação humana e promoção ao acervo. Os links apontam para o caminho de destino em `docs/09-tasks/`, que passa a existir na promoção.

As Tasks `TASK-AUTH-015`, `TASK-AUTH-016`, `TASK-AUTH-017`, `TASK-AUTH-023` e `TASK-AUTH-025` a `TASK-AUTH-028` foram validadas e promovidas ao acervo; a `TASK-AUTH-015` foi aprovada em 2026-09-23 e as demais em 2026-09-24.

As Tasks `TASK-AUTH-019`, `TASK-AUTH-020`, `TASK-AUTH-024`, `TASK-DOC-019` a `TASK-DOC-028`, `TASK-ORG-006` e `TASK-UX-009` foram validadas e promovidas ao acervo em 2026-09-25.

A `TASK-AUTH-019` foi concluída em 2026-10-01, com ajustes da abertura do aplicativo feitos além do escopo e registrados na própria Task.

As Tasks `TASK-ARQ-001`, `TASK-ARQ-002`, `TASK-AUTH-014`, `TASK-AUTH-018`, `TASK-AUTH-021`, `TASK-AUTH-022`, `TASK-DOC-029` a `TASK-DOC-031`, `TASK-INFRA-001` a `TASK-INFRA-014`, `TASK-ORG-001` a `TASK-ORG-005`, `TASK-ORG-007` e `TASK-USER-001` foram validadas e promovidas ao acervo em 2026-09-29.

A `TASK-AUTH-016` foi revisada durante a execução e concluída em 2026-09-30. A revogação após a alteração de senha passou para a `TASK-AUTH-032`, validada e promovida ao acervo em 2026-10-01.

As Tasks `TASK-DOC-034` a `TASK-DOC-036`, que elaboram os Overviews de Estrutura Organizacional, Usuários e Arquivos, foram validadas e promovidas ao acervo em 2026-10-02. As três dependem do inventário de funcionalidades da [TASK-DOC-032](documentacao/task-doc-032-definir-funcionalidades-de-usuarios-estrutura-e-arquivos.md).

As revisões de 2026-10-02 do ADR-007 e do ADR-013, que passam perfis e permissões ao Serviço de Usuários e abrem a lista de papéis, foram aprovadas e promovidas ao acervo em 2026-10-03. Delas decorrem a `TASK-USER-004`, que substitui a `TASK-ORG-007`, agora obsoleta, e a `TASK-DOC-037`, além de novas versões das `TASK-AUTH-018`, `TASK-AUTH-026`, `TASK-AUTH-030`, `TASK-DOC-021`, `TASK-DOC-023`, `TASK-DOC-030`, `TASK-DOC-031`, `TASK-DOC-034` e `TASK-DOC-035`. Todas foram validadas e promovidas ao acervo em 2026-10-02.

As Tasks `TASK-ORG-008` a `TASK-ORG-013`, `TASK-USER-005` a `TASK-USER-008`, `TASK-ARQ-003` a `TASK-ARQ-005`, `TASK-DOC-038` a `TASK-DOC-040` e `TASK-UX-011` a `TASK-UX-013` decorrem das Feature Specs incluídas no recorte do MVP do inventário da TASK-DOC-032, serão desenvolvidas ao longo das sprints e foram validadas e promovidas ao acervo em 2026-10-03. Em cada módulo, o contrato e a especificação de UX/UI vêm antes do backend e do frontend.

A `TASK-DOC-017` foi promovida e depois **devolvida** a `rascunhos/` em 2026-09-23, por escopo defasado: sua versão aprovada cobria três ADRs, e outros seis passaram a incidir sobre o mesmo contrato. A versão atual consolida as nove decisões, incluindo a revisão do ADR-006, e foi aprovada e promovida novamente em 2026-09-24.

As Tasks `TASK-AUTH-014` a `TASK-AUTH-020`, `TASK-DOC-017` a `TASK-DOC-019` e `TASK-UX-009` decorrem do [ADR-005](../02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md), do [ADR-006](../02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md) e do [ADR-007](../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), aprovados em 2026-09-23.

As Tasks `TASK-AUTH-021` a `TASK-AUTH-025`, `TASK-DOC-020`, `TASK-INFRA-001` e `TASK-INFRA-002` decorrem do [ADR-008](../02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md), do [ADR-009](../02-arquitetura/adrs/ADR-009-redis-para-limite-de-requisicoes-e-cache.md), do [ADR-010](../02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md), do [ADR-011](../02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md) e do [ADR-012](../02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md), aprovados em 2026-09-23.

As Tasks `TASK-AUTH-026` a `TASK-AUTH-028` e `TASK-DOC-021` decorrem do [ADR-013](../02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md), do [ADR-014](../02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md) e do [ADR-019](../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md), aprovados em 2026-09-23.

As Tasks `TASK-ARQ-001`, `TASK-ORG-001` a `TASK-ORG-006`, `TASK-DOC-022` e `TASK-DOC-023` decorrem do [ADR-015](../02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md), do [ADR-016](../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md), do [ADR-017](../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md), do [ADR-018](../02-arquitetura/adrs/ADR-018-exportacao-csv-direta-localizada.md) e do [ADR-020](../02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md), aprovados em 2026-09-23.

As Tasks `TASK-AUTH-029`, `TASK-AUTH-030`, `TASK-DOC-029` e `TASK-USER-001` decorrem do [ADR-025](../02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md) e foram validadas e promovidas ao acervo em 2026-09-28, junto dele. A `TASK-AUTH-030` depende da `TASK-AUTH-029` e da `TASK-DOC-029`, e só chega a homologação junto da `TASK-USER-001`.

`TASK-INFRA-001` inaugurou o prefixo `INFRA`, `TASK-ORG-001` inaugurou `ORG`, para Estrutura Organizacional, `TASK-ARQ-001` inaugurou `ARQ`, para Arquivos, e `TASK-USER-001` inaugurou `USER`, para Usuários, todos seguindo o padrão `TASK-<MODULO-OU-AREA>-<NNN>`.

A `TASK-AUTH-023` e a `TASK-AUTH-024` são duas metades da mesma entrega e precisam ser implantadas em sequência, backend primeiro. As Tasks de Estrutura Organizacional dependem da `TASK-DOC-038`, que atualiza o contrato do módulo.

Em 2026-10-05, a `TASK-DOC-022` foi incorporada à `TASK-DOC-038`, que passou a reunir as decisões de 2026-09-23 e as operações exigidas pelas features do MVP no mesmo contrato. A `TASK-DOC-022` está obsoleta e é mantida por histórico.

A `TASK-INFRA-005` contrata a AWS e cria as contas; sem ela, nenhuma task que provisiona ou implanta recursos na AWS pode ser concluída. A `TASK-ARQ-002` usa uma varredura antimalware simulada no ambiente local, e a integração com o serviço real depende da `TASK-INFRA-006`, que o escolhe. A `TASK-AUTH-027` depende da `TASK-INFRA-007`, que escolhe o serviço de envio de e-mail.

As Tasks `TASK-DOC-030`, `TASK-DOC-031`, `TASK-DOC-033`, `TASK-ORG-007`, `TASK-USER-003` e `TASK-INFRA-008` a `TASK-INFRA-014` foram criadas para resolver dependências de outras tasks. Cada task registra, na seção `Dependências`, o que a bloqueia e o que ela desbloqueia. As principais cadeias são:

- **contratos:** a `TASK-DOC-033` (Arquivos) desbloqueia a `TASK-ARQ-001`, a `TASK-ARQ-002` e a `TASK-ORG-001`; a `TASK-DOC-030` (Usuários) desbloqueia a `TASK-USER-003` e a `TASK-ORG-005`; e desbloqueia também a `TASK-DOC-031` (perfis e permissões), que desbloqueia a `TASK-USER-004`, a `TASK-AUTH-018` e a `TASK-AUTH-021`;
- **autorização:** a `TASK-AUTH-018` depende da `TASK-USER-004` e, por verificar permissões pela Auth API, bloqueia a `TASK-AUTH-021` e a `TASK-ORG-003`. A `TASK-ORG-002` e a `TASK-ORG-004` foram concluídas sem essa dependência: os critérios de permissão delas passaram para a `TASK-AUTH-018`;
- **infraestrutura AWS:** a `TASK-INFRA-008` (rede) desbloqueia a `TASK-INFRA-002` e a `TASK-INFRA-009`; a `TASK-INFRA-009` (API Gateway) desbloqueia a `TASK-AUTH-022`; e a `TASK-INFRA-010` (buckets de arquivos) desbloqueia a `TASK-ARQ-001` e a `TASK-INFRA-006`;
- **contratações ainda não pagas:** a `TASK-INFRA-011` (domínio e DNS) desbloqueia a `TASK-INFRA-009` e a `TASK-INFRA-007`; a `TASK-INFRA-013` (repositórios e CI/CD) desbloqueia a `TASK-INFRA-004`; a `TASK-INFRA-012` (lojas de aplicativo) e a `TASK-INFRA-014` (suporte da AWS) não bloqueiam nenhuma task existente.

Os identificadores `TASK-AUTH-001` a `TASK-AUTH-013`, `TASK-DOC-001` a `TASK-DOC-014` e `TASK-UX-001` a `TASK-UX-008` pertenceram a Tasks removidas do repositório e não devem ser reutilizados.

## Identificadores e nomes de arquivo

Utilize o padrão de identificador definido no [Guia para agentes de IA](../00-governanca/guia-para-agentes-de-ia.md#10-identificadores-e-rastreabilidade):

```text
TASK-<MODULO-OU-AREA>-<NNN>
```

A sequência numérica pertence ao módulo ou à área, não à categoria. Antes de criar uma task, pesquise o prefixo no repositório, identifique a maior sequência válida e não reutilize números removidos.

O arquivo recebe o nome do identificador em minúsculas, seguido de um título curto:

```text
docs/09-tasks/backend/task-auth-001-implementar-login-por-credenciais.md
docs/09-tasks/ux-ui/task-ux-001-documentar-fluxos-de-usuario.md
```

## Estrutura da task

Utilize a estrutura definida na seção [8.1 do Guia para agentes de IA](../00-governanca/guia-para-agentes-de-ia.md#81-task-ou-especificação-de-desenvolvimento):

```markdown
# TASK-<MODULO>-<NUMERO> — <Título>

## Objetivo

## Contexto

## Escopo

## Fora do escopo

## Regras e referências

## Requisitos técnicos

## Critérios de aceite

## Pendências
```

Tasks transversais de UX/UI e de documentação podem substituir os requisitos técnicos por dependências e entregáveis.

## Rastreabilidade

Cada task deve informar, em `Contexto` ou em `Regras e referências`:

- o módulo ou a área a que pertence;
- a Feature Spec de origem, por identificador e link relativo, quando existir;
- requisitos funcionais e regras de negócio por identificador, como `RF-...` e `RN-...`;
- contratos, ADRs e demais documentos internos por link relativo;
- as tasks relacionadas em outras categorias, quando a entrega for compartilhada.

No sentido inverso, a Feature Spec e o `README.md` do módulo devem apontar para as tasks correspondentes por link relativo, já que as tasks não ficam mais dentro do diretório do módulo.

## Criação de uma task

1. Confirme que a entrega é curta, executável e verificável; se não for, divida-a.
2. Identifique a categoria e o módulo ou a área.
3. Pesquise o prefixo do identificador e defina o próximo número.
4. Crie o arquivo em `rascunhos/09-tasks/<categoria>/`, na branch de trabalho.
5. Escreva critérios de aceite objetivos e verificáveis, cobrindo sucesso e erros relevantes.
6. Registre como `PENDENTE` o que depender de decisão humana.
7. Inclua a task no índice deste documento.
8. Aprove, promova para o subdiretório da categoria e abra o pull request, conforme o [Fluxo de alteração do acervo](../00-governanca/fluxo-de-alteracao-do-acervo.md).

---

**Área:** [Governança](../00-governanca/areas/area-governanca.md)
