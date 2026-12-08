# Especificação da funcionalidade: Transferência de colaboradores

**Branch da spec**: `feat/SPEC-018-transferencia-de-colaboradores`

**Tarefa no Suricato**: SPEC-018 (chave provisória `SPEC-018` enquanto o Suricato não der chave à tarefa criada à mão)

**Criada em**: 2026-11-23

**Entrada**: descrição de quem pediu: "Transferência de colaboradores. Use o número 018 e o nome curto `transferencia-de-colaboradores` (pasta specs/018-transferencia-de-colaboradores/). Use como base as Tasks TASK-USER-030, TASK-ORG-034 (docs/09-tasks/), a referência FEAT-USER-005 e 012 e as decisões já registradas no acervo. Descreva só o que ainda falta fazer, sem repetir o que já está entregue."

## Referências do acervo

Esta spec descreve só o que falta. O comportamento atual da transferência individual, o vínculo único e o convite continuam nos documentos abaixo e não são copiados aqui.

- [FEAT-USER-005 — Transferência de usuário](../../docs/03-modulos/usuarios/features/feat-user-005-transferencia-de-usuario.md): transferência imediata, histórico do vínculo anterior, gestor derivado do destino. Registra também que o lote usa N chamadas de `transferUser`, sem atomicidade entre elas, e as três recomendações de tela ainda sem resposta da UX/UI.
- [FEAT-USER-012 — Convite de funcionário](../../docs/03-modulos/usuarios/features/feat-user-012-convite-de-funcionario.md): o convite pendente é cancelado, e não transferido.
- [Regras de negócio de Estrutura Organizacional](../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão): `RN-USER-11`, `RN-USER-21` a `RN-USER-25`, `RN-USER-108` (convite não é transferido), `RN-USER-109` (transferência imediata), `RN-ORG-56` a `RN-ORG-58` e `RN-ORG-137` (inativação da propriedade e tratamento dos colaboradores e dos convites).
- [Contrato OpenAPI de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml): operação `transferUser` (permissão `users.users.transfer`, escopo, travas do ADR-030, recusa de convite com `USER_INVALID_STATE`), já implementada.
- [ADR-016](../../docs/02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md), [ADR-030](../../docs/02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md) e [ADR-008](../../docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md).
- [TASK-DOC-069](../../docs/09-tasks/documentacao/task-doc-069-decidir-a-transferencia-em-lote-e-o-vinculo-do-colaborador.md): decisões de Produto (DOC-069, confirmada em 2026-11-06) e do executor de 2026-11-13.
- [Especificação de UX/UI — Estrutura Organizacional](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md) e [de Usuários](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md), seção 12.

**Já entregue e fora desta spec**: a operação `transferUser` e sua implementação (TASK-USER-017) e a transferência individual no detalhe do usuário no aplicativo (TASK-USER-018).

**Substitui as Tasks** TASK-USER-030 (transferência em lote, backend) e TASK-ORG-034 (colaboradores vinculados e transferência, aplicativo), conforme o ADR-039.

## Telas e frames do Figma

Página REVIEW TELAS, [seção PROPRIEDADES → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-7492) (arquivo WIREFRAME). Os frames PROP 09 e PROP 10 foram consultados pelo MCP do Figma em 2026-11-23; os demais vêm da lista da TASK-ORG-034. As propriedades visuais ficam no Figma e no Design System; os textos entre aspas foram lidos dos frames.

| Tela | Frame | Estado |
| --- | --- | --- |
| Colaboradores vinculados | [PROP 09 · Lista](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-10212) | preenchido, com seleção |
| Colaboradores vinculados | [PROP 09.3 · Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-10359) | carregamento |
| Colaboradores vinculados | [PROP 09.4 · Vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-10411) | vazio |
| Colaboradores vinculados | [PROP 09.5 · Sem resultados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-10445) | vazio da busca |
| Colaboradores vinculados | [PROP 09.6 · Erro de carregamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-10484) | erro |
| Colaboradores vinculados | [PROP 09.7 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-10519) | sem permissão |
| Escolha do destino | [PROP 10 · Transferir](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-10267) | preenchido, com seleção |
| Escolha do destino | [PROP 10.1 · Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-10555) | carregamento |
| Escolha do destino | [PROP 10.2 · Sem resultados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-10607) | vazio da busca |
| Escolha do destino | [PROP 10.3 · Erro de carregamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-10646) | erro |
| Escolha do destino | [PROP 10.4 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-10681) | sem permissão |
| Confirmação | [PROP 09.1 · Transferir — Confirmação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-10332) | confirmação |
| Conclusão | [PROP 09.2 · Transferir — Concluído](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-10340) | sucesso |

