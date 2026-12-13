# Pesquisa: Acesso por pastas em Arquivos

Decisões técnicas do [plano](plan.md), com o motivo e as alternativas. As regras de acesso vêm do [ADR-054 — Modelo de acesso às pastas de Arquivos](../../docs/02-arquitetura/adrs/ADR-054-modelo-de-acesso-as-pastas-de-arquivos.md) e não são repetidas aqui.

## R1. Contexto de acesso (T8)

**Decisão.** A cada pedido que precisa saber o acesso a uma pasta, o `files-api` monta um contexto de acesso com 3 consultas em paralelo, usando o token de serviço do ADR-031:

| Dado | Fonte | Operação |
| --- | --- | --- |
| Perfis da pessoa | Usuários | `getUserAuthorization`, lendo só `roles` |
| Vínculo oficial (propriedade e setor) | Usuários | `getUserOfficialLink` |
| Unidades de que é responsável | Estrutura Organizacional | `getUserManagedUnits` (nova) |

- O tipo da propriedade (hotel ou sede), que define a unidade dona na criação (FR-002), vem de `lookupPropertiesByIds`.
- Os nomes e as opções da concessão (D1 do plano) vêm de `listRoleDirectory`, em Usuários, e de `listPropertyDirectory`, em Estrutura Organizacional, só nas telas de acesso e em `getFolderGrantOptions`; não entram na avaliação do acesso.
- Timeout de 2 s, uma retentativa e *circuit breaker*, como o `auth_api_permission_resolver.py` atual. Sem cache (T8 e ADR-054, item 8).
- O contexto só é montado quando é preciso: o arquivo fora de pastas e a pessoa com `files.folders.readAll` não pedem nenhuma consulta.

**Motivo.** O ADR-054 pede que o acesso por perfil e por unidade valha "para quem pertence a ele no momento da consulta", e a resposta T8 do Tech Lead fixou a consulta síncrona sem cache.

**Alternativas.**

- *Ler os perfis do token de acesso:* rejeitada. O token tem até 15 minutos de defasagem (ADR-013), o que contraria "no momento da consulta" e o SC-002.
- *Replicar perfis, vínculo e responsabilidades no `files-api` por eventos:* rejeitada pelo ADR-054, item 8, e pelo princípio III.
- *Cache curto (30 s):* rejeitada pela T8. O ganho não compensa o risco de acesso retirado continuar valendo.

## R2. `getUserManagedUnits` em Estrutura Organizacional

**Decisão.** Rota interna nova `GET /managed-units/{userId}`, só com o token de serviço e com `arquivos` como único consumidor. Responde `{userId, properties: [{propertyId}], propertySectors: [{propertyId, sectorId}]}`. A pessoa desconhecida recebe listas vazias, e não 404.

**Motivo.**

- Uma chamada responde às duas perguntas (propriedade e setor na propriedade) e mantém a meta de desempenho.
- Listas vazias evitam que o `files-api` trate 404 como falha da dependência e negue tudo por *fail closed*.
- A rota não tem `location` no gateway e por isso não fica exposta (ADR-031).

**Dependência.** Ela lê as tabelas da SPEC-013 (`property_managers`) e da SPEC-009 (`property_sector_managers`), e a implementação espera o merge das duas. O contrato fica `APROVADO_NAO_IMPLEMENTADO`, e o `files-api` usa o mock do Prism até lá (ADR-021).

**Alternativas.**

- *Usar `getPropertyManagers` e `getPropertySectorManagers` da 013 e da 009:* rejeitada. Elas respondem "quem é responsável de uma unidade", e o `files-api` precisa do inverso, para uma pessoa. Seria uma chamada por pasta.
- *Pôr a resposta no `getUserOfficialLink`:* rejeitada. A responsabilidade é dado de Estrutura, e não de Usuários.

## R3. `includedInAdmin` no catálogo de permissões

**Decisão.** O catálogo do Serviço de Usuários ganha o campo opcional `includedInAdmin`, com padrão verdadeiro. `getUserAuthorization` não dá ao `admin` as permissões marcadas com falso. O `files-api` registra `files.folders.readAll` com `includedInAdmin: false`.

**Motivo.** É o que o ADR-054, itens 4 e 5, pede ("exceto as que o catálogo marca como fora do acesso implícito"). O campo opcional com padrão verdadeiro não muda o catálogo dos outros serviços.

**Efeito no cache.** O ADR-009 guarda em cache a autorização do usuário. Mudar `includedInAdmin` de uma permissão invalida o cache dos usuários com o perfil `admin`, conforme já escrito em `registerPermissionCatalog`.

**Alternativas.**

- *Lista fixa de exceções no código do `users-api`:* rejeitada. Prende em Usuários uma regra de Arquivos.
- *Negar no `files-api` quando o perfil é `admin`:* rejeitada. A pessoa com `admin` e com outro perfil que tenha a permissão seria negada.

