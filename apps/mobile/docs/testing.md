# Estratégia de testes

## Situação atual

Existem testes automatizados da camada de serviços, executados com Jest e o
preset `jest-expo`:

```bash
npm test            # execução única
npm run test:watch  # modo interativo
```

O ESLint está configurado em `eslint.config.js` (`eslint-config-expo`) e roda com
`npm run lint`. Ainda não há pipeline de CI versionado, testes de componentes,
nem verificação de tipos com escopo correto — o TypeScript inclui o diretório
local ignorado `example/`, produzindo erros que não representam o app principal.

O lint também ainda reporta erros pré-existentes de `react-hooks` em `AuthFlow`,
`LoginPanel` e `src/app/properties.jsx`, além de um import não utilizado em
`SearchFilterBar`.

Para o que não é automatizado, toda entrega deve executar o checklist manual
deste documento e registrar plataforma e resultado no pull request.

### Rascunho dos formulários (SPEC-014)

Os testes ficam em `src/features/drafts/__tests__/` (gancho, cinco tipos,
validade e telas sem rascunho) e em `src/services/__tests__/` (`draft-*`,
`auth-draft-cleanup`, `fresh-install-drafts` e `draft-sweep`). Eles usam o
formulário de teste `src/features/drafts/__fixtures__/DraftTestForm.jsx` e o
ambiente simulado `draft-test-env.js` (armazenamento seguro e arquivos em
memória, relógio simulado). Nenhum cadastro real usa o rascunho ainda.

A verificação manual em Android e iOS segue o
[quickstart da SPEC-014](../../../specs/014-rascunho-de-formularios/quickstart.md),
com a medição das metas de desempenho do plano. Registre plataforma e resultado
no pull request.

### Validação da home — 18/09/2026

- `npm test -- --runInBand`: 28 suítes e 411 testes aprovados.
- Testes de home e login repetidos após os ajustes de acessibilidade: 12 aprovados.
- ESLint dos arquivos alterados e `git diff --check`: aprovados. O lint global
  ainda encontra sete erros preexistentes no `AuthFlow`.
- `npx expo export --platform all`: bundles de web, Android e iOS gerados.
- Navegador com mocks: login, restauração, logout, bloqueio de `/home` sem sessão,
  navegação para propriedades, tarefas, lista recolhida e progresso de 0% a 100%.
  Layout conferido em larguras de 320 e 390 pixels.
- Android e iOS foram compilados; a interação em dispositivos nativos ainda
  precisa de validação manual.

## Pirâmide sugerida

### Testes unitários

Cobertos hoje em `src/services/__tests__`:

- seleção entre implementação real e mockada, e leitura segura das variáveis de
  ambiente;
- login mockado: sucesso, credenciais inválidas, usuário inativo, erro interno,
  timeout e validação de entrada;
- normalização da sessão entregue ao `AuthProvider`;
- redefinição de senha em três etapas (TASK-AUTH-033): pedido do código com
  resposta neutra e os cenários de erro e de 429, cada código de erro de
  `verifyPasswordCode` e de `resetPassword` no mock, a política da nova senha
  (8 caracteres, quatro classes e o limite de 72 bytes), a chamada real a
  `verify-code` e, em `features/auth/__tests__`, as regras e as três telas
  (`password-reset-model.test.js` e `password-reset-screens.test.js`);
- mock de propriedades conforme o contrato (TASK-ORG-012): lista sem as
  inativas por padrão, filtro de situação, busca pelo CNPJ com e sem máscara,
  campos obrigatórios (RN-ORG-198), situação do cadastro (RN-ORG-199), campos
  desconhecidos, `FORBIDDEN`, `ETag` com 428 e 412, foto por `photoFileId` e a
  inativação bloqueada só por usuários, com os convites à parte;
- chamadas da API real de propriedades: caminho, método, corpo e `If-Match`;
- conversão do formulário para o contrato, mensagens de campo e leitura das
  recusas do servidor;
- filtros e chips da lista, texto do bloqueio da inativação, tamanho do arquivo
  e iniciais do avatar;
- setor na propriedade (SPEC-009): a API real (`property-sectors-service.api.test.js`),
  o mock no formato do contrato (`property-sectors-service.test.js`), o
  rascunho da troca (`property-sector-managers-model.test.js`) e as telas no
  modo API: o detalhe (`property-sector-screen.test.js`), "Ver todos" e os
  setores do detalhe da propriedade (`property-sector-collaborators.test.js`) e
  a troca dos responsáveis (`property-sector-managers-screen.test.js`);
- histórico da estrutura (SPEC-012): a API real
  (`history-service.api.test.js`), o mock no formato do contrato
  (`history-service.test.js`) e os textos, o principal dos responsáveis, os
  filtros e o período (`history-models.test.js`);
- mock de setores conforme o contrato (TASK-ORG-006, `sectors-service.test.js`):
  presença em lista, com setor nos dois tipos e setor sem vínculo com lista
  vazia; inativos só com `status`; relatório como bytes em UTF-8 com BOM, `;`,
  rótulos em português e erro determinístico; setores do tipo com lista completa,
  repetidos como conjunto, reflexo na presença e nas propriedades, 400, 403, 409
  `SECTOR_HAS_LINKED_USERS`, 428 e 412;
- chamadas da API real de setores (`sectors-service.api.test.js`): caminho sem o
  prefixo, query, download como arquivo sem token na URL, `PUT` com `sectorIds`
  e `If-Match`, e cadastro, consulta, edição, inativação e cargos do setor;
- catálogo de cargos (`job-titles-service.test.js`): `/job-titles`, busca,
  `sectorType`, `descendantOf`, 400, 403, 500 e ausência de `role` nos itens, e
  as chamadas reais de consulta, cadastro, edição e inativação sem `If-Match`;
- manutenção de setores (TASK-ORG-013, `sectors-maintenance.test.js`): cadastro
  com código gerado e presença vazia, que aparece na lista e no detalhe; nome
  repetido sem diferenciar maiúsculas e acentos; nome e tipo obrigatórios;
  edição com 428, 412 e o cenário `conflito`; inativação livre, bloqueada com
  `details` e já inativa; lista de cargos do setor com o mesmo cargo em vários
  setores, cargo inativo, retirada bloqueada sem aplicar nada, setor inativo,
  412, 403 e reflexo no filtro `sectorType`;
- manutenção de cargos (TASK-ORG-013, `job-titles-maintenance.test.js`):
  cadastro sem setor, que aparece na busca por trecho; nome repetido; campos
  inválidos, inclusive `parentJobTitleId`, recusado no cadastro e na edição;
  edição sem `If-Match`, que mantém o cargo superior;
  inativação livre e bloqueada só por ocupantes;
- consultas prévias e convites cancelados (SPEC-010), das cinco operações de
  inativação e de retirada: `withEffects` no cliente HTTP, sozinho, com
  `withEtag` e sem o campo na resposta (`http-client-effects.test.js`); caminho e
  query das consultas, 503 e `effects` nas cinco ações no modo API
  (`operation-impact.api.test.js`); e, no mock, a consulta com o mesmo `code` e
  `details` da recusa, os convites cancelados, a herança do cargo superior, a
  lista de cargos esvaziada, 400, 403 e o registro já inativo
  (`operation-impact.mock.test.js`);
