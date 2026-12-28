# Pesquisa: Edição e reativação de usuário

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-13

Decisões técnicas da SPEC-016. As decisões de mão única já estão no [ADR-056 — Reativação de usuário](../../docs/02-arquitetura/adrs/ADR-056-reativacao-de-usuario.md), e aqui só são aplicadas. As marcadas com **(Tech Lead, aceita de antemão no modo direto, 2026-12-13)** são de mão dupla, e o próprio item diz o motivo e como desfazer.

## Situação encontrada no código (branch da spec, 2026-12-13, empilhada na SPEC-015)

- **Inativação (`users-api`).** `UserInactivationService` grava `inactive` e uma linha em `user_inactivations` antes de revogar as sessões na Auth API, com o `inactivationId` como chave. **A linha de `user_official_links` não é apagada nem copiada para `user_official_link_history`**: o vínculo antigo continua gravado e só é escondido na leitura (`_record` devolve o vínculo só para quem não está inativo). Os perfis (`user_roles`) também ficam como estavam, inclusive o `admin`.
- **Convite (`users-api`).** `InvitationService.invite` confere permissão, alcance, e-mail em uso, vínculo em Estrutura (`resolve_link`) e cargo sem perfil; grava o convidado, o vínculo e a cópia dos perfis do cargo (`_copy_job_title_roles`) e um envio pendente (`invitation_sends`), cujo `id` é a `Idempotency-Key` enviada à Auth API; só depois da Auth API conclui o envio. Envio pendente com mais de 24 horas é descartado (`_discard_if_stale`). A chave idempotente é interna: nenhuma rota pública do `users-api` recebe `Idempotency-Key` hoje.
- **Transferência (`users-api`).** Encerra o vínculo vigente em `user_official_link_history`, grava o novo e avisa o Chat depois do commit (`syncChatMember`, SPEC-022), como melhor esforço.
- **Auth API.** `issueTemporaryPassword` só aceita `invited` e `invitation_expired` (`ISSUABLE_STATUSES`) e grava a emissão, invalida a anterior e garante a credencial numa só transação, com o envio do e-mail antes do commit. O login já abre a sessão restrita (`passwordChangeRequired`) para qualquer senha temporária vigente que confira, inclusive de usuário `active`, mas **mantém a senha definitiva válida ao lado dela**. `forgotPassword` recusa, em silêncio, quem não tem senha definitiva (`password_hash is None`), para não deixar o convidado redefinir. `resetPassword` grava a nova senha e revoga as sessões, mas **não invalida a senha temporária vigente**. O aplicativo mostra, para `AUTH_TEMPORARY_PASSWORD_EXPIRED`, "Sua senha temporária venceu. Peça um novo convite…" (`services/http/errors.js`).
- **Catálogo.** `users.users.reactivate` não existe em `domain/permissions.py`. Incluir permissão no catálogo não invalida o cache do `admin` (PENDENTE já registrada em `register_permission_catalog.py`, ADR-030).
- **Aplicativo.** Não há operação, tela nem rota de reativação. A SPEC-015 deixa `onReactivate` em `UserDetails` (T047) e `onReactivateInactive` em `InvitationForm` (T039), além de `BottomSheet`, `JobTitleSheet`, `OfflineRetryBanner`, `isNetworkFailure`, `InlineAlert` com `action`, `DiscardChangesModal` com textos opcionais e `grants` no `useUserPermissionsState` (research D6, D9, D12 e D14 da SPEC-015). `expo-crypto` já está instalado (`randomUUID`).
- **Frames.** O MCP do Figma não estava conectado nesta sessão (2026-12-13): os frames USR 15.30, 15.38 e 16.04 a 16.16 não foram abertos. O plano segue os textos e estados do `spec.md`, e as tarefas de conferência abrem cada frame antes do código.

## D1. Operação, corpo e resposta

