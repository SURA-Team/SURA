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

## Dependências entre specs

- **SPEC-009 — Setor dentro da propriedade** (base desta branch): a lista de colaboradores com `jobTitle` e `search`.
- **SPEC-010 — Bloqueios de inativação**: a contagem de convites pendentes e o cancelamento deles ao inativar a propriedade.
- **SPEC-015 — Usuários**: os campos mascarados do ADR-055 na resposta da transferência.

## Telas e frames do Figma

Frames da página SPEC 018 — TRANSFERÊNCIA DE COLABORADORES, seção Mobile, do arquivo WIREFRAME ([página](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3144-4590)). Os frames trazem os textos e os estados de cada tela; esta spec não copia propriedades visuais.

| Tela | Frames | Estados que se aplicam | Depende de |
| --- | --- | --- | --- |
| Colaboradores vinculados | [PROP 18.01 · Com seleção](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3144-4593), [PROP 18.02 · Nenhum selecionado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3144-4756), [PROP 18.03 · Busca (seleção mantida)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3144-4899) | Preenchido, com seleção, sem seleção | — |
| Colaboradores — estados | [PROP 18.04 · Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3144-4989), [PROP 18.05 · Vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3144-5081), [PROP 18.06 · Sem resultados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3144-5142), [PROP 18.07 · Erro de carregamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3144-5218), [PROP 18.08 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3144-5286), [PROP 18.09 · Serviço indisponível](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3144-5354), [PROP 18.10 · Sem conexão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3144-5428) | Carregamento, vazio, vazio da busca, erro, sem permissão, indisponível, offline | — |
| Propriedade de destino | [PROP 18.11 · Escolhido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3144-5573), [PROP 18.12 · Nenhum escolhido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3144-5693), [PROP 18.13 · Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3144-5810), [PROP 18.14 · Sem resultados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3144-5896), [PROP 18.15 · Erro de carregamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3144-5970), [PROP 18.16 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3144-6038), [PROP 18.17 · Nenhuma outra propriedade disponível](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3144-6106) | Preenchido, sem seleção, carregamento, vazio da busca, erro, sem permissão, vazio | — |
| Confirmação e resultado | [PROP 18.18 · Confirmação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3144-6181), [PROP 18.19 · Em andamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3144-6186), [PROP 18.20 · Concluído](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3144-6238), [PROP 18.21 · Resultado parcial](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3144-6314), [PROP 18.22 · Interrompido pela conexão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3144-6392), [PROP 18.23 · Nenhum transferido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3144-6470), [PROP 18.24 · Colaboradores depois do resultado parcial](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3144-6532) | Confirmação, carregamento, sucesso, resultado parcial, offline, erro | — |

Os componentes do Design System são os já usados nas telas de propriedades (TASK-ORG-012); a UX/UI confirma o nome de cada um.

> **Estados indisponível e offline da escolha do destino:** [PROP 18.25 · Serviço indisponível](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3343-8045) e [PROP 18.26 · Sem conexão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3343-8094), com os textos dos PROP 18.09 e 18.10 (DEC-075 q5).

> **"Selecionar todos":** fica fora do MVP, e a UX/UI o tira dos frames (DEC-075 q4).

> **Propostas dos frames:** os PROP 18.01, 18.21, 18.22 e 18.23 valem como desenhados: convites em bloco separado, fora da seleção e da contagem (DEC-075 q2); resultado parcial com o motivo e "Tentar novamente" só nos recusados (q1); destino sem o setor ou o cargo mostrado como recusa no resultado (q3).

## Cenários de usuário e testes *(obrigatório)*

### História de usuário 1 - Transferir vários colaboradores de uma propriedade para outra (Prioridade: P1)

Quem tem a permissão de transferir abre a tela de colaboradores vinculados de uma propriedade, marca os colaboradores, escolhe uma única propriedade de destino, confirma e vê a conclusão. Cada colaborador mantém o cargo e o setor atuais, e a transferência é imediata, sem aceite do destino (`RN-USER-109`).

