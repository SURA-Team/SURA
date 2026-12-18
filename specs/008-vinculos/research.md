# Pesquisa: Vínculos — setores do tipo, cargos do setor e cargo superior

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-04, revista em 2026-12-07 (DEC-045: D5, D6 e D13 revistas; D14 e D15 novas) e em 2026-12-09 (revisão dos frames: D5, D6, D8, D12, D13 e D14 revistas; D15 sai)

Decisões técnicas da SPEC-008, tomadas depois de conferir o código da branch (merge da `dev` de 2026-12-04, com a SPEC-020 e a SPEC-021) contra a spec, o [Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) e os frames revisados do Figma (arquivo WIREFRAME, página REVIEW TELAS, seção VÍNCULOS → Mobile, conferidos pelo MCP do Figma em 2026-12-04). Cada decisão traz o que foi escolhido, o motivo e as alternativas descartadas. Os caminhos de código são relativos a `apps/mobile/src/`.

## Situação encontrada

**Aplicativo**: as telas de Vínculos existem desde a TASK-ORG-018, em `app/links/`, com os módulos de `features/links/`:

| Tela | Arquivo | Já faz | Falta para a spec |
| --- | --- | --- | --- |
| Propriedades — tipo | `app/links/properties/index.jsx` | Sede e Hotéis, "N setores", "Pode editar" ou "Só consulta", carregando, erro e sem permissão | Nada além da conferência com o VINC 03.1; a quantidade de propriedades continua fora (FR-017) |
| Propriedades — setores do tipo | `app/links/properties/[type].jsx` | Lista completa com `If-Match`, aviso de alcance antes de gravar, nenhum setor não enviado, 412 com "Esta lista foi alterada", bloqueio com as propriedades, só consulta | Barra fixa com "Salvar alterações (N)" (D2), textos revisados (D3), **Limpar seleção** (D4), "+ Adicionar setor" no fim da lista (D5), volta do cadastro com o setor marcado (D6), bloqueio sem convites (D8) |
| Setores — lista | `app/links/sectors/index.jsx` | Busca, **Filtros**, paginação, vazio, sem resultados com **Limpar busca**, erro, sem permissão | **Adicionar setor** na barra fixa (D9) |
| Setores — cargos do setor | `app/links/sectors/[id].jsx` | Lista completa com `If-Match`, lista vazia aceita, 412, bloqueio por cargo, setor inativo, só consulta | Barra fixa (D2), textos (D3), "+ Adicionar cargo" no fim da lista (D5), volta com o cargo marcado (D6), bloqueio sem convites (D8) |
| Cargos — lista | `app/links/job-titles/index.jsx` | Busca, filtro de situação, paginação, card com cargo superior e perfis, estados | **Adicionar cargo** na barra fixa (D9) |
| Cargos — cargo superior | `app/links/job-titles/[id].jsx` | Seletor sem o próprio cargo e os de baixo (DEC-014), "Sem cargo superior", gravação só do cargo superior, recusas no campo; bloco de perfis com gravação própria | Título, subtítulo e bloco "Árvore de cargos" do VINC 05.2, barra fixa com "Salvar alterações (1)", erro que mantém a escolha e desabilita o salvar (D7) |

Os mocks de cliente (`services/sectors/sectors-service.mock.js` e `services/mocks/`) já devolvem 412, 428, `SECTOR_HAS_LINKED_USERS`, `JOB_TITLE_HAS_LINKED_USERS` e `SECTOR_ALREADY_INACTIVE`, mas ainda tratam convites pendentes como impedimento, contra o contrato vigente (D8).

**Contrato e backend**: as sete operações da spec existem no contrato. `getPropertyTypeSectors`, `getSectorJobTitles`, `getJobTitle` e `updateJobTitleParent` estão `IMPLEMENTADO`. `replacePropertyTypeSectors` e `replaceSectorJobTitles` estão `AJUSTE_APROVADO`, porque o `org-api` ainda bloqueia por convites e não devolve `details.effects` nem o 503 da TASK-DOC-066; esse ajuste é da SPEC-010 (D1). `listJobTitles` está `AJUSTE_APROVADO` só por `status=all` (SPEC-007), que Vínculos não usa.

**Frames revisados** (conferidos em 2026-12-04):

- VINC 03.2: o "+ Adicionar setor" é um botão de contorno no fim da lista, dentro do bloco; a barra fixa tem **Cancelar** (texto) e **Salvar alterações (2)**; não há **Limpar seleção**.
- VINC 14: **Esta troca vale para todo o tipo** / "Os setores marcados passam a valer nas 8 propriedades do tipo Hotéis.", com **Salvar troca** e **Voltar**.
- VINC 10.1: **Sim, descartar** e **Continuar editando**.
- VINC 11.1: aviso "Esta lista foi alterada" acima do bloco e **Recarregar e revisar** na barra fixa.
- VINC 12.1 e 12.2: o texto ainda cita convites como impedimento ("Transfira as pessoas e cancele o convite antes de retirar") e o 12.1 não lista as propriedades.
- VINC 05.2: "Cargo superior — Analista Financeiro", "Defina quem fica acima deste cargo.", bloco "Árvore de cargos" com o seletor "Cargo superior" e a ajuda "Quem fica acima deste cargo na árvore de cargos.", barra fixa com **Salvar alterações (1)**; não tem o bloco de perfis.
- VINC 13.1: o cargo escolhido continua no campo, com a mensagem abaixo e **Salvar alterações (1)** desabilitado.

## Decisões

### D1. Sem mudança de contrato nem de backend

**Decisão**: a spec é entregue só no aplicativo. As operações consumidas são as do contrato vigente: `getPropertyTypeSectors`, `replacePropertyTypeSectors`, `listSectors`, `getSectorJobTitles`, `replaceSectorJobTitles`, `listJobTitles` (com `descendantOf`), `getJobTitle` e `updateJobTitleParent`, além de `getJobTitleRoles` e `replaceJobTitleRoles` do contrato de Usuários no bloco de perfis que continua (D7). Nenhum `x-sura-status` muda nesta spec: as duas substituições passam a `IMPLEMENTADO` com a SPEC-010.

