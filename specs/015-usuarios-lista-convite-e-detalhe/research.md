# Pesquisa: Usuários — lista, convite, detalhe e inativação

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-13

Decisões técnicas da SPEC-015. As marcadas com **(Tech Lead, aceita de antemão no modo direto, 2026-12-13)** são de mão dupla, e o próprio item diz como desfazer. As respostas do Tech Lead às brechas do planejamento do grupo (T1 a T5 e C11) já chegaram decididas e são só aplicadas aqui.

## Situação encontrada no código (branch da spec, 2026-12-13, com a `dev` até a SPEC-005 e a SPEC-013)

- **`users-api`, lista e detalhe.** `_present_user` (`api/routes.py`) devolve `email` a todos e nunca devolve `phone`; CPF e endereço só saem no detalhe, para quem tem `users.personalData.read`. A busca (`infrastructure/postgres_user_directory.py`, `_conditions`) procura no nome e no e-mail para qualquer pessoa. `status` aceita uma situação por vez; sem ele, saem todas menos `inactive`, o que já é o "Todos" da DEC-072 q6.
- **`users-api`, outras respostas com o mesmo usuário.** `_present_user` também serve o perfil próprio (`api/self_registration.py`) e a transferência (`api/transfer.py`), e `_present_inactivated` serve a inativação com o e-mail completo. `invitation.invitedBy.name` recebe o e-mail completo de quem convidou quando essa pessoa não tem nome (`inviter_of`).
- **Consumidores de `User.email`.** Só o aplicativo: nenhum outro serviço chama `listUsers` ou `getUser`, e `apps/web` não usa `/users`. No aplicativo, dependem do campo `features/users/user-presentation.js` (`getDisplayName` e `getInitials`), `UserDetails`, a ordenação da junção de situações em `users-service.api.js` (que sai com o D2) e o mock. Convites e perfil próprio não mudam.
- **Inativação.** A SPEC-013 já entregou o bloco "Novo principal" depois do 409 (`new-primary-managers.js`, `property-manager-blocks.js`, `NewPrimaryManagersField`) e o uso dele em `app/users/[id]/inactivate.jsx`. O que falta são os textos e o desenho dos frames USR 15.44 a 15.59.
- **Convite.** As travas pelo escopo já existem na tela (`applyInvitationScope`, `getLockedFields`, `LockedField`), mas `getInvitationOptions` devolve `scope: {}` no modo real, e nada trava. A lista de cargos já vem só com os ativos do setor escolhido.
- **Lista.** Usa `Pagination` numerada, painel de filtros no meio da tela e duas consultas juntadas para "Convite pendente", com página de até 40 itens e ordem refeita no aparelho.
- **Permissões.** `GET /auth/me/permissions` existe no `auth-api` (`api/routes/auth.py`, `my_permissions`, com `test_auth_permissions_contract.py`), embora o contrato dissesse `APROVADO_NAO_IMPLEMENTADO`. `useUserPermissionsState` já lê as concessões com escopo e o vínculo do próprio perfil, mas não expõe o vínculo.
- **Não existem** no aplicativo: folha inferior reaproveitável, seletor de data, faixa de sem internet com ação. O Design System não tem componente para eles, e os frames os desenham.

## D1. Campos mascarados e schemas do contrato

- **Decisão**: os nomes são `maskedCpf`, `maskedEmail` e `maskedPhone`, opcionais e só de leitura, em `User` (ADR-055, item 3). `email` sai dos obrigatórios de `User`. O schema novo `UserWithEmail` (`User` mais `email` obrigatório) passa a ser o dado de `UserEnvelope`, dos itens de `listInvitations` e de `TransferEnvelope`, e o schema novo `UserDetailEnvelope` (dado `User`) atende `getUser` e `inactivateUser`. `listUsers` continua em `User`. **(Tech Lead, aceita de antemão no modo direto, 2026-12-13, quanto à organização dos schemas; os nomes e a regra são do ADR-055.)**
- **Motivo**: `getMyProfile`, o convite e a transferência continuam garantindo o e-mail, sem editar nenhuma operação de outra spec. Só muda o que a regra alcança.
- **Como desfazer**: voltar `email` ao `required` de `User` e apontar os envelopes para ele; nenhum dado é gravado.
- **Alternativas descartadas**: deixar `email` opcional em todas as respostas (o contrato deixaria de garantir o e-mail do próprio perfil); um schema próprio para o usuário mascarado, com `oneOf` (dobra os campos a manter e complica o mock).

