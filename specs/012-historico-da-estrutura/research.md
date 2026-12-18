# Pesquisa: Histórico de propriedades, setores e cargos

Decisões técnicas da [spec](spec.md). Base: o código do `org-api` e do aplicativo na branch da SPEC-009 (`55d82c08`), lido em 2026-12-13, o ADR-058 (já na `dev`) e as respostas do Tech Lead T7 a T11 e T14, de 2026-12-09.

As decisões marcadas com **(Tech Lead, aceita de antemão no modo direto, 2026-12-13)** são de mão dupla, ou detalham uma decisão de mão única já coberta pelo ADR-058, e trazem Motivo e Como desfazer. Nenhuma contraria um ADR vigente.

## D1. Uma tabela só, com a chave de cada registro

**Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-13):** os quatro históricos ficam na tabela `structure_history_entries` ([modelo de dados](data-model.md)). `target_type` diz de quem é o item (`property`, `sector`, `propertySector` ou `jobTitle`), e `property_id`, `sector_id` e `job_title_id` guardam a chave, sem chave estrangeira. A ordem é `occurred_at` e, no empate, `sequence`, ambos do mais novo para o mais antigo.

- **Motivo:** o ADR-058 deixa o número de tabelas para este plano. Um gatilho, uma revogação, um repositório e uma paginação servem aos quatro históricos. O histórico do setor na propriedade junta itens do setor e do par (D8), o que numa tabela só é um `OR`, e não uma união. Sem chave estrangeira, o item do cargo excluído continua gravado (`RN-ORG-157`).
- **Como desfazer:** criar tabelas por tipo e copiar os itens numa migração. A leitura passa pelo repositório, então serviços e contrato não mudam. Os itens da tabela antiga não podem ser apagados sem tirar o gatilho.
- **Alternativas descartadas:** uma tabela por tipo, que repete gatilho, revogação e consulta quatro vezes; colunas tipadas por campo alterado, que exigem migração a cada campo novo do cadastro.

## D2. Imutabilidade no banco

**Decisão:** a do ADR-058, itens 2 e 3. A migração revoga `UPDATE`, `DELETE` e `TRUNCATE` e cria dois gatilhos: um por linha (`BEFORE UPDATE OR DELETE`) e um por instrução (`BEFORE TRUNCATE`). Os dois chamam uma função que lança erro.

Detalhes deste plano **(Tech Lead, aceita de antemão no modo direto, 2026-12-13)**:

- A revogação vale para `PUBLIC` e para o papel que roda a migração. Hoje a aplicação e a migração usam o mesmo papel, dono da tabela; por isso quem impede de fato é o gatilho, como o ADR-058 previu. O papel próprio da aplicação, sem ser dono, entra com a infraestrutura em Terraform (ADR-024).
- No SQLite dos testes unitários, a migração cria a tabela sem gatilho nem revogação, como as outras migrações fazem com o que é só do PostgreSQL. O cenário 7 da história 1 é provado no teste de integração.
- `downgrade` apaga a tabela com os itens. Serve ao ambiente local e aos testes; em produção, não se volta esta migração.
- **Motivo:** cumprir o FR-003 com o papel único de hoje, sem esperar a nuvem.
- **Como desfazer:** uma migração tira o gatilho.

## D3. Registrador único, na transação da alteração

**Decisão:** a do ADR-058, itens 4 e 5 (T8 e T11), com três peças **(Tech Lead, aceita de antemão no modo direto, 2026-12-13)**:

1. `domain/history.py`: tipos e funções puras que montam os itens a partir do estado anterior e do novo. Não conhece banco nem HTTP.
2. `application/history_recorder.py`: o `HistoryRecorder`. Antes da transação, resolve numa chamada só a `lookupUsersByIds` os nomes do autor e dos responsáveis anteriores e novos. Nome já obtido na própria operação, como o dos responsáveis conferidos na edição, é reaproveitado. Devolve o escritor que o repositório chama.
3. `infrastructure/repositories/postgres_history_repository.py`: grava na sessão recebida e faz a leitura.