- cliente HTTP com `responseType: "file"` (`http-client-file.test.js`):
  `Authorization` no cabeçalho, bytes crus com o BOM, nome de
  `Content-Disposition` e erro no envelope JSON;
- entrega do arquivo (`deliver-file.test.js`): gravação dos bytes no cache e
  folha de compartilhamento no Android e no iOS; `Blob` local na web;
- leitura do arquivo local (TASK-ARQ-007, `local-file.test.js` e
  `files-service.api.test.js`): bytes, tamanho e tipo no Android/iOS e na web;
  arquivo inexistente, vazio ou com erro na leitura como `FILE_READ_FAILED`;
  `sizeBytes` do `POST /files` igual aos bytes lidos; `PUT` com os mesmos bytes
  e o mesmo `Content-Type`; leitura que falha sem `POST /files` nem `PUT`;
- permissões do usuário: tabela por papel no modo mock
  (`permissions-service.test.js`) e, com os mocks desligados
  (TASK-AUTH-040, `permissions-service.api.test.js`), `GET /api/v1/auth/me/permissions`
  autenticado pelo cliente HTTP real com `fetch` simulado: sucesso, permissão
  com escopo, 401 com o tratamento de sessão, 403, 404, 503, falha de rede e
  resposta inválida, sem cair na tabela do mock; nas telas de cargos
  (`job-title-effective-permissions.test.js`), o `admin` sem
  `structures.jobTitles.create` não vê o cadastro, e o 503 mostra a falha de
  carregamento com "Tentar novamente";
- garantia de que `fetch` não é chamado no modo mock, e de que a chamada real
  acontece quando os mocks estão desligados.

`src/services/__tests__/device-unlock-and-renewal.test.js` cobre os critérios da
TASK-AUTH-019 contra a API real simulada (espião em `fetch`), com
`expo-secure-store`, `expo-crypto`, `expo-file-system`,
`expo-local-authentication` e `expo-network` substituídos por versões em
memória: identificador de dispositivo, reinstalação, desbloqueio antes da
renovação, recusa e ausência de desbloqueio, identificador fora de logs,
renovação única, estados da retomada e HTTP 401 nas chamadas autenticadas.

Ainda falta: limpeza após falha de persistência.

### Testes de componentes

Os testes de `src/features/auth/__tests__/home-navigation.test.js` verificam que
o login só navega após autenticar e salvar a sessão, falhas mantêm o formulário
aberto, o logout aguarda a limpeza do armazenamento e a abertura com sessão
guardada passa pela retomada (sucesso, login, sem conexão e conexão perdida).
Os de `src/features/auth/__tests__/password-policy.test.js` cobrem a política de
senha da TASK-AUTH-020: medição em bytes UTF-8 com caracteres de um e de vários
bytes, limite de 72 bytes no login sem truncagem, regras de composição da nova
senha e o indicador `PasswordRequirements`.
`src/features/auth/__tests__/password-reset-screens.test.js` cobre os critérios
de aceite da TASK-AUTH-033 nas três telas da redefinição de senha: resposta
neutra sem o e-mail, só seis dígitos enviados, código recusado fora da tela,
reenvio com a contagem de 60 s, limite de 72 bytes na nova senha e na
confirmação, envio com o `resetToken` e o `resetToken` recusado que volta ao
pedido do código. A navegação entre as etapas dentro do `AuthFlow` ainda é
conferida só à mão (checklist abaixo).

`src/features/properties/__tests__/property-list-states.test.js` cobre os estados
da lista de propriedades (seção 4.1 da especificação de UX/UI): carregando,
preenchido, vazio, nenhum resultado, erro de carregamento e sem permissão,
inclusive os que o mock não reproduz, e o "Mostrar mais" (TASK-ORG-029), que
pede 10 propriedades por vez, junta a página seguinte às já carregadas e, se a
carga falhar, mantém as carregadas com "Tentar novamente";
`property-list-pages.test.js` cobre a junção das páginas e "Mostrando X de Y
propriedades". O mesmo `property-list-states.test.js` cobre o painel de
filtros (tipo, lista de regiões, "Ver N propriedades" e "Limpar (n)") e o botão
fixo "Cadastrar propriedade". `property-routes-without-permission.test.js`
abre o cadastro e a edição com o perfil `manager` e confere "Sem permissão para
esta ação" (PROP 05.42); na web, abrir essas URLs direto reinicia o app e
pede login.

`property-create-screen.test.js` cobre o cadastro (TASK-ORG-030; SPEC-005,
FR-026): as barras de etapa Dados, Endereço, Contato e Revisão com "Etapa X de
4" e "cerca de 2 min", a etapa 1 na ordem CNPJ, nome e tipo, o "Opcional" ao
lado do rótulo no contato, sem Observações, a barra fixa fora da rolagem com
"Cancelar" e "Continuar: Endereço", o aviso de campos destacados, a etapa
Revisão (blocos com "Alterar", foto opcional e "Cadastrar propriedade") e o
pop-up de cadastro concluído com "Vincular setores agora", "Ver propriedade" e
"Cadastrar outra propriedade".

`src/features/sectors/__tests__/sector-screens.test.js` (TASK-ORG-013) abre as
telas de setor sobre o mock: o detalhe mostra as propriedades em que o setor
está ativo, os cargos do setor só para leitura (inclusive o cargo recém-vinculado
por `replaceSectorJobTitles`) e nunca o código interno, e só oferece editar e
inativar com a permissão; o cadastro não avança sem nome nem tipo, aponta o nome repetido e
termina na conclusão "<nome> cadastrado!", na própria página; o cadastro e a edição mostram "Sem
permissão para esta ação" ao perfil `manager`. `sector-form-model.test.js` cobre
a validação e a leitura das recusas.
`src/features/job-titles/__tests__/job-title-screens.test.js` cobre a busca por
trecho do nome, nenhum resultado, sem permissão, o cadastro sem setor e com um
único perfil, sem o `admin`, o bloqueio sem perfil, a gravação em duas etapas, o pop-up
"Perfis não gravados" que abre Vínculos → Cargos quando os perfis falham, o cargo cadastrado que
aparece no catálogo, o nome repetido, a edição sem setor, perfis nem cargo
superior e a ausência do código interno.
`src/services/__tests__/job-title-roles-service.test.js` cobre `listRoles`,
`getJobTitleRoles` e `replaceJobTitleRoles` no mock (lista com o `admin`
protegido, `ROLE_IS_PROTECTED`, lista vazia, cargo inativo, 503 e 403),
`getRole`, `listPermissions` e `replaceRolePermissions` (escopo não aceito,
código fora do catálogo, repetido, `admin`, 503 e 403) e as chamadas reais.
`src/services/__tests__/job-titles-service.test.js` cobre também
`updateJobTitleParent`: só o cargo superior muda, e o próprio cargo, o cargo
inativo e o ciclo são recusados.