**Motivo**: a premissa da spec ("não há mudança de contrato nem de backend prevista") se confirma: todos os dados das telas, as recusas e o controle otimista já estão no contrato. O que falta no `org-api` para os bloqueios (convites que não impedem, cancelamento, 503 com o Serviço de Usuários indisponível) é exatamente o escopo da SPEC-010 (FR-004 a FR-006 dela).

**Consequência**: os cenários 7 da história 1 e 5 da história 2 são verificados no modo de mock até o merge da SPEC-010, e no modo API depois dele (ADR-021).

**Alternativas descartadas**: implementar o ajuste das substituições no `org-api` nesta spec (duplicaria a SPEC-010 e o mesmo código em dois PRs).

### D2. Barra de ação fixa com "Salvar alterações (N)"

**Decisão**: `features/links/components/SelectionActions` passa a ser a barra fixa no rodapé da tela, fora do `ScrollView`, no mesmo padrão de `app/properties/index.jsx` (`actionBar`), e fica com:

- **Cancelar** como botão de texto (`BUTTON_STYLES.CLEAR`), à esquerda;
- o botão principal com **Salvar alterações (N)**, em que N é a quantidade de mudanças em relação à lista carregada; com N = 0, o rótulo fica **Salvar alterações** e o botão fica desabilitado (FR-003 e caso de borda);
- "Enviando…" e bloqueio durante a gravação, como hoje (seção 5.2 da Especificação de UX/UI — Vínculos);
- **Recarregar e revisar** no lugar do salvar depois do 412 (D3).

N vem de uma função pura nova em `features/links/link-messages.js`, `countSelectionChanges(savedIds, selectedIds)`: o tamanho da diferença simétrica entre as duas seleções (cada item marcado ou desmarcado conta 1; marcar e desmarcar de novo o mesmo item volta a 0). No cargo superior, N é 1 quando a escolha difere da gravada e 0 quando não difere. A barra só aparece para quem tem a permissão de edição da tela (FR-013).

**Motivo**: os frames VINC 03.2, 04.2, 05.2 e 11.1 desenham a barra fixa e o contador no botão; a regra "quantidade de mudanças em relação à lista carregada" é a do FR-003. A diferença simétrica é a única contagem que dá 0 quando a seleção volta à original, o que mantém o salvar desabilitado sem mudanças.

**Alternativas descartadas**: contar toques (daria N > 0 sem mudança real); componente novo separado do `SelectionActions` (duas barras para o mesmo papel; o componente só é usado em Vínculos).

### D3. Textos dos botões e dos avisos revisados

**Decisão**: o código segue os cenários de aceite da spec, que adotaram os rótulos dos frames revisados, e centraliza os textos em `features/links/link-dialogs.js` e `link-messages.js`:

| Onde | Hoje | Passa a |
| --- | --- | --- |
| Descartar alterações (VINC 10.1 e 10.2) | **Descartar** | **Sim, descartar** |
| Conflito (VINC 11.1 e 11.2) | **Recarregar** | **Recarregar e revisar** |
| Salvar das seleções | **Salvar** | **Salvar alterações (N)** (D2) |
| Aviso de alcance (VINC 14) | "Alterar o tipo {tipo}?", **Aplicar a todas** e **Cancelar** (seção 4.5 das Mensagens de Estrutura Organizacional) | **Esta troca vale para todo o tipo**, **Salvar troca** e **Voltar**; o texto não afirma a quantidade de propriedades (FR-017), e o provisório é marcado `PENDENTE` no código |

O aviso de alcance passa a morar em `features/links/link-dialogs.js` (`typeSectorsReachDialog`), e a versão de `features/properties/property-dialogs.js` sai, porque a tela PROP 06.x não vale (FR-019) e Vínculos é a única tela que a usa.

O texto provisório do VINC 14 sem a quantidade é: "Os setores marcados passam a valer em todas as propriedades do tipo {tipo}. Setores desmarcados deixam de ser oferecidos nelas." A quantidade entra quando a SPEC-011 decidir a fonte dela (Q1 da SPEC-011).

**Motivo**: o `spec.md` desta branch guia a implementação (ADR-039, item 3), e os cenários 3 e 5 da história 1 e o FR-007 da spec citam esses rótulos. A seção "Telas e estados" e o FR-017 adotam esses rótulos até a resposta da DEC-033 q1 (ajuste 6b do plano, de 2026-12-04), embora o Conteúdo e Mensagens — Vínculos ainda traga **Descartar** e **Recarregar**. A UX/UI decide os textos (pendência 1 do plano); como todos ficam em dois módulos, a troca, se a resposta for outra, não mexe nas telas.

**Alternativas descartadas**: manter os textos aprovados das Mensagens (o QA homologaria contra cenários que não seriam atendidos); mostrar a quantidade "8 propriedades" (FR-017 e a pendência da seção 6.2 da Especificação de UX/UI — Vínculos: não há fonte no contrato com a permissão do tipo).

### D4. "Limpar seleção" nos setores do tipo

**Decisão**: `LinkChecklist` ganha a propriedade opcional `onClear`. Com ela, o bloco mostra **Limpar seleção** como botão de texto ao lado do contador "X de Y selecionados". O toque desmarca todos os itens, o contador vai a "0 de Y" e as desmarcações entram em N (D2). Não grava nada: salvar com nenhum setor continua mostrando o erro de nenhum setor selecionado, sem enviar (FR-004). O botão fica desabilitado com 0 marcados e não aparece na leitura só para consulta. Só a tela de setores do tipo passa `onClear` (FR-005).

**Motivo**: o FR-005 e o cenário 9 da história 1 pedem o comportamento; o único frame que o desenha é o PROP 06.3, que não vale. A posição junto ao contador é a que menos muda o VINC 03.2 até a UX/UI desenhar (pendência 2).

**Alternativas descartadas**: pôr o botão na barra fixa (tiraria o espaço de **Cancelar** e **Salvar alterações (N)**, que o frame desenha); oferecê-lo também nos cargos do setor (fora do FR-005).