- **Decisão**: `POST /users/{id}/reactivate` (`reactivateUser`), com o cabeçalho `Idempotency-Key` obrigatório (1 a 255 caracteres) e o corpo novo `ReactivationInput`, que só tem `officialLink` e reaproveita o schema `OfficialLink` do convite (ADR-056, item 1). `details.field` dos erros de vínculo usa `propertyId`, `sectorId` e `jobTitleId`, como o convite já faz, para o aplicativo reaproveitar o mapeamento. A resposta 200 é o schema novo `ReactivationEnvelope`, com `ReactivatedUser`: `id`, `name` (quando houver), `status` (`active` ou, sem o autocadastro concluído, `registration_pending`, D16), `officialLink` (`OfficialLinkDetail`, com os nomes) e `reactivatedAt`. **(Tech Lead, aceita de antemão no modo direto, 2026-12-13, quanto ao formato da resposta.)**
- **Motivo da resposta enxuta**: o ADR-055 lista as respostas que devolvem o usuário com a regra da máscara (`listUsers`, `getUser`, `inactivateUser` e `transferUser`), e `users.users.reactivate` pode existir sem `users.personalData.read`. Devolver o `User` inteiro exigiria complementar o ADR-055 (mão única, LGPD). Sem e-mail, CPF, telefone nem endereço, a resposta não precisa de ADR, e o aplicativo volta ao detalhe, que recarrega por `getUser`.
- **Como desfazer**: trocar a resposta por `UserDetailEnvelope`, com complemento do ADR-055; nenhum dado é gravado por causa do formato.
- **Alternativas descartadas**: corpo plano como `TransferInput` (o formulário é "como o convite", FR-016); `UserDetailEnvelope` (pede ADR).

## D2. Ordem, pendência e repetição segura

- **Decisão (ADR-056, item 2; T9)**, na ordem, sem alterar nada numa recusa:
  1. permissão `users.users.reactivate` sem escopo (403); sem usuário no token, 403, como na inativação;
  2. `Idempotency-Key` e corpo (400);
  3. usuário (404);
  4. **chave já conhecida para o usuário**: se a reativação dela foi concluída, devolve a mesma resposta 200, sem repetir efeito; se foi feita com outro vínculo, 409 `IDEMPOTENCY_KEY_REUSED`; se está pendente, confere de novo a situação e o vínculo (passos 5 a 7) e retoma do passo 8, sem nova emissão;
  5. situação `inactive` (409 `USER_INVALID_STATE`, código e resposta `InvalidState` que já existem);
  6. vínculo em Estrutura Organizacional por `resolve_link`, a mesma consulta do convite e da transferência (`RN-USER-88` a `RN-USER-95`; 400, 403 ou 503);
  7. cargo sem perfil (409 `JOB_TITLE_WITHOUT_ROLES`), depois de Estrutura, como no convite (TASK-INFRA-019);
  8. grava a reativação **pendente** em `user_reactivations`, com o usuário ainda `inactive`;
  9. chama `issueTemporaryPassword` com `purpose: reactivation` e o `id` da reativação como `Idempotency-Key` da Auth API (D5). Sem confirmação, 503, e o usuário continua inativo;
  10. confirma numa transação (D3): vínculo novo, perfis do cargo, situação de volta (D16), reativação concluída;
  11. depois do commit, avisa o Chat (D4).
