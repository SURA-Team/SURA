# Arquitetura

## Visão geral

O S.U.R.A. é uma aplicação Expo/React Native que atende Android, iOS e web a
partir do mesmo código. A aplicação usa Expo Router, componentes funcionais React
e serviços JavaScript para comunicação com a API e persistência da sessão.

```text
Rotas (`src/app`)
        |
        v
Componentes e fluxos de interface
        |
        v
AuthProvider / hooks
        |
        v
Fachada dos serviços (escolhe a implementação)
        |
        +--> Implementação real --> cliente HTTP --> API remota
        |
        +--> Implementação mock --> fixtures locais (sem rede)
        |
        +--> SecureStore (native) / sessionStorage (web)
```

## Camadas

### Rotas

- `src/app/_layout.jsx`: carrega fontes, controla a splash screen, instala o
  `AuthProvider` e declara a pilha de navegação, dentro do `AppShell`, que tem o
  cabeçalho do app.
- `src/app/index.jsx`: landing page e ponto de entrada dos fluxos de login, ajuda,
  recuperação de senha e suporte.
- `src/app/home.jsx`: primeira rota autenticada; mostra a mensagem provisória
  "Tela em desenvolvimento".
- `src/app/properties/index.jsx`: listagem de propriedades.
- `src/app/properties/new.jsx`: cadastro em quatro etapas.
- `src/app/properties/[id]/index.jsx`: detalhes de uma propriedade.
- `src/app/properties/[id]/edit.jsx`: edição por seção. O usuário escolhe a
  seção (dados gerais, endereço, contato ou foto) e salva só ela, com o `ETag`
  da leitura em `If-Match`. Exige `structures.properties.update`.
- `src/app/properties/[id]/sectors/[sectorId]/index.jsx`, `collaborators.jsx`,
  `edit.jsx` e `history.jsx`: o setor na propriedade (PROP 09.03, "Ver todos",
  a edição dos responsáveis em PROP 09.14 e o histórico), aberto pelos chips de setor do detalhe, com o nome da
  propriedade na rota (`propertyName`). O detalhe, a lista e a troca dos
  responsáveis (SPEC-009) e o histórico (SPEC-012) usam a API real.
- `src/app/properties/[id]/history.jsx`, `src/app/sectors/[id]/history.jsx` e
  `src/app/job-titles/[id]/history.jsx`: o histórico da propriedade, do setor e
  do cargo (HIST 12.08 a 12.21, SPEC-012). Com o histórico do setor na
  propriedade, as quatro rotas usam a mesma `HistoryScreen`.
- `src/app/sectors/index.jsx`: listagem de setores, com o gráfico de presença,
  busca, filtros, paginação e exportação do relatório.
- `src/app/links/`: menu Vínculos (TASK-ORG-018). `index.jsx` escolhe o tipo
  de vínculo; cada tipo tem a lista e a seleção:
  `properties/index.jsx` e `properties/[type].jsx` (setores do tipo de
  propriedade), `sectors/index.jsx` e `sectors/[id].jsx` (cargos do setor),
  `job-titles/index.jsx` e `job-titles/[id].jsx` (perfis e cargo superior) e
  `roles/index.jsx` e `roles/[code].jsx` (permissões do perfil). A seleção
  abre só para consulta sem a permissão de edição do tipo.
- `src/app/users/index.jsx`: lista de usuários com busca, ordem, filtros e
  "Mostrar mais" (TASK-USER-008 e SPEC-015). As páginas acumuladas ficam em
  `features/users/useUserList.js`. Exige `users.users.read`; sem ela mostra o estado de acesso
  negado.
- `src/app/users/invite.jsx`: convite de funcionário, com os campos travados pelo
  escopo da permissão de convite e a tela de convite enviado.
- `src/app/users/invitations.jsx`: convites pendentes de quem convidou, com
  reenvio e cancelamento.
- `src/app/users/[id]/index.jsx`: detalhe do usuário.
- `src/app/users/[id]/inactivate.jsx`: inativação com motivo e confirmação.
- `src/app/files/index.jsx`: lista e busca de arquivos.
- `src/app/files/upload.jsx`: envio de arquivo, sobre o componente reutilizável
  `features/files/components/FileUploadFlow`.
- `src/app/files/[id]/index.jsx`: pré-visualização e detalhe do arquivo.
- `src/app/chat/index.jsx`: lista de conversas do Chat (SPEC-022, CHAT 22.01 a
  22.03, 22.21 e 22.22), na ordem da API, com a etiqueta do tipo de cada
  conversa, "Carregar mais conversas" pelo cursor e um só botão fixo, "Nova
  conversa". Sem conexão, a lista já carregada continua na tela, com a faixa de
  aviso (DEC-017 q4). Com a SPEC-024 (CHAT 24.11), a linha mostra a prévia da
  última mensagem (`previewOf`) e o ponto de não lida (`hasUnread`), e a
  conversa que recebe mensagem sobe para o topo pelo evento `message.created`,
  sem recarregar a lista: `useConversationPages` aplica o evento sobre as
  páginas já carregadas, busca com `getConversation` a conversa que ainda não
  está na lista e recarrega tudo quando a conexão em tempo real volta. A faixa
  de sem conexão aparece também com a conexão em tempo real fora. As peças que se repetem nos frames (cartão de lista,
  barra fixa, faixa de sem conexão, aviso flutuante, etiquetas e marcas de
  seleção) ficam em `features/chat/components/ChatParts`.
  "Buscar conversa ou colega" (AJUSTE-038), com 2 caracteres ou mais, troca a lista
  pelo `features/chat/components/ConversationSearchResults`: as conversas com aquele
  nome e, abaixo, os colegas sem conversa 1 pra 1 na lista. O contrato não busca conversa
  pelo nome; por isso, `useConversationSearch` pede todas as conversas da pessoa
  (`all-conversations.js`) quando ainda há páginas por carregar e compara os nomes no
  aplicativo, sem acento, caixa nem pontuação (`conversation-search-model.js`). Os
  colegas vêm de `searchChatDirectory` e só aparecem com todas as conversas conhecidas.
  Quem só mandou uma solicitação está entre os colegas, e o toque abre a solicitação. A de
  um colega inativo só aparece em Solicitações: `searchChatDirectory` só traz os ativos.
  Sem conexão, a busca olha só as conversas já carregadas. No fim do resultado, a linha
  "Buscar … nas mensagens" abre `/chat/search` (SPEC-033) em todas as conversas, com o
  mesmo texto. Ele pode ser o nome de um colega e, por isso, não vai no endereço: fica em
  `features/chat/search-origin.js`, só em memória, e some no fim da sessão. Ao sair da
  lista, o campo perde o foco, e o teclado fecha.
- `src/app/chat/new.jsx`: nova conversa (SPEC-022, histórias 1, 3 e 4; CHAT
  22.04 a 22.06), com as opções "Novo grupo" e, com `chat.channels.create`,
  "Novo canal", que abrem `/chat/create` e `/chat/create?kind=channel`. Antes de
  digitar, mostra as sugestões (`searchChatDirectory` sem `search`); com 2
  caracteres ou mais, busca pelo nome, pelo
  `features/chat/useDirectorySearch.js`, e abre a conversa do colega tocado com
  `openDirectConversation`, trocando a busca pela conversa (`router.replace`).
  As recusas viram aviso pelo `features/chat/new-conversation-model.js`; sem
  conexão, os colegas ficam bloqueados até a busca voltar a responder. O toque que
  abre a conversa (`useOpenColleague`) e a lista de colegas
  (`components/ColleagueList`) são os mesmos da busca da lista de conversas. Quando
  o colega tem perfil restrito e quem toca não tem a permissão (`contactRestricted`),
  o aplicativo procura a conversa que já existe, na lista e em Solicitações
  (`existing-conversation.js`), e, sem ela, abre `/chat/restricted`. Nesse caso, ele
  não chama `openDirectConversation`: a recusa do servidor entra na auditoria como
  acesso negado (RN-AUTH-28).
