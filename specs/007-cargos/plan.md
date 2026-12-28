# Plano de implementação: Cargos — lista, cadastro, detalhe e inativação

**Branch da spec**: `docs/SPEC-007-cargos` | **Data**: 2026-12-03 | **Atualizado em**: 2026-12-09 | **Spec**: [spec.md](spec.md)

**Entrada**: especificação da funcionalidade em `specs/007-cargos/spec.md`

**Observação**: este arquivo é do Tech Lead (ADR-039, item 4): as decisões técnicas da funcionalidade ficam aqui. Uma dúvida do dev durante a implementação indica que o plano precisa de ajuste.

## Resumo

As telas de cargos do aplicativo passam a seguir a revisão do Figma, feita sobre os frames da página REVIEW TELAS e trocada em 2026-12-09 pelos frames CARG 07.01 a 07.43 (veja "Atualização de 2026-12-09" abaixo), conforme as decisões já registradas (TASK-DOC-066, TASK-DOC-042, TASK-DOC-051, DEC-012 e a sessão de clarificação de 2026-11-27). O `org-api` passa a aceitar a situação "Todas" na lista e a devolver a data da última atualização do cargo.

**Atualização de 2026-12-09.** A spec trocou os frames da página REVIEW TELAS pelos frames CARG 07.01 a 07.43 da página "SPEC 007 — CARGOS" do Figma e passou a pedir o card "Perfis do cargo" no detalhe ([DEC-055](https://suricatotask.lovable.app/decisoes) q1), o cargo inativo sem **Editar cargo** (DOC-070 q5) e os textos decididos na DEC-031 q2 e q3. Este plano foi ajustado a isso: o D5, o D8, o D9, o D11 e o D12 da [pesquisa](research.md) foram refeitos, entraram o D15 e o D16, e as tarefas T062 a T081 do [tasks.md](tasks.md) refazem o que já estava implementado.

A abordagem técnica (detalhada na [pesquisa](research.md)):

- no `org-api`, `status=all` em `listJobTitles`, com o `StatusFilter` que a SPEC-006 cria para setores (D1), e o campo `updatedAt` no `JobTitle`, lido da coluna `updated_at`, que já existe (D2);
- no aplicativo, a mudança é sobre telas que já existem: "Mostrar mais" e barra fixa (D5), filtro de situação com "Todas" (D6), sem conexão (D8), cadastro com tempo estimado e três ações na conclusão (D9), detalhe com a data da última atualização e o bloco de ações (D11), e inativação com os botões da spec, o bloqueio só por ocupantes, os complementos de `details.effects` e **Ver colaboradores** (D12);
- a inativação no backend é da SPEC-010 (D3), o "Histórico recente" é da SPEC-012 (D4), e o rascunho do cadastro está fora desta spec ([DEC-099](https://suricatotask.lovable.app/decisoes) q1; D10);
- a reativação, já entregue pela TASK-ORG-024, fica, e **Reativar cargo** passa ao bloco de ações do cargo inativo (D13; DEC-030 q1);
- o detalhe lê os perfis do cargo por `getJobTitleRoles`, do Serviço de Usuários, só para quem tem `users.roles.read`; a falha dessa chamada fica no card, com "Perfis indisponíveis no momento.", e o resto do detalhe abre normalmente (D15; DEC-055 q1);
- a falha de rede passa a mostrar uma faixa de sem conexão que mantém o que está na tela (D8), o campo de perfis do cadastro passa a uma folha de seleção múltipla (D16), e os estados de cadastro, detalhe e inativação seguem os frames CARG 07.xx (D9, D11 e D12).

Não há tabela, coluna, migração, serviço, rota, permissão nem dependência nova. O contrato de Estrutura Organizacional ganha um campo opcional de resposta; o de Usuários não muda.

## Contexto técnico

**Linguagem e versão**: Python 3.12 (`org-api`); JavaScript no aplicativo React Native com Expo (`apps/mobile`).

**Dependências principais**: FastAPI, Pydantic v2 e SQLAlchemy, já usados no `org-api`; Expo Router e os componentes de `apps/mobile/src/components/ui/` (`AppModal`, `FilterPanel`, `FilterChips`, `SearchFilterBar`, `ReviewStepForm`, `StateCard`, `InlineNotice`, `StatusBadge`, `Card`); Jest com `jest-expo`. Nenhuma dependência nova.

**Armazenamento**: PostgreSQL do `org-api` (ADR-001), sem mudança de estrutura ([modelo de dados](data-model.md)). Nada do cadastro é guardado no aparelho (DEC-099; D10).

**Testes**: pytest em `tests/unit`, `tests/contract` e `tests/integration` do `org-api`; Jest no aplicativo, nos modos de mock e API, com os casos de [contracts/regras-do-aplicativo.md](contracts/regras-do-aplicativo.md).

**Plataforma alvo**: `org-api` em contêineres gerenciados (ADR-002); aplicativo Android e iOS.

**Partes afetadas**: `services/org-api`, `apps/mobile` e o [Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) (campo `updatedAt` e `x-sura-status`). O aplicativo também consome `getJobTitleRoles` do [Contrato OpenAPI de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml), já `IMPLEMENTADO`, sem alteração (D15).

**Metas de desempenho**: sem mudança de custo no servidor; `updatedAt` vem da mesma linha já lida. No aplicativo, a lista carrega 10 cargos por vez, e "Ver N cargos" faz uma consulta com `pageSize=1` a cada escolha de filtro. O detalhe faz, para quem tem `users.roles.read`, uma segunda chamada, em paralelo com `getJobTitle` (D15).

**Restrições**: nenhuma tela mostra o código interno nem um setor do cargo (RN-ORG-88, RN-ORG-201 e SC-003). A lista não chama o Serviço de Usuários; o detalhe chama só `getJobTitleRoles`, e a falha dela não impede a tela de abrir (SC-006 e FR-014). O aplicativo não decide bloqueio, unicidade nem contagens.

**Escala e escopo**: dezenas de cargos. No `org-api`, 1 operação alterada (`listJobTitles`) e 1 campo novo em todas as respostas com `JobTitle`. No aplicativo, a lista, o cadastro, o detalhe e a inativação de cargo, o mock de cargos e o dos perfis do cargo, o `OptionSheet` (modo de seleção múltipla, D16) e o parâmetro de rota `jobTitleId` da lista de usuários.

## Verificação da constituição

*BLOQUEIO: precisa passar antes da pesquisa da Fase 0. Confira de novo depois do desenho da Fase 1.*

| Princípio | Situação | Como é atendido |
| --- | --- | --- |
| I. Spec primeiro | Passa, com ajustes da spec | `spec.md` esclarecido em 2026-11-27, sem `[NEEDS CLARIFICATION]`; spec, plano e contrato nesta branch, antes do código. Os itens 1 e 2 de "Pendências" alteram o `spec.md` e entram antes do `/speckit-implement` da parte afetada |
| II. Contrato primeiro e compatível | Passa | O contrato ganha `updatedAt`, opcional e só de leitura, no `JobTitle` (D2): acréscimo de campo opcional, sem ADR. `status=all` já está no contrato (DEC-012); o código passa a segui-lo. `camelCase`, `/api/v1`, ADR-011 e ADR-019 sem mudança. O aplicativo usa os mocks enquanto a SPEC-010 não entrega a inativação (ADR-021). O card de perfis do detalhe usa `getJobTitleRoles`, já `IMPLEMENTADO` no contrato de Usuários, e o mock dela (D15) |
| III. Serviços donos dos próprios dados | Passa | Só o banco do `org-api`. A contagem de ocupantes, na inativação, e os perfis do cargo, no detalhe, vêm do Serviço de Usuários por API, sem cópia no `org-api` nem no aparelho |
| IV. Segurança, autorização e LGPD | Passa | Sem permissão nova, nem mudança de token ou escopo: `structures.jobTitles.read`, `.create` e `.update`, as permissões de perfis do cadastro e `users.roles.read` no card de perfis do detalhe, que já existe e é conferida também pelo Serviço de Usuários (D14 e D15). Os perfis do cargo não são dado pessoal. `updatedAt` não é dado pessoal. O cadastro não guarda rascunho no aparelho (DEC-099) |
| V. Auditoria, histórico e observabilidade | Passa, com dependência | Auditoria de cadastro e inativação sem mudança (ADR-008). O histórico funcional do cargo (ADR-029) é da SPEC-012 (D4). Logs JSON com correlação, como hoje |
| VI. Testes em camadas | Passa | Unitários (tradução de `StatusFilter` para cargos, presenter com `updatedAt`), contrato (`status=all`, `updatedAt` em todas as respostas, 400 com valor inválido), integração (`status=all` e `updatedAt` no PostgreSQL), Jest no aplicativo com as tabelas de [contracts/regras-do-aplicativo.md](contracts/regras-do-aplicativo.md); verificação manual dos estados visuais no [guia de validação](quickstart.md) |
| VII. Telas e estados | Passa, com pedidos à UX/UI | Frames CARG 07.01 a 07.43 e estados na spec, com a tabela de divergências. O card "Perfis do cargo" de um cargo sem perfil, que faltava (item 9 de "Pendências"), foi desenhado nos CARG 07.44 e 07.45 em 2026-12-10. Os pedidos à UX/UI da própria spec ("Pendências desta atualização") não bloqueiam |
| VIII. Clientes sem regra de negócio | Passa | O bloqueio vem do 409, a unicidade do nome do `JOB_TITLE_ALREADY_EXISTS`, as contagens de `details`. O aplicativo só escolhe o texto do complemento pelo `parentJobTitleId` do cargo carregado e mostra os perfis que `getJobTitleRoles` devolve, o que é apresentação |
| IX. Simplicidade | Passa | Sem serviço, tabela, coluna ou dependência nova. Os auxiliares da lista de propriedades e o `StatusFilter` da SPEC-006 são importados, e não copiados nem movidos (D1 e D5); nenhuma reorganização. A folha de perfis é um modo opcional do `OptionSheet` que já existe (D16), e a faixa de sem conexão, um componente das telas de cargo sobre o `InlineAlert` (D8); o `expo-network` já é dependência do aplicativo |

**Depois do desenho da Fase 1**: a verificação continua igual. O desenho não acrescentou nada além do que está acima.

**Reconferida em 2026-12-09**, depois da DEC-055 e dos frames CARG 07.xx: continua passando, com as notas acrescentadas acima nos princípios II, III, IV, VII, VIII e IX.

## Contratos e decisões do acervo

- **Contrato** (alterado neste PR): [Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml):
  - schema `JobTitle`: novo campo `updatedAt` (`date-time`, `readOnly`, opcional), o instante da última alteração do cargo (D2);
  - controle do documento cita a SPEC-007.
- **Contrato consumido sem alteração**: [Contrato OpenAPI de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml), `getJobTitleRoles` (`IMPLEMENTADO`, `users.roles.read`), no card "Perfis do cargo" do detalhe (D15).
- **`x-sura-status` ao fim da implementação**, nesta branch: `listJobTitles` passa a `IMPLEMENTADO`; `inactivateJobTitle` continua `AJUSTE_APROVADO` até a SPEC-010; `listJobTitleHistory` continua `APROVADO_NAO_IMPLEMENTADO` até a SPEC-012; os demais de cargo já estão `IMPLEMENTADO` e continuam, com `updatedAt` entregue junto.
- **ADRs vigentes seguidos**: ADR-001, ADR-007, ADR-008, ADR-010, ADR-011, ADR-012, ADR-019, ADR-020, ADR-021, ADR-029 e ADR-030. Não há decisão de mão única nova.
- **Decisões citadas**: DEC-012 (`status=all`); DEC-030 (reativação e "Histórico recente"); DEC-031 (textos da inativação e de sem conexão); [DEC-055](https://suricatotask.lovable.app/decisoes) q1 (perfis no detalhe); DOC-070 q5 (cargo inativo sem **Editar cargo**); ORG-045 q3 (perfis só com `users.roles.read`); TASK-DOC-066 (bloqueios e efeitos da inativação, **Ver colaboradores**); TASK-DOC-042 (cargo sem controle otimista); TASK-DOC-051 (permissão de inativar); decisão de Eduardo Kipper de 2026-10-13 (sem exclusão no MVP).

### Conflitos com decisões e PRs abertos (AGENTS.md, "Como agir", item 5)

1. **SPEC-006 (PR #142), `StatusFilter`.** A SPEC-006 cria `domain/status_filter.py` para setores, e o plano dela (D1a) recomenda que a SPEC-019 fique com propriedades **e cargos**. Esta spec precisa do "Todas" da lista de cargos (D1). **Resolução recomendada**: esta spec entrega `status=all` em `listJobTitles` e importa o `StatusFilter` da SPEC-006; se esta receber merge antes, cria o módulo com o mesmo nome e os mesmos valores. A função de tradução da T006 da SPEC-006 é só para `SectorStatus`: passa a receber o enum de situação como parâmetro, para servir aos dois, ajustada na SPEC-006 ou, se ela receber merge antes como está, pela T007 desta spec. O D1a e o conflito 1 do plano da SPEC-006 passam a dizer que a SPEC-019 fica só com propriedades.
2. **SPEC-006 (PR #142), `ReviewStepForm`.** A T027 da SPEC-006 e a linha correspondente de `contracts/regras-do-aplicativo.md` dela testam que o cadastro de cargo **não** mostra o texto de progresso nem a barra fixa; esta spec os liga (D9). **Resolução recomendada**: a SPEC-006 testa só que as propriedades são opcionais (sem elas, o formulário fica como hoje), sem citar o cadastro de cargo; se ela receber merge antes como está, esta spec inverte aquele teste.
3. **SPEC-019 (PR #155), `status=all` em cargos.** A história 1 e o FR-001 e o FR-012 da SPEC-019 também entregam o "Todas" da lista de cargos. **Resolução recomendada**: com o item 1, a SPEC-019 retira cargos do escopo dela; quem escreve o plano da SPEC-019 ajusta a spec dela.
4. **SPEC-012 (PR #148), "Histórico recente" do cargo.** A história 3 e o FR-006 da SPEC-012 entregam a mesma seção que o FR-013 desta spec. **Resolução recomendada**: a seção fica com a SPEC-012 (D4), e o FR-013 desta spec é ajustado (pendência 2).
5. **SPEC-010 (PR #146), inativação.** Entrega no `org-api` o que o aplicativo e o mock desta spec seguem pelo contrato: é dependência (abaixo). Dois pontos divergem da tela desta spec: o cenário 1 da história 4 e o FR-018 da SPEC-010 pedem que a confirmação informe quantos convites serão cancelados, e o CARG 03.2 tem lá um estado "indisponível (503)" próprio. **Resolução recomendada**: esta spec segue o próprio texto (confirmação sem contagem, porque o contrato não tem consulta prévia dos convites, e 503 com "Não foi possível salvar. Tente novamente."); a contagem na confirmação entra quando a TASK-UX-022 e o contrato definirem a consulta prévia, e o estado 503 próprio, se a UX/UI desenhá-lo. Quem escreve o plano da SPEC-010 alinha a spec dela.
6. **SPEC-008 (PR #143), cadastro aberto por Vínculos e perfis.** O FR-018 da SPEC-008 faz o cadastro aberto por "+ Adicionar cargo" em Vínculos → Setores voltar à seleção com o cargo novo marcado; esta spec mantém as três ações de CARG 02.8 (cenário 8 da história 2). A SPEC-008 também tira Perfis do escopo de Vínculos, mas mantém a edição de perfis que já existe em Vínculos → Cargos, que o pop-up "Perfis não gravados" desta spec usa. **Resolução recomendada**: o segundo PR a receber merge mantém as três ações quando o cadastro vem da lista de cargos e o retorno a Vínculos quando vem de Vínculos; a edição de perfis em `app/links/job-titles/[id].jsx` não sai enquanto o cadastro apontar para lá. Desde 2026-12-09, quem aponta é o resultado "Cargo criado sem perfis" (CARG 07.23), com **Concluir em Vínculos → Cargos**, no lugar do pop-up "Perfis não gravados", com o mesmo destino.
7. **SPEC-005 e SPEC-006, parâmetro de rota da lista de usuários.** As duas acrescentam `propertyId` e `sectorId` à rota de `app/users/index.jsx`; esta acrescenta `jobTitleId` (D12). Sem conflito de regra. **Resolução recomendada**: o primeiro PR a receber merge lê o parâmetro por uma função única, que aceita as três chaves de `user-list-model.js`, e os seguintes só acrescentam a chave.
8. **Contrato, controle do documento.** A SPEC-005 e a SPEC-006 reescrevem as mesmas linhas do cabeçalho do contrato. Sem conflito de regra; o segundo PR a receber merge junta os textos.
9. **SPEC-011 (PR #147).** A Q2 da SPEC-011 ainda pergunta pelo filtro "Setor" da lista de cargos, que o FR-006 desta spec já retirou. **Resolução recomendada**: quem escreve o plano da SPEC-011 retira a Q2.
10. **SPEC-006 (PR #142), sem conexão.** O D11 da SPEC-006 mostra a falha de rede de setores num `StateCard`; desde 2026-12-09, as telas de cargo usam a faixa de sem conexão dos frames CARG 07.xx (D8), com o texto e o comportamento de cada frame ([DEC-096](https://suricatotask.lovable.app/decisoes) q3, de 2026-12-10, que substitui a DEC-029 q5 e a DEC-031 q3 e vale também para setores). Sem conflito de regra. **Resolução recomendada**: esta spec cria a faixa só nas telas de cargo (`features/job-titles/components/JobTitleOfflineBanner`); se a SPEC-006 adotar uma faixa, o segundo PR a receber merge usa a do primeiro, e a mudança para `components/ui/` fica para uma tarefa técnica.

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/007-cargos/
├── spec.md
├── plan.md                         # Este arquivo
├── research.md                     # Fase 0: decisões técnicas D1 a D14
├── data-model.md                   # Fase 1: filtro de situação, updatedAt e estado das telas
├── quickstart.md                   # Fase 1: guia de validação
├── contracts/
│   └── regras-do-aplicativo.md     # Fase 1: lista, cadastro, detalhe, inativação e mock, com casos de teste
├── checklists/
│   └── requirements.md
└── tasks.md                        # Fase 2 (/speckit-tasks)
```

### Código-fonte (raiz do repositório)

```text
services/org-api/
├── src/org_api/
│   ├── domain/
│   │   └── status_filter.py                    # da SPEC-006; criado aqui se esta chegar antes (D1)
│   ├── application/
│   │   ├── job_title_service.py                # status da lista pelo StatusFilter (D1)
│   │   └── ports/job_title_repository.py       # JobTitleQuery.status passa a conjunto de situações (D1)
│   ├── infrastructure/repositories/
│   │   ├── postgres_job_title_repository.py    # conjunto de situações, sem situação única (D1)
│   │   └── in_memory_job_title_repository.py   # o mesmo (D1)
│   └── api/
│       ├── schemas/job_title.py                # status: StatusFilter em JobTitleListQuery (D1)
│       └── job_title_presenters.py             # updatedAt (D2)
└── tests/
    ├── unit/                                   # tradução do StatusFilter; presenter com updatedAt
    ├── contract/                               # test_job_titles_contract.py: status=all, updatedAt, 400
    └── integration/                            # status=all e updatedAt no PostgreSQL

apps/mobile/src/
├── services/
│   ├── job-title-roles/
│   │   └── job-title-roles-service.mock.js     # getJobTitleRoles com 503 pelo interruptor do Serviço de Usuários (D15)
│   ├── job-titles/
│   │   ├── job-titles-service.api.js           # status=all e sortBy/sortOrder na lista (D1 e D5)
│   │   └── job-titles-service.mock.js          # status=all, updatedAt, inativação pelo contrato, 503 (D6 e D12)
│   └── mocks/
│       ├── job-titles-store.js                 # religação dos cargos de baixo e convites zerados (D12)
│       └── fixtures/job-titles-fixtures.js     # updatedAt, ocupantes, convites, Serviço de Usuários fora do ar (D2 e D12)
├── features/
│   └── job-titles/
│       ├── job-title-list-pages.js             # novo: textos de "Mostrar mais" e contagem (D5)
│       ├── job-title-list-filters.js           # novo: filtro de situação com "Todas" e chips (D6)
│       ├── job-title-dialogs.js                # confirmação, bloqueio com Ver colaboradores, três ações,
│       │                                       # sem conexão; sem os pop-ups de reativação (D8, D9, D12 e D13)
│       ├── job-title-presentation.js           # texto do bloqueio e complementos; data de atualização (D11 e D12)
│       └── components/
│           ├── JobTitleCard/                   # só o comentário (D7)
│           ├── JobTitleDataFields/             # campo de perfis com a folha e os chips (D16)
│           ├── JobTitleReview/                 # nome e perfis no mesmo card (D9)
│           ├── JobTitleRolesCard/              # novo: card "Perfis do cargo" do detalhe (D15)
│           └── JobTitleOfflineBanner/          # novo: faixa de sem conexão (D8)
├── components/ui/OptionSheet/                  # modo opcional de seleção múltipla (D16)
└── app/
    ├── job-titles/
    │   ├── index.jsx                           # Mostrar mais, filtros, barra fixa, offline (D5, D6 e D8)
    │   ├── new.jsx                             # progresso, barra fixa, três ações, offline, Cancelar sem pop-up (D8 a D10)
    │   └── [id]/index.jsx                      # topo, Sobre o cargo, Perfis do cargo, ações, barra fixa, inativação (D11 a D13 e D15)
    └── users/index.jsx                         # parâmetro de rota jobTitleId (D12)
```

**Decisão de estrutura**: nenhum diretório novo. No aplicativo, só os módulos `features/job-titles/job-title-list-pages.js` e `job-title-list-filters.js` e os componentes `JobTitleRolesCard` e `JobTitleOfflineBanner`, em `features/job-titles/components/`. O resto muda nos módulos de cargo que já existem, mais a lista de usuários.

## Ordem de entrega

Tudo nesta branch e neste PR (ADR-039, item 3):

1. Spec, plano e contrato (este commit).
2. `org-api`: `status=all` e `updatedAt`, com os testes. É pequeno e libera o modo API da lista e do detalhe.
3. Aplicativo, em paralelo com o item 2, sobre os mocks (ADR-021):
   1. mock e fixtures (D2 e D12), que os testes das telas usam;
   2. lista: carga, filtro, barra fixa e offline (D5, D6 e D8);
   3. cadastro (D9);
   4. detalhe e inativação, com o parâmetro `jobTitleId` da lista de usuários (D11 e D12);
   5. reativação no bloco de ações do cargo inativo (D13; DEC-030 q1).
4. Ajustes de 2026-12-09 (T062 a T081), sobre os mocks, na ordem das histórias: faixa de sem conexão e lista (D8 e D5); folha de perfis e estados do cadastro (D16 e D9); detalhe com o card de perfis e o cargo inativo sem **Editar cargo** (D11 e D15); estados da inativação (D12); e as conferências T058 a T061, refeitas com os frames CARG 07.xx.
5. **Cancelar** do cadastro sem pop-up e sem rascunho (D10; DEC-099 q2), sem esperar outra spec.
6. `x-sura-status` do contrato e verificação manual do [guia de validação](quickstart.md), com o resultado na descrição do PR.

## Dependências

- **SPEC-010 (PR #146)**: inativação no `org-api` (convites cancelados, cargos de baixo religados, `details.effects`, 503, fim do bloqueio por convites e por cargos inferiores). Até o merge, os cenários 1 a 4 da história 4 são verificados no modo de mock; no modo API, depois (D3). A notificação a quem convidou depende também da SPEC-028 e da operação de cancelamento em lote do contrato de Usuários (TASK-DOC-086), fora desta spec (FR-017).
- **SPEC-012 (PR #148)**: "Histórico recente" do detalhe e `listJobTitleHistory` (D4).
- **SPEC-014 (PR #194)**: não é dependência. O rascunho do cadastro só volta depois do merge dela, com o parecer do Jurídico, fora desta spec (DEC-099 q1; D10).
- **SPEC-006 (PR #142)**: `StatusFilter`, as propriedades opcionais do `ReviewStepForm` e o tratamento de sem conexão, reaproveitados se ela receber merge antes (D1, D8 e D9). Não bloqueia: esta spec os cria se chegar antes.
- **UX/UI**: os textos em "Pendências" não bloqueiam a implementação, mas o PR só passa a pronto para revisão com eles definidos ou com o texto provisório aceito pela UX/UI.

## Pendências que não bloqueiam o plano

> **Respondidas em 2026-12-03** na [DEC-030](https://suricatotask.lovable.app/decisoes) (itens 1 a 3) e na [DEC-031](https://suricatotask.lovable.app/decisoes) (itens 4 a 8). Os itens 1 a 3 já entraram no `spec.md`. As respostas seguem a recomendação, com uma diferença no item 7: o complemento dos convites sai sem "e quem enviou cada um será avisado" até o aviso existir (SPEC-028). A lista abaixo fica como registro do pedido.

A numeração é a do pedido enviado à PO e UX/UI (uma pessoa só), e é a que o `tasks.md` e os comentários `PENDENTE` do código citam como "item N". As perguntas estão na [aba Decisões do Suricato](https://suricatotask.lovable.app/decisoes): os itens 1 a 3 na DEC-030 (q1 a q3) e os itens 4 a 8 na DEC-031 (q1 a q5). Os itens 1 e 2 alteram o `spec.md` e precisam entrar nele antes do `/speckit-implement` da parte afetada (o detalhe), porque sem eles o código diverge da spec ou um cenário fica sem teste (princípios I e VI). Os demais não bloqueiam a implementação.

**Escopo e regras (PO)**

1. FR-023 e história 3: a reativação já existe no aplicativo desde a TASK-ORG-024. Recomendado: manter a reativação entregue e trocar o FR-023 por "Esta spec não altera a reativação de cargo, já entregue pela TASK-ORG-024; os frames dela ficam com a UX/UI". Sem a resposta, o plano segue a spec e retira a reativação do detalhe (D13).
2. FR-013, estado "Preenchido" e cenário 1 da história 3: o "Histórico recente" do cargo é entregue pela SPEC-012 (história 3 e FR-006 dela). Recomendado: a spec dizer isso, como a SPEC-006 fez com o histórico da troca de nome (D4).
3. Ajustes de texto: trocar a TASK-ORG-064 pela SPEC-014 e a TASK-ORG-060 pela SPEC-010 nas referências e nas premissas; citar `structures.jobTitles.update` no lugar de "Administrador" no FR-015 e na história 4, conforme a decisão de 2026-10-28 (TASK-DOC-051); no FR-020, incluir a leitura de perfis entre as permissões do cadastro, como o código já exige (SPEC-020); e, no estado "Erro de bloqueio" da história 4, citar os complementos de convites e de cargos inferiores da seção 6.2 das Mensagens, que o plano já usa (D12).

**Textos e telas (UX/UI)**

4. Botões da confirmação da inativação: a spec diz **Sim, inativar** e **Manter ativo**; a seção 6.2 das Mensagens diz **Inativar** e **Cancelar**. Recomendado: o texto da spec, que veio do frame CARG 03.1, e a seção 6.2 das Mensagens alinhada a ele (D12).
5. Bloco de ações no fim do detalhe, com a explicação do efeito; recomendado: a mensagem da confirmação da seção 6.2 das Mensagens, como em setores (D11).
6. Texto do estado sem conexão, que as Mensagens de Estrutura Organizacional não têm; o mesmo pedido da SPEC-006 (D8).
7. Validar os complementos do bloqueio (convites e cargos inferiores) da seção 6.2 das Mensagens, ainda `PENDENTE` na TASK-UX-022 (D12).
8. Ajustes em frames, já pedidos na TASK-UX-015: tirar setor, código, "Propriedades", indicadores e quantidade de colaboradores de CARG 01, 01.1, 02.1, 02.2, 02.8 e 03; tirar o filtro "Setor" de CARG 01.1; acrescentar o campo de perfis ao CARG 02.1 e trocar "Ver vínculos" e "Transfira os colaboradores" no CARG 03.2.

### Pendência de 2026-12-09

O pedido à UX/UI continua a numeração acima. Os demais pedidos à UX/UI desta atualização estão na spec, em "Pendências desta atualização", e não mudam o código: a tela segue a regra da tabela de divergências.

**Textos e telas (UX/UI)**

9. **Resolvido** em 2026-12-09 ([DEC-056](https://suricatotask.lovable.app/decisoes) q1) e desenhado em 2026-12-10 (CARG 07.44 e 07.45): o card mostra "Nenhum perfil definido." e, para quem tem `users.jobTitleRoles.update`, **Concluir em Vínculos → Cargos**. Texto original da pendência: card "Perfis do cargo" de um cargo sem perfil (DEC-056 q1, pendente; a q2 pergunta o que a lista mostra sem conexão antes da primeira carga, que o D8 resolve com o erro de carregamento até a resposta), que existe quando a segunda etapa do cadastro falha (`getJobTitleRoles` devolve lista vazia, D15). Nenhum frame da página "SPEC 007 — CARGOS" desenha esse caso. Recomendado: o card com "Nenhum perfil definido." e, para quem tem `users.jobTitleRoles.update`, **Concluir em Vínculos → Cargos**, como no CARG 07.23, porque leva ao mesmo conserto. Até a resposta, o card mostra só o texto, marcado `PENDENTE` (T077); a ação entra se a UX/UI a aprovar.

## Acompanhamento de complexidade

Sem violações a justificar.