`src/features/links/__tests__/link-blocked-removal.test.js` cobre os textos das
retiradas bloqueadas de Vínculos (VINC 08.20 e 08.41): o bloqueio com até 3
propriedades, os cargos com as pessoas ativas, a nota dos convites e as
mensagens de 400, 403 e 503. `item-handoff.test.js` e `selection-actions.test.js`
cobrem a volta do item cadastrado e a barra de ação das seleções;
`link-toast.test.js`, o aviso "Alterações salvas." e a ação do `InlineAlert`; e
`job-title-tree.test.js`, a montagem da árvore de cargos.

`src/features/history/__tests__/history-screens.test.js` (SPEC-012, T037) abre o
histórico da propriedade, do setor e do cargo: itens, filtros, período inválido
sem consulta, "Mostrar mais" sem repetir item, descarte da resposta antiga, sem
permissão sem consulta e os demais estados.
`property-sector-history-screen.test.js` (T038) cobre o setor na propriedade: os
30 dias iniciais, a exportação (toque duplo, falha, limite e sem conexão) e o
acesso no detalhe só com a permissão naquela propriedade.
`recent-history.test.js` (T054) cobre o bloco "Histórico recente": até 5 itens,
datas, vazio, carregando e erro; o bloco no detalhe da propriedade, com e sem a
permissão, está em `property-details-screen.test.js`.

`src/features/properties/__tests__/property-edit-conflict.test.js` (SPEC-012,
T063) provoca o 412 com outra pessoa salvando pelo mesmo mock: a comparação
depois de várias edições, sem autor nem data, a falha ao ler a versão atual, o
descarte com confirmação, a revisão com os campos destacados e o `ETag` atual e
um segundo 412 durante a revisão, sem perder o que foi digitado.

`src/features/properties/__tests__/property-edit-compiled.test.js` abre a edição
da propriedade compilada com o React Compiler, como no aplicativo. O Jest não o
aplica, e os demais testes não pegam o que quebra só no código compilado.
`src/features/sectors/__tests__/sector-new-compiled.test.js` faz o mesmo com o
cadastro de setor, do formulário à conclusão.
`src/components/ui/__tests__/date-field-compiled.test.js` (AJUSTE-031) faz o mesmo com
o botão do calendário, que travava no aparelho toda tela com campo de data.
`src/features/files/__tests__/emergency-detail-compiled.test.js` e
`src/features/chat/__tests__/conversation-mute-compiled.test.js` (AJUSTE-041) conferem os
prazos com a tela aberta: o acesso de emergência que encerra e o silêncio da conversa que
acaba. Os dois carregam o arquivo compilado por `src/__fixtures__/load-compiled.js`.

`src/features/chat/__tests__/conversation-list.test.js` (SPEC-022, T046) abre a
lista de conversas sobre o mock: o canal geral e o canal da propriedade
identificáveis pelo tipo (cenário 2.1), a conversa 1 pra 1, o grupo e o canal
manual, o colega inativo com "(inativo)", a ordem da API, "Carregar mais
conversas" pelo cursor, o convite do primeiro acesso (CHAT 22.03), o botão
único "Nova conversa" e os estados de carregamento, erro e sem conexão.
`conversation-screen.test.js` (T038) abre a conversa: no canal geral, sem a
permissão de publicar, a área das mensagens aparece e o campo de escrever não
(cenário 2.6); com a permissão (cenário 2.7) e no canal da propriedade (cenário
2.8), o campo aparece, com o enviar desabilitado enquanto está vazio; sem o campo, aparece o
aviso com o cadeado, também na conversa só leitura, e, na conversa 1 pra 1 com o colega inativo (T057,
cenário 1.4), o nome com "(inativo)" e sem o campo, mesmo com `canPublish`; e os
estados de sem conexão e de conversa não encontrada.
`new-conversation.test.js` (T051 e T056) abre a nova conversa: a busca mostra
nome, foto, cargo e propriedade, sem telefone nem e-mail (cenário 1.1);
"Nenhum colega encontrado", com "Limpar busca"; as sugestões antes de digitar;
a busca pelo nome só com 2 caracteres ou mais; "Carregar
mais colegas"; o toque abre a conversa existente (cenário 1.3) ou a criada; o
colega indisponível recebe o aviso, sem conversa nova (cenário 1.4); os estados
de erro e sem conexão, com a criação bloqueada; o colega inativo com "(inativo)"
na lista; e "Nova conversa" na lista, bloqueada sem conexão.
`conversation-list-search.test.js` (AJUSTE-038) cobre a busca da lista: o lugar do
campo; a lista que continua com 1 letra; o nome sem diferença de acento, caixa e
pontuação; a conversa que ainda não tinha sido carregada; os colegas sem conversa 1 pra 1
na lista; o toque que abre a conversa ou a solicitação, a resposta que chega depois de a
pessoa sair e quem tem perfil restrito, com e sem solicitação; nenhum resultado, com "Limpar
busca"; a linha que leva o texto à busca de mensagens, só com conexão e com 2 letras ou
números; as falhas, com "Tentar novamente"; sem conexão, só as conversas já carregadas,
sem chamar o servidor; o campo que perde o foco na saída; e a volta à lista ao apagar o
texto.
`group.test.js` (T063 e T067) cobre os grupos: sem "Adicionar" e "Remover" para
quem não é dono, e a recusa do servidor direto na API (cenário 3.4); o dono
primeiro, com as ações de dono só para ele; a confirmação antes de remover e
antes de sair; o dono com outros participantes levado à escolha do novo dono,
que exige a escolha antes da confirmação e passa o grupo à pessoa escolhida
(cenário 3.6), inclusive quando a saída volta com o 409 de sucessor; os avisos
de criação, de quem foi adicionado e de quem saiu na conversa (cenário 3.5,
CHAT 22.10) e o aviso flutuante de criação; a criação, com o nome sem os espaços das
pontas, o grupo aberto e quem criou como dono (cenário 3.1), os erros de nome e
de participante e o colega recusado pelo 409 retirado da seleção; a criação
bloqueada sem conexão, com o aviso (CHAT 22.29); e a adição de participantes
pelo dono (cenário 3.2), com quem já participa apagado (CHAT 22.23).
`channel.test.js` (T071 e T074) cobre os canais manuais: a opção de canal na
criação só com `chat.channels.create` nas permissões da sessão, e a recusa 403
do servidor sem ela (cenário 4.2); a criação com quem publica sempre dentro dos
participantes (cenário 4.1); o campo de escrever do dono, de quem foi liberado
e de quem só lê (cenário 4.3); quem publica e quem só lê no detalhe, a
liberação e a retirada com confirmação pelo dono e por quem tem
`chat.channels.manage`, e as recusas do mock iguais às do servidor (403 e 409);
a saída do participante (cenário 4.4) e a do dono, com o novo dono passando a
publicar (cenário 4.6); e sem "Sair" nem ações de dono no canal geral e no da
propriedade (cenário 4.5), em que o detalhe mostra só a quantidade de participantes e o
aviso de que o canal acompanha a lotação (CHAT 22.14).

