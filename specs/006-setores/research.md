# Pesquisa: Setores — lista, cadastro, detalhe, edição e relatório

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-03

Decisões técnicas da SPEC-006, tomadas depois de conferir o código da `dev` (merge de 2026-12-03 na branch da spec) contra a spec e o [Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml). Cada decisão traz o que foi escolhido, o motivo e as alternativas descartadas. Os caminhos de código são relativos a `services/org-api/src/org_api/` (backend) e a `apps/mobile/src/` (aplicativo).

## Situação encontrada

**`org-api`**: as dez operações de setor existem. O filtro `presence` já seleciona os setores cuja presença contém o valor, com `totalItems` do resultado filtrado, na lista e no relatório (`application/sector_service.py`, `_sector_ids_of`). O relatório já usa os filtros da lista, sem paginação, no formato do ADR-018, e grava o evento de auditoria `SectorsReportExported` com usuário, instante, filtros e quantidade de linhas. Parâmetro desconhecido ou inválido já é recusado com 400 `VALIDATION_ERROR` (`extra="forbid"` nos schemas de query). O nome repetido, sem diferenciar caixa e acento, já é recusado pela coluna `normalized_name` com `UNIQUE`. `If-Match`, 412 e 428 já valem na edição, na inativação e na reativação. Com o Serviço de Usuários fora do ar, `collaboratorsCount` sai `null`, o ranking de colaboradores sai com `value` e `max` nulos, e a célula do CSV fica vazia.

O que falta no `org-api` para esta spec: `status=all` (hoje recusado com 400 na lista e no relatório) e os testes que provam que o relatório traz as mesmas linhas da lista (SC-004).

**Aplicativo**: lista, cadastro, detalhe e edição existem desde a TASK-ORG-013, com painel de presença, filtros por `presence`, `type` e `status`, cadastro em duas etapas sem cargos, `SECTOR_ALREADY_EXISTS` na etapa Dados, conflito 412 na edição, descarte, reativação e exportação com o cabeçalho `Authorization`. Nenhuma tela mostra o código interno. O que falta está nas decisões D6 a D16.

## Backend

### D1. `status=all` em `listSectors` e `exportSectorsReport`

**Decisão**: o `org-api` passa a aceitar `status` com `all`, `active` ou `inactive` (schema `StatusFilter` do contrato) nas duas operações. Sem o parâmetro, continuam só os ativos (RN-ORG-170). O serviço traduz o filtro para um conjunto de situações antes de chamar o repositório: omitido ou `active` → só ativos; `inactive` → só inativos; `all` → sem filtro de situação. O repositório (`postgres_sector_repository.py` e o de memória) passa a receber esse conjunto, em vez de assumir `ACTIVE` quando a situação vem vazia. O evento de auditoria da exportação registra `status: "all"` quando ele é enviado, como já faz com os demais filtros informados.

O enum `StatusFilter` fica em `domain/status_filter.py`, separado de `SectorStatus`, porque `all` é um valor de filtro, e não uma situação do setor. Ele serve depois às listas de propriedades e de cargos (veja D1a).

**Motivo**: a lista abre em "Todas" (DEC-012 e seção 4.1 da Especificação de UX/UI), e o relatório envia `status=all` com essa opção (história 5, cenário 1). Sem isso, o aplicativo no modo API recebe 400 na abertura da lista. É a lacuna que mantém `listSectors` e `exportSectorsReport` em `AJUSTE_APROVADO` no contrato.

**Alternativas descartadas**: o aplicativo omitir `status` em "Todas" (mostraria só os ativos, contra a RN-ORG-170 e a DEC-012); aceitar `all` em `SectorStatus` (misturaria valor de filtro com situação gravada e deixaria o domínio aceitar `all` como situação).

### D1a. Fronteira com a SPEC-019

