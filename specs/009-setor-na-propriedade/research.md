# Pesquisa: Setor dentro da propriedade

Decisões técnicas do [plano](plan.md). Cada uma traz a decisão, o motivo e as alternativas descartadas. O estado do código foi conferido na branch da spec, depois do merge da `dev` de 2026-12-01.

## Estado atual

- **`org-api`**: nenhuma das operações do setor na propriedade existe. `listPropertyLinkedUsers` existe, mas recusa `sectorId` com 400 (`PropertyLinkedUsersQuery`, `extra="forbid"`). As permissões `structures.propertySectorManagers.update` e `structures.history.read` estão no catálogo (`domain/permissions.py`), mas nenhum serviço as verifica. Não há tabela de responsáveis de setor, de histórico nem de auditoria: a auditoria é log JSON (`StructuredLogAuditTrail`). `Property.sectors` traz só `{id, name}` dos setores do tipo.
- **`users-api`**: `countSectorUserLinks` já devolve `linkedUsersCount` e `pendingInvitationsCount` por par setor e propriedade. `listPropertyUserLinks` não filtra por setor nem busca. `lookupUsersByIds` está no contrato, mas não no código. A transferência e a inativação não avisam o `org-api`.
- **SPEC-013** (PR #150, `docs/SPEC-013-responsaveis-de-propriedade-e-setor`, ainda sem código): leva a propriedade a ter de 1 a 5 responsáveis numa tabela `property_managers`, retira a coluna `manager_id` (ADR-040) e cria no `org-api` as operações internas `checkUserPropertyManagerChange` e `applyUserPropertyManagerChange`, chamadas pelo `users-api` na transferência e na inativação. O plano dela já prevê que a spec do responsável do setor acrescente o efeito a essas operações. A referência do setor sem responsável próprio passa a ser o principal da propriedade (`RN-ORG-46`).
- **Aplicativo**: as telas do setor (hoje PROP 09.03, PROP 09.14 e PROP 09.30 a PROP 09.41; então PROP 09.03, 05.1 e 05.2) existem, mas `property-sectors-service.js` usa o mock nos dois modos, e o modo API esconde a navegação até elas. O detalhe do setor ainda oferecia "Inativar" e "Exportar dados", que não existem (DOC-068, q11 e q15).

## D1. Armazenamento dos responsáveis

**Decisão.** Duas tabelas no banco do `org-api`:

- `property_sector_manager_versions`: uma linha por par propriedade e setor que já teve responsável, com a versão da lista;
- `property_sector_managers`: um responsável por linha, com `is_primary` e `position`.

O `user_id` não tem chave estrangeira (ADR-001). A linha de versão é criada na primeira troca do par; antes dela, a lista está vazia. O detalhe está no [modelo de dados](data-model.md).

**Motivo.** É o padrão de `property_type_sector_versions` e `property_type_sectors`, já com repositório, trava `FOR UPDATE` e testes de concorrência. A versão separada dá o `ETag` mesmo com a lista vazia.

**Alternativas descartadas.**

- *JSON na tabela `properties`*: a troca de um setor mudaria a versão da propriedade e geraria 412 em edições sem relação.
- *Versão por propriedade, para todos os setores*: duas pessoas editando setores diferentes da mesma propriedade se bloqueariam.

## D2. ETag e concorrência

**Decisão.** O `ETag` é `format_etag(versão)`, como nas listas de setores do tipo. O par sem linha de versão tem a versão 1 (`"v1"`), e a primeira troca grava a versão 2. A troca segue `PropertyTypeSectorService.replace`: sem `If-Match`, 428; versão diferente, 412; trava da linha de versão e nova conferência dentro da transação. A criação da primeira linha de versão também vira 412 se outra transação a criar antes (`IntegrityError`).

**Motivo.** `parse_if_match` usa 0 para o `If-Match` mal formado (`UNKNOWN_VERSION`); começar em 1 evita confundir o par novo com um valor inválido.

**Alternativas descartadas.** *Hash da lista*: o projeto usa versão inteira em todos os recursos, e um hash mudaria o formato do `ETag` só aqui.

## D3. Saída do responsável: o efeito aplicado pela SPEC-013

Decisão do Tech Lead de 2026-12-01, na sessão de planejamento, revista no mesmo dia depois de conferir o plano da SPEC-013 (PR #150).

**Decisão.** A saída do responsável do setor usa o mecanismo da SPEC-013 (pesquisa da SPEC-013, D5 e D6). Lá, o `users-api` chama `checkUserPropertyManagerChange` e `applyUserPropertyManagerChange`, do `org-api`, na transferência e na inativação, e o corpo dessas operações foi feito genérico para receber o efeito do responsável do setor. A SPEC-009 acrescenta esse efeito:

1. **Contrato** (aplicado em 2026-12-04, sobre a SPEC-013 empilhada): `UserPropertyManagerChangeInput` ganha `destinationSectorId`, opcional e aceito só em `transfer`; `UserPropertyManagerChangeResult` ganha `sectorEffects`, opcional, com `{propertyId, sectorId, change: ended, newPrimaryUserId?}`.
2. **Efeito**:
   - na `inactivation`, o usuário sai de todas as listas de responsáveis de setor (`RN-ORG-111`);
   - na `transfer`, ele sai de todas, menos a do par de destino (`destinationPropertyId` e `destinationSectorId`), se já estiver nela (ADR-036, item 4). Sem `destinationSectorId`, sai de todas.
   - As regras do principal são as da tabela "Encerramento automático" do [modelo de dados](data-model.md) (`RN-ORG-44` e `RN-ORG-47`). Cada lista alterada tem a versão incrementada e gera o evento `PropertySectorManagersEnded` (D10).
3. **Sem bloqueio**: o efeito no setor nunca impede a transferência nem a inativação. `checkUserPropertyManagerChange` só o calcula, em `sectorEffects`.
4. **Mesma transação e idempotência**: o efeito no setor é aplicado na transação de `applyUserPropertyManagerChange` e gravado no resultado da chave da operação, como o da propriedade. O `destinationSectorId`, quando informado, entra na identificação da operação: a mesma chave com outro setor de destino é `OPERATION_ID_CONFLICT` ([DEC-058](https://suricatotask.lovable.app/decisoes), q3).
5. **`users-api`**: na transferência, envia `destinationSectorId` nas duas chamadas. A inativação não muda. Por causa do cenário 9 da história 2, ele chama Estrutura Organizacional também na troca de setor dentro da mesma propriedade, e não só na troca de propriedade; a descrição de `transferUser` registra isso ([DEC-058](https://suricatotask.lovable.app/decisoes), q4).

A busca das listas em que o usuário está usa o índice por `user_id` do [modelo de dados](data-model.md).

**Motivo.**

- O SURA fica com um só mecanismo para os efeitos da transferência e da inativação na Estrutura Organizacional, como a SPEC-013 previu.
- O encerramento é registrado no instante da transferência ou da inativação, na mesma transação que encerra a responsabilidade pela propriedade, com o autor da operação.
- A leitura não grava nada e não precisa conferir os responsáveis.

**Consequências.**

- **Dependência**: o FR-004 e o cenário 9 da história 2 esperam o merge da SPEC-013, que cria as duas operações (AGENTS.md, Spec-Driven Development, regra 4). O detalhe, a troca e o resto da spec não dependem dela.
  - *Revisão de 2026-12-04*: esta branch se empilhou na da SPEC-013 (ADR-039, item 3), com o planejamento dela concluído e o código das duas operações já feito. O contrato recebeu os campos acima no mesmo dia, e o FR-004 e o cenário 9 não esperam mais o merge para ser implementados; o PR fica em rascunho até ele.
- **Risco residual**: é o mesmo da SPEC-013: o commit do `users-api` falha depois do `apply`. A chave da operação fica no evento de auditoria, para a correção manual.
- **Risco residual na troca manual** (revisão do QA no #145, item 3, em 2026-12-14): a troca confere quem entra em `lookupUsersByIds` antes da transação. Se a pessoa for transferida nesse intervalo, o `apply` não a acha na lista, e a troca a grava depois: ela fica responsável pelo setor de que saiu até a próxima troca, contra o item 4 do ADR-036. A janela é a de uma chamada ao Serviço de Usuários, e fechá-la exigiria travar a troca até a resposta dele. A propriedade inativa e o setor fora do tipo, ao contrário, são conferidos de novo na transação da troca, com as linhas travadas.
- **Token de serviço**: o `users-api` chama as duas operações com o token de serviço desde a revisão do Tech Lead de 2026-12-09 na SPEC-013 (#150, T088). A exceção da SPEC-013 até a TASK-USER-034 vale só para as chamadas do `org-api` ao `users-api`.

**Alternativas descartadas.**

- *Conferência sob demanda no `org-api`* (primeira versão desta D3): a cada leitura e troca, conferir os responsáveis gravados em `lookupUsersByIds` e retirar quem saiu. Criaria um segundo mecanismo para os mesmos eventos, registraria o encerramento só quando detectado e manteria responsável quem saísse e voltasse ao setor antes de uma leitura.
- *Operação interna própria do setor*: duplicaria a chamada, a idempotência e a exceção do token de serviço da SPEC-013.

## D4. `lookupUsersByIds` com o setor

**Decisão.** O `users-api` implementa `lookupUsersByIds`, já aprovada no contrato (TASK-DOC-084), com dois acréscimos:

- `status` (`UserStatus`) em cada item, sempre;
- o parâmetro opcional `sectorId`, que exige `propertyId` (sem ele, 400). Com `sectorId`, cada item traz `sectorCollaborator`: verdadeiro quando o vínculo oficial vigente do usuário está nesse setor e nessa propriedade e a situação dele é de colaborador (`active`, `registration_pending` ou `blocked`), o mesmo critério de `listPropertyUserLinks`.

O `org-api` usa a operação em dois pontos:

- **na troca**, numa só chamada com `sectorId`, com todos da lista e o principal da referência: exige `sectorCollaborator` verdadeiro e `status` igual a `active` só de quem entra (ADR-036, item 3), e a mesma resposta dá os nomes ([DEC-058](https://suricatotask.lovable.app/decisoes), q2). Quem já era responsável e continua não é conferido, como em `updateProperty`; a saída dele é tratada pela D3;
- **nos nomes** dos responsáveis, em `getPropertySector` e `getPropertySectorManagers`, sem `sectorId`.

**Motivo.** O ADR-036 diz "usuário `active` com vínculo oficial no setor e na propriedade" para quem entra. O campo calculado segue o padrão de `managerCandidate` na mesma operação e não expõe o vínculo completo do usuário. A operação já é a fonte do nome do responsável da propriedade (TASK-DOC-084). `sectorCollaborator` usa o critério de colaborador, e não só `active`, para servir também a outros consumidores com o mesmo significado de `listPropertyUserLinks`; a exigência de `active` fica com quem consome.

**Alternativas descartadas.**

- *Conferir pela lista de `listPropertyUserLinks?sectorId`*: paginada até 100 por página, exigiria percorrer o setor inteiro para achar até 5 pessoas, e não traz a situação.
- *Devolver o vínculo oficial completo em `UserLookupItem`*: expõe cargo e setor de qualquer usuário a partir do identificador, numa rota que ainda não exige credencial.
- *Aceitar `blocked` e `registration_pending` como responsáveis novos*: contraria o item 3 do ADR-036.

## D5. Lista dos colaboradores do setor e busca

**Decisão.**

- `listPropertyUserLinks` ganha `sectorId` e `search` opcionais. `search` procura só no nome, sem diferenciar maiúsculas e acentos, com a normalização já usada em `listPropertyManagerCandidates` (`normalize_search_text`). Com `sectorId` e sem `search`, o total da paginação é igual ao `linkedUsersCount` de `countSectorUserLinks` para o par.
- `listPropertyLinkedUsers` repassa os dois parâmetros e ganha `LinkedUser.jobTitle` (`{id, name}`) opcional, resolvido pelo `org-api` a partir do `jobTitleId`, na sua própria tabela de cargos. Sem o cargo, o campo é omitido.
- O `users-api` ganha o índice `ix_user_official_links_property_sector` em `(property_id, sector_id)`.

O detalhe pede a primeira página com `pageSize=5`; "Ver todos" pagina de 10 em 10 (FR-012); a edição pede de 10 em 10 com `search`.

**Motivo.** A busca da edição (FR-012) precisa ser no servidor, porque o setor pode ter muitos colaboradores. Procurar no e-mail revelaria o e-mail a quem não tem `users.personalData.read`. O cargo é dado do `org-api`, e o `UserLink` já traz o `jobTitleId`. O mesmo parâmetro serve à busca da tela de colaboradores vinculados da SPEC-018.

**Alternativas descartadas.**

- *Filtrar no aplicativo*: obrigaria a carregar todas as páginas.
- *Busca por nome e e-mail, como `listUsers`*: veja o motivo acima.

## D6. Situação dos setores no detalhe da propriedade

**Decisão.** Em `getProperty`, cada item de `Property.sectors` passa a `PropertySectorRef`: `{id, name}` mais `linkStatus` opcional (`withCollaborators` ou `withoutCollaborators`), com o mesmo critério de `link.status` de `getPropertySector`: colaborador ou convite pendente no par. Vem de uma chamada a `countSectorUserLinks` com os setores do tipo e a propriedade. Sem resposta do `users-api`, o campo é omitido. `listProperties` não traz o campo.

O aplicativo esconde os setores com `linkStatus` igual a `withoutCollaborators` e mostra todos quando o campo falta (DOC-068, q5).

**Motivo.** É a pendência registrada em `getPropertySector` e o acréscimo opcional que a premissa da spec prevê. Uma chamada por detalhe, com até 100 setores por chamada.

**Alternativas descartadas.** *Filtrar no servidor*: tiraria da resposta setores que outras telas usam, e a falha do `users-api` esconderia todos.

## D7. Efeitos em outras operações

**Decisão.**

- **`inactivateProperty`**: apaga os responsáveis de todos os setores da propriedade na mesma transação, incrementa as versões e grava `PropertySectorManagersEnded` com o motivo `propertyInactivated` (`RN-ORG-21`). A reativação não devolve os responsáveis.
- **`replacePropertyTypeSectors`**: ao retirar um setor do tipo, apaga os responsáveis desse setor em todas as propriedades do tipo, na mesma transação, com o motivo `sectorRemovedFromType`. Se o setor voltar ao tipo, começa sem responsável.
- A inativação do setor não precisa de efeito: o setor vinculado a um tipo não pode ser inativado, e a retirada do tipo já encerra.
- **Referência da propriedade** (`reference.manager`): o caso de uso lê o principal da propriedade pelo repositório de propriedades, que já traz os responsáveis da SPEC-013 (`property_managers`). A porta própria prevista antes do empilhamento (T018) foi retirada pela [DEC-058](https://suricatotask.lovable.app/decisoes), q1.

**Motivo.** O contrato já diz que a inativação encerra as responsabilidades dos setores na propriedade (`RN-ORG-21`), e o setor fora do tipo deixa de existir na propriedade (ADR-017).

**Alternativas descartadas.** *Deixar as linhas e filtrar na leitura*: o setor que voltasse ao tipo traria responsáveis antigos.

## D8. Autorização e rotas internas

**Decisão.**

- **Leitura** (`getPropertySector`, `getPropertySectorManagers` e `listPropertyLinkedUsers`): `structures.properties.read` com o alcance de `resolve_property_reach` (SPEC-020). Quem tem a permissão só com escopo e pede propriedade inexistente recebe 403 (DEC-016, q1).
- **Troca**: `structures.propertySectorManagers.update`, com o mesmo cálculo de alcance, generalizado para receber a permissão. O `require` atual, que só aceita a permissão sem escopo, não serve.
- **Ordem das respostas na troca**: 401, 403, 404, 428, 400 do corpo, 409 `PROPERTY_ALREADY_INACTIVE`, 412, 400 do responsável conferido e 503.
- **Rotas internas**: `lookupUsersByIds` entra em `INTERNAL_OPERATION_CONSUMERS` do `users-api`, com `estrutura-organizacional`, e o `org-api` a chama sem credencial de usuário, como já chama `listPropertyManagerCandidates`. `listPropertyUserLinks` continua com o token de quem faz a requisição e o escopo de `users.links.read`. Nenhuma dessas chamadas leva ainda o token de serviço do ADR-031; a exceção está justificada no "Acompanhamento de complexidade" do [plano](plan.md), até a TASK-USER-034.

**Motivo.** Tudo já está decidido no ADR-007, no ADR-031, no ADR-036 e na DEC-016. A ordem põe a falha de validação do corpo antes da consulta ao `users-api`, para não chamá-lo à toa.

## D9. Aplicativo

**Decisão.**

- **Serviço**: `property-sectors-service.api.js` com `getPropertySector` (`withEtag`), `getPropertySectorManagers`, `replacePropertySectorManagers({managers}, etag)` e `listPropertySectorCollaborators({page, pageSize, search})`. A fachada passa a usar `selectServiceImplementation`, e `isPropertySectorDetailAvailable` sai. O mock é alinhado ao contrato (lista `{userId, primary}`, `ETag`, `link.status`, `reference`) e perde "Inativar" e "Exportar dados"; o histórico do mock fica como está, para a SPEC-012 (DEC-020).
- **PROP 09.03**: tira "Inativar" e "Exportar dados" (FR-009); mostra 5 colaboradores com nome e cargo e "Ver todos"; "Editar responsável" só com `can(PROPERTY_SECTOR_MANAGERS_UPDATE, {propertyId})`; estados de 403, 503 e offline em `PropertySectorStates`. "Ver histórico" fica escondido no modo API até a SPEC-012 (DEC-020 e FR-006 do `spec.md`).
- **"Ver todos"**: rota nova `collaborators.jsx`, com o padrão "Mostrar mais" de `property-list-pages.js` e 10 por página.
- **PROP 09.14**: rascunho `{userId, primary}`; "Tornar principal"; busca pela lista do setor; limite de 5 e principal obrigatório validados na tela; `If-Match` com o `ETag` lido; 412 e 428 com o padrão de `app/links/sectors/[id].jsx` (relê e mostra o conflito); 400 com `details.field`, 409 `PROPERTY_ALREADY_INACTIVE`, 403 e 503 com os diálogos de `property-dialogs.js`; guarda de saída com descarte.
- **Detalhe da propriedade**: o toque no setor abre o PROP 09.03 também no modo API; os setores `withoutCollaborators` ficam ocultos (D6); "+n setores" continua abrindo na própria tela.
- **Offline**: a falha de rede (`status` 0) mostra o estado offline e desabilita salvar.

**Motivo.** Reaproveita os padrões que já existem no aplicativo para lista com `If-Match`, diálogos de erro, paginação e permissão por recurso.

## D10. Auditoria

**Decisão.** Duas ações novas em `AuditAction`, categoria "alterações de cadastro" (ADR-008), no `StructuredLogAuditTrail` atual:

- `PropertySectorManagersReplaced`: quem alterou, propriedade, setor, identificadores incluídos e retirados, principal anterior e novo, versão nova e correlação;
- `PropertySectorManagersEnded`: mesmos campos e o motivo `userTransferred` ou `userInactivated` (D3), com o `requestedBy` como autor e o `operationId` da SPEC-013, ou `propertyInactivated` ou `sectorRemovedFromType` (D7), com quem fez a operação de origem.

Nunca grava nome, e-mail, telefone ou CPF. A troca que não muda nada (mesma lista e mesmo principal) não gera evento nem nova versão.

**Motivo.** O contrato pede o evento com esses campos e a autoria e a vigência da `RN-ORG-54`. O item `managersChanged` do histórico funcional (ADR-029) fica com a SPEC-012 (DEC-020); o evento de auditoria já traz o que ela precisa para gravá-lo e, se ela decidir, para preencher o histórico das trocas anteriores a ela.
