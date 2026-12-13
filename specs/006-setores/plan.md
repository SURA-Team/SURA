# Plano de implementação: Setores — lista, cadastro, detalhe, edição e relatório

**Branch da spec**: `docs/SPEC-006-setores` | **Data**: 2026-12-03 | **Spec**: [spec.md](spec.md)

**Entrada**: especificação da funcionalidade em `specs/006-setores/spec.md`

**Observação**: este arquivo é do Tech Lead (ADR-039, item 4): as decisões técnicas da funcionalidade ficam aqui. Uma dúvida do dev durante a implementação indica que o plano precisa de ajuste.

## Resumo

As telas de setores do aplicativo passam a seguir a revisão do Figma (SET 01 a SET 07), conforme as decisões já registradas (DOC-067, DOC-066, DOC-064 e a sessão de clarificação de 2026-11-27), e o `org-api` passa a aceitar a situação "Todas" na lista e no relatório.

A abordagem técnica (detalhada na [pesquisa](research.md)):

- no `org-api`, `status=all` em `listSectors` e `exportSectorsReport`, com um `StatusFilter` separado de `SectorStatus` (D1); o filtro `presence`, o relatório, a auditoria da exportação e as contagens nulas já estão prontos, e entram só os testes que provam que o CSV traz as mesmas linhas da lista (D2 e D3);
- no aplicativo, a mudança é sobre telas que já existem: "Mostrar mais", total e ordenação (D6), painel de filtros com "Tipo de propriedade", tipos do servidor e "Todas" (D7), painel e cards com o Serviço de Usuários fora do ar (D8), barra fixa (D9), exportação com nova tentativa (D10), sem conexão (D11), cadastro com tempo estimado e três ações na conclusão (D12), detalhe com o bloco de ações e os cargos (D14), inativação com a contagem de cargos, o bloqueio por tipo e **Ver colaboradores** (D15) e edição com "Antes de confirmar" na troca de nome e "Ver alterações" com valores (D16);
- a inativação no backend é da SPEC-010 (D4), o histórico da troca de nome é da SPEC-012 (D5), e o rascunho do cadastro está fora desta spec ([DEC-099](https://suricatotask.lovable.app/decisoes) q1; D13).

Não há tabela, coluna, migração, serviço, rota, campo nem dependência nova.

## Contexto técnico

**Linguagem e versão**: Python 3.12 (`org-api`); JavaScript no aplicativo React Native com Expo (`apps/mobile`).

**Dependências principais**: FastAPI, Pydantic v2 e SQLAlchemy, já usados no `org-api`; Expo Router e os componentes de `apps/mobile/src/components/ui/` (`AppModal`, `FilterPanel`, `FilterChips`, `SearchFilterBar`, `ReviewStepForm`, `Stepper`, `StateCard`, `SegmentedControl`, `ProgressBar`, `InlineNotice`); Jest com `jest-expo`. Nenhuma dependência nova.

**Armazenamento**: PostgreSQL do `org-api` (ADR-001), sem mudança de estrutura ([modelo de dados](data-model.md)). Nada do cadastro é guardado no aparelho (DEC-099; D13).

**Testes**: pytest em `tests/unit`, `tests/contract` e `tests/integration` do `org-api`, com o dublê do Serviço de Usuários que os testes de setores já usam; Jest no aplicativo, nos modos de mock e API, com os casos de [contracts/regras-do-aplicativo.md](contracts/regras-do-aplicativo.md).

**Plataforma alvo**: `org-api` em contêineres gerenciados (ADR-002); aplicativo Android e iOS.

**Partes afetadas**: `services/org-api`, `apps/mobile` e o [Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) (só texto e `x-sura-status`).

**Metas de desempenho**: sem mudança de custo no servidor; o relatório já lê em blocos de 500 setores. No aplicativo, a lista carrega 10 setores por vez, e "Ver N setores" faz uma consulta com `pageSize=1` a cada escolha de filtro.

**Restrições**: o relatório é baixado com o cabeçalho `Authorization`, sem token em URL (ADR-018). Com o Serviço de Usuários fora do ar, nenhuma tela de leitura cai (contagens nulas). Nenhuma tela mostra o código interno (RN-ORG-66). O aplicativo não decide bloqueio, unicidade nem contagens.

**Escala e escopo**: dezenas de setores. No `org-api`, 2 operações alteradas (`listSectors` e `exportSectorsReport`). No aplicativo, a lista, o cadastro, o detalhe, a inativação, a edição e a exportação de setor, o `ReviewStepForm` (propriedades opcionais) e o parâmetro de rota `sectorId` da lista de usuários.

## Verificação da constituição

*BLOQUEIO: precisa passar antes da pesquisa da Fase 0. Confira de novo depois do desenho da Fase 1.*

| Princípio | Situação | Como é atendido |
| --- | --- | --- |
| I. Spec primeiro | Passa | `spec.md` esclarecido em 2026-11-27, sem `[NEEDS CLARIFICATION]`; spec, plano e contrato nesta branch, antes do código. Os ajustes da spec dos itens 1, 2 e 11 de "Pendências" entram antes do `/speckit-implement`, como apontou o `/speckit-analyze` |
| II. Contrato primeiro e compatível | Passa | Nenhuma rota, campo ou resposta muda. O contrato perde duas pendências que a spec resolveu (abaixo). `status=all` já está no contrato (DEC-012); o código passa a segui-lo. `camelCase`, `/api/v1`, ADR-011 e ADR-019 sem mudança. O aplicativo usa os mocks enquanto a SPEC-010 não entrega a inativação (ADR-021) |
| III. Serviços donos dos próprios dados | Passa | Só o banco do `org-api`. As contagens de colaboradores continuam vindo do Serviço de Usuários por API, como hoje |
| IV. Segurança, autorização e LGPD | Passa | Sem mudança de permissão, token ou escopo: `structures.sectors.read`, `.create` e `.update`, sem escopo. A exportação usa a leitura (RN-ORG-182, ADR-018, FR-018) e continua auditada. O cadastro não guarda rascunho no aparelho (DEC-099) |
| V. Auditoria, histórico e observabilidade | Passa, com dependência | A exportação continua gerando `SectorsReportExported` (ADR-008 e ADR-018), agora com `status: "all"` quando enviado. O histórico funcional da troca de nome (ADR-029) é da SPEC-012 (D5). Logs JSON com correlação, como hoje |
| VI. Testes em camadas | Passa | Unitários (tradução de `StatusFilter`), contrato (`status=all`, CSV igual à lista, coluna vazia), integração (`presence` e `status=all` no PostgreSQL), Jest no aplicativo com as tabelas de [contracts/regras-do-aplicativo.md](contracts/regras-do-aplicativo.md); verificação manual dos estados visuais no [guia de validação](quickstart.md) |
| VII. Telas e estados | Passa, com pedidos à UX/UI | Frames e estados na spec. Faltam frames e textos (veja "Pendências"); o código usa textos provisórios marcados com `PENDENTE`, e o resto da implementação segue |
| VIII. Clientes sem regra de negócio | Passa | O bloqueio vem do 409, a unicidade do nome do `SECTOR_ALREADY_EXISTS`, as contagens do servidor. O aplicativo só conta os cargos que já recebeu e compara o nome para decidir se mostra um pop-up, o que é apresentação |
| IX. Simplicidade | Passa | Sem serviço, tabela, coluna ou dependência nova. Os auxiliares de lista de propriedades são importados, e não movidos (D6); o `ReviewStepForm` ganha propriedades opcionais, sem mudar o cadastro de cargo (D12); nenhuma reorganização |

**Depois do desenho da Fase 1**: a verificação continua igual. O desenho não acrescentou nada além do que está acima.

## Contratos e decisões do acervo

- **Contrato** (alterado neste PR): [Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml):
  - `updateSector`: sai a pendência de desenho provisório sobre o tipo do setor; a descrição registra que o tipo continua editável e obrigatório, pelo FR-014 e pela clarificação de 2026-11-27;
  - `inactivateSector`: sai a pendência sobre a quantidade de cargos retirados; a descrição registra que a confirmação a informa, contada pelo aplicativo em `getSectorJobTitles`, e que o 409 não muda;
  - controle do documento cita a SPEC-006.
- **Feature Spec** (alterada neste PR): a pendência equivalente da [FEAT-ORG-003 — Cadastro e manutenção de setores e relatório do setor](../../docs/03-modulos/estrutura-organizacional/features/feat-org-003-cadastro-e-manutencao-de-setores.md) passa a apontar para a clarificação da spec.
- **`x-sura-status` ao fim da implementação**, nesta branch: `listSectors` e `exportSectorsReport` passam a `IMPLEMENTADO`; `inactivateSector` continua `AJUSTE_APROVADO` até a SPEC-010; os demais de setor já estão `IMPLEMENTADO`.
- **ADRs vigentes seguidos**: ADR-001, ADR-007, ADR-008, ADR-010, ADR-011, ADR-012, ADR-017, ADR-018, ADR-019, ADR-021 e ADR-029. Não há decisão de mão única nova.
- **Decisões do Suricato citadas**: DOC-067 (filtro por tipo de propriedade, cadastro sem cargos e relatório em CSV), DOC-066 (bloqueios da inativação), DOC-064 ("Ver alterações"), DEC-012 (`status=all`).

### Conflitos com decisões e PRs abertos (AGENTS.md, "Como agir", item 5)

1. **SPEC-019 (PR #155), `status=all` no `org-api`.** A história 1 da SPEC-019 pede `status=all` em propriedades, setores, cargos e no relatório de setores. **Resolução recomendada**: esta spec entrega a parte de setores (lista e relatório) e o `StatusFilter` do domínio (D1 e D1a); a SPEC-019 fica com propriedades e cargos e reaproveita o enum. Quem escreve o plano da SPEC-019 retira setores do escopo dela, ou, se ela receber merge antes, esta spec usa o que ela entregou.
2. **SPEC-005 (PR da `docs/SPEC-005-propriedades`), parâmetro de rota da lista de usuários e "Ver alterações".** A SPEC-005 acrescenta `propertyId` à rota de `app/users/index.jsx` (D9 dela) e a comparação de versões da propriedade (D10 dela); esta spec acrescenta `sectorId` e a comparação do setor (D15 e D16). Sem conflito de regra. **Resolução recomendada**: o segundo PR a receber merge lê os dois parâmetros no mesmo ponto da tela de usuários e usa a função de comparação do primeiro, em vez de manter duas. O controle do documento do contrato também conflita no texto; o segundo resolve.
3. **SPEC-010 (PR #146), inativação.** Entrega no `org-api` o que o aplicativo e o mock desta spec já seguem pelo contrato. Sem conflito: é dependência (abaixo). O teste `test_InativacaoDeSetorComVinculoAtivoRetorna409` contradiz o contrato hoje e é corrigido pela SPEC-010, não aqui.
4. **SPEC-008 (PR #143), cadastro de setor aberto por Vínculos.** A SPEC-008 faz o cadastro voltar a Vínculos com o setor novo marcado (TASK-ORG-049, fora desta spec). As duas mexem em `app/sectors/new.jsx`. **Resolução recomendada**: o segundo PR mantém as três ações de SET 02.8 desta spec quando o cadastro vem da lista de setores, e o retorno a Vínculos quando vem de Vínculos.
5. **SPEC-005, D12, tarefa técnica da TASK-ORG-065.** O "tipo de setor fixo em `sector-list-filters.js`" sai nesta spec (D7). **Resolução recomendada**: a tarefa técnica fica só com o `toQueryString` duplicado.

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/006-setores/
├── spec.md
├── plan.md                         # Este arquivo
├── research.md                     # Fase 0: decisões técnicas D1 a D16
├── data-model.md                   # Fase 1: filtro de situação no org-api e estado das telas
├── quickstart.md                   # Fase 1: guia de validação
├── contracts/
│   └── regras-do-aplicativo.md     # Fase 1: filtros, painel, inativação, edição, cadastro e exportação, com casos de teste
├── checklists/
│   └── requirements.md
└── tasks.md                        # Fase 2 (/speckit-tasks)
```

### Código-fonte (raiz do repositório)

```text
services/org-api/
├── src/org_api/
│   ├── domain/
│   │   └── status_filter.py                    # novo: StatusFilter (all, active, inactive) e tradução (D1)
│   ├── application/
│   │   └── sector_service.py                   # status da lista e do relatório pelo StatusFilter (D1)
│   ├── infrastructure/repositories/
│   │   ├── postgres_sector_repository.py       # conjunto de situações, sem ACTIVE implícito (D1)
│   │   └── in_memory_sector_repository.py      # o mesmo (D1)
│   └── api/schemas/
│       └── sector.py                           # status: StatusFilter em SectorListQuery e SectorReportQuery (D1)
└── tests/
    ├── unit/                                   # tradução do StatusFilter
    ├── contract/                               # test_sectors_search_contract.py, test_sectors_report_contract.py,
    │                                           # test_sectors_collaborators_contract.py (D3)
    └── integration/                            # test_PostgresSectorSearch.py: presence e status=all (D3)

apps/mobile/src/
├── services/
│   ├── sectors/
│   │   ├── sectors-service.js                  # sem SECTOR_TYPE_OPTIONS para filtro (D7)
│   │   ├── sectors-service.api.js              # status=all, sortBy/sortOrder na lista; filtros no relatório (D2 e D7)
│   │   └── sectors-service.mock.js             # status=all, Serviço de Usuários fora do ar, inativação pelo contrato (D8 e D15)
│   └── mocks/
│       ├── sectors-store.js                    # retirada dos cargos e cancelamento dos convites na inativação (D15)
│       └── fixtures/sectors-fixtures.js        # interruptor do Serviço de Usuários fora do ar (D8)
├── components/ui/
│   └── ReviewStepForm/                         # texto de progresso e barra fixa opcionais (D12)
├── features/
│   ├── sectors/
│   │   ├── sector-list-pages.js                # novo: textos de "Mostrar mais", total e contagem (D6)
│   │   ├── sector-list-filters.js              # definição da lista e a de Vínculos (D7)
│   │   ├── sector-dialogs.js                   # confirmação com cargos, bloqueio, cadastro com três ações,
│   │   │                                       # "Antes de confirmar", "Ver alterações", exportação (D10, D12, D15 e D16)
│   │   ├── sector-presentation.js              # contagens nulas, sigla do cargo, comparação de versões (D8, D14 e D16)
│   │   └── components/
│   │       ├── SectorPresenceCard/             # max nulo (D8)
│   │       ├── SectorCard/                     # collaboratorsCount nulo (D8)
│   │       └── SectorDetails/                  # bloco de ações e cargos com sigla e Ver (D14)
│   └── properties/__tests__/
│       └── property-list-filters.test.js       # o caso de setores passa a esperar "Todas" (D7)
└── app/
    ├── sectors/
    │   ├── index.jsx                           # Mostrar mais, ordenação, filtros, barra fixa, offline, exportação (D6 a D11)
    │   ├── new.jsx                             # progresso, barra fixa, três ações, Cancelar sem pop-up (D12 e D13)
    │   └── [id]/
    │       ├── index.jsx                       # ações, inativação, bloqueio, 503, 412, offline (D11, D14 e D15)
    │       └── edit.jsx                        # "Antes de confirmar", "Ver alterações", offline (D11 e D16)
    └── users/index.jsx                         # parâmetro de rota sectorId (D15)
```

**Decisão de estrutura**: nenhum diretório novo. No `org-api`, só o módulo `domain/status_filter.py`; no aplicativo, só `features/sectors/sector-list-pages.js`. O resto muda nos módulos de setor que já existem, mais o `ReviewStepForm` e a lista de usuários.

## Ordem de entrega

Tudo nesta branch e neste PR (ADR-039, item 3):

1. Spec, plano e contrato (este commit).
2. `org-api`: `status=all` e os testes de D3. É pequeno e libera o modo API da lista.
3. Aplicativo, em paralelo com o item 2, sobre os mocks (ADR-021):
   1. mock e fixtures (D7, D8 e D15), que os testes das telas usam;
   2. lista: carga, ordenação, filtros, painel, barra fixa, exportação e offline (D6 a D11);
   3. cadastro (D12);
   4. detalhe e inativação, com o parâmetro `sectorId` da lista de usuários (D14 e D15);
   5. edição (D16).
4. "Cancelar" do cadastro sem pop-up e sem rascunho (D13; DEC-099 q2), sem esperar outra spec.
5. `x-sura-status` do contrato e verificação manual do [guia de validação](quickstart.md), com o resultado na descrição do PR.

## Dependências

- **SPEC-010 (PR #146)**: inativação no `org-api` (503, convites, retirada dos cargos, `details.effects`). Até o merge, os cenários 4 a 7 da história 3 são verificados no modo de mock; no modo API, depois (D4). A notificação a quem convidou depende também da SPEC-028 e da operação de cancelamento em lote do contrato de Usuários (TASK-DOC-086).
- **SPEC-012 (PR #148)**: histórico funcional da troca de nome (FR-014, cenário 3 da história 4) e quem alterou e quando em "Ver alterações" (D5 e D16).
- **SPEC-014 (PR #194)**: não é dependência. O rascunho do cadastro só volta depois do merge dela, com o parecer do Jurídico, fora desta spec (DEC-099 q1; D13).
- **SPEC-011 (PR #147)**: quantidade de colaboradores por cargo no detalhe, se a PO a aprovar (D14).
- **UX/UI**: os frames e textos em "Pendências" não bloqueiam a implementação, mas o PR só passa a pronto para revisão com eles definidos ou com o texto provisório aceito pela UX/UI.

## Pendências que não bloqueiam o plano

A numeração é a mesma do pedido enviado à PO e UX/UI (uma pessoa só) e é a que o `tasks.md` e os comentários `PENDENTE` do código citam como "item N". A PO registra as respostas na aba Decisões do Suricato. Os itens 1, 2 e 11 alteram o `spec.md` e precisam entrar nele antes do `/speckit-implement`, porque sem eles o código diverge da spec e o cenário 2 da história 3 fica sem teste (princípios I e VI; `/speckit-analyze` de 2026-12-03). Os demais não bloqueiam a implementação.

**Escopo e regras (PO)**

1. FR-017: trocar "os mesmos parâmetros de `listSectors`" por "os mesmos filtros de `listSectors` (`status`, `search`, `presence` e `type`)", porque o relatório não pagina nem ordena e o contrato de `exportSectorsReport` só tem esses quatro parâmetros (D2).
2. Cenário 2 da história 3: a quantidade de colaboradores por cargo fica para a SPEC-011, como o bloco "Responsáveis por hotel" (D14).

**Textos e telas (UX/UI)**

3. Texto da quantidade de cargos na confirmação da inativação; recomendado: "{n} cargos saem da lista deste setor e continuam ativos nos demais." (D15).
4. Bloco de ações no fim do detalhe, com a explicação do efeito; recomendado: as mensagens das confirmações de inativação e de reativação (D14).
5. Destino de "Ver todos os cargos" (SET 03.3); recomendado: Vínculos → Setores, no setor aberto (D14).
6. Apresentação do painel e do card com o Serviço de Usuários fora do ar; recomendado: barras vazias sem número e indicador escondido (D8).
7. Texto do estado sem conexão, que as Mensagens de Estrutura Organizacional não têm (D11).
8. Tela de "Ver alterações" e textos das duas escolhas; recomendado, como na SPEC-005: "Descartar minhas alterações" e "Revisar sobre a versão atual" (D16).
9. Frames que faltam, listados na seção 11 da Especificação de UX/UI e na spec: estados do "Mostrar mais" e opções do filtro "Tipo de propriedade".
10. Ajustes em frames e no acervo: tirar "Responsáveis por hotel" do SET 03 e o seletor "Seção da edição" do SET 04.1; e o texto do bloqueio na seção 6.5 da Especificação de UX/UI ("21 colaboradores e 5 cargos ativos", "Ver vínculos"), desatualizado em relação à seção 5.2 das Mensagens, que esta spec segue (TASK-UX-022).

**Ajustes da spec apontados pelo `/speckit-analyze` (PO)**

11. FR-013 e cenário 6 da história 3: esta spec entrega o cancelamento dos convites pendentes (no `org-api`, pela SPEC-010); o aviso a quem enviou o convite depende da SPEC-028 e da TASK-DOC-086 e é verificado lá. Recomendado: a spec dizer isso, para o cenário 6 ser aceito neste PR só com o cancelamento.
12. Ajustes de texto, sem mudança de comportamento: citar `structures.sectors.update` no lugar de "Administrador" e "permissão de inativar", conforme a Matriz de permissões e a decisão de 2026-10-28 (TASK-DOC-051); trocar TASK-ORG-059 e TASK-ORG-060 por SPEC-011 e SPEC-010 nas premissas; tirar do "Por que" da história 5 que o backend ainda não respeita `presence`; deixar o rascunho só no FR-008.

## Acompanhamento de complexidade

Sem violações a justificar.
