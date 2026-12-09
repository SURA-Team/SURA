# Pesquisa: Responsáveis de propriedade e de setor

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-11-27

Decisões técnicas da SPEC-013. As decisões D1, D5 e D7 foram tomadas por Eduardo Kipper em 2026-11-27, no planejamento. As de mão única ficam registradas no [ADR-040 — Responsáveis da propriedade: lista, migração e efeitos da transferência](../../docs/02-arquitetura/adrs/ADR-040-responsaveis-da-propriedade-lista-e-transferencia.md), aberto neste PR.

## Situação encontrada no código (`dev`, 2026-11-27)

- O `org-api` guarda um único responsável na coluna `properties.manager_id` (`infrastructure/database/models/property.py`). Não há tabela de responsáveis nem histórico da propriedade implementado.
- O `users-api` lê `managerId` e `managerName` da propriedade para derivar o gestor do usuário (`RN-ORG-118`), em `infrastructure/clients/org_api_structure_directory.py` (`_manager`). Ele é consumidor do campo.
- O `inactivateUser` está marcado `IMPLEMENTADO`, mas o `users-api` não encerra responsabilidades (`RN-ORG-111`) nem aplica o bloqueio `USER_IS_LAST_PROPERTY_MANAGER` (`RN-USER-85`): `application/user_inactivation_service.py` só persiste, revoga as sessões e confirma. É uma divergência entre o contrato e o código, e esta spec a resolve.
- O responsável do setor na propriedade (`getPropertySector`, `replacePropertySectorManagers`) está no contrato, mas segue `APROVADO_NAO_IMPLEMENTADO`.
- O `lookupUsersByIds` está no contrato de Usuários (TASK-DOC-084), mas segue `APROVADO_NAO_IMPLEMENTADO`: o `users-api` não tem a rota, e o `org-api` ainda confere o responsável e busca o nome nos resultados de `listPropertyManagerCandidates`. A SPEC-020 deixou a implementação "para quem a implementar". Esta spec a implementa, porque a conferência e os nomes da lista dependem dela (D3 e D4; encontrado no `/speckit-tasks`, em 2026-11-27).
- O `org-api` não tem autenticação de serviço chamador. O `users-api` e o `files-api` já a têm, em `api/internal_auth.py`, com `sura_common.service_auth`. As rotas internas novas do `org-api` (D5) seguem o mesmo padrão.
- O aplicativo usa `managerId` e `managerName` em 20 arquivos de `apps/mobile/src` (formulário, detalhe, lista, reativação, serviços, mocks e testes). O aplicativo ainda não foi publicado nas lojas.

## D1. Transição do contrato: lista na leitura, campos antigos como espelho

- **Decisão**: a leitura (`Property`) ganha `managers`, uma lista de `{id, name, primary}` com até 5 itens. `managerId` e `managerName` continuam na leitura, marcados `deprecated`, com o principal. Na escrita (`PropertyInput`, `PropertyUpdateInput` e `PropertyActivateInput`), `managers` substitui `managerId`, que deixa de ser aceito e, se enviado, é recusado com 400 (ADR-011).
- **Motivo**: a leitura só ganha campo, então nenhum consumidor quebra. O `users-api` passa a ler o principal de `managers` neste mesmo PR. A escrita pode mudar porque o único cliente é o aplicativo, que ainda não está publicado e é alterado no mesmo PR. Assim fica uma única forma de entrada para validar e testar.
- **Alternativas descartadas**: aceitar `managerId` e `managers` na escrita durante a transição (duas formas de entrada, sem cliente publicado que precise disso); retirar `managerId` e `managerName` da leitura agora (remove campo que outro serviço usa e exige ADR de remoção). A retirada dos campos antigos da leitura fica para depois, com ADR próprio, quando nenhum consumidor os usar.

## D2. Armazenamento dos responsáveis no `org-api`

