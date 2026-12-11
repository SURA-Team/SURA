# Pesquisa: Propriedades — detalhe, edição, inativação, CEP e situação

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-02

Decisões técnicas da SPEC-005, com o estado do código conferido na `dev` em 2026-12-02 (merge `4375f54b` na branch da spec). Cada decisão traz o que foi escolhido, o motivo e as alternativas descartadas.

## Estado de partida

O que já existe e não é refeito:

- **`org-api`**: a região já é derivada do estado, com os valores da DOC-060 (`domain/brazilian_states.py`), o filtro `region` de `listProperties` já recusa outro valor, e `getPropertyFormOptions` já devolve `regions`. A edição e a inativação já exigem `If-Match` (ADR-017). O 409 da inativação devolve só `details.linkedUsersCount`.
- **`org-api`, o que falta**: `PropertyStatus.IMPLEMENTATION` ainda existe; `PropertyInput` exige `status` e `PropertyUpdateInput` o aceita; `getPropertyFormOptions` devolve `statuses`; `lookupPropertyAddressByPostalCode` não existe (`APROVADO_NAO_IMPLEMENTADO`).
- **Aplicativo**: a edição por seções, os pop-ups de conflito, descarte, remoção de foto e inativação, o resumo organizacional com a quantidade de cargos e os chips "+N setores" já existem. O endereço já tem os campos separados e a consulta de CEP já tem os estados da seção 5.2.1, mas chama `GET /users/address-lookup`, do Serviço de Usuários.
- **Aplicativo, o que falta**: `implementation` em `property-status.js`, no formulário e nos dados de exemplo; a região fixa em `property-list-filters.js`, com `midwest`; o bloqueio da inativação soma usuários e convites e lê `details.pendingInvitationsCount`, fora do lugar do contrato (`details.effects`); não há "Ver colaboradores"; "Ver alterações" mostra só os nomes dos campos; o texto de endereço fora do formato vai inteiro para Logradouro; telefone e e-mail do detalhe não abrem a ligação nem o e-mail.
- **Formato de CNPJ, CEP e telefone**: já entregue pela SPEC-021, no `sura_common.formats` e em `apps/mobile/src/services/validation/brazilian-formats.js`.

## D1 — Situação só Ativa e Inativa no `org-api` (história 1)

**Decisão**: tirar `IMPLEMENTATION` de `PropertyStatus` (`domain/property.py`) e o campo `status` de `PropertyInput` e `PropertyUpdateInput` (`api/schemas/property.py`). Os dois schemas já têm `extra="forbid"`: sem o campo, um `status` enviado vira HTTP 400 `VALIDATION_ERROR` pelo mesmo caminho de qualquer campo desconhecido (ADR-011), sem validação própria. O cadastro grava `PropertyStatus.ACTIVE`, e a edição preserva a situação atual. Sai a função `_ensure_status_change_allowed` de `property_service.py`, e `getPropertyFormOptions` deixa de devolver `statuses`.

**Motivo**: é o que o ADR-037 decide (itens 1 a 4), e o contrato já está assim. As regras que citavam "Em implantação" (FR-006) já são escritas no código como "não inativa" (`is_inactive`): sem o terceiro valor, "não inativa" passa a significar Ativa, e nenhuma regra precisa de mudança além dos comentários.

**Alternativas descartadas**: manter `status` opcional na entrada e ignorá-lo (contraria o ADR-037, item 2, e esconde erro do cliente); validador próprio com mensagem específica (o `extra="forbid"` já dá a resposta do ADR-011).

## D2 — Migração de "Em implantação" para Ativa (FR-005)

**Decisão**: uma revisão Alembic de dados no `org-api`, `20261202_org052a_property_status_active_only.py`, que:

1. faz `UPDATE properties SET status = 'active', version = version + 1, updated_at = now() WHERE status = 'implementation' RETURNING id`;
2. para cada `id` devolvido, grava um evento de auditoria `PropertyUpdated` pela trilha estruturada do serviço (`StructuredLogAuditTrail`), com `userId` nulo e `metadata` `{"origin": "ADR-037", "changes": {"status": {"from": "implementation", "to": "active"}}}`;
3. tem `downgrade` sem efeito, com comentário: o ADR-037 registra que não há como saber quais propriedades eram Em implantação depois da migração.

Rodar de novo não encontra linhas e não grava nada. O `version + 1` invalida o `ETag` que algum cliente tenha guardado, para que uma edição aberta antes da migração não sobrescreva a situação.

**Motivo**: o ADR-037 (item 5) pede o evento de auditoria por propriedade (ADR-008). Não há ambiente publicado (ADR-037, consequências), então a migração só alcança bancos locais. Reaproveitar `PropertyUpdated` evita criar uma ação de auditoria nova só para uma migração única.