## D2. "Convite pendente" numa só consulta

- **Decisão (T2)**: `status` de `listUsers` aceita o valor agregado `pendingInvitation`, que junta `invited` e `invitation_expired`, no schema novo `UserStatusFilter`. O total é exato. `User.status` nunca devolve o agregado. No serviço, o domínio converte o filtro em um conjunto de situações (`UserSearch.statuses`); nulo continua sendo "todas menos `inactive`".
- **Motivo**: resolve o total, a ordem e a página de 10 itens, que a junção no aparelho não garante, e foi o modo de desfazer previsto na DEC-012.
- **Como desfazer**: retirar o valor do enum e voltar às duas consultas, enquanto o aplicativo não estiver publicado.
- **Alternativas descartadas**: `status` repetido na consulta (revertido na DOC-057 q3); juntar no aparelho (o que existe hoje).

## D3. A máscara mora num lugar só, no servidor

- **Decisão**: módulo puro `domain/personal_data.py`, com `mask_cpf`, `mask_email`, `mask_phone` e `can_see_full_data(principal, user_id)`, verdadeiro para quem tem `users.personalData.read` sem escopo ou é a própria pessoa. Os apresentadores da lista, do detalhe e da inativação usam a mesma função para escolher entre o campo completo e o mascarado. `UserRecord` ganha `phone`, e a lista e o detalhe passam a devolver o telefone, que hoje o contrato declara e o serviço não envia. O valor padrão de quem chama o apresentador é o mascarado. **(Tech Lead, aceita de antemão no modo direto, 2026-12-13; a regra é do ADR-055.)**
- **CPF ou telefone fora do tamanho esperado** (o CPF tem 11 dígitos; o telefone, 10 ou 11, pela SPEC-021): o campo mascarado é omitido, e o serviço não tenta adivinhar o formato.
- **`invitation.invitedBy.name`**: quando traz o e-mail de quem convidou, por falta de nome, segue a mesma regra e sai mascarado na lista e no detalhe para quem não tem a permissão. Nas operações de convite nada muda: quem pergunta é quem convidou.
- **Endereço e documentos**: como hoje, só no detalhe e só com a permissão ou para a própria pessoa.
- **Motivo**: uma regra de LGPD repetida em três apresentadores diverge com o tempo, e o padrão mascarado faz um uso novo errar para o lado seguro.
- **Como desfazer**: os apresentadores voltam a devolver os campos completos; nada é gravado.
- **Espera**: nenhuma. O ADR-055 tem merge desde 2026-12-13.

## D4. Busca sem revelar o e-mail

- **Decisão**: `UserSearch` ganha `search_email: bool = False`. A consulta só compara o texto com o e-mail quando ele é verdadeiro, e o caso de uso o liga para quem tem `users.personalData.read`. O total da página usa a mesma condição. A resposta não diz que a busca foi restrita.
- **Motivo**: ADR-055, item 5. Se o total contasse as pessoas achadas pelo e-mail, buscas sucessivas o revelariam do mesmo jeito.
- **Como desfazer**: ligar o campo para todos.
- **Espera**: nenhuma. O ADR-055 tem merge desde 2026-12-13.

## D5. O e-mail na resposta da inativação (mão única, no ADR-055)

- **Achado**: `inactivateUser` e `transferUser` também devolvem o e-mail completo de outro usuário, e as duas permissões podem existir sem `users.personalData.read`. O ADR-055 fala só de `listUsers` e `getUser`.
- **Recomendação aplicada**: a resposta de `inactivateUser` segue a regra de `getUser`. O item 1 do ADR-055 passou a cobrir as duas respostas (complemento de 2026-12-13). `transferUser` é da SPEC-018: o contrato dela muda no plano dela.
- **Motivo**: sem isso, o dado que o detalhe esconde aparece na resposta da ação seguinte (constituição, princípios IV e VIII).
- **Espera**: nenhuma. O ADR-055 tem merge desde 2026-12-13.

## D6. Escopo do convite sem operação nova

