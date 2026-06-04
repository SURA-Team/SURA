# Frontend SURA

## Visao geral

Aplicacao frontend em `React + Vite + TypeScript`.

Atualmente, a aplicacao renderiza a tela de Login como fluxo principal do frontend, com:

- layout em duas areas no desktop
- area visual/decorativa responsiva
- formulario de autenticacao integrado ao endpoint `/auth/login`
- tratamento visual de erros com alert em overlay
- estados visuais de erro nos inputs
- alternancia de visibilidade da senha
- testes automatizados com `Vitest` e `Testing Library`

## Funcionalidades implementadas na LoginPage

- titulo `Acesso ao sistema`
- campo `E-mail`
- campo `Senha`
- botao `Acessar`
- links `Esqueci minha senha` e `Precisa de ajuda?`
- envio de login via `POST` para `/auth/login`
- loading no submit com bloqueio de multiplos envios
- alert visual animado para falhas de login
- fechamento automatico do alert em 3 segundos
- persistencia do estado visual dos inputs ate nova interacao do usuario
- alternancia de senha entre oculto e visivel com botao acessivel

## Estrutura principal

- `src/App.tsx`: entrada atual da aplicacao
- `src/app/pages/login/login-page.tsx`: tela de Login
- `src/app/pages/login/login-page.css`: estilos da tela
- `src/app/pages/login/map-login-error.ts`: mapeamento de erros da API para estados visuais
- `src/app/services/auth/login.ts`: chamada de login
- `src/app/components/ui/input/input.tsx`: input reutilizavel
- `src/app/components/ui/button/button.tsx`: botao reutilizavel

## Scripts

```bash
npm run dev
npm run build
npm run preview
npm test
npm run test:watch
npm run storybook
npm run build-storybook
```

## Variaveis de ambiente

Use o arquivo `.env.example` como base para criar o seu `.env`.

```env
VITE_APP_TITLE=SURA Frontend
VITE_API_BASE_URL=http://localhost:8000
VITE_APP_ENV=development
```

## Execucao local

```bash
npm install
npm run dev
```

O Vite iniciara o frontend localmente.

## Login

O formulario envia:

```json
{
  "Email": "usuario@teste.com",
  "Password": "senhaTeste123"
}
```

para:

```text
${VITE_API_BASE_URL}/auth/login
```

### Tratamento de erro

O frontend mapeia falhas de login para estados visuais amigaveis:

- `danger`: credenciais invalidas ou erro inesperado
- `warning`: usuario inativo, bloqueado ou sem acesso ativo quando esse sinal estiver disponivel

Mensagens tecnicas da API nao sao exibidas diretamente para o usuario.

## Campo de senha

O campo de senha possui:

- estado inicial com `type="password"`
- botao acessivel para `Mostrar senha`
- alternancia para `Ocultar senha`
- preservacao do valor digitado durante a troca

## Responsividade

- desktop: divisao visual lateral + card de login
- tablet e mobile: fundo decorativo adaptado, com formulario centralizado

## Testes

```bash
npm test
```

Os testes atuais cobrem:

- renderizacao inicial da LoginPage
- preenchimento dos campos
- alternancia de visibilidade da senha
- envio do formulario
- loading e bloqueio de multiplos submits
- erros de credenciais invalidas
- erros de usuario inativo/sem acesso
- erro inesperado
- reset do feedback visual
- desaparecimento do alert apos 3 segundos
- acessibilidade basica

O setup de testes fica em:

- `src/test/setup.ts`

## Build e preview

```bash
npm run build
npm run preview
```

O build de producao e gerado em `dist/build`.

## Storybook

Para abrir a documentacao local:

```bash
npm run storybook
```

Para gerar a versao estatica:

```bash
npm run build-storybook
```

## Validacao recomendada

```bash
npm test
npm run lint
npm run build
```