Os métodos de escrita dos repositórios passam a receber `history` como argumento **obrigatório**: uma função que recebe os efeitos apurados dentro da transação (estado anterior lido com a linha travada, listas encerradas, propriedades do tipo, cargos religados) e devolve os itens. O repositório grava os itens antes do commit. Se a gravação do item falha, a alteração é desfeita; se a alteração falha, o item também. O `seed_local.py` passa, de forma explícita, o escritor vazio `NO_HISTORY`.

- **Nomes sem bloquear:** a consulta de nomes do histórico faz **uma tentativa, com limite de 1 segundo** por lote de 100 nomes (`HISTORY_NAMES_TIMEOUT_SECONDS`), e para no primeiro lote que falhar. Falha ou demora grava `name: null` e segue. Ela tem **circuit breaker próprio**: com o mesmo das outras consultas a Usuários, as demoras do histórico abririam o circuito, e a troca de responsáveis, que depende daquela resposta, passaria a dar 503. O limite próprio existe porque o `users-api` espera 2 segundos por tentativa de `applyUserPropertyManagerChange`: com a consulta de hoje (2 segundos e uma repetição), um Serviço de Usuários lento faria a transferência falhar por causa do nome.
- **Nome que aparece só na transação:** um responsável que entrou entre a leitura e a trava não foi consultado. Na edição da propriedade e na troca do setor na propriedade, a versão conferida recusa a gravação (412), e isso não acontece. Em `inactivateProperty` e `replacePropertyTypeSectors`, as listas de setor encerradas são lidas antes, para os nomes, e de novo na transação, que é a que vale; o identificador que só aparece na segunda leitura é gravado com `name: null`.
- **O nome do autor não vem do token:** o token de acesso traz `sub`, `sessionId` e `roles`, sem nome. Fica `lookupUsersByIds`, o segundo caminho do ADR-058. Se o token passar a ter o nome, só o `HistoryRecorder` muda.
- **Nomes de setor e de cargo** vêm do banco do próprio `org-api`, na transação, e nunca são nulos.
- **Cargo:** `save` do repositório de cargos hoje não trava a linha nem confere versão. Para o valor anterior ser o verdadeiro, passa a ler a linha com `FOR UPDATE` e a montar o item com ela.
- **Motivo de ser obrigatório:** um caminho novo que esqueça o histórico quebra nos testes, e não em silêncio (SC-001).
- **Como desfazer:** tirar o argumento dos repositórios; os itens gravados ficam.
- **Alternativas descartadas:** gravar depois do commit, como a auditoria, que deixa alteração sem item (cenário 1.6); eventos do SQLAlchemy, que não sabem a ação nem a origem; gatilho no banco, que não sabe quem fez.

## D4. Origem das alterações automáticas

**Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-13):** o item ganha `origin`, opcional, com a causa do efeito automático. Os quatro primeiros valores são os que a auditoria já usa no encerramento dos responsáveis: `userTransferred`, `userInactivated`, `propertyInactivated` e `sectorRemovedFromType`. Os demais são `propertyTypeSectorsChanged`, `sectorInactivated`, `parentJobTitleInactivated` e `parentJobTitleDeleted`. Sem origem, o campo não existe no item: a pessoa fez aquela alteração.

- **Motivo:** `RN-ORG-20` e `RN-ORG-23` mandam preservar a origem da alteração no encerramento automático. `reason` não serve, porque é o motivo digitado (`RN-ORG-149`).
- **Como desfazer:** deixar de devolver o campo, que é opcional; a coluna pode ficar.
- **Na tela:** o aplicativo só mostra a origem se o frame a mostrar. Se não mostrar, ela vai no PR como pedido à UX/UI, sem texto inventado.
- **Limite conhecido:** `RN-ORG-20` pede também a data de início do vínculo do setor com a propriedade. Ela vem do item que criou o vínculo; para vínculo anterior a esta spec não existe, porque nada é preenchido para trás.