**Alternativas descartadas**: comando avulso fora do Alembic (pode ser esquecido num ambiente novo); ação nova `PropertyStatusMigrated` (a `metadata` já identifica a origem); migração sem auditoria (contraria o ADR-037).

## D3 — Região no contrato (FR-024 e FR-025)

**Decisão**: a forma técnica já foi decidida pela DOC-060, q4 (Eduardo Kipper): **lista fechada no contrato e opções com rótulo em `getPropertyFormOptions`**. Neste PR, o contrato ganha o schema `PropertyRegion`, usado em `Property.region` e no parâmetro `region` de `listProperties`, e o campo `regions` em `getPropertyFormOptions`. O `org-api` já aplica tudo isso; na implementação, só sai `statuses` (D1) e os testes de contrato passam a conferir `regions` contra o schema.

**Motivo**: a pergunta que a spec deixou para o plano já tem resposta registrada. Com as duas formas, o servidor valida o filtro contra a lista fechada e o aplicativo mostra os rótulos sem guardar lista própria (FR-025). Os rótulos e a ordem podem mudar sem nova versão do aplicativo (SC-007); um valor novo de região muda o contrato, o que é esperado para um vocabulário fechado.

**Alternativas descartadas**: só a lista no contrato (o aplicativo teria de guardar os rótulos, contra o FR-025); só as opções do formulário (o filtro ficaria sem validação documentada).

## D4 — Consulta de CEP no Serviço de Estrutura Organizacional (FR-008 a FR-010)

**Decisão**: implementar `lookupPropertyAddressByPostalCode` (`GET /properties/address-lookup`) no `org-api`, no mesmo desenho da consulta de CNPJ (`company_lookup_service.py`):

- `application/ports/address_lookup.py`: porta `AddressProvider`, com `find(postal_code, correlation_id)` e o erro `AddressProviderUnavailableError`;
- `application/address_lookup_service.py`: confere a permissão e traduz "não encontrado" e "indisponível" em `AddressNotFoundError` (HTTP 404 `ADDRESS_NOT_FOUND`), como pede o ADR-027;
- `infrastructure/clients/viacep_address_provider.py`: cliente do ViaCEP do próprio `org-api`, adaptado do `users-api` (`users_api/infrastructure/clients/viacep_address_provider.py`), usando o `circuit_breaker.py` que o `org-api` já tem;
- configuração com os mesmos padrões do `users-api` (`settings.py`): URL `https://viacep.com.br/ws`, tempo limite de 2 s, 1 nova tentativa, circuito aberto depois de 5 falhas e fechado de novo depois de 30 s, sem cache nem limite próprio (ADR-027);
- a rota fixa `/properties/address-lookup` é registrada antes de `/properties/{id}` em `api/routes/properties.py`;
- o CEP é normalizado e validado por `sura_common.formats.normalize_postal_code` (SPEC-021): formato inválido responde 400 `VALIDATION_ERROR`, sem chamar o ViaCEP;
- a permissão é `structures.properties.create` **ou** `structures.properties.update`, sem escopo (Matriz de permissões, seção 2): o serviço aceita o `Principal` que tenha uma das duas e, sem nenhuma, levanta `PermissionDeniedError` (HTTP 403), como as demais operações;
- o log da falha do ViaCEP segue o `dependency_failure_log.py`, sem o CEP.

**Motivo**: a DOC-058, q2, e o ADR-027 (revisão de 2026-11-17) põem a consulta no Serviço de Estrutura Organizacional, para que a propriedade não dependa do Serviço de Usuários no próprio cadastro. O desenho da consulta de CNPJ já resolve o mesmo problema (auxílio externo que nunca bloqueia) no mesmo serviço. A combinação "uma permissão ou outra" cabe no serviço, sem mudar o resolvedor de permissões, porque o `Principal` já expõe as permissões resolvidas.

**Alternativas descartadas**:

- Mover o cliente do ViaCEP para o `sura-common`: levaria HTTP e um provedor externo ao pacote comum, que hoje só tem código puro (princípio III e IX). Duas cópias pequenas, cada uma com os testes do seu serviço, custam menos.
- O `org-api` chamar a consulta do `users-api`: é o que o aplicativo faz hoje, e foi substituído pela DOC-058, q2.
- Resolver o "ou" no resolvedor de permissões (`x-sura-permissao` lido em tempo de execução): é infraestrutura nova para uma única operação.

## D5 — Situação no aplicativo (história 1)

