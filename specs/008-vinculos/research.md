# Pesquisa: Vínculos — setores do tipo, cargos do setor e cargo superior

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-04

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

**Motivo**: o `spec.md` desta branch guia a implementação (ADR-039, item 3), e os cenários 3 e 5 da história 1 e o FR-007 da spec citam esses rótulos. Há, porém, uma contradição no próprio `spec.md`: a seção "Telas e estados" e o FR-017 dizem que vale o texto aprovado até a decisão, e o Conteúdo e Mensagens — Vínculos ainda traz **Descartar** e **Recarregar**. A UX/UI decide os textos (pendência 1 do plano); como todos ficam em dois módulos, a troca, se a resposta for outra, não mexe nas telas.

**Alternativas descartadas**: manter os textos aprovados das Mensagens (o QA homologaria contra cenários que não seriam atendidos); mostrar a quantidade "8 propriedades" (FR-017 e a pendência da seção 6.2 da Especificação de UX/UI — Vínculos: não há fonte no contrato com a permissão do tipo).

### D4. "Limpar seleção" nos setores do tipo

**Decisão**: `LinkChecklist` ganha a propriedade opcional `onClear`. Com ela, o bloco mostra **Limpar seleção** como botão de texto ao lado do contador "X de Y selecionados". O toque desmarca todos os itens, o contador vai a "0 de Y" e as desmarcações entram em N (D2). Não grava nada: salvar com nenhum setor continua mostrando o erro de nenhum setor selecionado, sem enviar (FR-004). O botão fica desabilitado com 0 marcados e não aparece na leitura só para consulta. Só a tela de setores do tipo passa `onClear` (FR-005).

**Motivo**: o FR-005 e o cenário 9 da história 1 pedem o comportamento; o único frame que o desenha é o PROP 06.3, que não vale. A posição junto ao contador é a que menos muda o VINC 03.2 até a UX/UI desenhar (pendência 2).

**Alternativas descartadas**: pôr o botão na barra fixa (tiraria o espaço de **Cancelar** e **Salvar alterações (N)**, que o frame desenha); oferecê-lo também nos cargos do setor (fora do FR-005).

### D5. "+ Adicionar" no fim da lista do bloco

**Decisão**: `LinkChecklist` ganha a propriedade opcional `footer`, mostrada depois das caixas de seleção. As telas de setores do tipo e de cargos do setor passam o botão "+ Adicionar setor" ou "+ Adicionar cargo" (`BUTTON_STYLES.OUTLINE`, largura total) por ela, no lugar de `headerRight`. O botão de setor só aparece com `structures.sectors.create`, como hoje; o de cargo, com as permissões do cadastro de cargo (D13). No estado vazio, o botão continua dentro do `StateCard`.

**Motivo**: é o desenho dos frames VINC 03.2, 04.2 e 11.1.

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

### D13. Permissão dos botões de adicionar cargo

**Decisão**: os três botões de Vínculos que abrem o cadastro de cargo passam a aparecer só para quem tem todas as permissões de `JOB_TITLE_FORM_PERMISSIONS` (`services/permissions/permissions-service.js`): `structures.jobTitles.create`, `users.roles.read` e `users.jobTitleRoles.update`. São eles:

- **Adicionar cargo** da lista de cargos (`app/links/job-titles/index.jsx`, hoje `canCreate` só com `JOB_TITLES_CREATE`);
- "+ Adicionar cargo" dos cargos do setor (`app/links/sectors/[id].jsx`, hoje `canCreateJobTitle` só com `JOB_TITLES_CREATE`);
- **Adicionar cargo** do estado "Nenhum cargo disponível" do cargo superior (`app/links/job-titles/[id].jsx`, VINC 05.2.2).

A constante é avaliada sobre as permissões da sessão, como em `app/job-titles/index.jsx`, e não sobre a lista de `linkPermissionsOf`, que tira `users.roles.read` e `users.jobTitleRoles.update` de quem não tem o papel `admin`: com ela, ninguém sem `admin` veria o botão, embora possa concluir o cadastro.

Os botões de setor continuam com `structures.sectors.create`, que é tudo o que o cadastro de setor exige.

**Motivo**: o cadastro de cargo pede ao menos um perfil (FR-020, SPEC-007) e grava os perfis em `replaceJobTitleRoles`; sem ler e gravar perfis, ele abre no estado "Sem permissão para esta ação". A SPEC-020 (pesquisa D11, já na `dev`) criou `JOB_TITLE_FORM_PERMISSIONS` como fonte única do botão "Cadastrar cargo" e do formulário, mas só a aplicou em `app/job-titles/index.jsx`. Com a mesma constante, o botão de Vínculos só aparece para quem consegue concluir o cadastro, como pede a seção 4 da Especificação de UX/UI — Vínculos ("O botão 'adicionar' não aparece sem a permissão de cadastro correspondente"). A tabela dessa seção ainda cita só `structures.jobTitles.create` e é atualizada nesta branch (D12).

**Alternativas descartadas**: manter só `structures.jobTitles.create` (a pessoa veria o botão e cairia num cadastro sem permissão); duplicar a lista de permissões nas telas de Vínculos (divergiria da constante da SPEC-020).