- `src/app/chat/[id]/index.jsx`: conversa, com cabeçalho, área das mensagens e,
  no rodapé, o campo de escrever, só com `viewer.canPublish` e sem `readOnly`,
  ou, no lugar dele, o aviso com o cadeado (`lockNoticeOf`, CHAT 22.18 a 22.20
  e 22.25). As mensagens (SPEC-024, CHAT 24.01 a 24.10) vêm de
  `features/chat/useConversationMessages.js`: a carga ao abrir, as novas pelo
  evento `message.created`, a busca com `afterSeq` quando falta um `seq` ou a
  conexão volta, a marca de leitura e o envio, com "Enviando…" e "Não enviada"
  e "Tentar novamente" com o mesmo `clientMessageId`. Sem conexão, a mensagem
  fica "Esperando a internet" e é enviada sozinha quando a conexão em tempo
  real volta, na ordem, com interação recente (DEC-111). As mensagens ainda não
  confirmadas ficam só na memória. A ordem, os grupos por dia e as recusas do
  envio ficam em `features/chat/message-model.js`; o balão, em
  `components/MessageBubble`, e o campo de escrever, em `components/Composer`,
  fixo logo acima do teclado (`KeyboardSpacer`; exceção da regra de `TextInput`
  do `eslint.config.js`). A recusa 404 troca o campo pelo aviso de que a pessoa
  não participa mais; a 403 ou 409, pelo aviso de que não pode escrever, e a
  conversa é buscada de novo. Sem conexão em tempo real, a faixa de aviso e o
  "Aguardando conexão" no cabeçalho (`useRealtimeStatus`); quando ela volta, o
  aviso flutuante "Internet de volta. N mensagens enviadas.", se havia
  mensagens esperando, ou "Conectado de novo.". Os modelos de apresentação ficam em
  `features/chat/conversation-presentation.js`, e a paginação, em
  `features/chat/useConversationPages.js`; nada do Chat é guardado no aparelho.
  No grupo e no canal, o cabeçalho e o "⋮" abrem o detalhe, e a área das
  mensagens mostra, sob a divisão de data, a criação, quem foi adicionado e quem
  saiu, lidos de `listConversationHistory` (`historyNoticesOf`, CHAT 22.10 e
  22.28). Logo depois da criação (`?created=group|channel`), o aviso flutuante
  confirma.
- `src/app/chat/create.jsx`: criar grupo ou canal (SPEC-022, histórias 3 e 4;
  CHAT 22.07 a 22.09 e 22.29), com nome sem os espaços das pontas e
  participantes escolhidos pela busca de colegas
  (`features/chat/useColleaguePicker.js` e os componentes `SelectedColleagues` e
  `ColleagueResults`). O grupo criado abre por cima da lista, com o aviso de
  criação; colegas recusados pelo 409 saem da seleção; sem conexão, o
  formulário continua preenchível, e a criação fica bloqueada. Com
  `?kind=channel` e `chat.channels.create` (`usePermissionsState`), a tela cria
  o canal manual (`CREATE_KIND`), com o interruptor de quem publica para cada
  participante (`publisherIds`); enquanto as permissões carregam, "Criar" fica
  desabilitado, para o canal pedido não virar grupo.
- `src/app/chat/[id]/details.jsx`: detalhe do grupo ou canal, com os
  participantes (dono primeiro, pelo `features/chat/useParticipantPages.js`),
  "Adicionar" e "Remover" só com `viewer.canManageParticipants`, "Sair" só com
  `viewer.canLeave` e as confirmações em `AppModal`. No canal manual, cada
  participante aparece como "Publica" ou "Só lê", e quem gerencia libera ou
  retira a publicação com `updateConversationParticipant`. O dono com outros
  participantes vai a `src/app/chat/[id]/new-owner.jsx`, que exige a escolha do
  novo dono antes da confirmação de saída. `src/app/chat/[id]/add-participants.jsx`
  adiciona colegas pela mesma busca. As regras de apresentação e a tradução das
  recusas (`GROUP_FAILURE`) ficam em `features/chat/group-model.js`, e as listas
  numeradas (diretório e participantes), em `features/chat/useNumberedPages.js`.

- `src/app/notifications/index.jsx`: central de notificações
  ([SPEC-040](../../../specs/040-notificacoes-do-sura/spec.md), NOTIF 40.03 a
  40.07), aberta pelo sino do `AppHeader` (`NotificationBell`). A lista e as
  ações ficam em `features/notifications/useNotificationCenter.js` e
  `notification-list-model.js`. `unavailable.jsx` é o item que não está mais
  disponível (NOTIF 40.10), e `profile-photo.jsx`, a foto de perfil recusada
  aberta pelo aviso. Aberta pelo push agrupado, a central recebe `groupId` e
  mostra primeiro os avisos desse grupo (NOTIF 40.09; DEC-115 q2). O aviso
  cujo destino é a própria central, como o convite cancelado, só fica lido, e a
  pessoa continua na central (DEC-115 q1).
- `src/app/files/rejected.jsx`: arquivo recusado aberto pelo aviso (ARQ 01.21,
  SPEC-040), sem consultar o arquivo, que já foi removido.
- O aviso de notificações desligadas (NOTIF 40.11,
  `features/notifications/components/NotificationsOffNotice`) aparece na lista do
  Chat e na `home.jsx`, só com a permissão negada e fora da web.
- `src/app/_layout.jsx` também instala o `NotificationsProvider` dentro do
  `AuthProvider` e chama `useNotificationResponseRouting`, que abre o destino do
  push tocado ou o guarda até o login.
- `src/app/tasks/index.jsx`: Minhas tarefas (SPEC-036, TAR 36.01 a 36.10), com
  as abas Lembretes, Recebidas e Enviadas, os grupos por prazo e as concluídas
  recolhidas. O estado das abas e os textos do item ficam em
  `features/tasks/my-tasks-model.js`, e as cargas, em
  `features/tasks/useMyTasks.js`: cada aba é pedida ao ser aberta, a página
  seguinte, ao rolar, e a aba aberta é recarregada quando a tela volta ao foco. A
  página pedida durante a recarga espera por ela, e as abertas são recarregadas
  quando as contagens que vêm com as concluídas as contradizem. O grupo, o atraso, a ordem e as contagens são os do servidor. O círculo do item
  conclui a tarefa (`features/tasks/useTaskCompletion.js`): ela fica riscada no
  lugar enquanto o aviso com "Desfazer" está na tela, e depois a aba é
  recarregada. O aviso fica em `features/tasks/task-notice.js`, por cima da
  navegação.
