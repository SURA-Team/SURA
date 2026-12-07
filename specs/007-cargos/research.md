# Pesquisa: Cargos — lista, cadastro, detalhe e inativação

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-03

Decisões técnicas da SPEC-007, tomadas depois de conferir o código da `dev` (merge de 2026-12-03 na branch da spec) contra a spec e o [Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml). Cada decisão traz o que foi escolhido, o motivo e as alternativas descartadas. Os caminhos de código são relativos a `services/org-api/src/org_api/` (backend) e a `apps/mobile/src/` (aplicativo).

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

**Decisão**: a lista troca a paginação numerada (`Pagination`, `PAGE_SIZE = 6`) pelo carregamento acumulado da seção 4.4 da Especificação de UX/UI, como a lista de propriedades e a de setores da SPEC-006: 10 itens por carga, "Mostrar mais N" e "Mostrando X de Y cargos", sempre em `sortBy=name`, `sortOrder=asc` (FR-001). Um módulo novo, `features/job-titles/job-title-list-pages.js`, tem só os textos com o substantivo "cargo"; as funções sem substantivo (`PROPERTY_LIST_PAGE_SIZE`, `mergePropertyPages` e `hasMoreProperties`) são importadas de `features/properties/property-list-pages.js`. "Mostrar mais" que falha mantém os itens carregados e oferece **Tentar novamente** só para a próxima página. A lista não ganha o controle "Ordenar", que a spec não pede.

**Adicionar cargo** sai do corpo da lista e vai para a barra fixa no rodapé, só para quem tem as permissões do cadastro (`JOB_TITLE_FORM_PERMISSIONS`), como em `app/properties/index.jsx`. No estado vazio, a ação continua dentro do cartão (CARG 01.3).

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

**Decisão**: a falha de rede (`NETWORK_ERROR` e `REQUEST_TIMEOUT`, de `services/http/client.js`) passa a ser tratada como estado offline nas telas de cargo, como a SPEC-006 faz em setores (D11 dela). Na lista e no detalhe, aparece um `StateCard` com o ícone `offline` e **Tentar novamente**; a busca digitada é mantida. No cadastro e na inativação, a ação mostra o aviso de sem conexão, nada é alterado no servidor, e o formulário mantém o que foi preenchido. Se a falha de rede vier na gravação dos perfis, depois de criado o cargo, vale o pop-up "Perfis não gravados", que já existe.

O texto provisório é o mesmo da SPEC-006 ("Sem conexão. Verifique a internet e tente novamente."), marcado `PENDENTE` até a UX/UI defini-lo nas Mensagens. Se a SPEC-006 receber merge antes, esta spec importa a mesma constante e a mesma função de classificação do erro, em vez de criar outra.

### D9. Cadastro

**Decisão**:

- O cadastro usa as duas propriedades opcionais que a SPEC-006 acrescenta ao `ReviewStepForm` (D12 dela): o texto de progresso "Etapa X de 2 · cerca de 1 min" e a barra de ação fixa. Se esta spec chegar antes, é ela que as acrescenta, com o mesmo nome e o mesmo comportamento. A T027 da SPEC-006 testa que o cadastro de cargo **não** mostra as duas: esse teste passa a esperar o contrário quando esta spec ligar as propriedades (veja "Conflitos" no plano).
- O pop-up "Cargo cadastrado" (CARG 02.8) ganha a terceira ação, **Cadastrar outro cargo**, pelo `tertiaryAction` do `AppModal`, que reinicia o formulário com uma chave nova, como `app/properties/new.jsx`. O texto continua o da seção 3.3 das Mensagens, sem setor e sem código.
- O cadastro aberto pelos botões de Vínculos (`app/links/job-titles/index.jsx`, `app/links/job-titles/[id].jsx` e `app/links/sectors/[id].jsx`) já é a mesma rota, `/job-titles/new` (FR-012 e cenário 8 da história 2). Não muda nesta spec; a volta a Vínculos → Setores com o cargo novo marcado é da SPEC-008 (FR-018 e cenário 4 da história 4 dela).
- Sem mudança na gravação em duas etapas, na lista de perfis sem o `admin`, na validação nem no pop-up "Perfis não gravados" (FR-010). Um perfil recusado por `replaceJobTitleRoles` cai nesse pop-up, porque o cargo já foi criado.
- Enquanto o rascunho não existe (D10), **Cancelar** com o formulário alterado continua pedindo confirmação do descarte, para não perder o que foi preenchido. Com o rascunho, **Cancelar** sai sem pop-up e mantém o rascunho (seção 4.5).

**Alternativa descartada**: copiar o texto de progresso no cadastro de cargo (repetiria o padrão em cada cadastro, como a SPEC-006 já descartou).