### D5. "+ Adicionar" no fim da lista do bloco

**Decisão**: `LinkChecklist` ganha a propriedade opcional `footer`, mostrada depois das caixas de seleção. As telas de setores do tipo e de cargos do setor passam o botão "+ Adicionar setor" ou "+ Adicionar cargo" (`BUTTON_STYLES.OUTLINE`, largura total) por ela, no lugar de `headerRight`. O botão de setor só aparece com `structures.sectors.create`, como hoje; o de cargo, com as permissões do cadastro de cargo (D13). No estado vazio, o botão continua dentro do `StateCard`.

**Motivo**: é o desenho dos frames VINC 03.2, 04.2 e 11.1.

**Revista em 2026-12-07 (DEC-045)**: o botão continua no `footer`, mas passa a abrir a lista completa (D15), e não o cadastro. Aparece para quem pode editar a seleção (`structures.propertyTypeSectors.update` ou `structures.sectorJobTitles.update`), inclusive no estado vazio; a permissão de cadastro passa ao "+ Cadastrar novo" da lista completa (D13).

**Revista em 2026-12-09 (esclarecimento de 2026-12-09 do `spec.md`, que substitui a DEC-045)**: o botão continua no `footer`, mas volta a abrir direto o cadastro, com `origin=links` (D6), como no VINC 08.13 e no VINC 08.34. Volta a aparecer só para quem pode concluir o cadastro: `structures.sectors.create` no de setor e `canCreateJobTitle` no de cargo (D13). No estado vazio (nenhum item ativo, VINC 08.15 e 08.36), o botão **Adicionar setor** ou **Adicionar cargo** do `StateCard` abre o mesmo cadastro.

### D6. Voltar do cadastro com o item novo marcado

**Decisão**: um módulo novo, `features/links/created-item-handoff.js`, guarda em memória o item recém-cadastrado para a seleção que abriu o cadastro:

- `startCreatedItemHandoff(kind)`: chamado pela seleção antes de abrir o cadastro (`kind` é `sector` ou `jobTitle`); marca que há uma seleção esperando;
- `offerCreatedItem(kind, { id, name })`: chamado pelo cadastro ao concluir, se houver seleção esperando daquele tipo;
- `takeCreatedItem(kind)`: chamado pela seleção ao ganhar o foco; devolve o item uma única vez e limpa a espera.

As seleções abrem o cadastro com o parâmetro de rota `origin=links` (`/sectors/new?origin=links` e `/job-titles/new?origin=links`). Com esse parâmetro, o cadastro, ao concluir, chama `offerCreatedItem` e volta (`router.back()`) sem mostrar a confirmação de três ações da SPEC-006 e da SPEC-007. Sem o parâmetro (listas de Estrutura Organizacional, listas de Vínculos e o "Adicionar cargo" do estado vazio do cargo superior), o cadastro segue como hoje. Cancelar o cadastro volta sem item.

Na seleção, o `useFocusEffect` que já relê os itens ativos (`listAllActiveSectors` ou `listAllActiveJobTitles`) passa a, depois da leitura, chamar `takeCreatedItem` e marcar o item se ele estiver entre as opções. A seleção em andamento é mantida, e a gravação continua exigindo **Salvar alterações** (FR-018); o item marcado conta em N.

No cadastro de cargo, se os perfis falharem depois de criado o cargo (VINC 07.5, "Perfis não gravados"), o pop-up continua aparecendo e, ao ser fechado, volta à seleção com o cargo marcado: o cargo já existe e pode constar da lista do setor.

**Motivo**: o FR-018 e o cenário 4 da história 4 pedem a volta com o item marcado. Que o botão abre o cadastro, e não a lista completa dos VINC 15, 16 e 17, foi decidido pela UX/UI na DOC-071 q4, de 2026-11-10. O Expo Router não devolve valor ao voltar (`router.back()` não leva parâmetros), e navegar de novo para a seleção com parâmetro empilharia outra instância da tela, perdendo a seleção em andamento. Um módulo pequeno, sem dependência, mantém a seleção na pilha e é testável sem navegação.

**Alternativas descartadas**: `router.dismissTo` ou `router.navigate` com o id como parâmetro (depende do comportamento de pilha da versão do Expo Router e remonta a tela em alguns casos); guardar no `AsyncStorage` (persistiria um dado de navegação entre sessões); contexto React global (mais código para um valor de vida curta).

**Revista em 2026-12-07 (DEC-045)**: o mecanismo continua, mas agora há duas passagens encadeadas, cadastro → lista completa e lista completa → seleção, e o módulo de uma única espera não as comporta (a lista completa sobrescreveria a espera da seleção). Por isso:

- o módulo passa a `features/links/item-handoff.js`, com uma espera por tipo de passagem (`HANDOFF_KINDS`): `createdSector` e `createdJobTitle` (item recém-cadastrado, `{ id, name }`, para a lista completa) e `sectorsToAdd` e `jobTitlesToAdd` (itens escolhidos na lista completa, lista de `{ id, name }`, para a seleção);
- funções: `startItemHandoff(kind, context)`, que abre a espera e guarda um contexto opcional; `getItemHandoffContext(kind)`, que a tela de destino lê ao abrir; `offerItemHandoff(kind, value)`, ignorado sem espera daquele tipo; e `takeItemHandoff(kind)`, que devolve o valor uma única vez e limpa a espera;
- quem abre o cadastro com `origin=links` é a lista completa (D15), e não mais a seleção; o cadastro oferece o item como `createdSector` ou `createdJobTitle` e volta para ela. O resto do D6 (parâmetro `origin=links`, sem a confirmação de três ações, "Perfis não gravados") não muda;
- a seleção deixa de reler os itens ativos ao ganhar o foco (D14) e só chama `takeItemHandoff` de `sectorsToAdd` ou `jobTitlesToAdd`.

O módulo ainda não está na `dev`, por isso a troca de nome não é uma reorganização de código entregue (princípio IX).

