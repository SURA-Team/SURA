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
sejam JSON são descartadas pelo parser atual.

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

| Condição | Mensagem apresentada |
| --- | --- |
| HTTP 400 ou 401 | Usuário ou senha inválidos |
| HTTP 403 ou indicação de conta inativa/bloqueada | Usuário sem acesso ativo |
| Timeout ou falha de rede | Não foi possível conectar ao servidor |
| Demais falhas | Não foi possível realizar o login |

O app também procura textos conhecidos na mensagem. Os códigos de erro oficiais
estão no contrato de Autenticação e Acessos e no
[ADR-019 — Respostas e erros de autorização](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md);
a troca da busca por texto pelos códigos ainda não foi feita no app.

## Solicitar recuperação de senha

`POST /api/v1/auth/password/forgot`

Requisição atual:

```json
{
  "email": "usuario@exemplo.com"
}
```

A interface informa que aceita e-mail ou telefone, mas o app envia sempre o campo
`email`. O [ADR-014 — Recuperação de senha com código de seis dígitos](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md)
define o canal (somente e-mail), os limites de reenvio e a resposta que não
revela se a conta existe.

## Redefinir senha

`POST /api/v1/auth/password/reset`

Requisição:

```json
{
  "resetToken": "...",
  "newPassword": "..."
}
```

O serviço existe no aplicativo, mas ainda não há tela ou rota que conclua o
fluxo. O ADR-014 define a recuperação em três etapas (código de seis dígitos por
e-mail, validação do código e redefinição com `resetToken`), sem deep link, e o
[ADR-006 — Proteção e armazenamento de senhas](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-006-protecao-e-armazenamento-de-senhas.md)
define a política de senha.

## Propriedades e permissões

