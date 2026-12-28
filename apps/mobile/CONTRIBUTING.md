# Convenções de código do aplicativo

Como o trabalho anda — spec, partes, branch e PR — está no [AGENTS.md da raiz](../../AGENTS.md). As regras do aplicativo estão no [AGENTS.md desta pasta](AGENTS.md). Aqui ficam só as convenções de código.

- Componentes React são funções e ficam em `<Nome>/index.jsx`, dentro de
  `src/components/ui` (primitivas), `src/components/layout` (estruturas de tela)
  ou `src/features/<domínio>/components` (componentes de um domínio).
- Rotas ficam em `src/app` e seguem as convenções do Expo Router.
- Integrações externas ficam em `src/services`.
- Configuração de ambiente fica em `src/config`.
- O alias `@/*` aponta para `src/*` e é o padrão para dependências internas em
  rotas e componentes; imports relativos apenas dentro do mesmo diretório.
- Textos voltados ao usuário são escritos em português do Brasil.
- Preserve o comportamento de Android, iOS e web, ou escreva a limitação no PR.
- Nunca versione `.env.local`. Variáveis `EXPO_PUBLIC_*` são públicas e não podem
  conter segredos.
- Não existe formatador versionado. Não reformate arquivos que não são da sua
  mudança.
