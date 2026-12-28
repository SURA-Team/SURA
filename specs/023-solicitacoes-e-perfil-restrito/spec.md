# Especificação da funcionalidade: Solicitações de conversa e perfil restrito

**Branch da spec**: `feat/SPEC-023-solicitacoes-e-perfil-restrito`

**Tarefa no Suricato**: SPEC-023 — Solicitações de conversa e perfil restrito

**Criada em**: 2026-11-24

**Entrada**: descrição de quem pediu: "Conversas novas entram em Solicitações, com aceitar, excluir e arquivar, busca e filtro por tipo de propriedade. Pessoas com perfil restrito, como as do RH, só recebem conversa nova de quem tem permissão. Decisões DEC-015 e DEC-003 q3."

**Módulo**: Chat (sigla `CHAT`, conforme a DEC-009).

## Referências do acervo

- [Decisões do Suricato](https://suricatotask.lovable.app/decisoes):
  - **DEC-015** — perfil restrito e solicitações de conversa (q1 a q7). É a fonte das regras desta spec.
  - **DEC-121 q1** — a regra da DEC-015 q4 vale também para o canal manual ([ADR-064](../../docs/02-arquitetura/adrs/ADR-064-perfil-restrito-no-canal-manual.md)).
  - **DEC-003 q3** — quem inicia conversa com quem, ajustada pela DEC-015.
  - **DEC-006 q1 e q2** — leitura e push, ajustados pela DEC-015 q6 enquanto a conversa está em Solicitações.
  - **DEC-007 q1** — prazo de guarda das mensagens, que vale também para as solicitações excluídas.
- [SPEC-022 — Conversas: 1 pra 1, grupos e canais](../022-conversas/spec.md): esta spec acrescenta Solicitações e o perfil restrito à conversa 1 pra 1 e aos grupos.
- [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../docs/02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md) e [FEAT-USER-010 — Vínculo de permissões ao perfil](../../docs/03-modulos/usuarios/features/feat-user-010-vinculo-de-permissoes-ao-perfil.md): o perfil restrito e a autorização para falar com ele são permissões vinculadas ao perfil de acesso em Vínculos → Perfis.
- [FEAT-ORG-002 — Vínculo de setores ao tipo de propriedade](../../docs/03-modulos/estrutura-organizacional/features/feat-org-002-vinculo-de-setores-a-propriedade.md): os tipos de propriedade são Sede e Hotel, usados no filtro de Solicitações (DEC-015 q7).

### Problema

Quem atende muita gente, como o RH, recebe mensagens de toda a operação (recepção, copa e outros), o que polui a caixa de entrada e pula o processo certo: o colaborador fala com o gerente, e o gerente fala com o RH. Bloquear a conversa entre todos cortaria a comunicação entre a Sede e os hotéis. A solução combina duas coisas: toda conversa nova chega primeiro em Solicitações, e algumas pessoas têm perfil restrito, que só recebe conversa nova de quem tem permissão.

## Dependências entre specs

Specs ainda sem merge na `dev` que este `spec.md` declara como base (Premissas e história 5):

- SPEC-025 — Status de entrega e leitura: os status de entrega e leitura, inclusive o "lida" depois de aceitar (cenário 5 da história 5) e o texto "e ele passa a ver quando você leu" do CHAT 23.07 (confirmar na trilha de specs).
- SPEC-028 — Notificações: a regra geral de notificação, o push da primeira mensagem (redação do CHAT 28.03) e os contadores de não lidas da lista principal (CHAT 23.01) (confirmar na trilha de specs).

A SPEC-022 — Conversas, base da conversa 1 pra 1, dos grupos e da regra de inativação, já está na `dev` e não entra aqui.

## Telas e frames do Figma

Frames da página SPEC 023 — SOLICITAÇÕES E PERFIL RESTRITO, seção Mobile, do arquivo WIREFRAME ([página](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2887-4593)). Os frames trazem os textos e os estados de cada tela; esta spec não copia propriedades visuais.

| Tela | Frames | Estados que se aplicam | Depende de |
| --- | --- | --- | --- |
| Solicitações | [CHAT 23.01 · Lista principal com indicação de solicitações](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2892-4590), [CHAT 23.02 · Preenchida](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2892-4715), [CHAT 23.03 · Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2892-4837), [CHAT 23.04 · Vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2892-4943), [CHAT 23.05 · Busca e filtro aplicados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2892-4997), [CHAT 23.06 · Sem resultados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2892-5121) | Carregamento, vazio ("Nenhuma solicitação"), preenchido (nome, foto, cargo, propriedade e trecho da primeira mensagem), busca e filtro Sede ou Hotel, nenhum resultado com a opção de limpar; na lista principal, a indicação de quantas solicitações há, sem misturá-las às conversas | SPEC-028 (confirmar na trilha) |
| Solicitação aberta | [CHAT 23.07 · Aceitar, arquivar ou excluir](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2892-5279), [CHAT 23.08 · Confirmação de excluir](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2892-5332), [CHAT 23.09 · Confirmação de arquivar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2892-5353), [CHAT 23.10 · Solicitação aceita](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2892-5409) | Preenchido, confirmação (antes de excluir e de arquivar), sucesso | SPEC-025 (confirmar na trilha) |
| Solicitações arquivadas | [CHAT 23.11 · Preenchida](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2893-5019), [CHAT 23.12 · Vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2893-5135), [CHAT 23.13 · Remetente inativo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2893-5230) | Preenchido (sem contador de notificação), vazio, remetente inativo (nome marcado "(inativo)", sem resposta possível) | — |
| Perfil restrito | [CHAT 23.14 · Busca de colega com pessoa restrita](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2893-5272), [CHAT 23.15 · Conversa com pessoa restrita, sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2893-5372), [CHAT 23.16 · Só leitura, lado de quem não tem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2893-5455), [CHAT 23.17 · Só leitura, lado da pessoa restrita](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2893-5560), [CHAT 23.18 · Continuação autorizada](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2893-5647), [CHAT 23.19 · Adicionar participante, pessoa restrita não aparece](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2893-5685) | Sem permissão (campo de escrever indisponível, com aviso de que a pessoa recebe mensagens pela liderança), só leitura (DEC-015 q5), sucesso (continuação autorizada) | — |
| Estados gerais | [CHAT 23.20 · Solicitações sem conexão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2893-5753), [CHAT 23.21 · Solicitações com erro ao carregar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2893-5872) | Offline (aceitar, arquivar e excluir bloqueados até reconectar), erro (tentar de novo) | — |

Componentes do Design System: Avatar e Button. Componentes do Chat, ainda no arquivo de wireframe: `Chat / Cabeçalho da conversa`, `Chat / Linha de conversa`, `Chat / Balão de mensagem`, `Chat / Campo de escrever`, `Chat / Ícone de conversa` e os ícones `ic/…` (Phosphor Regular).

## Cenários de usuário e testes *(obrigatório)*

### História de usuário 1 - Conversa nova chega em Solicitações (Prioridade: P1)

Quando alguém com quem a pessoa nunca conversou envia a primeira mensagem 1 pra 1, a conversa não entra na lista principal: vai para Solicitações. Quem recebe aceita, exclui ou arquiva (DEC-015 q3). Grupos e canais entram direto na lista.

**Por que esta prioridade**: é o que mantém a lista principal organizada para todo mundo, e não só para os perfis restritos.

**Teste independente**: um colaborador envia a primeira mensagem a um colega; o colega vê a conversa em Solicitações, aceita e passa a vê-la na lista principal.

**Cenários de aceite**:

1. **Dado** dois colaboradores sem conversa 1 pra 1 aceita entre eles, **quando** um envia a primeira mensagem ao outro, **então** a conversa aparece em Solicitações para quem recebe, e não na lista principal dele (CHAT 23.01 e 23.02).
2. **Dado** uma solicitação, **quando** quem recebe toca em aceitar, **então** a conversa passa para a lista principal e fica lá, e as próximas mensagens dessa pessoa entram direto (CHAT 23.07 e 23.10).
3. **Dado** uma solicitação, **quando** quem recebe toca em excluir, **então** a conversa some da caixa de quem recebe, quem enviou não é avisado, e a mensagem continua guardada pelo prazo da DEC-007 q1 (confirmação no CHAT 23.08).
4. **Dado** uma solicitação excluída, **quando** a mesma pessoa envia uma mensagem nova, **então** ela volta a cair em Solicitações.
5. **Dado** uma solicitação, **quando** quem recebe toca em arquivar, **então** a conversa vai para Solicitações Arquivadas, e as mensagens futuras dessa pessoa vão para lá, sem notificação (CHAT 23.09 e 23.11).
6. **Dado** que o colaborador foi adicionado a um grupo ou participa de um canal, **quando** há mensagem nova, **então** o grupo ou canal está na lista principal, sem passar por Solicitações.

---

### História de usuário 2 - Perfil restrito só recebe conversa de quem tem permissão (Prioridade: P1)

Algumas pessoas, como as do RH, têm perfil restrito. Elas só recebem conversa nova de quem tem a permissão para conversar com perfis restritos, como Gerente Operacional, Gerente Regional e Diretoria. Ninguém é autorizado de forma automática, nem quem está lotado na Sede (DEC-015 q1 e q2). Quem tem a permissão ainda passa por Solicitações (DEC-015 q3).

**Por que esta prioridade**: foi o pedido do RH e é o motivo desta spec.

**Teste independente**: com um perfil marcado como restrito e outro com a permissão, conferir que só o segundo consegue enviar a primeira mensagem à pessoa restrita.

**Cenários de aceite**:

1. **Dado** um colaborador sem a permissão, **quando** ele procura uma pessoa com perfil restrito, **então** a encontra na busca, mas não consegue enviar mensagem, e vê um aviso de que a pessoa recebe mensagens pela liderança (CHAT 23.14 e 23.15).
2. **Dado** um colaborador sem a permissão, **quando** ele tenta enviar mensagem à pessoa restrita direto na API, **então** o servidor recusa.
3. **Dado** um colaborador com a permissão, **quando** ele envia a primeira mensagem à pessoa restrita, **então** a conversa chega em Solicitações para ela.
4. **Dado** um colaborador lotado na Sede sem a permissão, **quando** ele tenta enviar mensagem à pessoa restrita, **então** é bloqueado como qualquer outro sem a permissão.
5. **Dado** uma pessoa com perfil restrito, **quando** ela inicia conversa com qualquer colaborador, **então** a conversa é criada, e o outro lado responde normalmente.
6. **Dado** que o admin retira a permissão de um perfil, **quando** um colaborador desse perfil tenta iniciar conversa nova com a pessoa restrita, **então** é bloqueado a partir da requisição seguinte.

---

### História de usuário 3 - Encontrar solicitações (Prioridade: P2)

Em Solicitações, a pessoa encontra quem escreveu por uma barra de busca e por um filtro pelo tipo de propriedade de quem enviou: Sede ou Hotel (DEC-015 q7).

**Por que esta prioridade**: quem recebe muitas solicitações, como o RH, precisa achar a que importa; para os demais, a lista curta basta.

**Teste independente**: com solicitações de pessoas da Sede e de hotéis, filtrar por Hotel e buscar por nome.

**Cenários de aceite**:

1. **Dado** solicitações de pessoas da Sede e de hotéis, **quando** a pessoa filtra por Sede, **então** vê só as solicitações de quem está lotado numa propriedade do tipo Sede (CHAT 23.05).
2. **Dado** a aba Solicitações, **quando** a pessoa busca por parte do nome de quem enviou, **então** vê só as solicitações que correspondem.
3. **Dado** busca e filtro combinados, **quando** não há resultado, **então** a lista mostra o estado vazio, com a opção de limpar a busca e o filtro (CHAT 23.06).

---

### História de usuário 4 - Perfil restrito em grupos e conversas que já existiam (Prioridade: P2)

Só quem tem a permissão pode adicionar uma pessoa com perfil restrito a um grupo, para que ninguém contorne o bloqueio criando um grupo (DEC-015 q4). A mesma regra vale para o canal manual (DEC-121 q1, [ADR-064](../../docs/02-arquitetura/adrs/ADR-064-perfil-restrito-no-canal-manual.md)). Quando uma pessoa passa a ter perfil restrito, as conversas 1 pra 1 que ela já tinha com quem não tem a permissão ficam só leitura para o outro lado, até que ela autorize a continuação (DEC-015 q5).

**Por que esta prioridade**: fecha as brechas do bloqueio; sem isso, a regra da história 2 é contornada no primeiro dia.

**Teste independente**: tentar adicionar a pessoa restrita a um grupo e a um canal manual, com e sem a permissão; marcar um perfil como restrito e conferir as conversas antigas.

**Cenários de aceite**:

1. **Dado** o dono de um grupo sem a permissão, **quando** ele tenta adicionar uma pessoa com perfil restrito, **então** a pessoa não aparece como opção (CHAT 23.19), e o servidor recusa a tentativa feita direto na API.
2. **Dado** o dono de um grupo com a permissão, **quando** ele adiciona a pessoa restrita, **então** ela entra no grupo.
3. **Dado** uma conversa 1 pra 1 entre A e B, **quando** o perfil de B passa a ser restrito e A não tem a permissão, **então** A continua vendo o histórico, mas não consegue enviar mensagem (CHAT 23.16).
4. **Dado** essa conversa só leitura, **quando** B autoriza a continuação, **então** A volta a enviar mensagens nela (CHAT 23.17 e 23.18).
5. **Dado** essa conversa só leitura, **quando** B envia uma mensagem a A, **então** escrever já conta como autorizar a continuação, e A volta a enviar mensagens, como diz a DEC-015 q1 para a conversa iniciada pela pessoa restrita (decisão da PO de 2026-11-26).
6. **Dado** uma solicitação de quem tem a permissão, aceita pela pessoa restrita sem responder, **quando** quem enviou perde a permissão, **então** continua enviando mensagens nessa conversa, porque aceitar também conta como autorizar a continuação (decisão da PO de 2026-12-04).
7. **Dado** quem cria ou gerencia um canal manual sem a permissão, **quando** tenta criar o canal com uma pessoa de perfil restrito ou adicioná-la, **então** a pessoa não aparece como opção, e o servidor recusa a tentativa feita direto na API (DEC-121 q1).
8. **Dado** quem cria ou gerencia um canal manual com a permissão, **quando** inclui a pessoa restrita, **então** ela entra no canal (DEC-121 q1).

---

### História de usuário 5 - Notificação e leitura enquanto está em Solicitações (Prioridade: P3)

Enquanto a conversa está em Solicitações, quem recebe tem um push só na primeira mensagem, com o título "Nova solicitação de conversa" e o texto "X quer conversar com você", sem o texto da mensagem (redação do CHAT 28.03, na SPEC-028). As mensagens seguintes não notificam até a conversa ser aceita. Quem envia vê só "entregue", e a leitura aparece depois de aceita (DEC-015 q6).

**Por que esta prioridade**: reduz o incômodo, mas Solicitações já funciona sem isso, com a regra geral da SPEC-028.

**Teste independente**: enviar três mensagens a um colega sem conversa aceita e conferir um push só e o status "entregue".

**Cenários de aceite**:

1. **Dado** uma solicitação nova, **quando** chega a primeira mensagem, **então** quem recebe tem um push com o nome de quem enviou, sem o texto.
2. **Dado** uma solicitação ainda não aceita, **quando** chegam mais mensagens, **então** não há novo push.
3. **Dado** uma solicitação arquivada, **quando** chegam mensagens, **então** não há push nem contador de não lidas fora de Solicitações Arquivadas.
4. **Dado** que quem recebe abriu a solicitação sem aceitar, **quando** quem enviou olha a mensagem, **então** vê "entregue", e não "lida".
5. **Dado** que a solicitação foi aceita, **quando** quem recebe lê as mensagens, **então** quem enviou passa a ver "lida", conforme a SPEC-025.

---

### Casos de borda

- Os dois colaboradores enviam a primeira mensagem um ao outro ao mesmo tempo: existe uma só conversa (SPEC-022, FR-002), e ela fica aceita para os dois, porque cada um iniciou.
- Pessoa restrita que também tem a permissão de conversar com perfis restritos: as duas permissões valem, e ela pode iniciar e receber conversa de outros restritos.
- Pessoa que passa a ser restrita e já participa de um canal manual: continua nele (ADR-064, item 4). Os canais automáticos não mudam (ADR-064, item 3).
- Pessoa restrita que deixa de ser restrita: as conversas só leitura voltam a aceitar mensagens do outro lado.
- Quem enviou é inativado com a solicitação pendente: a solicitação continua visível, com o nome marcado "(inativo)", sem resposta possível (DEC-007 q2; CHAT 23.13).
- Solicitações Arquivadas: a pessoa pode aceitar ou excluir a conversa, como em Solicitações; aceitar leva a conversa à lista principal e desfaz o arquivamento daquele remetente (decisão da PO de 2026-11-26; CHAT 23.11).

## Requisitos *(obrigatório)*

### Requisitos funcionais

- **FR-001**: O sistema DEVE colocar em Solicitações a conversa 1 pra 1 nova com quem a pessoa não tem conversa aceita, inclusive quando quem envia tem a permissão para perfis restritos (DEC-015 q3).
- **FR-002**: O sistema NÃO DEVE colocar grupos e canais em Solicitações (DEC-015 q3).
- **FR-003**: Quem recebe DEVE poder aceitar, excluir ou arquivar uma solicitação, com os efeitos da DEC-015 q3.
- **FR-004**: Excluir uma solicitação DEVE retirá-la só da caixa de quem recebe, sem avisar quem enviou e sem apagar a mensagem, que segue a DEC-007 q1.
- **FR-005**: Arquivar DEVE mandar as mensagens futuras de quem enviou para Solicitações Arquivadas, sem notificação.
- **FR-006**: O sistema DEVE registrar duas permissões novas, vinculadas a perfis de acesso: uma que marca o perfil como restrito no Chat e outra que permite conversar com perfis restritos (DEC-015 q2).
- **FR-007**: O servidor DEVE recusar conversa nova com uma pessoa de perfil restrito vinda de quem não tem a permissão, sem nenhuma autorização automática por lotação (DEC-015 q1 e q2).
- **FR-008**: A pessoa de perfil restrito DEVE poder iniciar conversa com qualquer colaborador ativo (DEC-015 q1).
- **FR-009**: O servidor DEVE permitir adicionar uma pessoa de perfil restrito a um grupo ou a um canal manual, na criação ou depois, só a quem tem a permissão (DEC-015 q4; DEC-121 q1).
- **FR-010**: Quando uma pessoa passa a ter perfil restrito, o sistema DEVE deixar só leitura, para quem não tem a permissão, as conversas 1 pra 1 que já existiam, até a pessoa restrita autorizar a continuação (DEC-015 q5). Escrever na conversa ou aceitar a solicitação, com o perfil restrito, também conta como autorizar (decisões da PO de 2026-11-26 e de 2026-12-04).
- **FR-011**: Solicitações DEVE ter busca pelo nome de quem enviou e filtro pelo tipo de propriedade da lotação de quem enviou, com os valores Sede e Hotel (DEC-015 q7).
- **FR-012**: Enquanto a conversa está em Solicitações, o sistema DEVE enviar um push só, sem o texto, e mostrar a quem enviou só "entregue" (DEC-015 q6).
- **FR-013**: A mudança das permissões DEVE valer na requisição seguinte, como as demais permissões do perfil ([FEAT-USER-010](../../docs/03-modulos/usuarios/features/feat-user-010-vinculo-de-permissoes-ao-perfil.md)).

### Entidades principais

- **Solicitação**: estado da conversa 1 pra 1 para quem recebe: pendente, aceita, excluída ou arquivada. O estado é de quem recebe; para quem enviou, a conversa existe normalmente.
- **Remetente arquivado**: o registro de que a pessoa arquivou as conversas de um remetente, para mandar as próximas a Solicitações Arquivadas.
- **Autorização de continuação**: o registro de que a pessoa restrita liberou o outro lado a escrever na conversa, explicitamente, ao escrever ou ao aceitar a solicitação.
- **Permissões do perfil restrito**: as duas permissões da FR-006, registradas pelo Serviço de Chat e vinculadas pelos perfis de acesso.

## Critérios de sucesso *(obrigatório)*

### Resultados mensuráveis

- **SC-001**: Nenhuma conversa nova de quem não tem a permissão chega a uma pessoa de perfil restrito, verificado nos testes de contrato e de integração.
- **SC-002**: Uma pessoa encontra uma solicitação específica, entre 50, em menos de 15 segundos com a busca ou o filtro.
- **SC-003**: Uma conversa nova gera no máximo um push para quem recebe até ser aceita.
- **SC-004**: Um mês depois da entrada no ar, as pessoas de perfil restrito relatam menos mensagens fora do processo do que antes, em consulta feita pelo RH.

## Premissas

- A DEC-015 é de mão única e precisa de ADR antes do código (DEC-001, ADR-032 e princípio IV da constituição).
- Os nomes das permissões ficam no `plan.md`, seguindo o padrão das matrizes de permissões do acervo, e são vinculados aos perfis pelo admin em Vínculos → Perfis.
- O tipo de propriedade de quem enviou vem da lotação no Serviço de Usuários e da propriedade na Estrutura Organizacional.
- A conversa 1 pra 1, os grupos e a regra de inativação são os da SPEC-022; a notificação geral é a da SPEC-028; os status de entrega e leitura, os da SPEC-025.