**Por que esta prioridade**: é o que falta para o usuário conseguir esvaziar uma propriedade e inativá-la (`RN-ORG-56` e `RN-ORG-57`) sem transferir um a um no detalhe de cada usuário, que é o que existe hoje.

**Teste independente**: com uma propriedade com 3 colaboradores ativos e uma propriedade de destino compatível, selecionar 2, escolher o destino e confirmar; os 2 passam a ter vínculo oficial único no destino, e o terceiro continua na origem.

**Cenários de aceite**:

1. **Dado** uma propriedade com colaboradores ativos e quem tem a permissão `users.users.transfer`, **quando** abre "Colaboradores vinculados", **então** vê a lista com nome e cargo, a busca, a seleção por caixa, "N de M selecionados" e a paginação, como no PROP 18.01.
2. **Dado** nenhum colaborador selecionado, **quando** olha a barra de ação, **então** não consegue avançar (**Transferir (N)** só vale com N maior que zero, PROP 18.02).
3. **Dado** colaboradores selecionados, **quando** toca em **Transferir (N)**, **então** abre a escolha do destino, com uma única propriedade selecionável, busca por nome e a propriedade atual desabilitada, como no PROP 18.11 e 18.12.
4. **Dado** um destino escolhido, **quando** toca em **Transferir (N)**, **então** vê a confirmação do PROP 18.18, e nada é transferido antes de confirmar; durante o envio, a tela mostra o andamento (PROP 18.19).
5. **Dado** a confirmação aceita, **quando** todas as transferências dão certo, **então** vê o PROP 18.20, e **Voltar para a propriedade** leva ao detalhe da propriedade.
6. **Dado** a transferência concluída, **quando** volta à lista, **então** os transferidos não aparecem mais na propriedade de origem e cada um tem um único vínculo oficial ativo no destino, com o vínculo anterior encerrado no histórico (`RN-USER-11` e `RN-USER-22`) e o gestor derivado do destino.
7. **Dado** um colaborador transferido, **quando** se consulta a auditoria, **então** há um evento por colaborador (ADR-008), e as permissões dele refletem o novo vínculo.

---

### História de usuário 2 - Respeitar as mesmas regras da transferência individual em cada colaborador (Prioridade: P1)

Cada colaborador do lote é transferido como se fosse sozinho: a permissão, o alcance por escopo e as travas de hierarquia do ADR-030 valem para cada um, e o que é recusado numa transferência individual é recusado no lote.

**Por que esta prioridade**: sem isso o lote abriria um caminho para contornar as travas de autorização, que são inegociáveis (constituição, princípio IV).

**Teste independente**: com um lote de 3, em que o solicitante não alcança um dos colaboradores, os outros 2 são transferidos e o terceiro é recusado, com o motivo.

**Cenários de aceite**:

1. **Dado** um lote com um colaborador de cargo igual ou superior ao do solicitante, **quando** confirma, **então** esse colaborador não é transferido (recusa por falta de alcance), e os demais seguem.
2. **Dado** um lote com um colaborador que outra pessoa já transferiu para o mesmo destino depois de a lista ser aberta, **quando** confirma, **então** ele não é transferido de novo, não gera histórico e aparece com o motivo (DEC-109 q1). A tela não deixa escolher a propriedade atual como destino.
3. **Dado** um lote com colaboradores bloqueados, em cadastro pendente ou ativos, **quando** confirma, **então** todos são transferidos (a operação já os aceita).
4. **Dado** que o solicitante não tem `users.users.transfer`, **quando** abre a tela, **então** vê o estado sem permissão (PROP 18.08, ou PROP 18.16 na escolha do destino) e não consegue transferir.

---

### História de usuário 3 - Resultado parcial do lote (Prioridade: P2)

Como cada transferência do lote é independente e sem atomicidade entre elas, parte do lote pode ser feita e parte pode falhar. O usuário precisa saber quem foi transferido e quem não foi, e o motivo.

**Por que esta prioridade**: sem isso o usuário não saberia o que falta antes de inativar a propriedade.

