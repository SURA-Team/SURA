# Welcome to your Expo app 👋

This is an [Expo](https://expo.dev) project created with [`create-expo-app`](https://www.npmjs.com/package/create-expo-app).

## Get started

1. Install dependencies

   ```bash
   npm install
   ```

2. Start the app

   ```bash
   npx expo start
   ```

In the output, you'll find options to open the app in a

- [development build](https://docs.expo.dev/develop/development-builds/introduction/)
- [Android emulator](https://docs.expo.dev/workflow/android-studio-emulator/)
- [iOS simulator](https://docs.expo.dev/workflow/ios-simulator/)
- [Expo Go](https://expo.dev/go), a limited sandbox for trying out app development with Expo

You can start developing by editing the files inside the **src/app** directory. This project uses [file-based routing](https://docs.expo.dev/router/introduction).

## Organização da tela inicial do painel

O botão **Entrar** chama `handleLogin` em `src/app/index.jsx`, que abre a rota `/dashboard` com o Expo Router.

- `src/app/dashboard.jsx`: rota do painel e navegação de saída.
- `src/components/DashboardScreen/index.jsx`: monta a tela e controla as tarefas, os contadores e o menu.
- `src/components/DashboardScreen/data.js`: nome, tarefas, lembretes e atividades de exemplo.
- `src/components/DashboardHeader/index.jsx`: cabeçalho com logo, ícones estáticos de busca e notificações e menu funcional.
- `src/components/DashboardCard/index.jsx`: estrutura visual compartilhada pelos cartões.
- `src/components/TaskSummary/index.jsx`: contadores de tarefas.
- `src/components/WeeklyProgress/index.jsx`: gráfico de progresso semanal.
- `src/components/ReminderList/index.jsx`: próximos compromissos.
- `src/components/PriorityTasks/index.jsx`: tarefas com marcação de conclusão e botão “Ver todas”.
- `src/components/RecentActivity/index.jsx`: atividades estáticas da referência, sem novos registros ao marcar tarefas.

Os componentes seguem o padrão de pastas com `index.jsx` e estilos em `StyleSheet.create`. O painel reutiliza `Logo`, `Icon` e `AppModal`.

Esta etapa é uma demonstração visual: **Entrar ainda não valida credenciais**. As alterações nas tarefas ficam apenas na memória e são reiniciadas ao sair ou recarregar. A integração com uma API fica para uma próxima etapa.

Todas as tarefas começam desmarcadas: **Pendentes** conta essas tarefas desde o início, e **Concluídas** começa em zero. Marcar move uma tarefa de Pendentes para Concluídas; desmarcar faz o caminho inverso. **Andamento** permanece em zero porque a lista não possui uma ação para esse estado. A contagem inclui também as tarefas exibidas por “Ver todas”. O progresso semanal usa `concluídas / (pendentes + concluídas) × 100`: com quatro pendentes fica em 0%, com uma concluída e três pendentes em 25%, e com todas concluídas em 100%. Se não houver tarefas, fica em 0%.

## Get a fresh project

When you're ready, run:

```bash
npm run reset-project
```

This command will move the starter code to the **app-example** directory and create a blank **app** directory where you can start developing.

### Other setup steps

- To set up ESLint for linting, run `npx expo lint`, or follow our guide on ["Using ESLint and Prettier"](https://docs.expo.dev/guides/using-eslint/)
- If you'd like to set up unit testing, follow our guide on ["Unit Testing with Jest"](https://docs.expo.dev/develop/unit-testing/)
- Learn more about the TypeScript setup in this template in our guide on ["Using TypeScript"](https://docs.expo.dev/guides/typescript/)

## Learn more

To learn more about developing your project with Expo, look at the following resources:

- [Expo documentation](https://docs.expo.dev/): Learn fundamentals, or go into advanced topics with our [guides](https://docs.expo.dev/guides).
- [Learn Expo tutorial](https://docs.expo.dev/tutorial/introduction/): Follow a step-by-step tutorial where you'll create a project that runs on Android, iOS, and the web.

## Join the community

Join our community of developers creating universal apps.

- [Expo on GitHub](https://github.com/expo/expo): View our open source platform and contribute.
- [Discord community](https://chat.expo.dev): Chat with Expo users and ask questions.
