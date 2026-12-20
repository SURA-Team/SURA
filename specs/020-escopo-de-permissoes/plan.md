# Plano de implementação: Escopo das permissões no backend e no aplicativo

**Branch da spec**: `docs/SPEC-020-escopo-de-permissoes` | **Data**: 2026-11-25 | **Spec**: [spec.md](spec.md)

**Entrada**: especificação da funcionalidade em `specs/020-escopo-de-permissoes/spec.md`

**Observação**: este arquivo é do Tech Lead (ADR-039, item 4): as decisões técnicas da funcionalidade ficam aqui. Uma dúvida do dev durante a implementação indica que o plano precisa de ajuste.

## Resumo

Quem recebe uma permissão limitada à própria propriedade ou ao próprio setor passa a ter acesso dentro desse limite. Hoje essa pessoa é tratada como se não tivesse a permissão. O catálogo e os contratos passam a dizer os escopos aceitos, e o aplicativo deixa de oferecer a ação que a pessoa não pode fazer.

A abordagem técnica, detalhada na [pesquisa](research.md):

- **Regra de alcance:**
  - uma função pura de domínio no `users-api` e outra no `org-api` calculam o alcance a partir das concessões e do vínculo oficial de quem faz a requisição (D2);
  - o setor é o par propriedade e setor;
  - quem não tem vínculo recebe 403;
  - o inativo fica fora de qualquer escopo (D5).
- **Vínculo de quem chama:** o `org-api` o obtém numa operação interna nova do `users-api`, `getUserOfficialLink`, só quando a permissão veio apenas com escopo. Não há cache (D1).
- **Listagens:** o alcance vira condição da consulta, igual na página e no total (D4). As rotas internas de vínculos recusam o pedido inteiro quando alguma propriedade está fora do alcance. O `org-api` passa a devolver como 403 o 403 do `users-api`, que hoje vira 503 (D6).
- **Candidato a responsável:** passa a depender de `propertyId`. Numa propriedade nova, só quem tem a permissão sem escopo pode ser responsável, e quem tem a leitura só com escopo consegue buscar esses candidatos no cadastro (D7; DEC-016, q4 e q5).
- **Convite:** segue o ADR-030, com o alcance e a trava do cargo inferior (D8).
- **Catálogos:** registram os escopos aceitos, e o `org-api` declara `structures.propertySectorManagers.update` e `structures.history.read` (D9 e D10).
- **Aplicativo:** lê o `scope` e o vínculo da própria pessoa e confere a permissão com o recurso da tela (D11).

Não há tabela, coluna, migração, serviço nem dependência nova. A regra fica registrada no ADR-007, revisto neste PR (D13) e completado pela decisão DEC-016 do Suricato, de 2026-11-25, que confirmou as decisões técnicas de permissão deste plano (D3, D4, D6 e D7) e resolveu as brechas apontadas pelo `/speckit-analyze` do dev dono.

## Contexto técnico

**Linguagem e versão**: Python 3.12 (`users-api` e `org-api`); JavaScript no aplicativo React Native com Expo (`apps/mobile`).

**Dependências principais**: FastAPI, Pydantic v2 e SQLAlchemy, já usados nos serviços; Jest com `jest-expo` no aplicativo. Nenhuma dependência nova.

**Armazenamento**: PostgreSQL de cada serviço (ADR-001), sem migração. O `users-api` lê `user_official_links` e `role_permissions`; o `org-api` não grava nada novo ([modelo de dados](data-model.md)).

**Testes**: pytest em `tests/unit`, `tests/contract` e `tests/integration` dos dois serviços; Jest no aplicativo. Os casos estão em [contracts/casos-de-teste-do-escopo.md](contracts/casos-de-teste-do-escopo.md).

**Plataforma alvo**: serviços em contêineres gerenciados (ADR-002); aplicativo Android e iOS.

**Partes afetadas**: `services/users-api`, `services/org-api` e `apps/mobile`. O `files-api` não muda (FR-010). Também mudam os contratos de Usuários e de Estrutura Organizacional, o ADR-007 e os documentos do FR-014 ao FR-016.

**Metas de desempenho**: quem tem a permissão sem escopo, como o `admin`, que é o único perfil do MVP, não ganha nenhuma chamada nova. Quem tem a permissão só com escopo ganha uma chamada interna do `org-api` ao `users-api` por requisição protegida, uma leitura por chave primária. As listagens com escopo ficam iguais ou mais leves, porque o filtro reduz o resultado.

**Restrições**: segurança e LGPD (constituição, IV), em modo *fail closed*: sem vínculo, sem permissões resolvidas ou com o `users-api` indisponível, nenhuma operação é concedida por omissão. A resposta 403 não revela se o recurso existe (D3).