- **Vínculo conferido também na retomada. Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-14).** Motivo: a propriedade, o setor ou o cargo podem ser inativados nas 24 horas em que a pendente espera, e o usuário não pode voltar a um vínculo inválido (`RN-USER-88` a `RN-USER-95`); a recusa é 400, e ele continua inativo. A repetição de uma reativação já concluída não confere a validade: só devolve a mesma resposta. Como desfazer: voltar a ler só os nomes do vínculo na retomada, em `UserReactivationService.reactivate`.
- **Outra chave com reativação pendente** (outra pessoa, ou a mesma depois de editar o formulário): a pendente é marcada como substituída, e a nova segue do passo 8. A Auth API, com outra chave, invalida a senha temporária anterior e envia um novo e-mail (reemissão do ADR-026), e o usuário continua inativo até a confirmação. **(Tech Lead, aceita de antemão no modo direto, 2026-12-13.)** Motivo: recusar deixaria o usuário preso numa pendência que ninguém retoma (o aparelho pode ter fechado). Como desfazer: recusar com um 409 próprio, sem migração.
- **Pendente substituída na hora de confirmar**: a confirmação confere, com trava na linha, que a reativação ainda é a vigente e que o usuário continua `inactive`. Se não for, nada é gravado e a resposta é 503: a repetição mostra o estado real (409 `USER_INVALID_STATE` se a outra concluiu). É o caso de duas pessoas reativando a mesma pessoa ao mesmo tempo. **(Tech Lead, aceita de antemão no modo direto, 2026-12-13.)** Como desfazer: código 409 próprio, com frame da UX/UI.
- **Pendente com mais de 24 horas**: descartada como o envio do convite (`_discard_if_stale`), para a mesma chave não devolver uma senha já vencida; a repetição gera outra emissão. **(Tech Lead, aceita de antemão no modo direto, 2026-12-13.)**
- **Consequência conhecida**: o e-mail da reativação sai antes da confirmação (ADR-056, item 2). Se a confirmação falhar depois da Auth API, a pessoa recebe o e-mail e ainda não entra, porque continua inativa; a repetição com a mesma chave conclui sem outro e-mail. A senha anterior já não vale, como o ADR pede.
- **Motivo geral**: o padrão do convite (pendente, Auth API, confirmação) com a diferença que o ADR-056 exige: o vínculo, os perfis e a situação só mudam na confirmação, para a senha anterior nunca voltar a valer entre as duas gravações.

## D3. Vínculo, perfis e responsabilidades na confirmação

- **Decisão**: numa só transação, com o usuário travado:
  - a linha antiga de `user_official_links`, que a inativação deixou gravada, vai para `user_official_link_history` com `ended_at` igual ao `requested_at` da última inativação e `ended_by` nulo (a inativação não guarda o autor); o vínculo novo substitui a linha (`RN-USER-86` e `RN-USER-87`: é sempre um vínculo novo, mesmo igual ao anterior);
  - os perfis são trocados pela cópia dos perfis do novo cargo, como `_copy_job_title_roles` do convite; o `admin` que o usuário tinha sai e não volta (ADR-056, item 7; T8);
  - situação de volta (`active` ou `registration_pending`, D16) e reativação concluída.
- **Responsabilidades**: nada é chamado em Estrutura Organizacional. As responsabilidades foram encerradas na inativação (SPEC-013), e a reativação não as restaura (`RN-ORG-112`): nova atribuição é explícita.
- **Mínimo de administradores**: não muda, porque o reativado volta sem o `admin`.
- **(Tech Lead, aceita de antemão no modo direto, 2026-12-13, quanto ao `ended_at` do vínculo antigo.)** Motivo: o vínculo terminou na inativação (`RN-USER-82`), e a data dela é a que o histórico deve mostrar. Como desfazer: usar a data da reativação; é só um campo do histórico.

## D4. Histórico funcional, auditoria e Chat

- **Histórico funcional (ADR-029; `RN-ORG-148` e `RN-ORG-150`)**: a própria tabela `user_reactivations` é o registro da reativação, com situação anterior (`inactive`) e nova (`active` ou `registration_pending`, D16), o vínculo novo, quem pediu e quando foi concluída; a pendente e a substituída não contam como reativação. O contrato não tem operação de leitura do histórico do usuário: o cenário 1.3 é verificado no banco, e a tela de histórico fica fora desta spec (ajuste do `spec.md`, no plano).
- **Auditoria (ADR-008)**: eventos novos `UserReactivationRequested` (na criação da pendente, com `reactivationId` e os ids do vínculo), `UserReactivated` (na confirmação, com `previousStatus`, `newStatus`, os ids do vínculo e os códigos dos perfis) e `UserReactivated` com `success: false` e `failure` quando a Auth API falha. Nunca CPF, endereço, e-mail ou senha.
- **Chat (SPEC-022)**: depois do commit, `syncChatMember` com o estado `active` e a propriedade do vínculo novo (`ChatMemberState.from_record`), como na transferência. Com o cadastro pendente não há aviso: ele sai em `completeMyRegistration`, como no primeiro acesso. Melhor esforço: a falha não desfaz a reativação.
- **Motivo**: o mesmo desenho da inativação e da transferência, sem tabela de histórico genérica (princípio IX).

