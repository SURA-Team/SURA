# Pesquisa e decisões técnicas: Opções de filtro e situação "Todas" vindas do servidor

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-10

Cada decisão traz o motivo e as alternativas descartadas. As marcadas "Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10)" são de mão dupla e foram aplicadas com a recomendação, com "Como desfazer". As que vêm do mapa de contrato do G1 (respostas do Tech Lead de 2026-12-09) citam o identificador da brecha (T12, T13, C1, C9 e C11).

## D1. `status=all` em `listProperties` e o `StatusFilter`

**Decisão**: o `org-api` passa a validar `status` de `listProperties` com o enum `StatusFilter` (`all`, `active`, `inactive`), em `services/org-api/src/org_api/domain/status_filter.py`, e não mais com `PropertyStatus`. O repositório (PostgreSQL e memória) recebe o `StatusFilter | None` e traduz: omitido, `status <> 'inactive'` (comportamento atual, `RN-ORG-169`); `active` e `inactive`, igualdade; `all`, sem condição de situação. A contagem (`totalItems`) e a paginação usam a mesma condição, e a ordem por nome não muda (caso de borda de mais de uma página). `implementation`, que o `PropertyStatus` do domínio ainda tem e o contrato já retirou (ADR-037), passa a ser recusado com 400, como qualquer valor fora do enum.

**Coordenação com a SPEC-006 e a SPEC-007 (C1)**: o `StatusFilter` é da SPEC-006 (D1 do research dela), e a SPEC-007 reaproveita o mesmo arquivo. Se a SPEC-006 (ou a SPEC-007) tiver merge antes da implementação desta spec, esta spec só importa o enum. Se esta spec chegar antes, cria `domain/status_filter.py` com **o mesmo nome de classe, os mesmos membros (`ALL`, `ACTIVE`, `INACTIVE`) e os mesmos valores**, só com o enum; as funções de tradução de setor e de cargo ficam com as specs donas. O conflito de merge do arquivo é só textual: quem entrar depois junta as funções.

**Motivo**: a lista abre em "Todas" (ADR-048 e DEC-012), e hoje o `PropertyListQuery` recusa `all` com 400. Traduzir no repositório evita misturar valor de filtro com situação gravada.

**Alternativas descartadas**: aceitar `all` em `PropertyStatus` (o domínio passaria a aceitar `all` como situação gravada); o aplicativo omitir `status` em "Todas" (mostraria só as ativas, contra o ADR-048).

## D2. Parâmetro `status` repetido

**Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10)**: `listProperties` recusa com HTTP 400 `VALIDATION_ERROR` (`details.field` = nome do parâmetro) qualquer parâmetro de consulta repetido. Hoje a rota monta o modelo com `dict(request.query_params)`, que fica só com o último valor e aceitaria `status=active&status=inactive` em silêncio. A conferência fica num auxiliar em `api/schemas/listing.py`, usado só por `listProperties` nesta spec.

**Motivo**: o cenário 5 da história 1 e o FR-002 exigem a recusa de mais de um valor (ADR-011 e ADR-048).

**Como desfazer**: retirar a chamada do auxiliar na rota; nada é gravado.

**Alternativa descartada**: conferir só `status` (os demais parâmetros repetidos continuariam aceitos em silêncio, contra o ADR-011).

## D3. "Todas" no aplicativo, na lista de Propriedades

**Decisão**: em `apps/mobile/src/features/properties/property-list-filters.js`, a "Situação" ganha "Todas" (padrão, envia `status=all`), "Ativas" (`status=active`) e "Inativas" (`status=inactive`), uma por vez (FR-012 e PROP 19.01). "Todas", por ser o padrão, não conta como filtro aplicado no indicador do botão de filtros. O mock de propriedades (`properties-service.mock.js`) aceita os três valores e recusa os demais com o mesmo erro de validação do contrato.

**Motivo**: ADR-048, item 2, e o frame PROP 19.01.

**Conflito com a SPEC-005**: a branch da SPEC-005 reescreve o mesmo arquivo e mantém "Ativas" como padrão, sem "Todas" (texto do comentário do arquivo). O padrão decidido é "Todas" (ADR-048); a SPEC-005 não decide a situação. Quem tiver o merge depois junta o texto e mantém "Todas". Registrado no PR.

