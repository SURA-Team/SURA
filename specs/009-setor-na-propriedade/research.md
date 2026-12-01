# Pesquisa: Setor dentro da propriedade

Decisões técnicas do [plano](plan.md). Cada uma traz a decisão, o motivo e as alternativas descartadas. O estado do código foi conferido na branch da spec, depois do merge da `dev` de 2026-12-01.

## Estado atual

- **`org-api`**: nenhuma das operações do setor na propriedade existe. `listPropertyLinkedUsers` existe, mas recusa `sectorId` com 400 (`PropertyLinkedUsersQuery`, `extra="forbid"`). As permissões `structures.propertySectorManagers.update` e `structures.history.read` estão no catálogo (`domain/permissions.py`), mas nenhum serviço as verifica. Não há tabela de responsáveis de setor, de histórico nem de auditoria: a auditoria é log JSON (`StructuredLogAuditTrail`). `Property.sectors` traz só `{id, name}` dos setores do tipo.
- **`users-api`**: `countSectorUserLinks` já devolve `linkedUsersCount` e `pendingInvitationsCount` por par setor e propriedade. `listPropertyUserLinks` não filtra por setor nem busca. `lookupUsersByIds` está no contrato, mas não no código. A transferência e a inativação não avisam o `org-api`.
- **Aplicativo**: PROP 05, 05.1 e 05.2 existem, mas `property-sectors-service.js` usa o mock nos dois modos, e o modo API esconde a navegação até elas. O PROP 05 ainda oferece "Inativar" e "Exportar dados", que não existem (DOC-068, q11 e q15).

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

## D3. Saída do responsável: conferência sob demanda

Decisão do Tech Lead de 2026-12-01, na sessão de planejamento.

**Decisão.** O `users-api` não avisa o `org-api` da transferência nem da inativação. O `org-api` confere os responsáveis gravados sempre que usa a lista:

1. Em `getPropertySector`, `getPropertySectorManagers` e `replacePropertySectorManagers`, chama `lookupUsersByIds` com os identificadores gravados, o `propertyId` e o `sectorId` (D4).
2. Quem volta com `sectorCollaborator: false`, ou não volta, deixou de ser colaborador do setor ali: foi transferido para fora do setor ou da propriedade, ou inativado (ADR-036, item 4, e `RN-ORG-111`).
3. O `org-api` retira essas pessoas numa transação própria, com a versão conferida, aplica as regras do principal (`RN-ORG-44` e `RN-ORG-47`, no [modelo de dados](data-model.md)), incrementa a versão e grava o evento `PropertySectorManagersEnded` (D10). A resposta já sai com a lista conferida e o `ETag` novo.
4. Se outra transação mudou a lista no meio, a conferência é refeita uma vez, com a lista relida; na segunda falha, a resposta sai com a lista relida, sem retirar ninguém.
5. Sem resposta do `users-api`, a leitura devolve a lista gravada, sem nomes, como o contrato já prevê, e não retira ninguém. A escrita responde 503 e não grava nada.

**Motivo.**

- Não cria rota interna no `org-api`, nem chamada do `users-api` para o `org-api`, que hoje só lê dele. Evita a dependência circular entre os dois serviços.
- Não depende do token de serviço de saída do `users-api` (TASK-USER-034), que ainda não existe.
- O HLD descarta mensageria na arquitetura inicial, e os ADR-016, ADR-025 e ADR-030 preferem chamada síncrona.
- A leitura já precisa do `users-api` para os nomes, então a conferência não acrescenta chamada.

**Consequências aceitas.**

- O encerramento é registrado quando é detectado, e não no instante da transferência ou da inativação. O evento traz o instante da detecção e o motivo `notSectorCollaborator`.
- Se a pessoa sai do setor e volta para ele antes de alguém abrir o detalhe, ela continua responsável. É o mesmo resultado de alguém trocar a lista de novo para incluí-la; o caso é raro e não fere a q8 da DOC-068, porque, no momento da leitura, ela é colaboradora do setor.
- O `GET` pode gravar. A gravação é idempotente e só remove quem já não podia estar na lista.

**Alternativas descartadas.**

- *Aviso síncrono do `users-api`*, com rota interna nova no `org-api` chamada antes do commit da transferência e da inativação: registra no instante certo, mas cria a dependência circular, exige o token de serviço de saída e faz a transferência falhar quando o `org-api` está fora.
- *Fila ou outbox*: exige novo ADR (HLD, seção 5.4) e infraestrutura que o time teria de operar.
- *Filtrar só na leitura, sem gravar*: a pessoa que voltasse ao setor reapareceria como responsável a qualquer momento, e a lista gravada nunca refletiria o encerramento.

## D4. `lookupUsersByIds` com o setor

**Decisão.** O `users-api` implementa `lookupUsersByIds`, já aprovada no contrato (TASK-DOC-084), com dois acréscimos:

- `status` (`UserStatus`) em cada item, sempre;
- o parâmetro opcional `sectorId`, que exige `propertyId` (sem ele, 400). Com `sectorId`, cada item traz `sectorCollaborator`: verdadeiro quando o vínculo oficial vigente do usuário está nesse setor e nessa propriedade e a situação dele é de colaborador (`active`, `registration_pending` ou `blocked`), o mesmo critério de `listPropertyUserLinks`.

O `org-api` usa os dois campos assim:

- **para manter** um responsável, basta `sectorCollaborator` (D3). Um bloqueio temporário não encerra a responsabilidade; a inativação, sim;
- **para incluir** um responsável novo, exige `sectorCollaborator` e `status` igual a `active` (ADR-036, item 3).