## R4. Predicado de visibilidade

**Decisão.** A regra de visibilidade existe em dois lugares, com o mesmo conjunto de casos de teste:

- **no domínio**, um avaliador puro (`AccessEvaluator`), que recebe o contexto de acesso, a pasta, as concessões e o modo do arquivo e responde se pode e, se não pode, a razão (`folderAccess`, `unitManager`, `adminOnly` ou `ownerUnit`). É o que decide em `getFile`, `getFilePreviewUrl`, `getFileReadUrls` e nas operações de pasta;
- **no repositório**, a tradução em SQL para listar e buscar (`searchFiles`, `listFolders`, `getFileUploaderOptions`): uma condição `EXISTS` sobre `access_grants` com os valores do contexto (perfis, propriedade, setor e unidades de que é responsável) como parâmetros. O arquivo com `access_mode = own` usa as concessões dele; o `folder`, as da pasta.

**Motivo.** Listar por avaliação em memória obrigaria a ler todos os arquivos e quebraria a paginação. Uma única fonte de casos de teste (`tests/integration/test_visibility_parity.py`) garante que as duas traduções não divergem.

**Alternativas.**

- *Só em memória:* rejeitada, pela paginação e pelo desempenho.
- *Só em SQL:* rejeitada. A razão da negação, exigida pelo ADR-019, sai mais clara do domínio, e o domínio fica testável sem banco.

## R5. Validade e registro do fim (T11)

**Decisão.**

- O acesso individual e o de emergência valem enquanto `expiresAt` for maior que a hora da consulta. A condição está no avaliador e no SQL. Nenhuma rotina muda o acesso (T11).
- Uma rotina nova, `record_access_expirations`, roda uma passagem no laço da `files-quarantine`, depois da `verify_quarantine`. Ela grava na auditoria o fim da emergência e o vencimento do acesso individual que ainda não foram registrados e marca a linha como registrada (`expiry_recorded_at`).

**Motivo.** O ADR-054 pede o registro do fim na auditoria, e o T11 proíbe rotina de expiração. A rotina só grava auditoria e nunca decide acesso, então respeita os dois. Usar o laço que já existe não acrescenta contêiner (princípio IX).

**Alternativas.**

- *Registrar o fim só na consulta seguinte:* rejeitada. Se ninguém consulta, o fim nunca seria registrado.
- *Contêiner novo:* rejeitada pelo princípio IX.

## R6. Auditoria e histórico (T10 e ADR-054, item 10)

**Decisão.**

| Evento | Destino |
| --- | --- |
| Abertura e fim da emergência, cada arquivo acessado durante ela, concessão e retirada do acesso individual, vencimento do acesso individual | Auditoria, categoria "Acesso excepcional a arquivos" (ADR-008, T10) |
| Criação, renomeação e exclusão de pasta, concessão e retirada por perfil e por unidade, troca do modo do arquivo | Histórico funcional da pasta (ADR-029) e auditoria "Alterações de cadastro" |