## D4. Operação interna `getActiveStructureTree` no `org-api` (T12)

**Decisão**: operação interna nova `GET /structure-tree` (`getActiveStructureTree`) no contrato de Estrutura Organizacional, com token de serviço do ADR-031 e `x-sura-consumidor: [usuarios]`. Devolve a estrutura ativa inteira em quatro listas normalizadas: `properties` (id, nome e tipo), `propertyTypeSectors` (setores ativos de cada tipo, ADR-017), `sectors` (com os ids dos cargos ativos da lista de cada setor) e `jobTitles` (com `parentJobTitleId`, para a hierarquia do ADR-030). Sem paginação: a escala é de dezenas de propriedades e de setores e centenas de cargos. O caso de uso fica em `application/active_structure_tree_queries.py`, com uma consulta por lista nos repositórios que já existem, e a rota em `api/routes/structure_tree.py`.

**Token de serviço (conferência pedida na T12)**: o `users-api` **ainda não** envia token de serviço ao `org-api`: as chamadas atuais (`org_api_structure_directory.py`, `org_api_job_title_hierarchy.py`) repassam o Bearer de quem chama, e a TASK-USER-034 segue pendente. O `users-api` já tem o `ServiceTokenProvider` (`infrastructure/clients/service_token.py`, usado para o Chat), e a Auth API já aceita o destino `estrutura-organizacional` (`auth_api/domain/service_client.py`). Esta spec acrescenta o destino `estrutura-organizacional` ao provedor e o usa só no cliente novo. No `org-api`, `INTERNAL_OPERATION_CONSUMERS` ganha `getActiveStructureTree: {"usuarios"}`. Em `local` e `test` o token não é exigido, como nas demais internas. A SPEC-013 (T084, branch `docs/SPEC-013…`) também cria um cliente do `users-api` para internas do `org-api` com token de serviço: quem entrar depois usa a mesma constante de destino.

**Gateway**: o caminho `/api/v1/structure-tree` não casa com nenhuma `location` do `infra/compose/gateway/nginx.conf` e cai no 404 do fim; um teste de configuração confere isso (ADR-031).

**Motivo**: princípio III (consulta por API, ADR-001), princípio IX e SC-005: uma chamada entre serviços por tela, contra uma por propriedade, tipo e setor hoje.

**Alternativas descartadas**: compor no `users-api` com `listProperties` + `getPropertyTypeSectors` + `getSectorJobTitles` + `getJobTitleAncestors` (N chamadas por tela, que a T12 recusou); árvore aninhada já pronta no `org-api` (repete setores e cargos em cada propriedade e põe no `org-api` um formato que é do `users-api`).

## D5. Três operações de leitura em Usuários e o esquema comum (T13 e C9)

**Decisão**: três operações novas no contrato de Usuários, com o esquema comum `StructureOptions` (`fixed` por campo e a árvore `properties` → `sectors` → `jobTitles`):

| Tela | Operação | Rota | Permissão |
| --- | --- | --- | --- |
| Filtro da lista de usuários | `getUserFilterOptions` | `GET /users/filter-options` | `users.users.read` |
| Convite | `getInvitationOptions` | `GET /users/invitation-options` | `users.invitations.create` |
| Transferência | `getUserTransferOptions` | `GET /users/{id}/transfer-options` | `users.users.transfer` |

A transferência usa `TransferOptions`, que acrescenta `currentLink` (o `OfficialLinkDetail` do usuário, ou `null`). A SPEC-015 (filtro e convite) e a SPEC-018 (destino do lote) consomem; a 019 é a dona (C9). As rotas estáticas são registradas antes de `GET /users/{id}` em `api/routes.py`. No gateway, `/users/filter-options` e `/users/invitation-options` já casam com a regra de cliente (`users/[^/]+`); `/users/{id}/transfer-options` precisa entrar na lista de ações da mesma regra.

**`fixed` no filtro**: o filtro devolve `fixed` como as outras duas, para o esquema ser um só; o painel de filtros não trava campos (nenhum frame pede, e a spec diz "sem outra alteração visual").

