# Especificação da funcionalidade: Busca no histórico

**Branch da spec**: `feat/SPEC-033-busca-no-historico`

**Tarefa no Suricato**: SPEC-033 — Busca no histórico

**Criada em**: 2026-11-24

**Entrada**: descrição de quem pediu: "Funcionalidade 'Busca no histórico' do quadro 'Chat - Mapa Mental' do Suricato, com filtros por pessoa, data, canal e categoria. Decisão da PO de 2026-11-24: a busca alcança as conversas em que a pessoa participa ou participou, até a data de saída."

**Módulo**: Chat (sigla `CHAT`, conforme a DEC-009).

## Referências do acervo

- [Decisões do Suricato](https://suricatotask.lovable.app/decisoes): **DEC-017 q2** — a busca alcança as conversas em que a pessoa participa ou participou, até a data de saída; quem nunca participou não vê nada, e o servidor aplica a regra.
- [SPEC-026 — Histórico persistente e rolagem](../026-historico-de-mensagens/spec.md): a mesma regra de quem vê qual parte do histórico, e o destino de cada resultado.
- [SPEC-034 — Mensagens fixadas, favoritas e categorias](../034-mensagens-categorizadas/spec.md): as categorias usadas no filtro "Categoria".
- [Decisões do Suricato](https://suricatotask.lovable.app/decisoes): **DEC-004 q2** (mensagem apagada) e **DEC-015 q3** (solicitação excluída).
- [Discovery de busca global entre módulos](../../docs/01-produto/discovery-e-pesquisas/discovery-de-busca-global-entre-modulos.md): a busca global entre módulos é outro assunto; esta spec trata só da busca dentro do Chat.
- [Pesquisa de dores operacionais e comunicação](../../docs/01-produto/discovery-e-pesquisas/pesquisa-de-dores-operacionais-e-comunicacao.md), seção 4.5: 56,3% relatam perda de informação.

## Dependências entre specs

Dependências declaradas neste `spec.md` com specs que ainda não têm merge na `dev`:

- SPEC-026 — Histórico persistente e rolagem: a regra de quem vê qual parte do histórico, que a busca segue, e a conversa aberta no ponto do resultado (CHAT 33.07) (confirmar na trilha de specs).
- SPEC-034 — Mensagens fixadas, favoritas e categorias: as categorias do filtro "Categoria" (confirmar na trilha de specs).

## Telas e frames do Figma

Frames da página SPEC 033 — BUSCA NO HISTÓRICO, seção Mobile, do arquivo WIREFRAME ([página](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2887-4623)). Os frames trazem os textos e os estados de cada tela; esta spec não copia propriedades visuais.

| Tela | Frames | Estados que se aplicam | Depende de |
| --- | --- | --- | --- |
| Busca | [CHAT 33.01 · Inicial](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2904-4590), [CHAT 33.02 · Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2904-4686), [CHAT 33.03 · Resultados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2904-4794), [CHAT 33.04 · Nenhuma mensagem encontrada](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2904-4915) | Inicial, carregamento, preenchido (com a marca de solicitação), vazio (com "Limpar filtros") | SPEC-026 e SPEC-034 (confirmar na trilha) |
| Filtros e resultado | [CHAT 33.05 · Filtros preenchidos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2904-5011), [CHAT 33.06 · Filtros ativos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2904-5181), [CHAT 33.07 · Resultado aberto, mensagem em destaque](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2904-5376) | Preenchido, sucesso | SPEC-026 e SPEC-034 (confirmar na trilha) |
| Erro e sem conexão | [CHAT 33.08 · Erro](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2904-5410), [CHAT 33.09 · Sem conexão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2904-5504) | Erro (com "Tentar novamente"), offline (busca indisponível) | SPEC-034 (confirmar na trilha) |

Componentes do Design System: Avatar e Button. Componentes do Chat, ainda no arquivo de wireframe: `Chat / Cabeçalho da conversa`, `Chat / Campo de escrever`, `Chat / Ícone de conversa` e os ícones `ic/…` (Phosphor Regular).

## Cenários de usuário e testes *(obrigatório)*

### História de usuário 1 - Buscar uma palavra nas minhas conversas (Prioridade: P1)

O colaborador digita uma palavra ou frase e vê as mensagens que a contêm, de todas as conversas em que participa ou participou, com o trecho, o autor, a conversa e a data. Ao tocar num resultado, abre a conversa naquela mensagem.

**Por que esta prioridade**: achar o recado antigo sem rolar a conversa é o ganho principal do histórico guardado.

**Teste independente**: enviar "chave do depósito" num grupo, buscar "depósito" e conferir o resultado; tocar e conferir que a conversa abre naquela mensagem.

**Cenários de aceite**:

1. **Dado** mensagens com a palavra buscada em conversas do colaborador, **quando** ele busca, **então** vê os resultados com trecho, autor, conversa e data, das mais recentes para as mais antigas (CHAT 33.02 e 33.03).
2. **Dado** um resultado, **quando** o colaborador toca nele, **então** a conversa abre com a mensagem em destaque (CHAT 33.07).
3. **Dado** a busca com outra grafia de maiúsculas e minúsculas ou sem acento, **quando** o colaborador busca, **então** encontra as mesmas mensagens, como "deposito" encontrando "Depósito".
4. **Dado** nenhuma mensagem com a palavra, **quando** o colaborador busca, **então** vê o estado vazio (CHAT 33.04).
5. **Dado** muitos resultados, **quando** o colaborador rola a lista, **então** mais resultados são carregados.

---

### História de usuário 2 - Só o que a pessoa pode ler (Prioridade: P1)

A busca alcança só as conversas em que o colaborador participa ou participou; das conversas de que saiu, só até a data de saída. Mensagens apagadas e solicitações excluídas ou não aceitas ficam de fora.

**Por que esta prioridade**: é regra de acesso a mensagens, que toca LGPD; um erro aqui expõe conversa de terceiros.

**Teste independente**: com três colaboradores e um grupo de que um saiu, conferir que cada um encontra só o que podia ler.

**Cenários de aceite**:

1. **Dado** uma conversa de que o colaborador nunca participou, **quando** ele busca uma palavra que está nela, **então** não vê nenhum resultado dela.
2. **Dado** um grupo de que o colaborador saiu, **quando** ele busca, **então** encontra as mensagens até a data de saída e nenhuma posterior.
3. **Dado** uma mensagem apagada pelo autor ou removida pela moderação, **quando** alguém busca uma palavra dela, **então** ela não aparece.
4. **Dado** uma mensagem editada, **quando** alguém busca uma palavra que só existia na versão anterior, **então** ela não aparece.
5. **Dado** uma conversa em Solicitações ainda não aceita, **quando** quem recebeu busca, **então** as mensagens dela aparecem nos resultados, marcadas como solicitação (CHAT 33.03), e abrir o resultado leva à solicitação, sem aceitá-la (decisão da PO de 2026-11-26).
6. **Dado** uma solicitação excluída por quem recebeu, **quando** essa pessoa busca, **então** as mensagens dela não aparecem, porque saíram da caixa de quem recebeu (DEC-015 q3).
7. **Dado** uma tentativa de buscar direto na API em conversas de outros, **quando** o servidor responde, **então** devolve só o que o colaborador pode ler.

---

### História de usuário 3 - Filtrar por pessoa, data, conversa e categoria (Prioridade: P2)

O colaborador refina a busca com filtros: quem enviou, período, em qual conversa e em qual categoria. Os filtros podem ser usados sem palavra, por exemplo para ver tudo o que uma pessoa enviou numa semana.

**Por que esta prioridade**: reduz o resultado quando a palavra é comum, mas a busca simples já resolve a maioria dos casos.

**Teste independente**: buscar "escala" filtrando pela gerente e pela última semana, e conferir que só aparecem as mensagens dela no período.

**Cenários de aceite**:

1. **Dado** o filtro por pessoa, **quando** o colaborador escolhe um colega, **então** vê só as mensagens enviadas por ele (CHAT 33.05 e 33.06).
2. **Dado** o filtro por data, **quando** o colaborador escolhe um período, **então** vê só as mensagens do período (CHAT 33.05 e 33.06).
3. **Dado** o filtro "Canal", **quando** o colaborador escolhe uma conversa, **então** vê só as mensagens dela. O filtro "Canal" do quadro vale para qualquer conversa (1 pra 1, grupo ou canal) e aparece na tela como "Conversa" (CHAT 33.05; decisão da PO de 2026-11-26).
4. **Dado** o filtro por categoria, **quando** o colaborador escolhe uma das suas categorias, fixadas ou favoritas, **então** vê só as mensagens marcadas com ela, conforme a SPEC-034 (CHAT 33.05).
5. **Dado** filtros combinados, **quando** nenhum resultado atende, **então** vê o estado vazio com a opção de limpar os filtros (CHAT 33.04).
6. **Dado** o filtro por pessoa, **quando** o colaborador procura alguém, **então** a lista mostra só as pessoas das conversas dele.

---

### Casos de borda

- Busca com uma só letra: a busca exige pelo menos 2 caracteres, salvo quando há só filtros (CHAT 33.01; decisão da PO de 2026-11-26).
- Palavra dentro de anexo: a busca não procura dentro de arquivos nem pelo nome do anexo no MVP; só a legenda é texto de mensagem.
- Marcação de formatação ([SPEC-032](../032-formatacao-e-previa-de-links/spec.md)): a busca usa o texto sem os símbolos.
- Mensagem com mais de 5 anos já apagada pelo prazo (DEC-007 q1): não aparece.
- Sem conexão: a busca fica indisponível, com aviso (CHAT 33.09). Falha de serviço: aviso com "Tentar novamente" (CHAT 33.08).

## Requisitos *(obrigatório)*

### Requisitos funcionais

- **FR-001**: O sistema DEVE buscar mensagens por palavra ou frase de pelo menos 2 caracteres, sem diferenciar maiúsculas, minúsculas e acentos.
- **FR-001a**: A busca DEVE incluir as conversas ainda em Solicitações de quem busca, marcadas como solicitação, e NÃO DEVE incluir as solicitações excluídas por quem busca.
- **FR-002**: O servidor DEVE limitar a busca às conversas em que o colaborador participa ou participou, até a data de saída (DEC-017 q2).
- **FR-003**: A busca NÃO DEVE encontrar mensagens apagadas, removidas pela moderação, versões anteriores de mensagens editadas, nem mensagens apagadas pelo prazo da DEC-007 q1.
- **FR-004**: O sistema DEVE oferecer filtros por pessoa, por período, por conversa e por categoria, combináveis entre si e com a palavra.
- **FR-005**: Cada resultado DEVE levar à mensagem dentro da conversa.
- **FR-006**: Os resultados DEVEM vir em páginas, dos mais recentes para os mais antigos.

### Entidades principais

- **Resultado de busca**: mensagem encontrada, com trecho, autor, conversa e data, só entre as que o colaborador pode ler.

## Critérios de sucesso *(obrigatório)*

### Resultados mensuráveis

- **SC-001**: A primeira página de resultados aparece em até 2 segundos, para um colaborador com até 100 mil mensagens acessíveis.
- **SC-002**: Nenhum resultado vem de conversa ou período a que o colaborador não tinha acesso, verificado nos testes de contrato e de integração.
- **SC-003**: Um colaborador encontra uma mensagem conhecida de 3 meses atrás em menos de 30 segundos.

## Premissas

- A regra "participa ou participou" é a DEC-017 q2, de mão única, que precisa de ADR antes do código; a SPEC-026 usa a mesma regra.
- A tecnologia de busca fica no `plan.md`. A [Discovery de busca global entre módulos](../../docs/01-produto/discovery-e-pesquisas/discovery-de-busca-global-entre-modulos.md) registra que a mensageria está fora da arquitetura inicial.
- O filtro por categoria depende da SPEC-034.
