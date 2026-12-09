# Plano de implementação: Responsáveis de propriedade e de setor

**Branch da spec**: `docs/SPEC-013-responsaveis-de-propriedade-e-setor` | **Data**: 2026-11-27 | **Spec**: [spec.md](spec.md)

**Entrada**: especificação da funcionalidade em `specs/013-responsaveis-de-propriedade-e-setor/spec.md`

**Observação**: este arquivo é do Tech Lead (ADR-039, item 4): as decisões técnicas da funcionalidade ficam aqui. Uma dúvida do dev durante a implementação indica que o plano precisa de ajuste.

## Resumo

Hoje uma propriedade tem um único responsável. Com esta spec, ela passa a ter de 1 a 5 responsáveis, com um principal, no cadastro, na edição, na reativação, no detalhe e na lista. Além disso, a transferência e a inativação de usuário passam a tratar as responsabilidades pela propriedade: a responsabilidade pela origem acompanha quem é transferido, quem é o único responsável não sai sem substituto, e o principal que sai deixa um sucessor escolhido no mesmo fluxo.

A abordagem técnica está detalhada na [pesquisa](research.md):

- **Contrato:** a leitura ganha `managers` e mantém `managerId` e `managerName` como espelho do principal, marcados como obsoletos. Na escrita, `managers` substitui `managerId` (D1).
- **Dados:** uma tabela nova `property_managers` no `org-api`, com a migração do `manager_id` atual como principal e a retirada da coluna (D2). Decisão de mão única, registrada no ADR-040.
- **Validação:** a ordem das recusas de 400 é a mesma no cadastro, na edição e na reativação, e só os responsáveis novos são conferidos no Serviço de Usuários (D3).
- **Transferência e inativação:** o `org-api` ganha duas operações internas, uma para calcular e outra para aplicar o efeito, esta idempotente pela chave da operação. O `users-api` calcula antes de gravar e aplica antes do commit (D5 e D6).
- **Novo principal:** é escolhido em `primaryManagers`, com a permissão da própria operação (D7). Sem a escolha, a resposta é o 409 `USER_IS_PRIMARY_PROPERTY_MANAGER`, com os responsáveis que ficam (D6).
- **Gestor derivado:** o `users-api` passa a ler o principal de `managers` (D4).
- **Aplicativo:** o formulário, o detalhe, a lista e a reativação passam a usar a lista, e a inativação e a transferência passam a tratar os 409 novos e o aviso de limite.
- **Revisão com os frames PROP 13.01 a PROP 13.30 (2026-12-09):**
  - cada responsável e cada candidato vêm com o cargo e a propriedade do vínculo oficial, em campos opcionais (D10);
  - o 409 do último responsável traz o nome da propriedade (D11);
  - a escolha do novo principal aparece depois do primeiro envio, a partir do 409 (D12).

## Contexto técnico

**Linguagem e versão**: Python 3.12 (`org-api` e `users-api`); JavaScript no aplicativo React Native com Expo (`apps/mobile`).

**Dependências principais**: FastAPI, Pydantic v2, SQLAlchemy e Alembic, já usados nos serviços; Jest com `jest-expo` no aplicativo. Nenhuma dependência nova.

**Armazenamento**: PostgreSQL do `org-api` (ADR-001), com as tabelas novas `property_managers` e `property_manager_changes` e a retirada de `properties.manager_id` ([modelo de dados](data-model.md)). O `users-api` não muda de esquema.

**Testes**: pytest em `tests/unit`, `tests/contract` e `tests/integration` dos dois serviços; Jest no aplicativo. Os casos estão em [contracts/casos-de-teste-dos-responsaveis.md](contracts/casos-de-teste-dos-responsaveis.md).

**Plataforma alvo**: serviços em contêineres gerenciados (ADR-002); aplicativo Android e iOS, ainda não publicado nas lojas.

**Partes afetadas**: `services/org-api`, `services/users-api` e `apps/mobile`, além dos contratos de Estrutura Organizacional e de Usuários e do ADR-040, novo.