**Revista em 2026-12-09 (esclarecimento de 2026-12-09 do `spec.md`)**: sem a lista completa (D15), volta a haver uma passagem só, cadastro → seleção. O módulo `item-handoff.js` fica, com os tipos `createdSector` e `createdJobTitle`; `sectorsToAdd` e `jobTitlesToAdd` saem. A seleção chama `startItemHandoff(createdSector | createdJobTitle)` antes de abrir o cadastro com `origin=links`; no `useFocusEffect`, relê os itens ativos (D14), chama `takeItemHandoff` e marca o item recebido, que conta em N, e mostra o aviso "Setor cadastrado e marcado. Salve para aplicar." ou "Cargo cadastrado e marcado. Salve para aplicar." (VINC 08.13 e 08.34). Cancelar o cadastro volta sem item. O resto do D6 (`origin=links`, sem a confirmação de três ações, "Perfis não gravados") não muda.

### D7. Tela do cargo superior

**Decisão**: `app/links/job-titles/[id].jsx` passa a seguir o VINC 05.2:

- título "Cargo superior — {cargo}" e subtítulo "Defina quem fica acima deste cargo.";
- o bloco do cargo superior fica com o título "Árvore de cargos", o campo "Cargo superior" e a ajuda "Quem fica acima deste cargo na árvore de cargos.";
- a barra fixa (D2) é a do cargo superior, com **Cancelar** e **Salvar alterações (N)**, N sendo 0 ou 1; salvar chama só `updateJobTitleParent` com `parentJobTitleId` (FR-010);
- recusa por ciclo, pelo próprio cargo ou por cargo inativo: a escolha **fica no campo**, a mensagem aparece no campo (textos da seção 6.2 das Mensagens — Vínculos, que já estão em `link-messages.js`) e o salvar fica desabilitado até a pessoa escolher outro cargo (FR-011, VINC 13.1 e 13.2). O cargo recusado entra num conjunto `rejectedParentIds`, e o salvar fica desabilitado enquanto a escolha estiver nele. Hoje a tela tira a opção e volta à escolha gravada, o que contraria o frame;
- o bloco de perfis do cargo continua, abaixo da "Árvore de cargos", com os próprios **Cancelar** e "Salvar perfil" dentro do bloco, como hoje, visível só a quem já o vê. A saída da tela continua pedindo o descarte quando há alteração em qualquer um dos dois blocos.

**Motivo**: o VINC 05.2 revisado desenha só o cargo superior, mas os perfis continuam em Vínculos e o frame está incompleto, pela DOC-071 q1 (UX/UI, 2026-11-10: "a UX desenha o tipo Perfis e o bloco de perfis do cargo"); a opção "Sem cargo superior" fica pela DOC-071 q2. A spec também diz que "a revisão não deve remover o que já existe de perfis em Vínculos até a decisão sobre Perfis" (casos de borda e premissas), e o pop-up "Perfis não gravados" da SPEC-007 leva a essa tela. Manter os botões do bloco de perfis dentro dele deixa a barra fixa com um único alvo, como no frame. A posição do bloco de perfis é layout e fica com a UX/UI (pendência 3).

**Alternativas descartadas**: tirar o bloco de perfis (contra a spec e quebra o caminho da SPEC-007); uma barra fixa que salve os dois blocos (juntaria gravações em serviços diferentes, contra a seção 6.4 da Especificação de UX/UI — Vínculos).

### D8. Bloqueios de retirada sem convites como impedimento

**Decisão**:

- `describeBlockedRemoval` (`features/properties/property-type-sectors-model.js`) e `describeBlockedJobTitles` (`features/links/link-messages.js`) deixam de citar convites pendentes como impedimento e passam aos textos propostos em 2026-11-07 na TASK-DOC-066, que já estão no acervo:
  - setores do tipo (VINC 12.1): título, mensagem e "Propriedades que impediram a retirada", com a quantidade de usuários ativos de cada uma, da seção 4.5 do Conteúdo e Mensagens — Estrutura Organizacional;
  - cargos do setor (VINC 12.2): título, texto e lista "{cargo}: {n} ocupantes" da seção 5.1 do Conteúdo e Mensagens — Vínculos;
  - nos dois, o complemento sobre os convites que seriam cancelados só aparece quando `details.effects.pendingInvitationsCount` é maior que zero, como informação, e não como impedimento. O complemento fica sem "e quem enviou cada um será avisado" enquanto o aviso a quem convidou não existir (SPEC-028), como a UX/UI decidiu para a inativação de cargo na DEC-031 q4; a confirmação para os bloqueios de Vínculos é a pendência 4 do plano (DEC-033 q4);
  - os dois pop-ups têm **Ver colaboradores** e **Entendi**, pela DOC-066 b8 ("Todo bloqueio causado por usuários vinculados usa o botão Ver colaboradores"). **Ver colaboradores** abre a lista de usuários (`app/users/index.jsx`) filtrada pelo setor retirado, na retirada de setor do tipo (DOC-066 b6), ou pelo cargo retirado, na retirada de cargo do setor (DOC-066 b7). Com mais de um setor ou cargo bloqueado, o filtro é o do primeiro de `details`, e a lista do pop-up mostra os demais. A lista de usuários já tem os filtros `sectorId` e `jobTitleId` (`features/users/user-list-model.js`), mas ainda não os lê da rota: a leitura é a função única combinada nos planos da SPEC-005, da SPEC-006 e da SPEC-007 (conflito 7 do plano da SPEC-007); se esta spec chegar antes, ela a cria com as três chaves;
  - a soma `linkedUsersCount` mais `pendingInvitationsCount` por propriedade sai: a contagem mostrada é só a de usuários ativos ou de ocupantes;
- os dois módulos saem de `features/properties/` para `features/links/` (`link-blocked-removal.js`), porque a tela de propriedade não os usa mais (FR-019); o pop-up `sectorRemovalBlockedDialog` vai com eles para `link-dialogs.js`;
- o mock de cliente passa a seguir o contrato: convite pendente não bloqueia a retirada (`sectors-service.mock.js`, inclusive o `linkedUsersCount > 0 || pendingInvitationsCount > 0` da retirada de cargo), o 409 traz `details.effects.pendingInvitationsCount`, e as fixtures ganham um caso de 503 `SERVICE_UNAVAILABLE` na retirada.

