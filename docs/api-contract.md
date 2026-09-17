# Contrato da API

Este documento descreve o contrato que o aplicativo atualmente espera. A fonte
definitiva deve ser uma especificação OpenAPI mantida pelo backend. Quando ela
existir, adicionar aqui o link e manter somente as decisões específicas do app.

## Configuração

A URL base é fornecida por `EXPO_PUBLIC_API_BASE_URL`. O cliente acrescenta `/`
ao início do caminho quando necessário, envia e aceita JSON, usa timeout padrão
de 15 segundos e adiciona o cabeçalho Bearer apenas em chamadas autenticadas.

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

`POST /auth/login`

Requisição:

```json
{
  "Email": "usuario@exemplo.com",
  "Password": "senha"
}
```

Resposta esperada dentro de `data`, ou diretamente no corpo:

```json
{
  "AccessToken": "...",
  "RefreshToken": "...",
  "TokenType": "Bearer",
  "ExpiresIn": 0,
  "RefreshExpiresIn": 0,
  "SessionExpiresAt": "2026-09-04T18:00:00Z",
  "SessionExpiresIn": 0,
  "ActivityPromptAfter": 0,
  "RequiresActivityConfirmation": false,
  "User": {
    "Id": "...",
    "Email": "usuario@exemplo.com",
    "Roles": ["admin"]
  }
}
```

`AccessToken` é obrigatório. Os demais campos são opcionais no normalizador
atual. Internamente, os nomes são convertidos para camelCase.

`User.Roles` é a lista de papéis do usuário e vira `user.roles`. Quando o campo
vem ausente, o normalizador entrega uma lista vazia, para que quem lê permissões
nunca precise tratar `undefined`. Os papéis reconhecidos pelo app hoje são
`admin`, `hr`, `manager` e `employee`; backend e produto precisam confirmar o
vocabulário definitivo.

### Tratamento atual de erros de login

| Condição | Mensagem apresentada |
| --- | --- |
| HTTP 400 ou 401 | Usuário ou senha inválidos |
| HTTP 403 ou indicação de conta inativa/bloqueada | Usuário sem acesso ativo |
| Timeout ou falha de rede | Não foi possível conectar ao servidor |
| Demais falhas | Não foi possível realizar o login |

Os códigos oficiais de erro do backend ainda precisam ser documentados. O app
também procura textos conhecidos na mensagem, o que deve ser substituído por
códigos estáveis quando disponíveis.

## Solicitar recuperação de senha

`POST /auth/password/forgot`

Requisição atual:

```json
{
  "Email": "usuario@exemplo.com"
}
```

A interface informa que aceita e-mail ou telefone, mas o contrato implementado
envia sempre o campo `Email`. Backend e produto devem confirmar se telefone é
suportado e qual seria o payload correto.

Por segurança, a resposta não deve revelar se uma conta existe. O comportamento
e o limite de reenvios ainda precisam ser confirmados com o backend.

## Redefinir senha

`POST /auth/password/reset`

Requisição:

```json
{
  "ResetToken": "...",
  "NewPassword": "..."
}
```

O serviço existe no aplicativo, mas ainda não há tela ou rota que receba o token
e conclua o fluxo. Permanecem pendentes formato e validade do token, deep link,
política de senha, códigos de erro e comportamento após o sucesso.

## Propriedades e permissões

Ainda não há endpoint. O aplicativo consome os contratos abaixo por uma
implementação local, e eles precisam ser confirmados com o backend:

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

## Sessão e refresh

O app armazena access token, refresh token e metadados, porém ainda não chama um
endpoint de refresh. Devem ser definidos endpoint e payload, rotação, revogação,
tolerância de relógio, resposta a HTTP 401 e logout remoto.

## Histórico de alterações do contrato

| Data | Alteração | Compatibilidade |
| --- | --- | --- |
| 2026-09-04 | Registro inicial baseado no cliente existente | Estado inicial |
| 2026-09-11 | `User.Roles` no login e contratos de propriedades/permissões | Compatível: `Roles` ausente vira lista vazia |
