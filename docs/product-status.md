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
| Tela de acesso | Implementado | Inicia com o formulário de login aberto; mantém a apresentação ao voltar |
| Login | Implementado | Chama `/api/v1/auth/login`, persiste a sessão e navega para `/home` |
| Modo mock de desenvolvimento | Implementado | `EXPO_PUBLIC_USE_MOCKS=true` faz o app rodar offline; ver [mocks.md](mocks.md) |
| Restauração da sessão | Implementado | Restaura os dados armazenados, mas exige novo login ao iniciar para liberar a área autenticada |
| Logout | Implementado | Limpa a sessão local e encerra a sessão no servidor (`/api/v1/auth/logout`) em segundo plano |
| Recuperação de senha | Parcial | Solicita o link, mas o app não conclui o reset |
| Ajuda/FAQ | Implementado | Conteúdo local e estático |
| Contato com suporte | Simulado | Mostra confirmação sem enviar os dados |
| Seleção de assunto | Simulado | Campo visual sem seletor |
| Anexo de imagem | Simulado | Botão visual sem seleção ou upload |
| Home autenticada | Simulado | Painel com quatro tarefas locais: cada toque alterna pendente, andamento e concluída; contadores e progresso refletem todas as tarefas, inclusive as recolhidas |
| Lembretes, atividade recente, busca e notificações | Simulado | Conteúdo estático; busca e notificações são apenas visuais |
| Listagem de propriedades | Simulado | Busca, filtros e paginação sobre dados locais |
| Detalhes da propriedade | Simulado | Dados cadastrais, setores, resumo e histórico locais |
| Cadastro de propriedades | Simulado | Quatro etapas com validação; grava só na memória da execução |
| Edição de propriedades | Simulado | Por seção (dados gerais, endereço, contato ou foto), salva uma de cada vez; a alteração vive na memória da execução |
| Inativação de propriedade | Simulado | Confirmação digitando o nome; exige desvincular os colaboradores antes |
| Colaboradores vinculados | Simulado | Lista, busca, mover e inativar colaboradores; abre pelos detalhes e pela inativação. Esboço, ainda sem desenho |
| Listagem de setores | Simulado | Gráfico de presença (propriedades ou colaboradores), busca, filtros, paginação e exportação em CSV sobre dados locais; "Ver detalhes" aguarda a tela de detalhes |
| Lista e detalhe de usuários | Simulado | Busca, filtros (situação, propriedade, setor, cargo e data de cadastro), paginação e detalhe com CPF e endereço só com `users.personalData.read` (TASK-USER-008); dados locais até a TASK-USER-006 |
| Convite de funcionário | Simulado | Formulário com campos travados pelo escopo, confirmação do ano de admissão, e-mail em uso e falha no envio; dados locais até a TASK-USER-005. O escopo da permissão vem do mock: o contrato ainda não tem a operação |
| Convites pendentes | Simulado | Lista de quem convidou, com reenvio e cancelamento sobre dados locais |
| Primeiro acesso com senha temporária | Parcial | Login com `passwordChangeRequired` leva à troca obrigatória ("Crie uma nova senha"), que chama `changePassword` da Auth API no modo real; no mock, a senha temporária é `Convite@2026` |
| Autocadastro | Simulado | Quatro etapas (Dados, Endereço, Perfil e Revisão), consulta de CEP, foto e conclusão sobre dados locais; o app fica bloqueado até concluir |
| Inativação de usuário | Simulado | Motivo obrigatório e confirmação; dados locais até a TASK-USER-007 |
| Lista e busca de arquivos | Implementado | Busca por nome, filtros de tipo, responsável e data de envio, chips e paginação; o cartão mostra quem enviou (TASK-ARQ-005). Sem backend de busca ainda; o nome do responsável, no filtro e no cartão, só vem no mock |
| Envio de arquivo | Implementado | Três etapas, envio em duas etapas pela URL assinada e acompanhamento até liberado ou recusado (TASK-ARQ-005). Só imagens, como o contrato; o aviso ao fim da verificação fora da tela ainda não foi definido |
| Pré-visualização de arquivo | Implementado | Imagem pelo acesso de leitura de 15 minutos, tipo, data e responsável pelo envio (o nome só vem no mock), com os estados em verificação, sem permissão, acesso expirado, indisponível e erro (TASK-ARQ-005) |
| Foto da propriedade | Parcial | Câmera e galeria reais via `expo-image-picker`; falta o upload |
| Menu e permissões | Parcial | Permissões resolvidas por papel; `admin` e `hr` cadastram e editam propriedades |
| Proteção de rotas | Implementado | `Stack.Protected` governa home, propriedades, setores, usuários e arquivos pela sessão; autorização de operações continua no servidor |
| Refresh de token e desbloqueio local | Parcial | Retomada com biometria ou PIN e renovação única (TASK-AUTH-019); contra a API real só funciona com a sessão ainda ativa até a TASK-AUTH-015. Web sem identificador de dispositivo |
| Deep link de reset | Planejado | O scheme existe, sem rota de conclusão |

## Próximos marcos sugeridos

O planejamento oficial está nas Tasks do `docs-sura`, em
[`docs/09-tasks/frontend`](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/frontend). Os marcos abaixo são
sugestões técnicas deste repositório e não substituem as Tasks: um item sem Task
correspondente precisa virar Task no `docs-sura` antes de ser executado.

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

- validar expiração durante o uso do aplicativo;
- aplicar refresh e revogação conforme o ADR-005;
- concluir a redefinição de senha em três etapas, conforme o ADR-014, que
  substitui o deep link;
- restringir a recuperação ao e-mail, conforme o ADR-014;
- acompanhar a migração para `camelCase` e `/api/v1`
  ([TASK-AUTH-024](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/frontend/task-auth-024-acompanhar-migracao-no-aplicativo.md)).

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
