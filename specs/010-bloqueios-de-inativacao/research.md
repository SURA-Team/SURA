# Pesquisa: Bloqueios de inativação e cancelamento de convites

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-08, revista em 2026-12-10 (D14, D16, D17, D19 e D20) e em 2026-12-14 (estado do código, D5, D11, D16, D17 e D20 a D25)

Decisões técnicas do Tech Lead para a SPEC-010 (ADR-039, item 4). As decisões de mão única dos bloqueios estão no [ADR-052 — Bloqueios de inativação e de retirada de vínculo](../../docs/02-arquitetura/adrs/ADR-052-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md); as daqui são o "como". Cada uma traz a decisão, o motivo e as alternativas descartadas. O estado atual do código foi conferido em 2026-12-08, no merge `e6abe743` da branch, e de novo em 2026-12-14, no merge `93795c6b`.

## Estado atual do código

- **`org-api`:**
  - A inativação da propriedade já conta os colaboradores no `users-api`, mas não lê os convites pendentes.
  - A inativação do setor só confere o vínculo com tipo de propriedade. Usuários, convites e responsabilidades ficam fixos em zero em `property_type_sector_link_inspector.py`, e a resposta ainda pode devolver `activeResponsibilitiesCount`.
  - A inativação e a exclusão do cargo leem ocupantes e convites de um inspetor que devolve sempre zero (`sector_list_job_title_usage_inspector.py`). A inativação ainda recusa com `JOB_TITLE_HAS_ACTIVE_SUBORDINATES`.
  - A retirada de cargo da lista do setor (`sector_job_title_service.py`) não confere os ocupantes.
  - A retirada de setor do tipo já consulta `countSectorUserLinks`, mas `SectorLinkCount.blocks_removal` ainda bloqueia por convites pendentes, e só os setores bloqueados são devolvidos, sem o total de convites.
  - Os responsáveis da propriedade ficam em `property_managers` (SPEC-013): a inativação apaga as linhas e audita `endedResponsibilities`.
  - Não existe `details.effects`, cancelamento de convites, retirada dos cargos ao inativar o setor nem herança do cargo superior.
  - Cada método de repositório abre e confirma a própria transação. O setor é a exceção: o `save` aceita um `check` executado dentro da transação, com a linha travada (`postgres_sector_repository.py:27-48`).
  - O cliente do `users-api` (`users_api_collaborator_counter.py`) manda o token do usuário em `Authorization`, sem token de serviço. O `org-api` confere tokens de serviço (`api/internal_auth.py`), mas não os emite.
- **`users-api`:**
  - O convite é o próprio usuário, em `users.status`. A propriedade, o setor e o cargo ficam em `user_official_links`, a mesma tabela do vínculo do colaborador.
  - O cancelamento individual (`invitation_service.py:205-258`):
    1. passa a situação a `invitation_cancelled` e cria um registro em `invitation_cancellations`;
    2. chama `revokeTemporaryPassword` na Auth API;
    3. confirma o registro com `revoked_at`.
  - O cancelamento individual exige que quem cancela seja quem convidou.
  - `countPropertyUserLinks` ainda não devolve `pendingInvitationsCount`. `countSectorUserLinks` já conta os convites pendentes.
  - Não existe contagem por cargo nem cancelamento em lote.
  - Os clientes da Auth API não enviam o token de serviço, que a Auth API exige fora de `local` e `test`.

## D1. Uma operação só entre `org-api` e `users-api`

**Decisão** (esclarecimento de 2026-12-08 da spec):
- As cinco operações que cancelam convites rodam no `org-api` numa transação única do banco, que inclui a trava do registro e as alterações.
- Antes de confirmar, o `org-api` chama o cancelamento em lote do `users-api` (D3) e só confirma a transação depois da resposta de sucesso.
- Se o `users-api` falhar ou não responder, o `org-api` repete a chamada uma vez, com a mesma chave (D5). Se falhar de novo, desfaz a transação e responde 503 `SERVICE_UNAVAILABLE`.
- Se a confirmação da transação falhar depois do sucesso do cancelamento, a resposta é 500 `INTERNAL_ERROR`, e o caso é registrado como a exceção da spec (D13).

As cinco operações são:
- `inactivateProperty`;
- `inactivateSector`;
- `inactivateJobTitle`;
- `replacePropertyTypeSectors`, quando retira setor;
- `replaceSectorJobTitles`, quando retira cargo.

**Como fica no código:** cada repositório envolvido ganha um método que aplica a operação inteira numa só transação e recebe um `before_commit`, executado depois das alterações e antes da confirmação. É o mesmo padrão do `check` que o `save` do setor já usa.
- **Propriedade:** inativação, com o fim do responsável.
- **Setor:** inativação, com a retirada da lista de cargos (D8).
- **Cargo:** inativação, com a herança dos cargos de baixo (D7).
- **Listas:** substituição.

O caso de uso monta o `before_commit` com a avaliação (D6) e o cancelamento.