**Teste independente**: com um lote em que um dos colaboradores é recusado, a tela mostra quem foi transferido, quem não foi e o motivo de cada um.

**Cenários de aceite**:

1. **Dado** um lote em que alguns são recusados, **quando** o processamento termina, **então** os aceitos ficam transferidos (sem desfazer), e a tela identifica cada recusado pelo nome com o motivo, em linguagem do usuário (sem código técnico), como no PROP 18.21.
2. **Dado** uma falha de rede ou de serviço no meio do lote, **quando** termina, **então** a tela não afirma sucesso total e diferencia os transferidos dos não processados (PROP 18.22).
3. **Dado** o resultado parcial, **quando** o usuário volta à lista, **então** os que continuam na propriedade de origem aparecem na lista, e os transferidos não (PROP 18.24).

> **Decidido (DEC-075 q1 e DEC-109):** ao terminar o lote, a tela mostra os transferidos, os recusados com o motivo e "Tentar novamente" só nos recusados (PROP 18.21). Os textos dos motivos são os da DEC-109 q1. O aviso de limite de responsáveis aparece abaixo do nome da pessoa, entre os transferidos, com o texto do PROP 13.29 (q2). A falha do serviço usa a tela do PROP 18.22 com o texto do PROP 18.09 (q3). Quem ainda não tem nome aparece como "Cadastro pendente", com o cargo e o setor (q4).

---

### História de usuário 4 - Convites pendentes na tela de colaboradores vinculados (Prioridade: P2)

O convite pendente não é transferido: é cancelado e um novo convite é enviado (`RN-USER-108` e `RN-ORG-58`), e `transferUser` o recusa com `USER_INVALID_STATE`.

**Por que esta prioridade**: a tela e a regra se contradiriam se o convite aparecesse como selecionável, e o contador "N de M" precisa ser coerente com o que se pode transferir.

**Teste independente**: com uma propriedade com 2 colaboradores e 1 convite pendente, o convite nunca entra no lote.

**Cenários de aceite**:

1. **Dado** uma propriedade com convite pendente (convidado ou convite expirado), **quando** o usuário abre a tela, **então** o convite nunca é transferido, nem sozinho nem junto com outros colaboradores.
2. **Dado** a tela de colaboradores vinculados, **quando** há convites pendentes, **então** o usuário é avisado de que eles não são transferidos (PROP 18.01).

> **Decidido (DEC-075 q2):** os convites pendentes ficam num bloco separado, fora da seleção e do "M" de "N de M selecionados", com o texto "Serão cancelados ao inativar a propriedade." (PROP 18.01).

---

### História de usuário 5 - Destino em que o setor e o cargo do colaborador não existem (Prioridade: P2)

A tela escolhe só a propriedade e cada colaborador mantém o setor e o cargo (PROP 18.11), mas a transferência exige um destino completo e compatível (propriedade, setor ativo nela e cargo do setor), e recusa o incompatível (`RN-USER-23` e `RN-USER-24`).

**Por que esta prioridade**: é o caso mais provável de recusa do lote, e o usuário precisa saber se o destino serve antes de confirmar, ou o que fazer quando não serve.

**Teste independente**: escolher como destino uma propriedade que não tem um dos setores dos selecionados e conferir o que a tela faz.

**Cenários de aceite**:

1. **Dado** um colaborador cujo setor não está ativo na propriedade de destino, **quando** o lote é confirmado, **então** o setor do colaborador não é alterado de forma silenciosa.
2. **Dado** um destino incompatível com todos os selecionados, **quando** o usuário tenta transferir, **então** nada muda nos vínculos, e a tela explica o motivo (PROP 18.23).

> **Decidido (DEC-075 q3):** a tela escolhe só a propriedade. Quando o destino não tem o setor ou o cargo de um colaborador, o lote segue, e ele aparece como recusado no resultado (PROP 18.21 e 18.23).

---

### Casos de borda