**Metas de desempenho**:
- leitura de propriedade e lista: uma chamada a `lookupUsersByIds` por requisição, como hoje, dividida em lotes de 100 identificadores;
- transferência e inativação: no máximo duas chamadas internas a mais (`check` e `apply`). A transferência na mesma propriedade não chama `apply`;
- edição sem troca de responsáveis: nenhuma chamada ao Serviço de Usuários;
- cargo e propriedade dos responsáveis e dos candidatos: nenhuma chamada a mais, porque os nomes vêm do banco do `org-api` (D10);
- 409 `USER_IS_PRIMARY_PROPERTY_MANAGER`: no máximo duas leituras a mais do `users-api` ao `org-api` (`lookupPropertiesByIds` e `lookupJobTitlesByIds`), só nesse caminho (D10).

**Restrições**:
- LGPD e segurança (constituição, IV): as rotas internas aceitam só o token de serviço do Serviço de Usuários (ADR-031), e as respostas não trazem telefone, e-mail nem CPF dos responsáveis;
- operação 24 horas: falha em qualquer serviço devolve 503 sem gravação parcial no `users-api`. O único risco residual é o do D5, aceito no ADR-040.

**Escala e escopo**:
- até 5 responsáveis por propriedade;
- operações alteradas: 6 do `org-api` (`createProperty`, `updateProperty`, `activateProperty`, `inactivateProperty`, `getProperty` e `listProperties`), 2 internas novas do `org-api` e 2 do `users-api` (`transferUser` e `inactivateUser`). A revisão de 2026-12-09 acrescentou campos opcionais a mais 3 do `org-api` (`listPropertyManagers`, `lookupPropertiesByIds` e `lookupJobTitlesByIds`, estas duas só no consumidor) e a 2 do `users-api` (`lookupUsersByIds` e `listPropertyManagerCandidates`) (D10 e D11);
- telas: 5 de Estrutura Organizacional, mais o tratamento dos 409 na inativação e na transferência de usuário.

## Verificação da constituição

*BLOQUEIO: precisa passar antes da pesquisa da Fase 0. Confira de novo depois do desenho da Fase 1.*

| Princípio | Situação | Como é atendido |
| --- | --- | --- |
| I. Spec primeiro | Passa | `spec.md` esclarecido em 2026-11-25, sem `[NEEDS CLARIFICATION]`. O ajuste do planejamento (código 409 próprio para o principal sem substituto, FR-013 e cenários 5.6 e 5.8) foi levado ao `spec.md`. Na análise de 2026-11-27, a história 4 foi dividida em leitura (US4) e transferência e inativação (US5). Spec, plano e contratos estão na branch da spec, antes do código |
| II. Contrato primeiro e compatível | Passa | Os dois contratos são alterados neste PR. A leitura só ganha campos (`managers`, `warnings`), e `managerId` e `managerName` continuam. A escrita troca `managerId` por `managers`: o único cliente é o aplicativo, que não está publicado e muda no mesmo PR (D1). O próximo passo, a retirada da leitura, fica para um ADR futuro. A revisão com os frames, em 2026-12-09, só acrescenta campos opcionais (D10 e D11) `camelCase`, `/api/v1`, validação e respostas de autorização seguem o ADR-010, o ADR-011, o ADR-012 e o ADR-019 |
| III. Serviços donos dos próprios dados | Passa | Os responsáveis ficam no banco do `org-api`, só com o identificador do usuário. Os nomes vêm de `lookupUsersByIds`. O `users-api` só muda as responsabilidades pelas operações internas (D5). Cargo e propriedade: cada serviço resolve o nome do que é dono, e nada é replicado (D10) |
| IV. Segurança, autorização e LGPD | Passa, com exceção registrada | As decisões de mão única estão no ADR-040: migração, efeito da transferência sobre o acesso a Arquivos e permissão da escolha do principal. A escolha do novo principal fica limitada a quem já é responsável (D7). As rotas internas novas verificam o token de serviço do ADR-031, mas o `users-api` ainda não consegue obtê-lo: a exceção está no "Acompanhamento de complexidade" |
| V. Auditoria e observabilidade | Passa | Evento `PROPERTY_MANAGERS_CHANGED` com origem e chave da operação. Histórico `managersChanged` separado da auditoria (ADR-029). As chamadas internas propagam o identificador de correlação, e o risco residual fica em log com a chave (D5 e D8) |
| VI. Testes em camadas | Passa | Cada cenário de aceite tem caso na tabela de casos de teste: unitários do domínio da lista e do efeito, contrato das operações alteradas e novas, e integração da migração, da idempotência e das consultas |
| VII. Telas e estados | Passa, com pedido à UX/UI | Estados e frames estão na spec: página SPEC 013 do Figma, PROP 13.01 a PROP 13.30, entregue em 2026-12-09. O aplicativo, feito no modelo provisório de PROP 05.1, é ajustado aos frames em T072 a T079 e T085, com o backend de T082 a T084. A ordem da escolha do novo principal difere do frame e vale a D12, conforme a spec (Clarifications, sessão 2026-12-09). O que os frames ainda não desenham está no aviso "Telas a desenhar" da spec (veja Pendências) |
| VIII. Clientes sem regra de negócio | Passa | O aplicativo só desativa "Adicionar responsável" com 5 itens e mostra o 409; o servidor valida tudo |
| IX. Simplicidade | Passa | Sem serviço, fila, processo de reenvio nem dependência nova. A tabela de idempotência é o mínimo para a repetição segura da inativação, que já é retomável |