**Motivo:** é a única opção que mantém o 503 e o "nada é aplicado" que o contrato já promete e que as SPEC-005 a SPEC-008 seguem, sem peça nova. As opções estão no esclarecimento de 2026-12-08 da spec.

**Alternativas descartadas:**
- **Cancelar primeiro e desfazer o cancelamento:** devolveria o convite de cancelado a pendente, mexendo na credencial do ADR-026.
- **Cancelar depois de concluir, com rotina ou fila:** mudaria o 503 do contrato, e a fila exige ADR de mensageria (HLD, seção 5.4).
- **Unit of work genérico no `org-api`:** é uma reorganização estrutural que a constituição (IX) não deixa misturar com regra funcional. O `before_commit` por repositório resolve só as cinco operações.

## D2. Ordem dentro do `users-api`: revogar antes de mudar a situação

**Decisão:** o cancelamento em lote:
1. trava os convites do alcance e cria um registro pendente em `invitation_cancellations` por convite, com a chave da operação, sem mudar a situação;
2. chama `revokeTemporaryPassword` na Auth API para cada um, com o `id` do registro como `Idempotency-Key`, como no cancelamento individual;
3. numa segunda transação, passa a `invitation_cancelled` só os convites ainda pendentes. Para cada um, grava `revoked_at`, o evento `cancelled` em `invitation_events` com o motivo e a origem, e a auditoria.

Se a Auth API falhar, a resposta é 503 e nenhuma situação muda. Repetir com a mesma chave retoma os registros pendentes.

**Motivo:** a falha da Auth API é a mais provável no lote e acontece antes de qualquer mudança de situação. Assim, o `users-api` cumpre o "nada é aplicado" de que o `org-api` depende (D1). O único efeito que sobra é a senha temporária revogada de um convite que continua pendente. Quem convidou recupera o convite com o reenvio, que emite senha nova. Como a operação existe justamente para cancelar esses convites, quem a pediu normalmente a repete.

**Alternativa descartada:** a mesma ordem do cancelamento individual (situação antes da revogação). Com ela, toda falha da Auth API deixaria convites cancelados com a estrutura sem alteração, e a exceção rara da spec deixaria de ser rara. O cancelamento individual não muda.

## D3. Cancelamento em lote por alvos

**Decisão:** uma operação interna nova no contrato de Usuários, `cancelPendingInvitations` (`POST /users/invitations/pending-cancellations`).
- **Corpo:**
  - a chave da operação (`operationKey`);
  - o motivo (`reason`);
  - a origem (`origin`: a operação de Estrutura Organizacional, o tipo e o identificador do recurso);
  - de 1 a 100 alvos.
- **Alvo:** é um filtro com pelo menos um de `propertyIds` (até 1.000), `sectorId` e `jobTitleId`. Um convite entra quando o vínculo do convite corresponde a todos os campos informados.
- **Resposta:** a quantidade cancelada.

| Operação de Estrutura Organizacional | Alvos | `reason` |
| --- | --- | --- |
| `inactivateProperty` | `{propertyIds: [P]}` | `property_inactivated` |
| `inactivateSector` | `{sectorId: S}` | `sector_inactivated` |
| `inactivateJobTitle` | `{jobTitleId: J}` | `job_title_inactivated` |
| `replacePropertyTypeSectors` | um alvo por setor retirado: `{sectorId: S, propertyIds: [propriedades do tipo]}` | `sector_removed_from_property_type` |
| `replaceSectorJobTitles` | um alvo por cargo retirado: `{sectorId: S, jobTitleId: J}` | `job_title_removed_from_sector` |

**Motivo:** uma operação cobre o alcance das cinco (FR-012). O mesmo filtro de alvo, em `domain/` do `users-api`, serve à contagem (D4), e por isso o número da recusa, o da consulta prévia e o do cancelamento usam o mesmo critério. O limite de 1.000 propriedades cobre todas as propriedades de um tipo numa só chamada, sem dividir a chave da operação.

**Alternativa descartada:** uma operação por forma de alcance (propriedade, setor, cargo e assim por diante). Seriam cinco rotas e cinco critérios para manter iguais.

## D4. Contagens

**Decisão:**
- **`countPropertyUserLinks`:** passa a devolver `pendingInvitationsCount` (FR-010), como o contrato já prevê com `AJUSTE_APROVADO`.
- **Contagem nova `countStructureUserLinks`** (`GET /users/structure-link-counts`), para o FR-011:
  - recebe `sectorId` (opcional, um só) e `jobTitleId` (opcional, até 100), com pelo menos um dos dois;
  - devolve um item por cargo informado, dentro do setor quando ele vier, ou um item para o setor quando não vier cargo;
  - cada item traz `linkedUsersCount` (situações `active`, `registration_pending` e `blocked`) e `pendingInvitationsCount` (`invited` e `invitation_expired`), no critério de `countSectorUserLinks`.
- **`countSectorUserLinks`:** continua como está e dá o detalhe por propriedade da retirada de setor do tipo. O total de convites da operação é a soma dos pares de todas as propriedades do tipo.