As mensagens da SPEC-024 rodam sobre o mock de cliente e o mock da conexão em
tempo real, com o `expo-crypto` e o `expo-network` simulados.
`src/features/chat/__tests__/conversation-messages.test.js` (T033) abre a
conversa: as mensagens em ordem, com autor, data e hora (cenário 1.1); a nova
pelo evento, sem recarregar; o evento repetido sem duplicar; a enviada na
posição do `seq` (cenário 1.3); a de outro aparelho do mesmo colaborador
(cenário 1.4); o "Enviando…"; emoji e quebras de linha; a marca de leitura ao
abrir e, para o que chega, só com interação recente; e a conversa 1 pra 1 vazia
(CHAT 24.03). `conversation-list-realtime.test.js` (T034) cobre a lista: a
prévia ("Você: …", "<autor>: …" ou só o texto) e o ponto de não lida; a
conversa que recebe mensagem no topo, sem recarregar a lista; a conversa que
ainda não estava na lista; e a conversa aberta, que não fica como não lida.
`composer.test.js` (T035) cobre o campo de escrever: o enviar desabilitado sem
texto ou só com espaços (cenário 1.5), o aviso acima de 4.000 caracteres
(cenário 1.6) e o toque duplo com um envio só. `send-permission.test.js` (T051)
cobre quem escreve: o campo ausente sem `canPublish` ou com `readOnly` (CHAT
24.08), as recusas 404, 409 e 403 do envio e a sessão expirada, com o mesmo
`clientMessageId` depois da renovação. `offline-and-retry.test.js` (T060 e
T077) cobre a falta de conexão: o aviso com o `expo-network` sem rede ou com a
conexão fechada há mais de 5 segundos (cenário 3.1), "Conectado de novo.", a
mensagem "Esperando a internet" (cenário 3.2), o envio sozinho na ordem, uma
vez só, com "Internet de volta. N mensagens enviadas." (cenário 3.3), a espera
pela interação (cenário 3.6), a recusa 4xx e a falha que marca as seguintes, a
mensagem não enviada com "Tentar novamente" (cenário 3.5), a recuperação do
intervalo ao reconectar (cenário 3.4), a lista recarregada e a busca da lacuna
com `afterSeq`, adiada sem interação.
`src/services/chat/realtime/__tests__/realtime-client.test.js` (T059) cobre a
conexão em tempo real com um `WebSocket` simulado: o ticket a cada abertura, o
`ping` de 5 minutos, a espera de 1 a 30 segundos entre as tentativas, a
reconexão na volta da rede e do primeiro plano, a renovação pelo 401 do ticket
ao fim da conexão, sem renovar o token por tempo, a espera pela interação e o
fim depois de `userInactivated`. `src/services/__tests__/chat.test.js` (T025)
cobre também as quatro operações de mensagens na API e no mock.

`src/features/links/__tests__/link-model.test.js` cobre as permissões de cada
tipo de vínculo, a seleção, os textos do Conteúdo e Mensagens — Vínculos e a
montagem das permissões do perfil. `link-screens.test.js` abre as telas de
Vínculos sobre o mock pelos critérios de aceite da TASK-ORG-018: o item do menu
por permissão, os tipos com "Pode editar" ou "Só consulta", o aviso de
administrador único, as seleções só para consulta, o `admin` fora dos cargos, o
cargo sem perfil, o seletor de cargo superior sem o próprio cargo e sem os
descendentes diretos e indiretos (TASK-ORG-067), o `admin` sem edição em Perfis
e os escopos aceitos. Os cenários de aceite da SPEC-008 ficam em
`link-property-type-sectors.test.js` (setores do tipo),
`link-sector-job-titles.test.js` (lista de setores e cargos do setor),
`link-job-title-parent.test.js` (lista de cargos e cargo superior) e
`link-created-item.test.js` (o "Adicionar" e a volta com o item marcado).

`src/features/users/__tests__/user-list-screen.test.js` abre a lista de usuários
(SPEC-015, história 1): abertura, "Mostrar mais" e a falha dele, filtros, ordem,
cada estado e o descarte das respostas antigas. A folha de filtros tem os testes
dela em `user-filter-panel.test.js`.

`src/features/users/__tests__/user-detail-screen.test.js` abre o detalhe do
usuário (SPEC-015, história 3): grupos, dados mascarados, usuário inativo, estados
de carregamento e de falha e as ações conforme a permissão.

`src/features/users/__tests__/reactivation-screen.test.js` abre a reativação de
usuário (SPEC-016, histórias 1 e 2): a ordem das telas, a saída, cada recusa e a
repetição com a mesma chave. `reactivation-entry.test.js` confere os botões
"Reativar usuário" do convite e do detalhe (história 3), e
`inactive-user-lookup.test.js`, a busca do inativo pelo e-mail.

`src/features/users/__tests__/user-transfer-screen.test.js` abre o detalhe e a
transferência de usuário sobre o mock (TASK-USER-018): o botão só com
`users.users.transfer` e `users.roles.read`, o destino igual bloqueado, a
transferência sem troca de cargo (sem `roles`), a troca de cargo com os perfis
sugeridos e ajustados, a lista vazia bloqueada, `FORBIDDEN`, 503 e a falha de
conexão.

Em `src/features/properties/__tests__/`, a transferência de colaboradores em lote
(SPEC-018) tem testes sem tela das regras (`collaborator-transfer-model`), dos
motivos de recusa (`-reasons`) e da execução e da nova tentativa (`-batch`), e
testes de tela da lista e dos convites (`linked-collaborators-screen`), dos
estados e das permissões (`linked-collaborators-states`), do destino
(`transfer-destination-step`), do resultado (`collaborator-transfer-result`) e do
fluxo inteiro sobre o mock (`collaborator-transfer-screen`).

`src/features/users/__tests__/invitations-screen.test.js` abre os convites
pendentes sobre o mock (TASK-USER-025): a barra fixa "Convidar colaborador",
desabilitada enquanto a lista carrega e ausente no estado vazio e sem permissão,
o aviso de sucesso no reenvio, o informativo no cancelamento e o de erro em
`USER_INVALID_STATE`. `invitation-card.test.js` confere o card do USR 08: selos
com contorno, "Cancelar convite" em texto vermelho e as ações bloqueadas
enquanto uma está em andamento.

`src/features/properties/__tests__/property-photo-cache.test.js` confere que o
detalhe e a edição exibem a `photoUrl` sem cache do `expo-image`.

`src/features/sectors/__tests__/sector-card.test.js` confere a presença do cartão
de setor ("Hotéis e sedes", "Sedes" e "Não vinculado a hotéis nem a sedes"),
que o código interno não aparece e que o cartão abre ao toque.
`sector-presence-card.test.js` cobre o quadro de presença, e
`sector-list-screen.test.js`, a tela da lista e o painel de filtros.