- **Decisão**: tabela nova `property_managers` (propriedade, usuário, principal e data de início), só com os responsáveis em vigor. Um índice único parcial garante no máximo um principal por propriedade. As regras "ao menos um", "exatamente um principal" e "no máximo 5" ficam no domínio. O encerramento de uma responsabilidade fica no histórico da propriedade e na auditoria, e não em linhas com data de fim. A migração copia `properties.manager_id` das propriedades não inativas (ativas e em implantação) para a tabela, com `primary` verdadeiro, e remove a coluna. O `downgrade` recria a coluna a partir do principal.
- **Motivo**: o histórico funcional fica separado da auditoria (ADR-029), e a tabela guarda só o estado atual, como a lista de responsáveis do setor. Com uma fonte de verdade só, não há risco de a coluna e a tabela divergirem. Os dados das pessoas continuam no Serviço de Usuários (FR-007; princípio III).
- **Alternativas descartadas**: lista em JSON na própria `properties` (sem índice para buscar as responsabilidades de um usuário, que a transferência e a inativação precisam); manter a coluna `manager_id` ao lado da tabela (duas fontes de verdade).
- **Mão única**: altera dado já salvo. Registrado no ADR-040.

## D3. Validação da lista

Valem em `createProperty`, `updateProperty` e `activateProperty`, nesta ordem, todas com 400 `VALIDATION_ERROR`, sem expor o valor:

| Situação | `details.field` |
| --- | --- |
| Lista ausente ou vazia em propriedade ativa ou na reativação (`RN-ORG-31`, `RN-ORG-39`) | `managers` |
| Mais de 5 itens (FR-011) | `managers` |
| `id` repetido | `managers[<posição>].id` |
| Dois ou mais itens e nenhum `primary` verdadeiro, ou mais de um (`RN-ORG-34`, `RN-ORG-38`) | `managers` |
| Novo responsável que não é candidato ou não existe em `lookupUsersByIds` | `managers[<posição>].id` |

- Com um único item, `primary` pode ser omitido, e ele vira o principal (`RN-ORG-35`).
- Só os responsáveis novos são conferidos no Serviço de Usuários, como hoje com `managerId`. Quem já era responsável e continua não é conferido de novo.
- A propriedade inativa não aceita `managers` na edição, como hoje com `managerId`.
- O Serviço de Usuários indisponível na conferência dá 503, e nada é gravado (cenário 5 da história 1).
- A regra de candidato com escopo da SPEC-020 (`propertyId` em `lookupUsersByIds`) vale para cada item quando aquela spec receber merge (veja os conflitos no plano).

## D4. Leitura e nomes

- `getProperty` e `listProperties` trazem `managers` com os nomes de `lookupUsersByIds`, numa chamada por requisição, dividida em lotes de 100 identificadores (limite da operação). Sem resposta do Serviço de Usuários, os itens vêm sem `name`, e a resposta segue (caso de borda da spec).
- `reference.manager` de `getPropertySector` já é o principal da propriedade (`RN-ORG-46`) e continua com o mesmo formato. A pendência de "desenho provisório" sai do contrato.
- O `users-api` deriva o gestor do usuário (`RN-ORG-118`) do item com `primary` verdadeiro em `managers`.

## D5. Transferência e inativação: validar antes e aplicar antes do commit