| Operação | Contagem usada |
| --- | --- |
| `inactivateProperty` | `countPropertyUserLinks` |
| `inactivateSector` | `countStructureUserLinks` com `sectorId` (os convites do setor em todas as propriedades) |
| `inactivateJobTitle` e `deleteJobTitle` | `countStructureUserLinks` com `jobTitleId` |
| `replacePropertyTypeSectors` | `countSectorUserLinks`, já usada |
| `replaceSectorJobTitles` | `countStructureUserLinks` com `sectorId` e os `jobTitleId` retirados |

**Motivo:** uma única contagem nova cobre o cargo, o par setor e cargo e o setor em todas as propriedades. O critério é o mesmo filtro de alvo de D3.

**Alternativa descartada:** a contagem por alvos no corpo de um `POST`. Fugiria do padrão `GET` das contagens internas, sem ganho para os casos desta spec.

## D5. Chave da operação e repetição

**Decisão:**
- **Chave:** o `org-api` gera uma `operationKey` (UUID) por requisição e a envia no cancelamento.
- **Repetição pelo `users-api`:** a mesma chave devolve a quantidade já cancelada com ela, mais a dos convites do alcance que ainda estiverem pendentes, e retoma os registros pendentes da chave.
- **Conflito:** a mesma chave com outro motivo ou outra origem é recusada com 409 `IDEMPOTENCY_KEY_CONFLICT`. Os alvos não são comparados: as colunas de D12 não os guardam, e o `org-api` nunca reusa a chave com outros alvos (plano, D27).
- **Repetição pelo `org-api`:** sem resposta, ou com 5xx, o `org-api` repete uma vez com a mesma chave. Com a resposta perdida depois do sucesso, a repetição recebe o mesmo resultado e a operação é concluída.
- **Operação de Estrutura repetida** depois de concluída (caso de borda da spec): é outra requisição, com outra chave. Não encontra convites pendentes, porque já foram cancelados, e devolve zero.

A chave fica gravada em cada registro de `invitation_cancellations` (D12).

**Motivo:** a resposta perdida depois do sucesso é a falha mais provável entre os dois serviços. A repetição com a mesma chave a resolve sem cair na exceção da spec.

**Alternativa descartada:** `Idempotency-Key` em tabela própria de solicitações. A chave nos registros de cancelamento basta.

## D6. Avaliação única para a recusa e a consulta prévia

**Decisão:** cada uma das cinco operações ganha, no caso de uso, uma avaliação (`assess_*`) que devolve:
- se a operação seria bloqueada;
- o código;
- `details`, no formato do 409, com as contagens de valor zero.

A ação e a consulta prévia chamam a mesma avaliação. A ação a chama dentro da transação (D1), depois da trava; a consulta prévia, sem trava.

As cinco consultas prévias novas no contrato de Estrutura Organizacional (FR-017):
- `getPropertyInactivationImpact` (`GET /properties/{id}/inactivation-impact`);
- `getSectorInactivationImpact` (`GET /sectors/{id}/inactivation-impact`);
- `getJobTitleInactivationImpact` (`GET /job-titles/{id}/inactivation-impact`);
- `getPropertyTypeSectorsRemovalImpact` (`GET /property-types/{type}/sectors/removal-impact?sectorId=…`);
- `getSectorJobTitlesRemovalImpact` (`GET /sectors/{id}/job-titles/removal-impact?jobTitleId=…`).

Comportamento das consultas:
- **Resposta:** 200 com `blocked`, `code` e `details`, mesmo quando a ação seria bloqueada, para que o aplicativo mostre o bloqueio sem pedir a ação.
- **Permissão e escopo:** os mesmos da ação.
- **Registro já inativo:** o mesmo 409 da ação.
- **Serviço de Usuários indisponível:** 503.
- **Nas retiradas:** os parâmetros são os setores ou cargos que sairiam da lista. Um identificador que não está na lista atual é recusado com 400.

**Motivo:** o FR-017 exige as mesmas contagens da recusa, e o caminho mais curto é usar o mesmo código. Devolver 200 com `blocked` evita o desvio do aplicativo por uma recusa que não é erro.

**Alternativas descartadas:**
- **Uma consulta genérica com o tipo da operação como parâmetro:** misturaria cinco permissões numa rota.
- **Um `dryRun` nas próprias operações:** essas operações exigem `If-Match` e não devem ter efeito colateral variável.

## D7. Herança do cargo superior

**Decisão:**
- Na inativação e na exclusão, todos os cargos diretamente abaixo do cargo removido, ativos ou inativos, passam a ter como superior o superior do removido, ou `null` quando ele estava no topo. Isso acontece na mesma transação, com a trava da árvore `pg_advisory_xact_lock(57001)`, já usada em `update_parent`.
- `details.effects.subordinatesCount` conta esses mesmos cargos.
- A exclusão religa os cargos antes de apagar, porque a FK `ON DELETE SET NULL` mandaria todos ao topo.
- A recusa `JOB_TITLE_HAS_ACTIVE_SUBORDINATES` sai do código, dos testes e do tratador de erro (FR-009).

**Motivo:** a árvore não pode passar por um cargo inativo, e o contador mostra exatamente o que a operação muda.

