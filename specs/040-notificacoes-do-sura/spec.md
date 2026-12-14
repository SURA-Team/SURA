# Especificação da funcionalidade: Notificações do SURA

**Branch da spec**: `feat/SPEC-040-notificacoes-do-sura`

**Tarefa no Suricato**: SPEC-040 — Notificações do SURA

**Criada em**: 2026-12-13

**Entrada**: descrição de quem pediu: "Criar a SPEC-040 para centralizar todas as notificações do aplicativo. Hoje cinco serviços emitem notificação, mas cada um cria a sua só para si. É preciso um serviço que centralize as notificações."

**Módulo**: transversal. Atende Chat (`CHAT`), Gerenciamento de Tarefas (`TAR`), Arquivos (`ARQ`), Usuários (`USR`) e Estrutura Organizacional (`ORG`).

## Referências do acervo

- [Decisões do Suricato](https://suricatotask.lovable.app/decisoes):
  - **DEC-060 q1 e q2**: criaram a SPEC-040 para os avisos fora do Chat. Ela entra depois da SPEC-028 e usa o push dela. Até lá, as telas não prometem aviso.
  - **DEC-091 q1**: deixou os avisos de tarefa na SPEC-037, com o push pela rota de envio da SPEC-028, e deu à SPEC-040 os avisos de convite e de arquivo e uma eventual central de notificações. **Esta spec revê essa decisão** (ver Esclarecimentos, sessão 2026-12-13).
  - **DEC-110 q1 a q3** (2026-12-14): registrou a revisão da DEC-091 q1 (a SPEC-040 é o caminho único de envio, inclusive de Tarefas e do Chat), os avisos do Chat que entram na central e o prazo de guarda de 30 dias.
  - **DEC-082 q4**: o sino do cabeçalho saiu dos frames até existir uma spec de notificações gerais. Esta é essa spec.
  - **DOC-066 a4, a5, a7 a a9 e c3**, **DOC-069 q2**, **DEC-048 q1**, **DEC-028 q3**, **DEC-031 q4** e **DEC-033 q4**: quando um convite pendente é cancelado por inativação, por retirada de vínculo ou por transferência, quem enviou o convite é avisado por notificação no aplicativo.
  - **DOC-076 q2**, **DEC-065 q1** e **DEC-079 q3**: aviso de arquivo liberado ou recusado depois da verificação. A frase "Você será avisado nas notificações quando o arquivo for liberado" volta à tela de resultado quando esta spec entregar o aviso.
  - **DEC-006 q2**: o push não mostra o conteúdo, para nada ficar exposto na tela bloqueada (LGPD). O push depende de um ADR (FCM/APNs).
- [SPEC-028 — Notificações e silenciar conversa](../028-notificacoes/spec.md): o push no aparelho, a permissão do celular, o silêncio das conversas e as regras de notificação do Chat.
- [SPEC-037 — Prazos e avisos](../037-prazos-e-avisos/spec.md): os avisos de tarefa (tipos, quem recebe, horários e textos do TAR 37.10), o contador de Minhas tarefas e a marca de novo.
- [SPEC-010 — Bloqueios de inativação](../010-bloqueios-de-inativacao/spec.md): cancela os convites e guarda em cada um o motivo e a ação que o cancelou.
- [SPEC-001 — Envio e prévia de arquivo](../001-envio-e-previa-de-arquivo/spec.md): a verificação que libera ou recusa o arquivo.
- [SPEC-017 — Autocadastro](../017-autocadastro/spec.md): o aviso de foto de perfil recusada (FR-010), que também gera notificação quando as notificações existirem.
- [Visão do Produto do SURA](../../docs/01-produto/visao-e-estrategia/visao-do-produto.md): a operação funciona 24 horas, as equipes usam o celular, e o SURA não funciona como serviço de e-mail.

## Esclarecimentos

### Sessão 2026-12-13

- P: Quais são os cinco emissores de notificação? → R: Chat (SPEC-028, SPEC-023 e SPEC-030), Tarefas (SPEC-037), Arquivos (SPEC-001), Usuários (SPEC-010 e SPEC-017) e Estrutura Organizacional (convites cancelados por Setores, Cargos e Vínculos: DEC-028 q3, DEC-031 q4 e DEC-033 q4).
- P: A SPEC-040 é o lugar único de toda notificação, inclusive do Chat e de Tarefas? → R: Sim. Cada módulo continua decidindo, na própria spec, **quando** avisar, **quem** recebe e **o texto**. A SPEC-040 cuida de **como** o aviso chega: um só caminho de envio, o push, a notificação no app, a central e as regras comuns. **Revê a DEC-091 q1** na parte em que a SPEC-037 enviaria o push por conta própria. A revisão foi registrada na DEC-110 q1 (2026-12-14).
- P: A SPEC-040 inclui uma central de notificações? → R: Sim: uma tela única, aberta pelo sino do cabeçalho, com os avisos, lidos e não lidos. Tocar num aviso abre o item. A tela precisa de frames da UX/UI.

### Sessão 2026-12-14

- P: Quais avisos do Chat entram na central? → R: Só a menção direta, o @todos e a solicitação de conversa. As mensagens comuns ficam fora, porque o Chat já mostra as mensagens novas nos contadores da lista de conversas (SPEC-028) (DEC-110 q2).
- P: Por quanto tempo os avisos ficam na central? → R: 30 dias, contados da data do aviso. Os mais antigos somem da central, e o item continua acessível pelo módulo dele (DEC-110 q3).

## Dependências entre specs

Dependências declaradas neste `spec.md` com specs que ainda não têm merge na `dev`:

- SPEC-028 — Notificações e silenciar conversa: o push no aparelho, a permissão do celular e o silêncio das conversas, que esta spec passa a usar como regra comum (confirmar na trilha de specs).
- SPEC-037 — Prazos e avisos: os tipos de aviso de tarefa, os horários e os textos do TAR 37.10, que passam pelo caminho único desta spec (confirmar na trilha de specs).
- SPEC-010 — Bloqueios de inativação: o cancelamento de convites com o motivo guardado, que gera o aviso de convite cancelado (confirmar na trilha de specs).
- SPEC-001 — Envio e prévia de arquivo: a liberação e a recusa do arquivo, que geram o aviso de arquivo (confirmar na trilha de specs).
- SPEC-017 — Autocadastro: a recusa da foto de perfil, que gera o aviso de foto recusada (confirmar na trilha de specs).

## Telas e frames do Figma

Frames no Figma (arquivo WIREFRAME, página **SPEC 040 — NOTIFICAÇÕES DO SURA**, [seção Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3801-19348)), um por estado, com o código `NOTIF 40.NN` no nome. O sino é a propriedade "Sino" do componente `Chat / Navbar Top`, com o contador em "Não lidos no sino".

| Tela | Frames | Estados que se aplicam | Depende de |
| --- | --- | --- | --- |
| Sino no cabeçalho | [40.01](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3801-19353) com não lidos, [40.02](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3801-19386) sem não lidos (volta o sino retirado pela DEC-082 q4) | Com não lidos (contador), sem não lidos | — |
| Central de notificações | [40.03](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3803-383) preenchida, [40.04](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3803-486) vazia, [40.05](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3803-531) carregando, [40.06](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3803-603) sem conexão, [40.07](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3803-709) erro | Preenchida, vazia, carregando, sem conexão (último estado conhecido), erro | SPEC-028 (confirmar na trilha) |
| Item aberto pela central ou pelo push | [40.10](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3804-540) "não está mais disponível", genérico para convite, arquivo e foto; os tipos do Chat e de Tarefas usam os frames das specs deles (CHAT 28.03, TAR 37.04 e 37.05) | Disponível, indisponível, sem conexão | SPEC-001, SPEC-010, SPEC-017 e SPEC-037 (confirmar na trilha) |
| Push dos avisos novos | [40.08](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3803-757) convite cancelado, arquivo liberado, arquivo recusado e foto de perfil recusada; [40.09](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3803-819) agrupados | Preenchido, agrupado | SPEC-028 (confirmar na trilha) |
| Notificações desligadas no celular | [40.11](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3804-586), o CHAT 28.08 mostrado ao abrir o app | Aviso com o caminho para ligar | SPEC-028 (confirmar na trilha) |

Os textos dos avisos novos ficam nos frames da UX/UI, seguindo o FR-007. Os textos do Chat e de Tarefas continuam os do CHAT 28.03 e 28.04 e do TAR 37.10.

## Cenários de usuário e testes *(obrigatório)*

### História de usuário 1 - Todo aviso segue as mesmas regras, venha de onde vier (Prioridade: P1)

Os cinco módulos enviam avisos pelo mesmo caminho. Para o colaborador, isso significa que um aviso de tarefa, de arquivo ou de convite se comporta como um aviso do Chat:

- chega por push com o aplicativo fechado;
- não mostra conteúdo na tela bloqueada;
- tocar nele abre o item;
- não chega a quem foi inativado nem a aparelho cuja sessão terminou;
- ninguém é avisado da própria ação.

**Por que esta prioridade**: é a razão da spec. Hoje cada módulo cria a própria notificação, e as regras divergem: o que vale para o Chat pode não valer para Tarefas. Com um caminho só, uma regra muda num lugar e vale para todos.

**Teste independente**: disparar um aviso de cada um dos cinco módulos para o mesmo colaborador, com o app fechado, e conferir que os cinco pushes seguem as mesmas regras: sem conteúdo, toque abre o item, nada para inativado nem para sessão encerrada.

**Cenários de aceite**:

1. **Dado** um aviso de qualquer um dos cinco módulos, **quando** o aplicativo não está aberto, **então** o destinatário recebe um push que mostra só o tipo do aviso e, quando houver, quem fez a ação, sem conteúdo do item.
2. **Dado** um push recebido, **quando** o colaborador toca nele, **então** o aplicativo abre o item do aviso, depois do login se a sessão tiver expirado. Se ele não pode mais ver o item, o aplicativo mostra que o item não está mais disponível.
3. **Dado** um colaborador inativado ou um aparelho cuja sessão terminou, **quando** sairia um aviso para ele, **então** nenhum push é enviado.
4. **Dado** uma ação feita pela própria pessoa, **quando** ela gera um aviso, **então** essa pessoa não é avisada.
5. **Dado** que o colaborador negou a permissão de notificação no celular, **quando** sai um aviso, **então** não há push, o aviso aparece na central, e o aplicativo mostra, ao abrir, o aviso de que as notificações estão desligadas, com o caminho para ligá-las, como no CHAT 28.08.
6. **Dado** vários avisos do mesmo tipo e do mesmo item em sequência, **quando** eles chegam ao celular, **então** ficam agrupados, sem um alerta sonoro a cada um, como na SPEC-028 e no TAR 37.03.

---

### História de usuário 2 - Central de notificações (Prioridade: P1)

O colaborador toca no sino do cabeçalho e vê, numa lista só, os avisos que recebeu, do mais novo para o mais antigo. Os não lidos ficam marcados, e o sino mostra quantos são. Tocar num aviso abre o item e marca o aviso como lido. Assim, quem não viu o push, porque o celular estava sem permissão ou sem conexão, ainda encontra o aviso.

**Por que esta prioridade**: sem a central, o aviso perdido no push não aparece em lugar nenhum. Arquivos e convites não têm uma lista própria onde mostrar a novidade, como Minhas tarefas tem.

**Teste independente**: receber três avisos de módulos diferentes, conferir o contador 3 no sino e a lista na ordem certa, abrir um e conferir que ele fica lido, o contador cai para 2 e o mesmo vale em outro aparelho.

**Cenários de aceite**:

1. **Dado** avisos não lidos, **quando** o colaborador está no aplicativo, **então** o sino do cabeçalho mostra a quantidade de não lidos.
2. **Dado** a central aberta, **quando** há avisos, **então** eles aparecem do mais novo para o mais antigo, com o tipo, um resumo, quem fez a ação (quando houver), a data e a hora, e a marca de não lido.
3. **Dado** um aviso na central, **quando** o colaborador toca nele, **então** o aplicativo abre o item, o aviso fica lido, e o contador do sino diminui, em todos os aparelhos dele.
4. **Dado** avisos não lidos, **quando** o colaborador usa "marcar todos como lidos", **então** todos ficam lidos, e o sino fica sem contador.
5. **Dado** um aviso de tarefa, **quando** o colaborador o abre pela central ou pela lista de Minhas tarefas, **então** o aviso fica lido nos dois lugares: a marca de novo do item e o contador de Minhas tarefas (SPEC-037) também somem.
6. **Dado** nenhum aviso, **quando** o colaborador abre a central, **então** ela mostra o estado vazio.
7. **Dado** o aparelho sem conexão, **quando** o colaborador abre a central, **então** ela mostra o último estado conhecido e se atualiza ao reconectar.
8. **Dado** um aviso cujo item o colaborador não pode mais ver, **quando** ele toca no aviso, **então** o aplicativo mostra que o item não está mais disponível.

---

### História de usuário 3 - Aviso de convite cancelado (Prioridade: P2)

Quando um convite pendente é cancelado porque a propriedade, o setor ou o cargo foi inativado, porque um vínculo foi retirado ou porque houve transferência, quem enviou o convite recebe um aviso com o motivo (DOC-066 c3, DEC-048 q1, DOC-069 q2). Com o aviso entregue, os textos das telas de bloqueio e de confirmação voltam a dizer que quem convidou será avisado (DEC-031 q4 e DEC-033 q4).

**Por que esta prioridade**: hoje o convite some sem que quem convidou saiba, e a pessoa convidada fica sem acesso sem ninguém perceber.

**Teste independente**: enviar um convite para um setor, inativar o setor e conferir que quem enviou recebe o push e o aviso na central, e que o aviso aberto mostra o convidado e o motivo.

**Cenários de aceite**:

1. **Dado** um convite pendente, **quando** ele é cancelado por inativação da propriedade, do setor ou do cargo, por retirada de vínculo ou por transferência, **então** quem enviou o convite recebe o aviso de convite cancelado.
2. **Dado** um aviso de convite cancelado, **quando** chega o push, **então** ele não mostra o nome nem o e-mail de quem foi convidado.
3. **Dado** um aviso de convite cancelado na central, **quando** quem convidou o abre, **então** vê quem foi convidado, para onde, e o motivo do cancelamento guardado pela SPEC-010.
4. **Dado** uma ação que cancela vários convites do mesmo remetente, **quando** os avisos saem, **então** ele recebe um push só, com a quantidade, e um aviso por convite na central.
5. **Dado** que quem enviou o convite foi inativado, **quando** o convite é cancelado, **então** nenhum aviso é enviado.
6. **Dado** a SPEC-040 entregue, **quando** uma tela de bloqueio ou de confirmação mostra convites que serão cancelados, **então** ela volta a dizer que quem enviou cada convite será avisado.

---

### História de usuário 4 - Aviso de arquivo liberado ou recusado (Prioridade: P2)

Quem enviou um arquivo recebe um aviso quando a verificação termina: arquivo liberado ou arquivo recusado (DOC-076 q2, DEC-060 q1). Com o aviso entregue, a tela de resultado volta a dizer "Você será avisado nas notificações quando o arquivo for liberado" (DEC-065 q1).

**Por que esta prioridade**: hoje, ao sair da tela de resultado, quem enviou não sabe que o arquivo foi recusado, porque "Ver arquivos" só mostra os liberados (DEC-079 q3).

**Teste independente**: enviar um arquivo, sair da tela de resultado, aguardar a verificação e conferir o push e o aviso na central; tocar e conferir que abre o arquivo liberado ou a indicação de recusado.

**Cenários de aceite**:

1. **Dado** um arquivo em verificação, **quando** ele é liberado, **então** quem enviou recebe o aviso de arquivo liberado, e tocar nele abre o arquivo.
2. **Dado** um arquivo em verificação, **quando** ele é recusado, **então** quem enviou recebe o aviso de arquivo recusado, e tocar nele mostra que o arquivo foi recusado, como no ARQ 01.21, sem o motivo (DEC-065 q2).
3. **Dado** um aviso de arquivo, **quando** chega o push, **então** ele não mostra o nome do arquivo.
4. **Dado** que quem enviou ainda está na tela de resultado, **quando** a verificação termina, **então** a tela mostra o resultado, e não sai push; o aviso fica na central já lido.
5. **Dado** um envio de vários arquivos, **quando** as verificações terminam, **então** quem enviou recebe um push só, com as quantidades liberadas e recusadas, e um aviso por arquivo na central.

---

### História de usuário 5 - Aviso de foto de perfil recusada (Prioridade: P3)

Quando a foto de perfil é recusada depois da conclusão do autocadastro, além do pop-up USR 17.21, que não muda, o colaborador recebe um aviso, como prevê a SPEC-017.

**Por que esta prioridade**: o pop-up já cobre o caso ao abrir o aplicativo; o aviso só antecipa a informação.

**Teste independente**: recusar a foto de perfil de um colaborador com o app fechado e conferir o push e o aviso na central; tocar e conferir que abre o envio de nova foto.

**Cenários de aceite**:

1. **Dado** uma foto de perfil recusada depois da conclusão, **quando** a recusa acontece, **então** o colaborador recebe o aviso, e tocar nele abre o envio de nova foto.
2. **Dado** o aviso de foto recusada já aberto pela central, **quando** o colaborador abre o aplicativo, **então** o pop-up USR 17.21 continua com a regra da SPEC-017: aparece uma vez por foto recusada.

---

### Casos de borda

- **Avisos do Chat na central**: entram só a menção direta, o @todos e a solicitação de conversa, que são avisos para a pessoa. As mensagens comuns não entram, porque o Chat já tem os contadores da lista de conversas (SPEC-028) e a central ficaria tomada pelas conversas (DEC-110 q2).
- **Silêncio do Chat**: vale só para os avisos do Chat, como na SPEC-028. Os avisos dos outros módulos não são afetados (SPEC-037, FR-009).
- **Aviso com o app aberto na tela do item**: não sai push, e o aviso fica na central já lido, como a SPEC-028 faz com a conversa aberta.
- **Item excluído ou sem permissão depois do aviso**: o aviso continua na central, e o toque mostra que o item não está mais disponível.
- **Colaborador transferido**: os avisos já recebidos continuam na central; o toque segue a regra de quem vê de cada módulo.
- **Mesmo colaborador em vários aparelhos**: o push vai para todos os aparelhos com sessão ativa, e o lido vale em todos.
- **Aviso perdido por falha no push**: o aviso continua na central; o push não é reenviado depois que o aparelho volta.
- **Avisos antigos**: ficam na central por 30 dias, contados da data do aviso. Os mais antigos somem da central sem afetar o item, que continua acessível pelo módulo dele (DEC-110 q3).

## Requisitos *(obrigatório)*

### Requisitos funcionais

- **FR-001**: Todo aviso do SURA, dos cinco módulos (Chat, Tarefas, Arquivos, Usuários e Estrutura Organizacional), DEVE sair pelo mesmo caminho de envio. Nenhum módulo DEVE enviar push nem guardar aviso por conta própria.
- **FR-002**: Cada módulo DEVE continuar definindo, na própria spec, quando o aviso sai, quem recebe e o texto. A SPEC-040 NÃO DEVE mudar essas regras da SPEC-028 nem da SPEC-037.
- **FR-003**: Cada tipo de aviso DEVE estar registrado num catálogo único, com o módulo de origem, o texto do push, o resumo da central, o destino do toque e se entra na central.
- **FR-004**: O sistema DEVE enviar push quando o aplicativo não está aberto na tela do item do aviso, para todos os aparelhos do destinatário com sessão ativa e permissão concedida.
- **FR-005**: O sistema NÃO DEVE enviar push nem guardar aviso para colaborador inativado, e NÃO DEVE enviar push para aparelho cuja sessão terminou.
- **FR-006**: O sistema NÃO DEVE avisar uma pessoa da própria ação.
- **FR-007**: O push NÃO DEVE conter conteúdo do item: nem texto de mensagem, nem título ou descrição de tarefa, nem nome de arquivo, nem nome ou e-mail de pessoa convidada. Ele mostra só o tipo do aviso e, quando houver, quem fez a ação (DEC-006 q2).
- **FR-008**: Tocar no push ou no aviso da central DEVE abrir o item, depois do login quando a sessão tiver expirado, ou mostrar que o item não está mais disponível. O servidor aplica a regra de quem vê de cada módulo.
- **FR-009**: Avisos do mesmo tipo e do mesmo item, ou da mesma ação, DEVEM ser agrupados no celular, sem um alerta sonoro a cada um.
- **FR-010**: O sistema DEVE manter uma central de notificações por colaborador, aberta pelo sino do cabeçalho, com os avisos do mais novo para o mais antigo, a marca de não lido e a ação "marcar todos como lidos".
- **FR-011**: O sino DEVE mostrar a quantidade de avisos não lidos da central.
- **FR-012**: O estado de lido DEVE valer em todos os aparelhos do colaborador e ser o mesmo do módulo de origem: abrir o item pela central ou pela tela do módulo marca o aviso como lido nos dois lugares.
- **FR-013**: Quem enviou um convite DEVE ser avisado quando o convite pendente é cancelado por inativação, por retirada de vínculo ou por transferência, com o motivo guardado pela SPEC-010 (DOC-066 c3, DEC-048 q1, DOC-069 q2).
- **FR-014**: Quem enviou um arquivo DEVE ser avisado quando a verificação o libera ou o recusa (DOC-076 q2).
- **FR-015**: O colaborador DEVE ser avisado quando a foto de perfil é recusada depois da conclusão do autocadastro, sem mudar o pop-up USR 17.21 (SPEC-017, FR-010).
- **FR-016**: Com o aviso entregue, as telas que deixaram de prometer aviso DEVEM voltar a prometê-lo: as confirmações e os bloqueios que cancelam convites (DEC-031 q4, DEC-033 q4 e DEC-048 q1) e a tela de resultado do envio de arquivo (DEC-065 q1).
- **FR-017**: O silêncio de conversa da SPEC-028 DEVE valer só para os avisos do Chat.
- **FR-018**: O colaborador NÃO DEVE poder desligar tipos de aviso no MVP, além do silêncio de conversa do Chat.
- **FR-019**: A central DEVE guardar os avisos por 30 dias, contados da data do aviso, e DEVE deixar de mostrar os mais antigos sem afetar o item (DEC-110 q3).

### Entidades principais

- **Tipo de aviso**: uma entrada do catálogo, com o módulo de origem, o texto do push, o resumo da central, o destino do toque, se entra na central e a regra de agrupamento.
- **Aviso**: um aviso entregue a um destinatário, com o tipo, o item a que se refere, quem fez a ação (quando houver), a data e a hora, e se já foi lido.
- **Aparelho para push**: o vínculo entre o aparelho do colaborador e o serviço de push, ligado à sessão, já definido pela SPEC-028.

## Critérios de sucesso *(obrigatório)*

### Resultados mensuráveis

- **SC-001**: Os cinco módulos enviam 100% dos avisos pelo caminho único, e nenhum módulo tem envio de push próprio, conferido na revisão de código.
- **SC-002**: Em 95% dos casos, o aviso disparado por uma ação chega ao celular em até 10 segundos, como no Chat.
- **SC-003**: Nenhum push contém conteúdo do item, verificado nos testes de contrato de cada tipo do catálogo.
- **SC-004**: Em 100% dos testes, o aviso aberto num aparelho aparece como lido nos outros aparelhos do mesmo colaborador e na tela do módulo de origem.
- **SC-005**: Um tipo de aviso novo entra no SURA só com a entrada no catálogo e o disparo pelo módulo, sem mudar o envio, a central nem as regras comuns.

## Premissas

- O push é o da SPEC-028, que depende do ADR do push (FCM/APNs, DEC-006 q2). Como o caminho único é montado e como a SPEC-028 e a SPEC-037 passam a usá-lo fica no `plan.md`, com o Tech Lead.
- Não há aviso por e-mail nem por SMS: o SURA não funciona como serviço de e-mail (Visão do Produto).
- A central segue a regra de acesso de cada módulo: o aviso não dá acesso ao item, só leva até ele.
- A revisão da DEC-091 q1 foi registrada na DEC-110 q1 (2026-12-14). A SPEC-037 é planejada depois do plano desta spec.
- Os links para as SPEC-001, 010, 017, 028 e 037 só resolvem depois do merge de cada uma.
