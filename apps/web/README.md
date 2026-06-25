# Frontend SURA

## Visão Geral

Aplicação web em React + Vite + TypeScript. Responsável pela interface do usuário do sistema SURA.

---

## Telas Implementadas

| Rota                          | Tela                                            |
|-------------------------------|-------------------------------------------------|
| `/`                           | Login                                           |
| `/esqueci-minha-senha`        | Solicitação de reset de senha + confirmação     |
| `/reset-password?token=...`   | Criação de nova senha via token de reset        |
| `/dashboard`                  | Área autenticada (próximo módulo de entrega)    |

---

## Estrutura Principal

```text
src/
├── App.tsx                                   # Roteamento por pathname
└── app/
    ├── pages/
    │   ├── login/
    │   │   ├── login-page.tsx
    │   │   ├── login-page.css
    │   │   ├── login-page.test.tsx
    │   │   └── map-login-error.ts
    │   ├── forgot-password/
    │   │   ├── forgot-password-page.tsx
    │   │   ├── forgot-password-page.css
    │   │   └── forgot-password-page.test.tsx
    │   ├── reset-password/
    │   │   ├── reset-password-page.tsx
    │   │   ├── reset-password-page.css
    │   │   └── reset-password-page.test.tsx
    │   └── dashboard/
    │       ├── dashboard-page.tsx
    │       └── dashboard-page.css
    ├── services/auth/
    │   ├── login.ts
    │   ├── forgot-password.ts
    │   └── reset-password.ts
    └── components/ui/
        ├── input/input.tsx
        └── button/button.tsx
```

---

## Funcionalidades Implementadas

### Tela de Login (`/`)

- Campo `E-mail` e campo `Senha`
- Botão `Acessar o sistema`
- Link `Esqueci minha senha`
- Alternância de visibilidade da senha com botão acessível
- Envio via `POST /auth/login`
- Alert animado para falhas de login (fecha automaticamente após 3 segundos)
- Bloqueio de múltiplos envios durante o carregamento
- Layout em duas colunas no desktop; fundo decorativo adaptado em mobile

### Tela de Solicitação de Reset (`/esqueci-minha-senha`)

- Campo de e-mail ou número de telefone
- Envio via `POST /auth/password/forgot`
- Resposta genérica (não revela se o e-mail existe)
- Tela de confirmação após envio com opção de reenvio
- Cooldown de 30 segundos entre reenvios

### Tela de Nova Senha (`/reset-password?token=...`)

- Token lido da query string no momento da montagem da página
- Bloco visual de regras da senha (mínimo 8 caracteres, letra maiúscula, número)
- Campos `Nova senha` e `Confirmar nova senha` com botão de olhinho
- Envio via `POST /auth/password/reset` com `{ "ResetToken": "...", "NewPassword": "..." }`
- Exibe estado de "Link inválido ou expirado" quando o token está ausente
- Redireciona para o login após sucesso

### Tela de Dashboard (`/dashboard`)

- Exibe confirmação de autenticação bem-sucedida
- Área em desenvolvimento; será expandida no próximo módulo de entrega

---

## Scripts

```bash
npm run dev            # Servidor de desenvolvimento Vite
npm run build          # Build de produção (TypeScript + Vite)
npm run preview        # Preview do build de produção
npm test               # Executa os testes uma única vez (Vitest)
npm run test:watch     # Executa os testes em modo watch
npm run lint           # Lint com ESLint
npm run storybook      # Storybook local na porta 6006
npm run build-storybook # Gera o build estático do Storybook
```

---

## Variáveis de Ambiente

Use o arquivo `.env.example` como base para criar o seu `.env` local.

```env
VITE_APP_TITLE=SURA Frontend
VITE_API_BASE_URL=http://localhost:8000
VITE_APP_ENV=development
```

A variável `VITE_API_BASE_URL` define a URL base da API consumida pelo frontend. Em desenvolvimento local, aponta para `http://localhost:8000`.

---

## Execução Local

```bash
npm install
npm run dev
```

O Vite iniciará o servidor em `http://localhost:5173`.

---

## Integração com a API

Todas as chamadas à API são feitas pelos services em `src/app/services/auth/`. Cada service segue o mesmo padrão: função assíncrona que lança um erro tipado em caso de falha.

**Login:**

```json
POST /auth/login
{ "Email": "usuario@exemplo.com", "Password": "Senha@123" }
```

**Solicitar reset:**

```json
POST /auth/password/forgot
{ "Email": "usuario@exemplo.com" }
```

**Confirmar nova senha:**

```json
POST /auth/password/reset
{ "ResetToken": "<token-do-email>", "NewPassword": "NovaSenha@123" }
```

---

## Testes

```bash
npm test
```

**Cobertura atual:**

- `login-page.test.tsx`: renderização, preenchimento de campos, alternância de senha, envio, loading, erros de credenciais, usuário inativo, erro inesperado, reset de feedback, desaparecimento do alert
- `forgot-password-page.test.tsx`: renderização, envio, tela de confirmação, reenvio, cooldown
- `reset-password-page.test.tsx`: renderização, leitura do token, link inválido, validações de senha, confirmação de senha, payload correto, bloqueio de múltiplos submits, redirect após sucesso, mensagem de erro da API

---

## Build e Preview

```bash
npm run build
npm run preview
```

O build de produção é gerado em `dist/build`.

---

## Storybook

```bash
npm run storybook          # Abre a documentação local de componentes
npm run build-storybook    # Gera a versão estática
```

---

## Validação Recomendada

```bash
npm test
npm run lint
npm run build
```