A [SPEC-019 — Opções de filtro do servidor](https://github.com/SURA-Team/SURA/pull/155) (PR aberto, só com o `spec.md`) também pede `status=all` no `org-api`, para propriedades, setores, cargos e o relatório de setores (história 1). **Decisão**: esta spec entrega a parte de setores (lista e relatório), porque a lista de setores não funciona no modo API sem ela; a SPEC-019 fica com propriedades e cargos e reaproveita o `StatusFilter` de D1. O conflito está registrado no plano, com a resolução recomendada.

**Alternativa descartada**: esperar a SPEC-019 (a lista e o relatório desta spec ficariam sem cenário verificável no modo API até lá, e a SPEC-019 ainda não tem plano).

### D2. Parâmetros do relatório

**Decisão**: o relatório continua aceitando só `status`, `search`, `presence` e `type`, como o contrato já define, e sai em ordem alfabética do nome. O aplicativo envia exatamente os filtros e a busca aplicados na lista, sem `page`, `pageSize`, `sortBy` e `sortOrder`, que o relatório recusa com 400.

**Motivo**: o FR-017 diz "os mesmos parâmetros de `listSectors`", mas o FR-015, o cenário 1 da história 5 e o SC-004 falam das mesmas **linhas** da lista, sem paginação, e não da ordem. O contrato já aceita só os filtros, e mudar o relatório para seguir a ordem da lista seria acréscimo de parâmetro sem pedido da spec. Proposta de ajuste do texto do FR-017 à PO: "os mesmos filtros de `listSectors` (`status`, `search`, `presence` e `type`)".

**Alternativa descartada**: acrescentar `sortBy` e `sortOrder` ao relatório (mudança de contrato e de código para um efeito que a spec não pede).

### D3. Testes que provam o relatório e o filtro por tipo de propriedade

**Decisão**: o código do filtro `presence` não muda (já atende ao FR-004). Entram os testes que faltam:

- contrato: as linhas do CSV são as mesmas de `listSectors` (todas as páginas), para `presence`, `type`, `status` (inclusive `all`), `search` e combinações (SC-004);
- contrato: a coluna Colaboradores fica vazia com o Serviço de Usuários fora do ar;
- contrato: `status=all` na lista devolve ativos e inativos, com `totalItems` dos dois; no relatório, as linhas dos dois;
- contrato: `status` com valor fora de `StatusFilter` continua 400 `VALIDATION_ERROR` (ADR-011);
- integração: `presence` e `status=all` no PostgreSQL (`test_PostgresSectorSearch.py` não cobre `presence`);
- unidade: a tradução de `StatusFilter` para o conjunto de situações.

### D4. Inativação no backend: dependência da SPEC-010

**Decisão**: o que a inativação ainda não faz no `org-api` é da [SPEC-010 — Bloqueios de inativação](https://github.com/SURA-Team/SURA/pull/146), que substituiu a TASK-ORG-060: recusar com 503 quando o Serviço de Usuários não responde, cancelar os convites pendentes e notificar quem convidou, retirar os cargos da lista do setor, devolver `details.effects.pendingInvitationsCount` no 409 e deixar de tratar usuários, convites e responsabilidades como impedimentos (hoje o port `sector_link_inspector.py`, o `_blocking_details` e o teste `test_InativacaoDeSetorComVinculoAtivoRetorna409` ainda os preveem). Esta spec não altera a inativação no `org-api`.

O aplicativo e o mock seguem o contrato vigente (D15). Os cenários 4 a 7 da história 3 são verificados por completo no modo de mock e, no modo API, depois do merge da SPEC-010. A notificação a quem convidou depende também do mecanismo de notificações ([SPEC-028](https://github.com/SURA-Team/SURA/tree/feat/SPEC-028-notificacoes)) e da operação de cancelamento em lote do contrato de Usuários (TASK-DOC-086), como o contrato já registra.

**Alternativa descartada**: trazer a inativação do backend para esta spec (duplicaria a SPEC-010, que já tem spec e escopo).

### D5. Histórico da troca de nome: dependência da SPEC-012

**Decisão**: o registro da troca de nome no histórico funcional (FR-014, cenário 3 da história 4; RN-ORG-68 e RN-ORG-69; ADR-029) depende da [SPEC-012 — Histórico da estrutura](https://github.com/SURA-Team/SURA/pull/148), que cria a gravação do histórico de propriedade, setor e cargo. Hoje o `org-api` não tem tabela de histórico, e `listSectorHistory` está `APROVADO_NAO_IMPLEMENTADO`. A auditoria `SectorUpdated` (ADR-008) continua como está. Esta spec entrega a tela: o aviso "As alterações ficam no histórico do setor" e o pop-up "Antes de confirmar".

**Alternativa descartada**: gravar aqui só a troca de nome (criaria um histórico parcial com desenho próprio antes da SPEC-012, que define o formato `HistoryEntry` para toda a estrutura).

## Aplicativo

### D6. "Mostrar mais", contagem, total e ordenação

**Decisão**: a lista troca a paginação numerada (`Pagination`, `PAGE_SIZE = 6`) pelo carregamento acumulado da seção 4.4 da Especificação de UX/UI, como a lista de propriedades: 10 itens por carga, "Mostrar mais N", "Mostrando X de Y setores", total acima da lista ("N setores" ou "N setores encontrados") e "Ordenar: A–Z" / "Z–A" (`sortBy=name`, `sortOrder`). Um módulo novo, `features/sectors/sector-list-pages.js`, tem só os textos com o substantivo "setor"; as funções sem substantivo (`PROPERTY_LIST_PAGE_SIZE`, `mergePropertyPages`, `hasMoreProperties`, `PROPERTY_SORT_ORDERS` e `toggleSortOrder`) são importadas de `features/properties/property-list-pages.js`, como a tela de Vínculos já importa módulos de setores.

O estado do botão enquanto a próxima página carrega e a falha ao carregar mais seguem o que a lista de propriedades já faz; o frame é pedido à UX/UI (seção 11).

**Motivo**: FR-002 e FR-003; reaproveitar o que a lista de propriedades já prova, sem mover código (princípio IX: reorganização não entra junto com regra funcional).

**Alternativas descartadas**: copiar o módulo de propriedades (duplicação); mover os auxiliares para uma pasta comum (reorganização, que fica para uma tarefa técnica, junto com o que resta da TASK-ORG-065).

### D7. Painel de filtros

**Decisão**:

- "Tipo de propriedade", com "Todos os tipos", "Hotel" e "Sede", envia `presence` (`hotels` ou `headquarters`). Sai o rótulo "Presente em" do filtro; o card continua com "Presente em".
- "Tipo de setor" passa a vir de `getSectorFormOptions` (`types`), como o cadastro e a edição, e deixa de usar `SECTOR_TYPE_OPTIONS` das fixtures também no modo API. Isso resolve o item "tipo de setor fixo em `sector-list-filters.js`" que a SPEC-005 (D12) mandou para uma tarefa técnica.
- "Situação" passa a ter "Todas" (padrão, `status=all`), "Ativas" (`active`) e "Inativas" (`inactive`), como a lista de propriedades.
- "Ver N setores" usa o `totalItems` de `listSectors` com os filtros escolhidos e `pageSize=1` (seção 4.4); na falha, "Ver setores". "Limpar" volta ao padrão ("Todas").
- A tela de Vínculos → Setores (`app/links/sectors/index.jsx`), que usa as mesmas constantes, continua listando só setores ativos, com o filtro de situação que tem hoje: o arquivo de filtros passa a exportar a definição da lista de setores e mantém, com o nome atual, a de Vínculos. Vínculos é da SPEC-008, e um setor inativo não recebe cargos (`replaceSectorJobTitles` responde 409).

As regras e os casos de teste estão em [contracts/regras-do-aplicativo.md](contracts/regras-do-aplicativo.md), seção 1.

**Alternativa descartada**: mudar também os filtros de Vínculos (fora do escopo e com efeito em outra spec).

### D8. Painel de presença e cards com o Serviço de Usuários fora do ar

**Decisão**: com `metric=collaborators` e `max` nulo, o painel mostra os setores em ordem alfabética, com as barras vazias, sem número e sem o destaque "Maior alcance", e não mostra erro. No card da lista, `collaboratorsCount` nulo esconde o indicador de colaboradores, como o detalhe já faz. Os textos de "null colaboradores" deixam de existir. O mock ganha um interruptor de fixture para simular o Serviço de Usuários fora do ar (contagens e ranking nulos e 503 na inativação), usado pelos testes.

**Motivo**: cenário 2 da história 1 e o caso de borda do Serviço de Usuários indisponível; o contrato já devolve `value` e `max` nulos.

**Pendência de UX/UI**: confirmar a apresentação (barras vazias sem número e indicador escondido no card). Até lá, vale esta.

### D9. Barra fixa "Adicionar setor"

**Decisão**: o botão sai de `topActions` e vai para a barra fixa no rodapé, só para quem tem `structures.sectors.create`, como em `app/properties/index.jsx`. "Exportar relatório" continua no topo da lista, como em SET 01. "Exportar relatório" também aparece nos estados sem resultados, vazio e erro de carregamento, como mostram os frames SET 01.2, 01.3 e 01.4 (conferidos pelo MCP do Figma em 2026-12-03).

### D10. Exportação

**Decisão**: o envio já usa o cabeçalho `Authorization` e `responseType: "file"`. Mudam: os parâmetros, que passam a ser os de D2 (com `status=all` em "Todas"); o botão, que mostra "Gerando relatório…" e fica bloqueado durante a geração; e a falha, que passa a ter "Tentar novamente", com os textos da seção 5.3 das Mensagens de Estrutura Organizacional.

### D11. Sem conexão

**Decisão**: a falha de rede (`NETWORK_ERROR`, status 0, de `services/http/client.js`) passa a ser tratada como estado offline nas telas de setor. Na lista e no detalhe, aparece um `StateCard` com o ícone `offline` e "Tentar novamente", como em `features/users/components/LoadStates`. No cadastro, na edição, na inativação, na reativação e na exportação, a ação mostra o aviso de sem conexão e nada é alterado no servidor. O componente de Usuários não é movido (princípio IX).

**Pendência de UX/UI**: as Mensagens de Estrutura Organizacional não têm texto de sem conexão. O código usa um texto provisório marcado ("Sem conexão. Verifique a internet e tente novamente.") até a UX/UI defini-lo.

### D12. Cadastro em etapas

**Decisão**:

- `ReviewStepForm` (`components/ui/ReviewStepForm`), também usado pelo cadastro de cargo, ganha duas propriedades opcionais: o texto de progresso ("Etapa X de 2 · cerca de 2 min", seção 4.5) e a barra de ação fixa. Sem elas, o componente se comporta como hoje, e o cadastro de cargo não muda.
- A confirmação de cadastro (SET 02.8) passa a ter **Vincular a propriedades** (vai a Vínculos → Propriedades, `/links/properties`, onde se escolhe o tipo), **Ver setor** e **Cadastrar outro setor** (reinicia o formulário com uma chave nova, como `app/properties/new.jsx`), pelo `tertiaryAction` do `AppModal`.
- O cadastro continua enviando só `name` e `type`.

**Alternativa descartada**: copiar o texto de progresso localmente, como fez o `PropertyForm` (repetiria o padrão em cada cadastro).

### D13. Rascunho: dependência da SPEC-014

**Decisão**: o aplicativo não tem mecanismo de rascunho (nenhum armazenamento além do token e do identificador do aparelho). O mecanismo é da [SPEC-014 — Rascunho de formulários](https://github.com/SURA-Team/SURA/pull/149), que já prevê um rascunho por tipo de cadastro, inclusive o de setor, e deixa a ligação a cada formulário para a spec de cada tela. Esta spec faz a ligação do cadastro de setor ("Rascunho salvo", "Continuar de onde parou?" e o rascunho mantido em "Cancelar"), depois do merge da SPEC-014.

Por isso, o FR-008 (parte do rascunho), o "Rascunho salvo" do cenário 1 e o cenário 5 da história 2 dependem da SPEC-014. Se o resto da spec estiver pronto e a SPEC-014 não tiver recebido merge, vale a regra 9 da seção Spec-Driven Development do `AGENTS.md`: travado há mais de 3 dias úteis, o cenário sai e vira spec de continuação, com a aprovação de quem responde pelo papel de PO.

**Alternativa descartada**: criar aqui um rascunho só para setor (duplicaria a SPEC-014 e anteciparia a avaliação do Jurídico pendente na seção 4.5 da Especificação de UX/UI).

### D14. Detalhe

**Decisão**:

- As ações saem do card de resumo e vão para um bloco no fim da tela: **Editar setor** e **Inativar setor** (ou **Reativar**, no setor inativo), para quem tem `structures.sectors.update`, com a explicação do efeito. A explicação usa, provisoriamente, a mensagem da confirmação da seção 5.2 das Mensagens (inativação) e a da seção 5.4 (reativação), até a UX/UI desenhar o bloco (seção 11).
- "Cargos do setor" (SET 03.3) mostra, por cargo, a sigla, o nome e **Ver**, que abre o detalhe do cargo (`/job-titles/{id}`). A sigla são as iniciais do nome, calculadas na tela, como o avatar de pessoa; não é o `code` do cargo, que não aparece (RN-ORG-88).
- A quantidade de colaboradores por cargo, que o cenário 2 da história 3 cita, não existe no contrato (`getSectorJobTitles` devolve `JobTitle`, sem contagem) e está entre os dados agregados que aguardam a decisão da PO na [SPEC-011 — Contadores das telas](https://github.com/SURA-Team/SURA/pull/147) (Q1, "Colaboradores por cargo do setor"), como o bloco "Responsáveis por hotel" (FR-011). Esta spec entrega o cargo sem a contagem. Proposta à PO: registrar no cenário 2 da história 3 que a contagem fica para a SPEC-011.
- "Ver todos os cargos", do frame SET 03.3, não tem destino definido. Proposta à UX/UI: levar a Vínculos → Setores, no setor aberto (`/links/sectors/{id}`), onde a lista de cargos é mantida. Até a resposta, o link não aparece.

### D15. Inativação no aplicativo

**Decisão**:

- A confirmação (SET 03.1) acrescenta à mensagem da seção 5.2 das Mensagens a quantidade de cargos que saem da lista do setor, contada nos itens de `getSectorJobTitles` que o detalhe já carregou (clarificação de 2026-11-27). Sem cargos, ou se a lista de cargos não carregou, o complemento não aparece. Texto provisório, a validar pela UX/UI: "{n} cargos saem da lista deste setor e continuam ativos nos demais." (singular: "1 cargo sai da lista deste setor e continua ativo nos demais.").
- O bloqueio (SET 03.2, `SECTOR_HAS_LINKED_USERS`) usa os textos da seção 5.2 das Mensagens: os tipos vêm de `details.propertyTypes`, e o complemento dos convites só aparece com `details.effects.pendingInvitationsCount` maior que zero. As ações são **Ver colaboradores**, que abre `/users?sectorId={id}`, e **Entendi**.
- A lista de usuários (`app/users/index.jsx`) passa a ler o parâmetro de rota `sectorId` e a aplicá-lo como filtro inicial, com o chip, usando o filtro `sectorId` que `features/users/user-list-model.js` já tem.
- `SERVICE_UNAVAILABLE` (503) mostra "Não foi possível salvar. Tente novamente." (seção 3.2 das Mensagens), recarrega o setor e mantém a situação ativa (cenário 7 da história 3).
- 412 na inativação recarrega o setor e mostra o conflito; "Ver alterações" mostra o que mudou e oferece **Cancelar** ou confirmar de novo sobre a versão atual, com o `ETag` dela (decisão de Bianca Volpato de 2026-11-11, seção 4.3 da Especificação de UX/UI).
- O mock passa a seguir o contrato: bloqueia só pelo vínculo com tipo de propriedade, devolve `details.propertyTypes` e `details.effects.pendingInvitationsCount` (sempre presente, mesmo com zero), retira os cargos da lista do setor inativado e cancela os convites pendentes do setor. Saem o bloqueio por `linkedUsersCount` e por convites pendentes e a constante `MOCK_SECTOR_PENDING_INVITATIONS` como impedimento.

As regras e os casos de teste estão em [contracts/regras-do-aplicativo.md](contracts/regras-do-aplicativo.md), seções 3 e 4.

### D16. Edição

**Decisão**:

- O pop-up "Antes de confirmar" (SET 04) aparece ao salvar só quando o nome mudou: o nome digitado, sem espaços nas pontas, é diferente do nome carregado. A troca só de tipo salva direto. A comparação é de apresentação: a unicidade do nome continua no servidor (`SECTOR_ALREADY_EXISTS`).
- "Ver alterações" deixa de ser só um texto e passa a mostrar, para nome e tipo, o valor da versão aberta e o da versão atual, recarregada depois do 412, com as duas escolhas da seção 4.3 da Especificação de UX/UI: descartar as próprias mudanças ou revisá-las sobre a versão atual, com os campos em conflito destacados, e salvar com o `ETag` novo. Quem alterou e quando vêm depois, com a SPEC-012.
- A SPEC-005 (D10) faz a mesma comparação para a propriedade, num PR ainda aberto. Quem receber merge primeiro deixa a função de comparação reaproveitável; o segundo a usa no lugar da própria (veja "Conflitos" no plano).
- A edição continua sem seção de cargos e sem "Seção da edição", o que já é o caso.

As regras estão em [contracts/regras-do-aplicativo.md](contracts/regras-do-aplicativo.md), seção 5.

## Itens conferidos sem mudança

- Código interno: nenhuma tela lê `code` do setor, e `sector-screens.test.js` já confere isso (FR-009, SC-005). Entra o mesmo teste na lista, que hoje não tem teste de tela.
- `jobTitleIds`: o aplicativo não envia, e o `org-api` recusa com 400 (SC-007).
- Permissões: `structures.sectors.read`, `.create` e `.update`, sem escopo, como em `domain/permissions.py`. A exportação usa a leitura (FR-018, ADR-018).
- Relatório em tela: não há rota de SET 05 no aplicativo; nada a remover (SC-007).
- "Responsáveis por hotel" e "Seção da edição": não existem no aplicativo (FR-011 e FR-014).