O menu da mensagem (AJUSTE-007) tem os testes em
`src/features/chat/components/MessageActions/__tests__/`: `menu-height.test.js`
confere as contas da altura, `menu-sheet.test.js`, a folha, e `copy-text.test.js`,
"Copiar texto". O gesto e a animação não rodam no Jest: `__mocks__/` substitui o
`react-native-gesture-handler`, o `react-native-reanimated` e o
`react-native-worklets`, e o teste chama as funções do gesto no lugar do dedo.

Cobrir validação dos formulários, visibilidade da senha, navegação do `AuthFlow`,
mensagens, estados de loading e filtros de menu por permissão.

### Testes de integração

Os cenários de login bem-sucedido, credenciais inválidas, conta inativa e timeout
já são exercitados pela camada de mocks, assim como a renovação recusada e sem
resposta. Faltam expiração e logout.

### Testes ponta a ponta

Adicionar depois que as rotas e contratos estabilizarem. O conjunto mínimo deve
cobrir login, restauração da sessão, logout e redefinição de senha.

## Checklist manual

Executar em Android, iOS e web quando a mudança afetar código compartilhado.

### Inicialização

- [ ] O app inicia sem tela branca ou erro no console.
- [ ] Splash e fontes terminam de carregar.
- [ ] Durante a animação de abertura, nada do app aparece por cima ou ao redor.
- [ ] Depois da abertura, a landing aparece com o login fechado, com ou sem
      sessão salva (com sessão, a biometria é pedida sobre a landing).
- [ ] A landing page se adapta a diferentes tamanhos de tela.
- [ ] Com `EXPO_PUBLIC_USE_MOCKS=false`, a ausência da variável de API produz
      erro compreensível.
- [ ] Com `EXPO_PUBLIC_USE_MOCKS=true`, o app inicia e navega sem backend.

### Login

- [ ] Teclado não encobre o campo focado.
- [ ] Mostrar/ocultar senha funciona.
- [ ] Uma senha com mais de 72 bytes em UTF-8 (por exemplo, 37 letras “é”)
      mostra “Sua senha é muito longa.” e não é enviada; com 36 “é”, é enviada.
- [ ] Login válido navega para `/home`.
- [ ] Senha errada, e-mail inexistente e conta inativa mostram o mesmo aviso: “Não foi possível entrar”.
- [ ] Sem internet, o aviso é “Não foi possível conectar”.
- [ ] Timeout ou API indisponível não trava a interface.
- [ ] Múltiplos toques não geram requisições duplicadas, quando houver loading.

### Sessão

- [ ] Reabrir o app com sessão salva pede biometria ou PIN depois da animação de
      abertura e, desbloqueado, abre a home sem tela de sucesso.
- [ ] Cancelar ou recusar o desbloqueio abre o login, sem caixa de aviso.
- [ ] Aparelho só com PIN aceita o PIN; aparelho sem biometria nem PIN abre o
      login direto.
- [ ] Em modo avião, depois do desbloqueio aparece “Sem conexão”; **Tentar
      novamente** pede o desbloqueio de novo.
- [ ] `retomada-recusada@sura.test` (mock) termina no login;
      `retomada-sem-resposta@sura.test` mostra a mensagem de conexão perdida e
      **Ir para o login**.
- [ ] No iOS, desinstalar e reinstalar exige login por e-mail e senha.
- [ ] O Face ID mostra o texto de permissão do `app.json`.
- [ ] Logout remove os dados e retorna à landing page.
- [ ] As rotas `/home`, `/properties`, `/sectors` e `/links` redirecionam sem autenticação.

### Home

- [ ] Após o login, a home inicia com 4 pendentes, 0 em andamento, 0 concluídas e 0%.
- [ ] Primeiro toque deixa a tarefa em andamento; segundo conclui e soma 25%;
      terceiro retorna a pendente e remove os 25%.
- [ ] “Ver todas” revela a quarta tarefa; recolher a lista preserva os indicadores.
- [ ] Concluir todas resulta em 0 pendentes, 0 em andamento, 4 concluídas e 100%.
- [ ] Os cartões de indicadores rolam horizontalmente em telas estreitas.
- [ ] A página rola até a atividade recente e respeita a área segura inferior.
- [ ] Busca e notificações ficam estáticas; lembretes e atividade não mudam ao tocar nas tarefas.
- [ ] O menu abre propriedades e setores e permite sair da conta.
- [ ] Leitor de tela anuncia a tarefa, seu estado e a porcentagem do progresso.

### Recuperação e ajuda

- [ ] E-mail vazio é rejeitado.
- [ ] Solicitação válida mostra "Confira seu e-mail" sem enumerar contas nem repetir o e-mail.
- [ ] "Digitar código" abre a verificação; o reenvio fica desabilitado, com contagem, por 60 s.
- [ ] No mock, os códigos de `mocks.md` levam a cada recusa; tentativas esgotadas voltam ao pedido, com o e-mail preenchido.
- [ ] A nova senha mostra os requisitos que faltam e recusa mais de 72 bytes.
- [ ] O voltar da nova senha leva ao pedido do código, e não à verificação de um código já usado.
- [ ] A conclusão leva ao login.
- [ ] FAQ abre, fecha e navega para o fluxo correto.
- [ ] Voltar mantém um histórico coerente.

### Propriedades