## D5. Auth API: emissão com finalidade e troca obrigatória

- **Contrato (ADR-056, itens 3 e 4)**: `issueTemporaryPassword` ganha o corpo opcional `TemporaryPasswordIssueInput`, com `purpose` (`invitation`, padrão, ou `reactivation`). Sem corpo, nada muda para o convite.
- **Na finalidade `reactivation`**, a Auth API, numa só transação com o envio do e-mail antes do commit: aceita só usuário `inactive` no Serviço de Usuários (senão 409 `USER_INVALID_STATE`); apaga o hash da senha definitiva da credencial (a credencial que não existir é criada sem senha, como no convite); invalida a senha temporária vigente; grava a nova, com 24 horas; envia o e-mail da reativação (D6). Depois do commit, revoga todas as sessões e refresh tokens (`revoke_user`) e invalida o cache de autorização do usuário, em toda chamada, inclusive na repetição com a mesma chave, porque as duas são idempotentes. Falha em qualquer passo responde 503, e a repetição é segura.
- **Indicador de troca obrigatória (item 4)**: é a senha temporária vigente do usuário, que a Auth API já guarda, uma por usuário. Liga em toda emissão; desliga na troca concluída (já invalida hoje) e, a partir desta spec, também na redefinição de senha (`resetPassword` passa a invalidar a temporária vigente). O login já abre a sessão restrita quando a senha temporária vigente confere, em qualquer situação que permita sessão; com a definitiva apagada, o reativado só entra com a temporária. **(Tech Lead, aceita de antemão no modo direto, 2026-12-13.)** Motivo: o estado já existe por usuário e tem o ciclo de vida que o ADR pede, sem coluna nem migração (princípio IX). Como desfazer: coluna própria na credencial, com migração. A leitura de que isso cumpre "guarda, por usuário, o indicador" vai à revisão do PR.
- **Redefinição de senha do reativado (item 5)**: `forgotPassword` deixa de usar só "sem senha definitiva" como sinal de convidado e passa a usar também a situação do Serviço de Usuários: `active` e `registration_pending` redefinem, com ou sem senha definitiva; `invited` só redefine se já tiver senha definitiva; `invitation_expired` não inicia sessão (`RN-AUTH-01`) e continua sem redefinição, com ou sem senha. A mesma regra vale na verificação do código e na troca, e a recusa tem a resposta e o motivo de auditoria da conta inexistente. A situação bruta passa a ser guardada no usuário montado por `DirectoryUserRepository`, ao lado da situação de autenticação.
- **Convidado que já trocou a senha. Decisão (Tech Lead, 2026-12-14).** Motivo: quem troca a senha temporária e fecha o aplicativo antes da primeira leitura do próprio perfil continua `invited`, e antes desta spec redefinia a senha; recusá-lo seria uma regressão. Como desfazer: recusar todo `invited` em `_can_reset_password`, sem migração.
- **Sem migração na Auth API**: a finalidade vai para a auditoria (`purpose` nos metadados de `temporaryPasswordIssued` e `temporaryPasswordReissued`, com `previousPasswordInvalidated`), e não para uma coluna. A repetição com a mesma chave devolve a emissão original, como hoje.

## D6. E-mail da reativação

