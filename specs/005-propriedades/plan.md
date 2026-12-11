# Plano de implementação: Propriedades — detalhe, edição, inativação, CEP e situação

**Branch da spec**: `docs/SPEC-005-propriedades` | **Data**: 2026-12-02 | **Spec**: [spec.md](spec.md)

**Entrada**: especificação da funcionalidade em `specs/005-propriedades/spec.md`

**Observação**: este arquivo é do Tech Lead (ADR-039, item 4): as decisões técnicas da funcionalidade ficam aqui. Uma dúvida do dev durante a implementação indica que o plano precisa de ajuste.

## Resumo

A propriedade passa a ter só as situações Ativa e Inativa, e as gravadas como Em implantação viram Ativa (ADR-037). O endereço passa a ser preenchido pelo CEP com a consulta do próprio Serviço de Estrutura Organizacional (DOC-058 e ADR-027). O filtro de Região deixa de ter lista própria no aplicativo (DOC-060). O detalhe, a inativação e a edição recebem o que falta dos frames revisados.

A abordagem técnica (detalhada na [pesquisa](research.md)):

- no `org-api`, sai `implementation`, e as entradas deixam de aceitar `status`, recusado pelo `extra="forbid"` que os schemas já têm (D1); uma migração Alembic idempotente passa as propriedades a Ativa, com auditoria (D2);
- a região já está implementada no `org-api`: este PR só a registra no contrato, como a DOC-060, q4, decidiu (D3);
- `lookupPropertyAddressByPostalCode` entra no `org-api` no mesmo desenho da consulta de CNPJ, com um cliente do ViaCEP próprio (D4);
- no aplicativo, a mudança é sobre telas que já existem: situação (D5), troca da consulta de CEP (D6), endereço antigo pela regra de ida e volta (D7), filtro de Região pelo servidor (D8), bloqueio com usuários e convites separados e "Ver colaboradores" (D9), "Ver alterações" com valores (D10) e contato clicável (D11);
- ajuste de 2026-12-11 aos frames PROP 05.xx (Fase 9 do [tasks.md](tasks.md)): o cadastro ganha o indicador de etapas em barras e a etapa "Revisão" no lugar de "Foto" (FR-026), com o componente de interface `StepProgress` em `apps/mobile/src/components/ui/`; a edição ganha a barra de ações fixa (FR-027); "Ver alterações" vira tela (PROP 05.40, D10); e o Número passa a opcional, com o ajuste da ida e volta em D7.

Não há coluna nova, serviço novo nem dependência nova.

## Contexto técnico

**Linguagem e versão**: Python 3.12 (`org-api`); JavaScript no aplicativo React Native com Expo (`apps/mobile`).

**Dependências principais**: FastAPI, Pydantic v2, SQLAlchemy e Alembic, já usados no `org-api`; o cliente HTTP e o `circuit_breaker.py` que o `org-api` já usa na consulta de CNPJ; `sura_common.formats` (SPEC-021); Jest com `jest-expo` no aplicativo. Nenhuma dependência nova.

**Armazenamento**: PostgreSQL do `org-api` (ADR-001). Uma migração só de dados, sem mudança de estrutura ([modelo de dados](data-model.md)).

**Testes**: pytest em `tests/unit`, `tests/contract` e `tests/integration` do `org-api`, com dublê do transporte HTTP do ViaCEP; Jest no aplicativo, nos modos de mock e API.

**Plataforma alvo**: `org-api` em contêineres gerenciados (ADR-002); aplicativo Android e iOS.

**Partes afetadas**: `services/org-api`, `apps/mobile` e o [Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml).

**Metas de desempenho**: a consulta de CEP responde em até cerca de 4 s no pior caso (tempo limite de 2 s e 1 nova tentativa, ADR-027 e seção 5.4 do HLD geral) e nunca trava o formulário; com o circuito aberto, responde na hora com `ADDRESS_NOT_FOUND`. As demais operações não mudam de custo.