**Motivo**: T13 (Tech Lead, 2026-12-09) e a resposta já usada pelo aplicativo (`scope` + `properties` → `sectors` → `jobTitles` em `users-service.mock.js`), que reduz a mudança nas telas.

## D6. Onde e como o escopo e as travas cortam a árvore

**Decisão**: o `users-api` corta, numa função de domínio pura (`domain/structure_options.py`), a partir da estrutura ativa (D4), do alcance (`Reach`, `domain/scope.py`, SPEC-020) e do vínculo oficial de quem consulta (repositório próprio):

| Alcance da permissão | Propriedades | Setores | Cargos | `fixed` |
| --- | --- | --- | --- | --- |
| Sem escopo (inclusive o `admin`) | Todas as ativas | Ativos do tipo de cada uma | Filtro e convite: todos os ativos do setor. Transferência: todos os ativos do setor (FR-007) | ambos `null` |
| `property` | Só a do vínculo | Ativos do tipo dela | Filtro: todos. Convite e transferência: só os inferiores ao cargo de quem consulta | `propertyId` |
| `sector` (sem `property`) | Só a do vínculo | Só o do vínculo, se ativo no tipo | Como `property` | `propertyId` e `sectorId` |

- Os escopos de perfis diferentes se somam: com `property` e `sector`, vale `property`; a concessão sem escopo prevalece (ADR-007).
- "Inferior" é ser descendente do cargo de quem consulta na árvore de `parentJobTitleId`, calculada uma vez por chamada, sem `getJobTitleAncestors` por cargo; é o mesmo critério de `_require_lower_job_title` do convite e de `above` da transferência.
- Só com escopo e sem vínculo oficial: 403 (SPEC-020, FR-011), como já faz `resolve_reach`.

**Motivo**: o `users-api` conhece o vínculo e as permissões e já aplica as mesmas travas ao gravar (`invitation_service.py`, `user_transfer_service.py`); cortar no `org-api` duplicaria a regra (T12).

## D7. Ramo sem opções no alcance

**Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10)**: o servidor **não poda** a árvore: uma propriedade sem setor no alcance, ou um setor sem cargo inferior, continua com a lista vazia. O aplicativo mostra o campo do nível vazio desabilitado, com "Nenhuma opção disponível" (DEC-070 q2), e o envio fica bloqueado pela validação de campo obrigatório.

**Motivo**: com a poda, a falta de cargo apareceria como falta de propriedade, e o aviso sairia no campo errado.

**Como desfazer**: podar os ramos vazios na função de corte (D6); o esquema não muda.

## D8. Recusas de `getUserTransferOptions` antes das opções

**Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10)**: a operação repete, na mesma ordem, as recusas de `transferUser` que não dependem do destino: permissão (403); usuário inexistente (404 sem escopo; 403 com escopo, como `getUser`, DEC-016 q1); inativo (409 `USER_ALREADY_INACTIVE`) e convite pendente (409 `USER_INVALID_STATE`); trava do `admin` e trava do cargo inferior do transferido (403); origem fora do alcance (403). O aplicativo trata o 403 com o USR 19.18.

**Motivo**: a tela não oferece destinos para uma transferência que a gravação recusaria, e o QA tem uma regra só para os dois caminhos.

**Como desfazer**: devolver as opções sem essas conferências; `transferUser` continua recusando ao gravar.

**Divergência registrada**: `transferUser` hoje responde 404 ao id inexistente mesmo para quem tem só escopo; a DEC-016 q1 manda 403. Esta spec segue a DEC-016 na operação nova e não altera `transferUser` (é da SPEC-013); fica anotado no PR.

## D9. Indisponibilidade de Estrutura Organizacional e cache

**Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10)**: o cliente novo (`infrastructure/clients/org_api_active_structure.py`) usa os mesmos ajustes do `org-api` já configurados no `users-api` (`ORG_API_TIMEOUT_SECONDS` 2 s, 1 retentativa de leitura, circuit breaker de 5 falhas e 30 s). Timeout, erro de rede, 5xx, circuito aberto ou recusa do token de serviço (401 ou 403 do `org-api`) viram `StructureUnavailableError` → HTTP 503 `SERVICE_UNAVAILABLE`, sem opções parciais, com log JSON de erro e o identificador de correlação, sem o token. **Sem cache** nesta entrega.