**Estados sem frame** (a UX/UI desenha ou aprova): indisponível (serviço de Usuários ou de Estrutura Organizacional fora do ar), offline e resultado parcial da transferência (ver história 3). Os componentes do Design System são os já usados nas telas de propriedades (TASK-ORG-012); a UX/UI confirma o nome de cada um.

**Comportamento dos frames**:

- **Colaboradores vinculados (PROP 09)**: título "Colaboradores vinculados" e texto "Hotel Praia Grande tem 12 colaboradores ativos ou com convite pendente. Transfira todos para outra propriedade para poder inativar esta propriedade."; cartão "Colaboradores" com "Marque quem será transferido. A propriedade só pode ser inativada quando não restar ninguém."; busca "Buscar colaborador"; contagem "2 de 12 selecionados"; cada linha mostra nome e cargo ("Marina Souza · Gerente") com caixa de seleção; "Mostrando 1–8 de 12 colaboradores"; barra fixa com "Voltar" e "Transferir (2)".
- **Escolha do destino (PROP 10)**: título "Transferir colaboradores" e "Escolha a propriedade que vai receber Marina Souza e Carlos Lima."; cartão "Propriedade de destino" com "Escolha uma única propriedade. Todos os selecionados vão para ela e mantêm o cargo e o setor atuais."; busca "Buscar propriedade"; "Destino: Hotel Centro"; a propriedade atual aparece desabilitada, marcada "· atual"; "Mostrando 1–6 de 9 propriedades"; barra fixa com "Cancelar" e "Transferir (2)".
- **Confirmação (PROP 09.1)** e **Concluído (PROP 09.2, com "Voltar para a propriedade")**: textos conforme os frames.

## Cenários de usuário e testes *(obrigatório)*

### História de usuário 1 - Transferir vários colaboradores de uma propriedade para outra (Prioridade: P1)

Quem tem a permissão de transferir abre a tela de colaboradores vinculados de uma propriedade, marca os colaboradores, escolhe uma única propriedade de destino, confirma e vê a conclusão. Cada colaborador mantém o cargo e o setor atuais, e a transferência é imediata, sem aceite do destino (`RN-USER-109`).

**Por que esta prioridade**: é o que falta para o usuário conseguir esvaziar uma propriedade e inativá-la (`RN-ORG-56` e `RN-ORG-57`) sem transferir um a um no detalhe de cada usuário, que é o que existe hoje.

**Teste independente**: com uma propriedade com 3 colaboradores ativos e uma propriedade de destino compatível, selecionar 2, escolher o destino e confirmar; os 2 passam a ter vínculo oficial único no destino, e o terceiro continua na origem.

**Cenários de aceite**:

1. **Dado** uma propriedade com colaboradores ativos e quem tem a permissão `users.users.transfer`, **quando** abre "Colaboradores vinculados", **então** vê a lista com nome e cargo, a busca, a seleção por caixa, "N de M selecionados" e a paginação, como no PROP 09.
2. **Dado** nenhum colaborador selecionado, **quando** olha a barra de ação, **então** não consegue avançar (**Transferir (N)** só vale com N maior que zero).
3. **Dado** colaboradores selecionados, **quando** toca em **Transferir (N)**, **então** abre a escolha do destino, com uma única propriedade selecionável, busca por nome e a propriedade atual desabilitada, como no PROP 10.
4. **Dado** um destino escolhido, **quando** toca em **Transferir (N)**, **então** vê a confirmação do PROP 09.1, e nada é transferido antes de confirmar.
5. **Dado** a confirmação aceita, **quando** todas as transferências dão certo, **então** vê o PROP 09.2, e **Voltar para a propriedade** leva ao detalhe da propriedade.
6. **Dado** a transferência concluída, **quando** volta à lista, **então** os transferidos não aparecem mais na propriedade de origem e cada um tem um único vínculo oficial ativo no destino, com o vínculo anterior encerrado no histórico (`RN-USER-11` e `RN-USER-22`) e o gestor derivado do destino.
7. **Dado** um colaborador transferido, **quando** se consulta a auditoria, **então** há um evento por colaborador (ADR-008), e as permissões dele refletem o novo vínculo.

---

### História de usuário 2 - Respeitar as mesmas regras da transferência individual em cada colaborador (Prioridade: P1)

Cada colaborador do lote é transferido como se fosse sozinho: a permissão, o alcance por escopo e as travas de hierarquia do ADR-030 valem para cada um, e o que é recusado numa transferência individual é recusado no lote.

