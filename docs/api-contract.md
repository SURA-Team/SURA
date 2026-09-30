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

`POST /auth/password/forgot`

Requisição atual:

```json
{
  "Email": "usuario@exemplo.com"
}
```

A interface informa que aceita e-mail ou telefone, mas o app envia sempre o campo
`Email`. O [ADR-014 — Recuperação de senha com código de seis dígitos](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-014-recuperacao-senha-codigo-seis-digitos.md)
define o canal (somente e-mail), os limites de reenvio e a resposta que não
revela se a conta existe.

## Redefinir senha

`POST /auth/password/reset`

Requisição:

```json
{
  "ResetToken": "...",
  "NewPassword": "..."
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

## Sessão e refresh

O app armazena access token, refresh token e metadados, porém ainda não chama o
endpoint de refresh. Validades, rotação e revogação estão definidas no
[ADR-005 — Ciclo de vida dos tokens e sessões](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-005-ciclo-de-vida-dos-tokens-e-sessoes.md);
o identificador de dispositivo usado no refresh está na
[TASK-AUTH-019](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/frontend/task-auth-019-dispositivo-e-desbloqueio-local.md).

## Divergências em relação ao contrato

| Divergência no código atual | Decisão | Task |
| --- | --- | --- |
| Payloads em `PascalCase` e normalização para `camelCase` | [ADR-010](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-010-camel-case-contratos-publicos.md): `camelCase` em todo JSON | [TASK-AUTH-024](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/frontend/task-auth-024-acompanhar-migracao-no-aplicativo.md) |
| Rotas sem prefixo de versão | [ADR-012](https://github.com/SURA-Team/docs-sura/blob/main/docs/02-arquitetura/adrs/ADR-012-versionamento-publico-api-v1.md): prefixo `/api/v1` | [TASK-AUTH-024](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/frontend/task-auth-024-acompanhar-migracao-no-aplicativo.md) |
| Quatro papéis reconhecidos | ADR-013: sete papéis | Sem Task de frontend no `docs-sura` |
| Confirmação de atividade da sessão e política de senha na interface | ADR-005 e ADR-006 | [TASK-AUTH-020](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/frontend/task-auth-020-remover-confirmacao-e-politica-de-senha-na-interface.md) |
| Recuperação de senha por link e campo que aceita telefone | ADR-014: código de seis dígitos, somente e-mail | Sem Task de frontend no `docs-sura` |
| Refresh de token não utilizado | ADR-005 | Sem Task de frontend no `docs-sura` |

Não trate as linhas desta tabela como decisões do app: elas registram o que o
código ainda precisa mudar.

## Histórico de alterações do contrato

| Data | Alteração | Compatibilidade |
| --- | --- | --- |
| 2026-09-04 | Registro inicial baseado no cliente existente | Estado inicial |
| 2026-09-11 | `User.Roles` no login e contratos de propriedades/permissões | Compatível: `Roles` ausente vira lista vazia |
| 2026-09-30 | Contrato passa a ser a OpenAPI do `docs-sura`; divergências registradas | Sem mudança de código |
