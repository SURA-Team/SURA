# Especificação da funcionalidade: Conversas — 1 pra 1, grupos e canais

**Branch da spec**: `feat/SPEC-022-conversas`

**Tarefa no Suricato**: SPEC-022 — Conversas: 1 pra 1, grupos e canais

**Criada em**: 2026-11-24

**Entrada**: descrição de quem pediu: "Funcionalidade Conversas do quadro 'Chat - Mapa Mental' do Suricato (1 pra 1, grupos e canais, com canal geral e canais de participantes selecionados), com as decisões DEC-003, DEC-007 e DEC-015."

**Módulo**: Chat (sigla `CHAT`, conforme a DEC-009).

## Referências do acervo

O módulo de Chat ainda não tem Overview, Feature Spec nem contrato. Esta é a primeira spec do módulo e a base das outras specs do Chat (SPEC-023 a SPEC-034).

- [Decisões do Suricato](https://suricatotask.lovable.app/decisoes):
  - **DEC-003** — canais automáticos e quem conversa com quem: canal geral e canal por propriedade automáticos (q1), quem publica no canal geral (q2), quem inicia conversa (q3, ajustada pela DEC-015) e quem cria grupos e canais manuais (q4).
  - **DEC-007 q2** — o que acontece com as conversas de um colaborador inativado.
  - **DEC-015** — perfil restrito e solicitações de conversa. O comportamento fica na [SPEC-023](../023-solicitacoes-e-perfil-restrito/spec.md); esta spec só aponta para ela.
  - **DEC-036** — a busca na lista de conversas e o aviso de propriedade inativada na conversa ficam fora desta spec (ver [Premissas](#premissas)).
- [HLD geral do SURA, seção 5.3](../../docs/02-arquitetura/hld/hld-geral-sura.md#53-microsserviços): o Serviço de Chat é dono de conversas, participantes, mensagens e histórico.
- [ADR-007 — Modelo de autorização](../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) e [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../docs/02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md): as permissões novas desta spec são registradas pelo Serviço de Chat e vinculadas aos perfis em Vínculos → Perfis.
- [ADR-016 — Mutações de colaboradores pelo Serviço de Usuários](../../docs/02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md): lotação, transferência e inativação vêm do Serviço de Usuários.
- [Pesquisa de dores operacionais e comunicação](../../docs/01-produto/discovery-e-pesquisas/pesquisa-de-dores-operacionais-e-comunicacao.md), seções 4.6 a 4.8: comunicação rápida, registro oficial e restrição das informações de contato.

## Esclarecimentos

### Sessão 2026-12-09

- Q: O CHAT 22.04 mostra, na busca de colegas, um colega inativo marcado "(inativo)" com "Não é possível iniciar conversa"; a busca passa a mostrar colegas inativos? → A: Não. Vale a DEC-026 q1 e o contrato de `searchChatDirectory`, que busca só colaboradores ativos: mostrar o inativo exigiria mudar o contrato e exporia quem já saiu da rede sem necessidade. O CHAT 22.04 vale para os resultados ativos, e o colega inativo aparece só na conversa 1 pra 1 que já existia (CHAT 22.20) (revisão dos frames do Figma, 2026-12-09).

## Telas e frames do Figma

Frames da página SPEC 022 — CONVERSAS, seção Mobile, do arquivo WIREFRAME ([página](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2887-4590)). Os frames trazem os textos e os estados de cada tela; esta spec não copia propriedades visuais. Os ajustes da conferência das telas com esses frames (T083) foram decididos pela UX/UI na DEC-026, na [aba Decisões do Suricato](https://suricatotask.lovable.app/decisoes).

| Tela | Frames | Estados que se aplicam |
| --- | --- | --- |
| Lista de conversas | [CHAT 22.01 · Preenchida](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2890-4788), [CHAT 22.02 · Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2890-4942), [CHAT 22.03 · Primeiro acesso](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2890-5194) | Carregamento, preenchido (1 pra 1, grupos e canais, ordenados pela mensagem mais recente, com o tipo identificável), vazio (nunca fica vazia para colaborador ativo: no primeiro acesso, só os canais automáticos) |
| Nova conversa | [CHAT 22.04 · Busca de colega](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2890-5294), [CHAT 22.05 · Nenhum colega encontrado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2890-5401), [CHAT 22.06 · Sem permissão para criar canal](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2890-5487) | Preenchido (nome, foto, cargo e propriedade, sem telefone nem e-mail), nenhum resultado, sem permissão (a opção de criar canal não aparece) |
| Criar grupo ou canal | [CHAT 22.07 · Criar grupo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2890-5578), [CHAT 22.08 · Erro (falta nome ou participante)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2890-5695), [CHAT 22.09 · Criar canal](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2890-5799), [CHAT 22.10 · Grupo criado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2890-5982) | Preenchido, erro, sucesso (o grupo abre ao concluir) |
| Detalhes do grupo e do canal | [CHAT 22.11 · Grupo, visão do dono](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2891-5153), [CHAT 22.12 · Grupo, visão do participante](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2891-5292), [CHAT 22.13 · Canal manual, quem gerencia](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2891-5407), [CHAT 22.14 · Canal geral, sem opção de sair](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2891-5530) | Preenchido (ações de dono só para o dono; no canal manual, quem publica; no canal geral, sem a opção de sair) |
| Confirmações | [CHAT 22.15 · Remover participante](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2891-5633), [CHAT 22.16 · Sair do grupo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2891-5654), [CHAT 22.17 · Sair do grupo, escolher novo dono](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2891-5655) | Confirmação, escolha do novo dono |
| Canais e conversas só leitura | [CHAT 22.18 · Canal geral sem permissão para publicar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2891-5811), [CHAT 22.19 · Canal da propriedade inativada](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2891-5898), [CHAT 22.20 · Conversa 1 pra 1 com colega inativo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2891-5978) | Sem permissão (sem o campo de escrever, leitura disponível), só leitura (histórico preservado), colega inativo ("(inativo)" e sem o campo de escrever) |
| Estados gerais | [CHAT 22.21 · Lista sem conexão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2891-6011), [CHAT 22.22 · Lista com erro ao carregar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2891-6144) | Offline (criação de conversa e de grupo bloqueadas até reconectar), erro (tentar de novo) |
| Estados complementares | [CHAT 22.23 · Grupo, adicionar participantes](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2941-5813), [CHAT 22.24 · Canal manual, liberar ou retirar a publicação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2941-5878), [CHAT 22.25 · Canal manual sem liberação para publicar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2941-5884), [CHAT 22.26 · Confirmação, sair do canal manual](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2941-5920), [CHAT 22.27 · Sair do canal manual, escolher novo dono](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2941-5926), [CHAT 22.28 · Grupo, aviso de participante que saiu](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2941-5971), [CHAT 22.29 · Criar grupo sem conexão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2941-5992) | Adicionar participantes (só colegas ativos), confirmação, sem liberação para publicar, escolha do novo dono, aviso de saída, offline |

Componentes do Design System: Avatar e Button. Componentes do Chat, ainda no arquivo de wireframe, na seção "COMPONENTES — CHAT" da mesma página: `Chat / Navbar Top`, `Chat / Cabeçalho da conversa`, `Chat / Linha de conversa`, `Chat / Balão de mensagem`, `Chat / Campo de escrever`, `Chat / Ícone de conversa` e os ícones `ic/…` (Phosphor Regular).

> **Divergência resolvida:** vale a regra: a busca de colegas traz só colegas ativos (DEC-026 q1 e o contrato de `searchChatDirectory`), então a linha do colega inativo do CHAT 22.04 não se aplica, e o frame vale para os resultados ativos. O colega inativo aparece só na conversa 1 pra 1 que já existia com ele (CHAT 22.20, cenário 1.4).

## Cenários de usuário e testes *(obrigatório)*

### História de usuário 1 - Conversa 1 pra 1 com um colega (Prioridade: P1)

O colaborador procura um colega pelo nome e abre uma conversa privada com ele. O Chat mostra do colega só o nome, a foto, o cargo e a propriedade, sem telefone nem e-mail (DEC-003 q3).

**Por que esta prioridade**: é o uso mais comum e o que substitui o WhatsApp pessoal na comunicação interna, objetivo 1 da Visão do Produto.

**Teste independente**: com dois colaboradores ativos, um abre a conversa com o outro e a vê na lista de conversas; o colega passa a vê-la depois da primeira mensagem (SPEC-024).

**Cenários de aceite**:

1. **Dado** um colaborador ativo, **quando** ele busca um colega ativo pelo nome, **então** vê nome, foto, cargo e propriedade do colega, sem telefone nem e-mail (CHAT 22.04; sem resultado, CHAT 22.05).
2. **Dado** que os dois ainda não têm conversa, **quando** o colaborador abre a conversa com o colega, **então** é criada uma única conversa 1 pra 1 entre os dois, que passa a aparecer para o colega na primeira mensagem (SPEC-024). Como a conversa nova chega a quem recebe, por Solicitações, e o perfil restrito seguem a SPEC-023 (DEC-015).
3. **Dado** que já existe conversa 1 pra 1 entre os dois, **quando** um deles abre a conversa com o outro de novo, **então** o Chat abre a conversa existente, sem criar outra.
4. **Dado** um colega inativado, **quando** o colaborador o procura para iniciar conversa, **então** ele não aparece na busca de colegas, que traz só colegas ativos (DEC-026 q1; a linha do colega inativo do CHAT 22.04 não se aplica), e não há como iniciar conversa nova com ele (DEC-007 q2); a conversa que já existia mostra o colega como inativo, sem o campo de escrever (CHAT 22.20).
---

### História de usuário 2 - Canal geral e canal da propriedade automáticos (Prioridade: P1)

Todo colaborador ativo participa do canal geral, que é um só, e do canal da propriedade em que está lotado. A participação acompanha a lotação: quem é transferido sai do canal da propriedade antiga e entra no da nova na hora, e quem é inativado sai dos dois (DEC-003 q1 e DEC-007 q2). Não há canal automático por setor.

No canal geral, só quem tem a permissão de publicar escreve. Os demais leem e reagem, e o campo de escrever não aparece para eles (DEC-003 q2).

**Por que esta prioridade**: os canais automáticos são o canal de avisos da rede e não dependem de ninguém criar nada. Sem eles, o primeiro uso do Chat é uma lista vazia.

**Teste independente**: cadastrar um colaborador lotado numa propriedade e conferir que ele aparece no canal geral e no canal da propriedade; transferi-lo e conferir a troca de canal.

**Cenários de aceite**:

1. **Dado** um colaborador ativo lotado numa propriedade, **quando** ele abre o Chat, **então** vê o canal geral e o canal da sua propriedade na lista de conversas (CHAT 22.01; no primeiro acesso, CHAT 22.03).
2. **Dado** uma propriedade ativa, **quando** o primeiro colaborador é lotado nela, **então** ele vê o canal dessa propriedade, e os próximos lotados também (decisão de 2026-12-01, no PR #159).
3. **Dado** um colaborador transferido de propriedade, **quando** a transferência é concluída, **então** ele sai do canal da propriedade antiga e entra no da nova, sem ação manual.
4. **Dado** um colaborador inativado, **quando** a inativação é concluída, **então** ele sai do canal geral, do canal da propriedade e dos grupos, e as conversas 1 pra 1 continuam com o nome dele marcado "(inativo)" (CHAT 22.20).
5. **Dado** um colaborador reativado, **quando** a reativação é concluída, **então** ele volta ao canal geral e ao canal da propriedade em que estiver lotado.
6. **Dado** um colaborador sem a permissão de publicar no canal geral, **quando** ele abre o canal geral, **então** não vê o campo de escrever e lê as mensagens (CHAT 22.18). As reações são da SPEC-030.
7. **Dado** um colaborador com a permissão de publicar no canal geral, **quando** ele abre o canal geral, **então** vê o campo de escrever. O envio e a entrega são da SPEC-024.
8. **Dado** um colaborador lotado numa propriedade, **quando** ele abre o canal da propriedade, **então** vê o campo de escrever (decisão de 2026-12-01, no PR #159).

---

### História de usuário 3 - Grupos (Prioridade: P2)

Qualquer colaborador cria um grupo e escolhe os participantes. Quem cria é o dono: adiciona e remove participantes. Qualquer participante pode sair (DEC-003 q4). Adicionar uma pessoa com perfil restrito segue a SPEC-023 (DEC-015 q4).

**Por que esta prioridade**: grupos são o uso livre do dia a dia, como uma equipe de turno, mas o Chat já entrega valor com 1 pra 1 e canais automáticos.

**Teste independente**: criar um grupo com três colegas, remover um, e conferir que só os participantes atuais recebem as mensagens novas.

**Cenários de aceite**:

1. **Dado** um colaborador ativo, **quando** ele cria um grupo com nome e participantes, **então** o grupo aparece para todos os participantes, e ele fica como dono (CHAT 22.07 e 22.10; sem nome ou participante, CHAT 22.08).
2. **Dado** o dono do grupo, **quando** ele adiciona um colaborador ativo, **então** a pessoa passa a participar e recebe as mensagens novas (CHAT 22.23).
3. **Dado** o dono do grupo, **quando** ele remove um participante, **então** a pessoa deixa de participar do grupo e não o vê mais na lista, depois da confirmação do CHAT 22.15. O bloqueio do envio é da SPEC-024.
4. **Dado** um participante que não é o dono, **quando** ele tenta adicionar ou remover alguém, **então** a ação não está disponível (CHAT 22.12), e o servidor recusa a tentativa feita direto na API.
5. **Dado** qualquer participante, **quando** ele sai do grupo, **então** deixa de receber mensagens novas, e os demais veem o aviso de que ele saiu (CHAT 22.16 e 22.28).
6. **Dado** o dono do grupo, **quando** ele sai do grupo, **então** ele precisa escolher um participante para ser o novo dono antes de sair, e o grupo nunca fica sem dono enquanto tiver participantes (decisão da PO de 2026-11-26; CHAT 22.17).
7. **Dado** o dono de um grupo inativado, **quando** a inativação é concluída, **então** o participante mais antigo do grupo vira o dono.

---

### História de usuário 4 - Canais manuais com participantes selecionados (Prioridade: P3)

Quem tem a permissão de criar canais cria um canal e escolhe os participantes (DEC-003 q4). Na lista de conversas, um canal aparece de forma diferente de um grupo.

**Por que esta prioridade**: os canais manuais servem a comunicações dirigidas, como os gerentes regionais, e dependem de configurar permissões. Os canais automáticos já cobrem o principal.

**Teste independente**: com um perfil que tem a permissão, criar um canal com participantes selecionados e conferir quem o vê; com um perfil sem a permissão, conferir que a criação não está disponível.

**Cenários de aceite**:

1. **Dado** um colaborador com a permissão de criar canais, **quando** ele cria um canal com nome e participantes, **então** o canal aparece para os participantes escolhidos (CHAT 22.09).
2. **Dado** um colaborador sem a permissão, **quando** ele abre a criação de conversa, **então** a opção de criar canal não aparece (CHAT 22.06), e o servidor recusa a tentativa feita direto na API.
3. **Dado** um canal manual, **quando** um participante tenta escrever, **então** só escreve se quem gerencia o canal o tiver liberado para publicar; os demais leem, como no canal geral (decisão da PO de 2026-11-26; CHAT 22.13, 22.24 e 22.25). As reações são da SPEC-030.
4. **Dado** um participante de canal manual, **quando** ele sai, **então** deixa de receber as mensagens do canal (CHAT 22.26).
5. **Dado** o canal geral ou o canal da propriedade, **quando** o colaborador procura sair, **então** a opção não existe, porque esses canais acompanham a lotação (decisão da PO de 2026-11-26; CHAT 22.14). Silenciar é da SPEC-028.
6. **Dado** o dono de um canal manual, **quando** ele sai, **então** precisa escolher o novo dono antes de sair (decisão de 2026-12-01, no PR #159; CHAT 22.27).

---

### Casos de borda

- Colaborador sem lotação em propriedade: participa só do canal geral.
- Propriedade inativada: o canal dela fica só leitura, com o histórico preservado e sem participantes nem mensagens novas (decisão da PO de 2026-11-26; CHAT 22.19).
- Grupo em que todos saíram: deixa de aparecer para todos, e o histórico segue o prazo da DEC-007 q1.
- Tentativa de abrir conversa 1 pra 1 consigo mesmo: não está disponível.
- Colaborador inativado que é dono de grupo: o participante mais antigo vira o dono (cenário 7 da história 3).
- Nome de grupo ou canal repetido: é permitido, porque a conversa é identificada pelos participantes, e não pelo nome.

## Requisitos *(obrigatório)*

### Requisitos funcionais

- **FR-001**: O sistema DEVE permitir que qualquer colaborador ativo inicie conversa 1 pra 1 com qualquer outro colaborador ativo, salvo o bloqueio de perfil restrito da SPEC-023 (DEC-003 q3 e DEC-015 q1).
- **FR-002**: O sistema DEVE manter no máximo uma conversa 1 pra 1 por par de colaboradores.
- **FR-003**: O Chat DEVE exibir do colega só nome, foto, cargo e propriedade, sem telefone nem e-mail (DEC-003 q3).
- **FR-004**: O sistema DEVE manter um único canal geral, com todos os colaboradores ativos (DEC-003 q1 e q2).
- **FR-005**: O sistema DEVE manter um canal por propriedade ativa, com os colaboradores lotados nela, e atualizar a participação na hora em transferências, inativações e reativações (DEC-003 q1 e DEC-007 q2).
- **FR-006**: O sistema NÃO DEVE criar canal automático por setor (DEC-003 q1).
- **FR-007**: O sistema DEVE permitir publicar no canal geral só a quem tem a permissão própria para isso; os demais leem e reagem (DEC-003 q2).
- **FR-007a**: No canal da propriedade, todos os participantes publicam (decisão de 2026-12-01, no PR #159).
- **FR-008**: O sistema DEVE permitir que qualquer colaborador ativo crie grupo, ficando como dono, e que só o dono adicione e remova participantes (DEC-003 q4).
- **FR-009**: O sistema DEVE permitir que qualquer participante saia de um grupo.
- **FR-010**: O sistema DEVE permitir criar canal manual só a quem tem a permissão própria (DEC-003 q4); no canal manual, só publica quem foi liberado por quem gerencia o canal, e qualquer participante pode sair.
- **FR-010a**: O sistema NÃO DEVE permitir sair do canal geral nem do canal da propriedade.
- **FR-010b**: O dono DEVE escolher o novo dono antes de sair do grupo ou do canal manual; na inativação do dono, o participante mais antigo vira o dono. Quem tem a permissão de gerenciar canais gerencia qualquer canal manual (decisão de 2026-12-01, no PR #159).
- **FR-011**: O sistema DEVE retirar o colaborador inativado de todos os grupos e canais, manter as conversas 1 pra 1 com o nome marcado "(inativo)" e impedir conversa nova com ele (DEC-007 q2).
- **FR-012**: O servidor DEVE aplicar todas as regras de participação e de permissão desta spec, inclusive em chamadas feitas direto na API (constituição, princípios IV e VIII).
- **FR-013**: O sistema DEVE registrar no histórico funcional a criação de grupos e canais e as entradas, saídas e remoções de participantes, conforme o [ADR-029 — Histórico funcional separado da auditoria](../../docs/02-arquitetura/adrs/ADR-029-historico-funcional-separado-da-auditoria.md).

### Entidades principais

- **Conversa**: o espaço onde as mensagens são trocadas. Tem um tipo: 1 pra 1, grupo ou canal.
- **Participante**: o vínculo entre um colaborador e uma conversa, com o papel (dono ou participante), a data de entrada e, quando houver, a data de saída.
- **Canal**: conversa de tipo canal, automática (geral ou da propriedade) ou manual. O canal da propriedade aponta para a propriedade da Estrutura Organizacional.
- **Colaborador**: vem do Serviço de Usuários, com nome, foto, cargo, propriedade e situação; o Chat não guarda telefone nem e-mail.

## Critérios de sucesso *(obrigatório)*

### Resultados mensuráveis

- **SC-001**: Um colaborador abre uma conversa 1 pra 1 com um colega em menos de 30 segundos, a partir da lista de conversas.
- **SC-002**: Depois de uma transferência ou inativação, a participação nos canais automáticos está atualizada antes do próximo acesso do colaborador.
- **SC-003**: Nenhuma tela do Chat mostra telefone ou e-mail de colaborador.
- **SC-004**: Pelo menos 75% dos colaboradores elegíveis ficam ativos mensalmente no Chat até o sexto mês após a disponibilização, conforme o objetivo 1 da [Visão do Produto do SURA](../../docs/01-produto/visao-e-estrategia/visao-do-produto.md).

## Premissas

- A DEC-003, a DEC-007 q2 e a DEC-017 q2 e q3 estão no [ADR-042 — Canais automáticos e participação nas conversas do Chat](../../docs/02-arquitetura/adrs/ADR-042-canais-automaticos-e-participacao-no-chat.md), nesta branch. O ADR da DEC-015 fica com a SPEC-023.
- O bloqueio para colega com perfil restrito é da SPEC-023 (DEC-015).
- Lotação, transferência e inativação são lidas do Serviço de Usuários, e propriedades da Estrutura Organizacional; o Chat não altera esses dados.
- O envio e o recebimento das mensagens ficam na [SPEC-024](../024-mensagens-em-tempo-real/spec.md); esta spec trata de quem participa de cada conversa.
- Os nomes das permissões (publicar no canal geral, criar canal, gerenciar canal) ficam no `plan.md`, seguindo o padrão das matrizes de permissões do acervo.
- Não há limite de participantes por grupo definido; se o plano precisar de um, ele vira pergunta ao PO.
- Fora desta spec: perfil restrito e Solicitações (SPEC-023) e criptografia ponta a ponta, que está fora do MVP no quadro.
- Pela DEC-036, a busca na lista de conversas (CHAT 22.01 e 22.21) fica com a [SPEC-033](../033-busca-no-historico/spec.md), e o aviso de propriedade inativada na conversa (CHAT 22.19) fica com a [SPEC-026](../026-historico-de-mensagens/spec.md).