- **Decisão (T3)**: o aplicativo calcula o que está travado com as concessões de `users.invitations.create` (`GET /auth/me/permissions`) e o `officialLink` do próprio perfil (`getMyProfile`), que `useUserPermissionsState` já carrega. A função pura `resolveInvitationScope(grants, link)`, em `features/users/invitation-scope.js`, devolve:

  | Concessões de `users.invitations.create` | Resultado |
  | --- | --- |
  | Alguma sem escopo | `{}` (nada travado) |
  | Alguma `property` | `{ propertyId }` |
  | Só `sector` | `{ propertyId, sectorId }` |
  | Só com escopo e sem vínculo próprio | Nenhuma: a pessoa vê "sem permissão", como hoje (`grantCovers`) |

  Quando as opções trouxerem um `scope` preenchido (o mock hoje; a SPEC-019 depois), ele prevalece.
- **Motivo**: não cria operação nem duplica a que a SPEC-019 traz, e o servidor continua recusando o que estiver fora do escopo. Não é regra de negócio no cliente: é a mesma leitura que a SPEC-020 já faz para mostrar ou esconder ações.
- **Como desfazer**: usar só o `scope` das opções depois do merge da SPEC-019.

## D7. Convivência com a SPEC-019 sem travar nenhuma das duas

- **Decisão (C9)**: `getUserFilterOptions` e `getInvitationOptions` continuam sendo as únicas portas do aplicativo para as opções, com a assinatura e o formato atuais. Esta spec não cria operação nem schema de opções no contrato. Enquanto a SPEC-019 (PR #199) não tiver merge, a fonte continua sendo as listagens de Estrutura Organizacional. **(Tech Lead, aceita de antemão no modo direto, 2026-12-13.)**
- **Quem entrar depois troca a fonte**: se a 015 entrar antes, a 019 aplica as tarefas dela (T029, T030 e T037) nas telas novas, como a nota da T030 já prevê. Se a 019 entrar antes, esta branch traz a `dev` e mantém os estados USR 19.01 a 19.07 nas telas que reescreve. O adaptador `structure-options.js` e os testes de opções são da 019.
- **Filtro sem permissão de Estrutura (T2)**: a fonte atual devolve lista vazia quando uma listagem é recusada, e a tela não distingue "recusado" de "sem opções". `getUserFilterOptions` passa a devolver a chave ausente quando a listagem responde `FORBIDDEN`, e a folha de filtros oculta o campo cuja chave não veio. Outra falha mantém o campo, sem opções.
- **Como desfazer**: a SPEC-019 substitui a fonte inteira.

- **Ajuste da revisão de código (2026-12-14)**: com falha diferente de `FORBIDDEN` em uma das listagens, as opções vêm com `isIncomplete`, e a tela pede as listagens de novo ao reabrir o painel.

## D8. Lista por "Mostrar mais"

- **Decisão**: páginas de 10 acumuladas, como em `app/properties/index.jsx`. `features/users/user-list-pages.js` guarda os textos de Usuários e reaproveita `mergePropertyPages`, `hasMoreProperties` e `formatLoadMoreLabel` de `features/properties/property-list-pages.js`. Ao voltar à lista, as páginas já abertas são recarregadas. O número de "Ver N usuários" vem de uma consulta com `pageSize=1` e os filtros do rascunho (seção 4.4 da Especificação de UX/UI de Estrutura Organizacional), com o período inválido sem consulta. **(Tech Lead, aceita de antemão no modo direto, 2026-12-13.)**
- **Ordenar**: `sortBy` e `sortOrder` do contrato, com o comportamento que a DOC-056 decidiu (critério "Nome" ou "Data" e seta) e o controle que a lista de Arquivos já usa: tocar no critério troca, tocar na seta inverte; "Nome" começa de A a Z, e "Data", do mais recente. Hoje a lista não envia a ordem. O frame USR 15.01 desenha "Nome" com uma seta simples e não mostra o que o toque abre: vale a decisão da DOC-056, e o desenho vai na descrição do PR como pedido à UX/UI.
- **Contagem dos filtros**: o período conta como um filtro, como no USR 15.07 ("Limpar (4)") e no USR 15.09 ("Filtros (4)" e um chip "01/11 a 30/11"). O USR 15.08 conta as duas datas: divergência registrada para a UX/UI. Período com uma ponta só: "A partir de 01/11" e "Até 30/11" não estão nos frames, então o chip mantém o texto de hoje.
- **Como desfazer**: cada peça é só do aplicativo.
- **Alternativa descartada**: extrair agora um módulo comum de listas para Propriedades, Arquivos e Usuários (reorganização misturada com regra funcional, princípio IX).

## D9. Componentes de tela novos, só os que os frames pedem

- **Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-13)**:

  | Peça | Onde | Uso |
  | --- | --- | --- |
  | `BottomSheet` | `components/ui/BottomSheet/index.jsx` | Folha com alça, título, fechar, rolagem e rodapé: filtros (USR 15.06 a 15.08) e escolha do cargo (USR 15.20). A SPEC-016 a reutiliza |
  | `JobTitleSheet` | `features/users/components/JobTitleSheet/index.jsx` | Lista de cargos com escolha única e "Confirmar" (USR 15.20) |
  | `OfflineRetryBanner` | `features/users/components/OfflineRetryBanner/index.jsx` | Faixa de "Sem internet" com "Tentar novamente" (USR 15.35 e 15.55) |
  | `action` opcional em `InlineAlert` | `components/ui/InlineAlert/index.jsx` | "Tentar novamente" dentro do alerta (USR 15.14 e 15.34) |
  | `description`, `discardLabel` e `destructive` opcionais em `DiscardChangesModal` | `components/ui/DiscardChangesModal/index.jsx` | Textos do USR 15.21 e 15.53; sem eles, as outras telas ficam iguais |

