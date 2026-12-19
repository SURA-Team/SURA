# Plano de implementação: Acesso por pastas em Arquivos

**Branch da spec**: `feat/SPEC-002-acesso-por-pastas` | **Data**: 2026-12-09, reconferido em 2026-12-10 contra o `spec.md` dos commits `33cd5850` e `fb3471e5` da PO | **Spec**: [spec.md](spec.md)

**Entrada**: especificação da funcionalidade em `specs/002-acesso-por-pastas/spec.md`

**Observação**: este arquivo é do Tech Lead (ADR-039, item 4). As decisões técnicas da funcionalidade ficam aqui. Se o dev tiver dúvida durante a implementação, o plano precisa de ajuste.

**Base**: esta branch está empilhada na `feat/SPEC-001-envio-e-previa-de-arquivo` (ADR-039, item 3) e parte do plano e do contrato da SPEC-001 (commit `bf863f08`). O merge desta spec espera o merge da SPEC-001.

## Resumo

A biblioteca de arquivos da SPEC-001 ganha pastas e subpastas com acesso controlado, conforme o [ADR-054 — Modelo de acesso às pastas de Arquivos](../../docs/02-arquitetura/adrs/ADR-054-modelo-de-acesso-as-pastas-de-arquivos.md).

- **Duas camadas.** A permissão `files.*` diz o que a pessoa pode fazer, e o acesso à pasta diz onde. A pessoa tem acesso à pasta por um destes caminhos:
  - é responsável da unidade dona;
  - tem a permissão da Diretoria, `files.folders.readAll`;
  - recebeu uma concessão por perfil, por propriedade, por setor na propriedade ou, como exceção, por pessoa;
  - é o `admin` com acesso de emergência aberto na pasta ou numa pasta acima dela (revisão do ADR-054 de 2026-12-13).
- **Resolução a cada pedido, sem cache.** O `files-api` consulta os perfis e o vínculo oficial no Serviço de Usuários e as responsabilidades numa rota interna nova de Estrutura Organizacional. Usa o token de serviço, *fail closed* e *circuit breaker* (T8).
- **Dados no `files-api`.**
  - Tabelas novas: pastas, concessões (de pasta e de arquivo), acessos de emergência e histórico funcional.
  - O arquivo ganha o modo de acesso e o `folderId` opcional.
  - A migração só acrescenta colunas e tabelas (ADR-054, item 7).
