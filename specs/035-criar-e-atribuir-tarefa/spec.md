# Especificação da funcionalidade: Criar e atribuir tarefa

**Branch da spec**: `feat/SPEC-035-criar-e-atribuir-tarefa`

**Tarefa no Suricato**: SPEC-035 — Criar e atribuir tarefa

**Criada em**: 2026-12-02

**Entrada**: descrição de quem pediu: "Primeira spec do módulo Gerenciamento de Tarefas, no recorte do MVP da DEC-022: criar lembrete para si, atribuir tarefa a um colega da mesma propriedade, criar tarefa a partir do Chat e registrar o histórico da tarefa. Quem atribui e quem vê seguem as sugestões da DEC-023, pendente do Tech Lead."

**Módulo**: Gerenciamento de Tarefas (módulo 4 da Visão do Produto). Sigla `TAR` para RF-, RN- e FEAT- (decisão da PO de 2026-12-02).

## Referências do acervo

- [Decisões do Suricato](https://suricatotask.lovable.app/decisoes):
  - **DEC-022 q1**: o MVP tem tarefas entre pessoas e lembretes pessoais; chamados por setor ficam para depois.
  - **DEC-022 q2**: quem atribuiu acompanha pelo bloco "Enviadas" de Minhas tarefas.
  - **DEC-022 q3**: os blocos de Minhas tarefas são Lembretes, Recebidas e Enviadas. "Lembrete" é só o item pessoal, e o alerta automático se chama "aviso de prazo".
  - **DEC-034 q1**: os cenários 3.2, 3.5, 3.6 e 3.7, o aviso na conversa do 3.4, o FR-010, o FR-011, o SC-003 e os estados da origem da tarefa passaram para a história 5 da SPEC-030.
  - **DEC-034 q2**: depois de salvar, o colaborador volta para a tela de onde abriu a criação; a volta para Minhas tarefas entra na SPEC-036.
- **DEC-023**, mão única, decidida pelo Tech Lead com as respostas sugeridas pela PO e confirmada em reunião em 2026-12-04; registrada no [ADR-047](../../docs/02-arquitetura/adrs/ADR-047-quem-atribui-e-quem-ve-tarefas.md):
  - **q1**: qualquer colaborador cria lembrete para si e atribui tarefa a colegas ativos da mesma propriedade.
  - **q2**: o gestor é o gestor organizacional e vê as tarefas atribuídas à equipe, nunca os lembretes.
- [Visão do Produto](../../docs/01-produto/visao-e-estrategia/visao-do-produto.md):
  - Módulo 4: "criação, atribuição, acompanhamento, atualização e conclusão de tarefas".
  - Objetivo 1 e os indicadores "taxa de rastreabilidade completa" (meta de 95%) e "tempo de ciclo das demandas".
- [Regras de negócio da Estrutura Organizacional](../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md), `RN-ORG-113` a `RN-ORG-115` (em revisão): gestor organizacional derivado da estrutura. Esta spec usa o gestor na troca automática do FR-017. O que ele vê fica para o Painel da equipe.
- [SPEC-030 — Menções, reações, citações e comandos](../030-mencoes-e-reacoes/spec.md), história 5: criar tarefa pela ação na mensagem e pelo comando /tarefa, o aviso na conversa, o link para a mensagem de origem e a mensagem de origem apagada (DEC-034). Aquela história depende desta spec.
- [SPEC-031 — Edição e exclusão de mensagens](../031-edicao-e-exclusao-de-mensagens/spec.md): os avisos "mensagem apagada" e "removida pela moderação", que a história 5 da SPEC-030 mostra na tarefa (DEC-034).
- [Pesquisa de dores operacionais e comunicação](../../docs/01-produto/discovery-e-pesquisas/pesquisa-de-dores-operacionais-e-comunicacao.md):
  - 41,7% não sabem quem conduz a demanda.
  - 56,3% relatam perda de informação.
  - 33,3% apontam falta de histórico.
  - 54,2% esperam acompanhar demandas pelo Chat (seção 4.6).

## Dependências entre specs

Nenhuma dependência de spec sem merge declarada.

## Telas e frames do Figma

Frames da página SPEC 035 — CRIAR E ATRIBUIR TAREFA, seção Mobile, do arquivo WIREFRAME ([página](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2975-4590)). Os frames trazem os textos e os estados de cada tela; esta spec não copia propriedades visuais.

| Tela | Frames | Estados que se aplicam | Depende de |
| --- | --- | --- | --- |
| Criar tarefa | [TAR 35.01 · Inicial](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2978-4608), [TAR 35.02 · Lembrete preenchido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2978-4718), [TAR 35.03 · Atribuída a um colega](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2978-4810), [TAR 35.04 · Prazo no passado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2978-4902) | Inicial, preenchido, prazo no passado (nasce atrasada) | — |
| Validação e envio | [TAR 35.05 · Erro de validação (sem título)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2978-5159), [TAR 35.06 · Salvando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2978-5255), [TAR 35.07 · Sucesso (volta para Minhas tarefas)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2978-4997), [TAR 35.08 · Erro do servidor](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2978-5355), [TAR 35.09 · Sem conexão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2978-5452) | Erro de validação, carregamento (salvando), sucesso, erro, offline | — |
| Escolha do responsável | [TAR 35.10 · Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2979-5083), [TAR 35.11 · Preenchido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2979-5164), [TAR 35.12 · Busca pelo nome](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2979-5291), [TAR 35.13 · Vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2979-5359), [TAR 35.14 · Erro](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2979-5428) | Carregamento, preenchido, vazio, erro | — |
| A partir do Chat e origem | [TAR 35.15 · Preenchido a partir do Chat](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2979-5495), [TAR 35.16 · Chat — Tarefa criada (aviso na conversa)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2980-4590), [TAR 35.17 · Origem sem acesso à conversa](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2979-5598), [TAR 35.18 · Origem com mensagem apagada](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2979-5717), [TAR 35.19 · Origem removida pela moderação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2979-5829) | Preenchido, sucesso (volta para a conversa); os estados da origem (35.17 a 35.19) e o aviso na conversa do 35.16 são da história 5 da SPEC-030 (DEC-034) | — |
| Sem permissão | [TAR 35.20 · Minhas tarefas — Sem permissão de criar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3005-5574), [TAR 35.21 · Acesso negado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3005-5729), [Nota · PROPOSTA — Texto do acesso negado (35.21)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3005-5782) | Sem permissão | — |

Componentes do Design System: Avatar (pessoas) e Button. Componentes do módulo, na seção "COMPONENTES — TAREFAS" da página SPEC 035: `Tarefas / Item de tarefa`, `Tarefas / Selo de status`, `Tarefas / Card indicador`, `Tarefas / Pessoa da equipe` e `Tarefas / Aviso flutuante`. Do Chat: `Chat / Navbar Top` e os ícones Phosphor.

Os estados da origem da tarefa (TAR 35.17 a 35.19) e o aviso "Fulano criou a tarefa X" na conversa (TAR 35.16) passaram para a história 5 da SPEC-030 (DEC-034); ficam na página desta spec só como referência. O TAR 35.07 mostra a volta para Minhas tarefas quando a criação foi aberta de lá; a volta para a tela de origem é a regra (DEC-034 q2).

A nota ao lado do TAR 35.21 é uma proposta de texto do acesso negado, ainda pendente de validação da UX/UI; vale o texto do frame.

**Pedido para a UX/UI**: decidir onde o módulo entra no app, se numa aba própria ou num item do menu. Esta spec não decide; a página da SPEC-037 desenha a entrada de Minhas tarefas no menu (TAR 37.07).

## Cenários de usuário e testes *(obrigatório)*

### História de usuário 1 - Criar um lembrete para mim (Prioridade: P1)

O colaborador anota algo que precisa fazer, como "conferir o estoque de amenities". Ele cria um lembrete só com o título, ou com descrição e prazo. O lembrete é dele: ninguém mais vê.

**Por que esta prioridade**: é o uso mais simples do módulo e não depende de outra pessoa. Sozinho, já tira do papel e da memória o que hoje se perde.

**Teste independente**: criar um lembrete só com título e outro com descrição e prazo. Conferir que os dois aparecem para quem criou e que outro colaborador não os vê.

**Cenários de aceite**:

1. **Dado** o formulário de criação, **quando** o colaborador preenche só o título e salva, **então** o lembrete é criado com status A fazer, sem prazo, e com ele mesmo como responsável (TAR 35.01).
2. **Dado** o formulário, **quando** o colaborador preenche título, descrição e prazo, com ou sem hora, e salva, **então** o lembrete é criado com esses dados (TAR 35.02).
3. **Dado** o formulário sem título, **quando** o colaborador tenta salvar, **então** a criação é recusada com aviso no campo, e o que ele digitou nos outros campos continua lá (TAR 35.05).
4. **Dado** um lembrete criado, **quando** outro colaborador, inclusive o gestor organizacional de quem criou, procura por ele, **então** não o encontra, e o servidor recusa a leitura feita direto na API.
5. **Dado** a criação concluída, **quando** o lembrete é salvo, **então** aparece um aviso flutuante de sucesso, como no Chat, e o colaborador volta para a tela de onde abriu a criação (TAR 35.07). A volta para Minhas tarefas entra na [SPEC-036](../036-minhas-tarefas/spec.md) (DEC-034 q2).

---

### História de usuário 2 - Atribuir uma tarefa a um colega (Prioridade: P1)

O colaborador cria uma tarefa e escolhe um colega como responsável, como a recepcionista que pede à governança para arrumar o quarto 204. A escolha mostra só os colegas ativos da mesma propriedade, com nome, foto e cargo. Só quem criou e o responsável veem a tarefa.

**Por que esta prioridade**: responde à dor de não saber quem conduz a demanda (41,7%). É o centro do módulo e o que tira os pedidos do WhatsApp.

**Teste independente**: com dois colaboradores da mesma propriedade e um de outra, atribuir uma tarefa ao colega da mesma propriedade e conferir quem a vê. Tentar atribuir ao de outra propriedade direto na API e conferir a recusa.

**Cenários de aceite**:

1. **Dado** o formulário de criação, **quando** o colaborador abre a escolha do responsável, **então** vê só os colegas ativos da mesma propriedade, com nome, foto e cargo, e pode procurar pelo nome (TAR 35.10 a 35.12).
2. **Dado** um colega escolhido, **quando** o colaborador salva, **então** a tarefa é criada com status A fazer, com o colega como responsável e com quem criou registrado (TAR 35.03).
3. **Dado** uma tarefa atribuída, **quando** quem criou ou o responsável a procuram, **então** a encontram. Um terceiro que não é o gestor organizacional do responsável não a vê, e o servidor recusa a leitura feita direto na API.
4. **Dado** uma tentativa de atribuir a alguém de outra propriedade, inativo ou inexistente, feita direto na API, **quando** o servidor recebe, **então** recusa a criação, e nenhuma tarefa é criada.
5. **Dado** a escolha do responsável, **quando** o colaborador escolhe a si mesmo, **então** é criado um lembrete, como na história 1 ("Eu (lembrete)" no TAR 35.11).
6. **Dado** o formulário sem responsável escolhido, **quando** o colaborador salva, **então** é criado um lembrete, porque o responsável padrão é quem cria (TAR 35.01).
7. **Dado** o colaborador sem nenhum colega ativo na propriedade, **quando** abre a escolha, **então** vê o estado vazio e ainda pode criar um lembrete (TAR 35.13).
8. **Dado** a data de prazo, **quando** o colaborador escolhe um dia anterior a hoje, ou uma hora que já passou no dia de hoje, **então** a tarefa é criada e já nasce atrasada, o que permite registrar algo que ficou para trás, com o aviso do TAR 35.04 (decisão da PO de 2026-12-02).

---

### História de usuário 3 - Criar uma tarefa a partir do Chat (Prioridade: P2)

Um pedido chega no Chat, e o colaborador o transforma em tarefa pela ação "Criar tarefa" na mensagem ou pelo comando /tarefa ([SPEC-030](../030-mencoes-e-reacoes/spec.md), história 5). O formulário desta spec abre com o texto e a origem preenchidos. A tarefa guarda a referência à mensagem de origem. O comando /tarefa, o aviso na conversa e a abertura do link para a mensagem são da história 5 da SPEC-030 (DEC-034).

**Por que esta prioridade**: liga a conversa ao acompanhamento da demanda, que 54,2% esperam do Chat. Depende do Chat; as histórias 1 e 2 já entregam valor sem ele.

**Teste independente**: abrir o formulário com o texto e a origem de uma mensagem de grupo, conferir o texto e a origem guardada e a volta para a conversa depois de salvar.

**Cenários de aceite**:

1. **Dado** uma mensagem do Chat, **quando** o colaborador escolhe "Criar tarefa", **então** o formulário abre com o texto da mensagem no título e na descrição e com a origem preenchida (TAR 35.15). Ele pode mudar o texto antes de salvar.
2. *Passou para a história 5 da [SPEC-030](../030-mencoes-e-reacoes/spec.md) (DEC-034).*
3. **Dado** um texto de mensagem maior do que cabe no título, **quando** o formulário abre, **então** o título recebe o começo do texto e a descrição recebe o texto inteiro.
4. **Dado** uma tarefa criada a partir do Chat, **quando** o colaborador salva, **então** aparece o aviso flutuante de sucesso, e ele volta para a conversa (TAR 35.16). O aviso "Fulano criou a tarefa X" na conversa passou para a história 5 da SPEC-030 (DEC-034).
5. *Passou para a história 5 da [SPEC-030](../030-mencoes-e-reacoes/spec.md) (DEC-034).*
6. *Passou para a história 5 da [SPEC-030](../030-mencoes-e-reacoes/spec.md) (DEC-034).*
7. *Passou para a história 5 da [SPEC-030](../030-mencoes-e-reacoes/spec.md) (DEC-034).*
8. **Dado** o formulário aberto a partir do Chat, **quando** o colaborador cancela, **então** nenhuma tarefa é criada, e nada aparece na conversa.

---

### História de usuário 4 - Histórico da tarefa (Prioridade: P2)

Toda tarefa e todo lembrete guardam um histórico funcional, separado da trilha de auditoria ([ADR-029](../../docs/02-arquitetura/adrs/ADR-029-historico-funcional-separado-da-auditoria.md)). Ele guarda a criação e cada alteração, com autor, data e hora, valor anterior e novo. Ninguém altera nem apaga o histórico. A mesma criação ou alteração também entra na trilha de auditoria do [ADR-008](../../docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md). No MVP, o histórico é guardado, mas não há tela que o mostre ao colaborador.

**Por que esta prioridade**: sustenta o indicador "taxa de rastreabilidade completa" (meta de 95%) e a dor de falta de histórico (33,3%). Não muda o que o colaborador vê no MVP, por isso vem depois das histórias de criação.

**Teste independente**: criar uma tarefa e conferir o item da criação no histórico e o evento na trilha de auditoria. Conferir que nenhuma rota permite alterar ou apagar o item.

**Cenários de aceite**:

1. **Dado** uma tarefa ou um lembrete criado, **quando** o histórico é conferido, **então** tem o item da criação, com:
   - quem criou;
   - data e hora;
   - os valores iniciais: título, descrição, responsável, prazo, status e origem.

   A trilha de auditoria tem o evento correspondente.
2. **Dado** o histórico de uma tarefa, **quando** alguém tenta alterar ou apagar um registro, inclusive direto na API, **então** o servidor recusa.
3. **Dado** as alterações feitas pelas specs seguintes, como status, prazo e responsável, **quando** acontecem, **então** entram no mesmo histórico, com autor, data e hora, valor anterior e novo.
4. **Dado** a criação a partir do Chat, **quando** o registro é feito, **então** o histórico guarda a referência à mensagem de origem, e não o conteúdo da conversa além do texto copiado para a tarefa.

---

### Casos de borda

- **Toque duplo em salvar**: cria uma tarefa só; enquanto salva, o botão mostra "Criando…" (TAR 35.06).
- **Sem conexão**: a criação fica indisponível, com aviso, e o formulário mantém o que foi digitado (TAR 35.09).
- **Falha do servidor ao salvar**: aparece um aviso de erro com a opção de tentar de novo, e o formulário mantém o que foi digitado (TAR 35.08).
- **Responsável inativado com tarefa aberta** (decisão da PO de 2026-12-02):
  - As tarefas abertas atribuídas a ele passam para o gestor organizacional dele (`RN-ORG-113` a `RN-ORG-115`).
  - Sem gestor ativo, ou quando o gestor é o próprio inativado, a tarefa volta para quem criou.
  - Se quem criou também estiver inativo, a tarefa passa ao gestor organizacional de quem criou. Sem ele, fica como está (DEC-035).
  - Quem criou continua acompanhando a tarefa em Enviadas.
  - Os lembretes do inativado são excluídos na inativação: saem de vista, mas o histórico e o evento de auditoria ficam guardados até o fim do prazo de guarda.
- **Responsável transferido de propriedade** (`RN-ORG-118`; decisão da PO de 2026-12-02):
  - As tarefas abertas atribuídas a ele voltam para quem criou, que pode escolher outro responsável da propriedade.
  - Os lembretes dele continuam com ele, porque quem criou é ele mesmo.
- **Mudança automática de responsável** (inativação e transferência): entra no histórico como alteração feita pelo sistema, com o motivo, o responsável anterior e o novo.
- **Colega inativado ou transferido enquanto o formulário está aberto**: ao salvar, o servidor recusa, como no cenário 4 da história 2, e o colaborador escolhe outro responsável sem perder o resto do formulário.
- **Quem criou é inativado**: a tarefa continua com o responsável. O que muda no bloco Enviadas é da spec Minhas tarefas.
- **Título com espaços só**: conta como título vazio e é recusado.
- **Perfil sem a permissão de criar ou de ver tarefas** (ADR-047): a entrada de criação não aparece (TAR 35.20). Uma tentativa direta é recusada com aviso de acesso negado, e nada é criado (TAR 35.21).
- **Fora desta spec, por ser de outras specs do módulo**: a tela Minhas tarefas, a edição, a mudança de status e a conclusão; os avisos de prazo, de atribuição e de conclusão; o Painel da equipe; a busca.
- **Fora do MVP (DEC-022 e recorte da PO)**: chamados por setor, tarefas recorrentes, lembrete com dia e hora personalizados, subtarefas e checklists, vários responsáveis, quadro kanban, etiquetas, prioridades, comentários e anexos na tarefa, relatórios e exportação.

## Requisitos *(obrigatório)*

### Requisitos funcionais

- **FR-001**: O colaborador DEVE poder criar uma tarefa com título obrigatório de uma linha e, opcionalmente, descrição e prazo (data, com hora opcional).
- **FR-002**: O servidor DEVE recusar a criação sem título, ou com título só de espaços.
- **FR-003**: Toda tarefa DEVE nascer com status A fazer. Os status do módulo são A fazer, Em andamento e Concluída.
- **FR-004**: O responsável DEVE ser uma pessoa só. Sem escolha, o responsável é quem cria.
- **FR-005**: A tarefa em que quem criou é o responsável DEVE ser tratada como lembrete e DEVE ficar visível só para quem criou (DEC-022 q1 e q3; DEC-023 q2).
- **FR-006**: A escolha do responsável DEVE mostrar só os colegas ativos da mesma propriedade de quem cria, com nome, foto e cargo (DEC-023 q1).
- **FR-007**: O servidor DEVE recusar a atribuição a pessoa de outra propriedade, inativa ou inexistente.
- **FR-008**: A tarefa atribuída DEVE ficar visível só para quem criou, para o responsável e para o gestor organizacional do responsável, este pelo Painel da equipe (DEC-023 q2). O servidor DEVE aplicar essa regra.
- **FR-009**: O sistema DEVE abrir a criação a partir do Chat com o texto da mensagem e a origem preenchidos, guardando na tarefa a referência à mensagem.
- **FR-010**: *Passou para a SPEC-030 (DEC-034).*
- **FR-011**: *Passou para a SPEC-030 (DEC-034).*
- **FR-012**: O sistema DEVE registrar no histórico a criação e toda alteração da tarefa, com autor, data e hora, valor anterior e novo. NINGUÉM DEVE poder alterar nem apagar o histórico.
- **FR-013**: A criação e toda alteração DEVEM ser registradas também na trilha de auditoria (ADR-008), separada do histórico funcional (ADR-029). No MVP, nenhuma tela mostra o histórico ao colaborador.
- **FR-014**: O sistema DEVE criar uma tarefa só quando o pedido de criação chega repetido, como no toque duplo em salvar.
- **FR-015**: O sistema DEVE aceitar prazo no passado na criação, e a tarefa nasce atrasada (decisão da PO de 2026-12-02).
- **FR-016**: O sistema DEVE guardar tarefas, lembretes e histórico por 5 anos contados da conclusão da tarefa, como as mensagens do Chat (DEC-007 q1), e excluí-los automaticamente depois (decisão da PO de 2026-12-02).
- **FR-017**: Na inativação do responsável, o sistema DEVE passar as tarefas abertas dele ao gestor organizacional dele, ou a quem criou quando não há gestor ativo. Se quem criou também estiver inativo, a tarefa passa ao gestor organizacional de quem criou; sem ele, fica como está (DEC-035). O sistema DEVE excluir os lembretes do inativado e manter o histórico deles (decisão da PO de 2026-12-02).
- **FR-018**: Na transferência do responsável para outra propriedade, o sistema DEVE devolver as tarefas abertas atribuídas a ele a quem criou, e manter os lembretes dele (decisão da PO de 2026-12-02).

### Entidades principais

- **Tarefa**:
  - Título, obrigatório.
  - Descrição, opcional.
  - Quem criou.
  - Responsável: uma pessoa; por padrão, quem cria.
  - Prazo, opcional: data, com hora opcional.
  - Status: A fazer, Em andamento ou Concluída.
  - Origem, opcional: mensagem do Chat.
  - Data de criação e data de conclusão.
- **Lembrete**: tarefa em que quem criou é o responsável. Só quem criou vê.
- **Origem no Chat**: a referência da tarefa à mensagem e à conversa de onde ela veio, sem cópia da conversa.
- **Registro do histórico**: tarefa, o que mudou, autor, data e hora, valor anterior e novo. Não pode ser alterado.

## Critérios de sucesso *(obrigatório)*

### Resultados mensuráveis

- **SC-001**: O colaborador cria um lembrete só com título em menos de 15 segundos.
- **SC-002**: O colaborador atribui uma tarefa a um colega, com título e prazo, em menos de 45 segundos.
- **SC-003**: *Passou para a SPEC-030, onde é o SC-004 (DEC-034).*
- **SC-004**: Nenhuma tarefa ou lembrete fica visível a quem não deveria vê-lo, e nenhuma tarefa traz o conteúdo da conversa de origem. Verificado nos testes de contrato e de integração. Abrir a origem da tarefa é da SPEC-030 (DEC-034).
- **SC-005**: 100% das tarefas criadas têm o registro da criação no histórico, o que sustenta a meta de 95% de rastreabilidade completa da Visão do Produto.
- **SC-006**: A lista de colegas para a escolha do responsável abre em até 2 segundos numa propriedade com até 300 colaboradores ativos.

## Premissas

- As regras de quem atribui e quem vê (FR-005 a FR-008) seguem a DEC-023, decidida pelo Tech Lead com as respostas sugeridas pela PO, confirmada em 2026-12-04 e registrada no ADR-047.
- Três decisões da PO de 2026-12-02 passam no teste de mão única. Elas estão na **DEC-024** (q1 a q3), decidida pelo Tech Lead com as respostas da PO, confirmada em 2026-12-04 e registrada no [ADR-046](../../docs/02-arquitetura/adrs/ADR-046-guarda-e-troca-automatica-de-responsavel-das-tarefas.md):
  - o tempo de guarda (FR-016), porque exclui dados e toca LGPD; o prazo de 5 anos do Chat também depende do jurídico ou do DPO (DEC-007);
  - a passagem das tarefas do inativado ao gestor e a exclusão dos lembretes dele (FR-017), porque mudam quem vê a tarefa e excluem dados;
  - a devolução das tarefas do transferido a quem criou (FR-018), porque muda quem vê a tarefa.

  O prazo no passado (FR-015) e a sigla `TAR` são de mão dupla e já valem.
- A "mesma propriedade" é a do vínculo oficial ativo de quem cria e do responsável, do Serviço de Usuários. O colaborador com responsabilidades em outra propriedade não ganha colegas de lá por isso.
- O gestor organizacional (`RN-ORG-113` a `RN-ORG-115`, em revisão) entra na visibilidade do FR-008, cuja tela é a do Painel da equipe, em spec própria, e na troca automática do FR-017.
- Pela DEC-023 q1, todo colaborador ativo pode criar tarefa. As permissões de criar e de ver tarefas são concedidas a todos os perfis (ADR-047). A recusa por falta de permissão, como no cenário 4 da história 5 da SPEC-030, só acontece com um perfil que ficou sem elas.
- Quem pode mudar prazo e responsável depois da criação, e se o responsável pode recusar ou devolver a tarefa, ficam para a spec Minhas tarefas.
- O aviso de atribuição para o responsável fica para a spec Prazos e avisos, na base de notificações da [SPEC-028](../028-notificacoes/spec.md).
- A história 3 desta spec cobre o formulário aberto com o texto e a origem; quem o abre a partir da mensagem é a SPEC-030. O que mais depende do Chat está na história 5 da SPEC-030 (DEC-034). As histórias 1, 2 e 4 não dependem do Chat.
- O serviço dono das tarefas, o contrato e a forma de guardar o histórico ficam no `plan.md`.
- Os links para as specs do Chat (SPEC-028, SPEC-030 e SPEC-031) só resolvem depois do merge de cada uma.
