# Especificação da funcionalidade: Painel da equipe

**Branch da spec**: `feat/SPEC-038-painel-da-equipe`

**Tarefa no Suricato**: SPEC-038 — Painel da equipe

**Criada em**: 2026-12-02

**Entrada**: descrição de quem pediu: "Quarta spec do Gerenciamento de Tarefas: o Painel da equipe, para o gestor organizacional. Ele tem quatro indicadores da equipe: Abertas, Atrasadas, Concluídas nos últimos 30 dias e Concluídas no prazo (%). Abaixo, a lista das pessoas da equipe, com as tarefas abertas e atrasadas de cada uma; tocar numa pessoa abre as tarefas atribuídas a ela. Pelo painel, o gestor atribui tarefa a alguém da equipe. O painel não tem ranking entre pessoas nem histórico de desempenho, que são do módulo Relatórios (2027). Lembretes pessoais nunca aparecem."

**Módulo**: Gerenciamento de Tarefas (sigla `TAR`).

## Referências do acervo

- [Decisões do Suricato](https://suricatotask.lovable.app/decisoes): **DEC-023 q2**, mão única e pendente do Tech Lead. Pela sugestão da PO, o gestor é o gestor organizacional e vê as tarefas atribuídas à equipe, nunca os lembretes. Esta spec usa a sugestão, que pode mudar com a resposta.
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

1. **Dado** um gestor organizacional, **quando** ele abre o painel, **então** vê os quatro indicadores, contados só sobre as tarefas atribuídas às pessoas da equipe dele.
2. **Dado** os indicadores, **quando** são calculados, **então**:
   - "Abertas" conta as tarefas A fazer e Em andamento;
   - "Atrasadas" conta as abertas com prazo vencido (SPEC-036);
   - "Concluídas nos últimos 30 dias" conta as concluídas nesse período;
   - "Concluídas no prazo (%)" divide as concluídas até o prazo pelas concluídas com prazo, nos últimos 30 dias. As tarefas sem prazo ficam de fora dessa conta (decisão da PO de 2026-12-02).
3. **Dado** nenhuma tarefa com prazo concluída nos últimos 30 dias, **quando** o painel abre, **então** "Concluídas no prazo (%)" mostra que não há dado, e não 0%.
4. **Dado** a lista de pessoas, **quando** o painel abre, **então** cada pessoa aparece com nome, foto, cargo e os números de abertas e de atrasadas dela, sem posição de ranking.
5. **Dado** lembretes das pessoas da equipe, **quando** o painel é calculado, **então** nenhum lembrete entra nos indicadores nem nos números de cada pessoa.
6. **Dado** um colaborador que não é gestor organizacional de ninguém, **quando** procura o painel, **então** a entrada não aparece, e o servidor recusa a leitura feita direto na API.
7. **Dado** uma pessoa da equipe sem tarefas, **quando** o painel abre, **então** ela aparece com zero abertas e zero atrasadas.

---

### História de usuário 2 - Ver as tarefas de uma pessoa (Prioridade: P1)

O gestor toca numa pessoa da equipe e vê as tarefas atribuídas a ela, agrupadas como em Minhas tarefas: Atrasadas, Hoje, Próximas e Sem prazo, mais as concluídas dos últimos 30 dias recolhidas. Ele pode abrir o detalhe, mas só vê: não edita, não conclui nem troca o responsável das tarefas que não criou (decisão da PO de 2026-12-02).

**Por que esta prioridade**: o número mostra onde há problema; a lista mostra o quê.

**Teste independente**: o gestor abre uma pessoa e confere as tarefas e o detalhe. Ele tenta concluir uma tarefa que não criou, direto na API, e é recusado.

**Cenários de aceite**:

1. **Dado** uma pessoa da equipe, **quando** o gestor toca nela, **então** vê as tarefas atribuídas a ela, agrupadas por prazo, sem os lembretes dela.
2. **Dado** uma tarefa da lista, **quando** o gestor a abre, **então** vê o detalhe, com quem criou, o prazo, o status e a origem no Chat. O link da origem segue a regra da SPEC-035: só abre para quem participa da conversa.
3. **Dado** uma tarefa que o gestor não criou, **quando** ele abre o detalhe, **então** as ações de editar, concluir, mudar o status, devolver e trocar o responsável não aparecem, e o servidor recusa a tentativa feita direto na API.
4. **Dado** uma tarefa que o próprio gestor criou, **quando** ele a abre pelo painel, **então** tem as ações de quem criou, como em Minhas tarefas (SPEC-036).
5. **Dado** uma pessoa que deixou a equipe, por transferência ou por troca do responsável principal (`RN-ORG-117` e `RN-ORG-118`), **quando** o gestor abre o painel, **então** ela não aparece mais, e as tarefas dela saem dos indicadores.

---

### História de usuário 3 - Atribuir tarefa a alguém da equipe (Prioridade: P2)

Pelo painel, o gestor cria uma tarefa para uma pessoa da equipe, com o formulário da SPEC-035 e o responsável já escolhido. A escolha segue a regra da SPEC-035: só colegas ativos da mesma propriedade do gestor (decisão da PO de 2026-12-02).

**Por que esta prioridade**: encurta o caminho de quem distribui o trabalho, mas a criação pela SPEC-035 já resolve.

**Teste independente**: o gestor toca em "Atribuir tarefa" numa pessoa da equipe, cria a tarefa e confere os números dela no painel.

**Cenários de aceite**:

1. **Dado** uma pessoa da equipe na mesma propriedade do gestor, **quando** ele escolhe "Atribuir tarefa" nela, **então** abre o formulário da SPEC-035 com ela como responsável.
2. **Dado** a tarefa criada, **quando** o gestor volta ao painel, **então** os números da pessoa e os indicadores já a incluem.
3. **Dado** uma pessoa da equipe em outra propriedade, quando o gestor responde por mais de uma, **quando** ele vê a pessoa, **então** a opção "Atribuir tarefa" não aparece, e o servidor recusa a tentativa feita direto na API.

---

### História de usuário 4 - Filtrar por propriedade e setor (Prioridade: P3)

O gestor que responde por mais de uma equipe, em outro setor ou em outra propriedade, vê todas num painel só, com um filtro por propriedade e setor. Os indicadores e a lista seguem o filtro (decisão da PO de 2026-12-02).

**Por que esta prioridade**: atende só quem tem mais de uma equipe. Os outros não veem o filtro.

**Teste independente**: um gestor de dois setores filtra por um deles e confere que os indicadores e a lista mudam.

**Cenários de aceite**:

1. **Dado** um gestor de mais de uma equipe, **quando** abre o painel, **então** vê todas as pessoas e o filtro por propriedade e setor.
2. **Dado** o filtro aplicado, **quando** o gestor escolhe um setor, **então** os indicadores e a lista mostram só as pessoas daquele setor.
3. **Dado** um gestor de uma equipe só, **quando** abre o painel, **então** o filtro não aparece.

---

### Casos de borda

- **O próprio gestor**: não entra na própria equipe, mesmo que seja do setor.
- **Tarefa devolvida, sem responsável**: não entra nos indicadores nem na lista (SPEC-036).
- **Tarefa que passou ao gestor na inativação** (SPEC-035, DEC-024 q2): é dele, aparece em Minhas tarefas e não entra no painel, porque ele não é da própria equipe.
- **Tarefa atribuída a alguém da equipe por pessoa de fora**: entra no painel, porque o que conta é o responsável.
- **Tarefa que uma pessoa da equipe atribuiu a alguém de fora**: não entra, porque o responsável não é da equipe.
- **Responsável principal trocado** (`RN-ORG-117`): o novo principal passa a ver o painel da equipe, e o anterior deixa de ver.
- **Sem conexão**: os dados já carregados continuam visíveis, com a hora da última atualização; atribuir fica indisponível.
- **Fora desta spec e do MVP**:
  - ranking entre pessoas;
  - histórico de desempenho;
  - comparação entre períodos;
  - exportação.

  Esses itens são do módulo Relatórios, em 2027.

### Estados das telas

Frames no Figma: arquivo [WIREFRAME](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME), página **SPEC 038 — PAINEL DA EQUIPE**, seção Mobile (2026-12-04). Nomes dos frames: `TAR NN.MM · Tela — Estado`. Componentes do Design System: Avatar (pessoas) e Button. Componentes do módulo, na seção "COMPONENTES — TAREFAS" da página SPEC 035: `Tarefas / Item de tarefa`, `Tarefas / Selo de status`, `Tarefas / Card indicador`, `Tarefas / Pessoa da equipe` e `Tarefas / Aviso flutuante`. Do Chat: `Chat / Navbar Top` e os ícones Phosphor.

| Tela | Estado | Comportamento | Frame |
| --- | --- | --- | --- |
| Painel da equipe | Carregamento | Indicação enquanto carrega | [38.02](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2989-4767) |
| Painel da equipe | Preenchido | Quatro indicadores e a lista de pessoas com abertas e atrasadas | [38.01](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2989-4590) |
| Painel da equipe | Vazio | Equipe sem tarefas: indicadores zerados e "sem dado" no percentual | [38.03](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2989-4859) |
| Painel da equipe | Sem permissão | Entrada oculta para quem não é gestor; acesso direto recusado | [38.06](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2989-5204), [38.07](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2989-5255), [37.07](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2987-4937) |
| Painel da equipe | Erro | Falha ao carregar, com tentar de novo | [38.04](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2989-4994) |
| Painel da equipe | Offline | Dados já carregados, com a hora da última atualização | [38.05](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2989-5049) |
| Filtro | Preenchido | Propriedade e setor, só para quem tem mais de uma equipe | [38.08](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2989-5367), [38.09](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2989-5535), [38.10](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2989-5673) |
| Tarefas da pessoa | Preenchido e vazio | Agrupadas por prazo, concluídas recolhidas; mensagem quando não há | [38.11](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2989-5761), [38.12](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2989-5925) |
| Detalhe pelo painel | Sem permissão | Só leitura nas tarefas que o gestor não criou | [38.13](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2989-6003) |
| Detalhe pelo painel | Tarefa que o gestor criou | Ações de quem criou, como em Minhas tarefas (cenário 4 da história 2) | [38.14](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2989-6115) |
| Atribuir tarefa | Responsável já escolhido | Formulário da SPEC-035 aberto pela pessoa da equipe | [38.15](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2989-6203) |
| Tarefas da pessoa | Outra propriedade | Sem "Atribuir tarefa", com aviso (cenário 3 da história 3) | [38.16](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2989-6299) |

**Pedido para a UX/UI**: decidir onde fica a entrada do painel para quem é gestor, e o desenho da lista de pessoas e do filtro.

## Requisitos *(obrigatório)*

### Requisitos funcionais

- **FR-001**: O painel DEVE estar disponível só para quem é gestor organizacional de ao menos uma pessoa (`RN-ORG-113` a `RN-ORG-115`; sugestão da DEC-023 q2). O servidor DEVE recusar os outros.
- **FR-002**: A equipe DEVE ser formada pelas pessoas ativas cujo gestor organizacional é quem abre o painel, sem o próprio gestor.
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

- Quem é gestor e o que ele vê seguem as sugestões da DEC-023 q2, de mão única e pendente do Tech Lead. Se a resposta mudar, esta spec muda nesta branch antes do `plan.md`. Como as regras de gestor (`RN-ORG-113` a `RN-ORG-115`) estão em revisão, o painel também depende delas.
- As decisões da PO desta spec não ampliam permissões: o gestor só vê, e a atribuição segue a regra da SPEC-035. Por isso não precisam de decisão nova do Eduardo além da DEC-023.
- A equipe é derivada da Estrutura Organizacional, que é dona dessa informação. Como obtê-la fica no `plan.md`.
- Duas regras foram adotadas como premissas e confirmadas pela PO em 2026-12-02:
  - o próprio gestor fica fora da equipe;
  - os números são atualizados ao abrir o painel e não mudam em tempo real enquanto ele está aberto.
- Os links para a SPEC-035 e a SPEC-036 só resolvem depois do merge de cada uma.