**Decisão**: tirar `IMPLEMENTATION` de `services/properties/property-status.js` e as funções de opções de situação de `property-form-model.js` (`CREATE_STATUS_VALUES`, `filterStatusOptionsForCreate`, `filterStatusOptionsForEditing`, `isStatusEditable`). O cadastro não envia `status` e mostra que a propriedade entra como Ativa (PROP 02.1); a edição mostra a situação só para leitura, com "A situação muda apenas por Inativar ou Reativar." (PROP 04.1). `new.jsx` e `edit.jsx` deixam de usar `options.statuses`. O mock (`properties-service.mock.js`) cadastra sempre `active` e recusa `status` com `VALIDATION_ERROR`, como o servidor; os dados de exemplo (`properties-fixtures.js`) passam de `implementation` para `active`.

**Motivo**: FR-001 a FR-004 e FR-007. Um mock que aceitasse `status` esconderia, no modo de mock, um erro que o servidor recusa (ADR-021).

## D6 — Consulta de CEP no aplicativo (FR-008)

**Decisão**: `properties-service` ganha `lookupPropertyAddress(postalCode)`, com a implementação de API (`GET /properties/address-lookup?postalCode=…`) e a de mock, que responde como o contrato (endereço encontrado, `ADDRESS_NOT_FOUND`, `VALIDATION_ERROR`). `use-property-address-lookup.js` troca a importação de `lookupAddressByPostalCode` (Serviço de Usuários) por essa função. Os estados da tela não mudam: `ADDRESS_NOT_FOUND`, falha de conexão e 503 liberam o preenchimento manual; outras recusas, como a 403, não apagam o que já está no formulário.

**Motivo**: o ADR-027 diz que o aplicativo usa a consulta do Serviço de Usuários até a do Serviço de Estrutura Organizacional existir, e então troca a chamada. A consulta do autocadastro e do perfil continua no Serviço de Usuários.

## D7 — Endereço gravado antes dos campos separados (FR-011 e FR-012)

