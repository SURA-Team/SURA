# Estado do produto

Atualizado em 22 de outubro de 2026.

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
| Recuperação de senha | Parcial | Três etapas do ADR-014 (AUTH 03.1 a 03.3, TASK-AUTH-033): pedido do código com resposta neutra, verificação do código de seis dígitos com reenvio após 60 s e nova senha com a política do ADR-006. Integrada ao contrato e ao mock; sem validação contra o backend real (TASK-AUTH-027). Textos de erro do código e do token, reenvio e conclusão são propostos, à espera de Produto/UX |
| Ajuda/FAQ | Implementado | Conteúdo local e estático |
| Contato com suporte | Simulado | Mostra confirmação sem enviar os dados |
| Seleção de assunto | Simulado | Campo visual sem seletor |
| Anexo de imagem | Simulado | Botão visual sem seleção ou upload |
| Home autenticada | Planejado | Exibe o cabeçalho padrão e somente uma mensagem provisória |
| Lembretes, atividade recente, busca e notificações | Simulado | Conteúdo estático; busca e notificações são apenas visuais |
| Listagem de propriedades | Parcial | PROP 01 a 01.9: busca, filtros de tipo, região e situação, chips dos filtros aplicados, "Mostrando X de Y propriedades" com "Mostrar mais" (10 por carga), total com "Ordenar: A–Z/Z–A", situação em chips no painel com "Limpar (n)" e "Ver N propriedades", e "Adicionar propriedade" fixo no rodapé (TASK-ORG-029), com a busca e o botão "Filtros" em pílula dos PROP 05.49 a 05.51 e os estados de carregando, vazio, nenhum resultado, erro e sem permissão. Integrada ao contrato e ao mock; sem validação contra o backend real (TASK-ORG-012) |
| Detalhes da propriedade | Parcial | PROP 05.12 a 05.19 (SPEC-005, história 3): resumo com a faixa da foto (ou o prédio, sem foto), "Resumo" com colaboradores ("—" e aviso quando a quantidade está indisponível), cargos e setores, "Dados da propriedade" em linhas de rótulo e valor, até 5 setores vinculados com "+N setores", "Editar propriedade" fixo no rodapé e os estados de carregando, erro, não encontrada e sem acesso; integrado ao contrato e ao mock. A alteração dos setores do tipo saiu do detalhe e fica em Vínculos → Propriedades (TASK-ORG-018) |
| Cadastro de propriedades | Parcial | PROP 05.01 a 05.11, 05.52 e 05.53 (SPEC-005, FR-026): etapas em barras Dados, Endereço, Contato e Revisão com "Etapa X de 4" e "cerca de 2 min", subtítulo por etapa, "Opcional" à direita do rótulo, CNPJ primeiro, barra fixa com "Continuar: <etapa>" e "Cadastrar propriedade", aviso de campos destacados, "Cadastrando…", CNPJ duplicado e pop-up de concluído. A Revisão resume as etapas, com "Alterar" em cada uma, e traz a foto como bloco opcional; Observações fica só na edição. Endereço pelo CEP (`lookupPropertyAddressByPostalCode`), com Logradouro, Número, Complemento e Bairro separados; só o Logradouro é obrigatório (RN-ORG-198). Sem o "Rascunho salvo" (TASK-ORG-064) e sem o nome sugerido pelo CNPJ (TASK-DOC-061); integrado ao contrato e ao mock |
| Edição de propriedades | Parcial | PROP 05.29 a 05.48 (SPEC-005, história 4 e FR-027): por seção ("O que editar"), tipo só leitura, `ETag`/`If-Match`, barra fixa com "Cancelar" e "Salvar alterações" ("Salvando…"), rodapé do histórico, conflito (412) com a tela "Ver alterações", descarte, sem conexão e foto; integrada ao contrato e ao mock. A seção Endereço consulta o CEP só quando ele muda e mostra o endereço salvo antes como referência quando ele não se separa nos campos |
| Inativação de propriedade | Parcial | PROP 05.20 e 05.22 a 05.28: confirmação com "Inativando…", bloqueio com colaboradores e convites, concluída, já inativa (aviso na tela), conflito, sem permissão e indisponível com "Tentar novamente"; integrada ao contrato e ao mock |
| Reativação de cargo, setor e propriedade | Parcial | "Reativar" no detalhe do item inativo, só com a permissão de edição: confirmação, item já ativo (409), conflito (412/428) em setor e propriedade, sem permissão e falha; a propriedade pede os responsáveis no pop-up dos PROP 13.18 a 13.23 e volta como Ativa, com o aviso flutuante (TASK-ORG-024; seções 5.8, 6.7 e 7.6 da especificação de UX/UI). Integrada ao contrato e ao mock; sem validação contra o backend real |
| Setor na propriedade | Simulado | PROP 05, 05.1 e 05.2 (detalhe, responsável e histórico) só sobre mock: o contrato não tem as operações |
| Listagem de setores | Parcial | SET 01 a 01.9: gráfico de presença (propriedades ou colaboradores), busca, filtros de presença, tipo e situação, chips, paginação, "Ver detalhes", "Adicionar setor" e os estados de carregando, vazio, nenhum resultado, erro e sem permissão (TASK-ORG-006 e TASK-ORG-013). Integrada ao contrato e ao mock; sem validação contra o backend real. O filtro "Propriedade" do frame é `presence`, porque o contrato não tem filtro por propriedade |
| Detalhe do setor | Parcial | SET 03 e 03.3: resumo, tipo, situação, contagens, as propriedades em que o setor está ativo e os cargos do setor só para leitura; "Editar" e "Inativar" no resumo, até haver frame (TASK-ORG-013). Sem "Responsáveis por hotel" nem a quantidade de ocupantes de cada cargo, que o contrato não tem; incluir e retirar cargos fica em Vínculos → Setores (TASK-ORG-018) |
| Cadastro de setor | Parcial | SET 02.1, 02.3 e 02.5 a 02.8: etapas "Dados" e "Revisão", nome e tipo obrigatórios, nome duplicado e pop-up de concluído; sem a etapa "Cargos", que vai para o menu Vínculos (TASK-ORG-013) |
| Edição e inativação de setor | Parcial | SET 04.1, 04.5 a 04.7, 03.1, 03.2 e 07: nome e tipo com `ETag`/`If-Match`, conflito (412), descarte, confirmação e bloqueio da inativação; sem a seção "Cargos" (SET 04.4) e sem o pop-up "Antes de confirmar" (SET 04), cuja ação está pendente na especificação (TASK-ORG-013) |
| Menu Vínculos | Parcial | VINC 01 a 17 (`/links`, TASK-ORG-018): tipos de vínculo por permissão, com "Pode editar" ou "Só consulta", e aviso de administrador único (`listUsers` com `role=admin`, só mock), com o estado de erro e "Tentar novamente" quando a consulta falha (SPEC-020, desenho decidido na DEC-019). Listas e seleções com carregando, vazio, nenhum resultado, erro, sem permissão, alterações salvas e descartar alterações; seleções só para consulta sem a permissão de edição. Integrado aos contratos e ao mock, sem validação contra o backend real. Sem "+ Adicionar perfil" (o cadastro de perfil não tem tela) e sem o link "Ver perfis" do aviso, cujo destino está pendente. O menu e a tela de tipos seguem a revisão da página REVIEW TELAS (TASK-ORG-045; VINC 01 e 02 a 02.4): menu com os tamanhos e as cores do VINC 01, cartões de tipo com ícone, selo com lápis ou cadeado e contagem na linha do selo, e carregamento com cinco cartões. O tipo Perfis continua só para o `admin`, com o ícone de Usuários, e a descrição de Cargos continua "Perfis e cargo superior de cada cargo", até a decisão sobre Perfis em Vínculos |
| Setores do tipo de propriedade | Parcial | Vínculos → Propriedades (`/links/properties/[type]`; VINC 03.1 a 03.2.5, 09.1, 10.1, 11.1, 12.1 e 14): aviso de alcance, seleção vazia, bloqueio da retirada com as propriedades, conflito (412) com "Recarregar", erros 400 e 403, lista completa e `If-Match`. Sem a quantidade de propriedades do tipo, cuja fonte está pendente na especificação |
| Cargos do setor | Parcial | Vínculos → Setores (`/links/sectors` e `/links/sectors/[id]`; VINC 04.1 a 04.2.5, 09.2, 10.2, 11.2 e 12.2): busca e filtros de presença, tipo e situação, bloqueio da retirada com os cargos, setor inativo, conflito (412) e lista completa com `If-Match`. Leitura também no detalhe do setor |
| Perfis e cargo superior do cargo | Parcial | Vínculos → Cargos (`/links/job-titles` e `/links/job-titles/[id]`; VINC 05.1 a 05.2.5, 09.3, 10.3, 13.1 e 13.2): um único perfil, sem o `admin` (`replaceJobTitleRoles` com lista de um item), bloco só para quem tem o papel `admin`, cargo superior entre os ativos, sem o próprio cargo nem os cargos abaixo dele (`listJobTitles` com `descendantOf`, TASK-ORG-067), ou "Sem cargo superior" (`updateJobTitleParent`), cada um com o próprio "Salvar", e as recusas pelo próprio cargo, por ciclo e por cargo inativo |
| Permissões do perfil | Parcial | Vínculos → Perfis (`/links/roles` e `/links/roles/[code]`; VINC 06.1 a 06.2.5, 09.4 e 10.4): permissões do catálogo agrupadas por módulo, pela descrição, com o "Alcance" entre os escopos aceitos, e o `admin` sem edição. Só para quem tem o papel `admin`. Sem busca e filtro, que `listRoles` não tem |
| Relatório de setores | Parcial | CSV baixado com o cabeçalho `Authorization` e entregue a partir da resposta: na web, por download local; no Android e no iOS, pela folha de compartilhamento (ADR-018). Sem validação contra o backend real nem no Excel |
| Catálogo de cargos | Parcial | CARG 01 a 03.2 e 04 a 04.3 (`/job-titles`): lista com busca por trecho do nome, filtro de situação e paginação, cadastro em "Dados" e "Revisão" com um único perfil, sem o `admin` (decisão para o MVP), gravado em duas etapas (`createJobTitle` e `replaceJobTitleRoles`, ADR-030) e o pop-up "Perfis não gravados", que abre Vínculos → Cargos, quando os perfis não são gravados, detalhe, edição sem setor, perfis nem cargo superior e sem controle otimista, e inativação com confirmação e bloqueio (TASK-ORG-013). A edição segue a revisão da página REVIEW TELAS (TASK-ORG-044; CARG 04, 04.1, 04.3 e 07.2): resumo com nome e situação, "Seção da edição" só com "Dados gerais", barra fixa com "Cancelar" e "Salvar alterações" e "Sim, descartar"; sem o status selecionável, o "Setor vinculado", o código do cargo no resumo e o conflito de edição (CARG 04.2), pendentes na Task. Integrado ao contrato e ao mock; sem validação contra o backend real. Sem os indicadores e os colaboradores do cargo, sem o filtro "Setor" e sem o "Setor vinculado", que o cargo do catálogo não tem (RN-ORG-201) |
| Lista e detalhe de usuários | Parcial | Busca, filtros (situação, propriedade, setor, cargo e data de cadastro), paginação e detalhe com CPF e endereço só com `users.personalData.read` (TASK-USER-008). Integrado ao contrato e ao mock; sem validação contra o backend real. As opções dos filtros vêm de Estrutura Organizacional, e "Convite pendente" faz uma chamada por situação |
| Convite de funcionário | Parcial | Formulário com campos travados pelo escopo, confirmação do ano de admissão, e-mail em uso e falha no envio, e cargo sem perfil no campo Cargo, com o link para Vínculos → Cargos só com `users.jobTitleRoles.update` (TASK-USER-019). Integrado ao contrato e ao mock; sem validação contra o backend real. No modo real, as opções vêm de Estrutura Organizacional e nada é travado, porque o contrato ainda não informa o escopo |
| Convites pendentes | Parcial | Lista de quem convidou, no visual do USR 08 revisado (TASK-USER-025): resumo sem a situação zerada, selos com contorno, reenvio e cancelamento com avisos de sucesso, informativo e de erro, e "Convidar colaborador" numa barra fixa. Integrado ao contrato e ao mock; sem validação contra o backend real |
| Primeiro acesso com senha temporária | Parcial | Login com `passwordChangeRequired` leva à troca obrigatória ("Crie uma nova senha"), que chama `changePassword` da Auth API no modo real; no mock, a senha temporária é `Convite@2026` |
| Autocadastro | Parcial | Quatro etapas (Dados, Endereço, Perfil e Revisão), consulta de CEP, foto e conclusão; o app fica bloqueado até concluir. No modo real, consome `/users/me`, `/users/me/registration`, `/users/address-lookup` e o Serviço de Arquivos (TASK-USER-022); a recusa assíncrona da foto não aparece na tela |
| Inativação de usuário | Parcial | Motivo obrigatório e confirmação. Integrado ao contrato e ao mock; sem validação contra o backend real |
| Transferência de usuário | Parcial | Novo vínculo a partir do atual, perfis sugeridos do cargo de destino quando o cargo muda, confirmação e erros do contrato (TASK-USER-018). Integrada ao contrato e ao mock; sem validação contra o backend real. Sem `getUserRoles`, a lista de perfis vazia nunca é enviada |
| Lista e busca de arquivos | Implementado | Busca por nome, filtros de tipo (em chips), responsável e data de envio com "Ver N arquivos", chips dos filtros aplicados, "Ordenar" por data ou nome, carga de 10 em 10 com "Mostrar mais" e botão fixo "Enviar arquivo", só para quem tem `files.files.create` (TASK-ARQ-005, TASK-ARQ-008 e [SPEC-020](../../../specs/020-escopo-de-permissoes/spec.md)). Sem backend de busca ainda; o nome do responsável, no filtro e no chip, só vem no mock |
| Envio de arquivo | Implementado | Três etapas, envio em duas etapas pela URL assinada e acompanhamento até liberado ou recusado (TASK-ARQ-005). Só imagens, como o contrato; o aviso ao fim da verificação fora da tela ainda não foi definido |
| Pré-visualização de arquivo | Implementado | Imagem pelo acesso de leitura de 15 minutos, tipo, data e responsável pelo envio (o nome só vem no mock), com os estados em verificação, sem permissão, acesso expirado, indisponível e erro (TASK-ARQ-005) |
| Foto da propriedade | Parcial | Câmera e galeria via `expo-image-picker` e envio em duas etapas ao Serviço de Arquivos (ADR-015), com o arquivo lido pelo `expo-file-system` antes do envio (TASK-ARQ-007); envio contra o serviço real ainda sem validação no aparelho |
| Conversas do Chat | Parcial | SPEC-022, histórias 1 a 4. **Rotas:** `/chat` (lista), `/chat/new` (nova conversa, com as opções de grupo e canal), `/chat/create` (criar grupo; `?kind=channel`, canal), `/chat/[id]` (conversa), `/chat/[id]/details` (detalhe do grupo ou canal), `/chat/[id]/add-participants` (adicionar participantes) e `/chat/[id]/new-owner` (escolher o novo dono antes de sair). **Lista (história 2):** canal geral, canal da propriedade com o nome dela, 1 pra 1 com o colega (com "(inativo)" quando for o caso), grupo e canal manual, na ordem da API, com a etiqueta do tipo e "Carregar mais conversas" pelo cursor; no primeiro acesso, o convite a começar uma conversa; um só botão fixo, "Nova conversa", bloqueado sem conexão, com a lista já carregada mantida na tela. **Conversa:** cabeçalho, área das mensagens vazia, o campo de escrever só com `viewer.canPublish` (canal geral com a permissão, canal da propriedade, grupo, 1 pra 1 e, no canal manual, o dono e quem foi liberado), no lugar dele, o aviso com o cadeado (só leitura ou sem publicação) e, no grupo e no canal manual, os avisos de criação, de quem foi adicionado e de quem saiu. **Nova conversa (história 1):** sugestões de colegas antes de digitar e busca pelo nome a partir de 2 caracteres, com nome, foto, cargo e propriedade, e abertura da conversa 1 pra 1 existente ou criada; o colega indisponível vira aviso. **Grupos (história 3):** criação com nome e participantes, com quem cria como dono; detalhe com os participantes (dono primeiro), "Adicionar" e "Remover" só com `viewer.canManageParticipants`, "Sair" só com `viewer.canLeave`, confirmação antes de remover e de sair e, para o dono com outros participantes, a escolha do novo dono. **Canais manuais (história 4):** a opção de canal na criação só com `chat.channels.create`, com a escolha de quem publica entre os participantes; no detalhe, quem publica e quem só lê e, para o dono ou quem tem `chat.channels.manage`, a liberação e a retirada da publicação, com confirmação; saída com a escolha do novo dono, que passa a publicar. Nos canais automáticos, sem "Sair" nem ações de dono. **Estados:** carregamento, vazio, erro e sem conexão; sem conexão, a criação de conversa, de grupo e de canal fica bloqueada. Nada do Chat é guardado no aparelho. **Pendente:** as telas seguem os frames do Figma (T083), com os ajustes decididos na DEC-026; a validação de ponta a ponta com o `chat-api` no Compose é a T082 (até lá, integrado ao contrato e ao mock). |
| Mensagens do Chat | Parcial | SPEC-024, histórias 1 a 3. **Conversa:** as mensagens em ordem de `seq`, agrupadas por dia, com autor (em grupo e canal), hora e os avisos do histórico entre elas; carregamento em esqueleto e o convite da conversa 1 pra 1 vazia; envio com "Enviando…", "Não enviada" e "Tentar novamente" com o mesmo `clientMessageId`; sem conexão, "Esperando a internet" e o envio sozinho quando a conexão volta, na ordem (DEC-111); o enviar desabilitado sem texto ou só com espaços e o aviso acima de 4.000 caracteres; as novas pelo WebSocket, sem recarregar; a marca de leitura ao abrir e ao receber. **Lista:** a prévia da última mensagem, o ponto de não lida e a conversa que recebe mensagem no topo, sem recarregar. **Quem escreve:** o campo só com `viewer.canPublish` e sem `readOnly`; as recusas 404, 403 e 409 do envio trocam o campo pelo aviso. **Conexão:** reconexão com espera crescente, recuperação do intervalo pelo `seq`, faixa de sem conexão, "Internet de volta. N mensagens enviadas." ou "Conectado de novo."; sem interação dentro da janela de inatividade da sessão, nada é chamado sozinho. Nada é guardado no aparelho, nem as mensagens não enviadas ou esperando a internet. **Pendente:** a conferência das telas 24.09 e 24.10 no aparelho (T076). |
| Histórico do Chat | Parcial | SPEC-026, histórias 1 e 2. **Rolagem (história 1):** a conversa abre nas mais recentes ou, com não lidas, na primeira não lida, com a divisão "N mensagens não lidas" e por data; ao rolar para cima, carrega as antigas em trechos sem mudar a posição, com o carregando e a falha com "Tentar novamente" no topo; no começo, o início da conversa 1 pra 1, do grupo e do canal (quem criou vem do histórico ou do dono; o canal geral fica sem a linha da rede, que o contrato não traz); carregando, os balões em esqueleto também antes de a conversa chegar; sem internet, o cabeçalho da 1 pra 1 diz "Sem internet"; mensagem nova durante a leitura mostra o botão de ida ao fim. **Quem vê o quê (história 2):** quem entrou depois do começo vê, no topo, que vê as mensagens a partir da entrada; quem saiu, foi removido ou foi transferido lê até a saída, sem campo de escrever e sem marca de leitura, com a faixa e o cabeçalho do motivo e o aviso do sistema da própria saída (com a propriedade de destino, quando o servidor manda); o canal da propriedade inativada mostra o aviso da inativação e a faixa de só leitura; na lista, a conversa de que a pessoa saiu fica só leitura (nome e prévia em cinza, cadeado, prévia com o motivo, sem não lida). Na inativação de um participante, o aviso "saiu do grupo: conta inativada", o autor "(inativo)" com a foto esmaecida e, se era o dono, quem agora cuida do grupo; quem saiu pela inativação fica sem faixa nem cadeado. Textos sem gênero (DEC-026 q7, DEC-105 q4). Nada é guardado no aparelho. **Pendente:** a faixa e a prévia da saída pela inativação (sem frame), a conferência das telas com o Figma (T032 e T048) e a validação com o `chat-api`. |
| Menu e permissões | Parcial | Sem mocks, permissões efetivas de `GET /auth/me/permissions`, com o escopo avaliado pelo vínculo oficial da própria pessoa: a ação fora do alcance não aparece ([SPEC-020](../../../specs/020-escopo-de-permissoes/spec.md)); no mock, resolvidas por papel, sem escopo: `admin` e `hr` cadastram, editam e inativam propriedades, setores e cargos. O menu Estruturas tem Propriedades, Setores e Cargos; Vínculos aparece com qualquer leitura de vínculo |
| Proteção de rotas | Implementado | `Stack.Protected` governa home, propriedades, setores, cargos, vínculos, usuários, arquivos e Chat pela sessão; autorização de operações continua no servidor |
| Refresh de token e desbloqueio local | Parcial | Retomada com biometria ou PIN e renovação única (TASK-AUTH-019); contra a API real só funciona com a sessão ainda ativa até a TASK-AUTH-015. Web sem identificador de dispositivo |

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
- ~~concluir a redefinição de senha em três etapas, conforme o ADR-014~~ —
  feito na TASK-AUTH-033, falta validar contra o backend da TASK-AUTH-027;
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
