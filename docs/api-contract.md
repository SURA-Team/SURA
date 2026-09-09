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
    "Email": "usuario@exemplo.com"
  }
}
```

`AccessToken` é obrigatório. Os demais campos são opcionais no normalizador
atual. Internamente, os nomes são convertidos para camelCase.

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

## Sessão e refresh

O app armazena access token, refresh token e metadados, porém ainda não chama um
endpoint de refresh. Devem ser definidos endpoint e payload, rotação, revogação,
tolerância de relógio, resposta a HTTP 401 e logout remoto.

## Histórico de alterações do contrato

| Data | Alteração | Compatibilidade |
| --- | --- | --- |
| 2026-09-04 | Registro inicial baseado no cliente existente | Estado inicial |
