# Arquitetura

## Visão geral

O S.U.R.A. é uma aplicação Expo/React Native que atende Android, iOS e web a
partir do mesmo código. A aplicação usa Expo Router, componentes funcionais React
e serviços JavaScript para comunicação com a API e persistência da sessão.

```text
Rotas (`src/app`)
        |
        v
Componentes e fluxos de interface
        |
        v
AuthProvider / hooks
        |
        v
Serviços de autenticação e HTTP
        |
        +--> API remota
        |
        +--> SecureStore (native) / sessionStorage (web)
```

## Camadas

### Rotas

- `src/app/_layout.jsx`: carrega fontes, controla a splash screen, instala o
  `AuthProvider` e declara a pilha de navegação.
- `src/app/index.jsx`: landing page e ponto de entrada dos fluxos de login, ajuda,
  recuperação de senha e suporte.
- `src/app/home.jsx`: primeira rota autenticada. O conteúdo ainda é provisório.

No estado atual, a navegação para `/home` ocorre depois de um login bem-sucedido,
mas ainda não existe um guard central para impedir acesso direto à rota nem um
redirecionamento automático após restaurar uma sessão.

### Interface

Os componentes ficam em `src/components`, um diretório por componente. Parte dos
componentes representa primitivas reutilizáveis (`Button`, `FormField`, `Icon`) e
parte representa telas ou fluxos (`AuthFlow`, `ForgotPasswordScreen`).

O `AuthFlow` mantém uma navegação interna animada entre login, recuperação de
senha, ajuda e contato com o suporte. Essa navegação interna não cria URLs ou
rotas do Expo Router.

### Estado de autenticação

`AuthProvider` é a fonte de verdade da sessão em memória. Ele expõe `session`,
`user`, `isAuthenticated`, `isRestoringSession`, `signIn()` e `signOut()`.

Ao iniciar, o provider tenta restaurar a sessão persistida. Ao autenticar, salva
tokens e metadados antes de atualizar o estado em memória. Ao sair, remove todos
os dados persistidos.

### Serviços

- `services/http/client.js`: monta URLs, serializa JSON, aplica timeout e
  normaliza falhas como `ApiRequestError`.
- `services/http/errors.js`: representa erros da API e converte falhas de login
  em mensagens voltadas ao usuário.
- `services/auth/auth-service.js`: conhece endpoints e converte a resposta da API
  para o modelo interno de sessão.
- `services/storage/token-storage.js`: persiste e restaura tokens e metadados.

## Configuração

`src/config/env.js` lê `EXPO_PUBLIC_API_BASE_URL`, exige protocolo HTTP/HTTPS e
remove barras finais. A variável é pública e deve conter somente o endereço base
da API.

`app.json` define a identidade e os plugins do projeto. Antes de uma distribuição
real, ainda precisam ser confirmados nome público e slug, pacote Android, bundle
identifier do iOS, esquema de deep link, estratégia de versões e configuração por
ambiente.

## Decisões e limitações atuais

- O armazenamento é diferente por plataforma: SecureStore em native e
  `sessionStorage` na web.
- Não há refresh automático do access token.
- Somente `sessionExpiresAt` é usado para invalidar uma sessão restaurada.
- O cliente HTTP não implementa retry.
- O fluxo de reset de senha não tem uma rota para receber o deep link.
- Cores, tipografia e espaçamentos ainda estão distribuídos pelos componentes,
  sem um módulo central de design tokens.

## Próximas decisões arquiteturais

Antes de ampliar a área autenticada, definir e registrar em `docs/adr`:

1. proteção de rotas e comportamento durante a restauração da sessão;
2. refresh, revogação e expiração de tokens;
3. deep link para redefinição de senha;
4. ambientes de desenvolvimento, homologação e produção;
5. estratégia de tipos para o código atual em JSX;
6. integração real com o canal de suporte.