**Alternativa descartada:** religar só os inferiores ativos. Deixaria os inativos pendurados no cargo removido.

## D8. Retirada dos cargos da lista do setor inativado

**Decisão:** na mesma transação da inativação do setor, o `org-api`:
- apaga as linhas de `sector_job_titles` do setor;
- incrementa a versão em `sector_job_title_versions`.

`details.effects.removedJobTitlesCount` é o número de linhas da lista (FR-008). Os cargos não mudam e continuam nas listas dos demais setores. A resposta deixa de devolver `activeResponsibilitiesCount`, que só existe no código, não no contrato nem no aplicativo.

**Motivo:** a decisão já está no contrato (TASK-DOC-066). O nome `removedJobTitlesCount` segue o padrão `…Count` de `details.effects`.

## D9. Forma das respostas

**Decisão:** o 409 de cada operação segue o contrato vigente, com três mudanças:
- `inactivateSector` ganha `details.effects.removedJobTitlesCount`;
- `inactivateJobTitle` deixa de recusar por convites, que passam a `details.effects.pendingInvitationsCount`;
- toda contagem aparece mesmo com valor zero.

`deleteJobTitle` mantém `JOB_TITLE_IN_USE`, com `sectorsCount` e `linkedUsersCount`. Convite pendente sozinho não impede a exclusão nem é cancelado por ela: o convite exige o cargo na lista de um setor, que já bloqueia.

## D10. Quando o Serviço de Usuários é necessário

**Decisão:** sem resposta do Serviço de Usuários, a recusa é 503 `SERVICE_UNAVAILABLE` (FR-007) em:
- `inactivateProperty`, `inactivateSector` e `inactivateJobTitle`, para as contagens e o cancelamento;
- `deleteJobTitle`, para os ocupantes;
- `replacePropertyTypeSectors` e `replaceSectorJobTitles`, quando retiram itens.

A substituição que só acrescenta setores ou cargos não consulta o Serviço de Usuários e é concluída sem ele, como o contrato já decide para `replacePropertyTypeSectors`. O cenário 9 da história 1, o FR-007 e o SC-006 da spec foram ajustados para dizer isso.

A contagem continua com o timeout de 2 s e uma repetição (`settings.py:20-28`). Para o cancelamento, o timeout é próprio, de 15 s, porque ele revoga uma credencial por convite na Auth API.

**Motivo:** acrescentar não cancela nem bloqueia nada. Recusar sem necessidade contradiria o contrato.

## D11. Autenticação entre serviços

**Decisão:** seguir o ADR-031 nas chamadas desta spec.
- **`org-api` → `users-api`:** o `org-api` passa a emitir o token de serviço, com o `ServiceTokenProvider` de `sura-common` (`service_auth/provider.py`), e o envia em `Authorization` com `aud=usuarios`. O token do usuário vai em `X-Forwarded-Authorization`. Isso vale para todas as chamadas do `UsersApiLinkCountClient` e para os clientes novos. Os clientes do vínculo oficial, dos candidatos a responsável e da consulta de usuários continuam com a TASK-USER-034.
  - O emissor fica em `infrastructure/clients/service_token.py`, no molde do `users-api`, e é ligado em `api/dependencies.py`. Sem o segredo, a chamada segue sem o token de serviço, com o do usuário em `Authorization`, como `local` e `test` aceitam. Fora deles, o `org-api` não sobe sem o segredo (plano, D29).
- **`users-api` → Auth API:** os clientes de revogação e de emissão da senha temporária passam a enviar o token de serviço, com o provedor que o `users-api` já tem (`infrastructure/clients/service_token.py`). O destino é `aud=autenticacao-e-acessos`. Isso também corrige o cancelamento individual fora de `local` e `test`.
- **No contrato de Usuários:**
  - as operações novas declaram `security: serviceToken` e o cabeçalho `X-Forwarded-Authorization`;
  - `countPropertyUserLinks` e `countSectorUserLinks` passam a declarar o mesmo, só registrando o que o `users-api` já exige (`internal_auth.py:108-131`).
- **Configuração:** o `org-api` ganha `SERVICE_CLIENT_SECRET`, o mesmo nome usado no `users-api` e no `chat-api`, e `USERS_API_CANCELLATION_TIMEOUT_SECONDS`, com padrão 15 (D10). O identificador `estrutura-organizacional` já está no cadastro da Auth API.

**Motivo:** sem isso, as contagens e o cancelamento só funcionam em `local` e `test` (FR-013).

## D12. Dados novos no `users-api` e revisão do ADR-026

**Decisão:**
- **Migração `user033a`** em `invitation_cancellations`, com cinco colunas novas, anuláveis para os registros já existentes:
  - `operation_key`, com índice;
  - `reason`;
  - `origin_operation`;
  - `origin_resource_type`;
  - `origin_resource_id`.
- **Índices** em `user_official_links.sector_id` e `user_official_links.job_title_id`, para as contagens e o cancelamento por setor e por cargo.
- **Evento `cancelled`** em `invitation_events`: leva o motivo e a origem em `details`, que já é JSON.