O aviso da quantidade de convites que serão cancelados, na confirmação, não entra nesta spec: é do cenário 1 da história 3 da SPEC-010 e depende da consulta prévia da TASK-UX-022.

**Motivo**: FR-008 e TASK-DOC-066 (convites não impedem; DOC-066 a8 e a9), contrato vigente e FR-020 da SPEC-010. Os frames 12.1 e 12.2 ainda trazem o texto antigo; a decisão da UX/UI de 2026-10-30 manda alinhá-los às Mensagens (DOC-066 a16 e a17). O botão **Ver colaboradores** vem da DOC-066 b8, de 2026-11-05, posterior ao texto das Mensagens, que ainda trazem só **Entendi** na seção 5.1 do Conteúdo e Mensagens — Vínculos e na seção 4.5 de Estrutura Organizacional; as Mensagens são alinhadas nesta branch (D12). Os textos das Mensagens ainda aguardam validação na TASK-UX-022; se mudarem, a troca fica nos dois módulos acima.

**Alternativas descartadas**: usar o texto dos frames 12.1 e 12.2 (contraria a TASK-DOC-066 e o contrato).

**Revista em 2026-12-09 (esclarecimento de 2026-12-09 do `spec.md`, que substitui a DOC-066 b8 nesta spec)**: os dois pop-ups têm só **Entendi**, como no VINC 08.20 e no VINC 08.41; **Ver colaboradores** sai deles, e o resto do D8 (lista do que impediu, convites que não impedem, complemento dos convites, mock pelo contrato) não muda. As telas de Vínculos voltam ao pop-up de bloqueio só com **Entendi**; `blockedRemovalWithCollaboratorsDialog` sai de `link-dialogs.js` se nenhuma outra tela o usar. A leitura dos filtros da lista de usuários pela rota (`sectorId`, `jobTitleId`) fica, porque é a função única combinada com a SPEC-005, a SPEC-006 e a SPEC-007.

### D9. Botão fixo "Adicionar" nas listas de setores e de cargos

**Decisão**: em `app/links/sectors/index.jsx` e `app/links/job-titles/index.jsx`, **Adicionar setor** e **Adicionar cargo** saem do topo da lista e vão para a barra fixa no rodapé, no padrão de `app/properties/index.jsx`, só para quem tem a permissão de cadastro (no de cargo, as do D13) e fora dos estados vazio (que traz o botão no cartão) e sem permissão. O botão abre o mesmo cadastro das telas de setores e de cargos, sem `origin=links` (cenário 3 da história 4). Busca, **Filtros**, paginação e os estados não mudam: os filtros continuam os de hoje até a decisão pendente na FEAT-ORG-008 (premissas da spec).

**Motivo**: cenário 1 da história 2 e cenário 1 da história 3 ("botão fixo"); FR-009.

### D10. Sem conexão e serviço indisponível

**Decisão**: a falha de rede (`NETWORK_ERROR`, de `services/http/client.js`) e o 503 seguem o que as telas de Vínculos já fazem: na leitura, o estado de erro de carregamento com **Tentar novamente** (`LinkLoadError`); na gravação, o aviso de erro de gravação acima da lista (seção 3.3 das Mensagens — Vínculos), com a seleção mantida e nova tentativa pelo mesmo botão. Só se acrescentam testes do 503 `SERVICE_UNAVAILABLE` na retirada (caso de borda da spec). Não se cria um estado offline próprio.

**Motivo**: a spec define offline como "aviso de falha de conexão, com nova tentativa", que o padrão atual atende. O texto próprio de sem conexão pedido pela SPEC-006 (D11 dela) é de outras telas; se a UX/UI o definir para todo o aplicativo, Vínculos o adota depois.

### D11. Cadastros abertos por Vínculos

**Decisão**: esta spec não altera o conteúdo dos cadastros de setor e de cargo. "Etapa X de 2", tempo estimado, barra fixa e o campo de perfis no cadastro de cargo são da SPEC-006 e da SPEC-007; "Rascunho salvo" é da SPEC-014. Aqui entram só o parâmetro `origin=links` e a volta com o item marcado (D6), em `app/sectors/new.jsx` e `app/job-titles/new.jsx`. Os cenários 1 e 2 da história 4 são homologados com os testes daquelas specs, depois do merge delas.

**Motivo**: o FR-020 manda que os cadastros sejam os mesmos da SPEC-006 e da SPEC-007; duplicar a mudança aqui criaria dois PRs no mesmo arquivo com o mesmo objetivo.

### D12. Registro das decisões no acervo (história 5)

**Decisão**: nesta branch, depois das respostas das pendências 1 a 5 do plano, são alterados no próprio arquivo (o PR é o rascunho, conforme o `AGENTS.md`):

- [Especificação de UX/UI — Vínculos](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-vinculos.md): seção 4 (a coluna "'Adicionar' exige" passa a citar, para cargo, as permissões do cadastro de cargo, conforme o D13), seções 5.2 (barra fixa e "Salvar alterações (N)"), 5.3 (os dois PENDENTE do botão "adicionar" resolvidos pelo FR-018), 5.4 ("Recarregar e revisar"), 6.2 (fonte única VINC 03.x, PROP 06.x não vale, **Limpar seleção**, VINC 14), 6.4 (VINC 05.2 revisado e bloco de perfis) e 7.1;
- [FEAT-ORG-008 — Vínculos](../../docs/03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md): fluxo do "Adicionar" com volta ao item marcado e a fonte única da edição dos setores do tipo;
- [Conteúdo e Mensagens — Vínculos](../../docs/05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-vinculos.md): rótulos de 3.2 (descartar e conflito) e do VINC 14, o PENDENTE (conflito) do VINC 14 resolvido, e na seção 5.1 a ação **Ver colaboradores** (DOC-066 b8) e o complemento dos convites conforme a pendência 4;
- seção 4.5 do [Conteúdo e Mensagens — Estrutura Organizacional](../../docs/05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-estrutura-organizacional.md): a ação **Ver colaboradores** na retirada bloqueada (DOC-066 b8), o complemento dos convites conforme a pendência 4 e, conforme a pendência 1, o aviso de alcance do VINC 14 no lugar do PROP 06.1.

