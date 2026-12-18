# Pesquisa: Cargos — lista, cadastro, detalhe e inativação

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-03 | **Atualizada em**: 2026-12-09

Decisões técnicas da SPEC-007, tomadas depois de conferir o código da `dev` (merge de 2026-12-03 na branch da spec) contra a spec e o [Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml). Cada decisão traz o que foi escolhido, o motivo e as alternativas descartadas. Os caminhos de código são relativos a `services/org-api/src/org_api/` (backend) e a `apps/mobile/src/` (aplicativo).

**Atualização de 2026-12-09.** A spec passou a usar os frames CARG 07.01 a 07.43 da página "SPEC 007 — CARGOS" do Figma e ganhou o card "Perfis do cargo" no detalhe ([DEC-055](https://suricatotask.lovable.app/decisoes) q1). Mudaram o D5, o D8, o D9, o D11 e o D12, e entraram o D15 (perfis no detalhe) e o D16 (folha de seleção múltipla dos perfis). O que já estava implementado e mudou é refeito pelas tarefas T062 a T081 do [tasks.md](tasks.md).

## Situação encontrada

**`org-api`**: as operações de cargo existem (`listJobTitles`, `createJobTitle`, `getJobTitle`, `updateJobTitle`, `updateJobTitleParent`, `deleteJobTitle`, `activateJobTitle`, `inactivateJobTitle` e `getJobTitleAncestors`). O nome repetido, sem diferenciar caixa, já é recusado pela coluna `name_key` com `UNIQUE`; o código `CAR-xxxx` já é gerado só depois das validações (`application/job_title_service.py`, `create`). Parâmetro desconhecido ou inválido já é recusado com 400 (`extra="forbid"` em `JobTitleListQuery`). O domínio e a tabela `job_titles` já guardam `updated_at`, atualizado na edição, na troca do cargo superior, na inativação e na reativação, mas o `JobTitle` do contrato não o expõe.

O que falta no `org-api` para esta spec:

- `status=all` em `listJobTitles`: hoje `status` é `JobTitleStatus | None`, e `all` é recusado com 400 (D1);
- o campo `updatedAt` no `JobTitle` (D2);
- na inativação, o comportamento do contrato vigente: hoje ela ainda bloqueia por convites pendentes e por cargos inferiores ativos (`JOB_TITLE_HAS_ACTIVE_SUBORDINATES`), não cancela convites e não religa os cargos de baixo. É da SPEC-010 (D3);
- `listJobTitleHistory`, `APROVADO_NAO_IMPLEMENTADO`: é da SPEC-012 (D4).

**Aplicativo**: lista, cadastro, detalhe, edição e inativação existem desde a TASK-ORG-013; a reativação, desde a TASK-ORG-024. O cadastro já grava em duas etapas (`createJobTitle` e `replaceJobTitleRoles`), sem o `admin` (`toRoleOptions`), com o pop-up "Perfis não gravados" e `JOB_TITLE_ALREADY_EXISTS` no campo Nome. Nenhuma tela mostra o código nem o setor do cargo. A lista usa paginação numerada, seis por página, e o filtro de situação só tem "Ativas" e "Inativas". O detalhe não mostra a data da última atualização nem o histórico, e o bloqueio da inativação soma ocupantes e convites e não tem **Ver colaboradores**. O que falta está nas decisões D5 a D14.

## Backend

### D1. `status=all` em `listJobTitles`

**Decisão**: o `org-api` passa a aceitar `status` com `all`, `active` ou `inactive` (schema `StatusFilter` do contrato) em `listJobTitles`. Sem o parâmetro, continuam só os ativos, como o contrato manda: é o que usam Vínculos → Cargos, o convite e a transferência de usuários, que não oferecem cargo inativo (FR-018, RN-ORG-98). O serviço traduz o filtro para um conjunto de situações antes de chamar o repositório: omitido ou `active` → só ativos; `inactive` → só inativos; `all` → sem filtro de situação. `JobTitleQuery.status` passa a ser esse conjunto, e os dois repositórios (`postgres_job_title_repository.py` e o de memória) deixam de assumir uma situação única.

O enum é o `StatusFilter` de `domain/status_filter.py` que a SPEC-006 cria para setores (D1 da SPEC-006), separado de `JobTitleStatus`, porque `all` é valor de filtro, e não situação do cargo. A spec que receber merge primeiro cria o módulo; a outra o importa (veja "Conflitos" no plano). A função de tradução recebe o enum de situação como parâmetro, para servir a setores e a cargos; o D1 da SPEC-006 a descreve só para `SectorStatus`, e quem chegar depois a generaliza sem mudar o comportamento de setores.

**Motivo**: a lista abre em "Todas" (RN-ORG-170, DEC-012, cenário 1 da história 1). Sem isso, o aplicativo no modo API recebe 400 ao abrir a lista. É a lacuna que mantém `listJobTitles` em `AJUSTE_APROVADO` no contrato.

**Alternativas descartadas**: o aplicativo omitir `status` em "Todas" (mostraria só os ativos, contra a RN-ORG-170); aceitar `all` em `JobTitleStatus` (o domínio aceitaria `all` como situação gravada); deixar para a SPEC-019 (a lista desta spec ficaria sem cenário verificável no modo API, como a SPEC-006 já concluiu para setores).

### D2. `updatedAt` no `JobTitle`

**Decisão**: o schema `JobTitle` do contrato ganha `updatedAt` (`string`, `format: date-time`, `readOnly`, opcional), o instante da última alteração do cargo, e o presenter (`api/job_title_presenters.py`, `present_job_title`) passa a devolvê-lo a partir de `updated_at`, em UTC, no formato ISO 8601. Vale para todas as respostas que trazem `JobTitle`: lista, consulta, cadastro, edição, troca do cargo superior, inativação, reativação, `getJobTitleAncestors` e `getSectorJobTitles`. Sem migração: a coluna já existe e é preenchida desde a criação.

**Motivo**: FR-013, cenário 1 da história 3 e a seção 7 da Especificação de UX/UI pedem a data da última atualização no detalhe, e nenhuma operação a devolve. Acrescentar um campo opcional à resposta não é decisão de mão única (`AGENTS.md`, "Teste de mão única"). O `users-api`, que consome `JobTitle`, lê só as chaves de que precisa (`infrastructure/clients/org_api_job_title_directory.py`), e o aplicativo ignora as demais.

**Alternativas descartadas**: usar a data do item mais recente de `listJobTitleHistory` (só funciona com `structures.history.read`, que no MVP só o Administrador tem, e depende da SPEC-012); deixar a data de fora (contra o FR-013).

### D3. Inativação no backend: dependência da SPEC-010

**Decisão**: o que a inativação ainda não faz no `org-api` é da [SPEC-010 — Bloqueios de inativação](https://github.com/SURA-Team/SURA/pull/146), que substituiu a TASK-ORG-060: deixar de bloquear por convites pendentes e por cargos inferiores ativos, cancelar os convites pendentes do cargo, religar cada cargo diretamente abaixo ao cargo superior do inativado (ou ao topo), devolver `details.linkedUsersCount` e `details.effects` (`pendingInvitationsCount` e `subordinatesCount`) no 409 e recusar com 503 quando o Serviço de Usuários não responde. Esta spec não altera a inativação no `org-api`, além do `updatedAt` de D2.

O aplicativo e o mock seguem o contrato vigente (D12). Os cenários 1 a 4 da história 4 são verificados por completo no modo de mock e, no modo API, depois do merge da SPEC-010. A notificação a quem enviou o convite depende também do mecanismo de notificações (SPEC-028) e da operação de cancelamento em lote do contrato de Usuários (TASK-DOC-086), como o contrato já registra; o FR-017 já a deixa fora desta spec.

**Alternativa descartada**: trazer a inativação do backend para esta spec (duplicaria a SPEC-010, que já tem spec e escopo).

### D4. Histórico do cargo: dependência da SPEC-012

**Decisão**: `listJobTitleHistory`, a gravação do histórico funcional do cargo (ADR-029) **e** a seção "Histórico recente" do detalhe do cargo no aplicativo são da [SPEC-012 — Histórico da estrutura](https://github.com/SURA-Team/SURA/pull/148): a história 3 e o FR-006 dela entregam a seção, com os frames HIST 03.0 a 03.2, só para quem tem `structures.history.read` sem escopo (FR-008 dela e SPEC-020). Esta spec não cria a seção nem chama `listJobTitleHistory`: o detalhe deixa, depois de "Sobre o cargo", o lugar em que a SPEC-012 a encaixa.

**Proposta à PO** (pendência 2 do plano, ajuste da spec antes do `/speckit-implement`): no FR-013, no estado "Preenchido" e no cenário 1 da história 3, dizer que o "Histórico recente" é entregue pela SPEC-012, como a SPEC-006 fez com o histórico da troca de nome do setor. Sem esse ajuste, o cenário 1 da história 3 fica sem teste nesta spec (princípio VI).

**Motivo**: as duas specs descrevem a mesma seção; entregá-la nas duas duplicaria o componente e o teste, e a SPEC-012 já tem os frames e a regra de permissão.

**Alternativas descartadas**: entregar a seção aqui e a SPEC-012 só o backend (contraria a SPEC-012 como está escrita e separa a tela dos frames dela); gravar aqui o histórico do cargo (anteciparia o desenho que a SPEC-012 define para toda a estrutura).

## Aplicativo

### D5. "Mostrar mais", contagem e barra fixa

**Decisão**: a lista troca a paginação numerada (`Pagination`, `PAGE_SIZE = 6`) pelo carregamento acumulado da seção 4.4 da Especificação de UX/UI, como a lista de propriedades e a de setores da SPEC-006: 10 itens por carga, "Mostrar mais N" e "Mostrando X de Y cargos", sempre em `sortBy=name`, `sortOrder=asc` (FR-001). Um módulo novo, `features/job-titles/job-title-list-pages.js`, tem só os textos com o substantivo "cargo"; as funções sem substantivo (`PROPERTY_LIST_PAGE_SIZE`, `mergePropertyPages` e `hasMoreProperties`) são importadas de `features/properties/property-list-pages.js`. "Mostrar mais" que falha mantém os itens carregados e mostra, abaixo do botão, o aviso "Não foi possível carregar mais itens." com **Tentar novamente**, só para a próxima página (CARG 07.11). Acima da lista ficam "N cargos" e o controle "Ordenar" da seção 4.4, com o critério "Nome" ou "Data" (`sortBy` com `name` ou `createdAt`) e a seta de direção, já entregue depois da conferência de 2026-12-07 (FR-001). A folha "Ordenar cargos" do CARG 07.03 não vale: a tela segue a seção 4.4 (tabela de divergências da spec).

**Adicionar cargo** (desde D18, **Cadastrar cargo**) sai do corpo da lista e vai para a barra fixa no rodapé, só para quem tem as permissões do cadastro (`JOB_TITLE_FORM_PERMISSIONS`), como em `app/properties/index.jsx`. No estado vazio, a ação continua dentro do cartão (CARG 01.3).

**Motivo**: FR-001 e cenário 2 da história 1; reaproveitar o que a lista de propriedades já prova, sem mover código (princípio IX).

**Alternativas descartadas**: copiar o módulo de propriedades (duplicação); mover os auxiliares para uma pasta comum (reorganização, que fica para uma tarefa técnica, como na SPEC-006).

### D6. Filtro de situação

**Decisão**:

- "Situação" passa a ter "Todas" (padrão, `status=all`), "Ativas" (`active`) e "Inativas" (`inactive`). O painel "Filtrar cargos" tem só esse filtro (FR-006); sai o comentário que deixava o filtro "Setor" pendente. A definição do filtro e a montagem dos chips saem de `app/job-titles/index.jsx` para um módulo novo, `features/job-titles/job-title-list-filters.js`, para serem testadas sem renderizar a tela, como `features/properties/property-list-filters.js`.
- "Ver N cargos" usa o `totalItems` de `listJobTitles` com a busca e a situação escolhidas e `pageSize=1` (seção 4.4); na falha, "Ver cargos". "Limpar" volta a "Todas".
- O chip aparece só com "Ativas" ou "Inativas"; **Limpar filtros** volta a "Todas". "Limpar busca", no estado sem resultados, limpa a busca e o filtro, como hoje.
- A tela de Vínculos → Cargos (`app/links/job-titles/index.jsx`), que tem a própria definição do filtro, não muda: continua sem `status` por padrão, só com cargos ativos. Vínculos é da SPEC-008.

As regras e os casos de teste estão em [contracts/regras-do-aplicativo.md](contracts/regras-do-aplicativo.md), seção 1.

**Alternativa descartada**: o filtro por tipo de setor (`sectorType`), que o contrato tem, mas a clarificação de 2026-11-27 deixou para outra spec.

### D7. Card do cargo

**Decisão**: o card (`features/job-titles/components/JobTitleCard`) segue o CARG 01: ícone, nome, seta e situação, com o card inteiro tocável, sem descrição nem **Ver detalhes** (conferência com o Figma de 2026-12-07; até então, o card tinha a descrição e **Ver detalhes**). Não muda: já não mostra setor, código nem quantidade de colaboradores (FR-002 e FR-004). O comentário do componente passa a citar a SPEC-011 no lugar de "o Serviço de Usuários ainda não tem a contagem". Nome longo, emoji e caracteres não latinos quebram linha em até duas linhas, sem cortar o badge (caso de borda), o que entra num teste de renderização.

### D8. Sem conexão

**Decisão** (refeita em 2026-12-09, com os frames CARG 07.13, 07.26, 07.34 e 07.42): a falha de rede (`NETWORK_ERROR` e `REQUEST_TIMEOUT`, de `services/http/client.js`, classificada por `isJobTitleOfflineError` de `features/job-titles/job-title-form-model.js`) mostra uma **faixa de sem conexão** no topo do conteúdo, e não mais um `StateCard` no lugar da tela nem um pop-up. Desde 2026-12-10, cada faixa tem o texto e o comportamento do seu frame, com **Tentar novamente** só onde o frame o mostra ([DEC-096](https://suricatotask.lovable.app/decisoes) q3, que substitui o texto único "Sem conexão. Verifique a internet e tente novamente." da DEC-031 q3 e da DEC-029 q5), e o que já estava na tela continua nela:

- **Lista** (CARG 07.13): "Sem internet. Sua busca continua aqui."; a busca digitada e os cargos já carregados ficam; **Cadastrar cargo** fica desabilitado enquanto a faixa aparece. **Tentar novamente** repete a carga que falhou (a primeira página ou a próxima).
- **Cadastro** (CARG 07.26): "Sem internet. Você pode cadastrar quando a internet voltar.", sem a frase "O rascunho continua salvo" do frame, que não é implementada (spec.md, Clarificações, sessão 2026-12-10), sem botão; o preenchido fica; **Cadastrar cargo** fica desabilitado enquanto a faixa aparece. Enquanto ela aparece, a tela confere a conexão a cada 3 segundos por `isOnline()` de `services/network/network-service.js` (já existe, com o `expo-network`), pelo `features/job-titles/use-reconnect-watch.js`; com conexão, tira a faixa e reabilita o botão, sem reenviar sozinho. Se a falha de rede vier na gravação dos perfis, depois de criado o cargo, vale o resultado "Cargo criado sem perfis" (D9).
- **Detalhe** (CARG 07.34): "Sem internet. Você está vendo os últimos dados carregados."; com o cargo já carregado (a recarga a cada foco falhou), os dados ficam, e **Tentar novamente** recarrega. Sem dados carregados, a falha de rede mostra o erro de carregamento (CARG 07.33), como manda o estado "Offline" da história 3. Pela mesma regra, a lista sem nenhuma página carregada mostra o erro de carregamento (CARG 07.10), até a resposta da UX/UI na [DEC-056](https://suricatotask.lovable.app/decisoes) q2.
- **Inativação** (CARG 07.42): "Sem internet. Não foi possível inativar e nada foi alterado."; a confirmação fecha, nada é alterado, o detalhe continua com a situação ativa, a tela sobe até a faixa, e **Tentar novamente** reabre a confirmação.

A faixa é um componente só das telas de cargo, `features/job-titles/components/JobTitleOfflineBanner`, montado com o `Icon`, o `Text` e o `Button` do Design System; recebe o texto da tela e, só quando há botão, a ação de **Tentar novamente**. Se a SPEC-006 receber merge antes com uma faixa equivalente, esta spec a usa, em vez de criar outra. A faixa aparece só depois de uma falha, como antes; a conferência periódica da conexão existe só enquanto a faixa sem botão aparece (DEC-096 q3).

**Alternativas descartadas**: escutar o estado da rede com `Network.addNetworkStateListener` para mostrar a faixa antes da falha (mais código e mais estados, sem pedido na spec) ou para tirá-la (o serviço `network-service` só oferece `isOnline()`, com a versão do mock; a conferência periódica usa o que já existe); pôr a faixa em `components/ui/` (só as telas de cargo a usam por enquanto; a SPEC-006 decide se a de setores é a mesma).

### D9. Cadastro

**Decisão**:

- O cadastro usa as duas propriedades opcionais que a SPEC-006 acrescenta ao `ReviewStepForm` (D12 dela): o texto de progresso "Etapa X de 2 · cerca de 1 min" e a barra de ação fixa. Se esta spec chegar antes, é ela que as acrescenta, com o mesmo nome e o mesmo comportamento. A T027 da SPEC-006 testa que o cadastro de cargo **não** mostra as duas: esse teste passa a esperar o contrário quando esta spec ligar as propriedades (veja "Conflitos" no plano).
- O resultado "Cargo cadastrado" (CARG 07.18) tem a terceira ação, **Cadastrar outro cargo**, que reinicia o formulário com uma chave nova, como `app/properties/new.jsx`. O texto continua o da seção 3.3 das Mensagens, sem setor e sem código. Desde 2026-12-10 o resultado é um card na própria página, e não mais um pop-up (veja os ajustes de 2026-12-10).
- O cadastro aberto pelos botões de Vínculos (`app/links/job-titles/index.jsx`, `app/links/job-titles/[id].jsx` e `app/links/sectors/[id].jsx`) já é a mesma rota, `/job-titles/new` (FR-012 e cenário 8 da história 2). Não muda nesta spec; a volta a Vínculos → Setores com o cargo novo marcado é da SPEC-008 (FR-018 e cenário 4 da história 4 dela).
- Sem mudança na gravação em duas etapas nem na lista de perfis sem o `admin` (FR-010).
- **Ajustes de 2026-12-09 (CARG 07.14 a 07.26):**
  - o campo "Perfis do cargo" deixa de ser a lista de caixas de seleção (`CheckboxGroup`) e passa a abrir a folha inferior "Perfis do cargo", de seleção múltipla, com **Confirmar (N)**; os perfis escolhidos aparecem em chips no campo (CARG 07.15 e 07.16; D16);
  - a validação usa os textos da seção 3.4 das Mensagens: o aviso acima dos campos ("Corrija os campos destacados…" ou "Corrija o campo destacado…", também no nome já usado), "Campo obrigatório." no nome e "Selecione uma opção válida." nos perfis (CARG 07.19 e 07.21, tabela de divergências da spec). Desde 2026-12-11, os textos são os do frame (D18);
  - no envio, **Voltar** fica desabilitado junto com o botão "Enviando…" (CARG 07.20);
  - a falha genérica de `createJobTitle` deixa de ser pop-up e passa a aviso na etapa de revisão, "Não foi possível salvar. Tente novamente.", com **Cadastrar cargo** disponível para tentar de novo (CARG 07.22);
  - a falha de `replaceJobTitleRoles`, inclusive de rede, deixa de abrir o pop-up "Perfis não gravados" e passa ao resultado "Cargo criado sem perfis" do CARG 07.23, com **Concluir em Vínculos → Cargos** (`/links/job-titles/{id}`) e **Ver cargo** (`/job-titles/{id}`); um perfil recusado cai nele também, porque o cargo já foi criado;
  - o pop-up "Cargo cadastrado" ganha o resumo com os perfis e a situação, mantendo o texto da seção 3.3 das Mensagens e as três ações (CARG 07.18);
  - a recusa por falta de permissão usa o pop-up "Sem permissão para esta ação" com **Entendi** e o texto "Seu perfil não permite cadastrar cargos. Fale com o administrador do SURA." (CARG 07.25; seção 3.1 das Mensagens);
  - o subtítulo e a etapa concluída seguem o CARG 07.14 e o 07.17; o aviso "Continuar de onde parou?" (CARG 07.24) é do rascunho e está fora desta spec (D10).
- **Ajustes de 2026-12-10 (respostas da UX/UI; DEC-096):**
  - o texto acima do indicador é "cerca de 1 min" nas duas etapas, como nos frames; "última etapa" vinha dos frames antigos VINC 07.3 e 07.4;
  - "Cargo cadastrado" (CARG 07.18) e "Cargo criado sem perfis" (CARG 07.23) deixam de ser pop-ups e passam a um card na própria página, no lugar do formulário, com as mesmas ações (`features/job-titles/components/JobTitleResultCard`);
  - o "Cargo criado sem perfis" usa o texto do frame, "\"{nome}\" foi cadastrado, mas os perfis não foram salvos. Sem perfil, o cargo não pode ser usado em convites.", no lugar do da seção 6.3 das Mensagens de Vínculos (tabela de divergências da spec);
  - sem conexão ao abrir o cadastro, antes de carregar as permissões e os perfis, a tela mostra o erro de carregamento, "Verifique sua conexão e tente novamente.", com **Tentar novamente** (seção 4.1 da especificação de UX/UI).
- **Cancelar** sai do cadastro sem pop-up de descarte e sem guardar rascunho, mesmo com o formulário alterado (DEC-099 q2; D10).

**Alternativa descartada**: copiar o texto de progresso no cadastro de cargo (repetiria o padrão em cada cadastro, como a SPEC-006 já descartou).

### D10. Cadastro sem rascunho, e "Cancelar" sem pop-up

**Decisão** (PO e UX/UI, [DEC-099](https://suricatotask.lovable.app/decisoes) q1 e q2, 2026-12-10): o rascunho do cadastro ("Rascunho salvo" e "Continuar de onde parou?", CARG 07.24) está fora desta spec. Ele só volta depois do merge da [SPEC-014 — Rascunho dos formulários](https://github.com/SURA-Team/SURA/pull/194), com o parecer do Jurídico. Até lá, **Cancelar** no cadastro sai sem pop-up de descarte e sem guardar nada no aparelho (estado "Confirmação" da história 2), mesmo com campos preenchidos.

O código do cadastro e o teste da T026 ainda pedem a confirmação do descarte, como este plano previa antes da DEC-099; a T032 corrige os dois. A edição de cargo (TASK-ORG-044) não muda: **Cancelar** com alterações continua com "Descartar alterações?".

**Alternativas descartadas**: ligar o cadastro à SPEC-014 nesta spec (prenderia a entrega ao merge dela e ao parecer); criar aqui um rascunho só para cargo (duplicaria a SPEC-014 e anteciparia a avaliação do Jurídico registrada nas premissas da spec).

### D11. Detalhe

**Decisão** (refeita em 2026-12-09, com os frames CARG 07.27 a 07.35 e 07.43, a DEC-055 q1 e a DOC-070 q5). De cima para baixo:

- O topo da tela (identificação), com nome, badge de situação e data da última atualização ("Atualizado em DD/MM/AAAA", de `updatedAt`, D2, no fuso do aparelho; sem `updatedAt`, servidor anterior a esta spec, a data não aparece). O código atual, que põe a data num card "Resumo do cargo" e **Editar cargo** no card do nome (CARG 03), passa a seguir o CARG 07.27.
- "Sobre o cargo", sempre presente: com descrição, o texto; sem descrição, "Nenhuma descrição informada." (CARG 07.28), em vez de esconder o card.
- O card "Perfis do cargo", só para quem tem `users.roles.read` (D15).
- O ponto em que a SPEC-012 encaixa o "Histórico recente" (D4).
- O card de ação, só para quem tem `structures.jobTitles.update` (desde 2026-12-10, um card próprio com o título da ação, como nos frames): no cargo ativo, "Inativar cargo" com a explicação do efeito (a mensagem da confirmação da seção 6.2 das Mensagens, DEC-031 q2, e não o texto do frame) e **Inativar**; no cargo inativo, só "Reativar cargo", com o texto do CARG 07.29 e **Reativar** (FR-023; D13).
- A barra de ação fixa com **Editar cargo**, só com `structures.jobTitles.update` **e** cargo ativo (CARG 07.27). No cargo inativo, não há **Editar cargo** em lugar nenhum da tela (CARG 07.29; DOC-070 q5): a situação já não muda pela edição. A rota `/job-titles/{id}/edit` não muda; só deixa de ser oferecida para o cargo inativo.
- Quem só lê (sem `structures.jobTitles.update`) vê o detalhe sem o card de ações e sem a barra fixa (CARG 07.30). O pop-up "Sem permissão para esta ação" com **Entendi** e o texto da seção 3.1 das Mensagens ("Seu perfil não permite editar ou inativar cargos. Fale com o administrador do SURA.") fica para a recusa do servidor com `FORBIDDEN` (CARG 07.35).
- Carregamento: o esqueleto com o texto "Carregando" da seção 3.2 das Mensagens (CARG 07.31). Cargo inexistente: título, texto e **Voltar à lista** da seção 3.2 das Mensagens (CARG 07.32). Falha de carregamento: "Não foi possível carregar o cargo" com **Tentar novamente** (CARG 07.33). Sem conexão: D8.

### D12. Inativação no aplicativo

**Decisão**:

- A confirmação (CARG 07.36) usa os botões **Sim, inativar** e **Manter ativo**, da spec (FR-015 e estado "Confirmação" da história 4). As Mensagens dizem **Inativar** e **Cancelar** na seção 6.2: é divergência a resolver pela UX/UI (veja "Pendências" no plano). O botão de confirmação fica em andamento e sem toque duplo enquanto a resposta não chega. A confirmação não informa quantos convites serão cancelados: o contrato não tem consulta prévia dessa contagem (pendência de `inactivateJobTitle`, até a TASK-UX-022), e a spec não a pede. A SPEC-010 pede essa contagem na confirmação (veja "Conflitos" no plano).
- O bloqueio (CARG 07.39, `JOB_TITLE_HAS_LINKED_USERS`) usa os textos da seção 6.2 das Mensagens: a mensagem de `{n}` = `details.linkedUsersCount`, no singular ou no plural; o complemento dos convites só com `details.effects.pendingInvitationsCount` maior que zero; o complemento dos cargos inferiores só com `details.effects.subordinatesCount` maior que zero, na forma "abaixo do cargo superior dele" ou, com `parentJobTitleId` nulo no cargo carregado, "ao topo da hierarquia". A soma de ocupantes e convites que a tela faz hoje sai.
- As ações do bloqueio são **Ver colaboradores**, que abre `/users?jobTitleId={id}`, e **Entendi**.
- A lista de usuários (`app/users/index.jsx`) passa a ler o parâmetro de rota `jobTitleId` e a aplicá-lo como filtro inicial, com o chip, usando o filtro `jobTitleId` que `features/users/user-list-model.js` já tem. A SPEC-005 e a SPEC-006 fazem o mesmo com `propertyId` e `sectorId` (veja "Conflitos" no plano).
- Sai o tratamento de `JOB_TITLE_HAS_ACTIVE_SUBORDINATES` e a função `describeJobTitleSubordinatesBlock`: o contrato não tem mais esse código, e os cargos inferiores não bloqueiam.
- Enquanto a resposta não chega, a confirmação mostra o ícone de carregamento, o botão "Inativando…" e **Manter ativo** desabilitados (CARG 07.37).
- `SERVICE_UNAVAILABLE` (503) e a falha genérica mostram o pop-up "Não foi possível salvar", com o texto "Não foi possível salvar. Tente novamente. Nada foi alterado e o cargo continua ativo.", **Tentar novamente**, que reabre a confirmação, e **Fechar**; o cargo é recarregado e continua ativo (CARG 07.40, ajustado em 2026-12-09).
- `JOB_TITLE_ALREADY_INACTIVE` mostra o pop-up "Este cargo já foi inativado" com **Ver situação atual**, que recarrega o detalhe ao ser tocado, sem erro confuso (CARG 07.41 e caso de borda, ajustado em 2026-12-09). Antes, a tela recarregava primeiro e mostrava "Cargo já inativo".
- Sem conexão: a faixa do D8 (CARG 07.42).
- No sucesso, o aviso "Cargo inativado." (seção 3.3) e o detalhe com a situação inativa, o card "Reativar cargo" e sem **Inativar cargo** nem **Editar cargo** (CARG 07.38).
- O mock passa a seguir o contrato: bloqueia só por ocupantes ativos, devolve `details.linkedUsersCount` e `details.effects` (`pendingInvitationsCount` e `subordinatesCount`, presentes mesmo com zero); ao inativar, passa os cargos diretamente abaixo ao cargo superior do inativado, ou ao topo, e zera os convites pendentes do cargo nas fixtures. Ganha também o interruptor de fixture do Serviço de Usuários fora do ar (503), como a SPEC-006 (D8 dela).

### D13. Reativação

**Decisão**: o FR-023 diz que o aplicativo não oferece a reativação nesta entrega, mas o detalhe já a oferece desde a TASK-ORG-024 (**Reativar cargo**, com a confirmação da seção 6.4 das Mensagens, `JOB_TITLE_ALREADY_ACTIVE` e o aviso "Cargo reativado."). A clarificação de 2026-11-27 foi respondida como se a reativação ainda não existisse.

O plano segue a spec como está: o botão **Reativar cargo**, `confirmActivation` e os pop-ups de reativação saem do detalhe; o serviço de cliente (`activateJobTitle` nas três implementações) fica, porque a operação continua no contrato e a spec própria da reativação vai usá-lo.

**Proposta à PO** (pendência 1 do plano, bloqueia o `/speckit-implement` desta parte): manter a reativação já entregue e trocar o FR-023 por "Esta spec não altera a reativação de cargo, já entregue pela TASK-ORG-024; os frames dela ficam com a UX/UI". Motivo: retirar uma função entregue deixa o cargo inativado por engano sem volta no aplicativo, dá trabalho para desfazer depois e contraria a regra de descrever só o que falta. Se a PO aprovar, esta decisão vira "sem mudança" e as tarefas de retirada saem do `tasks.md`.

**Resposta** ([DEC-030](https://suricatotask.lovable.app/decisoes) q1, 2026-12-03): a PO aprovou a proposta. A reativação fica como está, e **Reativar cargo** passa ao bloco de ações do cargo inativo (D11); nada é retirado.

### D14. Permissões e acessibilidade

**Decisão**: sem permissão nova. A lista e o detalhe pedem `structures.jobTitles.read`, e o card "Perfis do cargo" do detalhe, também `users.roles.read`, que já existe (D15; FR-020); o cadastro, as permissões de `JOB_TITLE_FORM_PERMISSIONS` (`structures.jobTitles.create`, a leitura de perfis e `users.jobTitleRoles.update`); a edição e a inativação, `structures.jobTitles.update` (FR-020 e decisão de 2026-10-28, TASK-DOC-051). A spec fala em "Administrador" no FR-015 e na história 4; o código confere a permissão, e não o perfil, como a Matriz de permissões manda.

Acessibilidade (FR-022): o badge já tem texto; as mensagens de validação já são associadas ao campo pelo `ReviewStepForm`; o `AppModal` já recebe e devolve o foco. Entram os anúncios do carregamento da lista ("Carregando cargos…") e do resultado de "Mostrar mais" a tecnologias assistivas, como a lista de propriedades.

### D15. Perfis do cargo no detalhe (DEC-055 q1)

**Decisão**:

- **Leitura.** O detalhe chama `getJobTitleRoles(jobTitleId)` de `services/job-title-roles/job-title-roles-service.js`, que já existe e já é usado por Vínculos → Cargos e pela transferência de usuário. A operação está no [Contrato OpenAPI de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml), `IMPLEMENTADO`, com `x-sura-permissao: users.roles.read`: nenhum contrato muda. A chamada só é feita para quem tem `users.roles.read` (`PERMISSIONS.ROLES_READ`); sem ela, o card não aparece e o Serviço de Usuários não é chamado, como no bloco de perfis de Vínculos → Cargos (ORG-045 q3).
- **Momento.** `getJobTitle` e `getJobTitleRoles` saem juntas em `loadDetails`, a cada foco da tela, e o detalhe aparece quando as duas terminam (`Promise.allSettled`). Só a falha de `getJobTitle` leva aos estados de erro da tela; a de `getJobTitleRoles` fica no card. A espera é limitada pelo tempo máximo do cliente HTTP. Ao voltar de Vínculos → Cargos com os perfis alterados, o card já mostra a lista nova.
- **Card** (`features/job-titles/components/JobTitleRolesCard`, novo): `Card` com o título "Perfis do cargo" e um chip do Design System por perfil, com o `name` do perfil, em ordem alfabética, como em Vínculos → Cargos. Fica depois de "Sobre o cargo" e antes do card de ações (CARG 07.27), também no cargo inativo (CARG 07.29) e para quem só lê (CARG 07.30).
- **Falha** (CARG 07.43): qualquer falha de `getJobTitleRoles` (503, outro erro do servidor, `NETWORK_ERROR` ou `REQUEST_TIMEOUT`) mostra o card com "Perfis indisponíveis no momento.", sem ação; o resto do detalhe aparece normalmente (FR-014). A exceção é `FORBIDDEN`, quando a permissão foi retirada depois do login: o card não aparece, como sem `users.roles.read`. A próxima recarga (foco ou **Tentar novamente** da faixa) tenta de novo.
- **Cargo sem perfil.** `getJobTitleRoles` devolve lista vazia para o cargo cuja segunda etapa do cadastro falhou. O card vazio segue a [DEC-056](https://suricatotask.lovable.app/decisoes) q1 e os frames CARG 07.44 (com **Concluir em Vínculos → Cargos**, para quem tem `users.jobTitleRoles.update`) e 07.45 (só leitura), desenhados em 2026-12-10; o texto "Nenhum perfil definido." deixou de ser provisório.
- **Mock.** `getJobTitleRoles` do mock (`services/job-title-roles/job-title-roles-service.mock.js`) passa a responder 503 `SERVICE_UNAVAILABLE` quando o interruptor do Serviço de Usuários fora do ar (`setMockJobTitleUsersServiceAvailable(false)`, de `services/mocks/fixtures/job-titles-fixtures.js`) está desligado, o mesmo que já faz a inativação responder 503 (D12). Um interruptor só representa o Serviço de Usuários fora do ar nas telas de cargo.
- **SC-006.** A lista continua sem chamar o Serviço de Usuários. O detalhe chama só `getJobTitleRoles`, e a falha dela não impede a tela de abrir.

**Motivo**: é o que a DEC-055 q1 decidiu, com a operação e a permissão que já existem. Esperar as duas chamadas evita um estado de carregamento só do card, que nenhum frame desenha.

**Alternativas descartadas**: mostrar o detalhe assim que `getJobTitle` responde e carregar o card depois (precisaria de um estado de carregamento do card, que a UX/UI não desenhou); tratar `FORBIDDEN` como indisponível (diria "indisponível" a quem não pode ver os perfis); um interruptor próprio para os perfis no mock (dois interruptores para o mesmo serviço fora do ar).

### D16. Folha de seleção múltipla dos perfis

**Decisão**: o `OptionSheet` de `components/ui/` ganha um modo opcional de seleção múltipla, para a folha "Perfis do cargo" do CARG 07.15: com as propriedades novas `selectedValues` e `onConfirm`, a folha marca e desmarca opções e mostra **Confirmar (N)**, que entrega a lista escolhida; sem elas, a folha se comporta como hoje, de escolha única. O campo "Perfis do cargo" de `features/job-titles/components/JobTitleDataFields` troca o `CheckboxGroup` por um campo que abre essa folha e mostra os perfis escolhidos em chips (CARG 07.16), sem o `admin` (`toRoleOptions`, como hoje). A validação continua no `job-title-form-model.js`.

**Motivo**: o Design System já tem a folha inferior; a seleção múltipla é uma variação dela, sem dependência nova (princípio IX).

**Alternativas descartadas**: uma folha própria em `features/job-titles/` (duplicaria a base da folha); manter o `CheckboxGroup` (contraria o frame).

### D17. Aparência dos frames de cargo nos componentes compartilhados

**Decisão**: na conferência com o Figma de 2026-12-10, os componentes de `components/ui/` usados pelas telas de cargo ganham aparências opcionais, e o padrão de hoje continua: `SearchFilterBar` (`appearance` `PILL`, `filterActive`, `onClear` e `highlightOnFocus`), `FilterPanel` (`presentation` `SHEET`), `FilterChips` (`appearance` `FILLED`), `Stepper` (`variant` `BARS`), `ReviewStepForm` (`stepperVariant`, `progressHint`, `backIconColor` e `disabledAppearance`), `OptionSheet` (`appearance` `CHECKLIST`, `subtitle` e `note`), `AppModal` (`iconBackground` e `titleStyle`), `Button` (`disabledAppearance` `NEUTRAL`), `StateCard` (tom `NEUTRAL`), `PageHeading` (`backIconColor`), `TextField` (`errorStyle`), `SearchField` (`highlightOnFocus`), `Chip` (`textStyle` e o ícone do "x") e os ícones `lock-dot`, `x-circle` e `x`. Só as telas de cargo ligam essas opções (T090).

**Motivo**: os frames de cargo usam o mesmo Design System das outras telas, mas mudar os componentes no aplicativo todo altera telas de outras specs e depende da UX/UI e do Tech Lead (escolha do João em 2026-12-10). Com as opções, levar a aparência às outras telas é trocar uma propriedade.

**Alternativas descartadas**: mudar os componentes no aplicativo todo nesta spec (altera telas de outras specs sem decisão); componentes próprios em `features/job-titles/` (duplicariam a base).

> **PENDENTE (UX/UI e Tech Lead):** usar essas aparências no aplicativo todo; e o cabeçalho com busca e sino (a maioria dos frames) ou só com o menu (CARG 07.44 e 07.45). O ícone "+" do botão da lista saiu com D18.

### D18. Conferência com o Figma de 2026-12-11: ícones, acabamento e textos do frame

**Decisão**: na conferência com o Figma de 2026-12-11, a pedido do João, as telas de cargo seguem o frame também onde D17 não chegou. Como em D17, só as telas de cargo mudam:

- **Ícones**: o `Icon` de `components/ui/` ganha o conjunto opcional Phosphor Regular (`ICON_SETS.PHOSPHOR`), ligado por contexto (`IconSetProvider`) em `app/job-titles/_layout.jsx`. Os desenhos ficam em `components/ui/Icon/phosphor-regular.js`, com a licença MIT do Phosphor no topo, e cada nome de ícone do aplicativo aponta para o desenho equivalente, por exemplo `search` para `magnifying-glass`, `filter` para `funnel-simple`, `wifi-off` para `wifi-slash` e `loader` para `spinner`. Um nome sem equivalente continua com o desenho de hoje. Cada desenho foi conferido com os vetores dos frames.
- **Acabamento**: `PageHeading`, `ReviewStepForm`, `InlineNotice`, `StateCard`, `SearchField`, `Card`, `AppModal` e `TextField` ganham a aparência opcional `FRAME`: texto secundário em cinza, como "Nome, perfis e descrição." e o subtítulo da página, os cantos e os espaços dos frames. As variações que só as telas de cargo usam mudam sem opção nova: `FilterPanel` em folha, `FilterChips` preenchido, `OptionSheet` com caixas de seleção, `SearchFilterBar` em pílula, `Stepper` em barras e `Toast`.
- **Textos**: a lista mostra "Ordenar: Nome" ou "Ordenar: Data" (CARG 07.01 e 07.02), o botão **Cadastrar cargo**, sem o ícone "+" (CARG 07.01 e 07.08), e "Mostrar mais" de fundo transparente. O cadastro usa "Preencha os campos destacados para continuar.", "Informe o nome do cargo." e "Escolha pelo menos um perfil." (CARG 07.19), e o nome já usado mostra só o erro do campo (CARG 07.21). A edição, que não tem frame, usa a mesma mensagem no nome e o mesmo acabamento de cores e cantos.
- Ficam como estão, de propósito: o campo de busca focado continua com 48 de altura, e não os 50 do frame, para a lista não pular ao tocar na busca; e o espaço abaixo da barra fixa segue a área segura do aparelho.

**Motivo**: o João conferiu as telas com o Figma e pediu que ficassem iguais aos frames. Os textos contrariam a seção 7.1 da especificação de UX/UI e a seção 3.4 das Mensagens, que estão aprovadas; o conflito fica registrado na seção dos frames da spec, para a UX/UI decidir.

**Alternativas descartadas**: mudar os ícones e o acabamento no aplicativo todo (altera telas de outras specs sem decisão, como em D17); o pacote `phosphor-react-native` como dependência nova, que traria centenas de ícones para usar 22 (princípio IX).

> **PENDENTE (UX/UI):** atualizar a seção 7.1 da especificação de UX/UI e a seção 3.4 das Mensagens com os textos do frame, ou pedir a volta aos textos aprovados; e validar o aviso no singular, "Preencha o campo destacado para continuar.", que nenhum frame mostra.

> **PENDENTE (UX/UI e Tech Lead):** usar os ícones Phosphor e a aparência `FRAME` no aplicativo todo, como em D17.

## Itens conferidos sem mudança

- Código `CAR-xxxx`: gerado depois das validações e nunca exibido (RN-ORG-88, RN-ORG-109 e RN-ORG-110).
- Unicidade do nome sem diferenciar caixa e com espaços nas pontas retirados (`name_key` e `JobTitleInput`); dois cadastros simultâneos com o mesmo nome: o segundo recebe `JOB_TITLE_ALREADY_EXISTS` pela restrição `UNIQUE` (RN-ORG-78 e RN-ORG-81).
- Cargo sem perfil não recebe convite (FR-010): o convite é recusado com `JOB_TITLE_WITHOUT_ROLES` pelo Serviço de Usuários, conforme o [Contrato OpenAPI de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml); sem tarefa nesta spec.
- Cadastro sem setor e no topo da árvore; o cargo superior é definido em Vínculos → Cargos (ADR-030, TASK-ORG-048).
- Edição de cargo (TASK-ORG-044), sem conflito de edição (FR-021).
- Exclusão de cargo: o aplicativo não a oferece (FR-019); `deleteJobTitle` continua no serviço.
- Auditoria de criação e inativação (`JOB_TITLE_CREATED` e `JOB_TITLE_INACTIVATED`, ADR-008) e logs JSON com correlação.