- `features/tasks/components/TaskStatusControl`: o seletor de andamento e o botão
  de concluir ou reabrir, para o detalhe da tarefa (SPEC-036, história 3). As duas
  peças usam o mesmo `useTaskStatusChange`. O que cada pessoa vê e a classificação
  das recusas (404, 409, 412 e 428) ficam em
  `features/tasks/task-actions-model.js`; quem decide é o servidor.
- `src/app/tasks/[id]/index.jsx` e `src/app/tasks/[id]/edit.jsx`: detalhe e edição
  da tarefa (SPEC-036, TAR 36.11 a 36.26), com a carga em
  `features/tasks/useTask.js` e os textos do detalhe em
  `features/tasks/task-detail-model.js`. O detalhe consulta a tarefa sempre que
  ganha o foco, também na volta da edição. A edição usa os campos da criação
  (`features/tasks/components/TaskFormFields`) e envia só o que mudou, com a versão
  lida ao abrir: a tarefa não é recarregada com o formulário aberto. Se ela mudou
  nesse meio-tempo, a edição volta ao detalhe, que mostra o aviso
  (`features/tasks/task-refusal.js`). As duas telas saem uma vez só e só em foco
  (`features/tasks/useLeaveOnce.js`).
- Devolver e excluir partem do detalhe (SPEC-036, histórias 4 e 5). A devolução fica
  em `features/tasks/components/ReturnTaskSheet`, com o motivo obrigatório, e a
  exclusão do lembrete, em `AppModal`. As ações da barra vêm de `detailActionsOf`
  (`features/tasks/task-detail-model.js`). As duas, e as mudanças de status, passam
  por `features/tasks/task-change-request.js`, que classifica a recusa e, se a tarefa
  mudou, busca como ela está agora. Depois de devolver ou excluir, a pessoa volta à
  lista, com o aviso em `LIST_NOTICE_OPTIONS`. Na devolvida, "Atribuir a outra
  pessoa" abre a edição já na escolha do responsável
  (`/tasks/[id]/edit?chooseAssignee=1`).
- Entrada do Painel da equipe no menu (SPEC-038, TAR 38.07): o `AppHeader` mostra
  "Painel da equipe" abaixo de Minhas tarefas só quando `getTeamAccess` diz que a
  pessoa é gestor. `features/tasks/team/useTeamAccess.js` pergunta a cada abertura do
  menu, sem `tasks.tasks.read` não pergunta, e uma falha mantém a última resposta da
  pessoa, guardada só em memória; sem nenhuma, a entrada não aparece. Na seção, acende
  a entrada de caminho mais longo que corresponde à tela, para que `/tasks/team` não
  acenda Minhas tarefas.
- `src/app/tasks/team/index.jsx`: Painel da equipe (SPEC-038, TAR 38.01 a 38.10),
  com os indicadores, as pessoas pelo nome e o filtro por propriedade e setor, que só
  aparece para quem responde por mais de uma unidade. Os textos e as opções do filtro
  ficam em `features/tasks/team/team-panel-model.js`, e a carga, em
  `features/tasks/team/useTeamPanel.js`: recarrega quando a tela ganha o foco, mantém
  os últimos números quando a atualização falha e volta a todas as unidades quando a
  do filtro deixa de ser do gestor. Os números são os do servidor.
- `src/app/tasks/team/[userId].jsx`: as tarefas de uma pessoa da equipe (TAR 38.11,
  38.12 e 38.16), só para leitura. Usa a mesma lista por prazo de Minhas tarefas
  (`features/tasks/components/TaskGroupList`) e o mesmo `useMyTasks`, com
  `listTeamMemberTasks` no lugar de `listMyTasks`. O detalhe é o de
  `src/app/tasks/[id]/index.jsx`, aberto com `?from=team`: sem papel na tarefa, o
  gestor vê os dados e o aviso "Só para ver", sem nenhuma ação. A origem no Chat segue
  a consulta da SPEC-030 (`features/tasks/useMessageReference.js`): quem não participa
  da conversa vê o aviso, sem link.
- "Atribuir tarefa" abre `src/app/tasks/new.jsx` com `?assigneeId=`. A rota leva só o
  `id`; o nome, a foto e o cargo vão em memória
  (`features/tasks/team/assign-target.js`). Sem eles, como depois de recarregar a
  página na web, a tela abre na escolha do responsável.
- `src/app/tasks/search.jsx`: busca de tarefas (SPEC-039, TAR 39.01 a
  39.12), aberta pelo campo "Buscar tarefas" de Minhas tarefas. O pedido
  sai de `features/tasks/search/task-search-model.js`: o texto vai com 2 letras
  ou mais, e os filtros só os escolhidos. `features/tasks/search/useTaskSearch.js`
  espera 400 ms sem digitar, descarta a resposta de um pedido antigo e traz a
  página seguinte ao rolar. Ele recarrega as páginas já abertas quando a tela volta a
  ter o foco e quando a internet volta; a falha com o aparelho na rede não se repete
  sozinha. Os textos, o destaque do termo no título, os selos e os
  grupos "Abertas" e "Concluídas" ficam em
  `features/tasks/search/task-search-presentation.js`. Os filtros abrem na folha
  `features/tasks/components/TaskSearchFilters`, e o responsável, na tela
  `features/tasks/components/AssigneeFilterPicker`, que lê `listSearchAssignees`
  por `features/tasks/search/useSearchAssignees.js`. Quem vê, a ordem e os filtros
  são do servidor. O filtro "Minhas / Equipe" só aparece para o gestor, pelo
  `getTeamAccess` de `features/tasks/team/useTeamAccess.js`, e começa em Minhas; se
  o servidor responder 403 `TASK_TEAM_NOT_MANAGER`, a tela volta a Minhas e o filtro
  some.
- Avisos de tarefa ([SPEC-037](../../../specs/037-prazos-e-avisos/spec.md),
  história 3; TAR 37.04 a 37.09): o toque no aviso abre o destino `taskDetail` de
  `services/notifications/notification-targets.js`, que confere a tarefa com
  `getTask`. Em 403 ou 404, abre `src/app/tasks/unavailable.jsx` (TAR 37.05), com
  "Ir para Minhas tarefas", que marca como lidos todos os avisos da tarefa; sem
  conexão (na leitura do detalhe, também o tempo esgotado), abre o detalhe, que mostra
  os últimos dados lidos nesta sessão (`features/tasks/task-cache.js`, só em memória,
  por conta e até o logout; a tarefa devolvida ou excluída sai dele) ou, sem
  eles, o aviso de que precisa de internet (TAR 37.06,
  `features/tasks/components/TaskUnavailable`). As permissões são lidas a cada tela, e
  sem conexão essa leitura também falha: o detalhe pede a tarefa mesmo assim, com a
  faixa e as ações indisponíveis, e lê tudo de novo sozinho até uma leitura dar certo.
  Com o detalhe aberto, o push da tarefa não aparece: a tela lê a tarefa de novo quando
  ele chega e quando o app volta ao primeiro plano (`refresh` de `useTask`), e a falha
  do servidor nessa releitura deixa a tela como estava. O push traz o `taskId` solto nos
  dados, e o push agrupado de prazo abre a central com o `groupId`.