## D5. Um item por registro e por ação

**Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-13):**

| Operação | Itens |
| --- | --- |
| Cadastro | `created`, com `changes` vazia |
| Edição de dados | `updated`, com os campos que mudaram |
| Edição que muda dados e responsáveis | `updated` e `managersChanged` |
| Edição que não muda nenhum campo | Nenhum |
| Inativação e reativação | `inactivated` ou `activated`, com `changes` vazia |
| Reativação da propriedade, que informa responsáveis | `activated` e `managersChanged` |
| Inativação da propriedade | `inactivated`, `managersChanged` da propriedade e `managersChanged` de cada setor encerrado nela, os dois últimos com `origin` `propertyInactivated` |
| Transferência ou inativação de usuário | `managersChanged` em cada propriedade e em cada setor na propriedade afetados, com a origem |
| Troca dos responsáveis do setor na propriedade | `managersChanged` no setor na propriedade; lista igual não gera item |
| Exclusão do cargo | Nenhum item do próprio cargo, porque não há ação para isso; os efeitos nos outros cargos geram item (D6) |

Os itens da mesma operação têm o mesmo `occurred_at`, que é o instante gravado na alteração.

Campos comparados: na propriedade, `name`, `document`, `zipCode`, `stateCode`, `city`, `addressLine`, `phone`, `email`, `notes`, `photoFileId` e `photoDescription`; no setor, `name` e `type`; no cargo, `name` e `description`. Nome normalizado, versão e datas não entram. O tipo da propriedade não muda na edição e não entra.

- **Motivo:** o filtro do contrato é por ação, e um item com duas ações não seria filtrável. O SC-001 fica verificável: um item por registro e por ação.
- **Como desfazer:** mudar os construtores de `domain/history.py`; os itens já gravados ficam como estão.

## D6. O que gera item de vínculos

**Decisão:** os três vínculos do FR-013, com a lista completa antes e depois **(formato: Tech Lead, aceita de antemão no modo direto, 2026-12-13)**.

| Vínculo | Histórico | `field` | `origin` |
| --- | --- | --- | --- |
| Setores do tipo de propriedade | Cada propriedade do tipo, ativa ou inativa | `sectors` | `propertyTypeSectorsChanged` |
| Setores do tipo de propriedade | Cada setor incluído ou retirado | `propertyTypes` (códigos de tipo) | — |
| Lista de cargos do setor | O setor | `jobTitles` | — |
| Lista de cargos do setor | Cada cargo incluído ou retirado | `sectors` | — |
| Cargo superior | O cargo | `parentJobTitleId` | — |
| Setor inativado, que perde a lista de cargos (SPEC-010, D8) | O setor e cada cargo retirado | `jobTitles` e `sectors` | `sectorInactivated` |
| Cargo superior inativado ou excluído, com os de baixo religados (SPEC-010, D7) | Cada cargo religado | `parentJobTitleId` | `parentJobTitleInactivated` ou `parentJobTitleDeleted` |

- A lista igual à anterior não gera item. As duas linhas da SPEC-010 são gravadas por ela (T080 e T081 da SPEC-010), que recebe merge depois desta (DEC-122 q1); os valores de `origin` ficam no contrato por esta spec.
- **Volume:** a mudança dos setores de um tipo grava um item por propriedade do tipo. Os itens entram numa inserção em lote, na mesma transação.
- **Motivo:** a lista completa dá o antes e o depois de `RN-ORG-148` num item só, sem reconstruir a partir de itens soltos.
- **Como desfazer:** mudar o construtor; o contrato aceita listas de qualquer tamanho.
- **Caso de borda da spec:** ele diz que a alteração "só vínculo" tem a lista de campos vazia. O FR-014 exige o nome de cada referência alterada, inclusive setores e cargos, e vale o FR-014: o vínculo vem em `changes`. É um dos [ajustes do `spec.md`](plan.md#ajustes-do-specmd).

## D7. Identificadores e nomes no contrato

**Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-13):** `previousValue` e `newValue` continuam com identificadores, como o contrato já dizia. Os nomes gravados vêm em `previousReferences` e `newReferences`, listas de `{ id, name }` na mesma ordem, só nos campos que são referências. Em `managers`, o principal é o primeiro; os demais seguem a ordem do identificador, para que só a ordem não pareça uma mudança.