Cada decisão registrada cita quem decidiu, a data e o id da decisão no Suricato (DOC-071, DOC-066 e a decisão das pendências 1 a 5), além da sessão de clarificação de 2026-11-27 do `spec.md` quando for o caso. Os documentos aprovados são alterados no próprio arquivo, nesta branch, conforme o FR-016 e o cenário 2 da história 5.

**Motivo**: FR-016 e história 5; regra de documentos do `AGENTS.md`.

**Revista em 2026-12-07 (DEC-045)**: na Especificação de UX/UI — Vínculos (5.3 e 6.2 a 6.3) e na FEAT-ORG-008, o fluxo do "Adicionar" já registrado pela DOC-071 q4 passa ao da DEC-045: seleção só com os vinculados, "+ Adicionar" que abre a lista completa (VINC 15, 16 e 16.1) e "+ Cadastrar novo" dentro dela, com volta à lista com o item marcado.

**Revista em 2026-12-09 (esclarecimento de 2026-12-09 do `spec.md`)**: o registro da DEC-045 e da DOC-066 b8 nos documentos desta branch precisa voltar ao que a tela mostra: na Especificação de UX/UI — Vínculos (5.3, 6.2 a 6.3 e as linhas de retirada bloqueada), na FEAT-ORG-008 (fluxo do "Adicionar" e retiradas bloqueadas), no Fluxo do Usuário — Vínculos (o "+ Adicionar"), na seção 5.1 do Conteúdo e Mensagens — Vínculos e na seção 4.5 do Conteúdo e Mensagens — Estrutura Organizacional (só **Entendi** na retirada bloqueada). Fica para a tarefa da Fase 6B do `tasks.md`, depois da atualização das decisões no Suricato.

### D13. Permissão dos botões de adicionar cargo

**Decisão**: os três botões de Vínculos que abrem o cadastro de cargo passam a aparecer só para quem tem todas as permissões de `JOB_TITLE_FORM_PERMISSIONS` (`services/permissions/permissions-service.js`): `structures.jobTitles.create`, `users.roles.read` e `users.jobTitleRoles.update`. São eles:

- **Adicionar cargo** da lista de cargos (`app/links/job-titles/index.jsx`, hoje `canCreate` só com `JOB_TITLES_CREATE`);
- "+ Adicionar cargo" dos cargos do setor (`app/links/sectors/[id].jsx`, hoje `canCreateJobTitle` só com `JOB_TITLES_CREATE`);
- **Adicionar cargo** do estado "Nenhum cargo disponível" do cargo superior (`app/links/job-titles/[id].jsx`, VINC 05.2.2).

A constante é avaliada sobre as permissões da sessão, como em `app/job-titles/index.jsx`, e não sobre a lista de `linkPermissionsOf`, que tira `users.roles.read` e `users.jobTitleRoles.update` de quem não tem o papel `admin`: com ela, ninguém sem `admin` veria o botão, embora possa concluir o cadastro.

Os botões de setor continuam com `structures.sectors.create`, que é tudo o que o cadastro de setor exige.

**Motivo**: o cadastro de cargo pede ao menos um perfil (FR-020, SPEC-007) e grava os perfis em `replaceJobTitleRoles`; sem ler e gravar perfis, ele abre no estado "Sem permissão para esta ação". A SPEC-020 (pesquisa D11, já na `dev`) criou `JOB_TITLE_FORM_PERMISSIONS` como fonte única do botão "Cadastrar cargo" e do formulário, mas só a aplicou em `app/job-titles/index.jsx`. Com a mesma constante, o botão de Vínculos só aparece para quem consegue concluir o cadastro, como pede a seção 4 da Especificação de UX/UI — Vínculos ("O botão 'adicionar' não aparece sem a permissão de cadastro correspondente"). A tabela dessa seção ainda cita só `structures.jobTitles.create` e é atualizada nesta branch (D12).

**Alternativas descartadas**: manter só `structures.jobTitles.create` (a pessoa veria o botão e cairia num cadastro sem permissão); duplicar a lista de permissões nas telas de Vínculos (divergiria da constante da SPEC-020).

**Revista em 2026-12-07 (DEC-045)**: nos cargos do setor, `canCreateJobTitle` sai do "+ Adicionar cargo", que passa a abrir a lista completa (D5), e vai para o "+ Cadastrar novo cargo" da lista completa de cargos (D15). Do mesmo modo, `structures.sectors.create` passa do "+ Adicionar setor" dos setores do tipo para o "+ Cadastrar novo setor". Os botões das listas e o do estado vazio do cargo superior não mudam.

**Revista em 2026-12-09 (esclarecimento de 2026-12-09 do `spec.md`)**: com a lista completa fora (D15), `canCreateJobTitle` volta ao "+ Adicionar cargo" dos cargos do setor, e `structures.sectors.create` ao "+ Adicionar setor" dos setores do tipo, como na decisão original acima.

### D14. Seleções só com os itens vinculados (DEC-045)

**Decisão**: em `app/links/properties/[type].jsx` e `app/links/sectors/[id].jsx`, `choices` passa a ser só a lista vinculada (`getPropertyTypeSectors` ou `getSectorJobTitles`) mais os itens acrescentados pela lista completa nesta visita, por nome, com `buildChoices({ current: choices, available: recebidos })`, sem estado à parte para os acrescentados:

- a carga inicial deixa de chamar `listAllActiveSectors` e `listAllActiveJobTitles`; se nenhuma outra tela os usar, saem de `features/links/link-loaders.js`;
- o `useFocusEffect` deixa de reler os itens ativos e só recebe os itens da lista completa (`takeItemHandoff`): cada um entra em `choices` e marcado em `selectedIds`, e conta em N; item que já está em `choices` só é marcado;
- o contador continua "X de Y selecionados", com Y igual ao tamanho de `choices`; item acrescentado e desmarcado continua na lista, desmarcado, até a pessoa sair;
- item vinculado que ficou inativo continua aparecendo marcado, para poder ser desmarcado (FR-002);
- **Recarregar e revisar** (412) refaz `choices` a partir da lista atual e descarta os itens acrescentados, como hoje descarta a seleção em andamento;
- estado vazio (nenhum item vinculado nem acrescentado): o `StateCard` com o "+ Adicionar" que abre a lista completa, para quem pode editar (texto: pendência 7).

