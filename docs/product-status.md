# Estado do produto

Atualizado em 18 de setembro de 2026.

Este inventário diferencia interface pronta de integração funcional. Atualize-o
sempre que um fluxo mudar de estado.

## Legenda

- **Implementado:** fluxo principal integrado no código atual.
- **Parcial:** há integração, mas faltam partes essenciais.
- **Simulado:** a interface responde localmente, sem operação real correspondente.
- **Planejado:** estrutura ou intenção presente, sem fluxo utilizável.

## Funcionalidades

| Área | Estado | Observação |
| --- | --- | --- |
| Landing page | Implementado | Abre o painel de autenticação |
| Login | Implementado | Chama `/auth/login`, persiste a sessão e navega para `/home` |
| Modo mock de desenvolvimento | Implementado | `EXPO_PUBLIC_USE_MOCKS=true` faz o app rodar offline; ver [mocks.md](mocks.md) |
| Restauração da sessão | Implementado | Aguarda a leitura da sessão e abre a área autenticada quando ela é válida |
| Logout | Parcial | Limpa a sessão local; não há revogação remota |
| Recuperação de senha | Parcial | Solicita o link, mas o app não conclui o reset |
| Ajuda/FAQ | Implementado | Conteúdo local e estático |
| Contato com suporte | Simulado | Mostra confirmação sem enviar os dados |
| Seleção de assunto | Simulado | Campo visual sem seletor |
| Anexo de imagem | Simulado | Botão visual sem seleção ou upload |
| Home autenticada | Simulado | Painel após o login, com tarefas, progresso, lembretes e atividades locais; menu e logout integrados |
| Listagem de propriedades | Simulado | Busca, filtros e paginação sobre dados locais |
| Detalhes da propriedade | Simulado | Dados cadastrais, setores, resumo e histórico locais |
| Cadastro de propriedades | Simulado | Quatro etapas com validação; grava só na memória da execução |
| Edição de propriedades | Simulado | Por seção (dados gerais, endereço, contato ou foto), salva uma de cada vez; a alteração vive na memória da execução |
| Inativação de propriedade | Simulado | Confirmação digitando o nome; exige desvincular os colaboradores antes |
| Colaboradores vinculados | Simulado | Lista, busca, mover e inativar colaboradores; abre pelos detalhes e pela inativação. Esboço, ainda sem desenho |
| Listagem de setores | Simulado | Gráfico de presença (propriedades ou colaboradores), busca, filtros, paginação e exportação em CSV sobre dados locais; "Ver detalhes" aguarda a tela de detalhes |
| Foto da propriedade | Parcial | Câmera e galeria reais via `expo-image-picker`; falta o upload |
| Menu e permissões | Parcial | Permissões resolvidas por papel; `admin` e `hr` cadastram e editam propriedades |
| Proteção de rotas | Implementado | Guard central exige sessão para home, dashboard e propriedades |
| Refresh de token | Planejado | Refresh token é armazenado, mas não utilizado |
| Deep link de reset | Planejado | O scheme existe, sem rota de conclusão |

## Próximos marcos sugeridos

### M1 — Base de engenharia reproduzível

- ~~configurar ESLint sem instalação interativa~~ — feito: `eslint.config.js`
  versionado, com `eslint` e `eslint-config-expo` em `devDependencies`;
- corrigir os erros de `react-hooks` reportados em `AuthFlow` e `LoginPanel`
  (o padrão `useState(() => new Animated.Value(...))` usado em `AppHeader` e nos
  componentes do cadastro de propriedades não dispara a regra);
- corrigir o escopo do TypeScript;
- remover ou corrigir o script `reset-project`;
- fixar a versão suportada de Node;
- adicionar CI com validações mínimas (`npm run lint` e `npm test` já existem).

### M2 — Autenticação completa

- ~~proteger as rotas~~ — feito no navegador raiz;
- ~~tratar restauração antes de renderizar a navegação~~ — feito;
- definir refresh e revogação;
- concluir reset de senha via deep link;
- alinhar recuperação por e-mail versus telefone.

### M3 — Suporte funcional

- escolher e integrar o serviço de atendimento;
- validar os campos;
- implementar assunto e anexos;
- definir tratamento e retenção dos dados;
- confirmar SLA exibido ao usuário.

### M4 — Primeira distribuição

- substituir identificadores provisórios;
- configurar ambientes e EAS;
- validar ícones e splash;
- concluir testes de dispositivo e acessibilidade;
- aprovar termos e política de privacidade.

## Responsáveis e datas

Responsáveis, prioridades de negócio e datas-alvo não podem ser inferidos do
repositório e devem ser preenchidos pelo time de produto.
