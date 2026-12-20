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
- home após o login, com tarefas prioritárias, indicadores e progresso semanal;
- menu da área autenticada e proteção das rotas por sessão.

O aplicativo inicia com o formulário de login aberto. Mesmo com uma sessão
salva, é necessário tocar em “Entrar” e autenticar novamente para abrir a home.

O envio de mensagens ao suporte, os anexos, a seleção de assunto e o conteúdo da
área autenticada ainda são parciais ou simulados. Consulte
[docs/product-status.md](docs/product-status.md) antes de assumir que um fluxo
visual está integrado ao backend.

Na home, cada toque em uma tarefa alterna **pendente → em andamento → concluída
→ pendente**. Os contadores usam as quatro tarefas locais, inclusive a exibida
por “Ver todas”; o progresso é a porcentagem de tarefas concluídas. A lista
começa com quatro pendentes e 0%, e reinicia ao remontar a tela. Busca,
notificações, lembretes e atividade recente são estáticos, sem integração.

## Tecnologias principais

- Expo SDK 58
- React Native 0.88
- React 19.3
- Expo Router
- Expo SecureStore
- JavaScript/JSX, com configuração TypeScript ainda parcial

Use sempre a [documentação versionada do Expo SDK 58](https://docs.expo.dev/versions/v58.0.0/)
ao alterar dependências, configuração ou APIs do Expo.

### Anexos do Chat (SPEC-029)

- O "+" do campo de escrever abre a folha "Anexar" (câmera, galeria até 10
  imagens, documento e áudio). Aparece para quem escreve na conversa e tem
  `files.chatAttachments.create`.
- As opções seguem a política de `getFileUploadPolicy` para `chatAttachment`:
  o tipo que o ambiente ainda não aceita fica "Em breve". Documento e áudio
  dependem do antivírus no Serviço de Arquivos de cada ambiente; sem ele, a
  política só traz imagens.
- Cada arquivo vai ao armazenamento pelo `sendFile` da SPEC-001, no máximo 3
  ao mesmo tempo, e a mensagem vai depois, com os `fileId`. Tipo e tamanho são
  recusados no aparelho antes do envio; a regra vale no servidor.
- A gravação usa o `expo-audio` (AAC em MPEG-4), para sozinha em 5 minutos e
  só existe no Android e no iOS; na web, o áudio recebido só toca. A permissão
  do microfone está no plugin `expo-audio` do `app.json`.
- As URLs dos anexos ficam só na memória (DEC-017 q4). Nos testes, o
  `__mocks__/expo-audio.js` substitui o módulo nativo.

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

   Informe só o host, sem `/api/v1`: o app acrescenta o prefixo a todas as
   chamadas (`API_PATH_PREFIX`, em `src/config/env.js`).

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
    history/    Histórico da estrutura: consultas e exportação em CSV
    mocks/      Fixtures e latência artificial do modo mock
assets/         Ícones, splash e imagens do aplicativo
docs/           Documentação técnica e operacional
```

O serviço de histórico (`src/services/history/history-service.js`, SPEC-012)
consulta o histórico da propriedade, do setor, do cargo e do setor na
propriedade e exporta o último em CSV. As telas ficam em
`src/features/history/`. As operações e os filtros estão em
[`docs/api-contract.md`](docs/api-contract.md#histórico-da-estrutura-spec-012), e
os dados simulados, em
[`docs/mocks.md`](docs/mocks.md#histórico-da-estrutura-spec-012).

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
  utilizado em `SearchFilterBar`;
- `npx tsc --noEmit` encontra arquivos do diretório local ignorado `example/` e
  não verifica adequadamente todo o código `.jsx`;
- não há testes de componentes nem CI.

Para o que ainda não é automatizado, use o checklist manual descrito em
[docs/testing.md](docs/testing.md).

O script `reset-project` existente em `package.json` não deve ser usado: o arquivo
`scripts/reset-project.js` não está presente neste repositório.

## Documentação

A fonte de verdade do projeto — requisitos, regras de negócio, ADRs, contratos
OpenAPI e Tasks — é o repositório
[`docs-sura`](https://github.com/SURA-Team/docs-sura). Os documentos abaixo
descrevem somente o código deste repositório.

- [Arquitetura](docs/architecture.md)
- [Contrato da API](docs/api-contract.md)
- [Modo mock](docs/mocks.md)
- [Segurança e dados](docs/security-and-data.md)
- [Estado do produto](docs/product-status.md)
- [Testes](docs/testing.md)
- [Releases](docs/release.md)
- [Skills de agentes](docs/skills.md)
- [Como contribuir](CONTRIBUTING.md)
- [Registros de decisões arquiteturais](docs/adr/README.md)

## Licença

Este é um projeto proprietário e confidencial da SURA Team. O código-fonte não
é open source e não pode ser copiado, modificado, distribuído ou utilizado sem
autorização expressa do titular. Consulte o arquivo [LICENSE](LICENSE) e os
[avisos de terceiros](THIRD_PARTY_NOTICES.md).