**Motivo**: DEC-045 e os frames VINC 03.2 e 04.2, que mostram só os vinculados. Menos leituras: a seleção deixa de ler o catálogo inteiro página a página.

**Alternativas descartadas**: manter a leitura de todos os ativos e filtrar na tela (lê o catálogo sem precisar; a lista completa já faz a busca no servidor).

**Substituída em 2026-12-09 (esclarecimento de 2026-12-09 do `spec.md`, que substitui a DEC-045)**: as seleções voltam a mostrar todos os itens ativos, com os vinculados marcados (VINC 08.06 e 08.29). `choices` volta a ser `buildChoices({ current: vinculados, available: ativos })`, com `listAllActiveSectors` (que volta a `features/links/link-loaders.js`, de onde T082 o tirou) e `listAllActiveJobTitles`; o item vinculado que ficou inativo continua aparecendo marcado (FR-002). Y, no contador, é o tamanho de `choices`. O `useFocusEffect` relê os ativos e recebe o item cadastrado (D6). O estado vazio passa a ser "nenhum item ativo", com os textos do VINC 08.15 ("Nenhum setor ativo cadastrado" / "Cadastre um setor para vinculá-lo a este tipo de propriedade.") e do VINC 08.36 ("Nenhum cargo ativo no catálogo" / "Cadastre um cargo para incluí-lo neste setor."). **Recarregar e revisar** relê a lista vinculada e os ativos, como antes da DEC-045.

### D15. Lista completa para adicionar setores e cargos (VINC 15, 16 e 16.1)

**Decisão**:

- **Componente e rotas**: um componente `features/links/components/LinkAddList/index.jsx`, usado por duas rotas finas: `app/links/properties/add-sectors.jsx` (parâmetro `type`) e `app/links/sectors/add-job-titles.jsx` (parâmetro `sectorId`). O segmento fixo tem precedência sobre `[type]` e `[id]` no Expo Router, sem mover os arquivos que existem.
- **Contexto**: a seleção abre a lista com `startItemHandoff(sectorsToAdd | jobTitlesToAdd, { lockedIds, name })`, em que `lockedIds` são os ids de `choices` e `name` é o nome do setor (para o subtítulo). Sem contexto, como numa recarga da página na web, a tela volta à seleção (`router.replace`), sem ler nada.
- **Textos (frames)**: título "Adicionar setor" ou "Adicionar cargo"; subtítulo "Escolha setores já cadastrados para o tipo {tipo}." ou "Escolha cargos já cadastrados para vincular ao setor {setor}."; bloco `LinkSection` "Todos os setores" ou "Todos os cargos", com a descrição "Os setores que já estão no tipo aparecem marcados." ou "Os cargos que já estão no setor aparecem marcados."; busca "Buscar setor" ou "Buscar cargo".
- **Leitura**: `listSectors({ page, pageSize: 8, search, sortOrder: "asc" })` e `listJobTitles({ page, pageSize: 8, search }, context)`, sem `status` (só ativos, FR-002), pelo `useLoadMoreList` das listas, com a busca pelo `useDebouncedValue`; mudar a busca recomeça da página 1. Nenhuma operação nova (D1).
- **Linhas**: as mesmas linhas de caixa de seleção do `LinkChecklist`; item em `lockedIds` aparece marcado, desabilitado e com "· já vinculado"; os demais alternam a marca. A escolha fica num mapa `picked` (`id` → `{ id, name }`), mantido entre buscas e páginas.
- **Contador**: "N novos selecionados" ("1 novo selecionado"); sem resultado para a busca, "Nenhum resultado" e "Nenhum setor encontrado para "{busca}". Confira a escrita ou cadastre um novo setor." (ou cargo), como no VINC 16.1.
- **Paginação**: "Mostrando X de N setores" e **Mostrar mais N** do `LinkLoadMore`, como nas listas VINC 04.1 e 05.1 (pendência 7).
- **Cadastrar novo**: "+ Cadastrar novo setor" ou "+ Cadastrar novo cargo", botão de contorno de largura total no fim do bloco, só com `structures.sectors.create` ou `canCreateJobTitle` (D13). Abre o cadastro com `origin=links` depois de `startItemHandoff(createdSector | createdJobTitle)`; na volta, a lista relê a página e o item recém-cadastrado entra em `picked`.
- **Barra fixa**: `SelectionActions` com **Cancelar** (texto) e o salvar com rótulo próprio (propriedade nova `saveLabel`): "Adicionar N setores", "Adicionar 1 setor" ou "Adicionar", desabilitado com 0. O toque chama `offerItemHandoff` com os itens de `picked` e `router.back()`; nada é gravado.
- **Saída**: **Cancelar**, o voltar do cabeçalho e o do Android, com N > 0, pedem **Descartar alterações?** pelo `useLeaveGuard` (pendência 7); com N = 0, voltam direto.
- **Estados**: carregando (`LinkLoading`), erro de carregamento com **Tentar novamente** (`LinkLoadError`), sem resultados (VINC 16.1) e vazio sem busca (nenhum item ativo), com "+ Cadastrar novo" (texto: pendência 7). Sem a permissão de editar a seleção, o estado "sem permissão".

**Motivo**: DEC-045 e frames VINC 15, 16 e 16.1. Um só componente para as duas listas, porque o desenho é o mesmo e só mudam os textos e a leitura. Rotas fixas ao lado das dinâmicas evitam transformar `[type].jsx` e `[id].jsx` em pastas.

**Alternativas descartadas**: pop-up sobre a seleção (o frame é uma tela, com barra fixa e voltar); passar os ids pela rota (lista sem limite na URL); reler a lista vinculada na lista completa (perderia os itens acrescentados e ainda não gravados).