- **Motivo:** acréscimo opcional, sem mudar o que o contrato já aprovou. Nenhum cliente lê as operações hoje, porque não estão implementadas.
- **Como desfazer:** deixar de devolver os campos opcionais antes da primeira versão do aplicativo que os usa.
- **Alternativa descartada:** trocar `previousValue` por objeto com nome, que muda o tipo do valor conforme o campo.

## D8. Consultas, filtros e autorização

**Decisão:** quatro leituras sobre a mesma consulta, com o alcance da SPEC-020 (`resolve_property_reach` e `PropertyReach.covers_history`, que já existem sem uso).

| Operação | Itens | Permissão só com escopo `property` |
| --- | --- | --- |
| `listPropertyHistory` | `property` da propriedade | A propriedade do próprio vínculo |
| `listSectorHistory` | `sector` do setor | 403, sem consultar o vínculo |
| `listJobTitleHistory` | `jobTitle` do cargo | 403, sem consultar o vínculo |
| `listPropertySectorHistory` e `exportPropertySectorHistory` | `sector` do setor, mais `propertySector` daquele par | A propriedade do próprio vínculo |

- A autorização vem antes da existência: identificador inexistente com escopo responde 403 (DEC-016, q1). O setor fora do tipo da propriedade responde `SECTOR_NOT_FOUND`, como `getPropertySector`.
- Registro inativo tem histórico. Cargo excluído responde `JOB_TITLE_NOT_FOUND`.
- `occurredFrom` e `occurredTo` exigem fuso; `occurredTo` anterior a `occurredFrom` responde 400 com `details.field` `occurredTo`. Parâmetro desconhecido responde 400 (ADR-011).
- Os itens do setor aparecem no histórico dele em qualquer propriedade do tipo, porque valem para todas.

## D9. Exportação em CSV

**Decisão (T14; detalhes: Tech Lead, aceita de antemão no modo direto, 2026-12-13):**

1. Uma consulta agregada, com o filtro, dá a quantidade de itens, a quantidade de linhas e o maior `sequence`.
2. Acima de **50.000 itens**, a resposta é 400 `VALIDATION_ERROR`, com `details.reason` `export_limit_exceeded`. O arquivo nunca sai cortado, porque o FR-005 pede todos os itens do filtro.
3. O evento de auditoria `PropertySectorHistoryExported` (categoria `SECURITY`, ADR-018) é emitido antes do primeiro byte, com filtros e quantidade de linhas. Como o histórico é imutável e o maior `sequence` está fixado, a contagem feita antes vale para o arquivo.
4. O corpo sai em fluxo (`StreamingResponse`), lido em blocos de 1.000 itens pela chave `(occurred_at, sequence)`, cada bloco na própria transação. O primeiro bloco é lido antes de responder, para que uma falha do banco seja resposta de erro, e não arquivo vazio.

Formato: o do ADR-018 e do contrato, com a proteção contra fórmula que já existe (`neutralize_formula`) e datas no horário de Brasília. Como o Brasil não tem horário de verão desde 2019, o deslocamento é fixo em UTC-3, sem a dependência `tzdata`. Rótulos das ações: os da seção 4.6 da [Especificação de UX/UI — Estrutura Organizacional](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md). Rótulos de campo, de situação e de tipo: os do cadastro. Nome nulo: "Nome indisponível no momento", texto que o aplicativo já usa.

