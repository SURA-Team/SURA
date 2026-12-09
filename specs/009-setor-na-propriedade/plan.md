# Plano de implementação: Setor dentro da propriedade

**Branch da spec**: `docs/SPEC-009-setor-na-propriedade` | **Data**: 2026-12-01 | **Spec**: [spec.md](spec.md)

**Entrada**: especificação da funcionalidade em `specs/009-setor-na-propriedade/spec.md`

**Observação**: este arquivo é do Tech Lead (ADR-039, item 4): as decisões técnicas da funcionalidade ficam aqui. Uma dúvida do dev durante a implementação indica que o plano precisa de ajuste.

## Resumo

O colaborador abre um setor dentro de uma propriedade e vê, com dados reais, a situação, os responsáveis específicos, os colaboradores e os cargos. Quem tem a permissão troca os responsáveis, de 0 a 5, entre os colaboradores do setor naquela propriedade. O contrato de Estrutura Organizacional já descreve as operações (DOC-068 e ADR-036); falta implementá-las no `org-api`, completar o contrato de Usuários de que elas dependem e ligar as telas do aplicativo à API.

A abordagem técnica, detalhada na [pesquisa](research.md):

- **Armazenamento:** duas tabelas novas no `org-api`, a lista de responsáveis por par propriedade e setor e a versão dessa lista, no padrão de `property_type_sectors` (D1). O `ETag` é a versão (D2).
- **Saída do responsável:** usa o mecanismo da SPEC-013. Lá, o `users-api` chama `applyUserPropertyManagerChange` antes do commit da transferência e da inativação, e a SPEC-009 acrescenta a essa operação o efeito no responsável do setor (D3, decisão do Tech Lead de 2026-12-01). Esta branch está empilhada na branch da SPEC-013 desde 2026-12-04 (ADR-039, item 3), e o contrato dessas operações já recebeu os campos da D3.
- **Contrato de Usuários:** `lookupUsersByIds` é implementado e ganha `sectorId`, `sectorCollaborator` e `status`, para conferir quem entra na lista e para os nomes; `listPropertyUserLinks` ganha `sectorId` e `search`. A contagem de convites pendentes por setor e propriedade já existe em `countSectorUserLinks` (D4 e D5).
- **Detalhe da propriedade:** `Property.sectors` ganha a situação opcional de cada setor, para ocultar os setores sem colaboradores (D6).
- **Efeitos em outras operações:** a inativação da propriedade e a retirada do setor do tipo encerram os responsáveis do setor (D7).
- **Aplicativo:** `property-sectors-service.api.js` com `selectServiceImplementation`, edição com principal, busca, limite de 5 e `If-Match`, e "Ver todos" com 10 por página (D9).
- **Fora deste plano:** o histórico do setor na propriedade, com os PROP 09.30 a PROP 09.41 e a gravação de `managersChanged`, fica com a SPEC-012 ([DEC-020](https://suricatotask.lovable.app/decisoes)); a foto nas listas de pessoas é decidida à parte ([DEC-021](https://suricatotask.lovable.app/decisoes) e DEC-025). A lista de colaboradores mostra iniciais, nome e cargo.

Não há serviço, fila nem dependência nova. Há duas migrações: as tabelas novas do `org-api` e um índice no `users-api`.

## Contexto técnico

**Linguagem e versão**: Python 3.12 (`org-api` e `users-api`); JavaScript no aplicativo React Native com Expo (`apps/mobile`).

**Dependências principais**: FastAPI, Pydantic v2, SQLAlchemy e Alembic, já usados nos serviços; Jest 30 com `jest-expo` e `react-test-renderer` no aplicativo; `expo-file-system` e `expo-sharing` já instalados. Nenhuma dependência nova.

**Armazenamento**: PostgreSQL de cada serviço (ADR-001). O `org-api` ganha `property_sector_manager_versions` e `property_sector_managers`; o `users-api` ganha o índice `(property_id, sector_id)` em `user_official_links` ([modelo de dados](data-model.md)).

**Testes**: pytest em `tests/unit`, `tests/contract` e `tests/integration` dos dois serviços; Jest no aplicativo. Os casos estão em [contracts/casos-de-teste.md](contracts/casos-de-teste.md).

**Plataforma alvo**: serviços em contêineres gerenciados (ADR-002); aplicativo Android e iOS.

**Partes afetadas**: `services/org-api`, `services/users-api` e `apps/mobile`. Também mudam o Contrato OpenAPI de Estrutura Organizacional, o de Usuários e a seção de consequências do ADR-036.

**Dependência**: a SPEC-013 (PR #150) cria as operações internas que a D3 estende e muda o responsável da propriedade, que serve de referência ao setor. Esta branch está empilhada na branch da SPEC-013 desde 2026-12-04 (ADR-039, item 3): a D3 e o cenário 9 da história 2 usam o código dela, e o PR fica em rascunho até o merge dela (veja [Pendências](#pendências)).

**Metas de desempenho**: o detalhe do setor faz no máximo 3 chamadas ao `users-api` (`countSectorUserLinks`, `lookupUsersByIds` com até 5 identificadores e a primeira página de `listPropertyUserLinks`), as duas primeiras em paralelo. `getProperty` ganha 1 chamada a `countSectorUserLinks` para todos os setores do tipo. A troca de responsáveis faz 1 chamada a `lookupUsersByIds`, só com quem entra. A lista por setor usa o índice novo. O efeito da transferência e da inativação é uma consulta por `user_id` na transação de `applyUserPropertyManagerChange`.

**Restrições**: segurança e LGPD (constituição, IV): a auditoria grava só identificadores; a busca por nome não procura no e-mail, que depende de `users.personalData.read`. Escrita em modo *fail closed*: sem resposta do `users-api`, nada é gravado (HTTP 503). Leitura degrada como o contrato manda: nomes omitidos, `collaboratorsCount` e `link.status` nulos.

**Escala e escopo**: 4 operações novas no `org-api` (`getPropertySector`, `getPropertySectorManagers`, `replacePropertySectorManagers` e o filtro `sectorId` com `search` em `listPropertyLinkedUsers`), mais efeitos em `getProperty`, `inactivateProperty` e `replacePropertyTypeSectors`; 2 operações do `users-api` (`lookupUsersByIds`, nova no código, e `listPropertyUserLinks`); 2 telas do aplicativo (PROP 09.03 e PROP 09.14), a lista "Ver todos" e o detalhe da propriedade. Até 5 responsáveis por par; setores por tipo abaixo de 100.

## Verificação da constituição

*BLOQUEIO: precisa passar antes da pesquisa da Fase 0. Confira de novo depois do desenho da Fase 1.*

| Princípio | Situação | Como é atendido |
| --- | --- | --- |
| I. Spec primeiro | Passa | `spec.md` esclarecido em 2026-11-27 e ajustado pela PO em 2026-12-02 com a DEC-020 e a DEC-021 e em 2026-12-04 no FR-011, sem `[NEEDS CLARIFICATION]`. Spec, plano e contratos na branch da spec, antes do código |
| II. Contrato primeiro e compatível | Passa | Os dois contratos são alterados neste PR, antes do código. Só acréscimos: parâmetros opcionais (`sectorId`, `search`), campos opcionais (`sectorCollaborator`, `status`, `jobTitle`, `linkStatus`) e a descrição do comportamento já aprovado. Nenhuma rota ou campo sai. `camelCase`, `/api/v1`, validação e respostas de autorização seguem os ADR-010, ADR-011, ADR-012 e ADR-019 |
| III. Serviços donos dos próprios dados | Passa | Os responsáveis ficam no `org-api`, com o `userId` sem chave estrangeira para outro banco. Situação e vínculo do usuário continuam no `users-api` e são consultados por API, sem réplica (D4); a saída chega pela operação interna da SPEC-013 (D3). Nada vai para o `sura-common` |
| IV. Segurança, autorização e LGPD | Passa, com exceção justificada | A permissão e o escopo já estão decididos no ADR-036 e no ADR-007; o alcance usa a regra da SPEC-020 (`resolve_property_reach`) e a DEC-016, q1, para o 404 e o 403. Nenhuma decisão nova de segurança. As chamadas do `org-api` ao `users-api` ainda saem sem o token de serviço do ADR-031, a mesma exceção da SPEC-013, justificada em [Acompanhamento de complexidade](#acompanhamento-de-complexidade) até a TASK-USER-034 (D8) |
| V. Auditoria e observabilidade | Passa | Eventos novos `PropertySectorManagersReplaced` e `PropertySectorManagersEnded`, só com identificadores (ADR-008). A correlação é propagada nas chamadas ao `users-api`, como nos clientes atuais. O histórico funcional (ADR-029) fica com a SPEC-012 (DEC-020); os eventos trazem o que ela precisa se decidir preencher o histórico das trocas anteriores a ela a partir da auditoria |
| VI. Testes em camadas | Passa | Unitários das regras de lista e de conferência; contrato de cada operação nova e alterada nos dois serviços; integração das tabelas novas, com concorrência, e do filtro por setor no PostgreSQL; Jest no serviço e nas telas. Cada cenário de aceite das histórias 1 e 2 tem caso na [tabela de casos de teste](contracts/casos-de-teste.md) |
| VII. Telas e estados | Passa | Estados e frames estão na spec: página SPEC 009 do Figma, PROP 09.01 a PROP 09.48, entregue em 2026-12-09 (aa8a24c2). Os estados que não tinham frame e a lista "Ver todos" foram resolvidos pelos frames da página SPEC 009 (pendência 4); a conferência é a T057 e a T058 |
| VIII. Clientes sem regra de negócio | Passa | O aplicativo valida o limite de 5 e o principal só para resposta rápida; o servidor decide e o aplicativo trata os erros do contrato (D9) |
| IX. Simplicidade | Passa | Sem serviço, fila, cache ou dependência nova. A saída do responsável reaproveita as operações internas da SPEC-013, em vez de criar um segundo mecanismo (D3). Duas tabelas e dois índices |

**Depois do desenho da Fase 1**: a verificação continua igual. O desenho acrescentou os campos opcionais dos contratos, os efeitos em `inactivateProperty` e `replacePropertyTypeSectors` e os campos opcionais das operações internas da SPEC-013, cobertos nos princípios II, III e V.

## Contratos e decisões do acervo

- **Contratos** (alterados neste PR):
  - [Contrato OpenAPI de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml):
    - `listPropertyUserLinks`: `sectorId` e `search` opcionais; passa a `AJUSTE_APROVADO`;
    - `lookupUsersByIds`: `sectorId` opcional, que exige `propertyId`; `UserLookupItem` ganha `status` e, com `sectorId`, `sectorCollaborator`; continua `APROVADO_NAO_IMPLEMENTADO` até a implementação desta spec.
  - [Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml):
    - `listPropertyLinkedUsers`: `search` opcional e `LinkedUser.jobTitle` opcional; sai a pendência do filtro por setor;
    - `getPropertySector`, `getPropertySectorManagers` e `replacePropertySectorManagers`: pendências resolvidas (a de `reference.manager` saiu com a SPEC-013); nomes e conferência de quem entra por `lookupUsersByIds`; saída pelo efeito da transferência e da inativação da SPEC-013;
    - `getProperty`: `Property.sectors` passa a `PropertySectorRef`, com `linkStatus` opcional;
    - `inactivateProperty` e `replacePropertyTypeSectors`: o encerramento dos responsáveis do setor descrito.
    - `checkUserPropertyManagerChange` e `applyUserPropertyManagerChange`, da SPEC-013: `UserPropertyManagerChangeInput.destinationSectorId` e `UserPropertyManagerChangeResult.sectorEffects`, opcionais, e o efeito no responsável do setor; passam a `AJUSTE_APROVADO`. Aplicados em 2026-12-04, sobre a SPEC-013 empilhada, antes do código da D3.
  - O que muda em cada operação está em [contracts/alteracoes-dos-contratos.md](contracts/alteracoes-dos-contratos.md).
- **ADRs** seguidos: ADR-001, ADR-007 (com a DEC-016), ADR-008, ADR-011, ADR-017, ADR-019, ADR-029, ADR-031, ADR-036 e ADR-040. O ADR-036 tem a seção "Consequências" atualizada neste PR: o item "Dependências do Serviço de Usuários" passa a apontar a D3. A decisão do ADR-036 não muda.
- **Decisões do Suricato**: DOC-068 (q1 a q19), DEC-016 (q1 e q7).

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/009-setor-na-propriedade/
├── spec.md
├── plan.md              # Este arquivo
├── research.md          # Decisões técnicas D1 a D10
├── data-model.md        # Tabelas, índice e regras da lista
├── quickstart.md        # Como validar de ponta a ponta
├── contracts/
│   ├── alteracoes-dos-contratos.md   # Resumo do que muda nos contratos oficiais
│   └── casos-de-teste.md             # Cenário de aceite → teste
├── checklists/
│   └── requirements.md
└── tasks.md             # Saída do /speckit-tasks (não criado por este comando)
```

### Código-fonte (raiz do repositório)

```text
services/org-api/
├── alembic/versions/20261201_spec009a_property_sector_managers.py   # novo
├── src/org_api/
│   ├── api/
│   │   ├── routes/properties.py              # 3 rotas novas; sectorId e search em linked-users
│   │   ├── schemas/property.py               # PropertyLinkedUsersQuery, PropertySectorManagersInput
│   │   └── presenters.py                     # PropertySectorDetail, PropertySectorRef, LinkedUser.jobTitle
│   ├── application/
│   │   ├── property_sector_service.py        # novo: detalhe, consulta, troca e conferência
│   │   ├── property_service.py               # Property.sectors com linkStatus; inativação encerra
│   │   ├── property_type_sector_service.py   # retirada do setor encerra
│   │   ├── (caso de uso de check/apply da SPEC-013)  # efeito no setor (D3)
│   │   └── ports/                            # PropertySectorManagerRepository, UserLookup, PropertyManagerReference
│   ├── domain/
│   │   ├── property_sector_managers.py       # novo: regras da lista (0 a 5, principal, RN-ORG-44/47)
│   │   └── audit.py                          # 2 ações novas
│   └── infrastructure/
│       ├── database/models/property_sector_managers.py           # novo
│       ├── repositories/postgres_property_sector_manager_repository.py  # novo
│       └── clients/users_api_user_lookup_client.py               # novo: lookupUsersByIds
└── tests/{unit,contract,integration}/

services/users-api/
├── alembic/versions/20261201_spec009a_official_link_sector_index.py  # novo
├── src/users_api/
│   ├── api/routes.py, api/schemas.py, api/internal_auth.py   # lookupUsersByIds; sectorId e search
│   ├── application/user_link_queries.py, user_lookup_queries.py (novo)
│   ├── application/user_transfer_service.py   # envia destinationSectorId (D3)
│   └── infrastructure/postgres_user_link_repository.py
└── tests/{unit,contract,integration}/

apps/mobile/src/
├── app/properties/[id]/index.jsx                       # abre o setor também no modo API
├── app/properties/[id]/sectors/[sectorId]/index.jsx    # PROP 09.03
├── app/properties/[id]/sectors/[sectorId]/edit.jsx     # PROP 09.14
├── app/properties/[id]/sectors/[sectorId]/collaborators.jsx   # novo: "Ver todos"
├── features/properties/use-property-sector.js
├── features/properties/components/{PropertyDetails,PropertySectorStates}/
├── features/properties/property-sector-managers-model.js     # novo: rascunho da lista
└── services/property-sectors/
    ├── property-sectors-service.js       # selectServiceImplementation
    ├── property-sectors-service.api.js   # novo
    └── property-sectors-service.mock.js  # alinhado ao contrato
```

**Decisão de estrutura**: segue as camadas da constituição em cada serviço e o padrão de serviço duplo (`.api` e `.mock`) do aplicativo. O caso de uso novo fica em `property_sector_service.py`, e não em `property_service.py`, que já passa de 800 linhas.

## Pendências

**Dependência técnica.** A D3 e o cenário 9 da história 2 usam `checkUserPropertyManagerChange` e `applyUserPropertyManagerChange`, da SPEC-013 (PR #150). Esta branch está empilhada na branch da SPEC-013 desde 2026-12-04 (ADR-039, item 3), e o contrato dessas operações recebeu os campos da D3 no mesmo dia (veja [Contratos e decisões do acervo](#contratos-e-decisões-do-acervo)). O `/speckit-implement` não espera o merge da SPEC-013: o PR fica em rascunho até esse merge, e a branch recebe de novo a da SPEC-013 quando a revisão dela trouxer mudanças.

Decisões de escopo e de tela, que não são do Tech Lead (ADR-032).

1. **Histórico do setor na propriedade** — resolvida. A história 3, o FR-006 e o registro no histórico do FR-005 e dos cenários 1 e 9 da história 2 passaram para a SPEC-012 ([DEC-020](https://suricatotask.lovable.app/decisoes), da PO, em 2026-12-02, aplicada no `spec.md`). A SPEC-009 esconde "Ver histórico" no PROP 09.03 no modo API e não altera os PROP 09.30 a PROP 09.41. A DEC-020 pede à SPEC-012 que defina se as trocas feitas antes dela entram no histórico a partir da auditoria; o evento da D10 já traz os dados para isso.
2. **Foto na lista de colaboradores** — resolvida. A lista mostra iniciais, nome e cargo, e a foto nas listas de pessoas é decidida à parte ([DEC-021](https://suricatotask.lovable.app/decisoes), da PO, em 2026-12-02, e DEC-025).
3. **Ajustes de texto no `spec.md`** — feitos pela PO em 2026-12-04, no commit `56c3b11`: o FR-011 e o caso de borda dos convites usam a contagem que já existe em `countSectorUserLinks`, e a SPEC-012 é citada pelo [PR #148](https://github.com/SURA-Team/SURA/pull/148).
4. **Estados sem frame, lista "Ver todos" e busca sem resultados** (UX/UI) — resolvida pelos frames da página SPEC 009 do Figma, entregues em 2026-12-09 (aa8a24c2): PROP 09.07 a PROP 09.13 e PROP 09.42 a PROP 09.47 (estados do detalhe e "Ver todos") e PROP 09.20 a PROP 09.29 e PROP 09.48 (estados da edição e busca sem resultados), na seção "Telas e frames do Figma" do `spec.md`. Os pedidos tinham sido feitos nas tarefas "SPEC-009 — Frame e estados da lista 'Ver todos' dos colaboradores do setor" e "SPEC-009 — Estado 'busca sem resultados' na edição do responsável (PROP 05.1)", da lista UX/UI do Suricato, criadas em 2026-12-02. A conferência das telas é a T057 e a T058.

## Acompanhamento de complexidade

| Violação | Por que é necessária | Alternativa mais simples descartada porque |
|----------|----------------------|--------------------------------------------|
| As chamadas do `org-api` ao `users-api` saem sem o token de serviço que o princípio IV exige (ADR-031): `lookupUsersByIds` sem credencial, como `listPropertyManagerCandidates` hoje, e `listPropertyUserLinks` e `countSectorUserLinks` com o token do usuário, como já fazem. As do `users-api` a `checkUserPropertyManagerChange` e `applyUserPropertyManagerChange`, com `destinationSectorId` (D3), já levam o token desde a revisão do Tech Lead de 2026-12-09 na SPEC-013 (#150, T088). | O `org-api` ainda não obtém o token de serviço; a obtenção é da TASK-USER-034. O `users-api` o obtém desde a SPEC-022 (T086). Até lá, a rota interna nova do `users-api` (`lookupUsersByIds`) segue o padrão das existentes: entra em `INTERNAL_OPERATION_CONSUMERS`, verifica o token com `sura_common.service_auth` fora de `local` e `test`, nunca é exposta no gateway de API e só é alcançada pela rede interna. O contrato já registra a pendência em `lookupUsersByIds`. É a mesma exceção da SPEC-013 (C3 da análise dela). A exceção cai quando a TASK-USER-034 for entregue, sem mudança nesta spec. | Esperar a TASK-USER-034 travaria o detalhe e a troca de responsáveis por uma lacuna que já vale para todas as rotas internas. Exigir o token também em `local` e `test` quebraria o ambiente local, porque nenhum serviço o emite. |