**Por que esta prioridade**: sem isso o lote abriria um caminho para contornar as travas de autorização, que são inegociáveis (constituição, princípio IV).

**Teste independente**: com um lote de 3, em que o solicitante não alcança um dos colaboradores, os outros 2 são transferidos e o terceiro é recusado, com o motivo.

**Cenários de aceite**:

1. **Dado** um lote com um colaborador de cargo igual ou superior ao do solicitante, **quando** confirma, **então** esse colaborador não é transferido (recusa por falta de alcance), e os demais seguem.
2. **Dado** um lote com um colaborador cujo destino seria idêntico ao vínculo atual, **quando** confirma, **então** ele não é transferido e não gera histórico.
3. **Dado** um lote com colaboradores bloqueados, em cadastro pendente ou ativos, **quando** confirma, **então** todos são transferidos (a operação já os aceita).
4. **Dado** que o solicitante não tem `users.users.transfer`, **quando** abre a tela, **então** vê o estado sem permissão (PROP 09.7, ou PROP 10.4 na escolha do destino) e não consegue transferir.

---

### História de usuário 3 - Resultado parcial do lote (Prioridade: P2)

Como cada transferência do lote é independente e sem atomicidade entre elas, parte do lote pode ser feita e parte pode falhar. O usuário precisa saber quem foi transferido e quem não foi, e o motivo.

**Por que esta prioridade**: sem isso o usuário não saberia o que falta antes de inativar a propriedade.

**Teste independente**: com um lote em que um dos colaboradores é recusado, a tela mostra quem foi transferido, quem não foi e o motivo de cada um.

**Cenários de aceite**:

1. **Dado** um lote em que alguns são recusados, **quando** o processamento termina, **então** os aceitos ficam transferidos (sem desfazer), e a tela identifica cada recusado pelo nome com o motivo, em linguagem do usuário (sem código técnico).
2. **Dado** uma falha de rede ou de serviço no meio do lote, **quando** termina, **então** a tela não afirma sucesso total e diferencia os transferidos dos não processados.
3. **Dado** o resultado parcial, **quando** o usuário volta à lista, **então** os que continuam na propriedade de origem aparecem na lista, e os transferidos não.

> [NEEDS CLARIFICATION: ao concluir a transferência de vários colaboradores, a tela lista quem não pôde ser transferido, com o motivo de cada um e a opção de tentar de novo só nesses (recomendação do executor da TASK-DOC-069, ainda sem resposta da UX/UI)? Se sim, qual o desenho do estado de resultado parcial, que não tem frame?]

---

### História de usuário 4 - Convites pendentes na tela de colaboradores vinculados (Prioridade: P2)

O texto do PROP 09 diz que a propriedade tem colaboradores "ativos ou com convite pendente", mas o convite pendente não é transferido: é cancelado e um novo convite é enviado (`RN-USER-108` e `RN-ORG-58`), e `transferUser` o recusa com `USER_INVALID_STATE`.

**Por que esta prioridade**: o frame e a regra se contradizem se o convite aparecer como selecionável, e o contador "N de M" precisa ser coerente com o que se pode transferir.

**Teste independente**: com uma propriedade com 2 colaboradores e 1 convite pendente, o convite nunca entra no lote.

**Cenários de aceite**:

1. **Dado** uma propriedade com convite pendente (convidado ou convite expirado), **quando** o usuário abre a tela, **então** o convite nunca é transferido, nem sozinho nem junto com outros colaboradores.
2. **Dado** a tela de colaboradores vinculados, **quando** há convites pendentes, **então** o usuário é avisado de que eles não são transferidos.

> [NEEDS CLARIFICATION: como a tela de colaboradores vinculados trata os convites pendentes: separados dos colaboradores, com aviso de que não são transferidos (recomendação do executor da TASK-DOC-069), ou de outra forma? O texto "ativos ou com convite pendente" e o "M" do "N de M selecionados" contam os convites? Responsável: UX/UI.]

---

### História de usuário 5 - Destino em que o setor e o cargo do colaborador não existem (Prioridade: P2)

A tela escolhe só a propriedade e cada colaborador mantém o setor e o cargo (PROP 10), mas a transferência exige um destino completo e compatível (propriedade, setor ativo nela e cargo do setor), e recusa o incompatível (`RN-USER-23` e `RN-USER-24`).

**Por que esta prioridade**: é o caso mais provável de recusa do lote, e o usuário precisa saber se o destino serve antes de confirmar, ou o que fazer quando não serve.