- **Decisão**: template próprio na Auth API, ao lado do template do convite (`invitation_email_templates.py`), com o layout comum (`email_layout.py`) e os textos da seção "E-mail da reativação" do `spec.md`. O remetente do convite ganha `send_reactivation_email(email, temporary_password)`, com o mesmo link de download da configuração (ADR-026). O e-mail não fala em convite, não traz o vínculo nem quem reativou e não tem o passo do autocadastro. "Copiar senha" segue a mesma pendência do e-mail do convite.
- **Motivo**: o envio, o link e a validade são os do convite (ADR-056, alternativas). Um template a mais é o mínimo.

## D7. Permissão

- **Decisão (ADR-056, item 6; T7)**: `USERS_REACTIVATE = "users.users.reactivate"` no `PERMISSION_CATALOG`, sem escopo aceito, com a descrição da [Matriz de Permissões de Usuários](../../docs/03-modulos/usuarios/matriz-de-permissoes.md). O serviço exige `principal.has_unrestricted(USERS_REACTIVATE)` e não consulta a árvore de cargos. O `admin` a recebe implicitamente.
- **Limite conhecido**: até a revisão do ADR-030, registrar a permissão não invalida o cache do `admin`; a permissão aparece para ele quando o cache vence. O quickstart pede a invalidação manual no ambiente local.

## D8. Ponto de entrada no detalhe (USR 15.38)

- **Decisão**: `app/users/[id]/index.jsx` passa `onReactivate` a `UserDetails` (propriedade criada pela T047 da SPEC-015) quando o usuário está `inactive` e quem abre tem `users.users.reactivate` (concessão sem escopo, a única que o catálogo aceita). O toque abre `/users/<id>/reactivate`. Quem chega ao detalhe do inativo já tem `users.users.read` sem escopo (SPEC-020).
- **Motivo**: a SPEC-015 já deixou a propriedade; esta spec só decide quando passar.

## D9. Ponto de entrada no convite (USR 15.30): como chegar ao detalhe do inativo

- **Problema** (relatado pela SPEC-015, research D14): o 409 `USER_EMAIL_BELONGS_TO_INACTIVE_USER` não traz o identificador do usuário inativo, e o frame leva "Reativar usuário" ao detalhe dele.
- **Opções avaliadas**:

  | Opção | Atende o frame | Precisa de ADR |
  | --- | --- | --- |
  | (a) `details.userId` opcional no 409, só para quem tem `users.users.reactivate` e `users.users.read` sem escopo | Sim | Sim: o erro do convite passaria a ligar o e-mail digitado a uma pessoa, inclusive para quem não tem `users.personalData.read` (LGPD; na dúvida, mão única) |
  | (b) Levar à lista filtrada por "Inativo" com a busca pelo e-mail | Não: o frame leva ao detalhe | Não |
  | (c) O aplicativo procura o inativo com a operação que já existe e mostra o botão só quando acha | Sim, para quem pode ver o e-mail | Não |

- **Decisão: opção (c)**. Quando o convite recebe esse 409 e a pessoa tem `users.users.reactivate` e `users.users.read` sem escopo, o aplicativo chama `listUsers` com `status=inactive`, `search` igual ao e-mail digitado e `pageSize=10`, e procura o item cujo `email` é igual ao digitado (sem diferenciar maiúsculas). Achou: passa `onReactivateInactive` ao `InvitationForm` (propriedade da T039 da SPEC-015), e o toque abre `/users/<id>`. Não achou, a busca falhou ou a pessoa não tem as permissões: o aviso aparece sem o botão, que é o mesmo USR 15.30 de quem não tem a permissão. Enquanto a busca roda, o botão não aparece. **(Tech Lead, aceita de antemão no modo direto, 2026-12-13.)**
- **Por que não revela nada novo**: a busca só compara o e-mail para quem tem `users.personalData.read` (ADR-055, item 5, SPEC-015), e só quem tem essa permissão recebe `email` no item. Sem ela, o item não traz o e-mail, nada confere, e o botão não aparece. No MVP, o único perfil é o `admin`, que tem tudo.
- **Pedido à UX/UI, sem travar tarefa**: quem tem `users.users.reactivate` sem `users.personalData.read` vê o USR 15.30 sem o botão. Vai na descrição do PR.
- **Como desfazer**: trocar pela opção (a), com ADR; ou tirar a busca e mostrar o aviso sem botão.