**Escala e escopo**: 8 permissões com escopo; 10 operações do `users-api` (`listUsers`, `getUser`, `inviteUser`, `listInvitations`, `resendInvitation`, `cancelInvitation`, as 4 rotas internas de vínculos, mais os candidatos a responsável e a operação nova); 6 verificações de `structures.properties.read` no `org-api`, mais a conferência do responsável; 4 áreas do aplicativo (Estrutura Organizacional, Usuários, Arquivos e Vínculos).

## Verificação da constituição

*BLOQUEIO: precisa passar antes da pesquisa da Fase 0. Confira de novo depois do desenho da Fase 1.*

| Princípio | Situação | Como é atendido |
| --- | --- | --- |
| I. Spec primeiro | Passa | `spec.md` esclarecido em 2026-11-24, sem `[NEEDS CLARIFICATION]`. As duas decisões tomadas no planejamento (histórico do setor e do cargo; inativos) foram levadas ao `spec.md`. Spec, plano e contratos na branch da spec, antes do código |
| II. Contrato primeiro e compatível | Passa | Os dois contratos são alterados neste PR (veja abaixo). Só acréscimos (operação interna nova e parâmetros opcionais) e restrições de alcance para quem tem a permissão só com escopo, que no MVP não existe: nenhum cliente publicado perde acesso. `camelCase`, `/api/v1`, validação e respostas de autorização seguem o ADR-010, o ADR-011, o ADR-012 e o ADR-019 |
| III. Serviços donos dos próprios dados | Passa | O vínculo continua no `users-api`; o `org-api` o consulta por API (D1) e não o guarda. Nada vai para o `sura-common` (D2) |
| IV. Segurança, autorização e LGPD | Passa | Decisões de mão única registradas no ADR-007 revisto neste PR (D13), inclusive as da DEC-016 (q1 a q6). *Fail closed* em todos os casos (FR-005, FR-011 e FR-022). A operação nova não devolve dado pessoal e segue o ADR-031 |
| V. Auditoria e observabilidade | Passa | A recusa continua registrando o evento `ACCESS_FORBIDDEN` no `org-api` (`api/access_audit.py`). A chamada nova propaga o identificador de correlação, como as demais chamadas entre serviços |
| VI. Testes em camadas | Passa | Unitários da função de alcance nos dois serviços; contrato para cada operação com os perfis SE, PR, ST e SV; integração das consultas com o filtro de alcance; Jest no aplicativo. Cada cenário de aceite tem caso na tabela de casos de teste. O cenário 10 da US1 (histórico) é conferido pelo teste unitário da função de alcance, e o teste de contrato das operações de histórico fica com a SPEC-012 (DEC-016, q7) |
| VII. Telas e estados | Passa | Estados e frames estão na spec. O estado de erro do aviso de administrador único não tem frame e foi decidido pela UX/UI na [DEC-019](https://suricatotask.lovable.app/decisoes), em 2026-11-27 (veja Pendências) |
| VIII. Clientes sem regra de negócio | Passa | O aplicativo só esconde a ação; o servidor decide, e o 403 continua mostrando o aviso (D11) |
| IX. Simplicidade | Passa | Sem serviço, tabela, migração, cache ou dependência nova; sem contexto global novo no aplicativo; a reorganização se limita a extrair `in_scope` para um módulo próprio, usado pela regra nova |

**Depois do desenho da Fase 1**: a verificação continua igual. O desenho acrescentou só a operação interna `getUserOfficialLink` e os parâmetros opcionais `propertyId`, já cobertos nos princípios II e IV.

## Contratos e decisões do acervo

- **Contratos** (alterados neste PR):
  - [Contrato OpenAPI de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml):
    - descrição geral com os escopos aceitos e a regra, e links para as matrizes de Usuários, de Estrutura Organizacional e de Arquivos;
    - escopo em `listUsers`, `getUser`, `listInvitations`, `resendInvitation`, `cancelInvitation` e nas quatro rotas internas de vínculos;
    - `propertyId` opcional em `listPropertyManagerCandidates` e `lookupUsersByIds`;
    - operação interna nova `getUserOfficialLink`;
    - resposta 503 declarada em `listUsers`, `getUser` e `listInvitations` (FR-005);
    - as operações cujo comportamento muda passam a `AJUSTE_APROVADO`.
  - [Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml):
    - descrição geral com os escopos aceitos e a convenção de propagar o 403 do Serviço de Usuários;
    - escopo em `listProperties`, `getProperty` (e nas operações sob `/properties/{id}`), `listPropertyLinkedUsers`, `getPropertyFormOptions` e `listPropertyManagers`, que ganha `propertyId` e, sem ele, devolve só os candidatos sem escopo a quem tem a leitura só com escopo (DEC-016, q5);
    - escopo nos históricos: a pendência da TASK-DOC-064 sobre o histórico do setor e do cargo foi resolvida;
    - `propertyId` na conferência do responsável de `updateProperty` e `activateProperty`;
    - retiradas as três pendências de "desenho provisório" sobre a permissão de inativar setor e cargo, já decidida na TASK-DOC-051 (FR-016).
  - A pasta `contracts/` desta spec só tem a [tabela de casos de teste](contracts/casos-de-teste-do-escopo.md), que não substitui os contratos oficiais.
- **ADRs**:
  - **Revisto neste PR:** [ADR-007 — Modelo de autorização](../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md), com a seção "Avaliação do escopo nas operações" (FR-017 e D13).
  - **Seguidos:** ADR-001, ADR-010, ADR-011, ADR-012, ADR-016, ADR-017, ADR-019, ADR-021, ADR-030, ADR-031 e ADR-036.
- **Conflitos com PRs abertos** (AGENTS.md, "Como agir", item 5):
  - **#148, SPEC-012 (Histórico da estrutura):** o FR-008 dela tem em aberto como o escopo `property` vale para o histórico do setor e do cargo. Resolução recomendada: a SPEC-012 cita a decisão desta spec (403 para quem tem a permissão só com escopo) e aplica a regra às operações de histórico que cria (D9).
  - **#145, SPEC-009, e #150, SPEC-013:** criam operações com `structures.properties.read` e `structures.propertySectorManagers.update`. Resolução recomendada: usam a função de alcance desta spec. A que receber merge depois aplica a regra às operações da outra.
  - **#152, SPEC-015 (Usuários: lista, convite e detalhe):** a lista "esconde os inativos, salvo com o filtro de situação". Para quem tem a permissão só com escopo, o filtro de inativos devolve a lista vazia (D5). Resolução recomendada: a SPEC-015 cita esta regra.
  - **#155, SPEC-019 (Opções de filtro do servidor):** as opções vêm "já cortadas pelo escopo" (DOC-073); usam o mesmo alcance desta spec.
  - **#147, SPEC-011 (Contadores):** o FR-011 dela deixa em aberto o escopo dos indicadores de cargos. A regra de contagem desta spec (D6) é a base.
  - **#144, SPEC-005, e #156, SPEC-021:** alteram os mesmos arquivos de contrato. O segundo a receber merge resolve o conflito de texto.

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/020-escopo-de-permissoes/
├── spec.md
├── plan.md                              # Este arquivo
├── research.md                          # Fase 0: decisões técnicas D1 a D13
├── data-model.md                        # Fase 1: escopos aceitos e alcance
├── quickstart.md                        # Fase 1: guia de validação
├── contracts/
│   └── casos-de-teste-do-escopo.md      # Fase 1: casos por operação e perfil
├── checklists/
│   └── requirements.md
└── tasks.md                             # Fase 2 (/speckit-tasks)
```

### Código-fonte (raiz do repositório)

```text
services/users-api/
├── src/users_api/
│   ├── domain/scope.py                          # novo: alcance; recebe o in_scope de domain/transfer.py
│   ├── domain/permissions.py                    # allowedScopes de users.users.read e users.links.read
│   ├── application/ports/                       # porta do vínculo de quem chama, fora do TransferRepository
│   ├── application/user_queries.py              # listUsers e getUser com alcance
│   ├── application/user_link_queries.py         # rotas internas de vínculos com alcance
│   ├── application/invitation_service.py        # convite com alcance e cargo inferior (ADR-030)
│   ├── application/property_manager_candidate_queries.py   # propertyId e concessão com escopo
│   ├── application/official_link_queries.py     # novo: getUserOfficialLink
│   ├── infrastructure/postgres_*                # condição de alcance na página e no total
│   └── api/routes.py e schemas.py               # propertyId e a rota nova
└── tests/unit, tests/contract e tests/integration

services/org-api/
├── src/org_api/
│   ├── domain/permissions.py                    # scopes_of, 2 permissões novas e o mapa de escopos aceitos
│   ├── domain/scope.py                          # novo: alcance property
│   ├── register_permission_catalog.py           # allowedScopes a partir do mapa
│   ├── application/property_service.py          # get, list, list_linked_users, list_selectable e conferência do responsável
│   ├── application/property_form_service.py     # list_managers com propertyId
│   ├── application/ports/                       # porta do vínculo de quem chama
│   ├── infrastructure/clients/users_api_official_link_client.py   # novo: getUserOfficialLink
│   ├── infrastructure/clients/users_api_*       # 403 do users-api vira 403, e não 503; propertyId nos candidatos
│   └── infrastructure/repositories/postgres_property_repository.py   # filtro por propriedades
└── tests/unit, tests/contract e tests/integration

apps/mobile/src/
├── services/permissions/                        # getUserGrants ({ code, scope }) na API e no mock
├── hooks/useUserPermissions.js                  # grants, vínculo da própria pessoa e can(code, alvo)
├── app/files/index.jsx                          # "Enviar arquivo" com files.files.create
├── app/properties/**                            # ações do detalhe com o alvo; propertyId no responsável
├── app/users/**                                 # estado de erro; 403 de reenviar e cancelar convite
├── app/job-titles/index.jsx                     # "Cadastrar cargo" com as permissões do formulário
├── app/links/index.jsx                          # estado de erro do aviso de administrador único
└── services/mocks/fixtures/permissions-fixtures.js   # concessões com escopo para os testes
```

**Decisão de estrutura**: a regra fica no domínio de cada serviço (`domain/scope.py`). Os casos de uso só pedem o alcance e o aplicam, na consulta ou na comparação com o recurso. No aplicativo, a regra fica no hook de permissões, e as telas só informam o alvo.

## Ordem de entrega

Tudo na branch `docs/SPEC-020-escopo-de-permissoes`, no PR #157, conforme o item 3 do ADR-039:

1. Neste commit: spec esclarecida, plano, contratos e a revisão do ADR-007.
2. O dev dono roda `/speckit-tasks` e `/speckit-analyze` e leva as brechas ao Tech Lead. Feito em 2026-11-25: as brechas foram decididas na DEC-016 e levadas a este plano, à pesquisa, à tabela de casos de teste, aos contratos e ao ADR-007.
3. Implementação, nesta ordem:
   1. `users-api`: função de alcance, porta do vínculo e `getUserOfficialLink`, consultas, rotas de vínculos, candidatos, convite e catálogo;
   2. `org-api`: `scopes_of`, cliente do vínculo, consultas de propriedade, responsável, propagação do 403 e catálogo;
   3. aplicativo;
   4. documentos do FR-014 ao FR-016 (lista abaixo).
4. O registro dos escopos nos catálogos sai no mesmo deploy da avaliação (D10).

Documentos a corrigir na implementação (FR-014 ao FR-016, lista da TASK-DOC-081):

- [README dos contratos OpenAPI](../../docs/04-contratos/openapi/README.md): apontar para as três matrizes;
- [Matriz de Permissões — Estrutura Organizacional](../../docs/03-modulos/estrutura-organizacional/matriz-de-permissoes.md):
  - a seção 5 passa a ser uma referência à Matriz de Usuários;
  - sai o PENDENTE do registro dos escopos;
  - sai o parágrafo sobre `allowedScopes: []`;
- [Matriz de Permissões — Usuários](../../docs/03-modulos/usuarios/matriz-de-permissoes.md): a frase que remete à TASK-DOC-075 passa a apontar para a seção nova do ADR-007;
- FEAT-USER-004 e TASK-USER-006: a pendência de escopo por perfil passa a apontar para a Matriz de Usuários;
- ADR-013 (linha 67), FEAT-ORG-001 (linha 131), FEAT-ORG-006 (linhas 26 e 83), TASK-DOC-064 (linha 81), FEAT-USER-007 (linha 27), Especificação de UX/UI de Estrutura Organizacional (linha 652) e Discovery de busca global (hipótese H4): perfis da versão anterior da Matriz trocados pelas permissões, e o status "em revisão" corrigido;
- `apps/mobile/docs/api-contract.md` (linhas 251 a 258) e `apps/mobile/docs/product-status.md` (linha 60), que registram o escopo ignorado.

## Pendências que não bloqueiam o plano

- **UX/UI (resolvida):** o estado de erro da consulta do aviso de administrador único, em Vínculos, não tem frame (spec, Premissas). A Bee decidiu na [DEC-019](https://suricatotask.lovable.app/decisoes), em 2026-11-27, a resposta recomendada: o mesmo `InlineAlert` do aviso, no tom de erro, com o texto "Não foi possível verificar os administradores." e a ação "Tentar novamente", que repete só essa consulta.
- **Fora do escopo, com impacto:**
  - o detalhe do setor na propriedade tem o botão "Exportar dados do setor" (`app/properties/[id]/sectors/[sectorId]/index.jsx:211-214`), sem checagem de permissão. A exportação não existe pela decisão DOC-068, q15. Resolução recomendada: a SPEC-009 retira o botão;
  - a pendência de `listInvitations` sobre outros colaboradores no mesmo escopo verem os convites continua aberta (FEAT-USER-012).

## Acompanhamento de complexidade

Sem violações a justificar.