**Substituída em 2026-12-09 (esclarecimento de 2026-12-09 do `spec.md`, que substitui a DEC-045)**: não há lista completa. Saem `features/links/components/LinkAddList/`, as rotas `app/links/properties/add-sectors.jsx` e `app/links/sectors/add-job-titles.jsx` e o teste `link-add-list.test.js`; a propriedade `saveLabel` do `SelectionActions` sai se nenhuma outra tela a usar. As respostas da DEC-046, que detalhavam a lista completa, perdem o objeto.

### D16. Textos, estados e desenho dos frames VINC 08.xx e DEC-064 (2026-12-13)

**Decisão**: as telas seguem os frames VINC 08.01 a 08.61 da página SPEC 008 — VÍNCULOS, lidos pelo MCP do Figma em 2026-12-13, e a [DEC-064](https://suricatotask.lovable.app/decisoes) (Bee, 2026-12-09). Onde a DEC-033 q1 ou as Mensagens dão outro texto, vale o frame, pela frase final de "Telas e frames do Figma" do `spec.md`, e as Mensagens são alinhadas (D12). Trabalho na Fase 6C do [tasks.md](tasks.md):

- **Linha da seleção** (VINC 08.06 e 08.29): linhas separadas por um traço, sem borda própria, nome em destaque quando marcado, caixa de seleção à direita; nos setores do tipo, a segunda linha com os tipos de propriedade do setor ("Hotéis", "Hotéis e Sede", pela `presence` que `listSectors` já devolve). O "+ Adicionar" vira botão de texto no fim da lista. O `LinkChecklist` ganha `description` por item e `badges`.
- **Selo** (FR-021, DEC-064 q1): função pura `selectionBadges(savedIds, selectedIds, createdIds)` — marcado fora da lista carregada, "Adicionado"; desmarcado que estava nela, "Retirado"; recém-cadastrado, também "Novo". Sem contrato novo.
- **Aviso na tela** (VINC 08.10, 08.13, 08.32, 08.34 e 08.54): "Alterações salvas." e "… cadastrado e marcado. Salve para aplicar." num aviso escuro acima da barra, que some sozinho; o pop-up "Alterações salvas" com **Fechar** sai das seleções e do cargo superior. Componente pequeno em `features/links/components/LinkToast/`, porque o aplicativo não tem um.
- **Pop-ups**: aviso de alcance "A mudança vale para todas as propriedades deste tipo", "Os setores marcados passam a valer em todas as propriedades do tipo {tipo}.", **Salvar alterações** e **Voltar** (VINC 08.08); bloqueios dos VINC 08.20 e 08.41 com a frase do frame, uma linha por propriedade ("N pessoas") ou por cargo ("N pessoas ativas"), a nota fixa "Convites pendentes não impedem: eles serão cancelados ao retirar." e **Entendi**, com as linhas no `children` do `AppModal`; setor inativo como pop-up (VINC 08.42); confirmação da lista vazia de cargos (FR-022, DEC-064 q2) com o texto do VINC 08.31 ("O setor vai ficar sem cargos", "Tudo bem, isso é permitido."), **Salvar mesmo assim** e **Voltar**. O complemento com a quantidade de convites (`details.effects`, D8) sai: o frame diz só que os convites serão cancelados.
- **Avisos acima da lista**: conflito com o texto do frame e **Atualizar e revisar**; 503 "Serviço indisponível" e falha de rede "Sem internet. …", os dois com **Tentar novamente**, que repete a gravação (o `InlineAlert` ganha a propriedade opcional `action`); só consulta "Você pode ver, mas não editar, …"; "Marque pelo menos um setor para salvar.".
- **Estados**: "Confira sua internet e tente novamente." e "Peça acesso a um administrador para ver os vínculos." nos estados de erro e sem permissão de todo o menu Vínculos (`LinkStates`); vazio, erro e carregando das seleções com a barra de ação e o salvar desabilitado (VINC 08.14 a 08.16 e 08.35 a 08.37).
- **Listas** (VINC 08.23 a 08.28 e 08.44 a 08.49): textos dos estados, subtítulo de Cargos, "Mostrar mais 10" (10 por página) e o botão fixo também nos estados carregando, vazio, sem resultados e erro (D9 revista; DEC-064 q3); "Só ver" no card do tipo (VINC 08.02), só na tela de Propriedades.
- **Cargo superior** (VINC 08.50 a 08.61): árvore com os cargos acima, o próprio cargo ("Este cargo") e os de baixo, montada com `parentJobTitleId` dos cargos ativos que a tela já lê para o seletor, sem leitura nova; o campo num bloco próprio, com a ajuda e a nota "Ao salvar, muda só o cargo superior. O nome e os perfis continuam iguais."; a folha "Escolha quem fica acima" com **Confirmar**; erros no campo com o texto dos VINC 08.55 e 08.56; o bloco de perfis continua abaixo (DEC-033 q3).

**Motivo**: o `spec.md` manda seguir os frames (FR-001, SC-002 e a frase final de "Telas e frames do Figma"), e a DEC-064 decidiu os três pontos que os frames deixavam em aberto. Reaproveita `AppModal`, `InlineAlert`, `OptionSheet` e o `LinkChecklist`; o único componente novo é o aviso escuro, que o Design System não tem.

**Alternativas descartadas**: manter os textos da DEC-033 q1 (o `spec.md` de 2026-12-09 adotou os dos frames); manter o complemento com a quantidade de convites (o frame não a mostra, e a SPEC-010 cuida da confirmação com a quantidade, conflito 3 do plano); uma leitura nova para a árvore de cargos (os cargos ativos já estão na tela).

**Divergências do frame registradas para a UX/UI**: o VINC 08.23 e o 08.44 mostram "Mostrando 6 de 24" com "Mostrar mais 10" (o código carrega 10 por vez); o VINC 08.34 não mostra o selo "Novo", que o FR-021 pede; o VINC 08.31 desenha um aviso na tela, e a DEC-064 q2 decidiu uma confirmação, que usa o texto do frame.