O aplicativo ainda consome os contratos abaixo por uma implementação local. O
contrato vigente dessas operações é o
[contrato de Estrutura Organizacional](https://github.com/SURA-Team/docs-sura/blob/main/docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml);
os ajustes do app a ele estão na
[TASK-ORG-006](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/frontend/task-org-006-ajustes-do-aplicativo-de-estrutura.md):

- `listProperties({ page, pageSize, search, filters })` devolve `items` e
  `pagination` (`page`, `pageSize`, `totalItems`, `totalPages`).
- `getPropertyFormOptions()` devolve as listas de `types`, `statuses` e `states`,
  cada opção no formato `{ label, value }`. Responsáveis **não** vêm daqui: são
  buscados por nome, no contrato abaixo.
- `searchPropertyManagers({ query, limit })` devolve os responsáveis cujo nome
  casa com `query`, no máximo `limit` deles (padrão 8). A comparação ignora caixa
  e acento, e `query` vazia devolve o começo da lista, para o campo já sugerir ao
  receber o foco. Cada item:

  ```json
  {
    "id": "...",
    "name": "Ana Prado",
    "phone": "41999990001",
    "email": "ana-prado@redeandrade.com.br"
  }
  ```

  O telefone vem só com dígitos; quem exibe aplica a máscara. Telefone e e-mail
  viajam junto com o resultado de propósito, para o formulário preencher o
  contato sem uma segunda chamada.

  **URL pendente** — o backend ainda não definiu o caminho. Quando definir,
  espera-se algo como `GET /properties/managers?query=&limit=`, com a busca
  acontecendo no banco e não no cliente. Confirmar também se a resposta é
  paginada e se há um teto de `limit` imposto pelo servidor.
- `createProperty(values, { roles })` recebe os campos das quatro etapas do
  cadastro e devolve a propriedade criada no mesmo formato de `items`. Falhas de
  negócio são `ApiRequestError` com `details.field` apontando o campo recusado, o
  que permite ao formulário voltar até ele. Pendentes: como a foto é enviada
  (upload direto ou URL assinada) e os códigos de erro oficiais.

  O `status` aceita `active`, `implementation` ou `inactive`. Criar já com
  `inactive` exige o papel `admin`; o mock responde 403
  `PROPERTY_STATUS_FORBIDDEN`. **No endpoint real essa verificação é do
  servidor**, que deriva os papéis do token e ignora o contexto enviado pelo
  cliente — o argumento existe só porque o mock não tem sessão para consultar.
- `getUserPermissions({ roles })` devolve a lista de permissões. No endpoint real
  os papéis virão do token, e o argumento deixa de existir.

As permissões são strings no formato `dominio.recurso.acao` — hoje
`structures.properties.read` e `structures.properties.create`. A interface só
esconde o que não foi concedido; recusar a operação continua sendo do servidor.

## Arquivos

`src/services/files/files-service.js` consome o
[contrato de Arquivos](https://github.com/SURA-Team/docs-sura/blob/main/docs/04-contratos/openapi/arquivos.openapi.yaml)
pela API real ou pelo mock, como a autenticação. As telas são da
[TASK-ARQ-005](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/frontend/task-arq-005-telas-de-arquivos.md).
Todas as chamadas são autenticadas.

| Função | Operação | Uso |
| --- | --- | --- |
| `searchFiles` | `GET /files` (`searchFiles`) | Lista e busca. O app envia `page`, `search`, `contentType`, `uploadedById`, `uploadedFrom` e `uploadedTo`, e usa a ordenação padrão do servidor (`uploadedAt` decrescente) |
| `getFile` | `GET /files/{fileId}` (`getFile`) | Detalhe da pré-visualização e acompanhamento da verificação |
| `getFilePreviewUrl` | `GET /files/{fileId}/preview-url` (`getFilePreviewUrl`) | Acesso de leitura da pré-visualização |
| `sendFile` | `POST /files` (`createFile`) e envio do binário à `uploadUrl` | Envio em duas etapas do ADR-015 |

Comportamento do app:

- **Envio.** `sendFile` cria o registro com `name`, `contentType`, `sizeBytes` e,
  se informado, `purpose`, e envia o binário direto ao armazenamento com `PUT` e
  o `Content-Type` declarado, sem o access token. O contrato ainda não define o
  método nem os cabeçalhos do envio; se mudarem, só `uploadFileContent`, em
  `files-service.api.js`, muda. O app confere tipo e tamanho antes de enviar, e o
  servidor confere de novo.
- **Verificação.** Depois do envio, a tela consulta `getFile` a cada 5 s
  enquanto a situação for `quarantined`, até o prazo de 15 minutos do ADR-023
  mais uma margem. Nada é mostrado como liberado antes de `released`. A
  consulta para quando a tela sai.
- **Período.** "De" vira o início do dia local; "Até" vira o início do dia
  seguinte, porque o contrato trata `uploadedTo` como exclusivo.
- **Leitura.** A URL de `getFilePreviewUrl` fica só em memória e é descartada em
  `expiresAt`, nunca depois de 15 minutos da resposta (ADR-015). A imagem é
  carregada com `cachePolicy="none"`.
- **Recusas.** `FORBIDDEN` vira os estados de sem permissão (o envio usa o
  pop-up "Sem permissão para enviar"); `FILE_IN_QUARANTINE` e `quarantined`, o
  estado em verificação; `FILE_NOT_FOUND` e `removed`, "Arquivo indisponível";
  `VALIDATION_ERROR` em `contentType` ou `sizeBytes` volta à etapa Arquivo, e em
  `name`, à etapa Detalhes.
- **Responsável pelo envio.** O contrato devolve só `uploadedById`, e a forma de
  obter o nome no Serviço de Usuários ainda não foi definida. O cartão da lista
  ("Enviado por <nome>") e o bloco "Informações" da pré-visualização tiram o
  nome de `getFileUploaderOptions`, as mesmas opções do filtro. Contra a API
  real, essa função devolve lista vazia: o filtro oferece só "Todos os
  responsáveis", o cartão omite a linha e "Informações" mostra "Não
  identificado".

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
e abre o login com a orientação neutra, e falha com `code: "SESSION_ENDED"`.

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

Não trate as linhas desta tabela como decisões do app: elas registram o que o
código ainda precisa mudar.

## Histórico de alterações do contrato

| Data | Alteração | Compatibilidade |
| --- | --- | --- |
| 2026-09-04 | Registro inicial baseado no cliente existente | Estado inicial |
| 2026-09-11 | `User.Roles` no login e contratos de propriedades/permissões | Compatível: `Roles` ausente vira lista vazia |
| 2026-09-30 | Contrato passa a ser a OpenAPI do `docs-sura`; divergências registradas | Sem mudança de código |
| 2026-10-01 | Login e refresh em `camelCase`, `deviceIdentifier` no login, uso de `/auth/refresh` (TASK-AUTH-019) | Incompatível com a Auth API anterior à TASK-AUTH-016 |
| 2026-10-19 | Prefixo `/api/v1` em `API_PATH_PREFIX`, recuperação de senha em `camelCase` e fim da leitura de `SessionExpiresAt`/`SessionExpiresIn` (TASK-AUTH-024) | Incompatível com a Auth API anterior à TASK-AUTH-023 |
| 2026-10-20 | Consumo do contrato de Arquivos: busca, detalhe, acesso de leitura e envio em duas etapas (TASK-ARQ-005) | Sem impacto nas operações existentes |