- Colaborador que já foi transferido ou inativado por outra pessoa entre a abertura da lista e a confirmação: aparece como recusado, sem derrubar o lote.
- Seleção maior que uma página da lista: a contagem "N de M" é do total, e a seleção se mantém ao paginar e ao buscar (premissa; PROP 18.03).
- Propriedade sem nenhum colaborador (só com convites ou vazia): estado vazio (PROP 18.05).
- Busca sem resultados: PROP 18.06 na lista e PROP 18.14 no destino.
- Propriedade de destino inativa ou sem propriedades disponíveis além da atual: a tela não permite transferir (PROP 18.17).
- Perda de conexão durante o lote: ver história 3.
- Usuário com `admin` no lote: só é transferido por quem também tem `admin` (travas do ADR-030).
- Duplo toque em **Transferir**: a confirmação não gera a mesma transferência duas vezes.
- O próprio solicitante no lote: segue a regra da transferência individual (premissa: sem regra própria).

## Requisitos *(obrigatório)*

### Requisitos funcionais

- **FR-001**: O sistema DEVE oferecer, para a propriedade, uma tela de colaboradores vinculados com a lista de colaboradores, busca por colaborador, seleção múltipla por caixa de seleção, a contagem "N de M selecionados" e paginação, conforme o PROP 18.01.
- **FR-002**: O sistema DEVE explicar na tela que é preciso transferir todos os colaboradores para outra propriedade antes de poder inativar a propriedade.
- **FR-003**: O sistema DEVE permitir escolher uma única propriedade de destino, com busca por nome, desabilitando a propriedade atual, conforme o PROP 18.11.
- **FR-004**: O sistema DEVE manter o cargo e o setor atuais de cada colaborador transferido pela tela; quando o destino não tem o setor ou o cargo do colaborador, o lote segue, e ele aparece como recusado (DEC-075 q3).
- **FR-005**: O sistema DEVE pedir a confirmação (PROP 18.18) antes de transferir e só transferir depois dela.
- **FR-006**: O sistema DEVE transferir cada colaborador do lote como uma transferência individual independente, com a mesma permissão (`users.users.transfer`), o mesmo alcance por escopo, as mesmas travas do ADR-030 e os mesmos motivos de recusa da operação `transferUser`, inclusive os do responsável único e do principal, e o aviso de limite de responsáveis (SPEC-013), sem atomicidade entre os colaboradores do lote.
- **FR-007**: O sistema DEVE tornar efetiva cada transferência na própria operação, sem aceite do destino e sem agendamento (`RN-USER-109`).
- **FR-008**: O sistema NÃO DEVE transferir usuário em situação de convite (convidado, convite expirado ou convite cancelado), nem sozinho nem em lote (`RN-USER-108`).
- **FR-009**: O sistema DEVE, quando o lote tiver recusas ou falhas, informar quem foi transferido e quem não foi, com o motivo de cada recusa, sem desfazer as transferências já feitas (textos da DEC-109 q1), e oferecer **Tentar novamente** só para os recusados (PROP 18.21 a 18.23; DEC-075 q1).
- **FR-010**: O sistema DEVE mostrar a conclusão (PROP 18.20) com **Voltar para a propriedade** quando todas as transferências do lote derem certo.
- **FR-011**: O sistema DEVE remover da lista da propriedade de origem os colaboradores transferidos e mostrar o novo vínculo único e ativo no destino, preservando o vínculo anterior no histórico (`RN-USER-11` e `RN-USER-22`).
- **FR-012**: O sistema DEVE registrar um evento de auditoria por colaborador transferido (ADR-008) e atualizar as permissões efetivas dele conforme o novo vínculo.
- **FR-013**: O sistema DEVE mostrar, em cada uma das duas telas, os estados de carregamento, vazio, sem resultados, erro de carregamento e sem permissão, como nos frames da tabela "Telas e frames do Figma", e os estados indisponível e offline (PROP 18.09 e 18.10, com os mesmos textos na lista e na escolha do destino; DEC-075 q5).
- **FR-014**: O sistema DEVE impedir que a transferência seja enviada sem destino escolhido ou sem colaborador selecionado.
- **FR-015**: As mensagens de erro DEVEM ser em linguagem do usuário e NÃO DEVEM expor detalhe técnico nem código de erro.
- **FR-016**: O sistema DEVE usar a operação individual de transferência existente, sem operação em lote. O contrato muda só em dois pontos: o vínculo esperado, opcional no pedido, para recusar quem mudou depois de a lista ser aberta, e os dados pessoais mascarados na resposta para quem não tem `users.personalData.read` (ADR-055).

