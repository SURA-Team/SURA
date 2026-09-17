# S.U.R.A. App

Aplicativo mobile e web da Rede Andrade, desenvolvido com Expo e React Native.
O repositório está em fase inicial e atualmente concentra os fluxos de acesso ao
sistema.

## Estado atual

Estão implementados:

- tela inicial e abertura do fluxo de autenticação;
- login integrado à API, com [modo mock](docs/mocks.md) para desenvolvimento sem
  backend;
- persistência local da sessão;
- solicitação de recuperação de senha;
- central de ajuda;
- painel inicial após o login, com resumo de tarefas, progresso, lembretes e
  atividades de demonstração;
- menu da área autenticada, com acesso às propriedades e saída da conta.

O envio de mensagens ao suporte, os anexos, a seleção de assunto e o conteúdo da
área autenticada ainda são parciais ou simulados. Consulte
[docs/product-status.md](docs/product-status.md) antes de assumir que um fluxo
visual está integrado ao backend.

## Tecnologias principais

- Expo SDK 57
- React Native 0.86
- React 19.2
- Expo Router
- Expo SecureStore
- JavaScript/JSX, com configuração TypeScript ainda parcial

Use sempre a [documentação versionada do Expo SDK 57](https://docs.expo.dev/versions/v57.0.0/)
ao alterar dependências, configuração ou APIs do Expo.

## Pré-requisitos

- Node.js 22.13 ou superior;
- npm;
- API de autenticação acessível pela máquina, emulador ou dispositivo usado —
  desnecessária no [modo mock](docs/mocks.md).

O projeto foi verificado localmente com Node.js 24. A versão de Node ainda não é
fixada por `.nvmrc`, `.node-version` ou pelo campo `engines`.

## Configuração local

1. Instale as dependências:

   ```bash
   npm install
   ```

2. Crie `.env.local` a partir do exemplo:

   ```powershell
   Copy-Item .env.example .env.local
   ```

3. Escolha entre desenvolver com mocks ou contra a API real.

   **Sem backend (padrão do `.env.example`):**

   ```dotenv
   EXPO_PUBLIC_USE_MOCKS=true
   ```

   Nesse modo nenhuma chamada de rede acontece, `EXPO_PUBLIC_API_BASE_URL` não é
   necessária e login, recuperação de senha, propriedades e permissões funcionam
   offline. Consulte [docs/mocks.md](docs/mocks.md) para credenciais de teste e
   cenários de erro.

   **Com a API real:**

   ```dotenv
   EXPO_PUBLIC_USE_MOCKS=false
   EXPO_PUBLIC_API_BASE_URL=http://10.0.2.2:8000
   ```

Referências usuais:

| Execução | Endereço da API |
| --- | --- |
| Emulador Android | `http://10.0.2.2:PORTA` |
| Simulador iOS | `http://localhost:PORTA` |
| Dispositivo físico | `http://IP_LOCAL_DO_COMPUTADOR:PORTA` |

Variáveis com o prefixo `EXPO_PUBLIC_` são incorporadas ao aplicativo e nunca
devem conter senhas, tokens ou outros segredos.

## Execução

```bash
npm start
```

Atalhos disponíveis:

```bash
npm run android
npm run ios
npm run web
```

O projeto usa rotas baseadas em arquivos dentro de `src/app`.

## Painel após o login

O botão **Entrar** autentica pelo serviço da `dev` (API ou modo mock), persiste
a sessão e abre `/home`, que exibe o painel criado na `feat-home-page`.
Credenciais inválidas mantêm o formulário aberto e mostram o erro de login.
As rotas `/home`, `/dashboard` e `/properties` exigem uma sessão autenticada;
`/dashboard` redireciona para `/home` para preservar o endereço antigo.
Uma sessão válida restaurada abre a área autenticada, e **Sair da conta** limpa
a sessão e retorna à tela de acesso.

O painel usa `src/components/DashboardScreen` e o `AppHeader` compartilhado com
as propriedades, preservando o menu e suas permissões. A saudação usa os dados
da sessão. Tarefas, lembretes e atividades continuam sendo exemplos locais em
`src/components/DashboardScreen/data.js`: marcar uma tarefa atualiza os contadores
e o progresso, mas essas alterações são reiniciadas quando o painel é desmontado.

## Estrutura

```text
src/
  app/          Rotas e composição das telas
  components/   Componentes compartilhados entre features
    ui/         Primitivas de interface (Button, Icon, Loading, ...)
    layout/     Estruturas de tela compartilhadas (AppHeader, ScreenBackground)
  features/     Componentes por domínio
    auth/       Fluxo de login, ajuda, recuperação de senha e suporte
    landing/    Conteúdo da tela inicial pública
    properties/ Listagem, busca e filtros de propriedades
  config/       Leitura e validação de configuração
  hooks/        Hooks compartilhados
  providers/    Estado global, incluindo autenticação
  services/     Integrações HTTP, autenticação, mocks e armazenamento
    mocks/      Fixtures e latência artificial do modo mock
assets/         Ícones, splash e imagens do aplicativo
docs/           Documentação técnica e operacional
```

## Qualidade e validação

```bash
npm test          # testes automatizados (Jest + jest-expo)
npm run lint      # ESLint com eslint-config-expo
npx tsc --noEmit  # verificação de tipos
```

Os testes cobrem a camada de serviços: seleção entre implementação real e
mockada, os cenários de login, recuperação e redefinição de senha, paginação,
pesquisa e filtros de propriedades, permissões e a garantia de que `fetch` não é
chamado no modo mock.

Lacunas conhecidas:

- `npm run lint` ainda reporta erros pré-existentes de `react-hooks` em
  `AuthFlow`, `LoginPanel` e `src/app/properties.jsx`, além de um import não
  utilizado em `PropertySearchSection`;
- `npx tsc --noEmit` encontra arquivos do diretório local ignorado `example/` e
  não verifica adequadamente todo o código `.jsx`;
- não há testes de componentes nem CI.

Para o que ainda não é automatizado, use o checklist manual descrito em
[docs/testing.md](docs/testing.md).

O script `reset-project` existente em `package.json` não deve ser usado: o arquivo
`scripts/reset-project.js` não está presente neste repositório.

## Documentação

- [Arquitetura](docs/architecture.md)
- [Contrato da API](docs/api-contract.md)
- [Modo mock](docs/mocks.md)
- [Segurança e dados](docs/security-and-data.md)
- [Estado do produto](docs/product-status.md)
- [Testes](docs/testing.md)
- [Releases](docs/release.md)
- [Como contribuir](CONTRIBUTING.md)
- [Registros de decisões arquiteturais](docs/adr/README.md)

## Licença

Este é um projeto proprietário e confidencial da SURA Team. O código-fonte não
é open source e não pode ser copiado, modificado, distribuído ou utilizado sem
autorização expressa do titular. Consulte o arquivo [LICENSE](LICENSE) e os
[avisos de terceiros](THIRD_PARTY_NOTICES.md).
