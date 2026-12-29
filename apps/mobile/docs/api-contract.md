# Contrato da API

Este documento descreve como o aplicativo consome a API **no código atual**. Ele
não é a fonte do contrato.

A fonte do contrato são as especificações OpenAPI do repositório
[`docs-sura`](https://github.com/SURA-Team/docs-sura/blob/main/docs/04-contratos/openapi/README.md):

- [contrato de Autenticação e Acessos](https://github.com/SURA-Team/docs-sura/blob/main/docs/04-contratos/openapi/autenticacao-e-acessos.openapi.yaml);
- [contrato de Estrutura Organizacional](https://github.com/SURA-Team/docs-sura/blob/main/docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml).

Quando este documento e o contrato divergirem, vale o contrato. As divergências
já conhecidas estão na seção [Divergências em relação ao contrato](#divergências-em-relação-ao-contrato)
e são resolvidas pelas Tasks citadas lá, não por alteração deste documento.

## Configuração

A URL base é fornecida por `EXPO_PUBLIC_API_BASE_URL` e leva só o host, sem
`/api/v1`. O cliente (`buildUrl`, em `services/http/client.js`) monta
`<URL base>` + `API_PATH_PREFIX` (`/api/v1`, em `config/env.js`) + o caminho do
serviço, de modo que o prefixo do
[ADR-012](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md)
fica em um só lugar e os serviços chamam caminhos como `/auth/login`. O cliente
envia e aceita JSON, usa timeout padrão de 15 segundos e adiciona o cabeçalho
Bearer apenas em chamadas autenticadas. Os caminhos abaixo já incluem o prefixo.
Uma URL base com caminho (por exemplo, `http://localhost:8000/api/v1`) é recusada
com erro de configuração antes de qualquer requisição, para o prefixo não sair
duplicado.

Com `EXPO_PUBLIC_USE_MOCKS=true`, este contrato não é exercitado: o aplicativo
usa a camada de mocks local e nenhuma requisição HTTP é feita. Os mocks produzem
os mesmos `status` e `code` descritos aqui, para que o tratamento de erros seja
idêntico nos dois modos. Ver [mocks.md](mocks.md).

## Envelope de resposta

O cliente aceita uma resposta JSON direta ou o envelope:

```json
{
  "success": true,
  "data": {}
}
```

Em uma falha de negócio, espera:

```json
{
  "success": false,
  "error": {
    "code": "CODIGO_DO_ERRO",
    "message": "Descrição legível",
    "details": {}
  }
}
```

Uma resposta HTTP não bem-sucedida também é convertida em erro. Respostas que não
sejam JSON são descartadas pelo parser atual, exceto nos downloads com
`responseType: "file"`: a resposta de sucesso é lida em bytes, sem conversão (o
BOM do CSV é preservado), e devolvida como `{ bytes, contentType, fileName }`,
com o nome tirado de `Content-Disposition`; o erro continua no envelope JSON
(ADR-018 e ADR-011).

## Login

`POST /api/v1/auth/login`

Requisição:

```json
{
  "email": "usuario@exemplo.com",
  "password": "senha",
  "deviceIdentifier": "3f1c2a8e-..."
}
```

`deviceIdentifier` é o identificador de dispositivo descrito em
[security-and-data.md](security-and-data.md#identificador-de-dispositivo). Na
web ele não existe e o campo fica fora do corpo; a API real recusa esse login
(a versão web está fora da TASK-AUTH-019).

Resposta esperada dentro de `data`, ou diretamente no corpo:

```json
{
  "accessToken": "...",
  "refreshToken": "...",
  "tokenType": "Bearer",
  "expiresIn": 900,
  "refreshExpiresIn": 604800,
  "sessionInactivityTimeout": 1800,
  "sessionAbsoluteTimeout": 43200,
  "user": {
    "id": "...",
    "email": "usuario@exemplo.com",
    "roles": ["admin"]
  }
}
```

Todo o corpo chega em camelCase
([ADR-010](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md),
TASK-AUTH-023 no `SURA`), e o app não converte caixa de chave
(TASK-AUTH-024). `parseSessionResponse` (`services/auth/parse-session-response.js`)
só escolhe os campos guardados na sessão; `sessionInactivityTimeout` e
`sessionAbsoluteTimeout` ausentes viram `null`.

`accessToken` é obrigatório. Os demais campos são opcionais no parser atual.

O app não lê os campos da confirmação de atividade, descontinuada pelo
[ADR-005](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md)
(TASK-AUTH-020): se o backend ainda os enviar, eles são ignorados.

`user.roles` é a lista de papéis do usuário. Quando o campo vem ausente, o
parser entrega uma lista vazia, para que quem lê permissões nunca precise
tratar `undefined`. Hoje a Auth API devolve `user` só com `id` e `email`, sem
`roles`, embora o contrato exija o campo. Os papéis reconhecidos pelo app hoje são
`admin`, `hr`, `manager` e `employee`. O vocabulário definitivo, com sete papéis,
está no [ADR-013 — Identidade e papéis na autenticação](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-013-identidade-e-papeis-na-autenticacao.md).

### Tratamento atual de erros de login

O título e o texto do pop-up vêm de `getLoginErrorFeedback`
(`services/http/errors.js`), pelo `status` e pelo `code`. A `message` da resposta
nunca é exibida.

| Condição | Título | Texto |
| --- | --- | --- |
| HTTP 400, 401 ou 403 | Não foi possível entrar | Confira seu e-mail e sua senha. |
| `AUTH_TEMPORARY_PASSWORD_EXPIRED` | Não foi possível entrar | Orientação para quem tem a senha temporária vencida |
| HTTP 429 | Muitas tentativas | Aguarde alguns minutos e tente novamente. |
| Timeout ou falha de rede, sem resposta | Não foi possível conectar | Verifique sua internet e tente novamente. |
| Demais falhas, como HTTP 500 e 503 | Não foi possível entrar agora | Tente novamente em alguns instantes. |

Só a primeira linha também marca os dois campos em erro. O aviso é o mesmo para
e-mail inexistente, senha errada e conta sem acesso (`RNF-SEG-07`).

## Redefinição de senha em três etapas

O app segue o [ADR-014 — Recuperação de senha com código de seis dígitos](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md)
([TASK-AUTH-033](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/frontend/task-auth-033-fluxo-de-redefinicao-de-senha-no-aplicativo.md)),
sem deep link, dentro do painel de login (`features/auth/components/AuthFlow`):

| Etapa (frame) | Fachada | Operação |
| --- | --- | --- |
| Pedido do código (AUTH 03.1) e reenvio (AUTH 03.2) | `forgotPassword({ email })` | `POST /api/v1/auth/password/forgot` com `{ email }` |
| Verificação do código (AUTH 03.2) | `verifyPasswordCode({ email, code })` | `POST /api/v1/auth/password/verify-code`, devolve `{ resetToken, expiresIn }` |
| Nova senha (AUTH 03.3) | `resetPassword({ resetToken, newPassword })` | `POST /api/v1/auth/password/reset` |

Como o app trata as respostas (`features/auth/password-reset-model.js`):

- a `message` das respostas nunca é exibida; o pedido e o reenvio aceitos mostram
  os textos fixos das seções 3.2 e 3.3 das Mensagens de Recuperação, sem o e-mail;
- só um código com exatamente seis dígitos é enviado;
- `PASSWORD_CODE_INVALID`, `PASSWORD_CODE_EXPIRED` e `PASSWORD_CODE_ALREADY_USED`
  mostram uma mensagem no campo e limpam o código; `PASSWORD_CODE_ATTEMPTS_EXCEEDED`
  volta ao pedido do código, com o e-mail preenchido;
- `PASSWORD_RESET_TOKEN_INVALID`, `PASSWORD_RESET_TOKEN_EXPIRED` e
  `PASSWORD_RESET_TOKEN_ALREADY_USED` também voltam ao pedido do código;
- `VALIDATION_ERROR` na nova senha mostra uma mensagem fixa no campo, sem o
  valor digitado nem o texto do servidor;
- 429 `AUTH_RATE_LIMIT_EXCEEDED` mostra "Muitas tentativas"; o reenvio fica
  desabilitado, com contagem, nos 60 segundos seguintes a cada pedido aceito.

A nova senha passa pela política da interface (`password-policy.js`, ADR-006),
e a nova senha e a confirmação são recusadas acima de 72 bytes em UTF-8. Os
textos de erro do código e do token, o comportamento do reenvio e a tela de
conclusão ainda não estão definidos no acervo e estão marcados como "Proposto"
no código.

## Propriedades e permissões

As telas de propriedades consomem o
[contrato de Estrutura Organizacional](https://github.com/SURA-Team/docs-sura/blob/main/docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml)
pela fachada `services/properties/properties-service.js`, que escolhe entre
`properties-service.api.js` e o mock (TASK-ORG-012). Todas as chamadas são
autenticadas.

| Fachada | Operação do contrato |
| --- | --- |
| `listProperties({ page, pageSize, search, filters, sortBy, sortOrder })` | `GET /properties?page=&pageSize=&sortBy=&sortOrder=&search=&type=&region=&status=`; só com `sortOrder`, vai `sortBy=name` |
| `getProperty(id)` | `GET /properties/{id}`, devolve `{ property, etag }` |
| `listPropertyLinkedUsers(id, { page, pageSize, search })` | `GET /properties/{id}/linked-users?page=&pageSize=&search=`, sem `sectorId` (`structures.properties.read` e `users.links.read`); devolve `{ items, pagination, pendingInvitationsCount? }` (SPEC-018) |
| `getPropertyFormOptions()` | `GET /properties/form-options` |
| `listPropertyManagers({ query, limit })` | `GET /properties/managers?query=&limit=`, devolve `{ items }` |
| `createProperty(input)` | `POST /properties` com `PropertyInput` |
| `updateProperty(id, input, { etag })` | `PUT /properties/{id}` com `PropertyUpdateInput` e `If-Match` |
| `inactivateProperty(id, { etag })` | `POST /properties/{id}/inactivate` com `If-Match`, devolve `{ property, etag, effects }` |
| `getPropertyInactivationImpact(id)` | `GET /properties/{id}/inactivation-impact`, devolve `{ blocked, code, details }` |
| `activateProperty(id, { managers }, { etag })` | `POST /properties/{id}/activate` com `{ managers }` e `If-Match`, devolve `{ property, etag }` (TASK-ORG-024; SPEC-013) |

Como o app monta os corpos (`features/properties/property-form-model.js`):

- `addressLine` é composto dos campos Logradouro, Número, Complemento e Bairro
  no formato `<logradouro>, <número>, <complemento> — <bairro>`, sem as partes
  vazias (seção 5.2.1 da especificação, TASK-ORG-025). Na edição, o texto
  gravado nesse formato volta aos campos; o que não segue o formato vai inteiro
  para Logradouro. Uma recusa em `addressLine` aponta Logradouro.

- CNPJ, CEP e telefone vão só com dígitos; a máscara é da interface;
- a UF vai em `stateCode`; a região é derivada pelo servidor;
- opcionais vazios (telefone, e-mail, observações, foto) ficam fora do corpo;
- `type` nunca vai na edição (ADR-017), e `code` e `photoUrl` nunca vão;
- a edição envia todos os dados editáveis, com só a seção aberta alterada,
  porque o `PUT /properties/{id}` substitui a propriedade inteira: o opcional
  omitido é apagado, e sem `photoFileId` a foto é removida;
- os responsáveis vão em `managers`, de 1 a 5, com `{ id, primary }`; `managerId`
  não é mais enviado, e o servidor o recusa (SPEC-013, ADR-040). Na leitura, a
  fachada usa `managers` (`services/properties/property-managers.js`) e só cai
  em `managerId` e `managerName`, obsoletos, quando a lista não vem; as telas
  não leem esses dois campos;
- cada responsável (`PropertyManager`) e cada candidato de `listPropertyManagers`
  (`Manager`) pode trazer `jobTitleName` e `linkPropertyName`, o cargo e a
  propriedade do vínculo oficial, que as listas mostram como "cargo ·
  propriedade" abaixo do nome, só com os campos que vieram (SPEC-013, research
  D10; `formatManagerLink` em `features/properties/property-presentation.js`);
- os setores da propriedade são os do seu tipo e aparecem no detalhe só para
  leitura; nenhuma tela de propriedade os altera: a alteração fica em
  Vínculos → Propriedades (TASK-ORG-018).

`apiRequest(path, { withEtag: true })` devolve `{ data, etag }`, com o header
`ETag`. Com HTTP 412 (`PRECONDITION_FAILED`) ou 428 (`PRECONDITION_REQUIRED`,
quando a leitura não trouxe `ETag`), a tela não repete o envio. Na inativação e
na reativação, ela recarrega a propriedade antes de mostrar o pop-up de conflito.
Na edição (SPEC-012, história 4), o formulário e o `ETag` ficam como estão até a
pessoa escolher no pop-up, e só então a versão atual é lida. "Ver alterações"
lista os campos que mudaram entre a versão aberta e a atual
(`describePropertyChanges`), sem consultar o histórico. "Revisar com a versão
mais nova" põe o que foi digitado sobre a versão atual e envia com o `ETag` dela
(`buildRevision`). "Descartar minhas alterações" pede confirmação e fecha a
edição. Se a leitura da versão atual falhar, a tela oferece nova tentativa, e
nada do que foi digitado se perde. Na web, o servidor precisa expor o header `ETag` por CORS
(`Access-Control-Expose-Headers`); sem isso, o app não o lê e toda edição cai
no 428. Com HTTP 403 (`FORBIDDEN`) ao abrir o detalhe ou a edição, a tela
mostra o estado de sem permissão. Com HTTP 503 (`SERVICE_UNAVAILABLE`, quando o
servidor não consegue resolver as permissões), a tela mostra o estado de erro
com a opção de tentar de novo.

A foto vai antes de salvar, pelo
[contrato de Arquivos](https://github.com/SURA-Team/docs-sura/blob/main/docs/04-contratos/openapi/arquivos.openapi.yaml)
(`services/files/files-service.api.js`): `POST /files` com `contentType`,
`sizeBytes` e `purpose: "general"`, depois o binário na `uploadUrl`, e o
`fileId` volta como `photoFileId`. O tipo vai em minúsculas e com `image/jpg`
convertido para `image/jpeg`; tipo vazio ou fora de `FileContentType` é recusado
no aparelho com `VALIDATION_ERROR`, sem chamar o `POST /files`. O contrato não fixa o método da URL
assinada; o app usa `PUT`.

O arquivo é lido antes do `POST /files` (`services/files/local-file.js`, com a
classe `File` do `expo-file-system` no Android e no iOS, e
`local-file.web.js`, com `fetch` conferindo `response.ok`, na web). O
`sizeBytes` é o tamanho dos bytes lidos, e não o informado pelo seletor; o `PUT`
leva esses mesmos bytes e o mesmo `Content-Type` declarado no `POST /files`, que
a assinatura da URL exige. Arquivo inexistente, sem acesso ou vazio recusa com
`FILE_READ_FAILED`, sem chamar o `POST /files` nem o `PUT` (TASK-ARQ-007). O
mesmo vale para o envio pelas telas de Arquivos (`sendFile`).

A `photoUrl` vale 15 minutos (ADR-015). O app não a guarda: cada leitura da
propriedade traz uma nova, e as imagens dela usam `cachePolicy="none"` no
`expo-image` (`PROPERTY_PHOTO_CACHE_POLICY`, em
`features/properties/property-images.js`), sem cache em memória nem em disco
(TASK-ORG-006).

## Permissões efetivas

`services/permissions/permissions-service.js` escolhe entre
`permissions-service.api.js` e o mock por `selectServiceImplementation`
(TASK-AUTH-040). Com os mocks desligados, `getUserGrants()` chama
`getCurrentUserPermissions` (`GET /auth/me/permissions`, autenticado, do
[contrato de Autenticação e Acessos](../../../docs/04-contratos/openapi/autenticacao-e-acessos.openapi.yaml))
e devolve `{ code, scope? }` de `data.permissions`, sem repetir o par;
`getUserPermissions()` devolve só os códigos. Os papéis da sessão não são
enviados nem usados. O HTTP 401 segue o tratamento de sessão do cliente HTTP;
403, 503, falha de rede ou resposta sem a lista rejeitam a consulta, e a tela
mostra o estado de falha de carregamento, sem conceder nenhuma permissão.

O escopo é avaliado em `useUserPermissionsState()` (`hooks/useUserPermissions.js`),
conforme a [SPEC-020](../../../specs/020-escopo-de-permissoes/spec.md) e a seção "Avaliação do escopo nas operações" do
[ADR-007 — Modelo de autorização](../../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md).
Quando alguma concessão tem escopo, o hook lê o vínculo oficial da própria
pessoa em `getMyProfile` (`GET /users/me`) e expõe `can(code, alvo)`, com o alvo
`{ propertyId, sectorId }`, as concessões em `grants` e o vínculo em `link`
(nulo quando nenhuma concessão tem escopo). A interface usa o escopo só para não oferecer a
ação; o servidor continua decidindo, e o 403 mostra o aviso de sem permissão.
Se o vínculo não puder ser lido, as concessões com escopo não valem e `hasError`
fica verdadeiro. `listPropertyManagers` envia `propertyId` na edição e na
reativação da propriedade, e não no cadastro. Com os mocks, as permissões saem da
tabela por papel de [mocks.md](mocks.md#getuserpermissions-roles-), sem rede.

As permissões são strings no
formato `dominio.recurso.acao` (`structures.properties.read`, `.create` e
`.update`; `structures.sectors.read`, `.create` e `.update`;
`structures.sectorJobTitles.update`; `structures.propertyTypeSectors.update`;
`structures.jobTitles.read`, `.create` e `.update`; `users.roles.read`,
`.create` e `.update`; `users.jobTitleRoles.update`). A interface só esconde o
que não foi concedido; recusar a operação é do servidor. Os nomes dos setores do
tipo e dos cargos do setor são os de três partes do ADR-017, do contrato e da
seção 6 da Matriz de permissões (TASK-DOC-045).

## Setores e setores do tipo de propriedade

A fachada `services/sectors/sectors-service.js` escolhe entre
`sectors-service.api.js` e o mock (TASK-ORG-006). Todas as chamadas são
autenticadas e os caminhos vão sem o prefixo, que o cliente acrescenta.

| Fachada | Operação do contrato |
| --- | --- |
| `listSectors({ page, pageSize, search, filters, sortBy, sortOrder })` | `GET /sectors?page=&pageSize=&sortBy=&sortOrder=&status=&search=&presence=&type=` |
| `getSectorPresenceRanking({ metric, limit })` | `GET /sectors/presence-ranking?metric=&limit=` |
| `exportSectorsReport({ search, filters })` | `GET /sectors/report?status=&search=&presence=&type=`, como arquivo |
| `getPropertyTypeSectors(type)` | `GET /property-types/{type}/sectors`, devolve `{ type, sectors, propertiesCount, etag }` (`propertiesCount` só na consulta, e ausente fora do alcance; SPEC-011) |
| `replacePropertyTypeSectors(type, { sectorIds }, { etag })` | `PUT /property-types/{type}/sectors` com `{ sectorIds }` e `If-Match`, devolve `{ type, sectors, etag, effects }` |
| `getPropertyTypeSectorsRemovalImpact(type, { sectorIds })` | `GET /property-types/{type}/sectors/removal-impact?sectorId=&sectorId=`, devolve `{ blocked, code, details }` |
| `getSectorFormOptions()` | `GET /sectors/form-options`, devolve `{ types }` |
| `getSector(id)` | `GET /sectors/{id}`, devolve `{ sector, etag }` |
| `createSector({ name, type })` | `POST /sectors`, sem `jobTitleIds` |
| `updateSector(id, { name, type }, { etag })` | `PUT /sectors/{id}` com `If-Match`, devolve `{ sector, etag }` |
| `inactivateSector(id, { etag })` | `POST /sectors/{id}/inactivate` com `If-Match`, devolve `{ sector, etag, effects }` |
| `getSectorInactivationImpact(id)` | `GET /sectors/{id}/inactivation-impact`, devolve `{ blocked, code, details }` |
| `activateSector(id, { etag })` | `POST /sectors/{id}/activate` com `If-Match`, devolve `{ sector, etag }` (TASK-ORG-024) |
| `getSectorJobTitles(id)` | `GET /sectors/{id}/job-titles`, devolve `{ sectorId, jobTitles, etag }`, cada cargo com `collaboratorsCount` (SPEC-011) |
| `listSectorPropertyManagement(id, { page, pageSize, search, filters })` | `GET /sectors/{id}/property-management?page=&pageSize=&search=&status=&region=`, devolve `{ items, pagination }` (SPEC-011) |
| `replaceSectorJobTitles(id, { jobTitleIds }, { etag })` | `PUT /sectors/{id}/job-titles` com `{ jobTitleIds }` e `If-Match`, devolve `{ sectorId, jobTitles, etag, effects }` |
| `getSectorJobTitlesRemovalImpact(id, { jobTitleIds })` | `GET /sectors/{id}/job-titles/removal-impact?jobTitleId=&jobTitleId=`, devolve `{ blocked, code, details }` |

As telas de setor da TASK-ORG-013 usam essas operações assim:

- a lista (`/sectors`) manda `status` pelo filtro "Situação" e abre o detalhe
  ao tocar no cartão. O filtro "Propriedade" do frame não existe no contrato: a
  tela usa `presence`, com o rótulo "Tipo de propriedade";
- o detalhe (`/sectors/[id]`) mostra as propriedades em que o setor está ativo
  com `listProperties` filtrado por cada `type` da presença, como manda a
  descrição de `getSector`. Sem `structures.properties.read`, ou com falha nessa
  consulta, o resto do detalhe aparece;
- o cadastro (`/sectors/new`) envia só `name` e `type`: o cadastro não pede
  cargos (RN-ORG-200), e `jobTitleIds` sai do contrato na TASK-DOC-043.
  `SECTOR_ALREADY_EXISTS` volta à etapa "Dados" com o campo Nome em destaque;
- a edição (`/sectors/[id]/edit`) e a inativação, no detalhe, usam o `ETag` de
  `getSector`. Com HTTP 412 ou 428, a tela recarrega o setor antes do pop-up
  "Edição em conflito". `SECTOR_HAS_LINKED_USERS` mostra o texto da seção 5.2
  das Mensagens, sem as contagens de `details`, cujo formato está pendente na
  especificação;
- o detalhe mostra os cargos do setor só para leitura, com
  `getSectorJobTitles`; a falha dessa consulta não derruba a tela. Incluir e
  retirar cargos fica em Vínculos → Setores (TASK-ORG-018);
- o detalhe tem "Gestão por unidade" (`listSectorPropertyManagement`, 10 por
  vez), com busca e filtros de situação e região. Os números que dependem do
  Serviço de Usuários seguem a regra da SPEC-011: `null` é indisponível
  ("—"), e o campo ausente, fora do alcance, não aparece.

- `presence` é uma lista (ADR-017). A tela mostra "Hotéis", "Sedes" ou "Hotéis
  e sedes", e a lista vazia, que é estado válido, como "Não vinculado a hotéis
  nem a sedes" (seção 5.1 das Mensagens de Estrutura Organizacional).
- O relatório é baixado pela requisição autenticada, com o cabeçalho
  `Authorization` e `Accept: text/csv, application/json`; nenhum token vai na
  URL e o navegador não navega até a rota. O arquivo é entregue a partir dos
  bytes recebidos (`services/files/deliver-file.js`): no Android e no iOS, pela
  folha de compartilhamento, como `text/csv` (UTI
  `public.comma-separated-values-text`); na web, por download de um `Blob`
  local. O formato (`;`, UTF-8 com BOM, rótulos em português) é do servidor
  (ADR-018); o app não converte o conteúdo.
- `replacePropertyTypeSectors` envia sempre a lista completa pretendida, e não a
  diferença, com o `ETag` da leitura em `If-Match`. Com HTTP 412, quem chamar
  deve recarregar a lista com `getPropertyTypeSectors` antes de nova tentativa.
  A tela `/links/properties/[type]` usa as duas operações. Com HTTP
  409 `SECTOR_HAS_LINKED_USERS`, o pop-up cita os setores e as 3 primeiras
  propriedades de `details`, com as contagens não zeradas, e resume as demais
  ("E mais N propriedades.").

### Consulta prévia e convites cancelados

A inativação de propriedade, setor e cargo, a retirada de setor do tipo e a de
cargo da lista do setor cancelam os convites pendentes afetados quando são
concluídas ([ADR-052](../../../docs/02-arquitetura/adrs/ADR-052-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md);
SPEC-010):

- `apiRequest(path, { withEffects: true })` acrescenta `effects` ao resultado,
  sozinho (`{ data, effects }`) ou com `withEtag` (`{ data, etag, effects }`).
  Sem o campo no envelope, é `{ cancelledInvitationsCount: 0 }`;
- as cinco ações devolvem `effects` ao lado do que já devolviam.
  `inactivateJobTitle` devolve o próprio cargo, com o campo `effects` nele;
- as cinco consultas prévias (`…InactivationImpact` e `…RemovalImpact`) têm a
  permissão da ação e devolvem `{ blocked, code, details }`, com o mesmo
  `details` do 409 da ação: as contagens que bloqueiam e, em `details.effects`,
  o que seria cancelado ou reorganizado. Sem bloqueio, `code` é `null` e
  `details` vem do mesmo jeito. Nas retiradas, os identificadores são os dos
  itens que **sairiam** da lista, de 1 a 100, e não a lista pretendida;
- nenhuma tela usa ainda as consultas prévias nem `effects`.

### Vínculos

As telas de `/links` (TASK-ORG-018) usam as operações abaixo, sempre com a
lista completa:

| Tela | Leitura | Gravação |
| --- | --- | --- |
| Propriedades → setores do tipo | `getPropertyTypeSectors` e `listSectors` | `replacePropertyTypeSectors`, com `If-Match` |
| Setores → cargos do setor | `getSector`, `getSectorJobTitles` e `listJobTitles` | `replaceSectorJobTitles`, com `If-Match` |
| Cargos → perfis e cargo superior | `getJobTitle`, `listJobTitles` (também com `descendantOf`, para quem edita o cargo superior), `getJobTitleRoles` e `listRoles` | `replaceJobTitleRoles` e `updateJobTitleParent`, separadamente |
| Perfis → permissões | `getRole` e `listPermissions` | `replaceRolePermissions` |

- HTTP 412 ou 428 nos setores do tipo e nos cargos do setor: nada foi salvo, a
  seleção fica na tela com o aviso "Esta lista foi alterada", e "Salvar
  alterações" vira "Atualizar e revisar", que lê a lista e o `ETag` atuais; o
  app não repete o envio.
- `SECTOR_HAS_LINKED_USERS` e `JOB_TITLE_HAS_LINKED_USERS` listam as
  propriedades ou os cargos de `details`, com as contagens de usuários ativos,
  e só "Entendi" (DEC-033 q5). Os convites pendentes não impedem: o pop-up diz
  que eles serão cancelados, sem usar a quantidade de `details.effects`.
  Esse formato de `details` é o do contrato; no modo API, depende do `org-api`
  da SPEC-010. `SECTOR_ALREADY_INACTIVE` abre o pop-up "Este setor está
  inativo", e o HTTP 400 aparece acima da seleção.
- `replaceSectorJobTitles` com `jobTitleIds: []` só é enviado depois da
  confirmação "O setor vai ficar sem cargos" (DEC-064 q2).
- O campo "Cargo superior" não oferece o próprio cargo nem os cargos abaixo
  dele, lidos de `listJobTitles` com `descendantOf` (TASK-ORG-067).
- `JOB_TITLE_HIERARCHY_CYCLE` e o `VALIDATION_ERROR` em `parentJobTitleId`
  aparecem no campo "Cargo superior". O ciclo só ocorre se a árvore mudar depois
  que a tela carregou: a escolha fica no campo, com a mensagem, e o salvar fica
  desabilitado até outra escolha (SPEC-008, FR-011).
- `FORBIDDEN` na gravação abre "Sem permissão para esta ação", sem o nome da
  permissão (ADR-019). Nos setores do tipo, nos cargos do setor e no cargo
  superior, o HTTP 503 e a falta de resposta mostram um aviso com "Tentar
  novamente", que repete a gravação; as demais falhas, o erro de gravação da
  seleção. Nada é dado como salvo.
- O aviso de administrador único usa `listUsers` com `role=admin` e
  `status=active` (`pagination.totalItems` igual a 1). Se a consulta falha, o
  topo da tela mostra "Não foi possível verificar os administradores.", com
  "Tentar novamente", que repete só essa consulta (SPEC-020, FR-021; desenho
  decidido na DEC-019).

## Usuários

`services/users/users-service.js` consome o contrato de Usuários, sob o mesmo
prefixo `/api/v1`. O contexto de quem pergunta (`{ roles, userId }`) só serve
ao mock: o servidor deriva papéis e identidade do access token.

| Fachada | Operação do contrato |
| --- | --- |
| `listUsers({ page, pageSize, search, filters, sortBy, sortOrder })` | `GET /users?page=&pageSize=&search=&status=&role=&propertyId=&sectorId=&jobTitleId=&createdFrom=&createdTo=&sortBy=&sortOrder=` (`users.users.read`); `status=pendingInvitation` reúne `invited` e `invitation_expired` |
| `getUser(id)` | `GET /users/{id}` (`users.users.read`); sem `users.personalData.read`, o CPF, o e-mail e o telefone de outra pessoa vêm em `maskedCpf`, `maskedEmail` e `maskedPhone`, como em `listUsers` e `inactivateUser` (ADR-055) |
| `inactivateUser(id, { reason, primaryManagers? })` | `POST /users/{id}/inactivate` com `InactivationInput` (`users.users.inactivate`); 409 `USER_IS_LAST_PROPERTY_MANAGER` (com `details.properties`, para o nome da propriedade) ou `USER_IS_PRIMARY_PROPERTY_MANAGER` (com `details.properties[].remainingManagers`, que podem trazer `jobTitleName` e `linkPropertyName`). O primeiro envio vai sem `primaryManagers`; com o 409 do principal, a tela mostra a escolha do novo principal e reenvia com ela (SPEC-013, research D10 a D12) |
| `transferUser(id, { propertyId, sectorId, jobTitleId, roles?, primaryManagers?, expectedLink? })` | `POST /users/{id}/transfer` com `TransferInput` (`users.users.transfer`); `roles` só quando o cargo muda (TASK-USER-018); devolve `{ user, warnings }`, com `warnings` do nível de topo do envelope, lido por `apiRequest(path, { withWarnings: true })`, e os mesmos 409 da inativação (SPEC-013) |
| `reactivateUser(id, { officialLink }, idempotencyKey)` | `POST /users/{id}/reactivate` com `ReactivationInput` e o cabeçalho `Idempotency-Key` (`users.users.reactivate`); devolve `{ id, name, status, officialLink, reactivatedAt }`, sem dados pessoais; `status` é `active` ou, sem o autocadastro concluído, `registration_pending`, sem `name` (SPEC-016, ADR-056) |
| `inviteUser(input)` | `POST /users/invitations` com `InvitationInput` (`users.invitations.create`) |
| `listInvitations({ page, pageSize, status })` | `GET /users/invitations?page=&pageSize=&status=` (`users.invitations.create`) |
| `resendInvitation(id)` | `POST /users/{id}/invitation/resend`, sem corpo |
| `cancelInvitation(id)` | `POST /users/{id}/invitation/cancel`, sem corpo |

Divergências conhecidas:

- `getUserFilterOptions` (`GET /users/filter-options`), `getInvitationOptions`
  (`GET /users/invitation-options`) e `getUserTransferOptions`
  (`GET /users/{id}/transfer-options`) existem no contrato desde a SPEC-019. A
  API e o mock passam pelo mesmo adaptador, `services/users/structure-options.js`,
  e cada tela faz uma só chamada de opções, sem as listagens de Estrutura
  Organizacional. O filtro recebe também a árvore (`tree`), com que restringe
  setor e cargo ao que está acima deles (USR 19.02). O escopo do convite (seção 5.1 da Especificação de
  UX/UI — Usuários) vem de `resolveInvitationScope`
  (`features/users/invitation-scope.js`), pelas concessões de
  `users.invitations.create` e pelo vínculo da própria pessoa; um `scope`
  preenchido nas opções prevalece. A tela trava a propriedade e o setor fora do
  alcance, e o servidor continua recusando com `FORBIDDEN` (SPEC-015, D6).
- Por isso, no modo real, o convite e os filtros também dependem de
  `structures.properties.read`, `structures.sectors.read` e, nos filtros,
  `structures.jobTitles.read`, além das permissões de Usuários. A tela de
  convite só mostra "Sem permissão para esta ação" sem
  `users.invitations.create`; um `FORBIDDEN` das opções vira o erro de
  carregamento do formulário. Nos filtros, a listagem recusada com `FORBIDDEN`
  vem sem a chave, e o painel não mostra aquele filtro; com outra falha, ele
  fica só com "Todos". Falta decidir se todo perfil que
  convida ou consulta usuários tem essas leituras.
- `getTransferOptions(userId)` chama `GET /users/{id}/transfer-options`
  (`getUserTransferOptions`) numa só requisição e devolve, pelo adaptador,
  `{ scope, properties, current }`: o escopo que trava a propriedade (e o setor,
  no escopo `sector`), os destinos no alcance, só com cargos inferiores ao de
  quem transfere quando há escopo (ADR-030), e o vínculo atual. O 403 dessa
  leitura abre o pop-up de sem permissão ao abrir a tela (SPEC-019, T044).
  Ela também exige `structures.jobTitles.read` no servidor, por causa da trava
  do cargo inferior (achado A2 do teste manual da SPEC-019).
- `getReactivationOptions` não tem operação própria no contrato: chama
  `GET /users/filter-options` (`getUserFilterOptions`), que devolve a estrutura
  ativa inteira a quem tem `users.users.read` sem escopo, exigida de quem reativa
  (ADR-056). A de transferência recusa o usuário inativo, e a do convite pede
  `users.invitations.create` (SPEC-016, research D10). O envio ainda depende de
  `structures.properties.read` e `structures.sectors.read`, que o servidor confere.
- O 409 `USER_EMAIL_BELONGS_TO_INACTIVE_USER` do convite não traz o id do usuário
  inativo. Com `users.users.reactivate` e `users.users.read` sem escopo, o app o
  procura com `listUsers` (`status=inactive`, `search` igual ao e-mail e
  `pageSize=10`) e só mostra "Reativar usuário" quando um item tem o mesmo
  `email`, que só vem para quem tem `users.personalData.read` (SPEC-016, research
  D9).
- A transferência usa `listRoles` e `getJobTitleRoles` para os perfis do novo
  cargo, que exigem `users.roles.read`. O que fazer sem essa permissão está
  PENDENTE na seção 12.3 da Especificação de UX/UI — Usuários; até a
  definição, "Transferir usuário" só aparece com `users.users.transfer` e
  `users.roles.read`.
  `getUserRoles` está `APROVADO_NAO_IMPLEMENTADO` no backend: sem saber se o
  usuário tem o `admin`, a tela nunca envia a lista de perfis vazia, embora o
  contrato a aceite para quem tem o `admin`.
- Abrir o convite faz uma chamada `getPropertyTypeSectors` por tipo de
  propriedade e uma `getSectorJobTitles` por setor, em paralelo, o que pesa em
  rede móvel e no limite de requisições. Fica junto da pendência das operações
  que faltam no contrato.
- `getMyProfile`, `completeMyRegistration` e `lookupAddressByPostalCode`
  chamam `/users/me`, `/users/me/registration` e `/users/address-lookup` no
  modo real (TASK-USER-022). O endereço da propriedade usa a mesma consulta
  (TASK-ORG-025); `ADDRESS_NOT_FOUND`, falha de conexão e 503 levam ao
  preenchimento manual (ADR-027). `uploadProfilePhoto` envia a foto ao Serviço de
  Arquivos com `purpose: "profilePhoto"` (ADR-015) e devolve
  `verification: "pending"`, porque a verificação do ADR-023 é assíncrona. Tipo
  fora do ADR-015 é recusado antes do `createFile`, com `VALIDATION_ERROR` em
  `contentType`.
- Na SPEC-017, o autocadastro lê da resposta de `completeMyRegistration`:
  - `details.fields` no `VALIDATION_ERROR`, com todos os campos recusados;
    `details.field` e `details.reason` continuam se referindo ao primeiro;
  - `VALIDATION_ERROR` em `photoFileId` quando a foto já foi reprovada na
    verificação;
  - 429 `USER_CPF_ATTEMPTS_EXCEEDED` (ADR-057), com o `Retry-After` guardado
    pelo `apiRequest` em `retryAfterSeconds`. Outro 429 é tratado como falha
    genérica.
- `getMyProfile`, `completeMyRegistration` e `updateMyProfile` trazem
  `photoStatus` (`approved`, `verifying` ou `rejected`) quando há foto; o campo
  vem omitido quando o Serviço de Arquivos não responde. O `rejected` abre o
  aviso de foto recusada depois da conclusão, e a foto nova vai por
  `updateMyProfile` com o `photoFileId`.
- O nome de quem entrou, no menu e em "Eu (lembrete)" (`useMyName`), vem do
  `getMyProfile` lido na abertura do acesso (`resolveAccessStage`). Fica só na memória,
  preso ao id da pessoa. Se faltar, o perfil é consultado mais uma vez; sem o nome, as
  telas usam o texto de reserva.

Na reativação, a chave nasce na confirmação e vale até uma edição: "Tentar
novamente" repete o mesmo envio. Só `IDEMPOTENCY_KEY_REUSED` gera outra chave sem
edição. Cada recusa (SPEC-016, research D11):

| Resposta | Tela de reativação |
| --- | --- |
| 400 `VALIDATION_ERROR` com `details.field` (`propertyId`, `sectorId` ou `jobTitleId`) e 409 `JOB_TITLE_WITHOUT_ROLES` | Mensagem junto ao campo |
| 409 `USER_INVALID_STATE` | Pop-up "Este usuário já está ativo", que volta ao detalhe |
| 403 `FORBIDDEN` | Pop-up "Ação não disponível", e as permissões são consultadas de novo |
| 404 `USER_NOT_FOUND` | O estado "Usuário não encontrado" do detalhe |
| 409 `IDEMPOTENCY_KEY_REUSED`, 503 e as demais | Pop-up "Não foi possível concluir agora", com "Tentar novamente" |
| Sem conexão ou tempo esgotado | Faixa acima do formulário, com "Tentar novamente" |

## Cargos

`services/job-titles/job-titles-service.js` consome o catálogo de cargos
(ADR-020). O cargo é `jobTitle`; `role` designa só o papel de autorização
(`user.roles`).

| Fachada | Operação do contrato |
| --- | --- |
| `listJobTitles({ page, pageSize, search, status, sectorType, descendantOf, sortBy, sortOrder })` | `GET /job-titles?page=&pageSize=&sortBy=&sortOrder=&descendantOf=&status=&search=&sectorType=` |
| `getJobTitle(id)` | `GET /job-titles/{id}` |
| `createJobTitle({ name, description? })` | `POST /job-titles` |
| `updateJobTitle(id, { name, description? })` | `PUT /job-titles/{id}`, sem `If-Match` |
| `updateJobTitleParent(id, { parentJobTitleId })` | `PUT /job-titles/{id}/parent`, com `parentJobTitleId` ou `null` |
| `inactivateJobTitle(id)` | `POST /job-titles/{id}/inactivate`, sem `If-Match`; devolve o cargo com `effects` |
| `getJobTitleInactivationImpact(id)` | `GET /job-titles/{id}/inactivation-impact`, devolve `{ blocked, code, details }` |
| `activateJobTitle(id)` | `POST /job-titles/{id}/activate`, sem corpo e sem `If-Match` (TASK-ORG-024) |

As telas de `/job-titles` (TASK-ORG-013) usam a busca por trecho do nome e o
filtro `status`. A edição e a inativação de cargo não têm controle otimista
(TASK-DOC-042), por isso não há conflito de edição. O `JobTitleInput` só aceita
`name` e `description`: o cargo superior tem rota própria,
`PUT /job-titles/{id}/parent` (`updateJobTitleParent`, ADR-030), usada só em
Vínculos → Cargos (TASK-ORG-018). A reativação (`activateJobTitle`) fica no detalhe do cargo (TASK-ORG-024);
`deleteJobTitle` não é consumido: a tela não exclui cargo no MVP.

### Perfis do cargo

`services/job-title-roles/job-title-roles-service.js` consome as operações de
perfis do contrato de Usuários (ADR-030), sob o mesmo prefixo `/api/v1`:

| Fachada | Operação do contrato |
| --- | --- |
| `listRoles({ page, pageSize })` | `GET /roles?page=&pageSize=` (`users.roles.read`) |
| `getRole(code)` | `GET /roles/{code}` (`users.roles.read`) |
| `listPermissions({ service? })` | `GET /permissions?service=` (`users.roles.read`) |
| `replaceRolePermissions(code, { permissions })` | `PUT /roles/{code}/permissions` com `{ permissions }` (`users.roles.update`) |
| `getJobTitleRoles(jobTitleId)` | `GET /job-title-roles/{jobTitleId}` |
| `replaceJobTitleRoles(jobTitleId, { roles })` | `PUT /job-title-roles/{jobTitleId}` com `{ roles }` (`users.jobTitleRoles.update`) |

O cadastro de cargo (`/job-titles/new`) grava em duas etapas: `createJobTitle`
e, em seguida, `replaceJobTitleRoles` com o perfil escolhido, numa lista de um
item. A tela oferece os perfis de `listRoles` sem os protegidos, como o `admin`,
para escolher um só, e não avança sem ele. Exige `structures.jobTitles.create`, `users.roles.read` e
`users.jobTitleRoles.update`. Se a segunda etapa falhar, o cargo já existe e
fica sem perfil: a tela não volta ao formulário, que o criaria de novo, e mostra
"Perfis não gravados" (seção 6.3 do Conteúdo e Mensagens — Vínculos), com "Ir
para Vínculos", que abre os perfis do cargo em Vínculos → Cargos. A edição do
cargo não oferece perfis.

### Transferência de colaboradores em lote (SPEC-018)

Não há operação em lote: o app chama `transferUser` uma vez por colaborador, em
sequência (`features/properties/collaborator-transfer-batch.js`). Cada corpo leva
a propriedade de destino, o setor e o cargo atuais e `expectedLink`, o vínculo
mostrado na lista; nunca leva `roles` nem `primaryManagers`.

- HTTP 400, 403, 404 e 409 recusam só aquele colaborador, e o lote segue. O
  motivo mostrado vem de `collaborator-transfer-reasons.js`; o código do servidor
  não aparece, e o que o app não conhece tem um texto próprio.
- Sem resposta, HTTP 429 ou 5xx param o lote. Quem ficou sem resposta pode já ter
  sido transferido.
- "Tentar novamente" envia só os recusados e os não processados. Nela,
  `TRANSFER_SAME_DESTINATION` de quem tinha ficado sem resposta conta como
  transferido; no primeiro envio, é recusa. Nada é repetido sem o toque.
- `warnings` com `PROPERTY_MANAGERS_LIMIT_REACHED` é um aviso abaixo do nome, e
  não uma recusa.
- `pendingInvitationsCount`, de `listPropertyLinkedUsers`, só vem na primeira
  página sem busca e pode faltar: sem ele, ou com zero, o bloco de convites não
  aparece.

### Setor na propriedade (SPEC-009)

`src/services/property-sectors/property-sectors-service.js` escolhe entre a API
real e o mock por `selectServiceImplementation`, como as outras fachadas. As
telas do detalhe do setor (PROP 09.03 a 09.13, com "Ver todos" em PROP 09.05 e
09.42 a 09.47) e da troca dos responsáveis (PROP 09.14 a 09.29 e 09.48) usam:

| Função | Operação do contrato |
| --- | --- |
| `getPropertySector(propertyId, sectorId)` | `GET /properties/{id}/sectors/{sectorId}`, com o `ETag` da lista de responsáveis em `etag` (`structures.properties.read`) |
| `getPropertySectorManagers(propertyId, sectorId)` | `GET /properties/{id}/sectors/{sectorId}/managers`, para reler a lista depois do HTTP 412 |
| `replacePropertySectorManagers(propertyId, sectorId, { managers }, { etag })` | `PUT /properties/{id}/sectors/{sectorId}/managers` com `{ managers: [{ userId, primary }] }` e `If-Match` (`structures.propertySectorManagers.update`) |
| `listPropertySectorCollaborators(propertyId, sectorId, { page, pageSize, search })` | `GET /properties/{id}/linked-users` com `sectorId`, `page`, `pageSize` e `search` |

O detalhe do setor não traz a situação da propriedade. Como só a propriedade
inativa fica sem principal (RN-ORG-21 e RN-ORG-34), a tela a trata como inativa
quando não há responsável próprio nem `reference.manager`: mostra "Sem
responsável" e esconde "Editar" (DEC-057, q8). A recusa de
`listPropertySectorCollaborators` com HTTP 403 (sem `users.links.read`, DEC-059)
vira a mensagem de sem permissão na lista do detalhe (DEC-057, q9).

O nome da propriedade não vem no detalhe do setor: o detalhe da propriedade o
passa na rota (`propertyName`), e quem chega direto lê a propriedade; o "Ver
todos" recebe também o nome do setor (`sectorName`). Na troca, a tela trata o
400 pelo `details.field` (a pessoa recusada, PROP 09.20), o 412 e o 428 com o
pop-up "Esta lista foi alterada" e "Atualizar a tela", o 403 e o 409
`PROPERTY_ALREADY_INACTIVE` com pop-up, o 503 com o aviso na tela, e o 404 com
o estado de não encontrado e "Voltar à propriedade". O contrato não traz o cargo
dos responsáveis do setor (`PropertySectorManager`), e o detalhe os mostra só
com o nome. No detalhe da propriedade, os setores
com `linkStatus` igual a `withoutCollaborators` ficam ocultos; sem o campo,
todos aparecem.

### Histórico da estrutura (SPEC-012)

`src/services/history/history-service.js` escolhe entre a API real e o mock. As
quatro consultas exigem `structures.history.read` e recebem
`{ page, pageSize, occurredFrom, occurredTo, actions }`:

| Função | Operação do contrato |
| --- | --- |
| `listPropertyHistory(propertyId, query)` | `GET /properties/{id}/history` |
| `listSectorHistory(sectorId, query)` | `GET /sectors/{id}/history` |
| `listJobTitleHistory(jobTitleId, query)` | `GET /job-titles/{id}/history` |
| `listPropertySectorHistory(propertyId, sectorId, query)` | `GET /properties/{id}/sectors/{sectorId}/history` |
| `exportPropertySectorHistory(propertyId, sectorId, { occurredFrom, occurredTo, actions })` | `GET /properties/{id}/sectors/{sectorId}/history/export`, baixado como arquivo e entregue com `deliverFile` (ADR-018) |

Cada tipo de evento vai em um `action` repetido na query. O período digitado
vira o primeiro instante do dia inicial e o último do dia final, no fuso do
aparelho, e segue em UTC; período inválido não gera consulta. A tela não mostra
código: ação, campo ou origem que o aplicativo não conhece recebe um texto
neutro, e o nome nulo do autor aparece como "Nome indisponível no momento". O
HTTP 400 da exportação com `details.reason` igual a `export_limit_exceeded` pede
um período menor. O 403 mostra o estado de sem permissão, o 404, o de não
encontrado, e o 503 e o tempo esgotado, o de indisponível.

A rota recebe o nome do registro (`name`, ou `propertyName` e `sectorName` no
setor na propriedade) para o subtítulo, e quem chega direto o lê no registro.
Sem a permissão, nenhuma consulta é feita; com a permissão de escopo
`property`, só a própria propriedade e os setores dela abrem. O acesso
"Histórico do setor nesta propriedade" só aparece com a permissão.

O bloco "Histórico recente" do detalhe da propriedade usa o campo `history` de
`getProperty`, com até 5 itens, sem outra consulta. Só `getProperty` traz o campo:
depois de inativar ou reativar, o detalhe é recarregado. Com a permissão e o
campo ausente, o bloco mostra o erro, e "Tentar novamente" recarrega o detalhe.
Sem a permissão naquela propriedade, o bloco não aparece.

## Arquivos

`src/services/files/files-service.js` consome o
[contrato de Arquivos](https://github.com/SURA-Team/docs-sura/blob/main/docs/04-contratos/openapi/arquivos.openapi.yaml)
pela API real ou pelo mock, como a autenticação. As telas são da
[TASK-ARQ-005](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/frontend/task-arq-005-telas-de-arquivos.md).
Todas as chamadas são autenticadas.

| Função | Operação | Uso |
| --- | --- | --- |
| `searchFiles` | `GET /files` (`searchFiles`) | Lista e busca. O app envia `page`, `pageSize` (10 na lista e 1 na contagem do painel de filtros), `search`, `contentType`, `uploadedById`, `uploadedFrom`, `uploadedTo`, `sortBy` e `sortOrder`. A lista abre em `uploadedAt` decrescente (TASK-ARQ-008) |
| `getFile` | `GET /files/{fileId}` (`getFile`) | Detalhe da pré-visualização e acompanhamento da verificação |
| `getFilePreviewUrl` | `GET /files/{fileId}/preview-url` (`getFilePreviewUrl`) | Acesso de leitura da pré-visualização |
| `downloadFileBytes` | `GET` na URL de leitura, fora da API | Conteúdo do PDF baixado para a memória, para o visualizador |
| `sendFile` | `POST /files` (`createFile`), envio do binário à `uploadUrl` e `POST /files/{fileId}/upload-completion` (`completeFileUpload`) | Envio em três chamadas da SPEC-001: a verificação só começa com a confirmação |
| `getFileUploadPolicy` | `GET /files/upload-policy` (`getFileUploadPolicy`) | Tipos e limites aceitos em cada finalidade, guardados durante a sessão |
| `completeFileUpload` | `POST /files/{fileId}/upload-completion` (`completeFileUpload`) | Confirmação do envio, também usada por `uploadImage` |
| `renewFileUploadUrl` | `POST /files/{fileId}/upload-url` (`renewFileUploadUrl`) | Nova URL de escrita para o mesmo registro, numa nova tentativa |
| `getFileUploaderOptions` | `GET /files/uploaders` (`getFileUploaderOptions`) | Quem enviou, para o filtro "Responsável pelo envio", percorrendo as páginas de 100 |
| `getFileReadUrls` | `POST /files/read-urls` (`getFileReadUrls`) | URLs de leitura em lote, só dos arquivos liberados |

Comportamento do app:

- **Envio.** `sendFile` cria o registro com `name`, `contentType`, `sizeBytes` e,
  se informado, `purpose`; envia o binário direto ao armazenamento com `PUT` e o
  `Content-Type` declarado, sem o access token; e confirma o envio com
  `completeFileUpload`, que dá início à verificação (SPEC-001). O binário vai
  por `services/files/upload-binary.js` (o `File.createUploadTask` do
  `expo-file-system`, direto do disco) ou, na web, por `upload-binary.web.js`
  (`XMLHttpRequest`), com o andamento em bytes em `onProgress` e o cancelamento
  por `signal`. Um envio parado por 60 s sem andamento vira `REQUEST_TIMEOUT`.
  Numa falha, o erro leva `pendingUpload`, e a nova tentativa reaproveita o
  registro: primeiro tenta confirmar, porque o conteúdo pode ter chegado sem a
  resposta (resposta 5xx ou sem resposta); com `FILE_CONTENT_NOT_RECEIVED`,
  reenvia pela mesma URL enquanto ela vale ou pede outra com `renewFileUploadUrl`.
  Só cria outro registro quando o anterior não aceita mais envio (404, 403 ou
  `FILE_UPLOAD_CLOSED`). O cancelamento é conferido antes de cada chamada. O app
  confere tipo e tamanho pela política de envio (`getFileUploadPolicy`; sem
  resposta, só imagens) antes de enviar, e o servidor confere de novo.
- **Verificação.** Depois do envio, a tela consulta `getFile` a cada 5 s
  enquanto a situação for `quarantined`, até o prazo de 15 minutos do ADR-023
  mais uma margem. Nada é mostrado como liberado antes de `released`. A
  consulta para quando a tela sai.
- **Período.** "De" vira o início do dia local; "Até" vira o início do dia
  seguinte, porque o contrato trata `uploadedTo` como exclusivo.
- **Leitura.** A URL de `getFilePreviewUrl` fica só em memória e é descartada em
  `expiresAt`, nunca depois de 15 minutos da resposta (ADR-015). A imagem é
  carregada com `cachePolicy="none"`. Só imagem e PDF têm pré-visualização
  (SPEC-001, FR-018); para os outros tipos a tela não pede a URL.
- **PDF.** `downloadFileBytes` baixa o conteúdo pela URL de leitura com
  `cache: "no-store"` e sem credenciais, direto para a memória, com prazo de
  120 s. O visualizador (`features/files/components/PdfPreview`) é uma página
  local com o PDF.js, gerada por `npm run build:pdf-viewer` em
  `assets/pdf-viewer/viewer.html`: no Android e no iOS, dentro da
  `react-native-webview`, sem cache e sem navegação, recebendo os bytes em partes
  de 768 KB; na web, num `iframe` com `sandbox="allow-scripts"`, recebendo os
  bytes transferidos por `postMessage`. A página não acessa a rede (política de
  conteúdo `default-src 'none'`) e não tem barra nem "baixar" (FR-019). Os bytes
  saem da memória do app ao serem entregues ou quando a tela sai, como ao
  expirar o acesso.
- **URLs em lote.** `useFileReadUrls` pede `getFileReadUrls` uma vez por página
  carregada, só com os arquivos novos e em lotes de até 100; pede de novo 1
  minuto antes de `expiresAt`; e, sem resposta, tira a URL em `expiresAt`. O
  arquivo que o servidor não devolve, como a foto sem vínculo vigente, não é
  pedido de novo (ADR-049).
- **Recusas.** `FORBIDDEN` vira os estados de sem permissão (o envio usa o
  pop-up "Sem permissão para enviar"); `FILE_IN_QUARANTINE` e `quarantined`, o
  estado em verificação; `FILE_NOT_FOUND` e `removed`, "Arquivo indisponível";
  `VALIDATION_ERROR` em `contentType` ou `sizeBytes` volta à etapa Arquivo, e em
  `name`, à etapa Detalhes.
- **Responsável pelo envio.** `getFile` e `searchFiles` devolvem
  `uploadedByName`, resolvido pelo Serviço de Arquivos na consulta de usuários
  em lote (SPEC-001, FR-020). O cartão da lista mostra "Enviado por <nome> ·
  <data>" e o bloco "Informações" da pré-visualização, a linha "Enviado por";
  sem o nome, o cartão mostra só "Enviado em <data>" e a linha não aparece. O
  filtro lista as pessoas de `getFileUploaderOptions` em ordem alfabética,
  deixando de fora quem vem sem nome.
- **Tamanho.** `getFile` e `searchFiles` devolvem `sizeBytes`, opcional. O
  bloco "Informações" da pré-visualização mostra a linha "Tamanho", depois de
  "Tipo", com `formatFileSize` ("2,4 MB"); sem o campo, a linha não aparece.

### Pastas (SPEC-002)

`src/services/files/folders-service.js` consome as 15 operações de pasta do
[contrato de Arquivos](../../../docs/04-contratos/openapi/arquivos.openapi.yaml)
(tag `Pastas`), pela API real ou pelo mock, com o mesmo nome de função de cada
operação (`listFolders`, `createFolder`, `getFolder`, `renameFolder`,
`deleteFolder`, `getFolderAccess`, `createFolderGrant`, `deleteFolderGrant`,
`getFolderGrantOptions`, `openFolderEmergencyAccess`, `getFolderEmergencyAccess`,
`getFileAccess`, `setFileAccessMode`, `createFileGrant` e `deleteFileGrant`). As
regras ficam no
[ADR-054](../../../docs/02-arquitetura/adrs/ADR-054-modelo-de-acesso-as-pastas-de-arquivos.md)
e na [SPEC-002](../../../specs/002-acesso-por-pastas/spec.md); o app só mostra o
que o servidor decide.

- **Arquivos da pasta.** O conteúdo da pasta usa `searchFiles` com `folderId`, e
  "Arquivos fora de pastas" usa `withoutFolder`. O envio iniciado dentro de uma
  pasta manda o `folderId` no `createFile`; o iniciado na raiz não manda.
- **O que a tela oferece.** "Nova pasta" na raiz só aparece com `canCreateFolder`
  de `listFolders`; "Quem pode acessar" só é editável com `canManageAccess`. A
  tela de conceder usa `getFolderGrantOptions` para os perfis e as unidades e o
  `listUsers` de Usuários para escolher a pessoa.
- **Gravação do acesso.** "Salvar acesso" manda as retiradas e depois as
  concessões, uma por vez, e para no primeiro erro; o que falta continua na tela
  para "Tentar novamente". `ACCESS_GRANT_ALREADY_EXISTS` conta como feito. O
  acesso por pessoa e a troca do arquivo entre seguir a pasta e ter acesso
  próprio são gravados na hora.
- **Recusas.** `FOLDER_ACCESS_DENIED` vira "Você não tem acesso a esta pasta" e,
  para o `admin`, a opção de abrir o acesso de emergência;
  `FOLDER_NAME_ALREADY_EXISTS`, a mensagem do ARQ 02.11 no campo;
  `FOLDER_NOT_EMPTY`, o ARQ 02.14; `EMERGENCY_ACCESS_ALREADY_OPEN` leva à pasta,
  porque o acesso já está aberto.
- **Acesso de emergência.** O fim vem de `viewerAccess.emergencyAccess.expiresAt`
  em `getFolder`; a tela confere a cada 30 s e, no fim, mostra o ARQ 02.41.

## Chat

`src/services/chat/chat-service.js` consome as 18 operações públicas do
[Contrato OpenAPI de Chat](../../../docs/04-contratos/openapi/chat.openapi.yaml)
(SPEC-022, SPEC-024 e SPEC-032) pela API real ou pelo mock. Todas as chamadas são autenticadas. A
operação interna `syncChatMember` é do Serviço de Usuários e não existe no app.

| Função | Operação |
| --- | --- |
| `listConversations` | `GET /chat/conversations`, com `cursor` e `limit` (padrão 30) |
| `getConversation` | `GET /chat/conversations/{conversationId}` |
| `openDirectConversation` | `POST /chat/direct-conversations` |
| `createGroup` | `POST /chat/groups` |
| `createChannel` | `POST /chat/channels` |
| `listConversationParticipants` | `GET /chat/conversations/{conversationId}/participants`, com `page` e `pageSize` (padrão 20) |
| `addConversationParticipants` | `POST /chat/conversations/{conversationId}/participants` |
| `updateConversationParticipant` | `PATCH /chat/conversations/{conversationId}/participants/{userId}` |
| `removeConversationParticipant` | `DELETE /chat/conversations/{conversationId}/participants/{userId}` |
| `leaveConversation` | `POST /chat/conversations/{conversationId}/leave`, com corpo só quando há `newOwnerId` |
| `listConversationHistory` | `GET /chat/conversations/{conversationId}/history`, com `cursor` e `limit` |
| `searchChatDirectory` | `GET /chat/directory`, com `search` (sem espaços nas pontas; vazio não vai), `page` e `pageSize` |
| `sendMessage` | `POST /chat/conversations/{conversationId}/messages`, com `clientMessageId` (UUID do `expo-crypto`) e `body` como foi escrito; `linkPreviewId` só quando há prévia pronta e não removida (SPEC-032); com anexo (SPEC-029), `kind` (`image`, `document` ou `audio`) e `attachments` (`fileId` e, no áudio, `durationSeconds`), e `body` só como legenda da imagem |
| `getMessageAttachmentUrl` | `GET /chat/conversations/{conversationId}/messages/{messageId}/attachments/{attachmentId}/url` (SPEC-029); a URL de 15 minutos fica só na memória e é pedida de novo quando vence (`useAttachmentUrl`) |
| `listConversationMessages` | `GET /chat/conversations/{conversationId}/messages`, com no máximo um entre `afterSeq`, `beforeSeq` e `aroundSeq`, e `limit` (padrão 50); lê `hasMoreBefore` e `hasMoreAfter` (SPEC-026) |
| `markConversationRead` | `POST /chat/conversations/{conversationId}/read`, com `lastReadSeq` |
| `createRealtimeTicket` | `POST /chat/realtime/tickets` |
| `createLinkPreview` | `POST /chat/link-previews`, com `url` (o primeiro link do texto); devolve `{ status, url, preview?, expiresAt? }`, sempre HTTP 200 |
| `loadLinkPreviewImage` | `GET /chat/link-previews/{linkPreviewId}/image` (`getLinkPreviewImage`); no Android e no iOS, o `expo-image` busca a rota com o cabeçalho `Authorization` e `cachePolicy: memory`; no web, o cliente HTTP busca a imagem e a mostra por `URL.createObjectURL`, liberado por `release` |
| `editMessage` | `PATCH /chat/conversations/{conversationId}/messages/{messageId}`, com `body` (SPEC-031) |
| `deleteMessage` | `DELETE /chat/conversations/{conversationId}/messages/{messageId}` (SPEC-031) |

As operações sem corpo de resposta (HTTP 204) devolvem `null`. Os erros chegam
como `ApiRequestError`, com o `code` do contrato (`CONVERSATION_*`, listados em
`CHAT_ERROR_CODES` de `chat-types.js`). As telas decidem o que mostrar por
`viewer` (`canPublish`, `canManageParticipants`, `canLeave` e `role`) e
`readOnly`, e a opção de criar canal, por `chat.channels.create` em
`getCurrentUserPermissions`; as regras ficam no servidor.

Quem usa cada operação:

| Tela | Operações |
| --- | --- |
| Lista de conversas | `listConversations`; na busca, `listConversations` com `limit` de 100 até a última página, para achar pelo nome também as conversas ainda não carregadas, `searchChatDirectory` e, ao tocar em um colega, as mesmas de "Nova conversa" |
| Nova conversa | `searchChatDirectory` (sem `search`, as sugestões) e `openDirectConversation`; ao tocar em quem vem com `contactRestricted`, no lugar dela, `listConversations` até a última página e `listConversationRequests` nas duas pastas, com o nome da pessoa em `search` |
| Criar grupo ou canal | `searchChatDirectory`, `createGroup` e `createChannel` |
| Lista de conversas, pela conexão em tempo real | `getConversation`, para a conversa que recebe mensagem e ainda não está na lista; `listConversations` de novo quando a conexão volta |
| Conversa | `getConversation` e, no grupo e no canal manual, `listConversationHistory` (só a primeira página, para os avisos de criação, de quem foi adicionado e de quem saiu); `listConversationMessages`, `sendMessage` e `markConversationRead` |
| Layout do Chat | `createRealtimeTicket`, a cada abertura da conexão em tempo real |
| Detalhe do grupo ou canal | `getConversation`, `listConversationParticipants`, `removeConversationParticipant`, `updateConversationParticipant` e `leaveConversation` |
| Adicionar participantes | `getConversation`, `listConversationParticipants` (quem já participa aparece apagado), `searchChatDirectory` e `addConversationParticipants` (sem `canPublish`: no canal manual, quem entra só lê até ser liberado no detalhe) |
| Escolher o novo dono | `getConversation`, `listConversationParticipants` e `leaveConversation` com `newOwnerId` |

Como as respostas viram tela:

- O nome vai a `createGroup` e a `createChannel` sem os espaços das pontas, e
  `publisherIds` vai sempre dentro de `participantIds`.
- `details.unavailableUserIds` do 409 `CONVERSATION_USER_UNAVAILABLE` retira os
  colegas recusados da seleção; na liberação da publicação, o mesmo 409 avisa
  que a pessoa não participa mais.
- O 409 `CONVERSATION_OWNER_SUCCESSOR_REQUIRED` leva à escolha do novo dono.
- O 403 `FORBIDDEN` (`chat.channels.create` ou `chat.channels.manage`) e o 409
  `CONVERSATION_ACTION_NOT_ALLOWED` viram aviso, e o detalhe recarrega.
- Erro de rede ou tempo esgotado (`status` 0) bloqueia a criação e a ação até
  "Tentar novamente".

- No envio, o 404 `CONVERSATION_NOT_FOUND` troca o campo de escrever pelo
  aviso de que a pessoa não participa mais; o 403 `FORBIDDEN` e o 409
  `CONVERSATION_ACTION_NOT_ALLOWED`, pelo aviso de que não pode escrever, e a
  conversa é buscada de novo. Nos três, a mensagem fica como não enviada, sem
  "Tentar novamente". O 400 e o 409 `MESSAGE_CLIENT_ID_CONFLICT` também não
  oferecem "Tentar novamente"; as demais falhas, sim, com o mesmo
  `clientMessageId`. O 401 passa pela renovação do cliente HTTP e repete o
  envio uma vez, com o mesmo `clientMessageId`.
- Sem conexão, o app não chama o `sendMessage`: a mensagem espera a internet
  e é enviada sozinha quando a conexão em tempo real volta, uma por vez, na
  ordem e com o mesmo `clientMessageId`, só com interação recente (DEC-111;
  ADR-043, item 4). A falha de rede no envio, com a conexão fora, também põe a
  mensagem na espera. No envio sozinho, uma recusa 4xx marca só aquela
  mensagem; a falha de rede, 5xx ou da renovação da sessão marca aquela e as
  seguintes como não enviadas.
- O app valida antes do envio só para responder rápido: o texto só de espaços
  e o limite de 4.000 caracteres, contados por ponto de código
  (`Array.from(texto).length`). A regra vale no servidor.
- Formatação e prévia de links (SPEC-032): o `body` vai como foi escrito, com
  a marcação, e `MessagePreview.body` já chega sem ela; a prévia montada no
  app para a mensagem que chega pelo tempo real passa pelo `plainText` antes
  do corte. Nenhuma tela chama ainda `createLinkPreview` nem
  `loadLinkPreviewImage`: quem as usa são os ganchos `useLinkPreviewDraft` e
  `useLinkPreviewImage`, que esperam as telas da SPEC-032. `createLinkPreview`
  com falha ou `unavailable` deixa a mensagem só com o link, sem erro; a
  imagem que responde 404 `LINK_PREVIEW_NOT_FOUND` (no Android e no iOS, o
  erro do `Image`) deixa a prévia sem imagem. A imagem da mensagem que chegou
  pelo tempo real só é pedida com interação recente, porque o pedido
  autenticado renova a sessão. O aparelho nunca acessa o site do link nem a
  imagem na origem.

#### Conexão em tempo real

O app segue o
[Contrato WebSocket de Chat](../../../docs/04-contratos/websocket/chat.asyncapi.yaml):
abre o `url` devolvido por `createRealtimeTicket` (o ticket vai na query e vale
uma abertura), recebe `message.created` e `connection.closing` e manda
`{ "action": "ping" }` a cada 5 minutos; o `pong` é ignorado. A entrega é de no
máximo uma vez: o app guarda até onde cada conversa está completa e, quando
falta um `seq`, busca o intervalo com `listConversationMessages` e `afterSeq`.
O evento repetido não duplica a mensagem (pelo `id`), e o evento da própria
mensagem confirma a pendente pelo `clientMessageId`.

#### Edição e exclusão de mensagens

`editMessage` e `deleteMessage` (SPEC-031) devolvem a mensagem como ficou, no
formato de `Message`, e cada mudança gravada chega às conexões abertas como
`message.updated` (operação `enviarMensagemAlterada` do
[Contrato WebSocket de Chat](../../../docs/04-contratos/websocket/chat.asyncapi.yaml)).
`subscribeMessageUpdated`, em `src/services/chat/realtime/message-updated-events.js`,
entrega a mensagem a `useConversationMessages`, que a troca na conversa aberta
pelo `id`, e a `useConversationPages`, que atualiza a prévia da lista. O modelo
da tela fica em `src/features/chat/message-change-model.js`.

- O app não recalcula regra: o prazo vem de `editableUntil` (só na mensagem do
  autor), quem modera, de `viewer.canModerateMessages`, e quem escreve, de
  `viewer.canPublish`. O prazo vale no servidor, configurado no `chat-api` por
  `CHAT_MESSAGE_EDIT_WINDOW_SECONDS` (padrão de 15 minutos).
- A mensagem excluída vem com `deletion` e sem o texto, também na prévia; o
  balão mostra o aviso no lugar do conteúdo.
- Na edição (`useMessageEditDraft`), o 409 `MESSAGE_WINDOW_EXPIRED` mantém o
  rascunho e oferece "Enviar como nova mensagem" pelo `sendMessage`; o 404
  `MESSAGE_NOT_FOUND` fecha a edição e recarrega a página mais recente; o 400
  mantém o rascunho com erro.
- Na exclusão (`useMessageDeletion`), o 409 `MESSAGE_WINDOW_EXPIRED` fecha a
  confirmação com erro e o 404 `MESSAGE_NOT_FOUND` tira a mensagem. Excluir de
  novo responde 200 com o mesmo aviso, então repetir depois de falha de rede é
  seguro.
- Nas duas, o 404 da conversa, o 403 e o 409 `CONVERSATION_ACTION_NOT_ALLOWED`
  levam a buscar a conversa de novo; rede, 5xx e sessão deixam tentar de novo.
- A permissão `chat.messages.moderate` está em `permissions-service.js` e nas
  fixtures, mas o `chat-api` ainda não a confere: a remoção da mensagem de
  outra pessoa pela moderação depende do ADR-063 (#210, sem merge) e, até lá,
  responde 409 `CONVERSATION_ACTION_NOT_ALLOWED`.

O código não diverge do contrato nas operações do Chat.

### Mensagens fixadas, favoritas e categorias

`src/services/chat/saved-messages-service.js` consome as 11 operações da tag
"Mensagens fixadas e salvas" do
[Contrato OpenAPI de Chat](../../../docs/04-contratos/openapi/chat.openapi.yaml)
(SPEC-034) pela API real ou pelo mock, com a mesma escolha de
`chat-service.js`. Todas as chamadas são autenticadas.

| Função | Operação |
| --- | --- |
| `pinMessage` | `PUT /chat/conversations/{conversationId}/messages/{messageId}/pin`, com `duration` (`PIN_DURATION`); devolve as fixadas da conversa |
| `unpinMessage` | `DELETE /chat/conversations/{conversationId}/messages/{messageId}/pin` |
| `favoriteMessage` | `PUT /chat/conversations/{conversationId}/messages/{messageId}/favorite` |
| `unfavoriteMessage` | `DELETE /chat/conversations/{conversationId}/messages/{messageId}/favorite` |
| `setMessageCategories` | `PUT /chat/conversations/{conversationId}/messages/{messageId}/categories`, com `categoryIds` (substitui o conjunto) |
| `listFavoriteMessages` | `GET /chat/favorites`, com `cursor` e `limit` (padrão 30) |
| `listMessageCategories` | `GET /chat/categories`; devolve `items` e `maxCategories` |
| `createMessageCategory` | `POST /chat/categories`, com `name` |
| `renameMessageCategory` | `PATCH /chat/categories/{categoryId}`, com `name` |
| `deleteMessageCategory` | `DELETE /chat/categories/{categoryId}` |
| `listCategoryMessages` | `GET /chat/categories/{categoryId}/messages`, com `cursor` e `limit` (padrão 30) |

`src/services/chat/reactions-service.js` consome as 3 operações de reação da
tag "Reações, respostas e tarefas" (SPEC-030, história 1), com a mesma escolha
de `chat-service.js`. O evento `message.reactionsUpdated` chega pelo cliente em
tempo real (`subscribeReactionsUpdated`), com as contagens sem `reactedByMe`;
a tela refaz a marca pelo `actor`. O `message.updated` não traz `reactions`, e
a conversa aberta mantém as que já tinha.

Menções (SPEC-030, história 2): `sendMessage` e `editMessage` de
`chat-service.js` mandam `mentions` só quando o texto tem menção, com `offset`
e `length` em pontos de código, como o contrato pede; na edição, a ausência
tira as menções da mensagem. A lista de sugestões lê os participantes com
`listConversationParticipants` (até 10 páginas de 100) e filtra no aparelho; a
regra de quem pode ser mencionado vale no servidor, que responde 400
`VALIDATION_ERROR` com `details.reason = mention_not_participant` e 403
`MENTION_NOT_ALLOWED` para `@todos` fora do permitido. O balão lê
`Message.mentions` e descarta o item cujo trecho não confere com o texto.

Citações e threads (SPEC-030, história 3): `sendMessage` manda
`replyToMessageId` ou `threadRootId`, nunca os dois (o servidor responde 400 em
`threadRootId`); a citação vai só pelo `id`, e o servidor monta `replyTo` na
leitura, para cada pessoa: completo (`author`, `kind` e `excerpt`), excluído
(`deletion`) ou `unavailable`. O balão ainda pendente usa a citação montada no
aparelho da mensagem escolhida. A resposta em thread não vem em
`listConversationMessages`; a tela da thread usa `listThreadMessages`
(`GET /chat/conversations/{conversationId}/messages/{messageId}/thread`, com
`cursor` e `limit`, devolvendo `root`, `items` e `nextCursor`), e a mensagem de
origem traz `thread.replyCount` e `thread.lastReplyAt`, atualizados por
`message.updated` a cada resposta. A resposta chega por `message.created` com
`threadRootId`, e a conversa a ignora.

Figurinhas (SPEC-030, história 4): `sendMessage` manda a figurinha como
`kind: sticker` com `stickerId` (um dos ids provisórios `sura-01` a `sura-08`
do `StickerId`), sem `body` nem `mentions`; a citação (`replyToMessageId`) pode
ir junto. O servidor responde 400 à figurinha fora da lista, com texto ou sem
id, e ao `stickerId` fora de `kind: sticker`; a repetição do `clientMessageId`
com outra figurinha é 409. A mensagem volta com `sticker.id`, e o PNG é do
aplicativo (`assets/stickers/`). A edição da figurinha responde 409
`KIND_NOT_EDITABLE`, e o app não oferece "Editar" nela. `MESSAGE_KIND` passou a
conhecer `sticker`; a prévia da lista e a citação dizem "Figurinha".

Criar tarefa pelo Chat (SPEC-030, história 5): `task-notices-service.js` faz
`publishTaskNotice` e `getMessageReference`, com a mesma escolha entre API e
mock. Depois de `createTask` aberto do Chat (pela ação "Criar tarefa" ou pelo
/tarefa), a tela de criação chama `publishTaskNotice` com o `taskId`, menos no
lembrete, que só quem criou pode ver (ADR-047, item 4); o servidor confere a
tarefa no Gerenciamento de Tarefas (`getTaskSummary`, token de serviço) e grava a
mensagem `kind: taskCreated`, sem `body`, com `task.taskId` e `task.title`; a
repetição devolve o aviso já gravado. Uma falha no aviso não desfaz a tarefa nem
prende a tela. Esse `kind` fica fora de `MESSAGE_KIND`
(`TASK_CREATED_KIND`): a bolha do aviso espera a UX/UI, e até lá a conversa o
mostra como "Mensagem não suportada nesta versão". No detalhe da tarefa, a
origem consulta `getMessageReference`: `available` abre a conversa no `seq`
(`open=message`), `deleted` e `removed` mostram o aviso da SPEC-031, e o 404
mostra "Você não participa desta conversa.". `Message.body` vem ausente, e não
`null`, nos `kind` sem texto.

| Função | Operação |
| --- | --- |
| `setMessageReaction` | `PUT /chat/conversations/{conversationId}/messages/{messageId}/reaction`, com `emoji`; devolve a mensagem com `reactions` |
| `removeMessageReaction` | `DELETE /chat/conversations/{conversationId}/messages/{messageId}/reaction` |
| `publishTaskNotice` | `POST /chat/conversations/{conversationId}/task-notices`, com `taskId`; 201 com o aviso novo ou 200 com o já gravado |
| `getMessageReference` | `GET /chat/conversations/{conversationId}/messages/{messageId}/reference`; `{ conversationId, messageId, seq, state }` |
| `listMessageReactions` | `GET /chat/conversations/{conversationId}/messages/{messageId}/reactions`, com `emoji`, `cursor` e `limit` (padrão 30); devolve `summary`, `items` e `nextCursor` |

As operações sem corpo de resposta (HTTP 204) devolvem `null`. Os códigos de
erro novos (`PINNED_MESSAGES_LIMIT_REACHED`, `MESSAGE_CATEGORY_NAME_TAKEN`,
`MESSAGE_CATEGORY_LIMIT_REACHED`, `MESSAGE_CATEGORY_NOT_FOUND` e
`MESSAGE_NOT_FOUND`) estão em `SAVED_MESSAGES_ERROR_CODES`, de
`chat-types.js`. As fixadas e a opção de fixar vêm de `getConversation`
(`pinnedMessages` e `viewer.canPinMessages`), e a marcação de favorita e as
categorias de cada mensagem, de `viewerMarks`, nas mensagens lidas pela própria
pessoa. O app decide o que mostrar por esses campos, por `expiresAt` e por
`maxCategories`; as regras ficam no servidor.

Quem usa cada operação:

| Módulo | Operações |
| --- | --- |
| `usePinnedMessages` | `getConversation`, `pinMessage` e `unpinMessage`, e o evento `conversation.pinnedMessagesUpdated` |
| `useFavoriteMessage` | `favoriteMessage` e `unfavoriteMessage` |
| `useMessageCategories` | `listMessageCategories`, `createMessageCategory`, `renameMessageCategory`, `deleteMessageCategory` e `setMessageCategories` |

Como as respostas viram estado:

- A fixada com `expiresAt` sai do topo nessa hora, por um temporizador; o
  servidor também deixa de devolvê-la.
- Uma resposta de `getConversation` pedida antes do último evento das fixadas
  é descartada, para não voltar a uma lista mais velha.
- Favoritar e desfavoritar mudam `viewerMarks` na hora e voltam atrás se a
  chamada falhar; sem conexão, não chamam o serviço e nada fica em fila.
- A recusa das fixadas e das categorias (limite, nome repetido, sem permissão)
  volta a quem chamou, para a tela avisar.

#### Evento das fixadas

O cliente em tempo real recebe `conversation.pinnedMessagesUpdated`, do
[Contrato WebSocket de Chat](../../../docs/04-contratos/websocket/chat.asyncapi.yaml),
e o entrega, por `realtimeClient.subscribePinnedMessages(conversationId,
listener)`, a quem assinou aquela conversa
(`src/services/chat/realtime/pinned-messages-events.js`). O evento traz a lista
inteira de fixadas, que substitui a anterior. Ao reconectar e ao voltar ao
primeiro plano, `usePinnedMessages` busca a conversa de novo. Favoritas e
categorias não têm evento.

O código não diverge do contrato nas operações das mensagens fixadas, favoritas
e categorias.

### Não lidas e silêncio (SPEC-028)

`chat-service.js` consome, pela API real ou pelo mock, as três operações da SPEC-028 do
[Contrato OpenAPI de Chat](../../../docs/04-contratos/openapi/chat.openapi.yaml), todas
autenticadas, e lê `unreadCount` e `mute` de `listConversations` e `getConversation`.

| Função | Operação |
| --- | --- |
| `getChatUnreadSummary` | `GET /chat/unread-summary`; devolve `{ unreadTotal }`, o número da aba "Conversas" |
| `muteConversation` | `PUT /chat/conversations/{conversationId}/mute`, com `duration` (`MUTE_DURATION`); devolve o silêncio vigente |
| `unmuteConversation` | `DELETE /chat/conversations/{conversationId}/mute` (HTTP 204) |

`useUnreadCounters` busca o total a cada foco da lista e ao reconectar, soma 1 na linha
(e no total, se a conversa não está silenciada) ao receber `message.created` de outro
autor fora da conversa aberta e troca a linha e o total pelos valores do evento
`notificationState.updated`. Sem conexão, fica o último valor; nada é guardado no
aparelho (DEC-017 q4). `useConversationMute` silencia, tira o silêncio e acompanha o
evento vindo de outro aparelho.

## Notificações

`src/services/notifications/notifications-service.js` consome as sete operações
públicas do
[Contrato OpenAPI de Notificações](../../../docs/04-contratos/openapi/notificacoes.openapi.yaml)
([SPEC-040](../../../specs/040-notificacoes-do-sura/spec.md)) pela API real ou
pelo mock. Todas as chamadas são autenticadas, e quem pergunta vem do access
token. A operação interna `publishNotifications` é dos serviços emissores e não
existe no app.

| Função | Operação |
| --- | --- |
| `listNotifications` | `GET /notifications`, com `cursor` e `limit` (padrão 30) |
| `getNotificationUnreadSummary` | `GET /notifications/unread-summary` |
| `listUnreadNotificationItems` | `GET /notifications/unread-items`, com `module` |
| `markNotificationsAsRead` | `POST /notifications/read`, com `notificationIds` ou `items`, nunca os dois |
| `markAllNotificationsAsRead` | `POST /notifications/read-all` |
| `registerPushDevice` | `PUT /notifications/push-device` |
| `removePushDevice` | `POST /notifications/push-device/remove` |

Comportamento do app:

- **Sino e central.** O `NotificationsProvider` pede o resumo ao entrar, ao
  voltar ao primeiro plano, ao reconectar e quando chega um push com o app
  aberto. O `NotificationBell` também o pede a cada troca de tela que mostra o
  cabeçalho, no máximo uma vez a cada 30 s. Nunca por temporizador (toda chamada
  autenticada renova a inatividade da sessão, ADR-005). Depois de marcar como
  lido, o contador vem da resposta. Os textos, o lido e o destino vêm do
  servidor.
- **Toque.** `notification-targets.js` confere o item no serviço do módulo
  antes de navegar: no arquivo liberado, `getFile`, em que 404 ou 403 abre o
  NOTIF 40.10 e sem conexão ou outro erro abre a tela do arquivo, que trata o
  estado; na foto de perfil, `getMyProfile`, em que 404 ou 403 abre o 40.10,
  outro erro abre a central, e a foto que não é mais a recusada do perfil abre
  o 40.10. O arquivo recusado abre a tela de recusado sem consultar o arquivo.
  `notificationCenter` com `groupId` (push agrupado) abre a central com o grupo
  no topo; tocado na central, o aviso com esse destino, como o convite
  cancelado, só fica lido (DEC-115 q1 e q2). A tela `conversation`, dos avisos
  do Chat, confere o `conversationId` com `getConversation` e abre `/chat/[id]`,
  com o 40.10 em 404 ou 403 e a conversa sem conexão (SPEC-028, D7). A tela que
  o app não conhece abre a central.
- **Registro do aparelho.** `push-registration.js` envia o `deviceIdentifier`
  (o mesmo do login), a plataforma e o token nativo do FCM ou do APNs depois do
  login, a cada volta ao primeiro plano e quando o sistema troca o token; com a
  permissão negada, remove o registro. No logout, remove o registro desta
  execução antes de apagar os tokens, esperando no máximo 3 s, sem prender o
  logout numa falha.
- **Push com o app aberto.** `notification-handler.js` esconde o push do item
  que está na tela, informado por `useOpenNotificationItem`, e o aviso é marcado
  como lido por `markNotificationsAsRead`, com `notificationIds` quando o push
  traz `notificationId` e com `items` quando não traz.
- **Tela de item aberta.** `useOpenNotificationItem` marca como lidos, com
  `items`, os avisos dos itens mostrados ao abrir a tela, quando chega um push
  deles e quando a tela sai. Usam o gancho o detalhe do arquivo, o resultado do
  envio, a tela de arquivo recusado e a de foto recusada.
- **Itens não lidos por módulo.** `listUnreadNotificationItems` existe na
  fachada e no mock, mas nenhuma tela o chama ainda.
- **Envio de arquivos.** `FileUploadFlow` gera um `uploadBatchId` por envio
  confirmado e o manda em `createFile`, igual em todos os arquivos do envio,
  para o Serviço de Notificações agrupar os avisos de verificação.

O código não diverge do contrato nas operações de Notificações.

## Sessão e refresh

Validades, rotação e revogação estão definidas no
[ADR-005 — Ciclo de vida dos tokens e sessões](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md);
o comportamento do app vem da
[TASK-AUTH-019](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/frontend/task-auth-019-dispositivo-e-desbloqueio-local.md).

### Renovação

`POST /api/v1/auth/refresh`, sem cabeçalho `Authorization`:

```json
{
  "refreshToken": "..."
}
```

A resposta tem o mesmo formato da resposta de login, sem `user`; o app mantém o
usuário da sessão guardada. O par novo é gravado assim que a resposta chega,
porque o servidor já invalidou o refresh token enviado.

Toda renovação passa por `renewSession()` (`services/auth/session-renewal.js`).
Enquanto uma está em andamento, as demais chamadas recebem a mesma promessa, e
nenhuma segunda requisição sai com o mesmo refresh token.

| Resposta | Comportamento |
| --- | --- |
| Sucesso | Grava o par novo e restabelece o acesso |
| HTTP 401 (`AUTH_REFRESH_FAILED`) ou outra recusa | Apaga os tokens (não o identificador de dispositivo) e abre o login |
| `NETWORK_ERROR` ou `REQUEST_TIMEOUT` depois do envio | Não repete a renovação; apaga os tokens e oferece **Ir para o login** |

### HTTP 401 nas chamadas autenticadas

Uma chamada com `authenticated: true` que recebe HTTP 401
(`AUTH_ACCESS_TOKEN_FAILED`) passa pelo handler registrado pelo `AuthProvider`
(`setAuthenticationRecoveryHandler`, em `services/http/client.js`):

- se outra chamada já trocou o access token, repete a chamada direto;
- com a sessão local ativa, renova sem desbloqueio e repete a chamada uma vez;
- com a sessão local encerrada, entra no fluxo de retomada com desbloqueio.

Se o acesso não for recuperado, a chamada falha com `code: "SESSION_ENDED"`, e a
interface já está no login; quem chamou não deve mostrar mensagem própria.

Se a chamada repetida também receber HTTP 401, o cliente não tenta recuperar de
novo: chama o handler registrado em `setSessionEndedHandler`, que apaga os tokens
e abre o login, e falha com `code: "SESSION_ENDED"`.

Um logout durante a retomada descarta o resultado dela: o usuário não volta a
ficar autenticado, e tokens gravados pela renovação depois do logout são
apagados.

A sessão local é estimada pela janela `sessionInactivityTimeout` e
`sessionAbsoluteTimeout` (`services/auth/session-activity.js`), que a Auth API
devolve no login e na renovação (1800 e 43200 segundos) e o mock também. Se a
resposta não trouxer esses campos, toda sessão é tratada como encerrada, e toda
renovação exige desbloqueio.

Hoje a Auth API recusa a renovação de uma sessão já encerrada
(`session_expired`), em vez de criar uma sessão nova como manda o ADR-005; a
mudança é da TASK-AUTH-015. Até lá, a retomada contra a API real só funciona com
a sessão ainda ativa, e nos demais casos o app cai no login.

## Divergências em relação ao contrato

| Divergência no código atual | Decisão | Task |
| --- | --- | --- |
| Quatro papéis reconhecidos | ADR-013: sete papéis | Sem Task de frontend no `docs-sura` |
| Confirmação de atividade da sessão e política de senha na interface | ADR-005 e ADR-006 | [TASK-AUTH-020](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/frontend/task-auth-020-remover-confirmacao-e-politica-de-senha-na-interface.md) |
| Recuperação de senha por link e campo que aceita telefone | ADR-014: código de seis dígitos, somente e-mail | Sem Task de frontend no `docs-sura` |
| Login pela web sem `deviceIdentifier`, recusado pela API real | ADR-005 | Sem Task de frontend no `docs-sura` |
| Em Vínculos, Perfis e o perfil do cargo só para o papel `admin`, e um único perfil por cargo, em Vínculos e no cadastro de cargo (para o MVP) | FEAT-ORG-008, seção 6 da Matriz e ADR-030: dependem das permissões, e o cargo tem "ao menos um" perfil. Decisão de Eduardo Kipper de 2026-10-22, ainda não registrada no `docs-sura` | TASK-ORG-018 (registrar no `docs-sura`) |

Não trate as linhas desta tabela como decisões do app: elas registram o que o
código ainda precisa mudar.

## Histórico de alterações do contrato

| Data | Alteração | Compatibilidade |
| --- | --- | --- |
| 2026-09-04 | Registro inicial baseado no cliente existente | Estado inicial |
| 2026-09-11 | `User.Roles` no login e contratos de propriedades/permissões | Compatível: `Roles` ausente vira lista vazia |
| 2026-09-30 | Contrato passa a ser a OpenAPI do `docs-sura`; divergências registradas | Sem mudança de código |
| 2026-10-01 | Login e refresh em `camelCase`, `deviceIdentifier` no login, uso de `/auth/refresh` (TASK-AUTH-019) | Incompatível com a Auth API anterior à TASK-AUTH-016 |
| 2026-10-14 | Propriedades pela API do contrato de Estrutura Organizacional, com `ETag`/`If-Match`, e foto pelo Serviço de Arquivos (TASK-ORG-012) | Incompatível com o formato antigo do mock: CNPJ, CEP e telefone só com dígitos, `stateCode`, `photoFileId`/`photoUrl`, `sectors` como `{ id, name }` |
| 2026-10-19 | Prefixo `/api/v1` em `API_PATH_PREFIX`, recuperação de senha em `camelCase` e fim da leitura de `SessionExpiresAt`/`SessionExpiresIn` (TASK-AUTH-024) | Incompatível com a Auth API anterior à TASK-AUTH-023 |
| 2026-10-19 | Conferência com o contrato de Estrutura Organizacional aprovado em 2026-10-18: `PUT /properties/{id}` como substituição completa, bloqueio da inativação com `pendingInvitationsCount` e 503 `SERVICE_UNAVAILABLE` (TASK-ORG-012) | Compatível: o app já enviava o corpo completo; o mock passou a dar a cada propriedade os setores do seu tipo |
| 2026-10-20 | Setores pela API do contrato, com `presence` em lista, relatório como arquivo baixado com `Authorization`, setores do tipo com `If-Match` e catálogo em `/job-titles` (TASK-ORG-006) | Incompatível com o mock anterior: `presence` deixa de ser texto único e o relatório deixa de vir em JSON |
| 2026-10-20 | Consumo do contrato de Arquivos: busca, detalhe, acesso de leitura e envio em duas etapas (TASK-ARQ-005) | Sem impacto nas operações existentes |
| 2026-12-11 | Envio em três chamadas com `completeFileUpload`, política de envio, documentos e áudio, renovação da URL de escrita, quem enviou e URLs de leitura em lote (SPEC-001) | Incompatível com o files-api anterior à SPEC-001: ele não tem `completeFileUpload`, e a confirmação recebe 404, o que faz `sendFile` e `uploadImage` falharem depois do envio do conteúdo. O files-api novo aceita o app anterior: o arquivo enviado sem a confirmação é verificado pela rotina de contingência |
| 2026-10-21 | Cadastro, consulta, edição e inativação de setor com `If-Match`, lista de cargos do setor (leitura no detalhe; alteração só no serviço), e cadastro, consulta, edição e inativação de cargo (TASK-ORG-013) | Compatível: operações novas |
| 2026-10-22 | Menu Vínculos: `updateJobTitleParent`, `getRole`, `listPermissions` e `replaceRolePermissions`, telas dos setores do tipo e dos cargos do setor, e permissões `structures.propertyTypeSectors.update` e `structures.sectorJobTitles.update` (TASK-ORG-018) | Incompatível com o mock anterior: os nomes `structures.propertyTypes.sectors.update` e `structures.sectors.jobTitles.update` deixam de existir |
| 2026-12-03 | Vários responsáveis da propriedade: `managers` na leitura e na escrita, `managerId` recusado na escrita e mantido só como fallback de leitura; `primaryManagers`, `warnings` e os 409 `USER_IS_LAST_PROPERTY_MANAGER` e `USER_IS_PRIMARY_PROPERTY_MANAGER` na transferência e na inativação de usuário (SPEC-013, ADR-040) | Incompatível com o servidor anterior: o cadastro, a edição e a reativação passam a enviar `managers` |
| 2026-12-09 | Revisão da SPEC-013 com os frames PROP 13.01 a 13.30: `jobTitleName` e `linkPropertyName` nos responsáveis, nos candidatos e nos responsáveis que ficam do 409 do principal; `details.properties` no 409 do último responsável; escolha do novo principal depois do primeiro envio, com `primaryManagers` no reenvio (research D10 a D12) | Só campos opcionais a mais; sem impacto nas operações existentes |
| 2026-12-14 | Transferência em lote (SPEC-018): `listPropertyLinkedUsers`, com `pendingInvitationsCount` opcional, e `expectedLink` opcional em `transferUser`, com o 409 `USER_LINK_CHANGED`; a resposta de `transferUser` passa a mascarar CPF, e-mail e telefone para quem não tem `users.personalData.read` (ADR-055, item 1) | Compatível: o aplicativo não usa os dados pessoais dessa resposta |
| 2026-12-14 | Formatação e prévia de links no Chat: `createLinkPreview`, `getLinkPreviewImage` e `linkPreviewId` opcional em `sendMessage` (SPEC-032) | Compatível: operações novas e campos opcionais |
| 2026-12-14 | Mensagens fixadas, favoritas e categorias: as 11 operações da tag "Mensagens fixadas e salvas", `pinnedMessages` e `viewer.canPinMessages` em `getConversation`, `viewerMarks` nas mensagens e o evento `conversation.pinnedMessagesUpdated` (SPEC-034) | Compatível: operações novas e campos opcionais |
| 2026-12-17 | Notificações: as sete operações públicas do contrato de Notificações, e `uploadBatchId` opcional em `createFile` (SPEC-040) | Compatível: operações novas e campo opcional |
| 2026-12-18 | Notificações: `groupId` opcional em `Notification` e em `params` de `notificationCenter`, e o toque no convite cancelado na própria central (SPEC-040, DEC-115 q1 e q2) | Compatível: campo opcional |
| 2026-12-18 | Não lidas e silêncio no Chat: `getChatUnreadSummary`, `muteConversation`, `unmuteConversation`, `unreadCount` e `mute` nas conversas e o evento `notificationState.updated` (SPEC-028, bloco A) | Compatível: operações novas e campos opcionais |
| 2026-12-18 | Reações: `setMessageReaction`, `removeMessageReaction`, `listMessageReactions`, `reactions` nas mensagens e o evento `message.reactionsUpdated` (SPEC-030, história 1) | Compatível: operações novas e campos opcionais; os `kind` novos aparecem como "Mensagem não suportada nesta versão" |
| 2026-12-19 | Menções: `mentions` opcional em `sendMessage` e `editMessage` e lido de `Message.mentions` (SPEC-030, história 2) | Compatível: campo opcional |
| 2026-12-19 | Citações e threads: `replyToMessageId` e `threadRootId` opcionais em `sendMessage`, `replyTo`, `threadRootId` e `thread` lidos de `Message` e a operação `listThreadMessages` (SPEC-030, história 3) | Compatível: operação nova e campos opcionais |
| 2026-12-19 | Figurinhas: `kind: sticker` e `stickerId` opcionais em `sendMessage`, `sticker` lido de `Message` e o 409 `KIND_NOT_EDITABLE` na edição (SPEC-030, história 4) | Compatível: campos opcionais; a versão anterior do app mostra a figurinha como "Mensagem não suportada nesta versão" |
| 2026-12-19 | Criar tarefa pelo Chat: as operações `publishTaskNotice` e `getMessageReference`, o `kind: taskCreated` com `Message.task` e o 404 `TASK_NOT_FOUND` (SPEC-030, história 5) | Compatível: operações novas e campo opcional; o aviso aparece como "Mensagem não suportada nesta versão" até a UX/UI desenhar a bolha |
| 2026-12-24 | `publishTaskNotice` recusa o lembrete com 404 `TASK_NOT_FOUND`, e o app deixa de pedir o aviso dele (SPEC-030, cenário 5.7) | Compatível: a versão anterior do app ignora a recusa |
