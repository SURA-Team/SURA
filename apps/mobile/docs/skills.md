# Skills de agentes

O repositório versiona cinco skills em `.claude/skills/`. Uma skill é um pacote
de instruções e referências em Markdown que o Claude Code carrega quando a tarefa
pede aquele conhecimento.

| Skill | Origem | Assunto |
| --- | --- | --- |
| `expo-router` | [`expo/skills`](https://github.com/expo/skills) | Rotas por arquivo, grupos, rotas dinâmicas, Stack nativa, modais, form sheets, NativeTabs, cabeçalhos e barras de busca |
| `expo-native-ui` | [`expo/skills`](https://github.com/expo/skills) | Telas com aparência nativa: cores semânticas, controles nativos, SF Symbols, mídia, efeitos visuais, gradientes, armazenamento e layout responsivo |
| `expo-data-fetching` | [`expo/skills`](https://github.com/expo/skills) | Requisições de rede: `fetch`, tratamento de erro, cache, uso offline, estados de carregamento, vazio e erro, loaders do Expo Router |
| `expo-upgrade` | [`expo/skills`](https://github.com/expo/skills) | Atualização de versão do SDK do Expo e correção de dependências |
| `react-native-best-practices` | [`callstackincubator/agent-skills`](https://github.com/callstackincubator/agent-skills) | Desempenho: FPS, tempo de abertura, tamanho do bundle, vazamento de memória, re-renderizações, animações e listas |

Todas foram escritas em inglês e contêm só texto e imagens, sem scripts. Outros
agentes, como Codex e Copilot, leem skills de pastas próprias e não carregam
`.claude/skills/` automaticamente.

## Como usar

No dia a dia, você não precisa chamar as skills: o Claude Code as carrega sozinho
quando o pedido combina com a descrição de uma delas. Para garantir que uma skill
seja usada, chame-a pelo nome.

1. Abra o Claude Code (terminal, app desktop ou extensão da IDE) na pasta do
   `sura-app`.
2. Comece uma sessão nova. Skills adicionadas durante uma sessão aberta só
   aparecem na próxima.
3. Peça a tarefa normalmente, por exemplo: “crie a rota de detalhe do setor como
   form sheet”. O agente reconhece que é assunto de `expo-router` e lê a skill
   antes de escrever o código.
4. Para forçar uma skill, digite `/` seguido do nome no início da mensagem, por
   exemplo `/expo-data-fetching revise o tratamento de erro do serviço de
   propriedades`, ou escreva “use a skill expo-data-fetching”.

Para confirmar que o agente leu a skill, procure a chamada da ferramenta Skill no
histórico da sessão. Se ela não aparecer em uma tarefa em que deveria, chame a
skill pelo nome.

## Quando usar cada uma

Escolha a skill pelo tipo de trabalho. Numa tarefa que cruza assuntos, como uma
tela nova que busca dados, o agente pode usar mais de uma.

| Skill | Use quando | Exemplo de pedido |
| --- | --- | --- |
| `expo-router` | Criar ou mudar rotas em `src/app`, navegação entre telas, abas, modais, cabeçalhos | “Adicione a rota de edição de setor dentro do grupo de propriedades, abrindo como modal” |
| `expo-native-ui` | Montar ou ajustar a aparência de telas e componentes, ícones, imagens, efeitos visuais | “Ajuste a lista de propriedades para usar cores semânticas e ícones do `expo-symbols`” |
| `expo-data-fetching` | Escrever ou corrigir chamadas em `src/services`, tratar erro de rede, estados de carregamento, vazio e erro | “Revise o serviço de setores: falta o estado de erro quando a API devolve 403” |
| `expo-upgrade` | Atualizar o SDK do Expo ou resolver conflito de versão de dependência | “Verifique o que muda para subir do SDK 58 para o próximo e liste as dependências afetadas” |
| `react-native-best-practices` | Investigar lentidão, travamentos, listas pesadas, re-renderizações, tamanho do app | “A lista de propriedades trava ao rolar com muitos itens; encontre a causa” |

As skills ensinam como fazer no Expo e no React Native, mas não sabem o que o
SURA precisa. O que fazer continua vindo da Task, como descreve a seção seguinte.

## Regras do projeto

As skills não substituem as fontes oficiais do SURA. Quando houver conflito, vale
esta ordem:

1. Task, Feature Spec, regras, requisitos, ADRs e contratos aprovados no
   [`docs-sura`](https://github.com/SURA-Team/docs-sura) definem o que fazer e
   como a arquitetura funciona.
2. A [documentação do Expo SDK 58](https://docs.expo.dev/versions/v58.0.0/)
   define o uso das APIs do Expo, como exige o [`AGENTS.md`](../AGENTS.md).
3. As skills entram depois, como boas práticas para o que as duas fontes acima
   não cobrem.

Na prática:

- Se uma skill sugerir uma biblioteca que o projeto não usa (React Query,
  NativeWind, FlashList), não a adicione por conta própria. Uma dependência nova é
  decisão de Task ou ADR.
- Se uma skill contradisser um ADR ou o contrato OpenAPI, siga o ADR ou o
  contrato e registre a divergência no pull request.
- As convenções do [`CONTRIBUTING.md`](../CONTRIBUTING.md) continuam valendo.
- Antes do pull request, rode `npm test`, `npm run lint` e `npx tsc --noEmit`,
  como em qualquer entrega.

## Manutenção

As skills do repositório são cópias congeladas: só mudam quando alguém as
atualiza em um pull request.

Para atualizar uma skill:

1. Crie uma branch a partir da `dev`.
2. Baixe a versão nova da origem (tabela do início) e substitua a pasta inteira
   em `.claude/skills/<nome>`.
3. Revise o diff no pull request: é texto que vai orientar os agentes de toda a
   equipe.

Para adicionar ou remover uma skill, abra um pull request que também atualize a
tabela do início deste documento e o aviso de licença da origem em
[`THIRD_PARTY_NOTICES.md`](../THIRD_PARTY_NOTICES.md). Só adicione skills cuja
licença permita a cópia.

## Skills pessoais

Skills pessoais são opcionais e ficam só na sua máquina. Instale com o CLI do
[skills.sh](https://skills.sh/), um pacote por comando:

```bash
npx -y skills add <dono/repositório@skill> -g -y
```

O `-g` instala para o seu usuário, fora do repositório. As skills pessoais valem
em todos os seus projetos e não chegam ao resto da equipe. Antes de instalar,
confira na página da skill no skills.sh o número de instalações, a fonte e a
avaliação de segurança.

Algumas skills foram avaliadas e ficaram fora do repositório:

| Skill | Por que ficou fora |
| --- | --- |
| `react-native-testing` | Depende do `@testing-library/react-native`, que o projeto ainda não usa |
| `maestro-mobile-testing` | Testes e2e com Maestro ainda não foram adotados |
| `expo-design-system` | Depende de a equipe formalizar os tokens de tema |
| `vercel-react-native-skills` | Repete boa parte da `react-native-best-practices` |