**Motivo**: princípio IX; o SC-005 (2 s em 95%) segue como valor proposto até medir (T13). Uma chamada entre serviços com quatro consultas simples cabe no alvo; se a medição do [guia de validação](quickstart.md) falhar, o cache curto em memória no `users-api` é a primeira alternativa.

**Como desfazer**: trocar os parâmetros pelas variáveis de ambiente já existentes; acrescentar o cache sem mudar o contrato.

## D10. Aplicativo: uma chamada por tela e o mesmo formato no mock

**Decisão**: em `services/users/users-service.api.js`, `getUserFilterOptions`, `getInvitationOptions` e `getTransferOptions(userId)` passam a chamar só a operação correspondente; `listAll` deixa de ser usado nessas três (FR-011). Um adaptador único (`services/users/structure-options.js`) converte a resposta do contrato no formato que as telas já usam (`scope` a partir de `fixed`, só com os campos não nulos; `current` a partir de `currentLink`), e o filtro deriva as listas planas de propriedades, setores e cargos da árvore, sem repetição, em ordem alfabética. O mock (`users-service.mock.js`) passa a produzir a resposta **no formato do contrato** e a passar pelo mesmo adaptador, com o corte por escopo e pela hierarquia (ADR-021, FR-013).

**Transferência**: o destino começa vazio e a origem aparece só para leitura ("Hoje: <cargo> · <setor> · <propriedade>", USR 19.08); vale o frame, e não a proposta da seção 12.2 da Especificação de UX/UI de Usuários (cenário 4 da história 4).

**Estados**: carregamento, erro (503), sem permissão (403) e sem conexão (falha de rede) seguem os frames USR 19.01 a 19.19 (FR-014). O 503 do convite e da transferência bloqueia propriedade, setor e cargo ("Indisponível"), desabilita o envio e mostra "Opções indisponíveis" com "Tentar novamente", mantendo os demais campos (DEC-070 q3). Sem conexão, a tela não usa opções guardadas no aparelho.

## D11. Ordem e dependências da implementação

- **Servidor** (`org-api` e `users-api`): independente; base `dev` (mapa G1, seção 1). A regra de escopo já está na `dev` (SPEC-020), que absorveu a TASK-DOC-075 e a TASK-USER-035 citadas no FR-016.
- **Tela de transferência** (`app/users/[id]/transfer.jsx`, `features/users/user-transfer.js`, `services/users/users-service.*`): a SPEC-013 altera os mesmos arquivos (T061, T078 e T084 dela, branch `docs/SPEC-013…`, PR #150). As tarefas do aplicativo da história 4 esperam o merge da SPEC-013 na `dev` e o `git merge` da `dev` nesta branch.
- **Convite e filtro** (`app/users/invite.jsx`, `app/users/index.jsx`, `UserFilterPanel`): a SPEC-015 (PR #196, só `spec.md`) vai refazer essas telas. Esta spec muda só a fonte das opções e os estados nas telas atuais; se a SPEC-015 tiver merge antes, as mesmas tarefas se aplicam às telas dela.
- **Frames a desenhar (DEC-070 q2)**: campo sem opção no alcance e transferência com escopo `sector`. O comportamento é implementado; as conferências com o Figma desses dois estados esperam os frames.

## D12. Teste de mão única

Nenhuma decisão desta spec é de mão única, conferida contra o teste do `AGENTS.md`:

- não altera dado salvo: só leituras e um filtro novo;
- só acrescenta rotas, campos e valores; não remove nem muda o que outro serviço ou o app publicado usa (o app ainda não está nas lojas, e `implementation` já saiu do contrato pelo ADR-037);
- segurança e permissões: aplica as permissões, os escopos e as travas já decididos (ADR-007, ADR-030, SPEC-020 e DOC-073 q1), sem permissão nova; a operação interna segue o ADR-031, como as do Chat;
- sem custo nem fornecedor; desfazer é retirar código e rotas novas, em menos de 1 dia.

Por isso, não há ADR a escrever.