- **Decisão**: o `org-api` ganha duas operações internas, consumidas só pelo Serviço de Usuários, com o token de serviço do ADR-031:
  - `checkUserPropertyManagerChange` (`POST /property-managers/user-changes/check`): calcula o efeito sem gravar nada e devolve os bloqueios;
  - `applyUserPropertyManagerChange` (`PUT /property-managers/user-changes/{operationId}`): valida de novo e aplica o efeito numa transação. É idempotente pela chave da operação: repetir com a mesma chave e a mesma operação (usuário, tipo, origem e destino) devolve o resultado gravado, mesmo que quem pede ou `primaryManagers` mudem, e repetir com a mesma chave e outra operação dá 409 (revisão do QA no #150).
- No `users-api`:
  - **transferência** (`transferUser`): depois do alcance e das travas, chama `check`. Bloqueio vira 409, e nada muda. Na gravação, a ordem passa a ser: invalidação do cache da Auth API, `apply` com a chave da transferência e commit. Falha no `apply` dá 503, e nada muda no `users-api`;
  - **inativação** (`inactivateUser`): chama `check` antes de iniciar. Bloqueio vira 409, sem alterar a situação e sem revogar sessões. Depois de iniciar, chama `apply` com o `inactivationId`, antes da revogação. Na retomada de uma inativação pendente, o `apply` é repetido com a mesma chave e devolve o resultado já gravado. Se o `apply` responder um bloqueio depois de iniciar (outra mudança na lista entre o `check` e o `apply`, ou antes da retomada, que não repete o `check`), as sessões são revogadas mesmo assim, a inativação fica pendente das responsabilidades e a resposta continua sendo o 409; a retomada, depois de resolvido o bloqueio, conclui (revisão do Tech Lead de 2026-12-09 no #150, ADR-040, decisão 6).
- **Motivo**: segue o padrão que a transferência já usa para a Auth API (efeito externo antes do commit, falha dá 503). Não precisa de processo novo nem de fila (princípio IX). A chave idempotente torna a repetição segura, e a inativação já é retomável.
- **Token de serviço**: as duas operações verificam o token do ADR-031, mas o `users-api` ainda não consegue obtê-lo, como acontece com todas as chamadas internas atuais. Até a TASK-USER-034, vale a exceção registrada no "Acompanhamento de complexidade" do plano (análise de 2026-11-27, C3).
- **Risco residual aceito**: o commit do `users-api` falhar depois de o `org-api` aplicar. A responsabilidade já mudou, e o vínculo não. O `users-api` registra o erro em log com a chave da operação, e a auditoria do `org-api` guarda a mesma chave, o que permite a correção manual.
- **Alternativas descartadas**: outbox no `users-api` com processo de reenvio (infraestrutura nova, com a responsabilidade defasada por alguns instantes); aplicar depois do commit em melhor esforço (pode deixar o responsável errado e o acesso às pastas de Arquivos indevido).

## D6. Regras do efeito sobre os responsáveis

Para cada operação, o `org-api` calcula:

| Operação | Propriedades afetadas | Efeito |
| --- | --- | --- |
| Inativação | Todas em que o usuário é responsável (`RN-ORG-111`) | A responsabilidade é encerrada |
| Transferência para outra propriedade | Só a propriedade de origem, se o usuário for responsável por ela (FR-014) | Encerra na origem e acrescenta como adicional no destino (FR-012) |
| Transferência na mesma propriedade (troca de setor ou de cargo) | Nenhuma | Nada muda |

Bloqueios e avisos, em cada propriedade em que a responsabilidade é encerrada:

- **Único responsável:** bloqueia com `USER_IS_LAST_PROPERTY_MANAGER` e `details.propertyIds` (`RN-ORG-39`, `RN-USER-85`). O código já existe na inativação e passa a valer também na transferência.
- **Principal com outros responsáveis e sem o novo principal no corpo:** bloqueia com o código novo `USER_IS_PRIMARY_PROPERTY_MANAGER` (409). `details.properties` traz, para cada propriedade, o identificador e os responsáveis que ficam (`id` e `name`), para que o aplicativo mostre a escolha e reenvie (FR-013). O 409 segue o padrão do `USER_IS_LAST_PROPERTY_MANAGER`, que também leva o aplicativo a uma ação de quem opera. O `VALIDATION_ERROR` fica para o novo principal informado que não está entre os que ficam, ou para uma propriedade em que ele não se aplica (`details.field` igual a `primaryManagers`).
- **Destino com 5 responsáveis:** a transferência segue. A responsabilidade não é criada no destino, e a resposta traz o aviso `PROPERTY_MANAGERS_LIMIT_REACHED` com o `propertyId` (FR-012).
- **Já responsável pelo destino:** nada é acrescentado, e ele mantém o papel que já tinha no destino.

Quando há os dois bloqueios em propriedades diferentes, vale primeiro o do único responsável, que não se resolve no mesmo fluxo.

O efeito sobre o responsável do setor na propriedade (ADR-036) não faz parte destas operações nesta spec. O corpo das operações internas é genérico (usuário, tipo de operação, origem e destino) para que a spec que implementar o responsável do setor acrescente esse efeito sem mudar a forma.

## D7. Permissão para escolher o novo principal

- **Decisão**: basta a permissão da própria operação, `users.users.inactivate` ou `users.users.transfer`, com as travas e o alcance que ela já tem (ADR-030). Não se exige `structures.properties.update`.
- **Motivo**: a escolha fica limitada aos responsáveis que já estão na propriedade. Ninguém novo ganha responsabilidade, e a escolha é consequência obrigatória da operação (`RN-ORG-34`).
- **Alternativa descartada**: exigir também `structures.properties.update` em cada propriedade afetada (a pessoa que inativa precisaria pedir a outra que edite a propriedade antes).
- **Mão única**: toca em permissões. Registrado no ADR-040.

## D8. Histórico, auditoria e versão da propriedade

- Toda mudança na lista, seja pela edição, pela reativação ou por uma operação interna, grava a entrada `managersChanged` no histórico da propriedade (ADR-029). A entrada guarda quem fez, quando e a lista anterior e a nova. Nas operações internas, "quem fez" é o usuário que pediu a transferência ou a inativação, informado pelo `users-api` no corpo.
- A auditoria do `org-api` registra o evento `PROPERTY_MANAGERS_CHANGED`, com a origem (edição, reativação, transferência ou inativação) e, nas operações internas, a chave da operação (ADR-008, `RN-ORG-23`).
- Toda mudança na lista incrementa a versão da propriedade: uma edição aberta com a versão anterior recebe 412 (ADR-017, cenário 5 da história 2).
- O histórico da propriedade ainda não está implementado. A entrada `managersChanged` usa o mecanismo que a SPEC-012 criar (veja os conflitos no plano). Pela decisão do Tech Lead de 2026-12-06, essa gravação passou para a própria SPEC-012 (T033).

## D9. Propagação do 409 e dos avisos no `users-api`

- O `users-api` repassa o 409 do `check` com o mesmo código e os mesmos `details`. Ele acrescenta o `name` dos responsáveis que ficam, que estão na base dele, e o `name` da propriedade, que vem do `check`.
- O 503 do `org-api` vira 503 (`SERVICE_UNAVAILABLE`), como as demais chamadas a Estrutura Organizacional na transferência.
- A resposta 200 de `transferUser` ganha o campo opcional `warnings`, com o aviso de limite atingido. É só um campo opcional a mais.

## D10. Cargo e propriedade de cada responsável

Decisão de Eduardo Kipper de 2026-12-09, na revisão do plano com os frames PROP 13.01 a PROP 13.30.

- **Decisão**: os frames mostram "cargo · propriedade" abaixo do nome de cada pessoa, na lista de responsáveis (PROP 13.03, 13.07 e 13.11), na folha de busca (PROP 13.02) e nos responsáveis que ficam (PROP 13.24, 13.25 e 13.27). Os dados entram agora, como campos opcionais:
  - o Serviço de Usuários devolve o `propertyId` e o `jobTitleId` do vínculo oficial vigente em `lookupUsersByIds` (`UserLookupItem`) e em `listPropertyManagerCandidates` (`PropertyManagerCandidate`), como já faz em `UserDirectoryEntry` para o Chat;
  - o `org-api` troca esses identificadores pelos nomes, no próprio banco, e devolve `jobTitleName` e `linkPropertyName` em `PropertyManager` (`getProperty` e `listProperties`) e em `Manager` (`listPropertyManagers`). Não há chamada nova: a consulta ao Serviço de Usuários é a que já existe (D4);
  - no 409 `USER_IS_PRIMARY_PROPERTY_MANAGER`, o `users-api` lê o vínculo dos responsáveis que ficam na própria base e busca os nomes em `lookupPropertiesByIds` e `lookupJobTitlesByIds` do `org-api`, que passam a aceitar o Serviço de Usuários. São duas leituras a mais, só no caminho do 409. Se elas falharem, os dois campos ficam ausentes e o 409 segue, sem virar 503.
- **Motivo**: o `spec.md` (Telas e frames do Figma) já descreve cada pessoa com "nome e cargo · propriedade", e o código que diverge da spec é bug (princípio I). O cargo e a propriedade do vínculo não são dado pessoal sensível e já aparecem a todo colaborador no Chat (DEC-003 q3). Cada serviço resolve o nome do que é dono: o vínculo é do Serviço de Usuários, e cargo e propriedade são de Estrutura Organizacional (princípio III).
- **Mão dupla**: só acrescenta campos opcionais, sem ADR. Como desfazer: o aplicativo deixa de mostrar a linha, e os campos podem sair enquanto nenhum outro consumidor os usar.
- **Alternativas descartadas**: mostrar só o nome (diverge do `spec.md` e dos frames); o `org-api` chamar `lookupUsersByIds` dentro do `check` para montar os que ficam (cria a volta `users-api` → `org-api` → `users-api` na mesma requisição, que o D9 evita).
- **Token de serviço**: as chamadas do `users-api` a `lookupPropertiesByIds` e `lookupJobTitlesByIds` seguem a exceção do "Acompanhamento de complexidade" do plano até a TASK-USER-034.

## D11. Nome da propriedade no bloqueio pelo último responsável

Decisão de Eduardo Kipper de 2026-12-09.

- **Decisão**: o 409 `USER_IS_LAST_PROPERTY_MANAGER` ganha `details.properties`, com `propertyId` e `propertyName` de cada propriedade, no `checkUserPropertyManagerChange` do `org-api`. O `users-api` repassa o campo em `transferUser` e `inactivateUser`. `details.propertyIds` continua.
- **Motivo**: PROP 13.26 e PROP 13.28 dizem "…é a última pessoa responsável ativa pela &lt;propriedade&gt;". Na inativação, a propriedade pode não ser a do vínculo da pessoa (o gerente regional, `RN-ORG-51`), e o aplicativo não tem o nome. O `org-api` é dono do nome e já o devolve no 409 `USER_IS_PRIMARY_PROPERTY_MANAGER` (D9).
- **Mão dupla**: campo opcional a mais, sem ADR.

## D12. Escolha do novo principal depois do primeiro envio

Decisão de Eduardo Kipper de 2026-12-09, que aceita a proposta de ajuste do plano.

- **Decisão**: PROP 13.24 e PROP 13.27 mostram o bloco "Novo principal da &lt;propriedade&gt;" já na primeira tela, mas nenhuma leitura diz, antes do envio, de quais propriedades a pessoa é a principal. O aplicativo envia a inativação ou a transferência sem `primaryManagers`. Com o 409 `USER_IS_PRIMARY_PROPERTY_MANAGER`, mostra o bloco de cada propriedade de `details.properties`, sem ninguém escolhido e com a mensagem de PROP 13.25. O reenvio leva `primaryManagers`. Na transferência, o pop-up de confirmação volta com "Responsáveis que ficam" (PROP 13.27). O que a pessoa já preencheu, como o motivo da inativação e o destino da transferência, é mantido.
- **Motivo**: não cria rota nem campo. O servidor continua decidindo quem é afetado, e o estado depois do 409 é o de PROP 13.25, que já está desenhado.
- **Divergência com o frame**: o bloco não aparece antes do primeiro envio. Resolvida na spec em 2026-12-09 (Clarifications): vale esta decisão, e os PROP 13.24 e 13.27 são o estado depois do primeiro envio. Na inativação, o bloco se repete por propriedade de `details.properties`.
- **Mão dupla**. Como desfazer: se a UX/UI exigir o bloco antes do envio, acrescentar uma prévia opcional (campo na leitura do usuário ou leitura que chama o `check`), sem ADR.