- Novidades de Tarefas (SPEC-037, D13): `features/tasks/useTasksNews.js` lê do
  Serviço de Notificações o contador da entrada "Tarefas > Minhas tarefas" do menu
  (`unreadItemCount` do módulo `tasks` no resumo, pedido de novo quando o menu
  abre, e no foco de Minhas tarefas no máximo a cada 30 s; TAR 37.07 e 37.08) e a
  marca de novo dos itens de Minhas tarefas
  (`listUnreadNotificationItems("tasks")`, lida de novo no foco, quando um "lido"
  termina (`readVersion` do provedor), na volta do app ao primeiro plano, no push e na
  volta da conexão; TAR 37.09). O detalhe chama `useOpenNotificationItem("tasks", [id])`
  quando a tarefa aparece, e não com a tela de erro: os avisos dela ficam lidos em todos
  os aparelhos. O app não guarda outro estado de lido.
- `src/app/first-access/password.jsx`: troca obrigatória da senha temporária
  (FEAT-AUTH-009). A senha temporária digitada no login vai como senha atual.
- `src/app/first-access/registration.jsx`: autocadastro em quatro etapas
  (FEAT-USER-013), com a tela de conclusão.

O `AuthProvider` guarda a etapa do acesso (`accessStage`, em
`services/auth/access-stage.js`): `password-change` quando a sessão vem com
`passwordChangeRequired`, `registration` quando o perfil está em cadastro
pendente, e `ready`. Fora de `ready`, `Stack.Protected` só libera
`first-access`; o restante do app fica bloqueado até a etapa terminar.

Depois do login há um cabeçalho só (`AppHeader`), e ele não se mexe ao trocar de
tela: o `AppShell` envolve a pilha da raiz, pela prop `layout`, e o mostra acima dela
nas rotas de `APP_SCREENS`. A troca de módulo não tem animação, e a de dentro de um
módulo move só o que está abaixo do cabeçalho. No iPhone, Tarefas e Notificações também
deslizam abaixo dele (`IOS_SLIDING_SCREENS`): sem a animação do sistema, o gesto de voltar
não acompanha o dedo. Nenhuma tela nem layout de módulo usa o `AppHeader`, e um módulo
novo entra em `APP_SCREENS` (`components/layout/__tests__/fixed-header.test.js` confere).

Propriedades e setores ficam sob "Estruturas" no menu do `AppHeader`; o menu abre com
a seção da rota atual expandida. "Vínculos", "Usuários",
"Arquivos" e "Chat" são itens de primeiro nível ("Chat" sem permissão, porque a
lista de conversas exige só a autenticação); um item de primeiro nível com
`permission` some do menu sem ela, como os filhos de uma seção ("Usuários" exige
`users.users.read`, e "Arquivos", `files.files.read`), e um item com
`anyPermission` some sem nenhuma delas ("Vínculos" aparece com a leitura de
setores ou de cargos, `LINK_MENU_PERMISSIONS` em
`services/permissions/permissions-service.js`, a mesma lista que a tela Vínculos
usa; a leitura de perfis fica de fora porque, em Vínculos, os perfis são só do
`admin`).

As permissões são consultadas pelo conteúdo dos papéis da sessão
(`rolesKeyOf`, em `hooks/useUserPermissions.js`), e não pela referência do
`user`: a retomada da sessão traz um `user` novo, lido do armazenamento, e as
telas não podem recarregar e perder uma edição em andamento. O menu, que fica
montado o tempo todo, consulta de novo a cada abertura e, até a resposta, mostra a
última lista. As telas de Vínculos recebem o mesmo cuidado no contexto dos serviços (`serviceContext`, de
`features/links/use-link-permissions.js`).

A troca de módulo pelo menu usa `replace`. As telas de dentro de um módulo e as que os
avisos e o sino abrem são empilhadas com `push` e voltam com `router.back()`. Dentro do
módulo vale a animação padrão da pilha; na raiz, a regra do cabeçalho fixo, acima.

`FileUploadFlow` concentra as três etapas, o envio dos itens um por vez
(`sendUploadItems`) e o acompanhamento da verificação de cada um
(`useFileVerification`), e recebe de quem o usa só o contexto do usuário e o que
fazer ao sair e ao abrir um arquivo. Cada etapa é um componente próprio
(`FileSelectStep`, `FileDetailsStep`, `FileReviewStep` e `FileUploadResult`),
com `FileItemRow`, `FileUploadAlert` e `FileUploadProgress` em comum. A origem
dos arquivos (galeria, arquivos ou câmera) é escolhida no `FileSourceSheet`, e os
textos que variam com a quantidade e com a política ficam em
`file-upload-texts.js`. As regras puras ficam em
`features/files/file-list-model.js`, `file-upload-model.js` e
`file-preview-model.js`.