Na troca, uma única chamada confere os gravados e os enviados, até 10 identificadores. O nome dos responsáveis também vem dela.

**Motivo.** O ADR-036 diz "usuário `active` com vínculo oficial no setor e na propriedade" para quem entra, e a `RN-ORG-111` encerra pela inativação, não pelo bloqueio. O campo calculado segue o padrão de `managerCandidate` na mesma operação e não expõe o vínculo completo do usuário. A operação já é a fonte do nome do responsável da propriedade (TASK-DOC-084).

**Alternativas descartadas.**

- *Conferir pela lista de `listPropertyUserLinks?sectorId`*: paginada até 100 por página, exigiria percorrer o setor inteiro para achar 5 pessoas, e não traz a situação.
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

**Motivo.** O contrato já diz que a inativação encerra as responsabilidades dos setores na propriedade (`RN-ORG-21`), e o setor fora do tipo deixa de existir na propriedade (ADR-017).

**Alternativas descartadas.** *Deixar as linhas e filtrar na leitura*: o setor que voltasse ao tipo traria responsáveis antigos.

## D8. Autorização e rotas internas

**Decisão.**

- **Leitura** (`getPropertySector`, `getPropertySectorManagers` e `listPropertyLinkedUsers`): `structures.properties.read` com o alcance de `resolve_property_reach` (SPEC-020). Quem tem a permissão só com escopo e pede propriedade inexistente recebe 403 (DEC-016, q1).
- **Troca**: `structures.propertySectorManagers.update`, com o mesmo cálculo de alcance, generalizado para receber a permissão. O `require` atual, que só aceita a permissão sem escopo, não serve.
- **Ordem das respostas na troca**: 401, 403, 404, 428, 400 do corpo, 409 `PROPERTY_ALREADY_INACTIVE`, 412, 400 do responsável conferido e 503.
- **Rotas internas**: `lookupUsersByIds` entra em `INTERNAL_OPERATION_CONSUMERS` do `users-api`, com `estrutura-organizacional`, e o `org-api` a chama sem credencial de usuário, como já chama `listPropertyManagerCandidates`. `listPropertyUserLinks` continua com o token de quem faz a requisição e o escopo de `users.links.read`.

**Motivo.** Tudo já está decidido no ADR-007, no ADR-031, no ADR-036 e na DEC-016. A ordem põe a falha de validação do corpo antes da consulta ao `users-api`, para não chamá-lo à toa.

## D9. Aplicativo

**Decisão.**

- **Serviço**: `property-sectors-service.api.js` com `getPropertySector` (`withEtag`), `getPropertySectorManagers`, `replacePropertySectorManagers({managers}, etag)` e `listPropertySectorCollaborators({page, pageSize, search})`. A fachada passa a usar `selectServiceImplementation`, e `isPropertySectorDetailAvailable` sai. O mock é alinhado ao contrato (lista `{userId, primary}`, `ETag`, `link.status`, `reference`) e perde "Inativar", "Exportar dados" e o histórico, que fica como está até a decisão da Pendência 1.
- **PROP 05**: tira "Inativar" e "Exportar dados" (FR-009); mostra 5 colaboradores com nome e cargo e "Ver todos"; "Editar responsável" só com `can(PROPERTY_SECTOR_MANAGERS_UPDATE, {propertyId})`; estados de 403, 503 e offline em `PropertySectorStates`. "Ver histórico" fica escondido no modo API até a decisão da Pendência 1.
- **"Ver todos"**: rota nova `collaborators.jsx`, com o padrão "Mostrar mais" de `property-list-pages.js` e 10 por página.
- **PROP 05.1**: rascunho `{userId, primary}`; "Tornar principal"; busca pela lista do setor; limite de 5 e principal obrigatório validados na tela; `If-Match` com o `ETag` lido; 412 e 428 com o padrão de `app/links/sectors/[id].jsx` (relê e mostra o conflito); 400 com `details.field`, 409 `PROPERTY_ALREADY_INACTIVE`, 403 e 503 com os diálogos de `property-dialogs.js`; guarda de saída com descarte.
- **Detalhe da propriedade**: o toque no setor abre o PROP 05 também no modo API; os setores `withoutCollaborators` ficam ocultos (D6); "+n setores" continua abrindo na própria tela.
- **Offline**: a falha de rede (`status` 0) mostra o estado offline e desabilita salvar.

**Motivo.** Reaproveita os padrões que já existem no aplicativo para lista com `If-Match`, diálogos de erro, paginação e permissão por recurso.

## D10. Auditoria

**Decisão.** Duas ações novas em `AuditAction`, categoria "alterações de cadastro" (ADR-008), no `StructuredLogAuditTrail` atual:

- `PropertySectorManagersReplaced`: quem alterou, propriedade, setor, identificadores incluídos e retirados, principal anterior e novo, versão nova e correlação;
- `PropertySectorManagersEnded`: mesmos campos, com `actor` do sistema quando a retirada vem da conferência (D3) e o motivo `notSectorCollaborator`, `propertyInactivated` ou `sectorRemovedFromType`.

Nunca grava nome, e-mail, telefone ou CPF. A troca que não muda nada (mesma lista e mesmo principal) não gera evento nem nova versão.

**Motivo.** O contrato pede o evento com esses campos e a autoria e a vigência da `RN-ORG-54`. O item `managersChanged` do histórico funcional (ADR-029) fica com a SPEC-012 se a PO confirmar a Pendência 1; o evento de auditoria já traz o que ela precisa para gravá-lo.