**Restrições**: a consulta de CEP é ajuda, e não validação (ADR-027): falha nunca bloqueia o cadastro nem a edição (SC-003). O `org-api` passa a precisar de saída para a internet em homologação e produção (ADR-027, TASK-INFRA-008). O log de falha do ViaCEP não leva o CEP. Sem ambiente publicado, a migração só alcança bancos locais (ADR-037).

**Escala e escopo**: dezenas de propriedades. 1 operação nova (`lookupPropertyAddressByPostalCode`), 3 alteradas no `org-api` (`createProperty`, `updateProperty` e `getPropertyFormOptions`), 1 migração de dados; no aplicativo, a lista, o cadastro, o detalhe, a inativação e a edição de propriedade, mais o parâmetro de rota da lista de usuários.

## Verificação da constituição

*BLOQUEIO: precisa passar antes da pesquisa da Fase 0. Confira de novo depois do desenho da Fase 1.*

| Princípio | Situação | Como é atendido |
| --- | --- | --- |
| I. Spec primeiro | Passa | `spec.md` esclarecido em 2026-11-27, sem `[NEEDS CLARIFICATION]`; spec, plano e contrato nesta branch, antes do código |
| II. Contrato primeiro e compatível | Passa | O contrato muda neste PR, antes do código (abaixo). A região registra valores que o `org-api` já aceita e devolve, e `regions` é acréscimo. A retirada de `implementation` e de `status` já está no contrato, com o ADR-037 (mão única já decidida). Sem aplicativo publicado nas lojas. `camelCase`, `/api/v1` e respostas de autorização sem mudança (ADR-010, ADR-012 e ADR-019) |
| III. Serviços donos dos próprios dados | Passa | A migração mexe só no banco do `org-api`. A consulta de CEP fica no `org-api`, sem chamar o `users-api` (DOC-058, q2). O cliente do ViaCEP não vai para o `sura-common` (D4) |
| IV. Segurança, autorização e LGPD | Passa | A consulta de CEP exige autenticação e `structures.properties.create` ou `.update` (ADR-027 e Matriz de permissões). Só o CEP vai ao ViaCEP, e o log não o leva. Sem mudança de permissão, token ou escopo: o escopo de leitura do detalhe é o da SPEC-020 |
| V. Auditoria, histórico e observabilidade | Passa, com dependência | A migração grava um evento de auditoria por propriedade (ADR-008; D2). A edição continua auditada. O histórico funcional (ADR-029) é da SPEC-012 (D13). Logs JSON com correlação, como hoje |
| VI. Testes em camadas | Passa | Unitários (região, regras, serviço de CEP), contrato (operações alteradas e a nova), integração (migração no PostgreSQL), Jest no aplicativo com as tabelas de [contracts/regras-do-aplicativo.md](contracts/regras-do-aplicativo.md); verificação manual dos estados visuais no [guia de validação](quickstart.md) |
| VII. Telas e estados | Passa, com pedidos à UX/UI | Frames e estados na spec (PROP 05.01 a 05.53 e PROP 13.01 a 13.05 e 13.15 a 13.17). As divergências entre frame e regra estão em "Pendências"; vale a regra |
| VIII. Clientes sem regra de negócio | Passa | O aplicativo não deriva a região nem decide a situação; a separação do endereço é só apresentação, e o servidor guarda o texto que recebe (DOC-058) |
| IX. Simplicidade | Passa | Sem serviço, tabela, coluna ou dependência nova. O resto da TASK-ORG-065, que é reorganização, fica fora (D12) |

**Depois do desenho da Fase 1**: a verificação continua igual. O desenho não acrescentou nada além do que está acima.

## Contratos e decisões do acervo