## D10. Formulário de reativação

- **Decisão (FR-016)**: rota nova `app/users/[id]/reactivate.jsx`, registrada em `app/users/_layout.jsx`. Modelo puro em `features/users/user-reactivation.js`: estado do formulário, campos obrigatórios (só para responder rápido; a regra vale no servidor), mensagens por `details.field` e o resultado de cada resposta (D11). Propriedade, setor e cargo como no convite revisado da SPEC-015, com o `JobTitleSheet` para o cargo, todos livres (FR-015). Confirmação antes do envio (USR 16.07), "Enviando…" com a tela bloqueada (USR 16.08), sucesso só depois do 200 (USR 16.09), descarte com o `DiscardChangesModal` (USR 16.14), `OfflineRetryBanner` (USR 16.16) e `InlineAlert` com "Tentar novamente" (USR 16.13). Os textos são os dos frames.
- **Chave idempotente**: o aplicativo gera a `Idempotency-Key` com `Crypto.randomUUID()` quando a pessoa confirma e a mantém enquanto nada for editado; "Tentar novamente" repete com a mesma chave, sem pedir de novo a confirmação já dada (como o research D12 da SPEC-015); qualquer edição gera outra chave no próximo envio. **(Tech Lead, aceita de antemão no modo direto, 2026-12-13.)**
- **Opções do vínculo**: `getReactivationOptions(context)` na fachada `services/users/users-service.js`, com o mesmo formato e a mesma fonte de `getTransferOptions` hoje (listagens de Estrutura Organizacional, sem escopo). A SPEC-019 troca a fonte depois, sem mudar a assinatura (research D7 da SPEC-015). **(Tech Lead, aceita de antemão no modo direto, 2026-12-13.)** Motivo: a reativação é sem escopo, e as opções do convite e da transferência podem passar a vir travadas pelo escopo dessas permissões.
  - **Troca da fonte (2026-12-19, merge da SPEC-019)**: `getReactivationOptions` passa a usar `getUserFilterOptions` (`GET /users/filter-options`). **Motivo**: `getUserTransferOptions` recusa o usuário inativo com 409, e `getInvitationOptions` pede `users.invitations.create`; a do filtro devolve a estrutura ativa inteira a quem tem `users.users.read` sem escopo, que quem reativa já precisa ter (ADR-056). **Como desfazer**: trocar a fonte em `users-service.api.js`, sem mudar a assinatura.
- **Mock (ADR-021)**: `reactivateUser` no `users-service.mock.js`, com sucesso, `USER_INVALID_STATE`, `VALIDATION_ERROR` por campo, `FORBIDDEN`, `SERVICE_UNAVAILABLE` e repetição pela chave.

## D11. Resultado de cada resposta no aplicativo

| Resposta | Tela | Observação |
| --- | --- | --- |
| 200 | USR 16.09 | Só depois da resposta (FR-006) |
| 400 com `details.field` | USR 16.10 (ausente) e USR 16.11 (inválido), junto ao campo | O usuário continua inativo |
| 409 `USER_INVALID_STATE` | USR 16.12 | Outra pessoa já reativou, ou o usuário não está inativo |
| 403 | USR 16.15, sem o nome técnico | Recarrega as permissões (`reload()`), como o research D10 da SPEC-015 |
| 404 | `UserUnavailableState` da SPEC-015 | Como o detalhe |
| 409 `JOB_TITLE_WITHOUT_ROLES` | Junto ao campo Cargo, com o tratamento e o texto do convite (seção 5.6 da Especificação de UX/UI — Usuários) | DEC-108 q2. O usuário continua inativo |
| 409 `IDEMPOTENCY_KEY_REUSED`, 503 e demais | USR 16.13 | "Tentar novamente" gera chave nova só no caso de `IDEMPOTENCY_KEY_REUSED` |
| Falha de conexão (`isNetworkFailure`) | USR 16.16 | Nada é registrado como concluído |