- **Motivo:** memória constante no serviço e teto que protege a conexão. O teto é folgado para um setor e cabe em planilha.
- **Como desfazer:** o teto é configuração (`HISTORY_EXPORT_MAX_ITEMS`); trocar o fluxo por arquivo montado em memória muda só a rota.
- **Limite aceito:** um item cuja transação começou antes da contagem e terminou depois pode entrar no arquivo sem estar na contagem. A diferença é de uma operação simultânea.

## D10. `history` em `getProperty`

**Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-13):** `getProperty` lê os 5 itens só quando quem consulta tem `structures.history.read` no alcance da propriedade. Sem isso, o campo não existe. Se a permissão é só com escopo e o vínculo não pode ser consultado, o detalhe é devolvido sem `history`, e o aplicativo mostra o erro do HIST 12.06 no bloco. As respostas de listagem e de alteração não trazem o campo.

- **Motivo:** a falha de um serviço vizinho não derruba o detalhe (seção 3, item 8, da especificação de UX/UI). Só quem tem a permissão vê o estado de erro, então o bloco não revela nada a quem não tem.
- **Como desfazer:** mão dupla; muda só a leitura.
- Setor e cargo não têm `history`: o bloco usa a primeira página da consulta com `pageSize=5`, como o contrato já diz.

## D11. Serviço e telas no aplicativo

**Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-13):**

- `services/history/` com `.api.js`, `.mock.js` e a fachada com `selectServiceImplementation`, para as quatro consultas e a exportação. Os mocks passam ao formato `HistoryEntry`; o formato antigo `{ occurredAt, description }` e `isPropertySectorHistoryAvailable()` saem.
- `features/history/` com o item da linha do tempo, o ícone do evento, os filtros, o bloco "Histórico recente" e uma tela comum às quatro rotas. Só o título, a consulta, as opções do filtro e a exportação mudam entre elas.
- "Mostrar mais" reaproveita a soma de páginas de `property-list-pages.js`.
- O período é digitado com máscara de data, num campo próprio, `components/ui/DateField`, sem dependência nova. O dia final vai até o último instante. O HIST 12.17 mostra um ícone de calendário dentro do campo, que é só visual, e um erro só para o par "De" e "Até", o que o `TextField` não comporta. **Ajuste (Tech Lead, aceito de antemão no modo direto, 2026-12-14).** Como desfazer: voltar ao `TextField`, sem o ícone.
- Período inválido é tratado na tela e não faz a consulta (cenário 2.3).
- O filtro tem só período e tipo de ação (DOC-064, q1). A tela de mock atual filtra também por usuário: a opção sai. Se o PROP 09.31 a mostrar, vai no PR como divergência à UX/UI, porque o contrato não tem o parâmetro.
- A foto alterada traz identificadores de arquivo, que não dizem nada à pessoa: a tela mostra só o rótulo do campo, sem os valores.
- **Motivo:** quatro telas iguais menos a fonte dos dados.
- **Como desfazer:** mão dupla, só código do aplicativo.

## D12. Permissão no aplicativo

**Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-13):** `PERMISSIONS.HISTORY_READ` entra no catálogo do aplicativo. Na propriedade e no setor na propriedade, a conferência é `can(HISTORY_READ, { propertyId })`. No setor e no cargo, só vale a concessão sem escopo. `can(HISTORY_READ)` sem alvo não serve, porque aceita a concessão com escopo e mostraria um bloco que o servidor recusa; a conferência passa o alvo vazio, `can(HISTORY_READ, {})`, que só a concessão sem escopo atende. O hook não muda.

**Correção (Tech Lead, aceita de antemão no modo direto, 2026-12-14):** esta decisão dizia que `permissions` traz só os códigos sem escopo. Traz também os que têm escopo, e por isso não serve para setor e cargo.

- **Motivo:** o FR-008 e o cenário 2.7.
- **Como desfazer:** mão dupla.

## D13. "Ver alterações"

**Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-13):** a história 4 reaproveita a comparação já entregue e completa o que os HIST 12.22 a 12.25 pedem.