Com `EXPO_PUBLIC_USE_MOCKS=true`, comparar com os frames do
[inventário de wireframes](https://github.com/SURA-Team/docs-sura/blob/main/docs/05-experiencia-do-usuario/figma/inventario-de-wireframes.md):

- [ ] Abrir, buscar e filtrar mostram os cartões em esqueleto e "Carregando
      propriedades…" (PROP 01.5).
- [ ] Acima da lista aparecem o total ("70 propriedades", ou "3 propriedades
      encontradas" com busca ou filtros) e "Ordenar: Nome" com a seta para cima;
      tocar no texto troca para "Ordenar: Data", dos mais recentes, e tocar na
      seta inverte a ordem (PROP 01 e 01.8, TASK-ORG-029 e AJUSTE-034).
- [ ] "Cadastrar propriedade" fica numa barra fixa no rodapé enquanto a lista
      rola, e não aparece no estado vazio, que traz o botão no cartão
      (PROP 01 e 01.3, TASK-ORG-029).
- [ ] A lista mostra 10 propriedades e "Mostrando 10 de <total> propriedades";
      "Mostrar mais" acrescenta as 10 seguintes sem tirar as já exibidas e some
      quando todas estão na tela (PROP 01, TASK-ORG-029).
- [ ] "Situação" oferece "Todas" (o padrão), "Ativas" e "Inativas", também em
      setores e cargos; os filtros aplicados viram chips com "Limpar filtros"
      (PROP 01.8, TASK-ORG-027). Na lista de propriedades, a situação fica na
      pílula "Situação: Todas", fora do painel (PROP 19.01, SPEC-019).
- [ ] O painel "Filtrar propriedades" sobe do rodapé, com todas as regiões à
      vista, e o "x" fecha sem aplicar. "Ver N propriedades" mostra quantas a
      busca e as escolhas do painel vão trazer antes de aplicar; "Limpar (n)"
      conta tipo e região, volta os dois ao padrão e já aplica na lista
      (PROP 05.50, TASK-ORG-029).
- [ ] Buscar um nome inexistente mostra "Nenhuma propriedade encontrada", e
      "Limpar busca" limpa a busca e os filtros (PROP 01.2).
- [ ] O CNPJ é encontrado com e sem máscara.
- [ ] Com o perfil `employee`, não aparecem "Cadastrar propriedade" nem as ações
      do detalhe.
- [ ] A lista é um cartão só. Cada linha mostra o ícone, o selo ao lado do nome
      e a seta, abre o detalhe ao toque e não tem o lápis; a propriedade inativa
      tem o nome em cinza e o selo "Inativa" (PROP 11.01 e 19.01).
- [ ] O cadastro mostra "Etapa X de 4 · cerca de 2 min", começa pelo CNPJ e
      tem a barra fixa no rodapé com "Cancelar" (ou "Voltar") e "Continuar:
      <próxima etapa>", e "Cadastrar propriedade" na última (PROP 02.1 a 02.4,
      TASK-ORG-030).
- [ ] Avançar uma etapa com campo vazio mostra o aviso e as mensagens dos campos
      (PROP 02.5); o "Status" do cadastro só oferece Ativa e Em implantação.
- [ ] Ao concluir, o pop-up "<nome> cadastrada!" oferece "Vincular setores
      agora" (setores do tipo, em Vínculos), "Ver propriedade" e "Cadastrar
      outra propriedade", que reabre o cadastro vazio (PROP 02.8).
- [ ] Cadastrar com o CNPJ de outra propriedade volta à etapa 1 com o campo em
      destaque (PROP 02.7).
- [ ] Uma foto acima de 10 MB mostra "Não foi possível enviar" (PROP 02.6); uma
      válida mostra a pré-visualização com nome e tamanho (PROP 02.5).
- [ ] "Cadastrar propriedade" mostra "Cadastrando…" enquanto envia (PROP 02.6).
- [ ] O código interno (`PRO-0001`) não aparece em nenhuma tela.
- [ ] Na edição, o tipo aparece com cadeado e "O tipo não pode ser alterado
      depois do cadastro." (PROP 04.1); salvar mostra "Alterações salvas"
      (PROP 04.5).
- [ ] Salvar com o nome `conflito` mostra "Outra pessoa salvou antes de você", e
      "Carregar a versão mais nova" traz os valores gravados (PROP 05.39).
- [ ] Remover a foto pede confirmação (PROP 04.7); sem foto, a seção mostra
      "Nenhuma foto adicionada" e o "Salvar alterações" esmaecido (PROP 04.9).
- [ ] Sair com alterações pendentes pede "Descartar alterações?" (PROP 04.8).
- [ ] "Inativar" na Sede Curitiba pede confirmação e depois mostra "Não é
      possível inativar" com os colaboradores e, à parte, os convites (PROP 05.23);
      uma propriedade recém-cadastrada é inativada.
- [ ] Tocar num setor do detalhe abre "Detalhes do setor" (PROP 09.03), sem
      "Inativar" nem "Exportar dados", com a contagem dos cargos ativos, sem a
      lista deles (DEC-057, q6); com mais de 5 colaboradores, "Ver todos (N)"
      lista de 10 em 10. Na propriedade inativa, o cartão dos responsáveis mostra
      "Sem responsável", sem "Editar" (DEC-057, q8); sem `users.links.read`, a
      lista de colaboradores mostra a mensagem de sem permissão, sem "Tentar
      novamente" (DEC-057, q9). "Editar", no cartão dos
      responsáveis, abre "Editar responsáveis" (PROP 09.14), com o principal,
      "Tornar principal", o limite de 5 e a folha de busca dos colaboradores do
      setor; salvo, volta ao detalhe com o aviso flutuante. O acesso ao
      histórico filtra e exporta (só no modo mock).

### Setores

Com `EXPO_PUBLIC_USE_MOCKS=true`, salvo indicação:

- [ ] Busca, "Filtros" e "Exportar relatório" ficam antes do quadro "Presença
      nos hotéis e sedes", que alterna entre Propriedades e Colaboradores e tem
      todas as barras roxas (SET 06.01).
- [ ] O cartão tem ícone e seta, mostra "Colaboradores" inteiro e abre o detalhe
      ao toque (SET 06.01).
- [ ] O painel "Filtrar setores" sobe do rodapé. Tocar de novo em "Hotel" ou
      "Sede" desmarca, e o "x" fecha sem aplicar (SET 06.13).
- [ ] O cartão de Manutenção mostra "Presente em: Hotéis e sedes", e o de
      Qualidade, "Não vinculado a hotéis nem a sedes"; Marketing (inativo) não
      aparece na lista.
- [ ] "Exportar relatório" na web baixa `relatorio-setores-<data>.csv` sem abrir
      outra página; no Android e no iOS, abre a folha de compartilhamento com o
      arquivo. Em seguida aparece "Relatório de setores baixado.".
- [ ] O arquivo abre com duplo clique no Excel em português com seis colunas
      (Setor, Tipo, Presença, Propriedades, Colaboradores e Status) e os acentos
      corretos ("Recepção", "Hotéis, Sedes").
- [ ] Buscar `erro` e exportar mostra "Não foi possível exportar".
- [ ] Com a API real, a requisição de `/api/v1/sectors/report` leva o cabeçalho
      `Authorization` e a URL não tem token.
- [ ] O cadastro tem as etapas em barras, a revisão com "Editar dados" e a
      conclusão na própria página, com o nome do setor (SET 06.22 a 06.25).
- [ ] A edição mostra "Situação" travada e os botões na barra de baixo (SET 06.49).
- [ ] O detalhe da propriedade mostra os setores só para leitura, sem "Alterar
      setores do tipo".

### Vínculos

Com `EXPO_PUBLIC_USE_MOCKS=true`, comparar com os frames VINC 08.01 a 08.61 do
Figma, apontados no `spec.md` da SPEC-008; o menu, os tipos de vínculo e Perfis
seguem os da Especificação de UX/UI — Vínculos, seção 7. O roteiro completo está
no [quickstart da SPEC-008](../../../specs/008-vinculos/quickstart.md):

- [ ] "Vínculos" aparece no menu abaixo de "Estruturas" para todas as contas de
      teste com leitura de setores, cargos ou perfis.
- [ ] Com `admin`, a tela mostra os quatro tipos com "Pode editar" e, no topo, o
      aviso fixo "Só existe um administrador" (VINC 08); com `manager`, só
      Propriedades e Setores, com "Só consulta" (VINC 02.1).
- [ ] Em Propriedades → Hotéis, marcar Qualidade mostra o selo "Adicionado" e
      "Salvar alterações (1)" na barra fixa; salvar pede "A mudança vale para
      todas as propriedades deste tipo" e, com "Salvar alterações", mostra
      "Alterações salvas." no aviso da tela, e o selo some (VINC 08.07 a 08.10).
- [ ] Desmarcar Recepção e salvar mostra "Não é possível retirar o setor", com
      até 3 propriedades e as pessoas ativas de cada uma, "E mais N
      propriedades.", a nota dos convites e só "Entendi" (VINC 08.20).
- [ ] "Limpar seleção" desmarca todos, e "+ Adicionar setor", no fim da lista,
      abre o cadastro e volta com o setor novo marcado, com "Adicionado" e
      "Novo", sem gravar (VINC 08.13).
- [ ] Desmarcar todos e salvar mostra "Marque pelo menos um setor para
      salvar.", sem pop-up (VINC 08.11).
- [ ] Numa sede, marcar Qualidade e salvar mostra "Esta lista foi alterada" e
      "Atualizar e revisar", que traz Qualidade marcada e diz o que mudou
      (VINC 08.19).
- [ ] Em Setores → Recepção, desmarcar Recepcionista e salvar mostra "Não é
      possível retirar o cargo" com as pessoas ativas e só "Entendi"
      (VINC 08.41).
- [ ] Num setor, desmarcar todos os cargos e salvar mostra "O setor vai ficar
      sem cargos"; "Voltar" mantém a seleção, sem gravar (VINC 08.31).
- [ ] Em Cargos → Concierge, a tela "Cargo superior — Concierge" mostra a
      "Árvore de cargos", o campo "Cargo superior", que abre a folha "Escolha
      quem fica acima", a barra fixa e, abaixo, o bloco de perfis com "Cancelar"
      e "Salvar perfil" (VINC 08.50 e 08.51; DEC-033 q3).
- [ ] Em Cargos, o Agente de Reservas aparece "Sem perfil" e abre com o aviso
      de cargo sem perfil e "Salvar perfil" bloqueado; o "Perfil do cargo"
      aceita um único perfil.
- [ ] Com `rh@sura.test`, Vínculos não mostra Perfis, e o cargo abre só com o
      cargo superior.
- [ ] Em Cargos → Gerente Geral, o campo "Cargo superior" não oferece o
      próprio cargo nem os sete cargos ativos abaixo dele, como Gerente de
      Recepção, Recepcionista e Camareira, e oferece o Analista Financeiro
      (TASK-ORG-067).
- [ ] Em Perfis, o Administrador abre com o aviso e sem caixas; em Governança,
      salvar mostra o erro de gravação.
- [ ] Sair de qualquer seleção com alteração pede "Descartar alterações?"
      (VINC 10.1 a 10.4).
- [ ] O código interno de cargo (`CAR-0001`) e os códigos de permissão não
      aparecem em nenhuma tela.

### Arquivos

Cenários do mock em [mocks.md](mocks.md#arquivos). Os testes de
`src/features/files/__tests__/` cobrem os estados das telas sobre o mock: a
lista e a pré-visualização em `file-screens.test.js`, o envio em
`file-upload-flow.test.js`, o resultado em `file-upload-result.test.js`, as
pastas em `folder-screens.test.js`, o acesso em `folder-access-screens.test.js`,
o acesso por pessoa em `individual-grant-screens.test.js` e o acesso de
emergência em `emergency-access-screens.test.js`; o checklist confere o que eles
não alcançam.

- [ ] "Arquivos" aparece no menu para admin, RH e gestor, e não para as demais
      contas.
- [ ] "Selecionar arquivos" abre a folha com galeria, arquivos e câmera, em
      Android e iOS. No iOS, cada seletor abre depois que a folha fecha.
- [ ] A galeria escolhe várias fotos de uma vez, limitada às vagas que restam
      até 10, e uma foto HEIC do iPhone é aceita.
- [ ] Sem a permissão da câmera, "Tirar foto" mostra o aviso para permitir nas
      configurações.
- [ ] Busca, filtros, chips e "Limpar filtros" restringem e devolvem a lista.
- [ ] Um envio aparece como "Em verificação" e, cerca de 5 s depois, como
      "Liberado", já na lista ao voltar.
- [ ] Um arquivo com `recusad` no nome termina como "Arquivo recusado".
- [ ] A pré-visualização de "Teste – acesso que expira em 30 s" some aos 30 s,
      e "Solicitar novo acesso" a traz de volta.
- [ ] "Cancelar" com arquivo escolhido sai do envio sem pop-up, e o envio
      reaberto começa do zero (`DEC-079` q2).
- [ ] Um arquivo com `falha-envio` no nome mostra "Não foi possível enviar o
      arquivo" e "Tentar novamente", com o nome preenchido mantido.
- [ ] O voltar do Android volta uma etapa do envio e, na primeira, sai dele.
- [ ] Pastas (SPEC-002), com as contas de [mocks.md](mocks.md#pastas-spec-002):
      com `rh@sura.test`, "Dar acesso" abre a folha e as abas Perfil, Unidade e
      Pessoa trocam pelo toque, no Android e no iOS; o aviso "Acesso de … salvo."
      não cobre a barra de ações.
- [ ] Com `gestor@sura.test`, "Quem pode acessar" de Contratos fica só para
      leitura, sem rodapé (ARQ 02.21).
- [ ] Com `admin@sura.test`, o acesso de emergência mostra o aviso com o horário
      do fim, e a tela não mostra as ações da pasta (ARQ 02.40).
- [ ] Sem mocks, no Android e no iOS, a foto da propriedade e o envio por
      Arquivos chegam ao armazenamento: o `PUT` na URL assinada responde 200, e
      o `sizeBytes` do `POST /files` é o tamanho do arquivo escolhido
      (TASK-ARQ-007).

### Mensagens do Chat (SPEC-024)

Cenários do mock em [mocks.md](mocks.md#chat-spec-022-e-spec-024). Os testes
automatizados cobrem os cenários de aceite; o checklist confere o que eles não
alcançam.

- [ ] Na conversa e no tópico, o campo de escrever sobe com o teclado e fica logo
      acima dele, sem espaço vazio nem pedaço escondido, e volta à base ao fechar. A última
      mensagem continua à vista. Repetir ao trocar para os emojis do teclado e ao gravar um
      áudio. O resultado muda com o aparelho: conferir num iPhone e em dois Androids, um com
      o sistema até a versão 14 e um com a 15 ou mais nova, no Expo Go e no app instalado
      ([por quê](architecture.md#o-que-fica-fixo-na-base-da-tela)).
- [ ] "Nova categoria", "Renomear categoria" e a legenda da foto: a folha inteira e o campo
      da legenda ficam acima do teclado, nos mesmos aparelhos.
- [ ] A conversa abre no fim, e a mensagem nova rola a área quando o
      colaborador está perto do fim, mas não quando ele está lendo mensagens
      antigas. Repetir numa conversa 1 pra 1 com mais de uma tela de mensagens
      e com uma foto recebida, que aparece inteira. O tópico com muitas
      respostas abre na mensagem de origem.
- [ ] Em dois aparelhos, sem mocks, com o `chat-api` no Compose, a mensagem
      enviada num aparece no outro sem recarregar a conversa, e a lista do
      outro leva a conversa ao topo com o ponto de não lida.
- [ ] Com o modo avião ligado, a faixa "Sem internet. As mensagens serão
      enviadas quando a internet voltar." aparece, e a mensagem escrita fica
      "Esperando a internet"; ao desligá-lo, ela é enviada sozinha, aparece
      "Internet de volta. 1 mensagem enviada." (ou "Conectado de novo.", sem
      mensagens esperando), e as mensagens enviadas pelo colega nesse
      intervalo aparecem em ordem.
- [ ] O leitor de tela (TalkBack e VoiceOver) lê o autor, o texto, a hora e a
      situação ("Enviando…", "Esperando a internet", "Não enviada") de cada
      balão.
- [ ] No menu da mensagem, rolar as opções não puxa a folha, puxar a barrinha não
      rola as opções, e nada fica embaixo das barras do celular. Em celular pequeno
      e com letra grande, dá para chegar até "Remover mensagem".
- [ ] "Copiar texto" copia a mensagem, e o texto pode ser colado em outro
      aplicativo.

### Teclado

- [ ] Em toda tela ou modal com campo, focar um campo (texto e numérico) o
      centraliza na faixa acima do teclado — inclusive a busca da lista de
      propriedades e o responsável no cadastro.
- [ ] Trocar de um campo alfabético para um numérico, com o teclado aberto,
      mantém o campo novo centralizado.
- [ ] Nos Detalhes do setor, ao tocar em "Buscar propriedade", o campo e o começo do
      resultado ficam acima do teclado (AJUSTE-042).
- [ ] Em "Dar acesso", nos Arquivos, a busca e a lista ficam acima do teclado, também num
      celular pequeno, e a opção é marcada no primeiro toque (AJUSTE-042).
- [ ] No iPhone, "Nova pasta" e "Renomear pasta" abrem com o teclado, e ele fica aberto até
      a pessoa terminar (AJUSTE-042).
- [ ] Na lista do Chat, buscar, rolar o resultado, abrir uma conversa, escrever nela
      e voltar: a lista continua no mesmo lugar.
- [ ] Ainda na busca, com o teclado aberto, tocar em "Buscar … nas mensagens": o teclado
      fecha. Voltar: o texto e o resultado continuam, sem o teclado.
- [ ] Nenhum aviso "Campo focado fora de um KeyboardAwareScrollView" aparece no
      console.

### Endereço da propriedade pelo CEP

- [ ] Com mocks e sem mocks, digitar um CEP completo na etapa Endereço do
      cadastro de propriedade mostra "Buscando o endereço…", preenche Estado,
      Cidade, Logradouro e Bairro bloqueados e deixa Número e Complemento livres
      (TASK-ORG-025). No mock, use 80010-000 ou 01310-100.
- [ ] Um CEP inexistente mostra "CEP não encontrado. Preencha o endereço
      abaixo." e o cadastro segue com o endereço digitado.
- [ ] Sem mocks, com o users-api parado, o preenchimento manual continua e o
      cadastro é salvo.
- [ ] Na edição, abrir a seção Endereço não consulta o CEP e mostra o endereço
      gravado nos campos separados.
- [ ] Sem mocks, o CEP do autocadastro também é consultado na API real.

### Transferência de usuário

- [ ] Com `admin@sura.test` ou a conta de RH, o detalhe de um usuário ativo
      mostra "Transferir usuário"; com `gestor@sura.test`, não mostra.
- [ ] Trocar só o setor ou a propriedade, confirmar e fechar: o detalhe mostra
      o novo vínculo.
- [ ] Trocar o cargo: o bloco "Perfis do novo cargo" aparece com os perfis do
      cargo marcados; desmarcar todos desabilita "Transferir".
- [ ] Sem mocks, o usuário transferido aparece no setor de destino no resumo da
      propriedade (TASK-USER-018).

### Convites pendentes

- [ ] Com `admin@sura.test`, Usuários → Convites pendentes mostra o resumo sem
      a situação zerada, como "2 convites • 2 pendentes" (TASK-USER-025).
- [ ] "Convidar colaborador" fica fixo no rodapé ao rolar a lista, com o ícone
      de pessoa com "+", e abre o formulário de convite.
- [ ] Reenviar mostra o aviso verde; cancelar mostra o aviso informativo e o
      convite sai da lista.
- [ ] Cancelar o convite de `ja.aceito@gmail.com` mostra o aviso vermelho
      "Esta ação não está disponível para a situação atual do usuário.".

### Área segura inferior

- [ ] Num Android com a navegação de três botões, o "Cadastrar propriedade" do cadastro de
      propriedade e o "Adicionar foto" da edição ficam acima da barra do
      sistema e respondem ao toque, sem acionar o "Início" (TASK-ORG-027).
- [ ] Com a navegação por gestos, os mesmos botões continuam visíveis e
      acessíveis.
- [ ] Nas telas de setores, cargos, Vínculos, usuários e arquivos, nenhum
      conteúdo fica sob a barra do sistema ao rolar.

### Reativação de cargo, setor e propriedade

- [ ] Com mocks e sem mocks, o detalhe de um cargo, de um setor e de uma
      propriedade inativos mostra "Reativar" a quem tem a permissão de edição,
      e o item ativo mostra "Inativar" (TASK-ORG-024).
- [ ] No cargo e no setor, a confirmação avisa que os vínculos anteriores não
      são restaurados. Na propriedade, o pop-up "Reativar <nome>?" pede os
      responsáveis (PROP 13.18 a 13.23): sem ninguém escolhido, "Reativar"
      mostra "Escolha pelo menos um responsável para reativar." sem enviar;
      durante o envio, o botão mostra "Reativando…"; depois, o detalhe mostra
      o aviso flutuante "Propriedade reativada.".
- [ ] Depois de reativar, o detalhe mostra o item ativo e a lista, sem filtro de
      situação, volta a listá-lo.
- [ ] Sem mocks, reativar um item que outra pessoa reativou antes mostra o
      pop-up de item já ativo (ou "Edição em conflito", no setor e na
      propriedade lidos antes da mudança).

### Acessibilidade

- [ ] Botões possuem rótulos compreensíveis por leitor de tela.
- [ ] Ordem de foco acompanha a ordem visual.
- [ ] Texto continua legível com fonte ampliada.
- [ ] Contraste é suficiente em temas claro e escuro.
- [ ] A interface não depende apenas de cor para comunicar estado.

## Critérios mínimos para CI

Quando configurada, a CI deve executar em instalação limpa:

1. instalação determinística com `npm ci`;
2. `npm run lint` sem perguntas ou alterações automáticas;
3. verificação de tipos com escopo correto;
4. `npm test` — testes unitários e, quando existirem, de componentes;
5. validação da configuração do Expo;
6. build ou exportação de fumaça para as plataformas suportadas.

Os itens 1, 2 e 4 já são executáveis. O item 3 depende de corrigir o escopo do
`tsconfig.json`, e os itens 5 e 6 ainda precisam ser definidos.