**Depois do desenho da Fase 1**: a verificação continua igual. O desenho acrescentou as duas operações internas e o campo opcional `warnings`, já cobertos nos princípios II, III e IV.

## Contratos e decisões do acervo

- **Contratos** (alterados neste PR):
  - [Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml):
    - `Property.managers` (`PropertyManager`), e `managerId` e `managerName` marcados `deprecated`;
    - `managers` (`PropertyManagerInput`) no lugar de `managerId` em `PropertyInput`, `PropertyUpdateInput` e `PropertyActivateInput`;
    - tabela de recusas em `createProperty`, que `updateProperty` e `activateProperty` reaproveitam;
    - `inactivateProperty` encerra todos os responsáveis;
    - operações internas novas `checkUserPropertyManagerChange` e `applyUserPropertyManagerChange`, com os schemas `UserPropertyManagerChangeInput`, `PrimaryManagerReplacement`, `UserPropertyManagerChangeResult` e `UserPropertyManagerChangeEnvelope`;
    - `getPropertySector`: sai a pendência de desenho provisório, e a referência passa a dizer "o principal da propriedade";
    - `activateProperty` passa de `IMPLEMENTADO` a `AJUSTE_APROVADO`;
    - revisão de 2026-12-09: `jobTitleName` e `linkPropertyName` opcionais em `PropertyManager` e `Manager`, com `listPropertyManagers` em `AJUSTE_APROVADO` (D10); `details.properties` no 409 `USER_IS_LAST_PROPERTY_MANAGER` de `checkUserPropertyManagerChange` (D11); o Serviço de Usuários como consumidor de `lookupPropertiesByIds` e `lookupJobTitlesByIds` (D10).
  - [Contrato OpenAPI de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml):
    - `transferUser` e `inactivateUser` passam a `AJUSTE_APROVADO`, com a seção "Responsáveis da propriedade";
    - `primaryManagers` opcional em `TransferInput` e `InactivationInput` (`PrimaryManagerReplacements`);
    - 409 `USER_IS_PRIMARY_PROPERTY_MANAGER` nas duas operações e `USER_IS_LAST_PROPERTY_MANAGER` também na transferência;
    - `TransferEnvelope`, com `warnings` opcional;
    - revisão de 2026-12-09: `propertyId` e `jobTitleId` opcionais em `UserLookupItem` e `PropertyManagerCandidate` (D10); `jobTitleName` e `linkPropertyName` opcionais em cada item de `remainingManagers` (D10); `details.properties` no 409 `USER_IS_LAST_PROPERTY_MANAGER` (D11). `lookupUsersByIds`, `listPropertyManagerCandidates`, `transferUser` e `inactivateUser` voltam a `AJUSTE_APROVADO`.
  - A pasta `contracts/` desta spec só tem a [tabela de casos de teste](contracts/casos-de-teste-dos-responsaveis.md), que não substitui os contratos oficiais.