| Parte | Hoje | Entrega da 012 |
| --- | --- | --- |
| Propriedade, campos alterados (SPEC-005) | `PropertyChangesView` e `describePropertyChanges` | Conferir com o HIST 12.22 |
| Erro ao carregar a versão atual (HIST 12.23) | A ação some do pop-up | Estado de erro com nova tentativa |
| Confirmação ao descartar (HIST 12.24) | Descarta direto | Pop-up com o texto do frame (`propertyEditDiscardDraftDialog`) |
| Campos em conflito ao revisar (HIST 12.25) | Sem destaque | Destaque nos campos e envio com o `ETag` atual |
| Setor (SPEC-006, T053 e T054) | Na branch da SPEC-006, sem merge | Os mesmos três pontos, depois do merge dela |

- **Ajustes da implementação (Tech Lead, aceitos de antemão no modo direto, 2026-12-14):** o `DiscardChangesModal` não foi usado porque o texto dele difere do HIST 12.24. No 412, o formulário e o `ETag` ficam como estão até a escolha: a versão atual só é lida depois dela, e uma falha nessa leitura não perde o que foi digitado.
- **Ajustes da revisão do código (Tech Lead, aceitos de antemão no modo direto, 2026-12-14):** se a outra pessoa inativou a propriedade, os responsáveis digitados não entram na revisão, porque ela fica sem nenhum (`RN-ORG-21`) e o servidor os recusaria. Sem nada a salvar, a revisão acaba e o seletor de seção volta.
- **Motivo:** completar o que a SPEC-005 e a SPEC-006 já fazem, em vez de criar outra comparação. O HIST prevalece sobre o PROP 05.40 nesta história, por ser o frame da spec. A diferença entre os dois vai na descrição do PR.
- Conflito na inativação, na troca dos setores do tipo e na lista de cargos fica fora: a spec fala só do conflito de edição.
- **Como desfazer:** mão dupla, só código do aplicativo.

## D14. Contrato e ordem com as outras specs

- O [Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) muda só nas operações de histórico, nos schemas `History*`, em `Property.history` e nas três pendências de histórico do topo. O cabeçalho e `info.version` não mudam (C11 da revisão do G1).
- `x-sura-status` continua como está até a implementação, que o atualiza.
- A conferência das operações de histórico contra o contrato oficial é desta spec (DEC-016, q7).
- A migração parte da cabeça vigente no momento da implementação. Hoje é `20261201_spec009a`; se outra spec entrar antes, o `down_revision` acompanha.
- **SPEC-010:** as duas mudam os mesmos repositórios. O item é gravado dentro da transação única dela e **antes** do `before_commit`, que cancela convites no Serviço de Usuários: se o histórico falhar, nenhum convite foi cancelado. A SPEC-010 recebe merge depois desta e grava esses itens (DEC-122 q1).

## O que não foi conferido

O Figma estava desconectado em 2026-12-13 (três tentativas). Nenhum frame foi aberto neste planejamento: os estados seguem a spec, e as tarefas de conferência de cada história abrem os frames antes do código da tela.

## D15. Precisões da implementação

**Decisão** (Tech Lead, aceita de antemão no modo direto, 2026-12-14). Nenhuma muda regra nem contrato:

| Precisão | Motivo | Como desfazer |
| --- | --- | --- |
| Os nomes são consultados em lotes de 100 pelo `HistoryRecorder`, e não pelo cliente | A falha de um lote não perde os nomes dos anteriores, que não são preenchidos depois | Passar a lista inteira ao cliente |
| Lista de vínculos que só mudou de ordem não gera item | Nenhum vínculo foi criado nem encerrado | Comparar a ordem em `_link_changes` |
| `sequence` é gerado sempre pelo banco (`GENERATED ALWAYS`) | A aplicação não escolhe a ordem dos itens | Uma migração |
| Definir o principal de uma lista do setor que estava sem principal (`RN-ORG-47`) gera `managersChanged`, mesmo quando `previousValue` e `newValue` ficam iguais | O FR-016 pede um item em cada troca. Desde a D17, o item diz quem era o principal antes e depois | Comparar só os identificadores em `_manager_changes` |
| O limite de 1 segundo dos nomes vale para cada fase da chamada (conexão e leitura), e não para o total | É como o `httpx` conta; o pior caso se aproxima dos 2 segundos que o `users-api` espera | Um prazo total em volta da chamada |

