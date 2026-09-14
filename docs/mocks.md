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

| E-mail | Papel | Cenário |
| --- | --- | --- |
| `admin@sura.test` | `admin` | Login bem-sucedido. |
| `rh@sura.test` | `hr` | Login bem-sucedido. |
| `gestor@sura.test` | `manager` | Login bem-sucedido com `requiresActivityConfirmation: true`. |
| `inativo@sura.test` | `employee` | Usuário sem acesso ativo (equivalente a HTTP 403). |
| `erro@sura.test` | `employee` | Erro interno (equivalente a HTTP 500). |
| `timeout@sura.test` | `employee` | Simulação de timeout (equivalente a `status: 0`, código `REQUEST_TIMEOUT`). |

O papel viaja em `User.Roles` e é normalizado para `user.roles`, uma lista.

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

### `listProperties`, `getPropertyFormOptions` e `getUserPermissions`

Não possuem cenário de erro determinístico: sempre resolvem com sucesso após a
latência configurada. A tela de propriedades trata rejeições mesmo assim, com
`catch` e `finally`, exibindo mensagem de erro em vez de loading infinito.

`listProperties` também devolve o que foi criado por `createProperty` na
execução atual, sempre no topo da lista, e já com as edições de `updateProperty`
aplicadas.

### `searchPropertyManagers({ query, limit })`

Simula a consulta ao banco de responsáveis. Sempre resolve com sucesso após a
latência configurada, devolvendo no máximo `limit` itens (padrão 8) com `id`,
`name`, `phone` e `email`. A comparação ignora caixa e acento, então `joao`
encontra `João Mendonça` e `mendonca` também.

A fixture inteira nunca é exposta: mesmo sem texto, a resposta vem cortada pelo
limite. O campo de responsável no cadastro consome só isto — não existe mais uma
lista completa carregada de antemão.

### `getUserPermissions({ roles })`

As permissões são resolvidas a partir dos papéis da sessão. O endpoint real vai
derivá-los do próprio token e ignorar o que o cliente mandar; no mock eles
chegam por parâmetro porque não há sessão para consultar. Sem papéis, cai no
perfil comum.

| Papel | Permissões |
| --- | --- |
| `admin` | `structures.properties.read`, `structures.properties.create`, `structures.properties.update` |
| `hr` | `structures.properties.read`, `structures.properties.create`, `structures.properties.update` |
| `manager` | `structures.properties.read` |
| `employee` | `structures.properties.read` |
| desconhecido | nenhuma |

Sem `structures.properties.create`, o botão "Adicionar Propriedade" some da
listagem e a rota `/properties/new` responde com um aviso de acesso negado. Sem
`structures.properties.update`, o lápis do card e os botões de ação dos detalhes
somem, e a rota `/properties/[id]/edit` responde com o mesmo aviso. A interface
apenas esconde o que não foi concedido — recusar a operação continua sendo
responsabilidade do servidor.

### `createProperty(values)`

Assinatura: `createProperty(values, { roles })`. O segundo argumento é o contexto
de quem está criando.

| Entrada | Resultado |
| --- | --- |
| Formulário completo e válido | A propriedade criada, no mesmo formato que a listagem consome. |
| Campo obrigatório ausente ou inválido | `ApiRequestError` 400 `VALIDATION_ERROR`, com `details.field` apontando o campo. |
| `status: "inactive"` sem o papel `admin` | `ApiRequestError` 403 `PROPERTY_STATUS_FORBIDDEN`, com `details.field: "status"`. |
| CNPJ já cadastrado | `ApiRequestError` 409 `PROPERTY_ALREADY_EXISTS`, com `details.field: "document"`. |
| Nome `Propriedade com erro` | `ApiRequestError` 500 `INTERNAL_SERVER_ERROR`. |

A autorização roda depois de toda a validação de campo: primeiro o usuário fica
sabendo o que está errado no formulário, depois o que não lhe é permitido.

### `updateProperty(id, values)`

Assinatura: `updateProperty(id, values, { roles })`. Grava exatamente os mesmos
campos do cadastro e recusa as mesmas coisas — a validação é compartilhada.

| Entrada | Resultado |
| --- | --- |
| Formulário completo e válido | A propriedade atualizada, no mesmo formato que a listagem consome. |
| Identificador inexistente | `ApiRequestError` 404 `PROPERTY_NOT_FOUND`. |
| Papel sem `structures.properties.update` | `ApiRequestError` 403 `PROPERTY_UPDATE_FORBIDDEN`. |
| Campo obrigatório ausente ou inválido | `ApiRequestError` 400 `VALIDATION_ERROR`, com `details.field`. |
| Inativar sem o papel `admin` | `ApiRequestError` 403 `PROPERTY_STATUS_FORBIDDEN`, com `details.field: "status"`. |
| CNPJ de **outra** propriedade | `ApiRequestError` 409 `PROPERTY_ALREADY_EXISTS`. Salvar mantendo o próprio CNPJ é aceito. |
| Nome `Propriedade com erro` | `ApiRequestError` 500 `INTERNAL_SERVER_ERROR`. |