- **Regra de leitura por pasta.** Um predicado único (ADR-054, item 9) vale em `searchFiles`, `getFile`, `getFilePreviewUrl`, `getFileReadUrls` e `getFileUploaderOptions`.
- **Validade conferida na consulta (T11).** Uma passagem na rotina que já existe só grava na auditoria o fim e o vencimento dos acessos.
- **Auditoria e histórico separados** (ADR-054, item 10; ADR-008 e ADR-029), com a categoria e os campos de cada evento em [Auditoria e histórico](#auditoria-e-histórico-adr-054-item-10).
- **Aplicativo.**
  - O início de Arquivos mostra as pastas e "Arquivos fora de pastas", e cada pasta abre o seu conteúdo.
  - Telas para criar, renomear e excluir pasta.
  - Acesso da pasta e do arquivo, acesso individual e acesso de emergência.

As decisões técnicas e as alternativas estão na [pesquisa](research.md). As três decisões que o planejamento levantou (D1 a D3) já foram decididas e estão em [Decisões pendentes](#decisões-pendentes); as decisões técnicas aceitas de antemão no modo direto estão em [Decisões do modo direto](#decisões-do-modo-direto-2026-12-10).

## Contexto técnico

**Linguagem e versão**: Python 3.12 no backend; JavaScript no aplicativo (React Native com Expo SDK 58).

**Dependências principais**:

- as do `files-api` depois da SPEC-001: FastAPI, SQLAlchemy 2, Alembic, psycopg 3, httpx e `sura-common`;
- o provedor do token de serviço e o cliente de Usuários, que a SPEC-001 acrescenta.

Nenhuma dependência nova.

**Armazenamento**:

- PostgreSQL do `files-api` (ADR-001), com 4 tabelas novas e 2 colunas novas em `files` ([modelo de dados](data-model.md));
- nada muda no armazenamento de objetos.

**Testes**:

| Serviço | Camada | O que testa |
| --- | --- | --- |
| `files-api` | `tests/unit` | Avaliação do acesso e regras de nome, de concessão e de emergência |
| `files-api` | `tests/contract` | Cada operação nova e alterada, contra o contrato oficial |
| `files-api` | `tests/integration` | Migração, predicado de visibilidade no PostgreSQL e clientes de Usuários e de Estrutura contra os mocks |
| `org-api` | contrato e integração | `getUserManagedUnits` e `listPropertyDirectory`, com as consultas no PostgreSQL |
| `users-api` | unitários, contrato e integração | `includedInAdmin` no registro do catálogo, na migração e em `getUserAuthorization`; `listRoleDirectory` |
| aplicativo | Jest e React Native Testing Library | Telas e estados |

**Plataforma alvo**:

- `files-api` e a rotina `files-quarantine` em contêineres gerenciados (ADR-002);
- aplicativo para Android, iOS e web.

**Partes afetadas**:

- `services/files-api`:
  - domínio do acesso, pastas, concessões, emergência, histórico e auditoria;
  - clientes de Usuários e de Estrutura;
  - migração;
  - regra de leitura nas operações da SPEC-001.
- `services/users-api`:
  - `includedInAdmin` no catálogo e em `getUserAuthorization`;
  - `arquivos` nos consumidores de `getUserOfficialLink` e `getUserAuthorization`;
  - `listRoleDirectory` (D1).
- `services/org-api`:
  - `getUserManagedUnits`, depois do merge da SPEC-013 e da SPEC-009;
  - `listPropertyDirectory` (D1), depois do merge da SPEC-009;
  - `arquivos` nos consumidores de `lookupPropertiesByIds`.
- `infra/compose`:
  - `ORG_API_BASE_URL` no `files-api`;
  - a passagem da auditoria de vencimentos no laço da `files-quarantine`;
  - a rota `/api/v1/folders` no gateway.
- `apps/mobile`: telas de pastas e de acesso.
- Acervo:
  - os contratos de [Arquivos](../../docs/04-contratos/openapi/arquivos.openapi.yaml), de [Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml) e de [Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml);
  - o [ADR-019](../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md);
  - a [Matriz de Permissões — Arquivos](../../docs/03-modulos/arquivos/matriz-de-permissoes.md);
  - o [README dos contratos](../../docs/04-contratos/openapi/README.md).

**Metas de desempenho** (com as dependências respondendo; o ADR-054 pede a medição):

| O quê | Meta |
| --- | --- |
| Contexto de acesso | As 3 consultas (perfis, vínculo e responsabilidades) em paralelo, com timeout de 2 s e uma retentativa. p95 abaixo de 250 ms |
| `listFolders`, `searchFiles`, `getFile` e `getFolder` | p95 abaixo de 600 ms, com uma consulta SQL de visibilidade por pedido |
| Conceder e retirar | p95 abaixo de 500 ms. O SC-002 (efeito na consulta seguinte) vem de não haver cache |
| Arquivo fora de pastas e pessoa com `files.folders.readAll` | Nenhuma consulta a Usuários nem a Estrutura |

**Restrições**:

- **Fail closed (ADR-007).** O que não pode ser confirmado é negado.
  - A listagem esconde só o que dependia da fonte fora do ar.
  - A abertura direta responde 503 quando a negação depende da fonte fora do ar.
- **Sem cache nem réplica** de perfis, vínculo e responsabilidades (ADR-054, item 8; constituição, princípio III).
- **Logs** em JSON com a correlação. O nome da pessoa e os motivos da concessão e da emergência não vão para o log técnico, só para a auditoria.
- **`admin` sem acesso ao conteúdo pelo perfil** (ADR-054, item 5):
  - não há concessão ao perfil `admin`;
  - não há caminho implícito para ele.

**Escala e escopo**:

- Arquivos: 15 operações novas e 6 alteradas;
- Estrutura: 2 operações novas e 1 com consumidor a mais;
- Usuários: 1 operação nova, 2 com consumidor a mais e o campo `includedInAdmin`;
- telas: 45 frames (ARQ 02.01 a 02.44 e 02.49), menos o que a `DEC-066` q2 tira; falta o frame do ponto de partida do envio (FR-021, E7 do `tasks.md`).

## Verificação da constituição

*Conferida antes da Fase 0, de novo depois do desenho da Fase 1, outra vez em 2026-12-10, depois do merge na `dev` da revisão do ADR-054 (PR #203, `3ea02e65`) e da do ADR-015 e do ADR-049 (PR #202, `30f86dd1`), e na reconferência de 2026-12-10 contra o `spec.md` com a `DEC-080` e a `DEC-081` aplicadas, sem violação e sem decisão em aberto.*

| Princípio | Situação | Como o plano atende |
| --- | --- | --- |
| I. Spec primeiro | Atende | O `spec.md` está esclarecido, e o plano, os contratos e o `tasks.md` estão nesta branch, antes do código. A D1 e as q1 a q3 da D2 (`DEC-080`) foram decididas pelo Tech Lead em 2026-12-09; a q4 da D2 e a D3, pela UX/UI na `DEC-081`, no mesmo dia. A PO aplicou no `spec.md` a `DEC-066`, a `DEC-080` e a `DEC-081` (FR-001, FR-002, FR-014, FR-016 e FR-019 a FR-023; commits `1fda4cf2`, `33cd5850` e `fb3471e5`), e o `tasks.md` cita os números dela. Sobram ajustes de texto no `spec.md`, sem efeito nas tarefas ([Análise](#análise-speckit-analyze-2026-12-10)) |
| II. Contrato primeiro | Atende | Os contratos de Arquivos, de Usuários e de Estrutura foram alterados só com acréscimos e validados com o Redocly, sem aviso. `issueFileReadUrl`, `linkFile` e `unlinkFile` não mudam (C9). Seguem o ADR-010, o ADR-011 (400 estrito), o ADR-012 (`/api/v1`), o ADR-019 (códigos novos no catálogo, revisado nesta branch) e o ADR-031 (rotas internas com token de serviço). Os mocks vêm do Prism (ADR-021) |
| III. Dados por serviço | Atende | Tudo fica no banco do `files-api`. Perfis, vínculo, responsabilidades e nomes vêm por API a cada pedido, sem réplica ([pesquisa, R1](research.md#r1-contexto-de-acesso-t8)). Nada vai para `packages/` |
| IV. Segurança e LGPD | Atende, com pendências | Segue o modelo de acesso do ADR-054 (mão única, aceito) e a marcação `includedInAdmin` no catálogo, que revisa o ADR-030 pelo ADR-054. Usa o token de serviço do ADR-031 e a negação do ADR-019, e recusa a concessão ao perfil `admin`. As regras da D2 (`DEC-080`), que tocam permissões, estão no ADR-054 revisado (PR #203, com merge na `dev`) |
| V. Auditoria e logs | Atende | A emergência e o acesso individual vão para a categoria "Acesso excepcional a arquivos" (ADR-008). O resto vai para o histórico funcional e para "Alterações de cadastro" (ADR-029), na mesma transação. O fim e o vencimento são registrados pela rotina ([R5](research.md#r5-validade-e-registro-do-fim-t11)). O aviso aos responsáveis depende da `DEC-060` |
| VI. Testes em camadas | Atende | Unitários (avaliador de acesso e regras), de contrato (cada operação) e de integração (predicado SQL, migração e clientes). Cada cenário de aceite ganha teste ou verificação manual no `tasks.md` |
| VII. Telas e estados | Atende, com pendência de frame | A spec liga cada estado a um frame. A D3 foi decidida pela UX/UI (`DEC-081` q1), com o frame ARQ 02.49. Falta só o frame do ponto de partida do envio (FR-021, `DEC-066` q3), e a tarefa dessa tela espera por ele (E7). A conferência com o Figma fica no `tasks.md`: o MCP do Figma não estava disponível no planejamento nem na geração das tarefas |
| VIII. Clientes sem regra | Atende | O servidor decide o acesso. O aplicativo usa `viewerAccess.canManageAccess` e `FOLDER_ACCESS_DENIED.details.reason` só para escolher a tela |
| IX. Simplicidade | Atende | Nenhum serviço, fila ou infraestrutura nova. A auditoria de vencimentos entra no laço que já existe ([R5](research.md#r5-validade-e-registro-do-fim-t11)) |

## Contratos e decisões do acervo

### Contratos

O resumo está em [contracts/README.md](contracts/README.md).

- [Contrato OpenAPI de Arquivos](../../docs/04-contratos/openapi/arquivos.openapi.yaml):
  - tag `Pastas` e 15 operações novas sob `/folders`, entre elas `getFolderGrantOptions` (D1);
  - permissão `files.folders.readAll`;
  - `folderId` em `CreateFileInput` e em `File`, e `accessMode` em `File`;
  - filtros `folderId` e `withoutFolder` em `searchFiles`;
  - regra de pasta em 5 operações da SPEC-001;
  - 7 códigos de erro e a resposta `ServiceUnavailable`.
- [Contrato OpenAPI de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml):
  - `includedInAdmin` em `PermissionCatalogInput` e em `CatalogPermission`, com o efeito em `getUserAuthorization` e em `registerPermissionCatalog`;
  - `arquivos` nos consumidores de `getUserOfficialLink` e de `getUserAuthorization`;
  - `listRoleDirectory` (`GET /roles/directory`, interna, D1).
- [Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml):
  - `getUserManagedUnits` (`GET /managed-units/{userId}`);
  - `listPropertyDirectory` (`GET /properties/directory`, interna, D1);
  - `arquivos` nos consumidores de `lookupPropertiesByIds`.

### ADRs

- **Revisado nesta branch:** o [ADR-019 — Respostas e erros de autorização](../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md) ganha os códigos de pasta e a segunda exceção do "Detalhe do 403" (`FOLDER_ACCESS_DENIED`).
- **Seguidos:** ADR-001, ADR-002, ADR-003, ADR-007, ADR-008, ADR-010, ADR-011, ADR-012, ADR-013, ADR-015, ADR-017, ADR-019, ADR-021, ADR-022, ADR-029, ADR-030, ADR-031, ADR-036, ADR-044 e ADR-054.

### Auditoria e histórico (ADR-054, item 10)

Conferido em 2026-12-10 contra o FR-016 do `spec.md`, o [ADR-008](../../docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md), o [ADR-029](../../docs/02-arquitetura/adrs/ADR-029-historico-funcional-separado-da-auditoria.md) e a [pesquisa, R6](research.md#r6-auditoria-e-histórico-t10-e-adr-054-item-10).

- **Todo evento de auditoria** leva os campos do ADR-008: usuário, ação, recurso, resultado, data e hora e identificador de correlação. Nos eventos gravados pela rotina `record_access_expirations` ([R5](research.md#r5-validade-e-registro-do-fim-t11)), o usuário é a própria rotina.
- **Todo item do histórico funcional** (`folder_history`) leva os campos do ADR-029: ação, registro afetado, responsável, data e hora e valores anteriores e novos. É gravado na mesma transação da alteração, e a mesma alteração emite o evento de "Alterações de cadastro".
- O motivo e o nome da pessoa não vão para o log técnico.

| Evento | Destino | Campos próprios |
| --- | --- | --- |
| Criação de pasta | Histórico (`folderCreated`) e "Alterações de cadastro" | Nome, pasta-mãe e unidade dona |
| Renomeação de pasta | Histórico (`folderRenamed`) e "Alterações de cadastro" | Nome anterior e novo |
| Exclusão de pasta | Histórico (`folderDeleted`) e "Alterações de cadastro"; cada concessão individual removida junto, como retirada em "Acesso excepcional a arquivos" | Nome e unidade dona |
| Concessão e retirada por perfil ou por unidade, na pasta ou no arquivo | Histórico (`grantCreated`, `grantRevoked`) e "Alterações de cadastro" | Tipo e valor da concessão; arquivo, quando houver |
| Troca do arquivo entre seguir a pasta e ter acesso próprio | Histórico (`fileAccessModeChanged`) e "Alterações de cadastro" | Modo anterior e novo e as concessões por perfil e por unidade copiadas ou retiradas (M4) |
| Concessão individual, inclusive a cópia na troca para `own` (M2) | "Acesso excepcional a arquivos" | Pessoa, motivo, validade, pasta e arquivo, quando houver |
| Retirada da concessão individual (pelo responsável, na exclusão da pasta ou na volta do arquivo a `folder`, M4) | "Acesso excepcional a arquivos" | Pessoa, pasta e arquivo, quando houver |
| Vencimento da concessão individual | "Acesso excepcional a arquivos", pela rotina | Pessoa, validade; marca `expiry_recorded_at` |
| Abertura do acesso de emergência | "Acesso excepcional a arquivos" | Motivo, pasta e fim previsto (1 hora) |
| Fim do acesso de emergência | "Acesso excepcional a arquivos", pela rotina | Pasta e hora do fim; marca `end_recorded_at` |
| Cada arquivo acessado na emergência | "Acesso excepcional a arquivos" | Arquivo, pasta, acesso de emergência e operação (`getFile`, `getFilePreviewUrl`, `getFileReadUrls` ou a URL de `searchFiles`) |

A concessão individual não gera item no histórico nem evento em "Alterações de cadastro": o ADR-054, item 10, a põe só em "Acesso excepcional a arquivos", e o contrato de `createFolderGrant` já diz o mesmo.

### Decisões aplicadas

- **`DEC-066`, do Suricato:**
  - q1: dependência de perfil;
  - q2: entram "Arquivos fora de pastas" e renomear pasta; saem a contagem de pessoas e o efeito antes de salvar;
  - q3: pasta de destino no envio, com `folderId` opcional.
- **`DEC-080`** (Tech Lead, q1 a q3) e **`DEC-081`** (UX/UI, q1 e q2), no ADR-054 revisado e no `spec.md` (FR-001, FR-002, FR-014, FR-022 e FR-023).
- **Respostas do Tech Lead de 2026-12-09:** T8, T9 (ADR-054), T10 e T11.
- **Permissões:** criar, renomear e excluir pasta usam `files.files.create`, e conceder e retirar exigem ser responsável da unidade dona (ADR-054, item 4). Esta spec não cria permissão `files.*` para ações futuras sobre arquivos, como excluir arquivo, que ficam fora dela (premissa do `spec.md`).
- **D1 da SPEC-001:** decidida pelo Tech Lead em 2026-12-09 (detalhe em Dependências, abaixo).

### Dependências

- **`DEC-066` q1 — perfil além do `admin`.** O planejamento segue, mas a **implementação** espera existir um perfil além do `admin`. No MVP só há o administrador (DOC-051 q4), e ele não vê o conteúdo das pastas. As tarefas de código desta spec só começam quando houver a spec ou a decisão que cria outros perfis.
- **SPEC-001.** É a base desta branch e entrega:
  - `CreateFileInput` e `File`;
  - as operações em que a regra de pasta entra;
  - o token de serviço e o cliente de `lookupUsersByIds` no `files-api`.
- **D1 da SPEC-001, decidida em 2026-12-09.**
  - A foto da propriedade ganha a finalidade `propertyPhoto`, `general` passa a ser só a biblioteca, e o `general` liberado sai da rotina de órfãos.
  - É o que mantém os arquivos das pastas e os "Arquivos fora de pastas", que guardam `general` sem vínculo.
  - É de mão única e está na revisão do ADR-015 (PR #202), com merge na `dev` (`30f86dd1`) e já presente nesta branch: nada desta spec espera por ela.
  - A migração desta spec encadeia na `20261209_spec001b`.
- **SPEC-013 (PR #150) e SPEC-009.** `getUserManagedUnits` lê os responsáveis da propriedade, da 013 (`property_managers`), e os do setor na propriedade, da 009 (`property_sector_managers`). `listPropertyDirectory` (D1) lê os setores na propriedade, da 009.
  - A **implementação** dessas rotas no `org-api` espera o merge das duas (a `listPropertyDirectory`, só o da 009); até lá, o `files-api` usa o mock (ADR-021).
  - Esta spec não copia nada do que a 013 cria no contrato de Estrutura.
- **`DEC-060` e SPEC-040 — notificação do aplicativo.** Atendida: a SPEC-040 está na `dev`. O aviso aos responsáveis (FR-018, ARQ 02.43 e 02.44) segue a D4, abaixo.
- **SPEC-020.** Nenhuma dependência: as permissões `files.*` seguem sem escopo.

## Decisões pendentes

Rascunhos para a aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes). Todos foram decididos: a D1 e a D2 q1 a q3 pelo Tech Lead (a D2 na `DEC-080`), e a D2 q4 e a D3 pela UX/UI na `DEC-081`. Não há decisão em aberto, e as operações da D1 já estão nos contratos.

### D1 — Nomes e opções da tela de conceder acesso — decidida

- **Decisão (Tech Lead, Eduardo Kipper, 2026-12-09):** aceita a recomendação abaixo, com um ajuste. A rota interna de Estrutura Organizacional **lista** as unidades (as propriedades ativas e os setores de cada uma, com os nomes), em vez de consultar setores por identificador. Motivo do ajuste: pelo ADR-054, item 3, o responsável concede a qualquer propriedade ou setor, então a tela precisa da lista de opções, e uma consulta por identificador só traduz os identificadores que o `files-api` já conhece. A mesma rota dá os nomes nas telas de acesso. Ela depende do modelo de setores na propriedade da SPEC-009, como a `getUserManagedUnits`. **Como desfazer:** o do item "Alternativas" (a), com as rotas internas sem uso.
- **Contrato (escrito nesta branch em 2026-12-09, só acréscimos):**
  - `getFolderGrantOptions` (`GET /folders/{folderId}/grant-options`) em Arquivos, para o responsável da unidade dona, com os perfis (menos o `admin`), as propriedades ativas e os setores ativos de cada uma, com os nomes; 503 se Usuários ou Estrutura falharem;
  - `listRoleDirectory` (`GET /roles/directory`) em Usuários, interna, com token de serviço e `arquivos` como consumidor: os perfis, menos o `admin`, com código e nome;
  - `listPropertyDirectory` (`GET /properties/directory`) em Estrutura Organizacional, interna, com token de serviço e `arquivos` como consumidor: as propriedades ativas, com tipo e setores ativos, e os nomes;
  - `getFolderAccess` e `FolderOwnerUnit` passam a dizer de onde vêm `roleName` e `sectorName`; perfil ou setor inativo vem sem nome.

- **Tipo:** técnico, de mão dupla, porque só acrescenta rotas. Quem decide: o Tech Lead.
- **Contexto:**
  - A tela de conceder acesso (ARQ 02.22) escolhe um perfil ou uma unidade.
  - As telas de acesso (ARQ 02.17, 02.18 e 02.21) e a visão da Diretoria (ARQ 02.08) mostram o nome do perfil, da propriedade e do setor.
  - O `files-api` resolve o nome da pessoa (`lookupUsersByIds`) e o da propriedade (`lookupPropertiesByIds`), mas não há rota interna para o nome do setor nem para a lista e o nome dos perfis.
  - As rotas públicas (`listRoles`, `listSectors` e `listProperties`) exigem `users.roles.read` e `structures.*.read`, que o responsável da unidade não tem necessariamente.
- **Pergunta:** de onde vêm as opções e os nomes de perfil e de setor?
- **Recomendação:**
  - o `files-api` ganha a operação `getFolderGrantOptions`, para quem pode gerir o acesso da pasta, com perfis, propriedades e setores na propriedade e os nomes de cada um;
  - ela se apoia em duas rotas internas novas, com `arquivos` como consumidor: a lista de perfis, em Usuários, e a consulta de setores por identificador, em Estrutura Organizacional (ajustada na decisão: a rota de Estrutura lista as unidades);
  - `roleName` e `sectorName`, já opcionais no contrato, passam a vir preenchidos.
- **Motivo:** o responsável concede sem receber permissões de leitura de outros módulos, e só o servidor decide (princípio VIII). Os campos já são opcionais, e nada quebra.
- **Alternativas:**
  - (a) o aplicativo usar as rotas públicas, o que obriga a dar `users.roles.read` e `structures.*.read` a todo responsável;
  - (b) mostrar só os identificadores, o que deixa a tela ilegível.
- **Impacto:** as duas rotas internas mexem nos contratos de Usuários e de Estrutura, que as specs do G1 e do G2 também editam. Entram como acréscimo, numa revisão deste plano.
- **Até o `org-api` implementar `listPropertyDirectory`** (depois do merge da SPEC-009): o `files-api` e o aplicativo usam o mock gerado do contrato (ADR-021), e nada da tela de conceder (ARQ 02.22) espera.

### D2 — Regras de criação e de acesso próprio que a spec não fecha — q1 a q3 decididas (`DEC-080`); q4 decidida (`DEC-081` q2)

- **Decisão (`DEC-080`, Tech Lead, Eduardo Kipper, 2026-12-09):** q1, q2 e q3 como recomendado abaixo; na q2, só os responsáveis da unidade dona criam pastas e subpastas. É de mão única: as três regras estão na revisão do ADR-054 (itens 2, 3 e 4), no PR #203, com merge na `dev` (`3ea02e65`). O contrato já foi alterado: `createFolder` exige ser responsável da unidade dona (403 `FOLDER_ACCESS_DENIED` com `details.reason: unitManager`), `listFolders` devolve `canCreateFolder` (M1, abaixo) e `setFileAccessMode` copia as concessões da pasta (M2).

- **Tipo:** regra de negócio, decidida pela PO (que também responde pela UX/UI). As perguntas q1 a q3 tocam permissões e, pelo teste de mão única do `AGENTS.md`, são de mão única: a resposta entrou na revisão do ADR-054 (PR #203).

**q1 — Unidade dona da subpasta**

- **Contexto:** a FR-002 diz que, na sede, a pasta é do setor de quem a cria. Se alguém de outra unidade, com concessão, cria uma subpasta numa pasta do Financeiro, a subpasta seria da unidade dele, e os responsáveis do Financeiro não a veriam.
- **Recomendação:** a subpasta é da mesma unidade dona da pasta-mãe.
- **Motivo:** o ADR-054, item 2, diz que os responsáveis do setor acessam "todas as pastas e subpastas do setor".

**q2 — Acesso de quem cria a pasta**

- **Contexto:** pelas regras atuais, quem cria a pasta e não é responsável da unidade não acessa a pasta que acabou de criar. O mesmo vale para a subpasta, porque o acesso não é herdado. A tela "Pasta criada" (ARQ 02.16) levaria a "Sem acesso" (ARQ 02.07).
- **Recomendação (ajustada pelo Tech Lead em 2026-12-09):** só os responsáveis da unidade dona criam pastas e subpastas, além de terem `files.files.create`. Quem cria já acessa a pasta pelo acesso implícito do ADR-054, item 2, sem concessão automática.
- **Motivo:** não cria caminho de acesso novo fora do ADR-054 e não abre a pasta a ninguém além dos responsáveis até que eles concedam. Com a concessão automática ao setor de quem cria, a pasta confidencial nasceria aberta ao setor inteiro, e, somada à q1, a subpasta criada por alguém de TI numa pasta do Financeiro nasceria aberta ao setor de TI.
- **Custo:** quem não é responsável deixa de criar pasta e passa a pedir a um responsável. O botão de criar pasta só aparece para quem pode criar (tela da UX/UI).
- **Alternativas:**
  - (a) nenhum acesso automático e criação aberta a quem tem `files.files.create`: quem cria perde a pasta;
  - (b) concessão individual a quem cria, que exigiria motivo e validade e não é exceção;
  - (c) concessão a toda a unidade dona, larga demais num hotel;
  - (d) a recomendação anterior: a pasta e a subpasta nascem com uma concessão ao setor de quem as cria, na propriedade dele (`propertySector`), que o responsável pode retirar.
- **Efeito no contrato e no ADR-054 (aplicado):** `createFolder` recusa com 403 quem não é responsável da unidade dona, e a revisão do ADR-054 alterou o item 4.

**q3 — Concessões iniciais do acesso próprio**

- **Pergunta:** quando o arquivo passa a ter acesso próprio (ARQ 02.28), ele começa sem concessões ou com uma cópia das concessões da pasta?
- **Recomendação:** começa com uma cópia das concessões vigentes da pasta, que o responsável então ajusta.
- **Motivo:** ninguém perde o acesso só pela troca, e a mudança fica explícita na retirada seguinte.

**q4 — Nome repetido (ARQ 02.11)**

- **Recomendação:** o nome não se repete no mesmo nível, sem diferenciar maiúsculas de minúsculas. Na raiz, a comparação é entre as pastas da mesma unidade dona; na subpasta, entre as irmãs.
- **Tipo:** mão dupla. O contrato já está escrito assim.

**Revisão do ADR-054 com merge na `dev` (PR #203, `3ea02e65`):** q1 a q3 não esperam mais nada além das dependências gerais da spec. A q4 foi decidida como recomendado na `DEC-081` q2 e segue o contrato, que já está escrito assim.

### D3 — Onde aparece a pasta acessível cuja pasta-mãe a pessoa não acessa — decidida (`DEC-081` q1)

- **Decisão (UX/UI, `DEC-081` q1, 2026-12-09):** como recomendado: no início de Arquivos, junto das pastas da raiz, sem o caminho nem o nome da pasta-mãe, e com o nome da unidade dona (`ownerUnit`). O aplicativo usa `sharedWithoutParent` só para não mostrar o caminho. O frame desse caso é o ARQ 02.49, no `spec.md` desde o commit `fb3471e5` (FR-022, cenário 11 da História 1).

- **Tipo:** tela e fluxo, decididos pela UX/UI.
- **Contexto:** o acesso não é herdado. Quem recebe acesso só a uma subpasta não chega a ela navegando, porque não abre a pasta-mãe. Os frames ARQ 02.01 e 02.08 não mostram esse caso.
- **Pergunta:** onde essa subpasta aparece?
- **Recomendação:** no início de Arquivos, junto das pastas da raiz, sem mostrar o caminho nem o nome da pasta-mãe. É o que `listFolders` sem `parentId` já devolve no contrato.
- **Motivo:** dá acesso ao que foi concedido sem revelar a pasta-mãe, e o aplicativo não muda de estrutura.
- **Pontos para a UX/UI:**
  - a q4 da D2 só impede nome repetido no mesmo nível, então duas subpastas "Contratos", do Financeiro e do RH, podem aparecer lado a lado no início. Proposta: mostrar o nome da unidade dona (`ownerUnit`, já no contrato), que não revela a pasta-mãe;
  - a UX/UI pode preferir uma seção à parte, como "Compartilhadas com você", em vez de misturar com as pastas da raiz.
- **Contrato (decisão técnica do Tech Lead, 2026-12-09):** `Folder` ganha o campo opcional `sharedWithoutParent`, verdadeiro nessas subpastas, para que o aplicativo as mostre como a UX/UI decidir, sem mudar o contrato depois.
- **Contrato:** `listFolders` sem `parentId` devolve essas subpastas, com `sharedWithoutParent` e `ownerUnit`. A tela do início segue o frame da UX/UI.

## Decisões do modo direto (2026-12-10)

Decisões técnicas de mão dupla que faltavam ao gerar as tarefas e na análise, aplicadas pelo agente no modo direto autorizado pelo Tech Lead. O contrato de Arquivos já está alterado conforme elas (só acréscimos em operações `APROVADO_NAO_IMPLEMENTADO`).

### M1 — Como o aplicativo sabe que pode mostrar a criação de pasta

- **Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10):** `listFolders` devolve o campo opcional `canCreateFolder` em `data`: sem `parentId`, verdadeiro se a pessoa tem `files.files.create` e é responsável da unidade do próprio vínculo oficial; com `parentId`, se tem `files.files.create` e é responsável da unidade dona da pasta-mãe. Com Usuários ou Estrutura fora, falso. A regra continua valendo em `createFolder`.
- **Motivo:** a `DEC-080` q2 pede que o botão de criar só apareça para quem pode criar, e o aplicativo não tem como saber se a pessoa é responsável da unidade sem repetir a regra (princípio VIII). `canManageAccess` da pasta-mãe não serve na raiz.
- **Como desfazer:** retirar o campo do contrato, que é opcional e ainda não implementado; o aplicativo passa a mostrar a criação a todos com `files.files.create` e trata o 403 `unitManager`.

### M2 — Detalhe da cópia das concessões no acesso próprio do arquivo

- **Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10):** ao passar a `own`, `setFileAccessMode` copia, na mesma transação, as concessões vigentes da pasta; a individual é copiada com o mesmo motivo e a mesma validade, e cada cópia dela entra na auditoria como concessão individual ("Acesso excepcional a arquivos"); a vencida e a retirada não são copiadas. `granted_by_id` da cópia é quem fez a troca.
- **Motivo:** cumpre a `DEC-080` q3 (ADR-054, item 3) sem estender a validade nem dar acesso que já não valia, e mantém a regra do ADR-054, item 10, de que toda concessão individual vai para a auditoria.
- **Como desfazer:** mudar a regra da cópia em `access_grant_service.py` e no texto de `setFileAccessMode`; as cópias já feitas são concessões normais, retiráveis.

### M3 — Tela de acesso do arquivo no aplicativo

- **Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10):** a tela de acesso do arquivo (ARQ 02.27 e 02.28) fica em `apps/mobile/src/app/files/folders/[id]/files/[fileId]/access.jsx`, no mesmo caminho da operação do contrato.
- **Motivo:** o arquivo só tem acesso a configurar dentro da pasta, e o caminho leva a pasta, como no contrato.
- **Como desfazer:** mover a rota do Expo Router; nada no backend muda.

### M4 — Registro da troca de modo do arquivo

- **Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10):** a troca do arquivo entre `folder` e `own` grava um só item `fileAccessModeChanged` no histórico e um só evento em "Alterações de cadastro", com as concessões por perfil e por unidade copiadas (ida a `own`) ou retiradas (volta a `folder`) no `details`, sem itens `grantCreated` ou `grantRevoked` separados. Cada concessão individual copiada (M2) ou retirada na volta gera o seu evento em "Acesso excepcional a arquivos".
- **Motivo:** a troca é uma ação só do responsável, e o histórico a mostra assim. A concessão individual continua inteira na categoria do ADR-054, item 10, como na exclusão da pasta. Fecha a diferença entre o `data-model.md` e o contrato, que não diziam o que se grava na volta a `folder`.
- **Como desfazer:** passar a gravar um item por concessão copiada ou retirada; a tabela só recebe inclusões, e o `action` já tem os valores. Nada do que já foi gravado muda.

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/002-acesso-por-pastas/
├── spec.md
├── plan.md              # Este arquivo
├── research.md          # Fase 0
├── data-model.md        # Fase 1
├── quickstart.md        # Fase 1
├── contracts/README.md  # Fase 1; o contrato oficial fica em docs/04-contratos/
├── checklists/requirements.md
└── tasks.md             # Fase 2 (/speckit-tasks)
```

### Código-fonte (raiz do repositório)

```text
services/files-api/
├── alembic/versions/
│   └── 20261210_spec002a_pastas_e_acesso.py     # encadeia na 20261209_spec001b
├── src/files_api/
│   ├── settings.py                         # ORG_API_BASE_URL e timeouts dos clientes novos
│   ├── register_permission_catalog.py      # files.folders.readAll com includedInAdmin: false
│   ├── domain/
│   │   ├── permissions.py                  # FILES_FOLDERS_READ_ALL
│   │   ├── folder.py                       # novo: Folder, nome e unidade dona
│   │   ├── access.py                       # novo: AccessGrant, AccessContext e AccessEvaluator
│   │   ├── emergency_access.py             # novo: 1 hora e vigência
│   │   └── file.py                         # folder_id e access_mode; is_visible_to delega ao avaliador
│   ├── application/
│   │   ├── access_context_service.py       # novo: monta o contexto (3 consultas em paralelo)
│   │   ├── folder_service.py               # novo: listar (com canCreateFolder, M1), criar, renomear e excluir
│   │   ├── access_grant_service.py         # novo: conceder e retirar (pasta e arquivo) e modo do arquivo, com a cópia (M2)
│   │   ├── folder_grant_options_service.py # novo: opções e nomes da concessão (D1)
│   │   ├── emergency_access_service.py     # novo: abrir e consultar
│   │   ├── access_expiration_audit.py      # novo: registro do fim e do vencimento
│   │   ├── file_service.py                 # createFile com folderId
│   │   ├── file_query_service.py, file_search_service.py, file_read_url_service.py,
│   │   │   file_uploader_options.py        # da SPEC-001; regra de pasta pelo predicado único
│   │   └── ports/
│   │       ├── organization_directory.py   # novo: responsabilidades e tipo da propriedade
│   │       ├── user_access_directory.py    # novo: perfis e vínculo oficial
│   │       ├── folder_repository.py        # novo
│   │       ├── access_audit_log.py         # novo: eventos de acesso (ADR-008), no padrão do security_event_log
│   │       └── folder_history.py           # novo: ADR-029
│   ├── infrastructure/
│   │   ├── clients/org_api_managed_units.py      # novo: getUserManagedUnits, lookupPropertiesByIds e listPropertyDirectory
│   │   ├── clients/users_api_access.py           # novo: getUserAuthorization (roles), getUserOfficialLink e listRoleDirectory
│   │   ├── audit/structured_log_access_audit_log.py # novo, como o structured_log_security_event_log
│   │   ├── database/models/folder.py             # novo: folders, access_grants, emergency_accesses e folder_history
│   │   └── repositories/                         # pastas, concessões e predicado de visibilidade em SQL
│   ├── api/routes/folders.py               # novo: /folders
│   ├── api/schemas/folder.py               # novo
│   ├── api/errors.py                       # códigos novos
│   └── jobs/record_access_expirations.py   # novo: uma passagem, no laço da files-quarantine
└── tests/{unit,contract,integration}/      # e tests/support/access_cases.py, casos comuns ao avaliador e ao SQL (R4)

services/users-api/src/users_api/
├── domain/authorization.py                 # admin sem as permissões com includedInAdmin false
├── api/routes.py, api/internal_auth.py     # includedInAdmin; listRoleDirectory; arquivos em getUserOfficialLink, getUserAuthorization e listRoleDirectory
└── alembic/versions/<nova>_included_in_admin.py   # coluna no catálogo, com padrão verdadeiro

services/org-api/src/org_api/
├── api/routes/managed_units.py             # novo: getUserManagedUnits (depois da 013 e da 009)
├── api/routes/property_directory.py        # novo: listPropertyDirectory (depois da 009)
└── api/internal_auth.py                    # arquivos em lookupPropertiesByIds, getUserManagedUnits e listPropertyDirectory

infra/compose/
├── docker-compose.yml                      # ORG_API_BASE_URL no files-api; record_access_expirations no laço da files-quarantine
└── gateway/nginx.conf                      # /api/v1/folders para o files-api

apps/mobile/src/
├── app/files/
│   ├── index.jsx                           # início: pastas e "Arquivos fora de pastas" (ARQ 02.01 a 02.08)
│   └── folders/[id]/{index,access,emergency}.jsx   # conteúdo, acesso e emergência
│       └── files/[fileId]/access.jsx       # acesso do arquivo (M3)
├── features/files/
│   ├── folder-model.js, folder-access-model.js     # estados das telas
│   └── components/                         # FolderCard, FolderForm, FolderAccessList, GrantForm, IndividualGrantForm, EmergencyAccessForm e FileAccessToggle
└── services/files/
    ├── folders-service.api.js
    └── folders-service.mock.js             # mock de cliente (ADR-021)
```

**Decisão de estrutura**:

- Tudo cabe no `files-api` e em `features/files` do aplicativo.
- A regra de acesso fica num avaliador de domínio puro (`domain/access.py`), sem banco nem HTTP, testável por unidade.
- A mesma regra tem uma tradução em SQL para listar e buscar. Os testes de integração conferem a tradução com o mesmo conjunto de casos ([pesquisa, R4](research.md#r4-predicado-de-visibilidade)).
- Os clientes de Usuários e de Estrutura reaproveitam o token de serviço e o *circuit breaker* que a SPEC-001 traz.
- Nada vai para `packages/`.

### Ordem de implementação sugerida

Só depois de existir um perfil além do `admin` (`DEC-066` q1):

1. Contratos no Prism e mock do aplicativo.
2. `users-api`: `includedInAdmin`. `files-api`: catálogo com `files.folders.readAll`.
3. `files-api`: migração, avaliador de acesso, contexto de acesso (com os mocks de Usuários e de Estrutura) e pastas (Histórias 1 e 6).
4. Regra de pasta nas operações da SPEC-001 e `createFile` com `folderId`.
5. Concessões, acesso individual e acesso próprio do arquivo (Histórias 2 e 3); emergência (História 5) e Diretoria (História 4).
6. Rotina do fim e do vencimento.
7. Aplicativo, pelos frames, com a conferência com o Figma.
8. `org-api`: `getUserManagedUnits`, depois do merge da 013 e da 009, e `listPropertyDirectory`, depois do merge da 009. `users-api`: `listRoleDirectory`.
9. O aviso de emergência aos responsáveis (D4), com a SPEC-040 já na `dev`.

As regras da D2 (`DEC-080`) seguem a ordem acima: a revisão do ADR-054 já teve merge na `dev` (PR #203). O código da SPEC-001 em que a regra de pasta entra (passo 4) e a migração `20261209_spec001b` precisam estar nesta branch: o Tech Lead traz a SPEC-001 no fim, e até lá as tarefas que tocam esse código esperam.

### D4 — Aviso aos responsáveis no acesso de emergência (2026-12-19)

Fecha o que esperava a SPEC-040 (D20: a spec dona do aviso acrescenta o tipo ao catálogo).

- **Quem recebe:** quem gerencia a unidade dona, a mesma regra do acesso (ADR-054, item 2). Na pasta de propriedade, os responsáveis dela; na pasta de setor, os responsáveis do setor na propriedade. Unidade sem responsável: a emergência abre e não há aviso.
- **De onde vem a lista:** operação interna nova `getUnitManagers` (`GET /unit-managers?propertyId=&sectorId=`), no `org-api`, com token de serviço (`arquivos`). É o inverso de `getUserManagedUnits`, com as mesmas regras.
- **Falha da Estrutura na abertura:** a abertura é recusada com 503 e nada é gravado. O SC-004 pede o aviso em 100% das aberturas, e a tela já tem o estado de falha (ARQ 02.39).
- **Envio:** o pedido vai para o `notification_outbox` do `files-api` na mesma transação da abertura, e é publicado logo depois (SPEC-040, D3).
- **Catálogo:** tipo `files.emergencyAccessOpened`, com o título e o resumo do ARQ 02.43. Os horários vão prontos do `files-api`, no fuso `FILES_TIME_ZONE` (padrão `America/Sao_Paulo`). O item é o acesso de emergência, e o toque abre a tela nova `emergencyAccess` (ARQ 02.44), com `folderId` e `emergencyAccessId`.
- **Push:** não leva nome de pasta nem motivo (ADR-060). Texto: "Acesso de emergência" / "O administrador abriu um acesso de emergência em uma pasta sua.". Os frames não desenham o push: o texto fica como pedido de conferência à UX/UI.
- **Como desfazer:** retirar o tipo do catálogo e a rota; nenhum dado salvo muda.

### D5 — Nomes das pastas ao `admin` (2026-12-19)

A listagem só traz o que a pessoa acessa, e o `admin` não acessa nenhuma pasta: a emergência (US5) só abria por link direto, e nenhum frame desenha a entrada. A UX/UI e o PO aprovaram a sugestão abaixo, sem frame (FR-024; revisão do ADR-054, item 5).

- **`listFolders` sem `parentId`:** quem tem o perfil `admin` recebe também as pastas da raiz que não acessa, com o campo opcional `contentLocked`. Só a raiz: a emergência nela já alcança as subpastas.
- **O que vai na resposta:** o mesmo objeto `Folder`, com o nome e a unidade dona na tela. Não há contagem. A unidade dona fica porque duas unidades podem ter pastas de mesmo nome.
- **O que não muda:** `getFolder`, a listagem com `parentId`, as buscas de arquivos e a leitura continuam negando o `admin` sem emergência. Com o Serviço de Usuários fora, os perfis são desconhecidos, e nenhuma pasta trancada é devolvida.
- **Repositório:** `FolderListQuery.include_locked_roots`; no SQL, a condição de visibilidade ganha a raiz e a mesma consulta devolve se a pessoa acessa.
- **Aplicativo:** a linha da pasta troca a seta pelo cadeado; o toque abre a pasta, que mostra o ARQ 02.35.
- **Como desfazer:** o caso de uso deixa de pedir as raízes trancadas. Sem mudança de dados.

## Para a SPEC-001

Pontos desta spec que tocam a SPEC-001. São só acréscimos, sem mudar o que ela decidiu:

- as operações `searchFiles`, `getFile`, `getFilePreviewUrl`, `getFileReadUrls` e `getFileUploaderOptions` ganham parágrafos "Acesso por pasta", acrescentados ao texto da regra de leitura;
- `File` e `CreateFileInput` ganham campos opcionais;
- a migração desta spec vem depois da `20261209_spec001b`;
- os commits da 001 que registram a D1 e a D2 (`24e1540f` e `73566ee1`) foram trazidos para esta branch em 2026-12-09, sem conflito. A revisão do ADR-015 e do ADR-049 (PR #202) teve merge na `dev` (`30f86dd1`) e já está nesta branch.

## Análise (`/speckit-analyze`, 2026-12-10)

Sem violação de MUST da constituição em aberto. Resolvido no `tasks.md` e neste plano na primeira análise:

- testes de integração do `org-api` e do `users-api` para as consultas novas e a migração de `includedInAdmin` (princípio VI);
- propagação da correlação nos clientes novos (princípio V);
- citação de todas as colunas do [modelo de dados](data-model.md) na tarefa da migração;
- casos de borda do `spec.md` sem teste (unidade sem responsável, concessão de quem deixou de ser responsável, pessoa que sai da unidade, arquivo em verificação dentro da pasta);
- a dependência E6: tudo o que usa o banco do `files-api` espera o código da SPEC-001 nesta branch, porque a migração encadeia na `20261209_spec001b`.

**Reconferência de 2026-12-10**, depois dos commits `33cd5850` e `fb3471e5` da PO (`DEC-080`, `DEC-081`, FR-016 e frames novos):

- os 23 FR e os 6 SC têm tarefa; os 32 cenários de aceite (12 da História 1, 7 da 2, 4 da 3, 2 da 4, 5 da 5 e 2 da 6) têm teste automatizado na matriz de cobertura do `tasks.md`, inclusive os novos US1-c10 a US1-c12 e US2-c7;
- cada história com tela tem a sua conferência com o Figma (T054, T073, T083, T089, T098, T102 e T109), e o ARQ 02.49 entrou na T054;
- os rótulos provisórios (AJ-01 a AJ-12, US1-A a US1-G, US2-A e US2-B) saíram das tarefas, e a E5 foi cumprida pelo ARQ 02.49;
- a auditoria ficou numa tabela só ([Auditoria e histórico](#auditoria-e-histórico-adr-054-item-10)), conferida contra o ADR-054, item 10, o ADR-008 e o ADR-029; o registro da troca de modo do arquivo virou a decisão M4, e o `data-model.md` deixou de supor item de histórico para a concessão individual.

Ficam para a PO, no `spec.md`, só ajustes de texto, sem efeito nas tarefas:

- o link do ADR-003 em "Referências do acervo" aponta para o nome antigo do arquivo (`ADR-003-armazenamento-de-arquivos-no-amazon-s3.md`); o atual é `ADR-003-armazenamento-de-arquivos-em-buckets-privados.md`;
- o "Teste independente" da História 1 diz "um cria uma pasta"; pela `DEC-080` q2, é "o responsável de uma unidade cria uma pasta";
- a nota "A desenhar" cita o ARQ 02.49, que já existe; a frase pode sair da nota, que fica só com a contagem de pessoas e o ponto de partida do envio (FR-021);
- a coluna de estados da tela "Pastas e subpastas" não cita o estado do ARQ 02.49 (subpasta sem acesso à pasta-mãe).

## Acompanhamento de complexidade

Sem violação a justificar. A rotina do fim e do vencimento não cria infraestrutura: é mais um módulo no laço que já roda a `verify_quarantine`.
