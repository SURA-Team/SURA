# Especificação da funcionalidade: Painel da equipe

**Branch da spec**: `feat/SPEC-038-painel-da-equipe`

**Tarefa no Suricato**: SPEC-038 — Painel da equipe

**Criada em**: 2026-12-02

**Entrada**: descrição de quem pediu: "Quarta spec do Gerenciamento de Tarefas: o Painel da equipe, para o gestor organizacional. Ele tem quatro indicadores da equipe: Abertas, Atrasadas, Concluídas nos últimos 30 dias e Concluídas no prazo (%). Abaixo, a lista das pessoas da equipe, com as tarefas abertas e atrasadas de cada uma; tocar numa pessoa abre as tarefas atribuídas a ela. Pelo painel, o gestor atribui tarefa a alguém da equipe. O painel não tem ranking entre pessoas nem histórico de desempenho, que são do módulo Relatórios (2027). Lembretes pessoais nunca aparecem."

**Módulo**: Gerenciamento de Tarefas (sigla `TAR`).

## Referências do acervo

- [Decisões do Suricato](https://suricatotask.lovable.app/decisoes): **DEC-023 q2**, mão única, decidida pelo Tech Lead com a resposta sugerida pela PO e confirmada em 2026-12-04 (ADR-047). O gestor é o gestor organizacional e vê as tarefas atribuídas à equipe, nunca os lembretes.
- [Regras de negócio da Estrutura Organizacional](../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md), em revisão:
  - `RN-ORG-113`: o gestor é derivado da estrutura.
  - `RN-ORG-114`: o gestor é o responsável principal do setor na propriedade.
  - `RN-ORG-115`: sem ele, o gestor é o responsável principal da propriedade.
  - `RN-ORG-116`: responsáveis adicionais não substituem o principal.
  - `RN-ORG-117` e `RN-ORG-118`: a referência ao gestor muda com a troca do principal e com a transferência.
- [SPEC-035 — Criar e atribuir tarefa](../035-criar-e-atribuir-tarefa/spec.md): o modelo da tarefa, a regra de colegas da mesma propriedade e a passagem das tarefas ao gestor na inativação (DEC-024 q2).
- [SPEC-036 — Minhas tarefas](../036-minhas-tarefas/spec.md): o que conta como atrasada, o detalhe da tarefa e a tarefa devolvida.
- [Visão do Produto](../../docs/01-produto/visao-e-estrategia/visao-do-produto.md):
  - Os módulos Relatórios e Melhorias são do horizonte de 2027.
  - O indicador "tempo de ciclo das demandas" é do Gerenciamento de Tarefas.
- [Pesquisa de dores operacionais e comunicação](../../docs/01-produto/discovery-e-pesquisas/pesquisa-de-dores-operacionais-e-comunicacao.md): 41,7% não sabem quem conduz a demanda. A maioria dos participantes é de gestores da operação.

## Dependências entre specs

Dependências declaradas neste `spec.md` com specs que ainda não têm merge na `dev`:

- SPEC-035 — Criar e atribuir tarefa: o modelo da tarefa, o formulário de nova tarefa usado em "Atribuir tarefa" (TAR 38.15) e a regra de colegas da mesma propriedade (confirmar na trilha de specs).
- SPEC-036 — Minhas tarefas: o que conta como atrasada, o agrupamento por prazo, o detalhe da tarefa com as ações de quem criou (TAR 38.11 a 38.14) e a tarefa devolvida (confirmar na trilha de specs).
- SPEC-037 — Prazos: o menu de Tarefas para quem não é gestor (TAR 37.07), sobre o qual a entrada do painel é acrescentada (TAR 38.07) (confirmar na trilha de specs).

## Telas e frames do Figma

Frames da página SPEC 038 — PAINEL DA EQUIPE, seção Mobile, do arquivo WIREFRAME ([página](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2975-4599)). Os frames trazem os textos e os estados de cada tela; esta spec não copia propriedades visuais.

| Tela | Frames | Estados que se aplicam | Depende de |
| --- | --- | --- | --- |
| Painel da equipe | [TAR 38.01 · Preenchido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2989-4590), [TAR 38.02 · Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2989-4767), [TAR 38.03 · Equipe sem tarefas](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2989-4859), [TAR 38.04 · Erro ao carregar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2989-4994), [TAR 38.05 · Sem conexão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2989-5049), [TAR 38.06 · Sem permissão (acesso direto)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2989-5204) | Preenchido, carregamento, vazio ("sem dado" no percentual), erro, offline, sem permissão | SPEC-035, SPEC-036 (confirmar na trilha) |
| Entrada e filtro | [TAR 38.07 · Menu do gestor — Entrada do Painel da equipe](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2989-5255), [TAR 38.08 · Painel — Gestor de mais de uma equipe](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2989-5367), [TAR 38.09 · Filtro — Propriedade e setor](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2989-5535), [TAR 38.10 · Painel — Filtro aplicado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2989-5673) | Inicial (entrada só para gestor), preenchido, filtro aplicado | SPEC-036, SPEC-037 (confirmar na trilha) |
| Tarefas da pessoa | [TAR 38.11 · Preenchido (só leitura)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2989-5761), [TAR 38.12 · Sem tarefas abertas](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2989-5925), [TAR 38.13 · Detalhe pelo painel — Só leitura](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2989-6003), [TAR 38.14 · Detalhe pelo painel — Tarefa que o gestor criou](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2989-6115), [TAR 38.15 · Atribuir tarefa pelo painel — Responsável já escolhido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2989-6203), [TAR 38.16 · Outra propriedade (sem atribuir)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2989-6299) | Preenchido, vazio, sem permissão (só leitura), tarefa que o gestor criou, responsável já escolhido, outra propriedade | SPEC-035, SPEC-036 (confirmar na trilha) |

Componentes do Design System: Avatar (pessoas) e Button. Componentes do módulo, na seção "COMPONENTES — TAREFAS" da página SPEC 035: `Tarefas / Item de tarefa`, `Tarefas / Selo de status`, `Tarefas / Card indicador`, `Tarefas / Pessoa da equipe` e `Tarefas / Aviso flutuante`. Do Chat: `Chat / Navbar Top` e os ícones Phosphor.

A entrada do painel fica no menu, abaixo de Minhas tarefas, só para quem é gestor (TAR 38.07); para quem não é gestor, o menu é o da SPEC-037 (TAR 37.07), sem a entrada do painel.

## Cenários de usuário e testes *(obrigatório)*

### História de usuário 1 - Ver a situação da equipe (Prioridade: P1)

O gestor organizacional abre o Painel da equipe. No topo, ele vê quatro indicadores das tarefas atribuídas às pessoas da equipe:

- Abertas.
- Atrasadas.
- Concluídas nos últimos 30 dias.
- Concluídas no prazo (%).

Abaixo, ele vê a lista das pessoas da equipe, com o número de abertas e de atrasadas de cada uma. Os lembretes pessoais nunca entram.

**Por que esta prioridade**: o gestor passa a saber, sem perguntar no WhatsApp, o que está aberto e o que está atrasado na equipe.

**Teste independente**: com um gestor e três pessoas da equipe, cada uma com tarefas e lembretes em vários status, conferir os quatro indicadores e os números de cada pessoa.

**Cenários de aceite**:

1. **Dado** um gestor organizacional, **quando** ele abre o painel, **então** vê os quatro indicadores, contados só sobre as tarefas atribuídas às pessoas da equipe dele (TAR 38.01).
2. **Dado** os indicadores, **quando** são calculados, **então**:
   - "Abertas" conta as tarefas A fazer e Em andamento;
   - "Atrasadas" conta as abertas com prazo vencido (SPEC-036);
   - "Concluídas nos últimos 30 dias" conta as concluídas nesse período;
   - "Concluídas no prazo (%)" divide as concluídas até o prazo pelas concluídas com prazo, nos últimos 30 dias. As tarefas sem prazo ficam de fora dessa conta (decisão da PO de 2026-12-02).
3. **Dado** nenhuma tarefa com prazo concluída nos últimos 30 dias, **quando** o painel abre, **então** "Concluídas no prazo (%)" mostra que não há dado, e não 0% (TAR 38.03).
4. **Dado** a lista de pessoas, **quando** o painel abre, **então** cada pessoa aparece com nome, foto, cargo e os números de abertas e de atrasadas dela, sem posição de ranking (TAR 38.01).
5. **Dado** lembretes das pessoas da equipe, **quando** o painel é calculado, **então** nenhum lembrete entra nos indicadores nem nos números de cada pessoa.
6. **Dado** um colaborador que não é gestor organizacional de ninguém, **quando** procura o painel, **então** a entrada não aparece; o acesso direto mostra o aviso do TAR 38.06, e o servidor recusa a leitura feita direto na API.
7. **Dado** uma pessoa da equipe sem tarefas, **quando** o painel abre, **então** ela aparece com zero abertas e zero atrasadas (TAR 38.03).

---

### História de usuário 2 - Ver as tarefas de uma pessoa (Prioridade: P1)

O gestor toca numa pessoa da equipe e vê as tarefas atribuídas a ela, agrupadas como em Minhas tarefas: Atrasadas, Hoje, Próximas e Sem prazo, mais as concluídas dos últimos 30 dias recolhidas. Ele pode abrir o detalhe, mas só vê: não edita, não conclui nem troca o responsável das tarefas que não criou (decisão da PO de 2026-12-02).

**Por que esta prioridade**: o número mostra onde há problema; a lista mostra o quê.

**Teste independente**: o gestor abre uma pessoa e confere as tarefas e o detalhe. Ele tenta concluir uma tarefa que não criou, direto na API, e é recusado.

**Cenários de aceite**:

1. **Dado** uma pessoa da equipe, **quando** o gestor toca nela, **então** vê as tarefas atribuídas a ela, agrupadas por prazo, sem os lembretes dela (TAR 38.11; sem tarefas abertas, TAR 38.12).
2. **Dado** uma tarefa da lista, **quando** o gestor a abre, **então** vê o detalhe, com quem criou, o prazo, o status e a origem no Chat (TAR 38.13). O link da origem segue a regra da SPEC-035: só abre para quem participa da conversa.
3. **Dado** uma tarefa que o gestor não criou, **quando** ele abre o detalhe, **então** as ações de editar, concluir, mudar o status, devolver e trocar o responsável não aparecem (TAR 38.13), e o servidor recusa a tentativa feita direto na API.
4. **Dado** uma tarefa que o próprio gestor criou, **quando** ele a abre pelo painel, **então** tem as ações de quem criou, como em Minhas tarefas (TAR 38.14; SPEC-036).
5. **Dado** uma pessoa que deixou a equipe, por transferência ou por troca do responsável principal (`RN-ORG-117` e `RN-ORG-118`), **quando** o gestor abre o painel, **então** ela não aparece mais, e as tarefas dela saem dos indicadores.

---

### História de usuário 3 - Atribuir tarefa a alguém da equipe (Prioridade: P2)

Pelo painel, o gestor cria uma tarefa para uma pessoa da equipe, com o formulário da SPEC-035 e o responsável já escolhido. A escolha segue a regra da SPEC-035: só colegas ativos da mesma propriedade do gestor (decisão da PO de 2026-12-02).

**Por que esta prioridade**: encurta o caminho de quem distribui o trabalho, mas a criação pela SPEC-035 já resolve.

**Teste independente**: o gestor toca em "Atribuir tarefa" numa pessoa da equipe, cria a tarefa e confere os números dela no painel.

**Cenários de aceite**:

1. **Dado** uma pessoa da equipe na mesma propriedade do gestor, **quando** ele escolhe "Atribuir tarefa" nela, **então** abre o formulário da SPEC-035 com ela como responsável (TAR 38.15).
2. **Dado** a tarefa criada, **quando** o gestor volta ao painel, **então** os números da pessoa e os indicadores já a incluem.
3. **Dado** uma pessoa da equipe em outra propriedade, quando o gestor responde por mais de uma, **quando** ele vê a pessoa, **então** a opção "Atribuir tarefa" não aparece, com o aviso do TAR 38.16, e o servidor recusa a tentativa feita direto na API.

---

### História de usuário 4 - Filtrar por propriedade e setor (Prioridade: P3)

O gestor que responde por mais de uma equipe, em outro setor ou em outra propriedade, vê todas num painel só, com um filtro por propriedade e setor. Os indicadores e a lista seguem o filtro (decisão da PO de 2026-12-02).

**Por que esta prioridade**: atende só quem tem mais de uma equipe. Os outros não veem o filtro.

**Teste independente**: um gestor de dois setores filtra por um deles e confere que os indicadores e a lista mudam.

**Cenários de aceite**:

1. **Dado** um gestor de mais de uma equipe, **quando** abre o painel, **então** vê todas as pessoas e o filtro por propriedade e setor (TAR 38.08 e 38.09).
2. **Dado** o filtro aplicado, **quando** o gestor escolhe um setor, **então** os indicadores e a lista mostram só as pessoas daquele setor (TAR 38.10).
3. **Dado** um gestor de uma equipe só, **quando** abre o painel, **então** o filtro não aparece (TAR 38.01).

---

### Casos de borda

- **O próprio gestor**: não entra na própria equipe, mesmo que seja do setor.
- **Responsável principal do setor**: entra na equipe do responsável principal da propriedade, só ele, e não os demais colaboradores do setor (DEC-093).
- **Tarefa devolvida, sem responsável**: não entra nos indicadores nem na lista (SPEC-036).
- **Tarefa que passou ao gestor na inativação** (SPEC-035, DEC-024 q2): é dele, aparece em Minhas tarefas e não entra no painel, porque ele não é da própria equipe.
- **Tarefa atribuída a alguém da equipe por pessoa de fora**: entra no painel, porque o que conta é o responsável.
- **Tarefa que uma pessoa da equipe atribuiu a alguém de fora**: não entra, porque o responsável não é da equipe.
- **Responsável principal trocado** (`RN-ORG-117`): o novo principal passa a ver o painel da equipe, e o anterior deixa de ver.
- **Sem conexão**: os dados já carregados continuam visíveis, com a hora da última atualização; atribuir fica indisponível (TAR 38.05).
- **Fora desta spec e do MVP**:
  - ranking entre pessoas;
  - histórico de desempenho;
  - comparação entre períodos;
  - exportação.

  Esses itens são do módulo Relatórios, em 2027.

## Requisitos *(obrigatório)*

### Requisitos funcionais

- **FR-001**: O painel DEVE estar disponível só para quem é gestor organizacional de ao menos uma pessoa (`RN-ORG-113` a `RN-ORG-115`; DEC-023 q2). O servidor DEVE recusar os outros.
- **FR-002**: A equipe DEVE ser formada pelas pessoas ativas cujo gestor organizacional é quem abre o painel, sem o próprio gestor. O gestor do responsável principal do setor é o responsável principal da propriedade (DEC-093).
- **FR-003**: Os indicadores DEVEM considerar só as tarefas cujo responsável é da equipe, e NUNCA os lembretes. As definições são as do cenário 2 da história 1.
- **FR-004**: "Concluídas no prazo (%)" DEVE excluir as tarefas sem prazo e mostrar "sem dado" quando não houver tarefa com prazo concluída no período (decisão da PO de 2026-12-02).
- **FR-005**: A lista DEVE mostrar cada pessoa da equipe com abertas e atrasadas, sem ordenação por desempenho nem ranking.
- **FR-006**: O gestor DEVE poder ver as tarefas atribuídas a cada pessoa da equipe e o detalhe delas, só para leitura, salvo nas tarefas que ele criou (decisão da PO de 2026-12-02).
- **FR-007**: O gestor DEVE poder atribuir tarefa pelo painel só às pessoas da equipe que são colegas ativos da mesma propriedade dele, pela regra da SPEC-035 (decisão da PO de 2026-12-02).
- **FR-008**: O gestor de mais de uma equipe DEVE ver um painel só, com filtro por propriedade e setor que muda os indicadores e a lista (decisão da PO de 2026-12-02).
- **FR-009**: A equipe DEVE acompanhar as mudanças na estrutura: troca do responsável principal, transferência e inativação.

### Entidades principais

- **Equipe do gestor**: as pessoas cujo gestor organizacional é ele, derivadas da Estrutura Organizacional e não guardadas como relação própria (`RN-ORG-113`).
- **Indicadores da equipe**: Abertas, Atrasadas, Concluídas nos últimos 30 dias e Concluídas no prazo (%), calculados a partir das tarefas.

## Critérios de sucesso *(obrigatório)*

### Resultados mensuráveis

- **SC-001**: O painel abre em até 3 segundos para um gestor com até 50 pessoas na equipe e 2.000 tarefas abertas.
- **SC-002**: Nenhum lembrete e nenhuma tarefa de fora da equipe entram no painel, verificado nos testes de contrato e de integração.
- **SC-003**: Os indicadores batem com a contagem manual das tarefas em 100% dos casos de teste.
- **SC-004**: O gestor encontra as tarefas atrasadas de uma pessoa em até 2 toques a partir do painel.

## Premissas

- Quem é gestor e o que ele vê seguem a DEC-023 q2, decidida pelo Tech Lead com a resposta sugerida pela PO, confirmada em 2026-12-04 e registrada no ADR-047. Como as regras de gestor (`RN-ORG-113` a `RN-ORG-115`) estão em revisão, o painel também depende delas.
- As decisões da PO desta spec não ampliam permissões: o gestor só vê, e a atribuição segue a regra da SPEC-035. Por isso não precisam de decisão nova do Eduardo além da DEC-023.
- A equipe é derivada da Estrutura Organizacional, que é dona dessa informação. Como obtê-la fica no `plan.md`.
- Duas regras foram adotadas como premissas e confirmadas pela PO em 2026-12-02:
  - o próprio gestor fica fora da equipe;
  - os números são atualizados ao abrir o painel e não mudam em tempo real enquanto ele está aberto.
- Os links para a SPEC-035 e a SPEC-036 só resolvem depois do merge de cada uma.