- **Contrato** (alterado neste PR): [Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml):
  - schema novo `PropertyRegion` (`north`, `northeast`, `center_west`, `southeast` e `south`), usado em `Property.region` e no parâmetro `region` de `listProperties` (DOC-060, q1 a q3 e q7);
  - `getPropertyFormOptions` ganha `regions`, obrigatório, com as cinco regiões na ordem do filtro (DOC-060, q4 a q6);
  - sai a pendência do vocabulário de `region`, e o controle do documento cita a SPEC-005.
- **`x-sura-status` ao fim da implementação**, nesta branch: `lookupPropertyAddressByPostalCode` passa a `IMPLEMENTADO`; `createProperty`, `updateProperty` e `getPropertyFormOptions` passam a `IMPLEMENTADO`, se nenhuma outra spec tiver deixado ajuste aprovado neles até lá (veja "Conflitos"); `inactivateProperty` continua `AJUSTE_APROVADO` até a SPEC-010, e `getProperty`, até a SPEC-012.
- **ADRs vigentes seguidos**: ADR-001, ADR-008, ADR-010, ADR-011, ADR-012, ADR-017, ADR-019, ADR-021, ADR-027, ADR-029 e ADR-037. Não há decisão de mão única nova: a única deste trabalho, a retirada de `implementation`, já tem o ADR-037.
- **Decisões do Suricato citadas**: DOC-058 (endereço e CEP), DOC-059 e DEC-013 (situação), DOC-060 (região), DOC-064 ("Ver alterações"), DOC-066 (bloqueios da inativação).

### Conflitos com decisões e PRs abertos (AGENTS.md, "Como agir", item 5)