### Entidades principais

- **Colaborador vinculado**: usuário com vínculo oficial ativo (propriedade, setor e cargo) numa propriedade; é o que a tela lista e o que se transfere.
- **Convite pendente**: usuário em situação de convite na propriedade; aparece na tela num bloco separado (DEC-075 q2), mas não é transferido.
- **Lote de transferência**: seleção de colaboradores de uma mesma propriedade de origem e uma propriedade de destino única; seu resultado é por colaborador.
- **Resultado por colaborador**: transferido, ou recusado/não processado com o motivo.

## Critérios de sucesso *(obrigatório)*

### Resultados mensuráveis

- **SC-001**: Quem tem a permissão transfere 10 colaboradores de uma propriedade para outra em menos de 2 minutos, a partir da tela da propriedade, sem repetir a escolha do destino.
- **SC-002**: Em 100% dos colaboradores transferidos, o usuário tem um único vínculo oficial ativo no destino e o anterior no histórico.
- **SC-003**: Nenhum colaborador é transferido em condição que a transferência individual recusaria (permissão, escopo, travas de hierarquia, convite): 0 casos nos testes de aceite.
- **SC-004**: Em um lote com recusas, 100% dos recusados são identificados pelo nome com o motivo, e nenhum colaborador transferido é revertido.
- **SC-005**: Depois de transferir todos os colaboradores, o usuário consegue inativar a propriedade sem novo bloqueio por colaboradores.
- **SC-006**: Cada estado dos frames PROP 18.04 a 18.10 e 18.13 a 18.17 aparece na situação correspondente, verificado nos testes de aceite.

## Premissas

- A transferência em lote usa N chamadas da operação `transferUser`, sem atomicidade entre elas, por decisão do executor da TASK-DOC-069 de 2026-11-13 (ADR-032); para desfazer, acrescenta-se uma operação em lote ao contrato. Por isso a TASK-USER-030 só tem trabalho de backend se o plano apontar uma lacuna; o que ela previa (atomicidade, falha parcial e convites) está resolvido pelas decisões registradas e pelas histórias 2 a 4.
- A permissão e o escopo de quem vê a lista de colaboradores vinculados são os de quem transfere (`users.users.transfer`), sem permissão nova. A lista e os destinos exigem também as permissões de leitura que já existem, `users.links.read` e `structures.properties.read`; o estado "sem permissão" cobre a falta de qualquer uma.
- A seleção se mantém ao buscar e ao paginar, e a contagem "N de M" refere-se ao total de colaboradores transferíveis da propriedade e não conta os convites (DEC-075 q2). Não há limite de colaboradores por lote além do tamanho da propriedade.
- O vínculo oficial é único (DOC-069, q4, e `RN-USER-11`), e a transferência substitui o vínculo anterior.
- Quando o cargo é mantido, não há troca de perfis, como na transferência individual.
- Fora do escopo: o aceite pelo destino, a rejeição, o cancelamento, o reenvio e o agendamento da transferência (recorte `posterior`); a transferência entre setores da mesma propriedade em lote; a troca de cargo no mesmo setor; o bloqueio e a confirmação da inativação no detalhe da propriedade (TASK-ORG-031); a transferência individual no detalhe do usuário (TASK-USER-018, entregue).
- O ponto de entrada é o bloqueio da inativação: **Ver colaboradores** abre esta tela, só para a propriedade (DEC-075 q6, que substitui a DOC-066 a13 e b5). Não há outra entrada no detalhe da propriedade no MVP (DEC-109 q5).
- Dependência: o acesso à tela pelo detalhe da propriedade (TASK-ORG-031) e as propriedades de destino fornecidas pelo serviço de Estrutura Organizacional.