- **ADRs**:
  - **Novo neste PR:** [ADR-040 — Responsáveis da propriedade: lista, migração e efeitos da transferência](../../docs/02-arquitetura/adrs/ADR-040-responsaveis-da-propriedade-lista-e-transferencia.md).
  - **Seguidos:** ADR-001, ADR-008, ADR-010, ADR-011, ADR-012, ADR-016, ADR-017, ADR-019, ADR-021, ADR-025, ADR-029, ADR-030, ADR-031 e ADR-036.
- **Conflitos com PRs abertos** (AGENTS.md, "Como agir", item 5):
  - **#157, SPEC-020 (Escopo das permissões):** altera os mesmos dois contratos e a conferência do responsável (`propertyId` em `lookupUsersByIds`). Resolução recomendada: a conferência por candidato com escopo vale para cada item de `managers`. O segundo PR a receber merge ajusta o texto de `createProperty`, `updateProperty` e `activateProperty`.
  - **#152, SPEC-015 (Usuários: lista, convite, detalhe e inativação):** o FR-020 dela bloqueia a inativação do último responsável e mostra USR 06.3. Resolução recomendada: o bloqueio no servidor é desta spec, pelo `checkUserPropertyManagerChange`; a SPEC-015 fica com a tela e cita esta spec, e acrescenta o estado do 409 `USER_IS_PRIMARY_PROPERTY_MANAGER` à inativação. Por decisão do Tech Lead (T4 do mapa de contrato do G2; revisão de 2026-12-09 no #150), a parte da inativação da T078 e da T079 (PROP 13.24 a PROP 13.26) também foi para a SPEC-015, que reescreve `app/users/[id]/inactivate.jsx` (USR 15.44 a USR 15.55). Esta spec entrega o código-base, já feito nesta branch: `NewPrimaryManagersField`, `new-primary-managers.js`, `property-manager-blocks.js` e os testes de `user-inactivation.test.js`; o componente e os módulos são compartilhados com a transferência e ficam aqui. A SPEC-015 herda o bloco só depois do primeiro envio, a partir do 409, sem ninguém escolhido e com a mensagem do PROP 13.25, mantendo o preenchido (research D12); um bloco por propriedade de `details.properties`; "cargo · propriedade" (research D10); o nome da propriedade no bloqueio do PROP 13.26 (research D11); e o reenvio com `primaryManagers`.
  - **#154, SPEC-018 (Transferência de colaboradores):** usa `transferUser`. Resolução recomendada: ela trata os dois 409 novos e o `warnings` desta spec na tela de transferência.
  - **#145, SPEC-009 (Setor dentro da propriedade):** implementa o responsável do setor (ADR-036), cuja saída pela transferência ou pela inativação usa as mesmas operações internas. Resolução recomendada: a SPEC-009 acrescenta os efeitos do setor a `checkUserPropertyManagerChange` e `applyUserPropertyManagerChange`, sem mudar a entrada (D6).
  - **#148, SPEC-012 (Histórico da estrutura):** cria o histórico da propriedade. Resolução recomendada: `managersChanged` usa o mecanismo dela. Se esta spec chegar antes à implementação, a gravação do histórico espera o merge da SPEC-012, e a auditoria segue sem esperar (D8). Pela decisão do Tech Lead de 2026-12-06, a gravação do histórico passou para a SPEC-012 (T033; veja "Ordem de entrega", item 5).
  - **#144, SPEC-005 (Propriedades: detalhe, edição, inativação, CEP e situação):** altera as mesmas telas e o mesmo contrato. Resolução recomendada: o segundo PR a receber merge resolve o conflito de texto e mantém a lista de responsáveis desta spec.

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/013-responsaveis-de-propriedade-e-setor/
├── spec.md
├── plan.md                                   # Este arquivo
├── research.md                               # Fase 0: decisões técnicas D1 a D9
├── data-model.md                             # Fase 1: tabelas, migração e transições
├── quickstart.md                             # Fase 1: guia de validação
├── contracts/
│   └── casos-de-teste-dos-responsaveis.md    # Fase 1: casos por cenário e camada
├── checklists/
│   └── requirements.md
└── tasks.md                                  # Fase 2 (/speckit-tasks)
```

### Código-fonte (raiz do repositório)

```text
services/org-api/
├── alembic/versions/                              # nova: property_managers, property_manager_changes, migração de manager_id
├── src/org_api/
│   ├── domain/property.py                         # PropertyData com a lista de responsáveis; sai manager_id
│   ├── domain/property_managers.py                # novo: regras da lista (1 a 5, um principal, sem repetição)
│   ├── domain/user_manager_change.py              # novo: efeito da transferência e da inativação, bloqueios e aviso
│   ├── application/property_service.py            # cadastro, edição, reativação e inativação com a lista
│   ├── application/user_manager_change_service.py # novo: check e apply, idempotência pela chave
│   ├── application/ports/                         # repositório dos responsáveis e das operações aplicadas
│   ├── infrastructure/database/models/            # property_managers e property_manager_changes
│   ├── infrastructure/repositories/               # leitura em lote por propriedade e por usuário
│   ├── api/schemas/property.py                    # managers na entrada e na saída; managerId deprecated
│   ├── api/routes/properties.py e presenters.py   # managers e nomes em lote
│   ├── api/internal_auth.py                       # novo: token de serviço (ADR-031), no padrão do users-api
│   ├── infrastructure/clients/users_api_user_lookup.py   # novo: lookupUsersByIds, em lotes de 100
│   └── api/routes/property_manager_changes.py     # novo: rotas internas com o token de serviço
└── tests/unit, tests/contract e tests/integration