**Teste independente**: escolher como destino uma propriedade que não tem um dos setores dos selecionados e conferir o que a tela faz.

**Cenários de aceite**:

1. **Dado** um colaborador cujo setor não está ativo na propriedade de destino, **quando** o lote é confirmado, **então** o setor do colaborador não é alterado de forma silenciosa.
2. **Dado** um destino incompatível com todos os selecionados, **quando** o usuário tenta transferir, **então** nada muda nos vínculos, e a tela explica o motivo.

> [NEEDS CLARIFICATION: quando a propriedade de destino não tem o setor (ou o cargo) de um colaborador selecionado, a tela deve impedir a escolha desse destino antes da confirmação, aceitar o lote e mostrar o colaborador como recusado, ou deixar quem transfere escolher setor e cargo no destino? A recomendação do executor da TASK-DOC-069 é escolher só a propriedade e manter setor e cargo; falta a regra para o destino incompatível. Responsável: UX/UI e Produto.]

---

### Casos de borda

- Colaborador que já foi transferido ou inativado por outra pessoa entre a abertura da lista e a confirmação: aparece como recusado, sem derrubar o lote.
- Seleção maior que uma página da lista: a contagem "N de M" é do total, e a seleção se mantém ao paginar e ao buscar (premissa).
- Propriedade sem nenhum colaborador (só com convites ou vazia): estado vazio (PROP 09.4).
- Busca sem resultados: PROP 09.5 na lista e PROP 10.2 no destino.
- Propriedade de destino inativa ou sem propriedades disponíveis além da atual: a tela não permite transferir.
- Perda de conexão durante o lote: ver história 3.
- Usuário com `admin` no lote: só é transferido por quem também tem `admin` (travas do ADR-030).
- Duplo toque em **Transferir**: a confirmação não gera a mesma transferência duas vezes.
- O próprio solicitante no lote: segue a regra da transferência individual (premissa: sem regra própria).

## Requisitos *(obrigatório)*

### Requisitos funcionais

- **FR-001**: O sistema DEVE oferecer, para a propriedade, uma tela de colaboradores vinculados com a lista de colaboradores, busca por colaborador, seleção múltipla por caixa de seleção, a contagem "N de M selecionados" e paginação, conforme o PROP 09.
- **FR-002**: O sistema DEVE explicar na tela que é preciso transferir todos os colaboradores para outra propriedade antes de poder inativar a propriedade.
- **FR-003**: O sistema DEVE permitir escolher uma única propriedade de destino, com busca por nome, desabilitando a propriedade atual, conforme o PROP 10.
- **FR-004**: O sistema DEVE manter o cargo e o setor atuais de cada colaborador transferido pela tela; o tratamento do destino sem o setor ou o cargo do colaborador depende da pergunta da história 5.
- **FR-005**: O sistema DEVE pedir a confirmação (PROP 09.1) antes de transferir e só transferir depois dela.
- **FR-006**: O sistema DEVE transferir cada colaborador do lote como uma transferência individual independente, com a mesma permissão (`users.users.transfer`), o mesmo alcance por escopo, as mesmas travas do ADR-030 e os mesmos motivos de recusa da operação `transferUser`, sem atomicidade entre os colaboradores do lote.
- **FR-007**: O sistema DEVE tornar efetiva cada transferência na própria operação, sem aceite do destino e sem agendamento (`RN-USER-109`).
- **FR-008**: O sistema NÃO DEVE transferir usuário em situação de convite (convidado, convite expirado ou convite cancelado), nem sozinho nem em lote (`RN-USER-108`).
- **FR-009**: O sistema DEVE, quando o lote tiver recusas ou falhas, informar quem foi transferido e quem não foi, com o motivo de cada recusa, sem desfazer as transferências já feitas; a lista e a nova tentativa só dos recusados dependem da pergunta da história 3.
- **FR-010**: O sistema DEVE mostrar a conclusão (PROP 09.2) com **Voltar para a propriedade** quando todas as transferências do lote derem certo.
- **FR-011**: O sistema DEVE remover da lista da propriedade de origem os colaboradores transferidos e mostrar o novo vínculo único e ativo no destino, preservando o vínculo anterior no histórico (`RN-USER-11` e `RN-USER-22`).
- **FR-012**: O sistema DEVE registrar um evento de auditoria por colaborador transferido (ADR-008) e atualizar as permissões efetivas dele conforme o novo vínculo.
- **FR-013**: O sistema DEVE mostrar, em cada uma das duas telas, os estados de carregamento, vazio, sem resultados, erro de carregamento e sem permissão, como nos frames da tabela "Telas e frames do Figma", e os estados sem frame (indisponível e offline) conforme a UX/UI.
- **FR-014**: O sistema DEVE impedir que a transferência seja enviada sem destino escolhido ou sem colaborador selecionado.
- **FR-015**: As mensagens de erro DEVEM ser em linguagem do usuário e NÃO DEVEM expor detalhe técnico nem código de erro.
- **FR-016**: O sistema DEVE funcionar sem alterar o contrato público de Usuários, usando a operação individual de transferência existente. Se o plano concluir que uma operação em lote é necessária, isso é uma decisão a registrar no plano e no contrato antes da implementação (ver Premissas).

