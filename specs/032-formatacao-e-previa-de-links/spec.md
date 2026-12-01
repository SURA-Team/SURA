# Especificação da funcionalidade: Formatação em markdown e prévia de links

**Branch da spec**: `feat/SPEC-032-formatacao-e-previa-de-links`

**Tarefa no Suricato**: SPEC-032 — Formatação em markdown e prévia de links

**Criada em**: 2026-11-24

**Entrada**: descrição de quem pediu: "Funcionalidade 'Formatação em markdown', com 'Preview automático', do quadro 'Chat - Mapa Mental' do Suricato. Decisão da PO de 2026-11-24: no MVP, a formatação básica — negrito, itálico, tachado, código, listas e links."

**Módulo**: Chat (sigla `CHAT`, conforme a DEC-009).

## Referências do acervo

- **Decisão da PO de 2026-11-24**, registrada nesta spec e no PR: formatação básica no MVP (negrito, itálico, tachado, código, listas e links), sem citação em bloco, títulos e tabelas.
- **DEC-017 q6**, na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes): só o servidor busca a prévia, com as proteções da história 2; só o primeiro link tem prévia; até o ADR, a prévia fica fora, e a formatação segue sem ela.
- [SPEC-024 — Envio e recebimento de mensagens em tempo real](../024-mensagens-em-tempo-real/spec.md): a mensagem de texto que recebe a formatação.
- [Constituição do SURA](../../.specify/memory/constitution.md), princípio IV: a prévia exige que o SURA acesse endereços externos, o que é assunto de segurança e de mão única.
- [Pesquisa de dores operacionais e comunicação](../../docs/01-produto/discovery-e-pesquisas/pesquisa-de-dores-operacionais-e-comunicacao.md), seção 4.9: 64,6% pedem linguagem simples; a formatação ajuda a organizar recados longos.

## Cenários de usuário e testes *(obrigatório)*

### História de usuário 1 - Formatar o texto da mensagem (Prioridade: P1)

O colaborador usa a marcação simples de markdown, ou os botões de formatação do campo de escrever, para negrito, itálico, tachado, código, listas e links. Os participantes veem a mensagem formatada.

**Por que esta prioridade**: recados operacionais longos, como passagem de turno, ficam legíveis com listas e destaques.

**Teste independente**: enviar uma mensagem com cada formato e conferir que aparece formatada em outro aparelho.

**Cenários de aceite**:

1. **Dado** o texto com marcação de negrito, itálico, tachado ou código, **quando** a mensagem é enviada, **então** os participantes veem o texto formatado, sem os símbolos de marcação.
2. **Dado** o texto com linhas começando por marcador de lista ou por número, **quando** a mensagem é enviada, **então** aparece como lista.
3. **Dado** um endereço da web no texto, **quando** a mensagem é enviada, **então** ele aparece como link que abre no navegador.
4. **Dado** marcação fora do MVP, como título, tabela ou citação em bloco, **quando** a mensagem é enviada, **então** o texto aparece como foi escrito, sem formatação especial.
5. **Dado** um texto com marcação malformada, **quando** a mensagem é enviada, **então** o texto aparece como foi escrito, sem quebrar a exibição.
6. **Dado** texto com código ou com marcação que tente inserir conteúdo executável, **quando** a mensagem é exibida, **então** nada é executado, e o texto aparece como texto.
7. **Dado** uma mensagem formatada, **quando** ela aparece na lista de conversas, no push ou num trecho citado, **então** aparece sem os símbolos de marcação.

---

### História de usuário 2 - Prévia automática de links (Prioridade: P3)

Quando a mensagem tem um link, a conversa mostra uma prévia com o título, a descrição curta e a imagem da página, quando a página oferece esses dados.

**Por que esta prioridade**: ajuda a reconhecer o link antes de abrir, mas exige que o SURA acesse sites de fora, o que precisa de decisão de segurança antes.

**Teste independente**: enviar um link de uma página pública e conferir a prévia; enviar um link para um endereço interno da rede e conferir que não há prévia.

**Cenários de aceite**:

1. **Dado** uma mensagem com link para uma página pública, **quando** a mensagem é enviada, **então** os participantes veem a prévia com título, descrição e imagem, quando a página os oferece.
2. **Dado** uma página que não responde a tempo ou não oferece os dados, **quando** a prévia é buscada, **então** a mensagem aparece só com o link, sem erro.
3. **Dado** um link para endereço interno da rede ou para o próprio SURA, **quando** a prévia seria buscada, **então** nenhuma prévia é buscada.
4. **Dado** que o autor não quer a prévia, **quando** ele a remove antes de enviar, **então** a mensagem é enviada só com o link (decisão da PO de 2026-11-26).
5. **Dado** qualquer prévia, **quando** ela é buscada, **então** só o servidor a busca, nunca o aparelho, com tempo limite, tamanho máximo, limite de redirecionamentos, sem cookies nem dados do colaborador e com bloqueio de endereços internos da rede e do próprio SURA (DEC-017 q6).
6. **Dado** uma mensagem com vários links, **quando** a prévia é buscada, **então** só o primeiro link ganha prévia.

