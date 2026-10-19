# Como contribuir

## Antes de começar

1. Leia o [README](README.md) e a [arquitetura](docs/architecture.md).
2. Consulte a [documentação exata do Expo SDK 57](https://docs.expo.dev/versions/v57.0.0/)
   antes de alterar código, configuração ou dependências do Expo.
3. Verifique o [estado do produto](docs/product-status.md) para distinguir fluxos
   integrados de protótipos.
4. Leia a Task correspondente no [`docs-sura`](https://github.com/SURA-Team/docs-sura/tree/main/docs/09-tasks)
   e as fontes que ela cita. Requisitos, regras, ADRs e contratos vêm de lá.
5. Confirme o contrato na OpenAPI do `docs-sura` ao alterar autenticação ou HTTP;
   [docs/api-contract.md](docs/api-contract.md) descreve como o app o consome hoje.

## Configuração

Siga a configuração local do README e nunca versione `.env.local`. Variáveis
`EXPO_PUBLIC_*` são públicas e não podem conter segredos.

## Escopo das mudanças

- Faça mudanças pequenas e relacionadas a um único objetivo.
- Não misture refatoração ampla com alteração funcional sem necessidade.
- Preserve o comportamento de Android, iOS e web ou registre explicitamente a
  limitação.
- Não altere contratos de API por suposição; alinhe com o backend.
- Atualize documentação e checklist sempre que o comportamento mudar.

## Convenções atuais

- Componentes React são funções e ficam em `<Nome>/index.jsx`, dentro de
  `src/components/ui` (primitivas), `src/components/layout` (estruturas de tela)
  ou `src/features/<domínio>/components` (componentes de um domínio).
- Rotas ficam em `src/app` e seguem as convenções do Expo Router.
- Integrações externas ficam em `src/services`.
- Configuração de ambiente fica em `src/config`.
- O alias `@/*` aponta para `src/*` e é o padrão para dependências internas em
  rotas e componentes; imports relativos apenas dentro do mesmo diretório.
- Textos voltados ao usuário são escritos em português do Brasil.

Não existe ainda um formatador ou guia de estilo formal versionado. Evite
reformatar arquivos não relacionados.

## Skills de agentes

`.claude/skills` guarda skills de terceiros que o Claude Code carrega neste
repositório:

| Skill | Origem |
| --- | --- |
| `expo-router` | [`expo/skills`](https://github.com/expo/skills) |
| `expo-native-ui` | [`expo/skills`](https://github.com/expo/skills) |
| `expo-data-fetching` | [`expo/skills`](https://github.com/expo/skills) |
| `expo-upgrade` | [`expo/skills`](https://github.com/expo/skills) |
| `react-native-best-practices` | [`callstackincubator/agent-skills`](https://github.com/callstackincubator/agent-skills) |

As skills são cópias congeladas. Para atualizá-las, troque a pasta pela versão
nova da origem e revise o diff no pull request. Quando uma skill divergir da
documentação do Expo SDK 57 ou de um ADR aprovado no `docs-sura`, valem a
documentação e o ADR.

## Commits e pull requests

Use mensagens curtas e orientadas ao resultado. O histórico atual utiliza
prefixos como `feat:` e `fix:`; mantenha esse padrão enquanto o time não definir
outro.

O pull request deve informar:

- problema e solução;
- plataformas afetadas;
- como a mudança foi validada;
- imagens ou vídeo para alterações visuais;
- mudanças de API, ambiente, armazenamento ou permissões;
- documentação atualizada;
- riscos e pendências conhecidas.

## Definição de pronto

- [ ] Fluxo principal e falhas foram verificados.
- [ ] Android, iOS e web foram considerados.
- [ ] Não foram adicionados segredos ou dados pessoais.
- [ ] Contratos e variáveis estão documentados.
- [ ] Testes foram adicionados ou a ausência foi justificada.
- [ ] Checklist manual aplicável foi executado.
- [ ] Mudança visual passou por acessibilidade básica.
- [ ] Documentação continua consistente com o código.
- [ ] Não há arquivos gerados ou configurações locais no commit.

## Limitações temporárias da validação

No estado atual, lint, tipos e testes ainda não formam uma pipeline confiável.
Consulte [docs/testing.md](docs/testing.md) e não declare essas verificações como
aprovadas até que os scripts sejam corrigidos e executados com sucesso.