1. **DOC-066, respostas c2 e c6, contra o contrato de `inactivateProperty`.** Na aba Decisões, c2 e c6 (Eduardo Kipper, 2026-11-06) dizem que o 409 traz só `linkedUsersCount` e que o bloqueio mostra só os colaboradores, com os convites na confirmação. O contrato, na `dev`, registra decisões posteriores: o 409 traz `details.effects.pendingInvitationsCount` (Guilherme Fischer, 2026-11-07, aprovado por Eduardo Kipper em 2026-11-09), e o bloqueio mostra os usuários e, separados, os convites. A spec (história 3, cenário 5, e SC-004) segue o contrato. **Resolução recomendada**: manter o contrato e a spec e atualizar c2 e c6 na DOC-066 para apontar para eles. Até a resposta, este plano segue o contrato.
2. **SPEC-012 (PR #193) e "Ver alterações".** A clarificação da SPEC-012 de 2026-12-02 acrescenta quem alterou e quando, pela última alteração gravada na propriedade; a clarificação da SPEC-005 de 2026-11-27 diz que "a mesma resposta vale para a SPEC-012". As duas são compatíveis: esta spec entrega a comparação dos campos (D10), e a SPEC-012 acrescenta quem e quando por cima. **Resolução recomendada**: a SPEC-012 cita o FR-021 desta spec para a comparação, e a frase da clarificação desta spec fica como registro da sessão.
3. **SPEC-013 (PR #150), vários responsáveis.** Muda `managerId` em `PropertyInput` e `PropertyUpdateInput` e a seção Contato da edição. Sem conflito de regra; **resolução recomendada**: o segundo PR a receber merge resolve o conflito de texto no contrato e no formulário, e o `x-sura-status` final de `createProperty` e `updateProperty` considera os dois. A previsão é esta spec receber merge antes, e a SPEC-013 trazer os vários responsáveis por cima dela, inclusive na Revisão do cadastro (PROP 05.52).
4. **SPEC-010 (PR #189), bloqueios da inativação.** Entrega no `org-api` o `details.effects.pendingInvitationsCount`, que o cenário 5 da história 3 mostra. Sem conflito: é dependência (abaixo).

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/005-propriedades/
├── spec.md
├── plan.md                         # Este arquivo
├── research.md                     # Fase 0: decisões técnicas D1 a D13
├── data-model.md                   # Fase 1: o que muda na propriedade, na consulta de CEP e no formulário
├── quickstart.md                   # Fase 1: guia de validação
├── contracts/
│   └── regras-do-aplicativo.md     # Fase 1: endereço, "Ver alterações" e bloqueio, com casos de teste
├── checklists/
│   └── requirements.md
└── tasks.md                        # Fase 2 (/speckit-tasks)
```

### Código-fonte (raiz do repositório)

```text
services/org-api/
├── alembic/versions/
│   └── 20261202_org052a_property_status_active_only.py    # novo: migração de dados (D2)
├── src/org_api/
│   ├── domain/
│   │   ├── property.py                     # PropertyStatus sem IMPLEMENTATION (D1)
│   │   ├── property_form_options.py        # sem statuses (D1)
│   │   └── address.py                      # novo: resultado da consulta de CEP (D4)
│   ├── application/
│   │   ├── property_service.py             # cadastro sempre active; sai _ensure_status_change_allowed (D1)
│   │   ├── address_lookup_service.py       # novo (D4)
│   │   ├── errors.py                       # AddressNotFoundError
│   │   └── ports/address_lookup.py         # novo (D4)
│   ├── infrastructure/clients/
│   │   └── viacep_address_provider.py      # novo, adaptado do users-api (D4)
│   ├── api/
│   │   ├── routes/properties.py            # GET /properties/address-lookup antes de /{id} (D4)
│   │   ├── schemas/property.py             # status fora de PropertyInput e PropertyUpdateInput (D1)
│   │   ├── property_form_presenters.py     # sem statuses
│   │   ├── errors.py                       # ADDRESS_NOT_FOUND (404)
│   │   └── dependencies.py                 # monta o provedor do ViaCEP
│   └── settings.py                         # configuração do ViaCEP (D4)
└── tests/
    ├── unit/                               # serviço de CEP, situação, região
    ├── contract/                           # createProperty, updateProperty, getPropertyFormOptions, lookupPropertyAddressByPostalCode
    └── integration/                        # migração no PostgreSQL

apps/mobile/src/
├── services/
│   ├── properties/
│   │   ├── property-status.js              # sem IMPLEMENTATION (D5)
│   │   ├── properties-service.js           # lookupPropertyAddress (D6)
│   │   ├── properties-service.api.js       # GET /properties/address-lookup (D6)
│   │   └── properties-service.mock.js      # sem status; regions; consulta de CEP (D5, D6 e D8)
│   └── mocks/fixtures/properties-fixtures.js   # implementation → active; midwest → center_west
├── features/properties/
│   ├── property-form-model.js              # sem opções de situação; separação por ida e volta (D5 e D7)
│   ├── use-property-address-lookup.js      # consulta pelo properties-service (D6)
│   ├── property-list-filters.js            # Região pelas opções do servidor (D8)
│   ├── property-presentation.js            # bloqueio separado; comparação com valores (D9 e D10)
│   ├── property-dialogs.js                 # "Ver colaboradores"; escolhas de "Ver alterações" (D9 e D10)
│   └── components/
│       ├── PropertyDataStep/               # situação só para leitura ou "entra como Ativa" (D5)
│       ├── PropertyAddressStep/            # referência do endereço atual (D7)
│       ├── PropertyDetails/                # telefone e e-mail clicáveis (D11)
│       └── PropertyList/                   # estados do campo Região (D8)
├── app/properties/
│   ├── new.jsx                             # sem statuses (D5)
│   ├── index.jsx                           # opções de Região (D8)
│   └── [id]/
│       ├── index.jsx                       # bloqueio e "Ver colaboradores" (D9)
│       └── edit.jsx                        # addressLine lido; três versões no 412 (D7 e D10)
└── app/users/index.jsx                     # parâmetro de rota propertyId (D9)
```

**Decisão de estrutura**: nenhum diretório novo. No `org-api`, a consulta de CEP repete as camadas da consulta de CNPJ (porta, serviço, cliente e rota); no aplicativo, as mudanças ficam nos módulos de propriedade que já existem, mais o parâmetro de rota da lista de usuários.

## Ordem de entrega

Tudo nesta branch e neste PR (ADR-039, item 3):

1. Spec, plano e contrato (este commit).
2. `org-api`: situação e migração (D1 e D2), depois a consulta de CEP (D4), cada um com seus testes. Os dois podem ser feitos em paralelo.
3. Aplicativo: situação e mocks (D5), consulta de CEP e endereço (D6 e D7), região (D8), inativação (D9), edição em conflito (D10) e detalhe (D11). O aplicativo pode começar junto com o backend, sobre os mocks (ADR-021).
4. `x-sura-status` do contrato e verificação manual do [guia de validação](quickstart.md), com o resultado na descrição do PR.

O `org-api` deixa de aceitar `status` antes de o aplicativo parar de enviá-lo. Isso não afeta ninguém, porque não há aplicativo publicado nem ambiente fora do local, mas, no ambiente local, os dois entram no mesmo PR.

## Dependências

- **SPEC-010 (PR #189)**: o `org-api` só devolve `details.effects.pendingInvitationsCount` depois dela. Até lá, no modo API, o bloqueio mostra só os usuários (D9); no modo de mock, mostra os dois. O cenário 5 da história 3 é verificado por completo no modo API depois do merge da SPEC-010.
- **SPEC-012 (PR #193)**: grava o histórico funcional da propriedade. O FR-023 e o cenário 3 da história 4 ("a alteração fica registrada no histórico") dependem dela (D13).
- **UX/UI**: os frames e textos em "Pendências" não bloqueiam a implementação, mas o PR só passa a pronto para revisão com eles definidos ou com o texto provisório aceito pela UX/UI.

## Pendências que não bloqueiam o plano

- **UX/UI**: os frames PROP 05.xx resolveram os frames e textos que faltavam (endereço, referência, filtro de Região e "Ver alterações"). Ficam duas divergências entre frame e regra, em que o aplicativo segue a regra: (1) o PROP 05.11 mostra "Informe o número." e os PROP 05.05 e 05.30 marcam "Opcional" só no Complemento, mas o FR-011 e o `RN-ORG-198` deixam Número e Bairro opcionais, e o aplicativo marca os três como "Opcional"; (2) o valor vazio em "Ver alterações" continua "(vazio)", que os frames não desenham. Os vários "Responsáveis" da Revisão (PROP 05.52) não são divergência: entram com a SPEC-013 (conflito 3 acima), e até lá o aplicativo mostra o responsável único. Peça à UX/UI que ajuste os frames 05.05, 05.11 e 05.30 ao FR-011.
- **Fora da entrega**: o "Rascunho salvo" dos frames do cadastro (TASK-ORG-064) e o nome sugerido pelo CNPJ do PROP 05.02 (TASK-DOC-061).
- **Acervo**: o rótulo "Ver vínculos" da seção 5.5 da Especificação de UX/UI de Estrutura Organizacional está desatualizado; o certo é "Ver colaboradores" (DOC-066, a13). A correção é da UX/UI.
- **Fora do escopo, com impacto**: o catálogo de códigos do ADR-019 não tem `ADDRESS_NOT_FOUND` (nem em Usuários, onde já existe) nem `COMPANY_NOT_FOUND`, e o contrato registra isso como pendência em `lookupPropertyAddressByPostalCode`. Recomendação: uma tarefa técnica de documentação que complete o catálogo dos dois módulos.
- **Fora do escopo, com impacto**: o que resta da TASK-ORG-065 (`toQueryString` duplicado em `files-service.api.js` e tipo de setor fixo em `sector-list-filters.js`) vira uma tarefa técnica própria (D12).

## Acompanhamento de complexidade

Sem violações a justificar.