---

### Casos de borda

- Texto com asteriscos ou sublinhados usados sem intenção de formatar, como "5 * 3": aparece como texto quando a marcação não fecha.
- Mensagem editada ([SPEC-031](../031-edicao-e-exclusao-de-mensagens/spec.md)): a formatação e a prévia valem para o texto novo.
- Link encurtado ou que redireciona: a prévia segue o redirecionamento até um limite e respeita o bloqueio de endereços internos.
- A busca no histórico ([SPEC-033](../033-busca-no-historico/spec.md)) procura o texto sem os símbolos de marcação.
- Fora desta spec: formatações automáticas por comando, que estão em laranja no quadro.

### Estados das telas

Frames no Figma (arquivo WIREFRAME, página **SPEC 032 — FORMATAÇÃO E PRÉVIA DE LINKS**, [seção Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2887-4622)), atualizados em 2026-12-01, um por estado, com o código `CHAT 32.NN` no nome. Componentes do Design System: Avatar. Componentes do Chat, ainda no arquivo de wireframe: `Chat / Cabeçalho da conversa`, `Chat / Linha de conversa`, `Chat / Campo de escrever`, `Chat / Ícone de conversa` e os ícones `ic/…` (Phosphor Regular).

| Tela | Estado | Comportamento | Frame |
| --- | --- | --- | --- |
| Mensagem | Preenchido | Texto formatado: negrito, itálico, tachado, código, listas e links | [32.01](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2903-4667) |
| Lista de conversas | Preenchido | Prévia da mensagem formatada sem os símbolos de marcação | [32.04](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2903-4930) |
| Campo de escrever | Inicial e preenchido | Marcação digitada e também botões de formatação para o texto selecionado, com os seis formatos do MVP (decisão da PO de 2026-11-26) | [32.02](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2903-4803), [32.03](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2903-4897) |
| Prévia de link | Carregamento, preenchido e erro | Carregando; título, descrição e imagem; sem prévia quando falha | [32.05](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2903-5060), [32.07](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2903-5260), [32.08](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2903-5354) |
| Prévia antes do envio | Confirmação | Opção de remover a prévia | [32.06](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2903-5157) |
| Qualquer tela | Offline | A formatação aparece normalmente; a prévia não é buscada sem conexão | [32.09](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2903-5456) |

## Requisitos *(obrigatório)*

### Requisitos funcionais

- **FR-001**: O Chat DEVE exibir negrito, itálico, tachado, código, listas e links escritos em markdown (decisão da PO de 2026-11-24).
- **FR-001a**: O campo de escrever DEVE oferecer botões que aplicam os mesmos seis formatos ao texto selecionado, além da marcação digitada (decisão da PO de 2026-11-26).
- **FR-002**: Marcação fora dessa lista DEVE aparecer como texto, sem formatação especial.
- **FR-002a**: O autor DEVE poder remover a prévia de link antes do envio.
- **FR-003**: A exibição NÃO DEVE executar nenhum conteúdo vindo do texto da mensagem.
- **FR-004**: A lista de conversas, o push e os trechos citados DEVEM mostrar o texto sem os símbolos de marcação.
- **FR-005**: O sistema DEVE mostrar a prévia do primeiro link da mensagem quando a página oferecer título, descrição ou imagem.
- **FR-006**: A prévia NÃO DEVE ser buscada para endereços internos da rede nem para o próprio SURA, e a falha na busca NÃO DEVE impedir o envio.
- **FR-007**: A busca da prévia NÃO DEVE enviar ao site de destino dados do colaborador.

### Entidades principais

- **Prévia de link**: título, descrição e imagem de um endereço, ligados à mensagem.

## Critérios de sucesso *(obrigatório)*

### Resultados mensuráveis

- **SC-001**: Todos os seis formatos do MVP aparecem corretamente nos testes de exibição.
- **SC-002**: Nenhum teste de injeção pela marcação consegue executar conteúdo na tela.
- **SC-003**: A prévia aparece em até 3 segundos para páginas públicas que respondem.
- **SC-004**: Nenhuma prévia é buscada para endereço interno, verificado nos testes de segurança.

## Premissas

- A prévia (história 2) segue a DEC-017 q6, que é de mão única: até o merge do ADR, ela fica fora, e a história 1 pode seguir.
- A forma de guardar a formatação (texto com marcação ou outro formato) fica no `plan.md`.
- A imagem da prévia, se for guardada pelo SURA, segue o ADR-023 e o Serviço de Arquivos.
