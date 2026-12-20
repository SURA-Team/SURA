# Pesquisa: Busca e filtros de tarefas

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md)

Cada item traz a decisão do [plano](plan.md), o motivo, as alternativas e como desfazer. São propostas do Tech Lead no modo direto (2026-12-18), listadas para veto.

## D1. Texto buscável e índice do PostgreSQL

**Decisão:** coluna `tasks.search_text` (nulável) e índice GIN parcial `to_tsvector('simple', search_text)`, em `deleted_at is null and search_text is not null`. A busca compara o começo das palavras: cada termo da consulta vira `termo:*`, e os termos se combinam por "e".

**Motivo:** é o desenho da SPEC-033 (N1), sem extensão como `unaccent` ou `pg_trgm`, que o provedor de nuvem ainda não confirmou (ADR-044). O índice parcial deixa de fora a tarefa excluída, e o expurgo da guarda de 5 anos (ADR-046) apaga a linha inteira. A normalização em Python elimina a diferença de maiúsculas, minúsculas e acentos.

**Alternativas:** `ILIKE '%texto%'`, que lê a tabela inteira e fica lento nas 10 mil tarefas do SC-001; OpenSearch, uma peça nova contra o princípio IX.

**Como desfazer:** a migração de descida remove a coluna e os índices.

## D2. Normalização em Python, repetida da SPEC-033

**Decisão:** a função `search_document(title, description)` junta título e descrição, tira os acentos (decomposição NFD sem as marcas), passa para minúsculas, troca tudo que não é letra nem número por espaço e junta os espaços. A consulta passa pela mesma função. É gravada ao criar a tarefa e ao editar o título ou a descrição, na mesma transação, sem somar a `version`. Para as tarefas que já existem, a rotina `backfill_search_text` preenche em lotes, depois do deploy.

**Motivo:** uma só cópia da regra por serviço, no código, e não na migração. A SPEC-033 faz o mesmo no Chat; copiar 15 linhas custa menos que um pacote compartilhado, que exigiria coordenar os dois PRs (constituição, III e IX).

**Casos de teste:** os mesmos da SPEC-033 para a regra de texto: "lampada" encontra "Lâmpada"; "LÂMPADA" e "lampada" dão o mesmo resultado; "204" encontra "quarto 204"; "tro" encontra "Trocar"; "rocar" não encontra "Trocar" (só o começo das palavras); "a-b" vira os termos "a" e "b".

**Segurança da consulta:** depois da normalização, a consulta só tem letras, números e espaços, então não há como montar operador do `tsquery`.

**Como desfazer:** apagar a rotina e a coluna.

## D3. Alcance como condição da consulta

**Decisão:** o parâmetro `scope` vale `mine` (padrão) ou `team`.

- `mine`: `deleted_at is null and (created_by = :eu or assignee_id = :eu)`. O lembrete de outra pessoa não casa, porque quem o criou e é o responsável é ela; a devolvida só casa para quem a criou (o responsável é nulo); a tarefa que a pessoa deixou de ver (troca de responsável, devolução, transferência) deixa de casar na hora.
- `team`: `deleted_at is null and assignee_id = any(:equipe) and created_by <> assignee_id`, com a equipe da SPEC-038 (`getOrganizationalManagerUnits` e `listUserDirectory`, sem cache). Quem não é gestor recebe 403 `TASK_TEAM_NOT_MANAGER`; Estrutura ou Usuários fora do ar, 503.

**Motivo:** o SC-002 é regra de acesso. Com o alcance dentro da consulta, não há resultado que o servidor precise "esconder" depois, e o cliente não manda o que pode ver. O `mine` não depende de outro serviço, que é o caso de quase toda busca.

**Alternativas:** buscar tudo e filtrar em memória (expõe dado e custa caro); consultar a equipe também em `mine` para somar as duas (quase toda busca pagaria duas consultas síncronas sem precisar). O gestor alterna pelo filtro, como o `spec.md` descreve.

**Como desfazer:** unir `mine` e `team` numa chamada só, trocando o padrão do `scope`.

## D4. Índice por responsável

**Decisão:** `ix_tasks_assignee_visible` em `assignee_id`, parcial em `deleted_at is null`.