### D10. Rascunho: dependência da SPEC-014

**Decisão**: o mecanismo de rascunho é da [SPEC-014 — Rascunho de formulários](https://github.com/SURA-Team/SURA/pull/149). Esta spec faz a ligação do cadastro de cargo ("Rascunho salvo", "Continuar de onde parou?" e o rascunho mantido em **Cancelar**) depois do merge da SPEC-014. Os perfis escolhidos entram no rascunho junto com o nome e a descrição; o rascunho não tem dado pessoal.

Por isso, o "Rascunho salvo" do FR-007 e o cenário 6 da história 2 dependem da SPEC-014. Se o resto da spec estiver pronto e a SPEC-014 não tiver recebido merge, vale a regra 9 da seção Spec-Driven Development do `AGENTS.md`: travado há mais de 3 dias úteis, o cenário sai e vira spec de continuação, com a aprovação de quem responde pelo papel de PO.

**Alternativa descartada**: criar aqui um rascunho só para cargo (duplicaria a SPEC-014 e anteciparia a avaliação do Jurídico registrada nas premissas da spec).

### D11. Detalhe

**Decisão**:

- O cartão de resumo fica com nome e badge de situação, sem as ações.
- "Sobre o cargo" mostra a descrição e a data da última atualização ("Atualizado em DD/MM/AAAA", de `updatedAt`, D2, no fuso do aparelho). Sem descrição, a linha da descrição não aparece, em vez de um valor vazio; sem `updatedAt` (servidor anterior a esta spec), a linha da data não aparece. Sai a linha "Situação", que repete o badge.
- "Histórico recente" fica com a SPEC-012, conforme D4.
- No fim da tela, para quem tem `structures.jobTitles.update`, o bloco de ações: **Editar cargo** sempre e, no cargo ativo, **Inativar cargo**, com a explicação do efeito. A explicação usa, provisoriamente, a mensagem da confirmação da seção 6.2 das Mensagens, até a UX/UI desenhar o bloco, como a SPEC-006 fez em setores (D14 dela). No cargo inativo, o bloco mostra só **Editar cargo** (veja D13).
- Sem `structures.jobTitles.update`, o bloco não aparece. O pop-up "Sem permissão para esta ação" (CARG 07) continua para a recusa do servidor com `FORBIDDEN`.
- O detalhe não chama o Serviço de Usuários (FR-014 e SC-006): continua só com `getJobTitle`.

### D12. Inativação no aplicativo

**Decisão**:

- A confirmação (CARG 03.1) usa os botões **Sim, inativar** e **Manter ativo**, da spec (FR-015 e estado "Confirmação" da história 4). As Mensagens dizem **Inativar** e **Cancelar** na seção 6.2: é divergência a resolver pela UX/UI (veja "Pendências" no plano). O botão de confirmação fica em andamento e sem toque duplo enquanto a resposta não chega. A confirmação não informa quantos convites serão cancelados: o contrato não tem consulta prévia dessa contagem (pendência de `inactivateJobTitle`, até a TASK-UX-022), e a spec não a pede. A SPEC-010 pede essa contagem na confirmação (veja "Conflitos" no plano).
- O bloqueio (CARG 03.2, `JOB_TITLE_HAS_LINKED_USERS`) usa os textos da seção 6.2 das Mensagens: a mensagem de `{n}` = `details.linkedUsersCount`, no singular ou no plural; o complemento dos convites só com `details.effects.pendingInvitationsCount` maior que zero; o complemento dos cargos inferiores só com `details.effects.subordinatesCount` maior que zero, na forma "abaixo do cargo superior dele" ou, com `parentJobTitleId` nulo no cargo carregado, "ao topo da hierarquia". A soma de ocupantes e convites que a tela faz hoje sai.
- As ações do bloqueio são **Ver colaboradores**, que abre `/users?jobTitleId={id}`, e **Entendi**.
- A lista de usuários (`app/users/index.jsx`) passa a ler o parâmetro de rota `jobTitleId` e a aplicá-lo como filtro inicial, com o chip, usando o filtro `jobTitleId` que `features/users/user-list-model.js` já tem. A SPEC-005 e a SPEC-006 fazem o mesmo com `propertyId` e `sectorId` (veja "Conflitos" no plano).
- Sai o tratamento de `JOB_TITLE_HAS_ACTIVE_SUBORDINATES` e a função `describeJobTitleSubordinatesBlock`: o contrato não tem mais esse código, e os cargos inferiores não bloqueiam.
- `SERVICE_UNAVAILABLE` (503) mostra "Não foi possível salvar. Tente novamente." (seção 3.2 das Mensagens), recarrega o cargo e mantém a situação ativa.
- `JOB_TITLE_ALREADY_INACTIVE` continua recarregando o cargo e mostrando o pop-up "Cargo já inativo", sem erro confuso (caso de borda).
- No sucesso, o aviso "Cargo inativado." (seção 3.3) e o detalhe com a situação inativa e sem **Inativar cargo**, como hoje.
- O mock passa a seguir o contrato: bloqueia só por ocupantes ativos, devolve `details.linkedUsersCount` e `details.effects` (`pendingInvitationsCount` e `subordinatesCount`, presentes mesmo com zero); ao inativar, passa os cargos diretamente abaixo ao cargo superior do inativado, ou ao topo, e zera os convites pendentes do cargo nas fixtures. Ganha também o interruptor de fixture do Serviço de Usuários fora do ar (503), como a SPEC-006 (D8 dela).

### D13. Reativação

**Decisão**: o FR-023 diz que o aplicativo não oferece a reativação nesta entrega, mas o detalhe já a oferece desde a TASK-ORG-024 (**Reativar cargo**, com a confirmação da seção 6.4 das Mensagens, `JOB_TITLE_ALREADY_ACTIVE` e o aviso "Cargo reativado."). A clarificação de 2026-11-27 foi respondida como se a reativação ainda não existisse.

O plano segue a spec como está: o botão **Reativar cargo**, `confirmActivation` e os pop-ups de reativação saem do detalhe; o serviço de cliente (`activateJobTitle` nas três implementações) fica, porque a operação continua no contrato e a spec própria da reativação vai usá-lo.

**Proposta à PO** (pendência 1 do plano, bloqueia o `/speckit-implement` desta parte): manter a reativação já entregue e trocar o FR-023 por "Esta spec não altera a reativação de cargo, já entregue pela TASK-ORG-024; os frames dela ficam com a UX/UI". Motivo: retirar uma função entregue deixa o cargo inativado por engano sem volta no aplicativo, dá trabalho para desfazer depois e contraria a regra de descrever só o que falta. Se a PO aprovar, esta decisão vira "sem mudança" e as tarefas de retirada saem do `tasks.md`.

**Resposta** ([DEC-030](https://suricatotask.lovable.app/decisoes) q1, 2026-12-03): a PO aprovou a proposta. A reativação fica como está, e **Reativar cargo** passa ao bloco de ações do cargo inativo (D11); nada é retirado.

### D14. Permissões e acessibilidade

**Decisão**: sem mudança de permissão. A lista e o detalhe pedem `structures.jobTitles.read`; o cadastro, as permissões de `JOB_TITLE_FORM_PERMISSIONS` (`structures.jobTitles.create`, a leitura de perfis e `users.jobTitleRoles.update`); a edição e a inativação, `structures.jobTitles.update` (FR-020 e decisão de 2026-10-28, TASK-DOC-051). A spec fala em "Administrador" no FR-015 e na história 4; o código confere a permissão, e não o perfil, como a Matriz de permissões manda.

Acessibilidade (FR-022): o badge já tem texto; as mensagens de validação já são associadas ao campo pelo `ReviewStepForm`; o `AppModal` já recebe e devolve o foco. Entram os anúncios do carregamento da lista ("Carregando cargos…") e do resultado de "Mostrar mais" a tecnologias assistivas, como a lista de propriedades.

## Itens conferidos sem mudança

- Código `CAR-xxxx`: gerado depois das validações e nunca exibido (RN-ORG-88, RN-ORG-109 e RN-ORG-110).
- Unicidade do nome sem diferenciar caixa e com espaços nas pontas retirados (`name_key` e `JobTitleInput`); dois cadastros simultâneos com o mesmo nome: o segundo recebe `JOB_TITLE_ALREADY_EXISTS` pela restrição `UNIQUE` (RN-ORG-78 e RN-ORG-81).
- Cargo sem perfil não recebe convite (FR-010): o convite é recusado com `JOB_TITLE_WITHOUT_ROLES` pelo Serviço de Usuários, conforme o [Contrato OpenAPI de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml); sem tarefa nesta spec.
- Cadastro sem setor e no topo da árvore; o cargo superior é definido em Vínculos → Cargos (ADR-030, TASK-ORG-048).
- Edição de cargo (TASK-ORG-044), sem conflito de edição (FR-021).
- Exclusão de cargo: o aplicativo não a oferece (FR-019); `deleteJobTitle` continua no serviço.
- Auditoria de criação e inativação (`JOB_TITLE_CREATED` e `JOB_TITLE_INACTIVATED`, ADR-008) e logs JSON com correlação.