Pelo teste de mão única do AGENTS.md, isso muda o schema e retira a exigência de que só quem convidou cancela. Por isso, o [ADR-026 — Convite e credencial temporária](../../docs/02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md) é revisto neste PR, com a seção "Cancelamento pela Estrutura Organizacional".

**Motivo:** o FR-012 exige o motivo e a origem em cada convite cancelado, para a auditoria e para o aviso da SPEC-040 — Notificações do SURA (DEC-060, que substitui a DEC-048 q1 nesse ponto). A tabela de cancelamentos já tem um registro por convite cancelado.

**Alternativa descartada:** guardar o motivo e a origem só em `invitation_events.details`. A retomada pela chave (D5) precisa consultar por coluna indexada.

## D13. Auditoria e registro da exceção

**Decisão:**
- **`users-api`:** registra, para cada convite, `InvitationCancelled` e `TemporaryPasswordRevoked`. Em `metadata` vão `reason`, `origin` e `operationKey`, e quem fez a operação vem do token encaminhado.
- **`org-api`:** os eventos de cada operação passam a levar em `metadata`:
  - `operationKey` e `cancelledInvitationsCount`;
  - `removedJobTitlesCount` na inativação do setor;
  - os cargos religados na inativação e na exclusão do cargo.
- **Exceção da spec:** quando a transação falha depois do sucesso do cancelamento, o `org-api` registra:
  - o evento de auditoria `InvitationCancellationWithoutStructureChange`, com `success=false`, `operationKey`, a operação, o recurso e o identificador de correlação;
  - um log de erro com os mesmos campos.

  A correção é manual: quem opera procura os convites pela `operationKey` e decide repetir a operação ou reenviar os convites.