**Motivo:** os índices `ix_tasks_open_assignee` e `ix_tasks_done_assignee` da SPEC-036 são parciais por `status`, e a busca nem sempre filtra por status; sem esse índice, o `or` entre criador e responsável varre a tabela. Com ele e o `ix_tasks_created_by`, o planejador une os dois índices e cruza com o índice de texto.

**Como desfazer:** remover o índice; a busca fica mais lenta.

## D5. Filtros

**Decisão:**

- **Status:** `todo`, `inProgress`, `done` e `returned`, em lista que soma (ou). `returned` é `returned_at is not null`, que na SPEC-036 vale só enquanto a tarefa está sem responsável por devolução. Uma devolvida concluída por quem criou casa em `returned` e em `done`.
- **Responsável:** `assignee_id = :id`.
- **Prazo rápido:** `overdue` é a regra de `overdue` da SPEC-035 (aberta, prazo vencido); `today` é `due_date` igual ao dia de hoje no fuso `TASKS_TIME_ZONE`; `next7Days` é de hoje até 7 dias depois, inclusive; `noDueDate` é `due_date is null`. `dueFrom` e `dueTo` são `due_date` no período, inclusivo. Misturar `due` com o período é 400.
- Os filtros diferentes se combinam por "e", entre si e com o texto. A busca sem texto é aceita com ao menos um filtro.

**Motivo:** FR-005 e FR-006, no fuso que a SPEC-035 já usa para o atraso.

## D6. Ordem e página

**Decisão:** a mesma consulta ordena as abertas pelo prazo (o prazo sem hora conta como o fim do dia, e as sem prazo ficam no fim) e depois as concluídas pela data de conclusão, da mais recente para a mais antiga. `ORDER BY` por `(status = 'done')`, prazo e `completed_at desc`, com `id` para desempate. A página é a `Pagination` de `listMyTasks` (`page`, `pageSize` e `totalItems`).

**Motivo:** FR-007 e o mesmo formato que o aplicativo já trata. O total é uma segunda consulta, barata com o índice de texto, e permite mostrar "N resultados" se a UX/UI quiser.

**Alternativas:** cursor sem total (SPEC-033, N5), que não evita o cálculo da ordem.

**Como desfazer:** trocar por cursor e tirar `totalItems`.

## D7. Lista de responsáveis do filtro

**Decisão:** `listSearchAssignees` pega os `assignee_id` distintos do alcance (até 500), consulta os nomes em Usuários em lotes de 100, filtra por `search` e ordena pelo nome, tudo em memória, e devolve a página. Nome e foto seguem a degradação de `listMyTasks`.

**Motivo:** o nome é de outro serviço (ADR-001), e o conjunto de responsáveis visíveis é pequeno. A pessoa inativada continua na lista enquanto tiver tarefa visível.

**Como desfazer:** guardar o nome na tarefa, o que replica dado de Usuários.

## D8. Bloco do resultado

**Decisão:** `box` é `reminders` (criou e é o responsável), `received` (é o responsável e outra pessoa criou), `sent` (criou e o responsável é outra pessoa ou ninguém) e `team` (em `scope=team`).

**Motivo:** FR-002 da SPEC-036 e o cenário 1.1.

## D9. Logs e auditoria

**Decisão:** uma linha JSON por chamada, com o alcance, a presença de cada filtro, o número de resultados, a latência e a correlação. Nunca o texto buscado, o título nem o nome da pessoa filtrada. Sem evento de auditoria.

**Motivo:** o texto buscado pode ser sensível, e ler o que a pessoa já podia ler não é evento do ADR-008.

## D10 e D11. Aplicativo

**Decisão:** a busca abre numa tela própria (`app/tasks/search.jsx`), a partir do campo "Buscar tarefas" que esta spec devolve ao topo de Minhas tarefas. Espera de 400 ms sem digitar; resposta de texto antigo é descartada; rolar a lista pede a página seguinte. A lista é recarregada, com as páginas já abertas, na volta do detalhe e quando a internet volta, e fica na tela, com um aviso, se a recarga falhar; se o aparelho está na rede e o servidor não responde, fica a falha com "Tentar novamente" (TAR 39.11), sem repetição sozinha. O filtro "Minhas / Equipe" aparece só com `getTeamAccess` verdadeiro (SPEC-038) e começa em "Minhas" (pendência UX/UI). O resultado abre o detalhe da SPEC-036, que mostra as ações pelo papel.

**Motivo:** mesmo comportamento da SPEC-033 e nenhuma regra no cliente.
