# Modo mock (desenvolvimento sem backend)

O aplicativo possui uma camada de mocks local, assíncrona e centralizada. Com ela
habilitada, **nenhuma chamada de rede acontece**: `fetch` nunca é executado e
todos os fluxos funcionam offline.

## Como habilitar e desabilitar

O modo é controlado por uma única variável de ambiente:

```dotenv
# .env.local
EXPO_PUBLIC_USE_MOCKS=true
```

| Valor | Efeito |
| --- | --- |
| `true`, `1`, `yes`, `on` | Usa os mocks locais. `EXPO_PUBLIC_API_BASE_URL` deixa de ser obrigatória. |
| `false`, `0`, `no`, `off`, ausente | Usa a API real. `EXPO_PUBLIC_API_BASE_URL` volta a ser obrigatória e validada. |
| Qualquer outro valor | Tratado como `false`, para que um erro de digitação não desligue a integração real sem aviso. |

Trocar entre mock e API real exige **apenas** editar essa variável. Nenhum código
de tela, componente, hook ou provider precisa mudar.

Variáveis `EXPO_PUBLIC_` são embutidas no bundle durante o build. Depois de
alterar o `.env.local`, reinicie o servidor de desenvolvimento
(`npm start`) para que o novo valor seja aplicado.

### Latência artificial

```dotenv
EXPO_PUBLIC_MOCK_LATENCY_MS=250
```

Padrão de 250 ms, máximo de 10000 ms. Serve para manter os estados de loading
testáveis. Use `0` para respostas imediatas — é o valor usado pelos testes
automatizados. Valores inválidos ou negativos voltam ao padrão.

## Credenciais de teste

Todas as contas usam a senha `123456`.

| E-mail | Cenário |
| --- | --- |
| `admin@sura.test` | Login bem-sucedido. |
| `gestor@sura.test` | Login bem-sucedido com `requiresActivityConfirmation: true`. |
| `inativo@sura.test` | Usuário sem acesso ativo (equivalente a HTTP 403). |
| `erro@sura.test` | Erro interno (equivalente a HTTP 500). |
| `timeout@sura.test` | Simulação de timeout (equivalente a `status: 0`, código `REQUEST_TIMEOUT`). |

## Cenários de erro reproduzíveis

Todos os erros são instâncias de `ApiRequestError`, com os mesmos `status` e
`code` que o cliente HTTP real produziria. O tratamento existente nas telas
(incluindo `getLoginErrorMessage`) continua valendo sem alteração.

### `login({ email, password })`

| Entrada | Resultado |
| --- | --- |
| E-mail e senha corretos | Sessão normalizada. |
| Senha incorreta | `ApiRequestError` 401 `INVALID_CREDENTIALS`. |
| E-mail inexistente | `ApiRequestError` 401 `INVALID_CREDENTIALS` (mesma resposta da senha incorreta, para não permitir enumeração de contas). |
| `inativo@sura.test` | `ApiRequestError` 403 `ACCOUNT_INACTIVE`. |
| `erro@sura.test` | `ApiRequestError` 500 `INTERNAL_SERVER_ERROR`. |
| `timeout@sura.test` | Espera prolongada e `ApiRequestError` 0 `REQUEST_TIMEOUT`. |
| E-mail ou senha vazios | `ApiRequestError` 400 `VALIDATION_ERROR`. |

O cenário de timeout espera oito vezes a latência configurada — 2 segundos no
padrão de 250 ms — o suficiente para observar o loading sem travar os testes.

### `forgotPassword({ email })`

| Entrada | Resultado |
| --- | --- |
| Qualquer e-mail válido | Sucesso, com a mesma mensagem para conta existente ou não. |
| `erro@sura.test` | `ApiRequestError` 500 `INTERNAL_SERVER_ERROR`. |
| E-mail sem formato válido | `ApiRequestError` 400 `VALIDATION_ERROR`. |

A resposta de sucesso inclui `ResetToken` com o token mockado, para encadear o
fluxo de redefinição durante o desenvolvimento.

### `resetPassword({ resetToken, newPassword })`

| Entrada | Resultado |
| --- | --- |
| `sura-mock-reset-token` e senha com 6+ caracteres | Sucesso, com `PasswordChangedAt`. |
| `sura-mock-reset-token-expirado` | `ApiRequestError` 410 `RESET_TOKEN_EXPIRED`. |
| Qualquer outro token | `ApiRequestError` 400 `RESET_TOKEN_INVALID`. |
| Token vazio | `ApiRequestError` 400 `VALIDATION_ERROR`. |
| Senha com menos de 6 caracteres | `ApiRequestError` 422 `WEAK_PASSWORD`. |

### `listProperties` e `getUserPermissions`

Não possuem cenário de erro determinístico: sempre resolvem com sucesso após a
latência configurada. A tela de propriedades trata rejeições mesmo assim, com
`catch` e `finally`, exibindo mensagem de erro em vez de loading infinito.

## Organização do código

```text
src/config/env.js                     isMockModeEnabled(), getMockLatencyMs(), getApiBaseUrl()
src/services/service-mode.js          selectServiceImplementation(real, mock)
src/services/mocks/
  mock-latency.js                     latência artificial e espera do cenário de timeout
  fixtures/auth-fixtures.js           contas, cenários, tokens e payload de login
  fixtures/properties-fixtures.js     dataset de propriedades
  fixtures/permissions-fixtures.js    permissões do usuário
src/services/auth/
  auth-service.js                     fachada pública: escolhe entre API e mock
  auth-service.api.js                 implementação real (HTTP)
  auth-service.mock.js                implementação mockada
  normalize-login-response.js         normalizador compartilhado pelas duas
src/services/properties/
  properties-service.js               fachada pública
  properties-service.mock.js          implementação local
src/services/permissions/
  permissions-service.js              fachada pública
  permissions-service.mock.js         implementação local
```

A decisão entre mock e API real acontece **apenas** em
`src/services/service-mode.js`, consumido pela fachada do serviço. Telas,
componentes, hooks e providers não contêm nenhuma condicional de modo e
continuam importando os mesmos módulos de sempre, com as mesmas assinaturas:

- `login({ email, password })`
- `forgotPassword({ email })`
- `resetPassword({ resetToken, newPassword })`
- `listProperties({ page, pageSize, search, filters })`
- `getUserPermissions()`

As implementações real e mockada de login compartilham
`normalize-login-response.js`, então as duas produzem exatamente a mesma sessão
para o `AuthProvider`.

## O que continua real no modo mock

A persistência de sessão **não** é mockada. `expo-secure-store` no Android e iOS
e `sessionStorage` na web continuam sendo usados normalmente, porque são
armazenamento local do dispositivo e não dependem de rede.

## Limitações conhecidas

- `listProperties` e `getUserPermissions` já eram dados locais antes desta
  camada: o backend ainda não expõe esses endpoints. Por isso as duas fachadas
  usam a implementação local nos dois modos, e não alternam. Quando os endpoints
  existirem, basta criar `*-service.api.js` e trocar o re-export por
  `selectServiceImplementation`, como em `auth-service.js`. O contrato consumido
  pelas telas não muda.
- Não há endpoint de refresh de token, nem no mock nem na API real.
- Não existe tela ou rota que receba o token de redefinição por deep link, então
  `resetPassword` ainda não é exercitado pela interface — apenas pelos testes.
- O mock não persiste alterações entre execuções: cada início do aplicativo volta
  ao estado inicial das fixtures.
