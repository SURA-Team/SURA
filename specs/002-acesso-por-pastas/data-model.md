# Modelo de dados: Acesso por pastas em Arquivos

Tudo fica no banco do `files-api` (ADR-001 e ADR-054, item 7). A migração `20261210_spec002a_pastas_e_acesso` encadeia na `20261209_spec001b` da SPEC-001 e só acrescenta tabelas e colunas: os arquivos existentes ficam com `folder_id` nulo, e nada é movido. Os identificadores seguem o padrão atual do serviço, `String(64)`, e as datas são `DateTime(timezone=True)`.

Perfis, vínculo oficial, responsabilidades e nomes não são guardados: vêm por API a cada pedido ([pesquisa, R1](research.md#r1-contexto-de-acesso-t8)).

## Entidades

### `folders` — Pasta

| Coluna | Tipo | Regra |
| --- | --- | --- |
| `id` | `String(64)`, chave | Gerado pelo serviço |
| `name` | `String(255)`, obrigatório | 1 a 255 caracteres, sem espaços nas pontas |
| `parent_id` | `String(64)`, FK `folders.id`, nulo na raiz | Fixado na criação |
| `owner_property_id` | `String(64)`, obrigatório | Unidade dona (ADR-054, item 2), fixada na criação |
| `owner_sector_id` | `String(64)`, nulo no hotel | Preenchido na pasta da sede |
| `created_by_id` | `String(64)`, obrigatório | |
| `created_at`, `updated_at` | data | |
| `deleted_at`, `deleted_by_id` | nulos até a exclusão | Exclusão lógica ([R8](research.md#r8-exclusão-da-pasta-vazia)) |

Índices:

- único parcial `(parent_id, lower(name))` com `parent_id` preenchido e `deleted_at` nulo;
- único parcial `(owner_property_id, coalesce(owner_sector_id, ''), lower(name))` com `parent_id` nulo e `deleted_at` nulo;
- `(owner_property_id, owner_sector_id)` para a visibilidade dos responsáveis.

A subpasta é da unidade dona da pasta-mãe (ADR-054, item 2; `DEC-080` q1): `owner_property_id` e `owner_sector_id` são copiados da pasta-mãe na criação.

### `access_grants` — Concessão

Guarda as concessões da pasta e do arquivo com acesso próprio ([R9](research.md#r9-concessões-numa-tabela-só)).

| Coluna | Tipo | Regra |
| --- | --- | --- |
| `id` | `String(64)`, chave | |
| `folder_id` | `String(64)`, FK `folders.id` | Exatamente um entre `folder_id` e `file_id` |
| `file_id` | `String(64)`, FK `files.id` | Só para arquivo com `access_mode = own` |
| `grant_type` | `String(16)` | `role`, `property`, `propertySector` ou `user` |
| `role_code` | `String(64)` | Obrigatório em `role`; nunca `admin` |
| `property_id` | `String(64)` | Obrigatório em `property` e `propertySector` |
| `sector_id` | `String(64)` | Obrigatório em `propertySector` |
| `user_id` | `String(64)` | Obrigatório em `user` |
| `reason` | `String(500)` | Obrigatório em `user` |
| `expires_at` | data | Obrigatório em `user`, no futuro na criação |
| `granted_by_id`, `granted_at` | obrigatórios | |
| `revoked_at`, `revoked_by_id` | nulos até a retirada | Retirada lógica |
| `expiry_recorded_at` | nulo | Marcado pela rotina quando o vencimento vai para a auditoria ([R5](research.md#r5-validade-e-registro-do-fim-t11)) |

Restrições `CHECK` conferem os campos obrigatórios de cada tipo e o destino único. Índice único parcial por destino, tipo e valor, com `revoked_at` nulo (409 `ACCESS_GRANT_ALREADY_EXISTS`). Índices por `role_code`, `(property_id, sector_id)` e `user_id`, para a consulta de visibilidade.

**Vigência:** `revoked_at` nulo e, no tipo `user`, `expires_at` maior que a hora da consulta. Não há rotina que mude a concessão (T11).

### `emergency_accesses` — Acesso de emergência

| Coluna | Tipo | Regra |
| --- | --- | --- |
| `id` | `String(64)`, chave | |
| `folder_id` | `String(64)`, FK `folders.id` | |
| `opened_by_id` | `String(64)` | Pessoa com o perfil `admin` |
| `reason` | `String(500)`, obrigatório | |
| `opened_at` | data | |
| `expires_at` | data | `opened_at` + 1 hora, sem prorrogação (FR-015) |
| `end_recorded_at` | nulo | Marcado pela rotina quando o fim vai para a auditoria |

Vigência: `expires_at` maior que a hora da consulta. Antes de abrir, o serviço confere na mesma transação que não há outro vigente para a mesma pasta e a mesma pessoa (409 `EMERGENCY_ACCESS_ALREADY_OPEN`).

### `folder_history` — Histórico funcional da pasta (ADR-029)

Só inclusão: o serviço nunca altera nem apaga uma linha.

| Coluna | Tipo | Regra |
| --- | --- | --- |
| `id` | `String(64)`, chave | |
| `folder_id` | `String(64)`, FK `folders.id` | |
| `file_id` | `String(64)`, nulo | Preenchido na troca do modo do arquivo e nas concessões por perfil e por unidade dele |
| `action` | `String(32)` | `folderCreated`, `folderRenamed`, `folderDeleted`, `grantCreated`, `grantRevoked`, `fileAccessModeChanged`. `grantCreated` e `grantRevoked` só para as concessões por perfil e por unidade: a individual vai só para a auditoria "Acesso excepcional a arquivos" (ADR-054, item 10; decisão M4 do plano) |
| `actor_id` | `String(64)` | |
| `occurred_at` | data | |
| `details` | JSONB | Nome anterior e novo, tipo e valor da concessão, modo anterior e novo e, na troca de modo, as concessões por perfil e por unidade copiadas ou retiradas (M4) |

O histórico não é exposto por operação nesta spec: o contrato não tem a rota de leitura. A tela de histórico, se vier, é outra spec.

### `files` — colunas novas

| Coluna | Tipo | Regra |
| --- | --- | --- |
| `folder_id` | `String(64)`, FK `folders.id`, nulo | Só com `purpose = general`; nulo quer dizer fora de pastas |
| `access_mode` | `String(16)`, padrão `folder` | `folder` ou `own`; `own` só com `folder_id` preenchido |

Índice `(folder_id)` para listar o conteúdo da pasta.

## Contexto de acesso (em memória, não persistido)

Montado a cada pedido ([R1](research.md#r1-contexto-de-acesso-t8)):

| Campo | Fonte |
| --- | --- |
| `user_id`, permissões `files.*` | Token e resolução de permissões atual |
| `roles` | `getUserAuthorization` |
| `official_property_id`, `official_sector_id` | `getUserOfficialLink` |
| `managed_properties`, `managed_property_sectors` | `getUserManagedUnits` |
| `has_read_all` | `files.folders.readAll` |
| `is_admin` | perfil `admin` em `roles` |

## Avaliação do acesso à pasta

A pessoa acessa a pasta quando vale um destes, nesta ordem (ADR-054):

1. tem `files.folders.readAll`;
2. é responsável da unidade dona: da propriedade, na pasta de hotel; do setor na propriedade, na pasta da sede;
3. tem concessão vigente na pasta por perfil, propriedade, setor na propriedade ou pessoa;
4. é `admin` com acesso de emergência vigente na pasta ou numa pasta acima dela, por `folders.parent_id` (ADR-054, item 5, revisão de 2026-12-13).

Para o arquivo da pasta: com `access_mode = folder`, vale o acesso da pasta; com `own`, as concessões do arquivo substituem as da pasta, e os caminhos 1, 2 e 4 continuam valendo. O arquivo `general` sem pasta segue só `files.files.read`.

Quando nenhum vale, a negação traz a razão (`folderAccess`, `unitManager`, `adminOnly` ou `ownerUnit`), conforme o ADR-019.

## Transições

- **Concessão:** vigente → retirada (`revoked_at`) ou, no tipo `user`, vencida (`expires_at` passado). Não volta: uma nova concessão é outra linha.
- **Emergência:** vigente → encerrada por tempo. Não há encerramento antecipado nem prorrogação.
- **Arquivo:** `folder` ⇄ `own`. Ao voltar para `folder`, as concessões do arquivo são retiradas. Ao ir para `own`, o arquivo começa com uma cópia das concessões vigentes da pasta (ADR-054, item 3; `DEC-080` q3), com o detalhe da decisão M2 do plano.
- **Pasta:** ativa → excluída (`deleted_at`), só vazia.