A permissão de editar é conferida **antes** da validação de campo: a recusa é da
operação inteira, não de um campo. Já a restrição de status inativo vem depois,
pela mesma razão do cadastro.

O que é restrito é a **transição**, não o status final: quem não é administrador
não pode levar uma propriedade `active` ou `implementation` para `inactive`, mas
pode salvar como `inactive` uma que já estava assim. Sem isso, o RH precisaria
reativar uma unidade desativada só para corrigir o telefone dela. Reativar é
livre — o formulário mostra "Inativa" no seletor apenas quando esse já é o status
gravado.

Colaboradores, setores e cargos não passam pelo formulário e são preservados. O
histórico ganha uma entrada `Dados cadastrais atualizados no S.U.R.A.` na data
corrente, sem apagar o que já havia.

A foto segue o que o formulário devolve: `{ isCurrent: true }` mantém a imagem
gravada, `{ uri }` troca por uma nova e `null` deixa a propriedade sem foto.

As edições ficam num mapa em memória e substituem a fixture original em
`listProperties` e `getPropertyById`. Recarregar o aplicativo volta ao estado
inicial.

### Status de uma propriedade

Os três valores válidos vivem em `src/services/properties/property-status.js`,
com os rótulos que o formulário e o card da listagem exibem:

| Valor | Rótulo |
| --- | --- |
| `active` | Ativa |
| `implementation` | Em implantação |
| `inactive` | Inativa |

O valor `review` ("Em análise") não existe mais — não há dado antigo a preservar,
porque as propriedades nunca saíram das fixtures locais. Quando o backend
assumir, confirmar se ele usa este mesmo vocabulário.

Inativar uma propriedade é privilégio do papel `admin`, no cadastro e na edição.
Permissão para criar ou editar não basta: o RH cria propriedades apenas com
`active` ou `implementation`, e não desativa nenhuma. A interface esconde a opção
e o serviço recusa, porque a função é chamável direto. **No backend real essa
autorização precisa ser validada no servidor** — o que o app faz aqui é só evitar
oferecer o que seria negado.

O que a regra impede é a transição para `inactive`, não o status em si. Uma
propriedade que já está inativa continua editável pelo RH sem mudar de status: o
seletor mostra "Inativa" porque esse é o valor gravado, e salvar assim é aceito.
Reativar é livre para qualquer perfil com permissão de editar — mas, uma vez
reativada, só um administrador a inativa de novo.

`details.field` é o que permite ao formulário levar o usuário de volta à etapa
do campo recusado. A região não é preenchida pelo usuário: vem do estado
escolhido, no mesmo vocabulário do filtro de região da listagem.

## Organização do código

```text
src/config/env.js                     isMockModeEnabled(), getMockLatencyMs(), getApiBaseUrl()
src/services/service-mode.js          selectServiceImplementation(real, mock)
src/services/mocks/
  mock-latency.js                     latência artificial e espera do cenário de timeout
  fixtures/auth-fixtures.js           contas, papéis, cenários, tokens e payload de login
  fixtures/properties-fixtures.js     dataset de propriedades
  fixtures/property-form-fixtures.js  opções do cadastro (tipos, status, estados, responsáveis)
  fixtures/permissions-fixtures.js    permissões por papel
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
- `getPropertyFormOptions()`
- `searchPropertyManagers({ query, limit })`
- `createProperty(values, { roles })`
- `updateProperty(id, values, { roles })`
- `getUserPermissions({ roles })`

As implementações real e mockada de login compartilham
`normalize-login-response.js`, então as duas produzem exatamente a mesma sessão
para o `AuthProvider`.

## O que continua real no modo mock

A persistência de sessão **não** é mockada. `expo-secure-store` no Android e iOS
e `sessionStorage` na web continuam sendo usados normalmente, porque são
armazenamento local do dispositivo e não dependem de rede.

## Limitações conhecidas

- O cadastro e a edição não enviam a foto a lugar nenhum: `createProperty` e
  `updateProperty` guardam apenas os campos que a listagem consome, e a URI
  escolhida pelo seletor fica na memória do formulário. O upload depende do
  endpoint real.
- `listProperties`, `getPropertyFormOptions`, `createProperty`,
  `updateProperty` e
  `getUserPermissions` são dados locais: o backend ainda não expõe esses
  endpoints. Por isso as duas fachadas usam a implementação local nos dois modos,
  e não alternam. Quando os endpoints existirem, basta criar `*-service.api.js` e
  trocar o re-export por `selectServiceImplementation`, como em
  `auth-service.js`. O contrato consumido pelas telas não muda.
- Não há endpoint de refresh de token, nem no mock nem na API real.
- Não existe tela ou rota que receba o token de redefinição por deep link, então
  `resetPassword` ainda não é exercitado pela interface — apenas pelos testes.
- O mock não persiste alterações entre execuções: cada início do aplicativo volta
  ao estado inicial das fixtures. Uma propriedade criada vive só na memória da
  execução atual.