- Dentro da folha de filtros, propriedade, setor e cargo usam `InlineSelect`, para não abrir uma folha sobre a outra.
- **Data**: os frames mostram um ícone de calendário no campo. O aplicativo não tem seletor de data, e um seletor exige dependência nova. O campo com máscara continua, sem o ícone, porque um ícone que não abre nada engana; a divergência vai ao PR como pedido à UX/UI (princípio IX; mesma escolha da SPEC-035).
- **Como desfazer**: os componentes são novos ou com propriedade opcional.
- **Alternativas descartadas**: adaptar `OptionSheet` (escolhe na hora, sem "Confirmar", e outras telas dependem disso); refatorar `PropertyManagersSheet` e o aviso de sem conexão do Chat para os componentes novos (fora do escopo).

## D10. Recusa 403 na inativação

- **Decisão**: o servidor responde `FORBIDDEN` genérico tanto à falta de permissão quanto às travas do ADR-030, pelo ADR-019, e isso não muda. O aplicativo distingue pelo que já sabe: se a pessoa tem `users.users.inactivate`, mostra "Você só pode inativar quem tem cargo abaixo do seu." (USR 15.59, FR-028) e recarrega as permissões com `reload()`; se não tem, mostra o USR 15.54. **(Tech Lead, aceita de antemão no modo direto, 2026-12-13.)**
- **Limites aceitos**: a trava "um usuário com o `admin` só é inativado por quem tem o `admin`" também responde 403 e mostra o mesmo texto; e se a permissão foi retirada depois de a tela abrir, o primeiro aviso fala do cargo, e a recarga corrige o seguinte.
- **Como desfazer**: um código próprio no contrato, por ADR que reveja o ADR-019.
- **Alternativa descartada**: código novo no 403 (contraria o ADR-019 e o FR-024 pede só que o nome técnico não apareça).

## D11. Bloco "Novo principal"

- **Decisão (T4)**: reaproveitar o que a SPEC-013 entregou, sem refazer: o bloco aparece depois do primeiro envio, com o que o 409 devolve. Esta spec confere com PROP 13.24 a 13.26 e com USR 15.56 e 15.57, que a UX/UI desenhou depois da spec, ajusta só o que divergir do frame, e acrescenta o teste de tela dos cenários 4.6 e 4.11.
- **Nomes nos textos montados**: vale a DEC-078 q1 ("da propriedade <nome>" e "do setor <nome>"), já aplicada em `new-primary-managers.js` e `property-manager-blocks.js`. Os frames desta spec usam o artigo do nome, que muda de um para outro ("pela Sede Curitiba", "no Hotel Batel", "da Recepção"). Nesses textos (USR 15.20, 15.26, 15.27, 15.50, 15.56 e 15.57) a tela usa a forma da DEC-078, e a diferença vai na descrição do PR.
- **Gênero da pessoa**: os USR 15.47, 15.49 e 15.51 dizem "ela sairá", "foi inativada" e "continua ativa", e o cadastro não guarda gênero. A DEC-105 q4 resolveu com textos sem gênero, copiados no plan.md.

