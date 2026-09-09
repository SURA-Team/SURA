# S.U.R.A. App

Aplicativo mobile e web da Rede Andrade, desenvolvido com Expo e React Native.
O repositório está em fase inicial e atualmente concentra os fluxos de acesso ao
sistema.

## Estado atual

Estão implementados:

- tela inicial e abertura do fluxo de autenticação;
- login integrado à API;
- persistência local da sessão;
- solicitação de recuperação de senha;
- central de ajuda;
- estrutura inicial da área autenticada e do menu.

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
- API de autenticação acessível pela máquina, emulador ou dispositivo usado.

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

3. Ajuste `EXPO_PUBLIC_API_BASE_URL` para o ambiente usado:

   ```dotenv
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

## Estrutura

```text
src/
  app/          Rotas e composição das telas
  components/   Componentes visuais e fluxos de interface
  config/       Leitura e validação de configuração
  hooks/        Hooks compartilhados
  providers/    Estado global, incluindo autenticação
  services/     Integrações HTTP, autenticação e armazenamento
assets/         Ícones, splash e imagens do aplicativo
docs/           Documentação técnica e operacional
```

## Qualidade e validação

Ainda não existe uma rotina completa e reproduzível de validação:

- `npm run lint` está declarado, mas falta versionar a configuração e as
  dependências do ESLint;
- `npx tsc --noEmit` encontra arquivos do diretório local ignorado `example/` e
  não verifica adequadamente todo o código `.jsx`;
- ainda não há testes automatizados ou CI.

Até essas lacunas serem resolvidas, use o checklist manual descrito em
[docs/testing.md](docs/testing.md).

O script `reset-project` existente em `package.json` não deve ser usado: o arquivo
`scripts/reset-project.js` não está presente neste repositório.

## Documentação

- [Arquitetura](docs/architecture.md)
- [Contrato da API](docs/api-contract.md)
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