- O histórico fica na tabela `folder_history`, só com inclusão, gravada na mesma transação da alteração.
- A auditoria segue o padrão atual do `files-api`: log estruturado (`structured_log_security_event_log.py`), com uma porta nova, `AccessAuditLog`.
- O motivo e o nome da pessoa vão para a auditoria, e não para o log técnico. A concessão individual não gera item no histórico (decisão M4 do plano).
- Os campos de cada evento e o detalhe da troca de modo do arquivo estão na seção "Auditoria e histórico" do [plano](plan.md#auditoria-e-histórico-adr-054-item-10).

**Motivo.** O ADR-029 separa o que o usuário vê do que a auditoria guarda; o ADR-054, item 10, diz o que vai para cada lado.

## R7. Unicidade do nome da pasta

**Decisão.** Índice único parcial no PostgreSQL:

- com pasta-mãe: `(parent_id, lower(name))` onde `deleted_at` é nulo;
- na raiz: `(owner_property_id, coalesce(owner_sector_id, …), lower(name))` onde `parent_id` é nulo e `deleted_at` é nulo.

A violação responde 409 `FOLDER_NAME_ALREADY_EXISTS`. É a regra decidida pela UX/UI na `DEC-081` q2 (a D2 q4 do plano): se ela mudar, só o índice muda.

**Motivo.** A unicidade no banco é a única que resiste a dois pedidos simultâneos.

## R8. Exclusão da pasta vazia

**Decisão.** Exclusão lógica (`deleted_at`), com a conferência de que não há arquivo nem subpasta feita sob `SELECT … FOR UPDATE` da pasta, na mesma transação. Com conteúdo, 409 `FOLDER_NOT_EMPTY` com `details.hasFiles` e `details.hasSubfolders`.

**Motivo.** Evita a corrida entre a exclusão e um envio para a pasta. A exclusão lógica mantém o histórico ligado à pasta.

**Alternativa.** *Exclusão física:* rejeitada. O histórico perderia a referência.

## R9. Concessões numa tabela só

**Decisão.** A tabela `access_grants` guarda as concessões da pasta e do arquivo, com `folder_id` ou `file_id` (exatamente um preenchido), o tipo (`role`, `property`, `propertySector` ou `user`) e os campos do tipo. Índice único parcial por destino e por valor, que responde 409 `ACCESS_GRANT_ALREADY_EXISTS`. A retirada é lógica (`revoked_at`), e a retirada repetida responde 204.

**Motivo.** Uma consulta de visibilidade só, para pasta e para arquivo (R4).

**Regras da concessão.**

- A concessão ao perfil `admin` é recusada com 400 `VALIDATION_ERROR` (ADR-054, item 5).
- A concessão `user` exige `reason` e `expiresAt` no futuro.
- O usuário e a propriedade são conferidos por `lookupUsersByIds` e `lookupPropertiesByIds`; desconhecidos respondem 400.

## R10. Acesso de emergência

**Decisão.** Tabela `emergency_accesses` com `opened_at` e `expires_at = opened_at + 1 hora`. Só uma aberta e vigente por pasta e por pessoa: a segunda responde 409 `EMERGENCY_ACCESS_ALREADY_OPEN`. Não há prorrogação nem encerramento antecipado no contrato (ADR-054, item 5). Quem não tem o perfil `admin` recebe 403 com `adminOnly`.

**Alcance (revisão de 2026-12-13).** Vale para a pasta aberta e todas as subpastas ativas dela, em qualquer nível (ADR-054, item 5). Não há linha por subpasta: a árvore é resolvida a cada consulta, e a subpasta criada durante a emergência também entra. O avaliador recebe as subpastas de cada emergência vigente, e o SQL usa uma CTE recursiva. Só o `admin` com emergência aberta paga essa consulta. O 409 continua por pasta: quem tem emergência na pasta-mãe pode abrir outra na subpasta, com novo motivo e novo registro. Com duas vigentes, vale a que termina por último.

**Aviso aos responsáveis.** Depende da `DEC-060` (spec de notificações). Até lá, a abertura fica só na auditoria, e o plano registra o SC-004 como cumprido em parte.

## R11. Arquivo na pasta e "Arquivos fora de pastas" (`DEC-066` q3)

**Decisão.**

- `createFile` aceita `folderId` opcional só com a finalidade `general`. Com outra finalidade, 400 com `field: folderId`.
- O arquivo enviado numa pasta nasce com `access_mode = folder`. Quem envia precisa de acesso à pasta (403 `FOLDER_ACCESS_DENIED`).
- O arquivo `general` sem pasta aparece em "Arquivos fora de pastas" (`searchFiles` com `withoutFolder=true`) e mantém a regra de `files.files.read` (ADR-054, item 6).
- O arquivo não muda de pasta nesta spec: não há operação de mover.

**Dependência.** A D1 da SPEC-001 (decidida em 2026-12-09) tira o `general` liberado da rotina de órfãos. Sem ela, os arquivos das pastas e os de fora seriam apagados pela `remove_orphan_files`. A revisão do ADR-015 que a registra (PR #202) já teve merge na `dev`; o código da SPEC-001 que a implementa precisa estar nesta branch antes do código que guarda `general` em pasta.

## R12. Caminho `/folders` e gateway

**Decisão.** As operações de pasta ficam em `/api/v1/folders…`, e não em `/api/v1/files/folders…`. O gateway nginx passa a encaminhar `^/api/v1/(files|folders)(/|$)` ao `files-api`.

**Motivo.** Com `/files/folders/{folderId}`, o Redocly acusou caminhos ambíguos (`no-ambiguous-paths`) com `/files/{fileId}/…`. O acesso do arquivo fica sob a pasta (`/folders/{folderId}/files/{fileId}/access`): o arquivo que não está naquela pasta responde 404 `FILE_NOT_FOUND`.

## R13. Resposta 403 e indisponibilidade

**Decisão.**

- A negação por pasta usa `FOLDER_ACCESS_DENIED`, sem `requiredPermission` e com `details.reason`. É a segunda exceção do "Detalhe do 403", registrada no ADR-019 nesta branch.
- Quando a negação depende de uma fonte fora do ar, a abertura direta responde 503 `SERVICE_UNAVAILABLE`, e não 403, para não dizer à pessoa que ela não tem acesso.
- Na listagem, o que depende da fonte fora do ar é escondido, e o resto aparece.

**Motivo.** `requiredPermission` não descreve a falta de acesso à pasta, e o 503 distingue a falha técnica da negação, como no ADR-019.