## D16. Travas e conflitos na gravação do histórico

**Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-14):**

- A troca dos setores do tipo e a dos cargos do setor travam as linhas com `FOR NO KEY UPDATE`, na ordem do identificador e com os retirados, no lugar de `FOR SHARE`. **Motivo:** duas trocas simultâneas com o mesmo setor ou cargo gravariam a lista anterior errada num item que não pode ser corrigido. **Como desfazer:** voltar a `with_for_update(read=True)`.
- Cada repositório só traduz em 409 ou 412 a violação da restrição que aquela recusa descreve (`integrity_errors.py`). Código repetido de setor ou cargo, que sai de uma sequência, segue como erro, e não como "nome já existe". **Motivo:** uma falha ao gravar o item do histórico não pode virar recusa falsa. **Como desfazer:** retirar a conferência da restrição.
- Os nomes dos responsáveis que saem são lidos antes da transação, por `managers_of_sectors` e `lists_of_property`. Quem só aparece dentro da transação fica sem nome. **Motivo:** nenhuma chamada a outro serviço com a linha travada (D3). **Como desfazer:** retirar a leitura, e esses nomes ficam nulos.

**Limites conhecidos:**

- Ativar e inativar cargo ainda gravam o objeto lido antes da trava: uma edição no meio pode ser desfeita, sem item no histórico. O caso já existia, e a SPEC-010 o resolve com as operações próprias dela; confira na junção das duas.
- ~~O contrato não diz quando a lista de responsáveis do setor está sem principal.~~ Resolvido pela D17.

## D17. O responsável principal no item do histórico

**Decisão (Tech Lead, 2026-12-15):** o item de `managers` grava quem era o principal antes e depois, nos campos opcionais `previousPrimaryId` e `newPrimaryId` de `HistoryChange`, com `null` quando a lista não tinha principal (`RN-ORG-47`). O aplicativo marca "(principal)" por esses campos; nos itens gravados antes deles, segue marcando o primeiro da lista. Os campos só aparecem em `managers`, e a exportação em CSV não muda.

- **Motivo:** o item não se corrige depois (ADR-058), e o primeiro da lista nem sempre é o principal: depois do encerramento automático do principal do setor, a lista fica sem ele, e o item seguinte mostraria como principal quem não era. Acrescentar campo opcional não é mão única (AGENTS.md).
- **Como desfazer:** retirar os dois campos do contrato, de `FieldChange` e do aplicativo. Os itens já gravados guardam os campos na coluna `changes`, que deixam de ser lidos; o aplicativo volta a marcar o primeiro da lista.

## D18. Cenário 4.3 da revisão no conflito

**Decisão (Tech Lead, 2026-12-15):** o cenário 4.3 do `spec.md` passa a dizer o que acontece com cada escolha, sem mudar o comportamento já entregue (D13). Ao descartar, o formulário passa a mostrar a versão atual. Ao revisar, os campos que só a outra pessoa alterou ficam com o valor dela, e no campo que os dois alteraram fica o valor de quem está editando, com o destaque e o aviso do HIST 12.25, como na D10 da SPEC-005. O envio usa o `ETag` atual. O cenário foi dividido em 4.3 (descartar) e 4.4 (revisar).

- **Motivo:** o texto anterior dizia que nada da outra pessoa é sobrescrito, o que não vale no campo alterado pelos dois: ali quem está editando decide, depois de ver o aviso.
- **Como desfazer:** voltar ao texto anterior do cenário; o código não muda.