- **Histórico funcional (ADR-029):** o histórico do `org-api` é da SPEC-012, que recebe merge antes desta. Os itens dos efeitos desta spec são gravados aqui, com o `history` dela (D31 no [plano](plan.md#decisão-de-2026-12-15)). O do convite já é `invitation_events`.

## D14. Permissões

**Decisão:**
- **Consultas prévias:** a permissão e o escopo da ação correspondente (`x-sura-permissao` igual).
- **`cancelPendingInvitations`:** não confere permissão de usuário. Quem chama é o serviço `estrutura-organizacional`, que já conferiu a permissão da operação dele. O token do usuário é obrigatório só para identificar o autor na auditoria. Essa decisão entra na revisão do ADR-026 (D12).
- **`countStructureUserLinks`:** exige `users.links.read` sem escopo, porque a contagem não pertence a uma propriedade. Com a permissão só com escopo, a resposta é `FORBIDDEN`, como nos históricos do setor e do cargo (SPEC-020). O `org-api` devolve esse 403 como 403 (`raise_forbidden_from`) em todas as operações desta spec, inclusive as consultas prévias. Só a SPEC-011 converte o 403 da contagem em número ausente, e só nos campos agregados dela (mapa-G1, T4, aceito pelo Tech Lead); a semântica das operações de bloqueio não muda.

**Motivo:** quem inativa um setor não é quem enviou os convites. Exigir `users.invitations.create` de cada autor tornaria a operação impossível.

## D15. Convite criado ou aceito durante a operação

**Decisão:** fica fora desta spec.
- O convite criado entre o cancelamento e a confirmação da transação do `org-api` pode escapar: o `users-api` confere a estrutura em `resolve_link` lendo o estado ainda não confirmado.
- O aceite do convite não confere a estrutura.
- A janela é a da transação, segundos numa operação de administração rara.

A conferência no aceite e um novo cancelamento depois da conclusão ficam como pendência fora do escopo, registrada no plano.

**Motivo:** fechar a janela exigiria uma trava entre serviços ou a conferência da estrutura no primeiro acesso, uma mudança no fluxo do ADR-026 sem pedido da spec.

## D16. Aplicativo

**Decisão:**
- **Serviços:** cada serviço de `apps/mobile/src/services/` (`properties`, `sectors` e `job-titles`; as listas de setores do tipo e de cargos do setor ficam em `sectors`) ganha a consulta prévia nos modos API e mock.
- **Telas:** ao tocar em inativar ou em confirmar a retirada, a tela chama a consulta prévia e mostra o carregamento.
  - Se `blocked`, abre o pop-up de bloqueio que já existe.
  - Se não, abre a confirmação com a quantidade de convites a cancelar e, no setor, a de cargos que saem da lista.
- **Mock:** as contagens do mock seguem a mesma regra das recusas. Os mocks que ainda recusam pela regra antiga passam à do ADR-052: cargo (convites e cargos inferiores), setor (usuários e convites) e retirada de cargo da lista (convites).
- **Conclusão:** depois do 200, a tela mostra o aviso de sucesso com `effects.cancelledInvitationsCount` quando ele for maior que zero (PROP 10.04, SET 10.04, CARG 10.04 e VINC 10.07); com zero ou sem o campo, vale o aviso de sucesso das specs das telas (D19).
- **Falha da consulta prévia** (DEC-083 q1): a tela segue o padrão do 10.05, com **Tentar novamente**, que repete a consulta, e **Fechar**, sem abrir a confirmação.
- **Cargo** (DEC-083 q3): a confirmação mostra também `effects.subordinatesCount`.

**Motivo:** a regra de quantos convites são cancelados fica no servidor. O aplicativo só mostra o que a consulta prévia devolve (constituição, VIII).

## D17. Ordem com as SPEC-005 a SPEC-008

**Decisão:**
1. **Backend e contrato primeiro:** `users-api`, depois `org-api`.
2. **Aplicativo:** as confirmações entram depois, sobre as telas que estiverem na `dev` quando as tarefas de tela começarem.
   - Se a SPEC-005, a 006, a 007 ou a 008 já tiver recebido merge, esta spec trabalha sobre a versão delas.
   - Se não, a que receber merge depois resolve o conflito de texto.
   - O aplicativo das retiradas, os textos de bloqueio e o mock das retiradas são da SPEC-008 (plano dela, item 3). Esta spec acrescenta só a quantidade nas confirmações.
   - A confirmação do setor mostra os cargos que saem da lista pela consulta prévia, e não pela lista do detalhe (SPEC-006, FR-013).
   - O 503 das cinco ações segue os frames PROP, SET, CARG e VINC 10.05 e 10.08 (D20). O título do CARG 10.05 é "Não foi possível inativar agora", como no PROP e no SET (DEC-083 q2).
   - Os bloqueios e os avisos de sucesso seguem os frames 10.x da página da spec, que substituem os PROP, SET e CARG 03.x e os VINC 12.1 e 14 (D20).

**Em 2026-12-14:** a SPEC-005 está na `dev`; as SPEC-006, 007 e 008, não. As telas desta spec (T057 a T064 e T067 a T074) esperam as três, e os serviços do aplicativo (T066 e T079) não.

**Em 2026-12-15 (DEC-122 q1):** a ordem de merge é SPEC-006 e SPEC-007 → SPEC-008 → SPEC-012 → esta spec (D31 no [plano](plan.md#decisão-de-2026-12-15)).

**Motivo:** o backend não depende das telas, e as quatro specs dependem do backend desta. A branch empilhada só permite um nível (ADR-039).

## D18. Transação aberta durante chamadas HTTP

**Decisão:** é aceita nas cinco operações. São ações de administração raras, e a trava cobre só o registro (ou a lista) e, no cargo, a árvore. O limite é o timeout das chamadas (D10): 2 s com uma repetição na contagem e 15 s com uma repetição no cancelamento.

**Motivo:** é o custo da opção A (D1). A alternativa seria a compensação entre serviços.

## D19. Quantidade de convites cancelados na resposta de sucesso

**Decisão** (Tech Lead, aceita de antemão no modo direto, 2026-12-10; DEC-061 q2):
- As respostas 200 de `inactivateProperty`, `inactivateSector`, `inactivateJobTitle`, `replacePropertyTypeSectors` e `replaceSectorJobTitles` ganham, ao lado de `data`, o objeto `effects` com `cancelledInvitationsCount`, a quantidade devolvida por `cancelPendingInvitations`.
- O contrato o declara opcional, em envelopes próprios dessas cinco operações (`PropertyInactivationEnvelope`, `SectorInactivationEnvelope`, `JobTitleInactivationEnvelope`, `PropertyTypeSectorsReplacementEnvelope` e `SectorJobTitlesReplacementEnvelope`), e o schema `CompletedOperationEffects`. `data` não muda.
- O `org-api` sempre o envia nessas cinco operações, com zero quando não houve cancelamento, inclusive na substituição que só acrescenta. A rota monta o envelope com `build_success_response` e acrescenta `effects`, sem mudar o `sura-common`.
- O aplicativo lê o número da resposta, e não da consulta prévia: os dois podem diferir (caso de borda da spec). Sem o campo, trata como zero.
- `deleteJobTitle` não cancela convites e não muda.

**Motivo:** só a resposta da operação conhece a quantidade de fato cancelada. Manter `data` igual ao das leituras preserva o que as SPEC-005 a SPEC-008 e os mocks já leem. O nome espelha `details.effects` do 409: lá, o que seria cancelado; aqui, o que foi.

**Alternativas descartadas:**
- **Campo dentro de `data`:** misturaria o resultado da operação na entidade, e `Property`, `Sector` e `JobTitle` são usados pelas leituras, com `additionalProperties: false`.
- **Cabeçalho HTTP:** foge do envelope e não aparece nos mocks gerados do contrato (ADR-021).
- **Reusar o número da consulta prévia:** mostraria um número errado quando um convite muda de situação entre a confirmação e a conclusão.

**Como desfazer:** o campo é opcional e o aplicativo ainda não está nas lojas; basta tirá-lo do contrato e do `org-api` e voltar os `$ref` aos envelopes antigos.

## D20. Bloqueios, 503 e conclusão pelos frames 10.x

**Decisão** (Tech Lead, aceita de antemão no modo direto, 2026-12-10):
- Os frames PROP, SET, CARG e VINC 10.x da página [SPEC 010 — BLOQUEIOS E CANCELAMENTO DE CONVITES](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3134-6271) são a referência das telas desta spec.
- Esta spec confere com eles as telas de confirmação, de bloqueio, de 503 e o aviso de sucesso das cinco ações, sobre a versão das SPEC-005 a SPEC-008 na `dev` (D17), e ajusta o que divergir. As telas continuam das specs donas.
- Os pontos que estavam sem frame ou sem requisito seguem a DEC-083: falha da consulta prévia (q1), título do CARG 10.05 (q2), cargos inferiores no CARG 10.01 e 10.02 (q3) e **Abrir Vínculos → Propriedades** no SET 10.03 (q4).
- O NOTIF 10.01 é da SPEC-040 (DEC-060) e não é implementado.

**Motivo:** a página da spec substitui os PROP, SET e CARG 03.x e os VINC 12.1 e 14, e os FR-018 a FR-020 e os cenários 4.2 a 4.4, 4.7 e 4.8 estão nesta spec. Sem a conferência aqui, nenhuma spec garantiria que as telas seguem os frames novos.

**Como desfazer:** tirar as tarefas de conferência e ajuste do `tasks.md` e devolver a conferência às specs das telas.

## D21. Quando o cancelamento é chamado

**Decisão** (Tech Lead, aceita de antemão no modo direto, 2026-12-14):
- As três inativações e as substituições que retiram itens sempre chamam `cancelPendingInvitations` antes de confirmar, mesmo quando a contagem de convites é zero.
- A substituição que só acrescenta não chama o Serviço de Usuários (D10).
- A retirada de setor de um tipo sem nenhuma propriedade não conta nem cancela: a resposta traz zero. Um alvo de `replacePropertyTypeSectors` nunca é enviado sem `propertyIds`.

**Motivo:** a contagem pode mudar entre a avaliação e a confirmação. E um alvo só com `sectorId` é o da inativação do setor: cancelaria os convites dele em todas as propriedades, inclusive nas do outro tipo.

**Como desfazer:** trocar a condição no caso de uso; nada é gravado a mais.

## D22. Resultado desconhecido e recusa do cancelamento

**Decisão** (Tech Lead, aceita de antemão no modo direto, 2026-12-14), para a chamada e a repetição de D5:

| Última resposta de `cancelPendingInvitations` | `org-api` | Evento `InvitationCancellationWithoutStructureChange` |
| --- | --- | --- |
| 200 | Confirma a transação | Só se a confirmação falhar, com `cancellationOutcome: "confirmed"` (D13) |
| 503 `SERVICE_UNAVAILABLE` | Desfaz e responde 503 | Não: o `users-api` garante que nenhuma situação mudou (D2) |
| Sem resposta, ou outro 5xx, depois de a chamada ter sido enviada | Desfaz e responde 503 | Sim, com `cancellationOutcome: "unknown"`, e log de erro |
| 4xx | Não repete, desfaz e responde 503 | Não; só log de erro, com o status e o código recebidos |

**Motivo:** sem resposta conclusiva, os convites podem ter sido cancelados sem a estrutura mudar. A spec pede que esse caso fique registrado para correção manual ("falha [...] na confirmação do Serviço de Usuários"), e D13 só cobria a falha da gravação no `org-api`. O 4xx é defeito de integração ou de configuração: repetir não resolve, e o 403 de serviço não autorizado não é falta de permissão da pessoa.

**Precisão de 2026-12-14** (Tech Lead, aceita de antemão no modo direto): se a primeira chamada foi enviada e ficou sem resposta conclusiva, o 503 ou o 4xx da repetição não muda o resultado, que continua `"unknown"`, com evento e log. Motivo: a primeira chamada pode ter cancelado os convites, e a recusa da segunda não prova o contrário. Como desfazer: voltar a considerar só a última resposta em `_cancel_block`.

**Alternativa descartada:** consultar o `users-api` pela chave para descobrir o resultado. Exigiria uma rota nova, e quem opera já encontra os registros pela `operationKey`.

**Como desfazer:** retirar o registro do caminho sem resposta; o 503 não muda.

## D23. Envios incompletos do convite cancelado em lote

**Decisão** (Tech Lead, aceita de antemão no modo direto, 2026-12-14): no passo 3 de D2, o lote apaga os envios incompletos do convite cancelado (`InvitationSendModel` sem `completed_at`), como `start_cancellation` já faz no cancelamento individual.

**Motivo:** a chave de um envio aberto, retomada depois de um novo convite, devolveria a senha já revogada, e o envio aberto impediria a expiração. Fica no passo 3, e não no 1, porque até ali o convite continua válido.

**Como desfazer:** retirar a exclusão do passo 3.

## D24. Mais de 100 itens retirados numa substituição

**Decisão** (Tech Lead, aceita de antemão no modo direto, 2026-12-14):
- As contagens e os alvos do cancelamento vão em blocos de até 100.
- O primeiro bloco de cancelamento usa a `operationKey`; os seguintes, `<operationKey>:2`, `<operationKey>:3` e assim por diante, dentro do limite de 64 caracteres. `effects.cancelledInvitationsCount` é a soma dos blocos.
- Se um bloco falhar depois de outro ter sido concluído, vale a exceção da spec: 503, transação desfeita e o evento de D22, com `cancellationOutcome: "partial"` e a quantidade já cancelada.

**Motivo:** `sectorIds` e `jobTitleIds` não têm limite nos dois `PUT`, e as operações internas aceitam até 100 itens. As contagens do `UsersApiLinkCountClient` já são divididas assim.

**Alternativa descartada:** recusar a retirada de mais de 100 itens, o que seria uma regra nova no contrato.

**Como desfazer:** retirar a divisão, com um limite no contrato.

## D25. `effects` nos serviços do aplicativo

**Decisão** (Tech Lead, aceita de antemão no modo direto, 2026-12-14):
- `apiRequest` (`services/http/client.js`) ganha a opção `withEffects`, que acrescenta `effects` ao resultado, sozinha ou com `withEtag`, no padrão de `withWarnings`. Sem o campo no envelope, `effects` é `{ cancelledInvitationsCount: 0 }`.
- `inactivateProperty`, `inactivateSector`, `replacePropertyTypeSectors` e `replaceSectorJobTitles` devolvem `effects` ao lado dos campos atuais. A fachada de propriedades, que remonta o resultado, o repassa.
- `inactivateJobTitle` devolve hoje o próprio cargo: ganha o campo `effects` nele, sem mudar o formato.
- As consultas prévias têm, nos dois modos, o nome da operação do contrato e devolvem `{ blocked, code, details }`.

**Motivo:** o cliente HTTP devolve só `data` e descarta o resto do envelope. Acrescentar o campo mantém as telas atuais funcionando até as SPEC-006, 007 e 008 chegarem à `dev`.

**Como desfazer:** retirar a opção e o campo; as telas não dependem deles até T068.

## D26. Precisões da implementação

**Decisão** (Tech Lead, aceita de antemão no modo direto, 2026-12-14). Nenhuma muda regra, contrato ou dado já salvo:

| Precisão | Motivo | Como desfazer |
| --- | --- | --- |
| Se um convite do alcance é reenviado enquanto o lote corre, o `users-api` responde 503 sem cancelar nada, e a repetição do `org-api`, com a mesma chave, revoga a senha nova e o cancela. O convite aceito nesse meio-tempo fica fora | O reenvio gerou outra senha. Concluir sem ele deixaria um convite válido numa estrutura inativada | Voltar a pular o convite em `confirm_batch_cancellation` |
| Quando dois lotes alcançam o mesmo convite, quem conclui primeiro o cancela, mesmo que o outro tenha substituído o registro dele | Se o outro falhasse, o convite ficaria válido numa estrutura inativada | Voltar a pular o registro substituído |
| Repetir uma chave já concluída devolve a mesma quantidade e não cancela quem foi convidado de novo | A repetição é da mesma operação, e não de uma nova (D5) | Refazer a busca dos alvos na repetição |
| Cada senha revogada gera o seu `TemporaryPasswordRevoked` | Se o lote parar no meio, a auditoria mostra o que já foi revogado (D13) | Emitir um evento só no fim |
| O cancelamento tem circuit breaker próprio no `org-api` | Uma falha dele não derruba as contagens, e o contrário também vale | Usar o circuito compartilhado |
| A substituição que só acrescenta itens é auditada com zero convites e sem `operationKey` | Não houve chamada ao `users-api` (D21) | Omitir o campo do evento |
| Repetir uma inativação já concluída responde 409 `*_ALREADY_INACTIVE`, e repetir uma substituição, 200 com zero | É o que cada contrato já prevê para o estado repetido | Nenhum: segue o contrato |
| Definir o cargo superior e reativar um cargo conferem de novo, sob a trava da árvore, se o superior está ativo | Sem isso, um superior inativado ao mesmo tempo voltaria a ter cargos abaixo (D7) | Voltar à conferência só antes da trava |
| Excluir um cargo já excluído responde 404, sem um segundo evento | Duas exclusões simultâneas não podem gerar dois registros | Retirar a conferência do repositório |
| A versão da lista de cargos do setor sobe na inativação mesmo com a lista vazia | Quem estava editando a lista recebe 412, e não grava num setor inativo (D8) | Subir só quando houver retirada |
| Na consulta prévia de retirada, item repetido conta uma vez, e item que não está na lista responde 400 no nome do parâmetro (`sectorId` ou `jobTitleId`) | É o mesmo tratamento de conjunto dos `PUT` (D6) | Trocar o tratamento na leitura do parâmetro |
| No mock do aplicativo, os convites de setor e de cargo são números de exemplo, e só os da propriedade saem dos usuários do mock | O mock não relaciona convite com setor e cargo, e os números bastam para as telas | Ligar as contagens aos usuários do mock |
| `deleteJobTitle` não entra nos serviços do aplicativo | Nenhuma tela desta spec exclui cargo | Criar o serviço na spec que tiver a tela |
