# Especificação da funcionalidade: Busca e filtros de tarefas

**Branch da spec**: `feat/SPEC-039-busca-de-tarefas`

**Tarefa no Suricato**: SPEC-039 — Busca e filtros de tarefas

**Criada em**: 2026-12-02

**Entrada**: descrição de quem pediu: "Quinta spec do Gerenciamento de Tarefas: busca por texto no título e na descrição, com filtro por status, responsável e prazo, dentro do que a pessoa pode ver."

**Módulo**: Gerenciamento de Tarefas (sigla `TAR`).

## Referências do acervo

- [SPEC-035 — Criar e atribuir tarefa](../035-criar-e-atribuir-tarefa/spec.md): o modelo da tarefa e quem vê cada uma (DEC-023).
- [SPEC-036 — Minhas tarefas](../036-minhas-tarefas/spec.md):
  - os blocos;
  - o que conta como atrasada;
  - a tarefa devolvida;
  - a regra de que as concluídas há mais de 30 dias saem de Minhas tarefas e ficam para esta busca.
- [SPEC-038 — Painel da equipe](../038-painel-da-equipe/spec.md): o que o gestor vê das tarefas da equipe, só para leitura.
- [SPEC-033 — Busca no histórico](../033-busca-no-historico/spec.md): a busca do Chat. Esta spec segue as mesmas regras de texto (decisão da PO de 2026-12-02).
- [Decisões do Suricato](https://suricatotask.lovable.app/decisoes): **DEC-023**, mão única, decidida pelo Tech Lead com as respostas sugeridas pela PO e confirmada em 2026-12-04 (ADR-045). Quem vê cada tarefa segue essa decisão.
- [Discovery de busca global entre módulos](../../docs/01-produto/discovery-e-pesquisas/discovery-de-busca-global-entre-modulos.md): a busca entre módulos é outro assunto. Esta spec trata só da busca dentro do Gerenciamento de Tarefas.
- [Pesquisa de dores operacionais e comunicação](../../docs/01-produto/discovery-e-pesquisas/pesquisa-de-dores-operacionais-e-comunicacao.md): 56,3% relatam perda de informação e 33,3% apontam falta de histórico.

## Dependências entre specs

Dependências declaradas neste `spec.md` com specs que ainda não têm merge na `dev`:

- SPEC-033 — Busca no histórico: as regras de texto da busca (pelo menos 2 caracteres, sem diferenciar maiúsculas, minúsculas e acentos) (confirmar na trilha de specs).
- SPEC-035 — Criar e atribuir tarefa: o modelo da tarefa e quem vê cada uma (confirmar na trilha de specs).
- SPEC-036 — Minhas tarefas: os blocos (Lembrete, Recebida e Enviada), o que conta como atrasada, a tarefa devolvida e o detalhe da tarefa aberto pelo resultado (confirmar na trilha de specs).
- SPEC-038 — Painel da equipe: o que o gestor vê das tarefas da equipe, só para leitura, usado no filtro "Minhas / Equipe" (confirmar na trilha de specs).

## Telas e frames do Figma

Frames da página SPEC 039 — BUSCA E FILTROS DE TAREFAS, seção Mobile, do arquivo WIREFRAME ([página](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2975-4602)). Os frames trazem os textos e os estados de cada tela; esta spec não copia propriedades visuais.

| Tela | Frames | Estados que se aplicam | Depende de |
| --- | --- | --- | --- |
| Busca | [TAR 39.01 · Inicial](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2990-4590), [TAR 39.02 · Inicial do gestor (Minhas / Equipe)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2990-4672), [TAR 39.03 · Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2990-4745), [TAR 39.04 · Resultados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2990-4834), [TAR 39.05 · Nenhuma tarefa encontrada](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2990-4972), [TAR 39.06 · Digite pelo menos 2 letras](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2990-5051) | Inicial, carregamento, preenchido, vazio, erro de validação (menos de 2 caracteres) | SPEC-033, SPEC-035, SPEC-036, SPEC-038 (confirmar na trilha) |
| Filtros | [TAR 39.07 · Filtros — Status, responsável e prazo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2990-5121), [TAR 39.08 · Filtro de responsável — Escolher pessoa](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2990-5248), [TAR 39.09 · Só filtros, sem texto](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2990-5342), [TAR 39.10 · Equipe (visão do gestor)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2990-5443) | Preenchido, filtros ativos, busca sem texto, visão do gestor | SPEC-035, SPEC-036, SPEC-038 (confirmar na trilha) |
| Erro e sem conexão | [TAR 39.11 · Erro](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2990-5554), [TAR 39.12 · Sem conexão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2990-5636) | Erro, offline | — |

Componentes do Design System: Avatar (pessoas) e Button. Componentes do módulo, na seção "COMPONENTES — TAREFAS" da página SPEC 035: `Tarefas / Item de tarefa`, `Tarefas / Selo de status`, `Tarefas / Card indicador`, `Tarefas / Pessoa da equipe` e `Tarefas / Aviso flutuante`. Do Chat: `Chat / Navbar Top` e os ícones Phosphor.

A entrada da busca é o campo "Buscar tarefas" no topo de Minhas tarefas, desenhado na página da SPEC-036 (TAR 36.01); a busca abre numa tela própria, com "Voltar" (TAR 39.01).

## Cenários de usuário e testes *(obrigatório)*

### História de usuário 1 - Buscar uma tarefa pelo texto (Prioridade: P1)

O colaborador digita uma palavra e vê as tarefas e os lembretes que a têm no título ou na descrição. A busca alcança tudo o que ele pode ver, inclusive as concluídas há mais de 30 dias, que não aparecem mais em Minhas tarefas. O texto segue as regras do Chat: pelo menos 2 caracteres, sem diferenciar maiúsculas, minúsculas e acentos (decisão da PO de 2026-12-02).

**Por que esta prioridade**: é o caminho para reencontrar uma tarefa antiga e saber o que foi feito, que é a dor de falta de histórico.

**Teste independente**: criar "Trocar lâmpada do 204", concluí-la, avançar 40 dias e buscar "lampada". Conferir o resultado e abrir o detalhe.

**Cenários de aceite**:

1. **Dado** tarefas com a palavra no título ou na descrição, **quando** o colaborador busca, **então** vê os resultados com título, prazo, status, quem criou, o responsável e o bloco (Lembrete, Recebida ou Enviada), como no TAR 39.04.
2. **Dado** a busca com outra grafia de maiúsculas e minúsculas ou sem acento, **quando** o colaborador busca, **então** encontra as mesmas tarefas, como "lampada" encontrando "Lâmpada".
3. **Dado** um texto com menos de 2 caracteres e nenhum filtro, **quando** o colaborador tenta buscar, **então** a busca não acontece, e aparece a orientação para digitar mais (TAR 39.06).
4. **Dado** os resultados, **quando** aparecem, **então** vêm primeiro as abertas, do prazo mais próximo ao mais distante, com as sem prazo no fim; depois as concluídas, das mais recentes para as mais antigas (TAR 39.04, decisão da PO de 2026-12-02).
5. **Dado** uma tarefa concluída há mais de 30 dias, **quando** o colaborador busca uma palavra dela, **então** ela aparece nos resultados.
6. **Dado** um resultado, **quando** o colaborador toca nele, **então** abre o detalhe da tarefa, com as ações que lhe cabem (SPEC-036 e SPEC-038).
7. **Dado** nenhuma tarefa com a palavra, **quando** o colaborador busca, **então** vê o estado vazio, com a opção de limpar os filtros (TAR 39.05).
8. **Dado** muitos resultados, **quando** o colaborador rola a lista, **então** mais resultados são carregados.

---

### História de usuário 2 - Só o que a pessoa pode ver (Prioridade: P1)

A busca devolve só as tarefas que a pessoa já pode ver pela regra da SPEC-035:

- os lembretes dela;
- as tarefas que ela criou;
- as tarefas de que ela é a responsável.

Para quem é gestor organizacional, a busca alcança também as tarefas da equipe, que ele vê pelo painel. Um filtro "Minhas / Equipe" separa as duas. Os lembretes da equipe nunca entram (decisão da PO de 2026-12-02).

**Por que esta prioridade**: é regra de acesso. Um erro aqui mostra a tarefa de outra pessoa.

**Teste independente**: com três colaboradores e um gestor, conferir que cada um encontra só o que podia ver. Conferir que o gestor encontra as tarefas da equipe, mas não os lembretes dela.

**Cenários de aceite**:

1. **Dado** uma tarefa entre outras duas pessoas, **quando** um terceiro, que não é gestor do responsável, busca uma palavra dela, **então** ela não aparece.
2. **Dado** o lembrete de outra pessoa, **quando** alguém busca uma palavra dele, inclusive o gestor dessa pessoa, **então** ele não aparece.
3. **Dado** um gestor organizacional, **quando** busca, **então** encontra as próprias tarefas e as tarefas atribuídas à equipe. As da equipe abrem só para leitura, salvo as que ele criou (TAR 39.10; SPEC-038).
4. **Dado** o filtro "Minhas / Equipe", **quando** o gestor escolhe "Equipe", **então** vê só as tarefas atribuídas às pessoas da equipe (TAR 39.02 e 39.10). Quando escolhe "Minhas", vê só os lembretes dele e as tarefas que ele criou ou recebeu.
5. **Dado** um colaborador que não é gestor, **quando** abre a busca, **então** o filtro "Minhas / Equipe" não aparece (TAR 39.01).
6. **Dado** uma tarefa que o colaborador deixou de ver, por troca de responsável, devolução ou transferência, **quando** ele busca, **então** ela não aparece mais para ele.
7. **Dado** um lembrete excluído, **quando** quem o criou busca uma palavra dele, **então** ele não aparece. O histórico continua guardado (SPEC-036).
8. **Dado** uma tentativa de buscar direto na API tarefas de outras pessoas, **quando** o servidor responde, **então** devolve só o que o colaborador pode ver.

---

### História de usuário 3 - Filtrar por status, responsável e prazo (Prioridade: P2)

O colaborador refina a busca com filtros:

- **status**: A fazer, Em andamento, Concluída e Devolvida;
- **responsável**;
- **prazo**: as opções rápidas Atrasadas, Hoje, Próximos 7 dias e Sem prazo, ou um período de datas à escolha (decisão da PO de 2026-12-02).

Os filtros combinam entre si e com o texto, e podem ser usados sem texto.

**Por que esta prioridade**: reduz a lista quando a palavra é comum, mas a busca por texto já resolve a maioria dos casos.

**Teste independente**: filtrar as tarefas enviadas por um responsável e por "Atrasadas", sem texto, e conferir o resultado.

**Cenários de aceite**:

1. **Dado** o filtro de status, **quando** o colaborador escolhe um ou mais status, **então** vê só as tarefas nesses status (TAR 39.07).
2. **Dado** o filtro de responsável, **quando** o colaborador procura uma pessoa, **então** a lista mostra só as pessoas que são responsáveis por tarefas que ele pode ver (TAR 39.08). Ao escolher, ele vê só as tarefas dela.
3. **Dado** a opção rápida "Atrasadas", **quando** escolhida, **então** aparecem só as abertas com prazo vencido (SPEC-036).
4. **Dado** as opções "Hoje", "Próximos 7 dias" ou "Sem prazo", **quando** escolhidas, **então** aparecem só as tarefas com prazo hoje, com prazo de hoje até 7 dias depois, ou sem prazo.
5. **Dado** um período de datas, **quando** o colaborador o escolhe, **então** aparecem só as tarefas com prazo dentro dele (TAR 39.07).
6. **Dado** só filtros, sem texto, **quando** o colaborador aplica, **então** a busca acontece (TAR 39.09).
7. **Dado** filtros combinados, **quando** nenhum resultado atende, **então** aparece o estado vazio com a opção de limpar os filtros (TAR 39.05).

---

### Casos de borda

- **Tarefa devolvida**: aparece para quem criou, com o status "Devolvida", e não aparece para quem devolveu.
- **Origem no Chat**: a busca não procura no texto da conversa de origem, só no título e na descrição da tarefa.
- **Tarefa excluída pelo prazo de guarda** (DEC-024 q1): não aparece.
- **Sem conexão**: a busca fica indisponível, com aviso (TAR 39.12).
- **Falha do servidor**: aparece o aviso de que não foi possível buscar, com a opção de tentar de novo (TAR 39.11).
- **Fora desta spec**: a busca global entre módulos e a busca por quem criou.

## Requisitos *(obrigatório)*

### Requisitos funcionais

- **FR-001**: O sistema DEVE buscar tarefas e lembretes por texto de pelo menos 2 caracteres, no título e na descrição, sem diferenciar maiúsculas, minúsculas e acentos (decisão da PO de 2026-12-02).
- **FR-002**: O servidor DEVE limitar a busca ao que o colaborador pode ver pela SPEC-035. Para o gestor organizacional, a busca DEVE incluir também as tarefas atribuídas à equipe, e NUNCA os lembretes dela (decisão da PO de 2026-12-02; DEC-023 q2).
- **FR-003**: Para o gestor, o sistema DEVE oferecer o filtro "Minhas / Equipe".
- **FR-004**: A busca DEVE incluir as concluídas há mais de 30 dias e NÃO DEVE incluir lembretes excluídos nem tarefas excluídas pelo prazo de guarda.
- **FR-005**: O sistema DEVE oferecer filtros de status (A fazer, Em andamento, Concluída e Devolvida), de responsável e de prazo, combináveis entre si e com o texto, e utilizáveis sem texto.
- **FR-006**: O filtro de prazo DEVE ter as opções Atrasadas, Hoje, Próximos 7 dias e Sem prazo, mais um período de datas à escolha (decisão da PO de 2026-12-02).
- **FR-007**: Os resultados DEVEM vir em páginas: primeiro as abertas, do prazo mais próximo ao mais distante, com as sem prazo no fim; depois as concluídas, das mais recentes para as mais antigas (decisão da PO de 2026-12-02).
- **FR-008**: Cada resultado DEVE abrir o detalhe da tarefa com as ações que cabem a quem busca.

### Entidades principais

- **Resultado de busca de tarefa**: a tarefa encontrada, com título, prazo, status, quem criou, responsável e bloco, só entre as que o colaborador pode ver.

## Critérios de sucesso *(obrigatório)*

### Resultados mensuráveis

- **SC-001**: A primeira página de resultados aparece em até 2 segundos para um colaborador com até 10 mil tarefas visíveis.
- **SC-002**: Nenhum resultado vem de tarefa ou lembrete que o colaborador não pode ver, verificado nos testes de contrato e de integração.
- **SC-003**: Um colaborador encontra uma tarefa concluída há 3 meses em menos de 30 segundos.

## Premissas

- Quem vê cada tarefa segue a DEC-023, decidida pelo Tech Lead com as respostas sugeridas pela PO, confirmada em 2026-12-04 e registrada no ADR-045.
- A inclusão das tarefas da equipe na busca do gestor não amplia o que ele vê: são as mesmas tarefas do painel, só para leitura. Por isso não abre decisão nova para o Eduardo.
- O status "Devolvida" no filtro é a marca da SPEC-036. Ele entra no filtro como opção própria.
- A tecnologia de busca fica no `plan.md`.
- Os links para a SPEC-033, a SPEC-035, a SPEC-036 e a SPEC-038 só resolvem depois do merge de cada uma.