services/users-api/
├── src/users_api/
│   ├── application/user_lookup_queries.py         # novo: lookupUsersByIds, que estava no contrato sem implementação
│   ├── application/user_transfer_service.py       # check depois das travas; apply entre a Auth API e o commit
│   ├── application/user_inactivation_service.py   # check antes de iniciar; apply antes da revogação
│   ├── application/ports/                         # porta dos responsáveis de propriedade
│   ├── infrastructure/clients/org_api_property_managers.py   # novo: check e apply
│   ├── infrastructure/clients/org_api_structure_directory.py # gestor derivado pelo principal de managers
│   └── api/schemas.py e errors.py                 # primaryManagers, os 409 e warnings
└── tests/unit, tests/contract e tests/integration

apps/mobile/src/
├── features/properties/property-form-model.js            # lista de responsáveis com principal
├── features/properties/components/PropertyContactStep/   # adicionar, remover e marcar principal
├── features/properties/components/PropertyDetails/       # todos os responsáveis, principal em destaque
├── features/properties/property-presentation.js          # principal no card
├── features/properties/property-dialogs.js               # reativação com um ou mais responsáveis
├── services/properties/                                  # managers na API e no mock
├── services/users/                                       # primaryManagers, os 409 e warnings
├── app/users/**                                          # mensagem dos 409 na inativação e na transferência
└── services/mocks/fixtures/                              # propriedades com vários responsáveis
```

**Decisão de estrutura**: as regras da lista e do efeito ficam no domínio do `org-api`, que é dono do dado. O `users-api` só orquestra: chama, repassa os bloqueios e respeita a ordem da gravação. No aplicativo, a lista vive no modelo do formulário, e as telas só a mostram.

## Ordem de entrega

Tudo na branch `docs/SPEC-013-responsaveis-de-propriedade-e-setor`, no PR #150, conforme o item 3 do ADR-039:

1. Neste commit: spec ajustada, plano, contratos e o ADR-040.
2. O Tech Lead gera o `tasks.md`, roda o `/speckit-analyze` e resolve as brechas no `plan.md`, no `spec.md` ou no `tasks.md` (ADR-039, item 3). Feito em 2026-11-27.
3. Implementação, nesta ordem (detalhada no [tasks.md](tasks.md)):
   1. `users-api`: `lookupUsersByIds`, que está no contrato mas não no código (research, situação encontrada), em paralelo com o item seguinte;
   2. `org-api`: domínio da lista, migração, cadastro, edição, reativação, inativação e leitura com `managers`;
   3. `org-api`: autenticação do serviço chamador e operações internas `check` e `apply`, com a idempotência;
   4. `users-api`: cliente das operações internas, inativação, transferência e gestor derivado;
   5. aplicativo: telas de propriedade e tratamento dos 409 e do aviso.
4. A migração e a leitura nova do `users-api` saem no mesmo deploy, porque o `users-api` passa a ler `managers` (D4). A ordem dentro do deploy é: `org-api` primeiro e `users-api` depois. Como `managerId` continua na leitura, a ordem inversa também funciona.
5. A gravação da troca de responsáveis no histórico da propriedade (T033, parte do FR-009) foi transferida para a SPEC-012 (#148), que cria esse histórico, por decisão do Tech Lead de 2026-12-06 no [#150](https://github.com/SURA-Team/SURA/pull/150#issuecomment-7463237699): ela não bloqueia a entrega. O PR da SPEC-013 não espera o merge da SPEC-012. Até lá, a troca fica registrada na auditoria (D8).

Documentos a atualizar na implementação, porque citam o responsável único:

- [FEAT-ORG-001 — Cadastro e manutenção de propriedades](../../docs/03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md): a spec passa a ser a referência dos responsáveis;
- [Especificação de UX/UI de Estrutura Organizacional](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), seções 5.2, 5.3, 5.4 e 5.8, com os frames PROP 13.01 a PROP 13.30 da página SPEC 013 do Figma (T080);
- [Regras de negócio de Estrutura Organizacional](../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md): uma nota na `RN-ORG-51` sobre a transferência do responsável da propriedade (ADR-040, decisão 3);
- `apps/mobile/docs/api-contract.md`, onde descreve `managerId`.

## Pendências que não bloqueiam o plano

- **UX/UI:** os frames da lista de responsáveis no cadastro, na edição e no detalhe, do pop-up de reativação e da escolha do novo principal na inativação e na transferência foram entregues em 2026-12-09, na página SPEC 013 do Figma (PROP 13.01 a PROP 13.30; spec, Telas e frames do Figma). O aplicativo, feito antes no modelo provisório de PROP 05.1, é ajustado a eles em T072 a T079 e T085. As mudanças de backend e de contrato que a revisão trouxe estão no item seguinte. A nota da página desatualizada, a confirmação da troca do principal diante do SC-004, as várias propriedades afetadas e a ordem da escolha do novo principal foram resolvidas na spec em 2026-12-09 (Clarifications). Os estados de erro e de limite que os frames ainda não desenham estão no aviso "Telas a desenhar" da spec e seguem como pedido à UX/UI.
- **Revisão do plano com os frames, decisões do Tech Lead de 2026-12-09** (tarefa do Suricato "SPEC-013 — Revisar o plan.md com os frames PROP 13.01 a 13.30 e decidir a proposta de ajuste"):
  - **De onde vêm os responsáveis que ficam (PROP 13.24 e 13.27):** a proposta de ajuste foi aceita. O bloco "Novo principal" aparece depois do primeiro envio, com o que o 409 `USER_IS_PRIMARY_PROPERTY_MANAGER` devolve, e o reenvio leva `primaryManagers` (research D12; T078).
  - **Cargo e propriedade abaixo do nome:** entram agora, em campos opcionais nos dois contratos (research D10; T082 a T086).
  - **Nome da propriedade no bloqueio pelo último responsável (PROP 13.26 e 13.28):** o 409 `USER_IS_LAST_PROPERTY_MANAGER` ganha `details.properties` (research D11; T083, T084 e T078).
- **Divergências encontradas na implementação, com dono:**
  - **Aviso de PROP 13.16 ("…foi registrada no histórico").** O histórico da propriedade é da SPEC-012 (T033; "Ordem de entrega", item 5). O aplicativo já mostra "O histórico da propriedade foi atualizado." em toda a edição de propriedade, desde antes desta spec. **Dono:** SPEC-012, cujo merge torna o texto verdadeiro. Não bloqueia: hoje não há deploy fora do ambiente local (ADR-044). Se esta spec chegar a um ambiente com usuários antes da SPEC-012, vira pedido à UX/UI por um texto sem a menção ao histórico.
  - **Mudanças que alcançam toda a edição de propriedade:** barra de ações fixa, "Salvando…", rodapé e o conflito de PROP 13.17, diferente do PROP 04.6 em uso. Ficam fora desta spec (princípio IX: não misturar reorganização com a regra funcional), e o aplicativo segue a edição já entregue. **Dono:** UX/UI e PO, que decidem se vira spec própria (spec, Telas e frames do Figma, aviso "Frame sem requisito"). Decidido na [DEC-077](https://suricatotask.lovable.app/decisoes): ficam fora desta spec e viram spec própria quando a PO a priorizar.
  - **Textos da folha de busca fora dos frames:** "Buscando pessoas…" e "Ninguém encontrado com esse nome.". São provisórios. **Dono:** UX/UI (spec, Telas e frames do Figma, aviso "Telas a desenhar").
- **Divergência entre contrato e código:** `inactivateUser` estava `IMPLEMENTADO`, mas o `users-api` não aplicava `RN-ORG-111` nem `RN-USER-85` (research, situação encontrada). Esta spec corrige a divergência, e o contrato passa a `AJUSTE_APROVADO`.

## Acompanhamento de complexidade

| Violação | Por que é necessária | Alternativa mais simples descartada porque |
|----------|----------------------|--------------------------------------------|
| As chamadas do `users-api` às rotas internas novas do `org-api` (`checkUserPropertyManagerChange` e `applyUserPropertyManagerChange`) saem sem o token de serviço que o princípio IV exige (ADR-031). | Nenhum serviço do SURA obtém o token de serviço hoje: o `ServiceTokenIssuer` do `sura-common` só existe para testes, e as chamadas internas atuais, como a do `org-api` a `listPropertyManagerCandidates`, já saem sem ele. A obtenção do token é da TASK-USER-034. Até lá, as rotas internas novas seguem o padrão das existentes: verificam o token com `sura_common.service_auth`, como o `users-api` faz, não o exigem em `local` e `test`, nunca são expostas no gateway de API e só são alcançadas pela rede interna. O contrato registra a pendência nas duas operações. **Efeito fora de `local` e `test`:** o `org-api` exige o token e responde 401, que o `users-api` traduz em 503. Assim, toda inativação e toda transferência para outra propriedade falham até a TASK-USER-034, não só as que mexem em responsáveis. Por decisão do Tech Lead de 2026-12-06, no [comentário dele no #150](https://github.com/SURA-Team/SURA/pull/150#issuecomment-7464041672), que confirma a [proposta registrada no mesmo PR](https://github.com/SURA-Team/SURA/pull/150#issuecomment-7463502056), a TASK-USER-034 é pré-requisito do primeiro deploy fora do ambiente local; hoje não há homologação nem produção, porque o provedor de nuvem está em avaliação (ADR-044). | Esperar a TASK-USER-034 travaria a transferência e a inativação desta spec por uma lacuna que já vale para todas as rotas internas. Exigir o token também em `local` e `test` quebraria o ambiente local, porque nenhum serviço o emite. |