A navegação para `/home` ocorre depois de autenticar e persistir a sessão.
`AppNavigator` aguarda a restauração e usa `Stack.Protected` para separar a
tela de acesso da área autenticada (home, propriedades, setores, cargos, vínculos, usuários, arquivos e Chat). Depois da
abertura, a tela de acesso mostra a landing com o painel de login fechado,
inclusive durante o desbloqueio local; o painel abre por **Continuar** ou
sozinho quando uma retomada não pode ser concluída. Uma sessão guardada não libera as rotas sozinha: com
refresh token guardado, o `AuthProvider` pede o desbloqueio local e renova a
sessão, e só então `isAuthenticated` passa a valer e o app abre `/home`. A
retomada (`SessionResumeOverlay`) fica por cima da pilha, sem desmontá-la, e
também é usada quando uma chamada autenticada recebe HTTP 401 durante o uso.
Ver [security-and-data.md](security-and-data.md#desbloqueio-local-e-retomada-do-acesso).
Sair remove o acesso às rotas protegidas.

### Interface

Os componentes são organizados por responsabilidade, sempre com um diretório por
componente (`<Nome>/index.jsx`):

- `src/components/ui`: primitivas reutilizáveis por qualquer tela
  (`AccordionItem`, `AppModal`, `Avatar`, `AvatarStack`, `BackButton`,
  `Button`, `Card`, `Chip`, `FieldError`, `FilterChips`, `FilterPanel`,
  `FormSection`, `Icon`, `ImagePickerSheet`, `InlineNotice`, `InlineSelect`,
  `LabeledValue`, `Loading`, `Logo`, `OptionSheet`,
  `PageHeading`, `Pagination`, `PersonRow`, `PhotoField`, `ProgressBar`,
  `CheckboxGroup`, `ReviewStepForm`, `ScreenHeader`, `SearchField`, `SearchFilterBar`, `SectionSelect`,
  `SegmentedControl`, `SelectField`, `SkeletonList`, `StatTile`, `StateCard`,
  `StatusBadge`, `Stepper`, `SummaryCard`, `TextField`, `ToggleSwitch`). Os estados das listas
  (`SkeletonList` e `StateCard`), os filtros aplicados (`FilterChips`) e os
  cartões (`Card`) seguem os wireframes de Estrutura Organizacional e servem
  também às telas de setores, cargos e usuários. O carregamento que pode terminar
  num aviso usa o `busyLabel` do `AppModal`, e não outro `Modal`: no iPhone, uma
  janela não abre enquanto outra está na tela ou fechando.
- `src/components/layout`: estruturas de tela compartilhadas (`AppHeader`,
  `AppShell`, `KeyboardAwareScrollView`, `KeyboardSpacer`, `ScreenBackground`).
- `src/features/<domínio>/components`: componentes de um domínio específico.
  Hoje existem seis domínios: `auth` (`AuthFlow`, `AuthScreenHeader`,
  `ContactSupportScreen`, `ForgotPasswordScreen`, `FormField`, `HelpScreen`,
  `LoginPanel`, `LoginScreen`), `landing` (`BrandHeader`, `HeroContent`,
  `PanelEdge`, `SecureAccessBadge`) e `properties` (`PropertyCard`, `PropertyDetails`,
  `PropertyList`, `PropertySectorStates`, mais os componentes do formulário:
  `PropertyForm`,
  `PropertyEditForm`, `PropertyDataStep`, `PropertyAddressStep`,
  `PropertyContactStep` e `PropertyPhotoStep`), `sectors` (`SectorCard`,
  `SectorList`, `SectorPresenceCard`, `SectorDetails` e `SectorDataFields`, com
  os rótulos e contagens por extenso em `sector-presentation.js`, o formulário
  em `sector-form-model.js`, os filtros em `sector-list-filters.js` e os pop-ups
  em `sector-dialogs.js`) e `job-titles` (`JobTitleCard` e `JobTitleDataFields`,
  com `job-title-presentation.js`, `job-title-form-model.js` e
  `job-title-dialogs.js`) e `links` (`LinkCard`, `LinkChecklist`,
  `LinkBlockedItems`, `LinkToast`, `ParentJobTitlePicker`, `PermissionGroup`,
  `SelectionActions` e os estados de `LinkStates`, com a árvore de cargos em
  `job-title-tree.js`, a volta do cadastro em `item-handoff.js`, as
  permissões por tipo em `link-permissions.js` e `use-link-permissions.js`, os
  textos e regras em `link-messages.js`, os pop-ups em `link-dialogs.js`, os
  selos em `link-presentation.js`, as leituras completas das seleções em
  `link-loaders.js` e a saída com confirmação em `use-leave-guard.js`).

O `ReviewStepForm` é o cadastro em duas etapas, "Dados" e "Revisão", do setor e
do cargo (TASK-ORG-013): recebe os campos da etapa "Dados" por `renderDataStep`,
a validação, as linhas da revisão e a leitura das recusas do servidor, e volta à
etapa "Dados" com o campo em destaque quando o servidor recusa um campo.

O que fica em cada lado: `ui` tem as peças que não sabem o que estão exibindo —
um campo, um seletor, um botão de voltar. A feature tem a composição e a
regra: quais campos existem, em que ordem, o que cada texto diz e o que acontece
ao confirmar. Um componente de `ui` nunca importa de `features`.

Um domínio também pode ter módulos que não são componentes, ao lado de
`components/`. Em `features/properties/`:

- `property-form-model.js`: etapas, máscaras, validação, a tradução de uma
  propriedade para o formulário (`toPropertyFormValues`) e do formulário para o
  contrato (`toPropertyInput` e `toPropertyUpdateInput`), e a leitura das
  recusas do servidor (`readSubmitError`);
- `property-presentation.js`: rótulos, cores da situação e formatação;
- `property-list-filters.js`: campos e chips dos filtros da lista;
- `property-dialogs.js`: os pop-ups com os textos dos frames;
- `property-images.js`: a fonte da imagem a partir da `photoUrl`;
- `use-property-sector.js`: carregamento do setor na propriedade, os estados de
  falha (não encontrado, sem permissão, indisponível, offline e erro) e a rota
  das telas do setor;
- `property-sector-managers-model.js`: o rascunho da troca dos responsáveis do
  setor (limite de 5, principal obrigatório e "Tornar principal").

Em `features/history/` (SPEC-012):

- `history-presentation.js`: o título, o ícone e os campos alterados de cada
  item, e o agrupamento por dia;
- `components/RecentHistory`: o bloco "Histórico recente" dos detalhes, que
  recebe os itens prontos e não consulta nada; hoje, só o da propriedade o usa;
- `history-filters.js`: períodos, tipos de evento por registro, máscara e
  validação das datas e a tradução dos filtros para a consulta;
- `use-history-list.js`: as páginas do histórico, com descarte da resposta de um
  filtro ou registro anterior, e os estados de falha;
- `use-history-heading.js`: o nome do registro para o subtítulo.

O `PropertyForm` concentra o fluxo de quatro etapas do cadastro: estado dos
campos, validação por etapa e transição animada entre elas.

A edição usa o `PropertyEditForm`, que reaproveita as mesmas etapas como seções
independentes, escolhidas no `SelectField` "O que editar" e salvas uma de cada vez. Só a seção
aberta pode ter alterações pendentes: trocar de seção com algo por salvar abre
o "Descartar alterações?" (PROP 04.8). Ao salvar, o que vai para
`updateProperty` é a propriedade gravada com os campos da seção por cima
(`mergeStepValues`), para nada de outra seção ir de carona.

Nos dois casos a rota fica com o que é navegação e serviço: carregar as opções,
chamar `createProperty` ou `updateProperty` e sair da tela.

A barra numerada é o `Stepper`, em `components/ui`: ele anima e desenha, mas não
guarda a etapa atual nem decide para onde dá para saltar. Recebe `steps`,
`currentStep` e `furthestStep`, e devolve o toque em `onStepPress` — é o
`PropertyForm` que valida antes de deixar avançar. Por isso o componente não
sabe nada sobre propriedades e serve a qualquer fluxo em etapas.

Não há barrels (`index.js` agregadores): cada consumidor importa o diretório do
componente diretamente. As dependências internas usam o alias `@/*`, que aponta
para `src/*` (por exemplo `@/components/ui/Button`,
`@/features/auth/components/AuthFlow`, `@/theme`). O alias é resolvido pelo
Metro através de `tsconfig.json`, sem configuração adicional de Babel ou Metro.
Imports relativos ficam restritos a arquivos do mesmo diretório, como
`LoginPanel/index.jsx` importando `./KeyboardContext`.

O `AuthFlow` mantém uma navegação interna animada entre login, recuperação de
senha, ajuda e contato com o suporte. Essa navegação interna não cria URLs ou
rotas do Expo Router.

### Campo focado acima do teclado

`KeyboardAwareScrollView` é a rolagem das telas com formulário. Ele escuta o
teclado, mede o campo focado e o centraliza na faixa que sobra acima do teclado.
Rolar é responsabilidade dele, e não do input: só o container conhece a área
visível, o deslocamento atual e o limite da rolagem.

Os campos não sabem em que tela estão. Eles chamam `useKeyboardAwareInput()`,
que devolve um `onFocus` já composto — o do chamador continua sendo chamado, e o
aviso ao container acontece além dele. O aviso viaja por um contexto pequeno;
fora do container ele é `null`, e a tela funciona igual, só sem a centralização.

O comportamento é o mesmo para qualquer tipo de campo — texto, número, e-mail,
telefone, busca —, porque não depende do teclado, e sim do foco. Quando a troca
de campo muda a altura do teclado (numérico versus alfabético), o recálculo
depende de a plataforma emitir `keyboardDidShow` de novo com a altura nova; isso
está no checklist manual de [testing.md](testing.md).

#### Regra: todo campo centraliza

1. **Campos só pelos componentes de input**: `TextField`, `SearchField`,
   `AutocompleteField` (e `FormField`, na autenticação). O lint proíbe importar
   `TextInput` do `react-native` fora deles. Um campo novo que não caiba em
   nenhum vira componente em `src/components/ui`, chama
   `useKeyboardAwareInput` e entra na lista de exceções do `eslint.config.js`.
2. **Toda rolagem que contém campo é um container**:
   - telas e painéis: `KeyboardAwareScrollView`;
   - listas longas com campo (uma busca no cabeçalho, por exemplo):
     `KeyboardAwareFlatList`, que usa o container como rolagem da `FlatList` sem
     perder a virtualização;
   - **modais**: o modal é outra camada, e a rolagem da tela de trás não o
     alcança. O conteúdo do modal precisa do próprio `KeyboardAwareScrollView`.
     Não use `KeyboardAvoidingView` junto: os dois disputariam a posição. Numa
     folha curta, sem rolagem, como a do nome da categoria do Chat, ele serve, com
     `behavior="padding"` nos dois sistemas; indefinido, não faz nada no Android.
     Numa folha com a busca fixa acima da lista, como "Dar acesso", use o
     `useSheetKeyboard` (`src/hooks`): ele diz quanto a folha precisa subir, e o
     `BottomSheet` usa a mesma conta (AJUSTE-042).
3. **Espaço de baixo por `extraBottomInset`**, nunca por `paddingBottom` no
   `contentContainerStyle`: o container soma o teclado a esse valor e substitui o
   padding.

Esquecer o item 2 não quebra nada visível no simulador sem teclado. Por isso, em
desenvolvimento, o primeiro foco de cada campo fora de um container gera um
`console.warn`.

O container repassa `onLayout`, `onContentSizeChange` e `onScroll` para quem
usa, sem abrir mão dos seus — é o que permite a `FlatList`, que sempre manda os
três, usá-lo como rolagem.

O teclado avisa todas as telas montadas, também a que ficou por baixo. Por isso, o
container só rola se o campo anotado ainda tem o foco: escrever numa conversa não
move a lista de onde ela foi aberta. No navegador, rolar não tira o foco do campo.

A conta em si vive em `center-focused-input.js`, separada da renderização: é a
parte calculável do comportamento, e é onde estão os limites que erram na prática
— deslocamento negativo, fim da rolagem, campo que já está no lugar, teclado
cobrindo tudo. Por isso ela é a parte coberta por testes.

#### O que fica fixo na base da tela

O campo de escrever do Chat não rola: ele fica preso à base e sobe com o teclado. Quem
abre o espaço é o `KeyboardSpacer` (`src/components/layout/KeyboardSpacer`, AJUSTE-039). Ele
é o último da coluna da tela, com algo `flex: 1` acima, que encolhe para dar lugar.

Cada celular reage de um jeito quando o teclado abre. Um Huawei com Android 12 encolheu o
app inteiro: a tela já termina onde o teclado começa, e o espaço é zero. Um Samsung com
Android 17 não encolheu nada: o espaço é o pedaço que o teclado cobre. No iPhone, a altura
do teclado inclui a área segura de baixo, que a tela já reserva.

Por isso, o `KeyboardSpacer` não soma alturas nem pergunta a versão do sistema. Ele mede
onde a tela termina e onde o teclado começa, ocupa só o que falta e mede de novo quando
muda de lugar. As medidas de cada tipo de aparelho estão em `keyboard-spacer.test.js`: quem
mexer na conta acrescenta ali o aparelho em que ela falhou.

Nas telas do Chat, a área segura de baixo nunca inclui o teclado. O `SystemInsetsProvider`,
em `src/app/chat/_layout.jsx`, garante isso, porque a versão 5.11 da
`react-native-safe-area-context`, que já vem no Expo Go, soma um ao outro no Android, e a
tela subiria duas vezes. Ele vale para quem lê a margem por `useSafeAreaInsets` ou pelo
contexto; o `SafeAreaView` a lê direto do sistema.

A lista encurta por baixo quando o campo sobe. Na conversa e no tópico, quem via o fim
continua vendo, e quem lia mensagens antigas não sai do lugar. A mensagem que a própria
pessoa envia aparece sempre (`useSentMessage`). Para ir ao fim, use o `showListEnd`
(`src/features/chat/list-end.js`), e não o `scrollToEnd` da `FlatList`: ela calcula o fim
pela média das linhas e, antes de medi-las, para no lugar errado.

O Android e o iPhone cumprem o pedido de rolagem em momentos diferentes, e contar os pedidos
não mostra onde a lista parou. Os testes das duas telas usam um celular de mentira
(`src/features/chat/test-support/phone-list.js`), que faz essa conta para cada sistema.

### Design tokens (`src/theme`)

Não existe CSS global em React Native, então a padronização visual é feita por
módulos JavaScript simples, importados pelos componentes que precisam deles:

- `colors.js`: paleta atual (fundos, superfícies, texto, bordas, cores de
  marca, estados de feedback, sobreposições e os gradientes usados em
  `ScreenBackground` e `AppHeader`).
- `typography.js`: `fontFamilies` (pesos de Inter e Montserrat carregados em
  `src/app/_layout.jsx`) e estilos de texto reutilizáveis (`title`, `heading`,
  `label`, `body`, `bodyMedium`).
- `shadows.js`: configurações de sombra reutilizadas (ex.: `PropertyCard` e
  `FilterPanel` compartilham a mesma sombra).
- `index.js`: ponto único de exportação (`import { colors, fontFamilies } from
  "@/theme"`).

Espaçamentos (`padding`, `margin`, `gap`) e raios de borda não são tokens: são
escritos como literais em pixels no `StyleSheet` de cada componente. As escalas
`spacing` e `radii` existiram e foram removidas, porque a indireção obrigava a
consultar o token para saber a medida real sem simplificar nada.

Os tokens restantes só substituem valores literais repetidos; não há um
"stylesheet global" que estilize componentes automaticamente. Medidas
estritamente locais de um único componente, e as cores decorativas internas dos
ícones SVG em `Icon`, permanecem como literais no próprio arquivo.

### Estado de autenticação

`AuthProvider` é a fonte de verdade da sessão em memória. Ele expõe `session`,
`user`, `isAuthenticated`, `isRestoringSession`, `signIn()` e `signOut()`.

O `user` carrega `roles`, e é dele que `useUserPermissions()` parte para pedir a
lista de permissões ao serviço. A interface usa essa lista apenas para esconder
o que não foi concedido — o botão "Adicionar Propriedade" e a rota
`/properties/new` exigem `structures.properties.create`, e as ações dos detalhes e a rota `/properties/[id]/edit` exigem
`structures.properties.update`. Isso não é controle de acesso: quem recusa a
operação é o servidor.

`useUserPermissionsState()` devolve também `grants` (`{ code, scope? }`),
`can(code, alvo)`, `isLoaded`, `hasError` e `reload`. `permissions` traz só os
códigos que valem sem alvo; as ações sobre uma propriedade ou um setor usam
`can`, com `{ propertyId, sectorId }`, conforme o escopo da
[SPEC-020](../../../specs/020-escopo-de-permissoes/spec.md). A lista de propriedades e a de usuários tratam a consulta que
falhou como erro, com "Tentar novamente", e não como falta de permissão.

Ao iniciar, o provider apaga o que sobrou de uma instalação anterior
(`install-marker.js`) e, com refresh token guardado, inicia a retomada com
desbloqueio quando a animação de abertura termina. Ao autenticar, salva tokens e
metadados antes de atualizar o estado em memória. Ao sair, remove os tokens e os
metadados, mas não o identificador de dispositivo, e descarta a retomada em
andamento. O provider também registra no cliente HTTP o handler que recupera o
acesso depois de um HTTP 401 e o que encerra a sessão quando a chamada repetida
também recebe HTTP 401.

O provider também cuida do rascunho dos formulários (SPEC-014, D4 e D5): varre
os vencidos na abertura e quando o `AppState` volta a `active`, apaga os de
outros usuários no `signIn` e apaga todos no `signOut`, no HTTP 401 depois da
renovação, na renovação recusada (`sessionEnded`) e na sessão restrita
descartada.

### Rascunho dos formulários

`features/drafts/useFormDraft.js` é o gancho que um formulário de cadastro usa
para guardar e retomar o que foi preenchido; o contrato está em
[use-form-draft.md](../../../specs/014-rascunho-de-formularios/contracts/use-form-draft.md). Os tipos ficam em
`draft-form-types.js` (propriedade, setor, cargo, envio de arquivo e convite) e
os textos, em `draft-messages.js`. O gancho não desenha nada: devolve o estado
(aviso, selo e avisos) para a tela.

Para ligar um cadastro:

1. chamar `useFormDraft({ formType, userId, labelField })` no formulário;
2. chamar `fieldChanged` a cada mudança, `fieldLeft` na saída do campo e
   `attachFiles` ao escolher arquivos; `accept` preenche o formulário com o
   rascunho, e `clearAfterSuccess` vai depois do envio com sucesso;
3. desenhar o aviso, o selo e os avisos conforme os frames do Figma;
4. acrescentar o tipo em `enabledFormTypes` de `DRAFT_CONFIG` só depois do
   parecer de LGPD registrado (D12), ou de uma decisão que libere o cadastro
   sem dado pessoal, como a da propriedade (DEC-127 e DEC-129). Fora da lista,
   o gancho fica inerte.

O cadastro de propriedade é o primeiro ligado
([SPEC-041](../../../specs/041-rascunho-no-cadastro-de-propriedade/spec.md)):
`PropertyForm` grava só os campos de `PROPERTY_DRAFT_FIELDS`, recebe
`draftUserId` da tela e devolve ao "Cancelar" se há campos fora do rascunho
preenchidos. O cartão do aviso, o selo e a faixa de sem internet ficam em
`features/drafts/components/`, para os próximos cadastros reaproveitarem.

As edições e o autocadastro não usam o rascunho (FR-008, FR-015).

### Serviços

- `services/http/client.js`: monta URLs, serializa JSON, aplica timeout,
  normaliza falhas como `ApiRequestError` e, em chamadas autenticadas, leva o
  HTTP 401 ao handler de recuperação e repete a chamada uma vez; um novo 401 na
  repetição encerra a sessão. Com `responseType: "file"`, devolve os bytes crus
  da resposta de sucesso, com o tipo e o nome de `Content-Disposition`.
- `services/http/query-string.js`: query sem os parâmetros vazios.
- `services/http/errors.js`: representa erros da API e converte falhas de login
  em mensagens voltadas ao usuário.
- `services/auth/auth-service.js`: fachada pública do fluxo de autenticação.
  Delega para `auth-service.api.js` (HTTP) ou `auth-service.mock.js` conforme o
  modo configurado.
- `services/auth/parse-session-response.js`: escolhe, da resposta de login e de
  renovação (já em camelCase), os campos do modelo interno de sessão, sem
  conversão de caixa. Compartilhado pelas duas implementações.
- `services/auth/session-renewal.js`: ponto único de renovação; impede duas
  renovações simultâneas com o mesmo refresh token.
- `services/auth/session-resume.js`: uma tentativa de retomada (desbloqueio
  local, verificação de conexão e renovação) e os textos da retomada.
- `services/auth/session-activity.js`: estimativa local da janela de sessão.
- `services/storage/token-storage.js`: persiste e restaura tokens e metadados.
- `services/storage/device-identifier.js`: identificador de dispositivo.
- `services/storage/install-marker.js`: detecta a reinstalação e apaga
  identificador e tokens antigos.
- `services/properties/properties-service.js`: fachada de propriedades
  (`listProperties`, `getProperty`, `getPropertyFormOptions`,
  `listPropertyManagers`, `createProperty`, `updateProperty`,
  `inactivateProperty`, `activateProperty`), com a API do contrato e o mock.
- `services/files/files-service.js`: envio de imagem ao Serviço de Arquivos
  (`uploadImage`), com a API e o mock.
- `services/files/deliver-file.js` e `deliver-file.web.js`: entregam ao usuário
  um arquivo já baixado (ADR-018). No Android e no iOS, gravam os bytes no cache
  com `expo-file-system` e abrem a folha de compartilhamento do `expo-sharing`;
  na web, salvam por um `Blob` local. Nenhum dos dois navega até a rota da API.
- `services/property-sectors/property-sectors-service.js`: setor na
  propriedade (detalhe, responsáveis e colaboradores), pela API ou pelo mock.
- `services/history/history-service.js`: histórico da propriedade, do setor, do
  cargo e do setor na propriedade, com a exportação do último, pela API ou pelo
  mock (SPEC-012).
- `services/sectors/sectors-service.js`: fachada de setores (`listSectors`,
  `getSectorPresenceRanking`, `exportSectorsReport`, `getSectorFormOptions`,
  `getSector`, `createSector`, `updateSector`, `inactivateSector`,
  `activateSector`), da gestão por unidade (`listSectorPropertyManagement`,
  SPEC-011), dos cargos
  do setor (`getSectorJobTitles`, `replaceSectorJobTitles`) e dos setores do
  tipo de propriedade (`getPropertyTypeSectors`, `replacePropertyTypeSectors`),
  com a API do contrato e o mock (TASK-ORG-006, TASK-ORG-013 e TASK-ORG-018).
- `services/job-titles/job-titles-service.js`: catálogo de cargos
  (`listJobTitles`, `getJobTitle`, `createJobTitle`, `updateJobTitle`,
  `updateJobTitleParent`, `inactivateJobTitle`, `activateJobTitle`, em
  `/job-titles`), com a API e
  o mock (ADR-020, ADR-030, TASK-ORG-013 e TASK-ORG-018).
- `services/job-title-roles/job-title-roles-service.js`: perfis, permissões do
  perfil e perfis do cargo, do contrato de Usuários (`listRoles`, `getRole`,
  `listPermissions`, `replaceRolePermissions`, `getJobTitleRoles`,
  `replaceJobTitleRoles`), com a API e o mock (ADR-007, ADR-030, TASK-ORG-013 e
  TASK-ORG-018). O cadastro de cargo grava em duas etapas: `createJobTitle` e
  `replaceJobTitleRoles`.
- `services/permissions/permissions-service.js`: fachada de permissões, que
  escolhe entre `GET /auth/me/permissions` e o mock (TASK-AUTH-040), e o
  vocabulário `PERMISSIONS` consumido pelas telas.
- `services/drafts/`: rascunho dos formulários ([SPEC-014](../../../specs/014-rascunho-de-formularios/spec.md)).
  `draft-store.js` guarda os valores no armazenamento seguro, em partes, com o
  índice (`draft-store.web.js`, no `sessionStorage`); `draft-files.js` copia e
  apaga os arquivos no cache (`draft-files.web.js` não copia);
  `draft-policy.js` tem as regras puras (chaves, partes, validade);
  `draft-cleanup.js` apaga tudo, os de outros usuários e os vencidos, sem
  lançar erro; `draft-config.js` é o `DRAFT_CONFIG` (D12).
- `services/chat/chat-service.js`: fachada do Chat (SPEC-022 e SPEC-024), com a
  API e o mock. As mensagens chegam pela conexão em tempo real de
  `services/chat/realtime/realtime-client.js` (ADR-043): o `WebSocket` do React
  Native, aberto com o ticket de uso único de `createRealtimeTicket`, um por
  colaborador, enquanto ele está nas telas do Chat (`useRealtimeConnection`, no
  layout do Chat). O cliente manda `ping` a cada 5 minutos, reconecta com espera
  de 1, 2, 4, 8, 16 e 30 segundos, com variação aleatória, e reconecta na hora
  quando o `expo-network` diz que a rede voltou ou o app volta ao primeiro
  plano; não reconecta depois de `connection.closing` com `userInactivated`. A
  conexão não renova o token: ao fim dela, o novo ticket passa pela renovação
  do cliente HTTP no 401. Sem interação do colaborador dentro da janela de
  inatividade da sessão (`services/chat/realtime/user-activity.js`), a
  reconexão e as chamadas disparadas por evento (marca de leitura, busca da
  lacuna e conversa nova na lista) esperam a próxima interação. Com
  `EXPO_PUBLIC_USE_MOCKS=true`, o `WebSocket` dá lugar ao
  `MockRealtimeSocket` de `realtime-client.mock.js`.
- `services/notifications/notifications-service.js`: fachada das sete operações
  públicas do
  [Contrato OpenAPI de Notificações](../../../docs/04-contratos/openapi/notificacoes.openapi.yaml)
  (central, contadores, lido e registro do aparelho), com a API e o mock. Em
  volta dela, na mesma pasta: `notifications-native.js` carrega o
  `expo-notifications` só no Android e no iPhone; `push-registration.js` pede a
  permissão e registra ou remove o token nativo; `notification-channels.js` cria
  os dois canais do Android; `notification-handler.js` decide se o push com o app
  aberto aparece; `notification-response.js` guarda e abre o aviso tocado; e
  `notification-targets.js` confere o item no serviço do módulo antes de navegar
  ([ADR-060](../../../docs/02-arquitetura/adrs/ADR-060-push-do-aplicativo-por-fcm-e-apns.md)
  e plano da [SPEC-040](../../../specs/040-notificacoes-do-sura/plan.md)). O
  estado fica no `NotificationsProvider` (resumo do sino, última lista da
  central, permissão e registro), lido por `useNotifications`; as telas de item
  informam o que está aberto por `useOpenNotificationItem`.
- `services/service-mode.js`: único ponto de escolha entre implementação real e
  mockada.
- `services/mocks/`: latência artificial e fixtures do modo mock.

Telas, componentes, hooks e providers nunca decidem entre mock e API: importam
sempre a fachada do serviço, que resolve a implementação internamente.

## Configuração

`src/config/env.js` concentra a leitura das variáveis públicas:

- `getApiBaseUrl()` lê `EXPO_PUBLIC_API_BASE_URL`, exige protocolo HTTP/HTTPS e
  remove barras finais. Só é chamada pela implementação real, então a variável
  não é exigida no modo mock.
- `isMockModeEnabled()` interpreta `EXPO_PUBLIC_USE_MOCKS`. Valores não
  reconhecidos são tratados como `false`.
- `getMockLatencyMs()` interpreta `EXPO_PUBLIC_MOCK_LATENCY_MS`, com padrão de
  250 ms e limite de 10000 ms.

As variáveis são públicas e nunca devem conter segredos. Como o Metro as embute
literalmente no bundle, cada uma é lida com notação de ponto em `process.env`.

Os detalhes do modo mock, incluindo credenciais e cenários, estão em
[mocks.md](mocks.md).

`app.json` define a identidade e os plugins do projeto. Antes de uma distribuição
real, ainda precisam ser confirmados nome público e slug, pacote Android, bundle
identifier do iOS, esquema de deep link, estratégia de versões e configuração por
ambiente.

## Decisões e limitações atuais

- O armazenamento é diferente por plataforma: SecureStore em native e
  `sessionStorage` na web. Ele não é mockado: é armazenamento local e continua
  real mesmo com `EXPO_PUBLIC_USE_MOCKS=true`.
- O modo mock tem limitações próprias. Ver [mocks.md](mocks.md).
- `expo-sharing` é módulo nativo (TASK-ORG-006): depois desta mudança o dev
  client precisa de um build novo.
- A foto da propriedade é escolhida com `expo-image-picker` e enviada ao Serviço
  de Arquivos assim que é escolhida (ADR-015). Se o envio falha, o formulário
  volta à última foto já enviada (AJUSTE-036). Enquanto o arquivo for o mesmo, a
  tela mantém o endereço que já carregou, também ao salvar. O módulo é nativo, então o
  aplicativo precisa de um novo build do dev client depois desta mudança.
- `expo-local-authentication`, `expo-crypto`, `expo-network` e
  `expo-file-system` são módulos nativos: depois desta mudança o dev client
  precisa de um build novo.
- `expo-clipboard` (AJUSTE-007), de "Copiar texto" no menu da mensagem, é módulo
  nativo: depois desta mudança o dev client precisa de um build novo.
- `@react-native-community/datetimepicker` (AJUSTE-031), do calendário dos campos
  de data (`components/ui/DateField`), é módulo nativo: depois desta mudança o dev
  client precisa de um build novo. O Expo Go já o traz. Na web, o ícone é só
  enfeite, e a data é digitada.
- `expo-notifications` (SPEC-040) é módulo nativo: depois desta mudança o dev
  client precisa de um build novo. O push só chega com as contas do FCM e do
  APNs, ainda `PENDENTE`. O `google-services.json` fica fora do repositório, e o
  `app.json` ainda não aponta `android.googleServicesFile`: sem ele, o Android
  não registra o aparelho (`isPushConfigured`). Na web não há push.
- O cliente HTTP não implementa retry, exceto a repetição única depois de
  recuperar o acesso num HTTP 401.
- Cores, tipografia e sombras reutilizadas entre componentes estão centralizadas
  em `src/theme` (ver seção acima). Espaçamentos, raios e valores estritamente
  locais continuam como literais nos próprios componentes.

## Decisões arquiteturais

As decisões de arquitetura do SURA, inclusive as que afetam o aplicativo, são
registradas como ADRs no repositório `docs-sura`, em
[`docs/02-arquitetura/adrs`](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs). Não crie ADRs neste
repositório.

Decisões já tomadas que o código ainda não aplica:

| Assunto | Decisão |
| --- | --- |
| Expiração da sessão, refresh, revogação e validade dos tokens | [ADR-005 — Ciclo de vida dos tokens e sessões](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md) |
| Redefinição de senha (código de seis dígitos por e-mail, sem deep link) | [ADR-014 — Recuperação de senha com código de seis dígitos](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md) |
| Ambientes de desenvolvimento, homologação e produção | [ADR-004 — Isolamento dos ambientes na nuvem](../../../docs/02-arquitetura/adrs/ADR-004-isolamento-dos-ambientes-na-nuvem.md) |

Ainda sem decisão no `docs-sura`, e que devem ser propostas lá antes de
implementadas:

- estratégia de tipos para o código atual em JSX;
- integração real com o canal de suporte.