## D12. Falha de conexão e repetição

- **Decisão**: `isNetworkFailure(error)` em `services/http/network-failure.js` (`NETWORK_ERROR`, `REQUEST_TIMEOUT` ou `status` 0) separa "Sem internet" (USR 15.15, 15.35, 15.43 e 15.55) das demais falhas. Só as telas de Usuários a usam nesta spec. "Tentar novamente" do convite e da inativação repete o envio com os dados da tela, sem pedir de novo a confirmação já dada, desde que nada tenha sido editado. **(Tech Lead, aceita de antemão no modo direto, 2026-12-13.)**
- **Motivo**: o servidor já garante a repetição segura (ADR-026 no convite; ADR-025 e `inactivationId` na inativação).
- **Como desfazer**: só aplicativo.

## D13. Rascunho fora

- **Decisão**: nenhuma tarefa de rascunho. "Rascunho salvo" e "Continuar de onde parou?" saem das specs de cadastro até o merge da SPEC-014 (DEC-099), e o "Rascunho salvo" está oculto nos frames desta spec. Onde o `spec.md` ainda o cita (FR-007, cenário 2.1, tabela de estados e premissas), vale a DEC-099.
- **Sair do convite**: a DEC-099 q2 diz que "Cancelar" no cadastro sai sem pop-up de descarte; o FR-012, o cenário 2.10 e o USR 15.21 pedem o pop-up no convite. A DEC-105 q1 resolveu: no convite, o pop-up do USR 15.21 aparece.

## D14. Pontos de ligação da SPEC-016

- **Decisão**: esta spec não desenha o botão "Reativar usuário". Deixa duas propriedades opcionais que, ausentes, não mostram nada: `onReactivate` em `UserDetails` (bloco no fim do detalhe do inativo, USR 15.38) e `onReactivateInactive` em `InvitationForm` (abaixo da mensagem `USER_EMAIL_BELONGS_TO_INACTIVE_USER`, USR 15.30). A SPEC-016 cria o conteúdo do bloco, confere `users.users.reactivate` e passa a função. **(Tech Lead, aceita de antemão no modo direto, 2026-12-13.)**
- O 409 do convite não traz o identificador do usuário inativo. Como chegar ao detalhe dele a partir do USR 15.30 é decisão da SPEC-016, que depende do ADR-056.
- **Como desfazer**: retirar as propriedades.

## D15. Situação das operações no contrato

- **Decisão**: `listUsers`, `getUser` e `inactivateUser` passam a `AJUSTE_APROVADO` e voltam a `IMPLEMENTADO` com o código. `getCurrentUserPermissions` passa já a `IMPLEMENTADO`, porque a rota existe (T3). O cabeçalho e `info.version` não mudam (C11); a descrição geral do contrato de Usuários ainda resume `users.personalData.read` como antes, e o último PR do grupo a receber merge a ajusta.

## D16. Dados restritos no detalhe do inativo

- **Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-14)**: a resposta de `getUser` do inativo segue o contrato, sem regra própria: quem tem `users.personalData.read` recebe os dados completos, e os demais, os mascarados. A tela do inativo mostra o e-mail, o telefone e o motivo, com o contato mascarado para quem não tem a permissão, e não mostra vínculo, CPF nem endereço, como no USR 15.38 e na seção 10 da Especificação de UX/UI.
- **Motivo**: o "sem dados restritos" do cenário 3.3 descreve a tela, e o contrato já protege o dado no servidor. Omitir o endereço na resposta mudaria o contrato e tiraria um dado de quem tem a permissão.
- **Como desfazer**: mostrar o grupo na tela, ou omitir os campos no servidor, com o contrato alterado.

## D17. Gesto de voltar com alterações

- **Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-14)**: no convite e na inativação, com alterações não salvas ou com o envio em andamento, o gesto de voltar do iOS fica desligado (`gestureEnabled`, nas opções da tela). Sem alterações, ele continua funcionando. Vale só para as duas telas desta spec.
- **Motivo**: o gesto sai da tela sem passar pelo pop-up de descarte, e o FR-012 e o FR-021 pedem a confirmação. Com o gesto desligado, a saída passa pelo botão, que já pergunta.
- **Como desfazer**: retirar a opção das duas telas.