### Entidades principais

- **Colaborador vinculado**: usuário com vínculo oficial ativo (propriedade, setor e cargo) numa propriedade; é o que a tela lista e o que se transfere.
- **Convite pendente**: usuário em situação de convite na propriedade; aparece na tela (conforme a decisão da história 4), mas não é transferido.
- **Lote de transferência**: seleção de colaboradores de uma mesma propriedade de origem e uma propriedade de destino única; seu resultado é por colaborador.
- **Resultado por colaborador**: transferido, ou recusado/não processado com o motivo.

## Critérios de sucesso *(obrigatório)*

### Resultados mensuráveis

- **SC-001**: Quem tem a permissão transfere 10 colaboradores de uma propriedade para outra em menos de 2 minutos, a partir da tela da propriedade, sem repetir a escolha do destino.
- **SC-002**: Em 100% dos colaboradores transferidos, o usuário tem um único vínculo oficial ativo no destino e o anterior no histórico.
- **SC-003**: Nenhum colaborador é transferido em condição que a transferência individual recusaria (permissão, escopo, travas de hierarquia, convite): 0 casos nos testes de aceite.
- **SC-004**: Em um lote com recusas, 100% dos recusados são identificados pelo nome com o motivo, e nenhum colaborador transferido é revertido.
- **SC-005**: Depois de transferir todos os colaboradores (e tratar os convites), o usuário consegue inativar a propriedade sem novo bloqueio por colaboradores.
- **SC-006**: Cada estado dos frames PROP 09.3 a 09.7 e 10.1 a 10.4 aparece na situação correspondente, verificado nos testes de aceite.

## Premissas

- A transferência em lote usa N chamadas da operação `transferUser`, sem atomicidade entre elas, por decisão do executor da TASK-DOC-069 de 2026-11-13 (ADR-032); para desfazer, acrescenta-se uma operação em lote ao contrato. Por isso a TASK-USER-030 só tem trabalho de backend se o plano apontar uma lacuna; o que ela previa (atomicidade, falha parcial e convites) está resolvido pelas decisões registradas e pelas histórias 2 a 4.
- A permissão e o escopo de quem vê a lista de colaboradores vinculados são os de quem transfere (`users.users.transfer`), sem permissão nova; o estado "sem permissão" cobre o contrário. A consulta de usuários por propriedade e a de convites já existem no contrato de Usuários.
- A seleção se mantém ao buscar e ao paginar, e a contagem "N de M" refere-se ao total de colaboradores transferíveis da propriedade (a confirmar na UX/UI, junto com a história 4). Não há limite de colaboradores por lote além do tamanho da propriedade.
- O vínculo oficial é único (DOC-069, q4, e `RN-USER-11`), e a transferência substitui o vínculo anterior.
- Quando o cargo é mantido, não há troca de perfis, como na transferência individual.
- Fora do escopo: o aceite pelo destino, a rejeição, o cancelamento, o reenvio e o agendamento da transferência (recorte `posterior`); a transferência entre setores da mesma propriedade em lote; a troca de cargo no mesmo setor; o bloqueio e a confirmação da inativação no detalhe da propriedade (TASK-ORG-031); a transferência individual no detalhe do usuário (TASK-USER-018, entregue).
- O ponto de entrada a partir do bloqueio da inativação diverge no acervo: a TASK-ORG-031 diz que **Ver colaboradores** leva a esta tela, e a decisão da TASK-DOC-066 (2026-11-03), registrada nas regras da inativação da propriedade, diz que abre a tela de usuários filtrada pela propriedade. Esta spec cobre a tela e a transferência; a UX/UI e o PO confirmam o ponto de entrada.
- Dependência: o acesso à tela pelo detalhe da propriedade (TASK-ORG-031) e as propriedades de destino fornecidas pelo serviço de Estrutura Organizacional.