## D12. Senha temporária vencida do reativado no login

- **Técnico**: a resposta continua `AUTH_TEMPORARY_PASSWORD_EXPIRED`, que só vem com a senha temporária correta (decisão de 2026-10-07 no contrato), e o reativado redefine a senha por "Esqueci minha senha" (D5).
- **Tela**: o aplicativo mostra hoje "Peça um novo convite…", que não vale para quem foi reativado e contradiz o e-mail da reativação. A DEC-108 q1 definiu um texto único: "Sua senha temporária venceu. Se você recebeu um convite, peça um novo a quem convidou. Se o seu acesso foi reativado, toque em "Esqueci minha senha"."

## D13. Edição de outro usuário (ADR-034)

- **Decisão**: nenhuma rota de escrita em `/users/{id}` além das que já existem (transferir, inativar e, agora, reativar), e nenhuma ação "Editar" no detalhe. Um teste de contrato confere que `PATCH` e `PUT` em `/users/{id}` não são aceitos, e o teste de tela da SPEC-015 (T046) já confere a ausência de "Editar".

## D14. Situação das operações no contrato

- `reactivateUser` nasce `APROVADO_NAO_IMPLEMENTADO` e passa a `IMPLEMENTADO` com o código. `issueTemporaryPassword` passa a `AJUSTE_APROVADO` e volta a `IMPLEMENTADO` com o código. `login`, `forgotPassword` e `resetPassword` já estão em `AJUSTE_APROVADO` por outras entregas e ficam assim. O cabeçalho dos contratos e `info.version` não mudam (C11); o último PR do grupo a receber merge acrescenta o ADR-056 em `x-sura-adrs` e a linha de "Origem da alteração".

## D15. Inativação ainda não concluída

- **Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-14)**: com inativação sem `revoked_at`, `reactivateUser` responde 409 `USER_INVALID_STATE`, sem alterar nada, até a inativação ser concluída.
- **Motivo**: a situação `inactive` é gravada antes de confirmar a revogação das sessões e o fim das responsabilidades (ADR-025 e ADR-040, decisão 6). Reativar nesse intervalo manteria a pessoa como responsável da propriedade, contra a `RN-ORG-112`.
- **Como concluir a inativação**: repetir `inactivateUser`, que retoma a pendente.
- **Como desfazer**: retirar a consulta de `_can_reactivate`, no repositório da reativação, e o trecho do contrato.

## D16. Situação de volta de quem não concluiu o autocadastro

- **Decisão (Tech Lead, 2026-12-14; ADR-056, item 2)**: quem foi inativado antes de concluir o autocadastro volta `registration_pending`; quem concluiu volta `active`. A situação é calculada na criação da pendente e gravada em `new_status`: a retomada e a repetição com a mesma chave usam a gravada, e o inativo não tem como concluir o cadastro nesse intervalo.
- **Critério**: o usuário tem nome (`first_name` e `last_name`), que só `completeMyRegistration` grava e nada apaga. É o que o serviço já usa para omitir o `name`. O `registered_at` foi descartado porque a carga local cria usuários ativos sem ele, e eles voltariam pendentes.
- **Motivo**: como `active`, a pessoa ficaria sem nome nem CPF e sem caminho, porque `completeMyRegistration` só aceita `registration_pending`.
- **Aplicativo**: o detalhe mostra "Cadastro pendente" e o e-mail no lugar do nome, e o primeiro acesso leva ao autocadastro depois da troca da senha, como já fazia para o convidado. No 409 `USER_INVALID_STATE` de quem não tem nome, a tela usa o texto da transferência ("Ação indisponível"), porque "já está ativo" seria falso.
- **Como desfazer**: devolver sempre `active` em `status_after_reactivation`, com revisão do ADR-056; quem já voltou pendente conclui o cadastro normalmente.