**Decisão**: a separação do `addressLine` gravado usa uma regra de **ida e volta**: o texto é separado em Logradouro, Número, Complemento e Bairro só quando `splitAddressLine` reconhece o formato e `composeAddressLine(splitAddressLine(texto))` devolve exatamente o mesmo texto. O caso de reserva de hoje, que põe o texto inteiro em Logradouro, deixa de existir. Fora disso, os quatro campos ficam vazios e o texto atual aparece como referência na seção Endereço. Os casos de teste estão em [contracts/regras-do-aplicativo.md](contracts/regras-do-aplicativo.md#1-endereço-na-edição).

Na edição, o formulário guarda o `addressLine` lido e só o substitui pelo texto composto quando a seção Endereço é salva com alteração. Salvar Dados gerais, Contato ou Foto reenvia o `addressLine` lido, sem recompor (a edição substitui a propriedade inteira). A obrigatoriedade de Logradouro (FR-011) só vale quando a seção Endereço é salva.

Ajuste de 2026-12-11 (Número opcional, FR-011 e `RN-ORG-198`): o aplicativo exigia o Número, ao contrário do FR-011, e passou a exigir só o Logradouro. Para a ida e volta continuar segura, um texto sem número só é separado quando traz o separador " — " do bairro (`Rua XV de Novembro — Centro`); sem número e sem bairro, o texto inteiro poderia ser só o logradouro ou um endereço antigo qualquer, e fica como referência.

**Motivo**: a sessão de clarificação de 2026-11-27 e o caso de borda da spec ("o texto que não segue o formato não é separado"). Um texto que sobrevive à ida e volta foi composto pelo próprio aplicativo, ou tem o mesmo formato; separar esse texto não perde nada. Hoje `splitAddressLine` põe o texto fora do formato inteiro em Logradouro, o que muda o endereço sem o colaborador perceber, e por isso sai.

**Alternativas descartadas**: nunca separar (obrigaria a digitar de novo o endereço de toda propriedade a cada edição da seção); separar por heurística (vírgulas e travessões) qualquer texto (pode separar errado sem aviso).

## D8 — Filtro de Região a partir do servidor (FR-025)

**Decisão**: a opção "Região" de `property-list-filters.js` deixa de ter lista fixa. A lista de propriedades lê `regions` de `getPropertyFormOptions` e monta as opções com "Todas as regiões" (valor vazio, sem enviar `region`) antes delas. Enquanto as opções carregam, o campo Região mostra carregamento; se a consulta falhar, só o campo Região fica indisponível, e a lista e os outros filtros continuam funcionando. O mock devolve `regions` com `center_west`, e os dados de exemplo trocam `midwest` por `center_west`.

**Motivo**: FR-025, SC-007 e DOC-060 (q3 a q6). O estado de erro é o da tabela "Telas e estados" da spec.

## D9 — Bloqueio da inativação e "Ver colaboradores" (história 3, cenários 4 a 6)

**Decisão**: `describeInactivationBlock` passa a ler `details.linkedUsersCount` e `details.effects.pendingInvitationsCount`, que é onde o contrato os põe, e a montar as duas quantidades separadas, conforme o frame PROP 03.2. Sem `details.effects`, o pop-up mostra só os usuários. O pop-up de bloqueio ganha "Ver colaboradores", que abre `/users` com o parâmetro de rota `propertyId`; a lista de usuários (`app/users/index.jsx`) passa a ler esse parâmetro e a abrir já com o filtro de propriedade aplicado, que `user-list-model.js` já tem.

**Motivo**: FR-018 e FR-019, decisões a12 e a13 da DOC-066 e o 409 do contrato de `inactivateProperty`. Ler `details.effects` sem depender dele deixa o aplicativo correto tanto antes quanto depois de o `org-api` passar a devolver os convites, o que é trabalho da SPEC-010 (veja o plano, "Dependências").

**Alternativas descartadas**: rota nova só para os colaboradores da propriedade (a DOC-066, a13, manda abrir a busca de usuários filtrada).

## D10 — "Ver alterações" no conflito de edição (FR-021)

**Decisão**: no HTTP 412, o aplicativo guarda três versões: a que foi aberta, a atual (lida de novo com `getProperty`, com o `ETag` novo) e o rascunho de quem edita. "Ver alterações" mostra os campos em que a versão aberta difere da atual, com o valor anterior e o novo, formatados como na tela: responsável pelo nome (`managerName`), CEP, CNPJ e telefone com máscara, foto como "Foto alterada". As duas escolhas são:

- **descartar**: o formulário passa a ser a versão atual;
- **revisar sobre a versão atual**: o formulário passa a ser a versão atual com as alterações do rascunho por cima, com o `ETag` novo, e quem edita confere e salva de novo.

`describePropertyChanges` passa a devolver `{ field, label, before, after }`, e sai `status` da lista de campos. Os textos de "Ver alterações" e das duas escolhas ficam provisórios no código, marcados como pendência da UX/UI, até a UX/UI defini-los (FR-021). A regra completa está em [contracts/regras-do-aplicativo.md](contracts/regras-do-aplicativo.md#2-ver-alterações).

**Motivo**: FR-021, sessão de clarificação de 2026-11-27 e decisão DOC-064 (UX/UI 4.3). Não usa histórico nem muda contrato. É compatível com a SPEC-012 (PR #193): pela clarificação dela de 2026-12-02, a propriedade passa a trazer a última alteração (quem e quando), mostrada ao lado destes campos, sem mudar a comparação.

## D11 — Contato clicável no detalhe (FR-017)

**Decisão**: no `PropertyDetails`, telefone e e-mail viram ações com `Linking.openURL`, em `tel:` (só os dígitos gravados) e `mailto:`. Se o aparelho não puder abrir, nada acontece além de manter o texto visível.

**Motivo**: FR-017. O restante do detalhe (resumo organizacional, informações cadastrais agrupadas, chips com "+N setores", estados sem foto e Serviço de Usuários indisponível) já existe e é conferido contra o frame PROP 03 nas tarefas.

## D12 — O que resta da TASK-ORG-065

**Decisão**: fica fora desta spec. Conferido na `dev` em 2026-12-02: os módulos de produção já não importam de `mocks/` nem de `fixtures/`, e `readFileContent` e `uploadFileContent` estão em uso. Restam o `toQueryString` duplicado em `services/files/files-service.api.js` e o tipo de setor fixo em `features/sectors/sector-list-filters.js`, que não são de propriedades. Recomendação: uma tarefa técnica (`chore/…`) para os dois. Da TASK-ORG-065, esta spec leva só a região (D8).

**Motivo**: o princípio IX da constituição proíbe misturar reorganização estrutural com regra funcional na mesma entrega, e a spec exige da TASK-ORG-065 só o resultado visível do filtro de Região.

## D13 — Histórico da propriedade (FR-023 e história 4, cenário 3)

**Decisão**: esta spec não grava histórico funcional. O `org-api` ainda não tem histórico (`listPropertyHistory` está `APROVADO_NAO_IMPLEMENTADO`), e a gravação é da SPEC-012 (PR #193). Aqui, toda edição continua gerando o evento de auditoria `PropertyUpdated` (ADR-008), e "Alterações salvas" mostra o texto do frame PROP 04.5. O cenário 3 da história 4 e o FR-023 só podem ser verificados depois da SPEC-012.

**Motivo**: o histórico funcional é separado da auditoria (ADR-029) e tem spec própria. A seção "O que já está entregue" da spec lista o histórico (FEAT-ORG-006) como entregue, o que não confere com o contrato: veja o plano, "Pendências".
