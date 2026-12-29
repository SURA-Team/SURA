# Modo mock (desenvolvimento sem backend)

O aplicativo possui uma camada de mocks local, assíncrona e centralizada. Com ela
habilitada, **nenhuma chamada de rede acontece**: `fetch` nunca é executado e
todos os fluxos funcionam offline.

## Como habilitar e desabilitar

O modo é controlado por uma única variável de ambiente:

```dotenv
# .env.local
EXPO_PUBLIC_USE_MOCKS=true
```

| Valor | Efeito |
| --- | --- |
| `true`, `1`, `yes`, `on` | Usa os mocks locais. `EXPO_PUBLIC_API_BASE_URL` deixa de ser obrigatória. |
| `false`, `0`, `no`, `off`, ausente | Usa a API real. `EXPO_PUBLIC_API_BASE_URL` volta a ser obrigatória e validada. |
| Qualquer outro valor | Tratado como `false`, para que um erro de digitação não desligue a integração real sem aviso. |

Trocar entre mock e API real exige **apenas** editar essa variável. Nenhum código
de tela, componente, hook ou provider precisa mudar.

Variáveis `EXPO_PUBLIC_` são embutidas no bundle durante o build. Depois de
alterar o `.env.local`, reinicie o servidor de desenvolvimento
(`npm start`) para que o novo valor seja aplicado.

### Latência artificial

```dotenv
EXPO_PUBLIC_MOCK_LATENCY_MS=250
```

Padrão de 250 ms, máximo de 10000 ms. Serve para manter os estados de loading
testáveis. Use `0` para respostas imediatas — é o valor usado pelos testes
automatizados. Valores inválidos ou negativos voltam ao padrão.

## Credenciais de teste

Todas as contas usam a senha `123456`.

| E-mail | Papel | Cenário |
| --- | --- | --- |
| `admin@sura.test` | `admin` | Login bem-sucedido. |
| `rh@sura.test` | `hr` | Login bem-sucedido. |
| `gestor@sura.test` | `manager` | Login bem-sucedido. No convite de usuário, a propriedade vem travada pelo escopo. |
| `gestor-setor@sura.test` | `manager` | Login bem-sucedido. No convite de usuário, propriedade e setor vêm travados pelo escopo. |
| `inativo@sura.test` | `employee` | Usuário sem acesso ativo (equivalente a HTTP 403). |
| `erro@sura.test` | `employee` | Erro interno (equivalente a HTTP 500). |
| `timeout@sura.test` | `employee` | Simulação de timeout (equivalente a `status: 0`, código `REQUEST_TIMEOUT`). |
| `retomada-recusada@sura.test` | `employee` | Login bem-sucedido; a renovação é recusada (HTTP 401 `AUTH_REFRESH_FAILED`). |
| `retomada-sem-resposta@sura.test` | `employee` | Login bem-sucedido; a renovação perde a resposta (`status: 0`, `REQUEST_TIMEOUT`). |
| `retomada-sem-conexao@sura.test` | `employee` | Login bem-sucedido; na primeira retomada de cada execução o aparelho parece sem conexão (`services/network/network-service.mock.js`), sem precisar de modo avião. |

O papel viaja em `user.roles`, uma lista.

O desbloqueio local é do aparelho, não da API: no modo mock a retomada continua
pedindo biometria ou PIN de verdade. Para exercitar os estados da retomada, entre
com uma das contas acima, feche o app e abra de novo.

## Cenários de erro reproduzíveis

Todos os erros são instâncias de `ApiRequestError`, com os mesmos `status` e
`code` que o cliente HTTP real produziria. O tratamento existente nas telas
(incluindo `getLoginErrorFeedback`) continua valendo sem alteração.

### `login({ email, password })`

| Entrada | Resultado |
| --- | --- |
| E-mail e senha corretos | Sessão normalizada. |
| Senha incorreta | `ApiRequestError` 401 `INVALID_CREDENTIALS`. |
| E-mail inexistente | `ApiRequestError` 401 `INVALID_CREDENTIALS` (mesma resposta da senha incorreta, para não permitir enumeração de contas). |
| `inativo@sura.test` | `ApiRequestError` 403 `ACCOUNT_INACTIVE`. |
| `erro@sura.test` | `ApiRequestError` 500 `INTERNAL_SERVER_ERROR`. |
| `timeout@sura.test` | Espera prolongada e `ApiRequestError` 0 `REQUEST_TIMEOUT`. |
| E-mail ou senha vazios | `ApiRequestError` 400 `VALIDATION_ERROR`. |

O cenário de timeout espera oito vezes a latência configurada — 2 segundos no
padrão de 250 ms — o suficiente para observar o loading sem travar os testes.

### `refreshSession({ refreshToken })`

Os refresh tokens mockados têm o formato `mock-refresh-token.<id da conta>.<geração>`;
cada renovação devolve a geração seguinte, imitando a rotação. Como na API, a
resposta não traz `user`.

| Entrada | Resultado |
| --- | --- |
| Token emitido pelo mock | Par novo de tokens. |
| Token desconhecido | `ApiRequestError` 401 `AUTH_REFRESH_FAILED`. |
| Token de `retomada-recusada@sura.test` | `ApiRequestError` 401 `AUTH_REFRESH_FAILED`. |
| Token de `retomada-sem-resposta@sura.test` | Espera prolongada e `ApiRequestError` 0 `REQUEST_TIMEOUT`. |

O mock não guarda estado entre chamadas: ele não detecta reutilização de um
refresh token já rotacionado.

### Redefinição de senha (TASK-AUTH-033)

As três operações do ADR-014 seguem o contrato de Autenticação e Acessos. O
resultado depende só do código digitado, para qualquer e-mail válido, como a
API, que não revela se a conta existe. Pela tela: "Esqueci minha senha", um
e-mail qualquer, "Digitar código" e um dos códigos abaixo.

`forgotPassword({ email })`:

| Entrada | Resultado |
| --- | --- |
| Qualquer e-mail válido | Sucesso, só com `message`, a mesma para conta existente ou não. Não traz código nem `resetToken`. |
| `erro@sura.test` | `ApiRequestError` 500 `INTERNAL_SERVER_ERROR`. |
| `limite@sura.test` | `ApiRequestError` 429 `AUTH_RATE_LIMIT_EXCEEDED`. |
| E-mail sem formato válido | `ApiRequestError` 400 `VALIDATION_ERROR`. |

`verifyPasswordCode({ email, code })` (`MOCK_PASSWORD_RESET_CODES`):

| Código | Resultado | Depois, no `resetPassword` |
| --- | --- | --- |
| `123456` | `{ resetToken, expiresIn: 600 }` | Sucesso com senha dentro da política |
| `444444` | `{ resetToken, expiresIn: 600 }` | 400 `PASSWORD_RESET_TOKEN_INVALID` |
| `555555` | `{ resetToken, expiresIn: 600 }` | 400 `PASSWORD_RESET_TOKEN_EXPIRED` |
| `666666` | `{ resetToken, expiresIn: 600 }` | 400 `PASSWORD_RESET_TOKEN_ALREADY_USED` |
| `111111` | 400 `PASSWORD_CODE_EXPIRED` | — |
| `222222` | 400 `PASSWORD_CODE_ALREADY_USED` | — |
| `333333` | 400 `PASSWORD_CODE_ATTEMPTS_EXCEEDED` | — |
| Qualquer outro com seis dígitos | 400 `PASSWORD_CODE_INVALID` | — |
| Sem exatamente seis dígitos, ou e-mail inválido | 400 `VALIDATION_ERROR` | — |

`resetPassword({ resetToken, newPassword })` recusa a nova senha fora da
política do ADR-006 (menos de 8 caracteres, mais de 72 bytes em UTF-8 ou sem
uma das quatro classes) com 400 `VALIDATION_ERROR` em `details.field:
"newPassword"`, sem repetir o valor; token vazio também volta 400
`VALIDATION_ERROR`.

O mock não guarda estado: não conta tentativas, não marca código nem token como
usados e não troca a senha de nenhuma conta, que continua entrando com `123456`.

### Propriedades (TASK-ORG-012)

O mock segue o
[contrato de Estrutura Organizacional](https://github.com/SURA-Team/docs-sura/blob/main/docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml):
mesmos formatos (`Property`, `PropertyInput`, `PropertyUpdateInput`), mesmos
códigos de erro e o mesmo controle otimista por `ETag` (ADR-017). O
`context.roles` das escritas existe só no mock, que não tem sessão; a API real
deriva as permissões do access token.

| Operação | Resultado |
| --- | --- |
| `listProperties({ page, pageSize, search, filters, sortBy, sortOrder })` | `{ items, pagination }`, ordenado pelo nome (`asc` por padrão, `desc` com `sortOrder: "desc"`) ou, com `sortBy: "createdAt"`, pela ordem de cadastro. Sem `filters.status`, só `active` e `implementation`; `status: "inactive"` devolve as inativas. A busca ignora caixa, acento e a máscara do CNPJ. Os itens não trazem `history` nem `sectors`. Página além da última devolve a última. |
| `getProperty(id)` | `{ property, etag }`, com `history`: os 5 itens mais recentes do `history-store`, qualquer que seja o papel. Inexistente: 404 `PROPERTY_NOT_FOUND`. |
| `listPropertyLinkedUsers(id, { page, pageSize, search }, { roles })` | `{ items, pagination }` com os usuários do mock vinculados à propriedade, sem os convites, por nome e com quem não tem nome por último (SPEC-018). A busca é só no nome. Na primeira página sem busca, traz `pendingInvitationsCount`. Sem `users.links.read`: 403. |
| `getPropertyFormOptions()` | `{ types, statuses, states }`, cada opção `{ label, value }`. |
| `listPropertyManagers({ query, limit })` | `{ items }` com `id`, `name`, `phone` e `email`, no máximo `limit` (padrão 8). Ignora caixa e acento; `query` vazia devolve o início da lista. |
| `createProperty(input, { roles })` | A propriedade criada, com `code` (`PRO-0001`), `collaboratorsCount: 0` e os setores do seu tipo. |
| `updateProperty(id, input, { etag, roles })` | `{ property, etag }`. Substitui os dados editáveis inteiros: o opcional omitido é apagado. |
| `inactivateProperty(id, { etag, roles })` | `{ property, etag, effects }` com `status: "inactive"`, sem responsáveis (RN-ORG-21). Cancela os convites pendentes da propriedade, que saem da lista de convites; `effects.cancelledInvitationsCount` diz quantos. |
| `getPropertyInactivationImpact(id, { roles })` | `{ blocked, code, details }`, com o mesmo `details` da recusa. Só leitura. |
| `activateProperty(id, { managers }, { etag, roles })` | `{ property, etag }` com `status: "active"` e os responsáveis escolhidos. |

Responsáveis (SPEC-013): a propriedade ativa traz `managers`, de 1 a 5, com o
principal primeiro; a resposta do mock repete o principal em `managerId` e
`managerName`, obsoletos, como o servidor, e a fachada
(`properties-service.js`) os tira, deixando só `managers` para as telas. A
inativa vem sem os três. A escrita aceita só `managers` (`{ id, primary }`);
`managerId` no corpo é recusado como campo desconhecido. Na edição, só os
responsáveis novos precisam estar em `listPropertyManagers`, e a troca da lista
muda a versão.

Cada pessoa da base simulada de responsáveis (`MOCK_PROPERTY_MANAGERS`) traz
`jobTitleName` e `linkPropertyName`, menos uma a cada sete, que fica sem vínculo;
os responsáveis, os candidatos e os responsáveis que ficam do 409 do principal
os repetem, e o 409 do último responsável traz `details.properties` (SPEC-013,
research D10 e D11).

Recusas, iguais às do contrato:

| Situação | Erro |
| --- | --- |
| Campo obrigatório ausente, inválido ou desconhecido (inclusive `photoUrl`, `code` e, na edição, `type`) | 400 `VALIDATION_ERROR`, com `details.field` |
| CNPJ com máscara (o contrato recebe só dígitos) | 400 `VALIDATION_ERROR`, `details.field: "document"` |
| Cadastro com `status: "inactive"` (RN-ORG-199) | 400 `VALIDATION_ERROR`, `details.field: "status"` |
| CNPJ de outra propriedade | 409 `PROPERTY_ALREADY_EXISTS` |
| Sem a permissão | 403 `FORBIDDEN`, com `details.requiredPermission` |
| Edição ou inativação sem `etag` | 428 `PRECONDITION_REQUIRED` |
| `etag` de uma versão anterior | 412 `PRECONDITION_FAILED` |
| Inativar com colaboradores (convites pendentes não bloqueiam, ADR-052) | 409 `PROPERTY_HAS_LINKED_USERS`, com `details.linkedUsersCount` e `details.effects.pendingInvitationsCount` |
| Inativar a já inativa | 409 `PROPERTY_ALREADY_INACTIVE` |
| Reativar a que não está inativa | 409 `PROPERTY_NOT_INACTIVE` |
| `managers` ausente ou vazio (na propriedade ativa e na reativação), com mais de 5 ou, com dois ou mais itens, sem exatamente um principal | 400 `VALIDATION_ERROR`, `details.field: "managers"` |
| `id` repetido em `managers`, ou responsável novo fora de `listPropertyManagers` | 400 `VALIDATION_ERROR`, `details.field: "managers[<posição>].id"` |
| `managers` com itens na edição da propriedade inativa | 400 `VALIDATION_ERROR`, `details.field: "managers"` |
| `managerId` no corpo (deixou de ser aceito) | 400 `VALIDATION_ERROR`, `details.field: "managerId"` |

Cenários determinísticos:

| Entrada | Resultado |
| --- | --- |
| Nome `Propriedade com erro` no cadastro ou na edição | 500 `INTERNAL_SERVER_ERROR` |
| Nome `conflito` na edição | 412 `PRECONDITION_FAILED`, como se outra pessoa tivesse salvo antes |
| `property-4` (Rede Andrade Manaus) | Inativação bloqueada por colaboradores, com os convites pendentes em `details.effects` |
| `property-10` (Rede Andrade Natal) | Um convite pendente e nenhum colaborador: a inativação conclui e cancela 1 convite |
| `property-1` (Sede Curitiba), P1 da SPEC-013 | Uma responsável, Ana Prado, a principal |
| `property-5` (Rede Andrade Belém), P2 | Carla Meneses principal e Eduarda Nogueira adicional |
| `property-21` (Rede Andrade Belo Horizonte), P5 | Cinco responsáveis: "Adicionar responsável" fica desativado |
| `property-6` (Porto Velho), PI | Inativa, sem responsáveis; as demais inativas também |
| `property-8` e `property-9` | Gabriel Assunção (R) como adicional nos dois hotéis |
| `manager-andre-bittencourt` e `manager-cassio-ferreira` (C1 e C2) | Candidatos que não respondem por nenhuma propriedade |
| `user-nao-candidato` (NC) | Recusado em `managers[<posição>].id` |

As situações ficam em `MOCK_MANAGER_CASES` (`properties-fixtures.js`).
`resetPropertiesMock()`, em `properties-service.mock.js`, volta as
propriedades ao estado das fixtures; é só para os testes automatizados.

Toda propriedade de um tipo tem exatamente os setores vigentes desse tipo, como
no ADR-017. Os iniciais estão em `sectorsOfType` (`properties-fixtures.js`), e
a lista vigente, que `replacePropertyTypeSectors` altera, em
`mocks/property-type-sectors-store.js`, lida a cada resposta pelos mocks de
propriedades, de setores e do setor na propriedade.

Os colaboradores e os convites de cada propriedade são contados dos usuários do
mock, e não do porte da equipe (`teamSize`): há propriedades ativas das fixtures
sem nenhum dos dois, como Palmas (`property-7`).

A foto segue o ADR-015. A tela envia a imagem ao mock do Serviço de Arquivos
(`uploadImage`, em `services/files/`) assim que ela é escolhida e guarda o
`fileId`, que vai como `photoFileId`. O mock recusa tipo fora de JPEG, PNG, WebP
e HEIC e tamanho acima de 10 MB com 400 `VALIDATION_ERROR`, como o `createFile`.
As propriedades devolvem `photoUrl`: para as fixtures, `mock-asset://<chave>`,
que `features/properties/property-images.js` resolve para a imagem do bundle;
para uma foto enviada na execução, a URI local. Sem `photoFileId` na edição, a
foto é removida.

### Setor na propriedade (PROP 05, 05.1 e 05.2)

`property-sectors-service.mock.js` responde no formato do contrato de
Estrutura Organizacional (SPEC-009). A equipe é gerada em
`fixtures/property-sector-fixtures.js` a partir do setor e da propriedade, e o
estado vale para a execução, por propriedade e setor.

- `getPropertySector(propertyId, sectorId)`: o `PropertySectorDetail`, com o
  `etag` da lista de responsáveis (`"v<versão>"`). Setor fora do tipo da
  propriedade: 404 `SECTOR_NOT_FOUND`; propriedade inexistente: 404
  `PROPERTY_NOT_FOUND`.
- `getPropertySectorManagers(propertyId, sectorId)`: a lista, a referência e o
  mesmo `etag`.
- `replacePropertySectorManagers(propertyId, sectorId, { managers }, { etag, roles })`:
  confere, nesta ordem, a permissão `structures.propertySectorManagers.update`
  (403), o `etag` ausente (428), a propriedade inativa (409
  `PROPERTY_ALREADY_INACTIVE`), a lista (400 com `details.field` igual a
  `managers` ou `managers[<posição>].userId`, inclusive para quem não é da
  equipe do setor) e o `etag` antigo (412). Um único item vira o principal, e a
  troca que não muda nada não gera nova versão.
- `listPropertySectorCollaborators(propertyId, sectorId, { page, pageSize, search })`:
  a equipe paginada, com busca no nome sem diferenciar maiúsculas e acentos.

Não há "Inativar" nem "Exportar dados" do setor na propriedade (DOC-068, q11 e
q15).

### Histórico da estrutura (SPEC-012)

`src/services/history/history-service.mock.js` responde no formato
`HistoryEntry` do contrato. Os itens são gerados por
`fixtures/history-fixtures.js` na primeira leitura de cada registro e ficam em
`src/services/mocks/history-store.js` enquanto o aplicativo estiver aberto.

- `listPropertyHistory`, `listSectorHistory`, `listJobTitleHistory` e
  `listPropertySectorHistory`: página do item mais recente para o mais antigo,
  com `occurredFrom`, `occurredTo` (inclusivos) e `actions`. Sem
  `structures.history.read`, que só o papel `admin` tem no mock: 403. Registro
  inexistente: 404. Período invertido ou tipo de evento desconhecido: 400.
- `exportPropertySectorHistory`: o CSV (`;` e BOM) com os mesmos filtros.

Registro cadastrado na execução tem só o item de cadastro. Das operações do
mock, só a troca de responsáveis do setor na propriedade acrescenta item.

### `getUserPermissions({ roles })`

No modo mock, as permissões são resolvidas a partir dos papéis da sessão, que
chegam por parâmetro porque o mock não tem sessão para consultar. Sem papéis,
cai no perfil comum. Com os mocks desligados, elas vêm de
`GET /auth/me/permissions`, que deriva o usuário do token
([api-contract.md](api-contract.md#permissões-efetivas), TASK-AUTH-040).
`getUserGrants({ roles })` devolve as mesmas permissões como concessões sem
escopo; os testes exercitam o escopo trocando o serviço.

| Papel | Permissões |
| --- | --- |
| `admin` | `structures.properties.read`, `.create` e `.update`; `structures.sectors.read`, `.create` e `.update`; `structures.sectorJobTitles.update`; `structures.propertyTypeSectors.update`; `structures.propertySectorManagers.update`; `structures.jobTitles.read`, `.create` e `.update`; `users.roles.read` e `.update`; `users.jobTitleRoles.update`; `users.users.read`, `.inactivate`, `.transfer` e `.reactivate`; `users.invitations.create`; `users.personalData.read`; `files.files.read` e `.create` |
| `hr` | as mesmas do `admin`, menos `users.roles.update` e `users.users.reactivate`. Em Vínculos, o RH não vê Perfis nem o perfil do cargo, que são só do papel `admin` |
| `manager` | `structures.properties.read`, `structures.sectors.read`, `users.users.read`, `users.invitations.create`, `files.files.read` |
| `employee` | `structures.properties.read`, `structures.sectors.read` |
| desconhecido | nenhuma |

`reativador`, `reativador-completo` e `leitor`, também na tabela do mock, são as
pessoas dos casos de teste da SPEC-016, e não papéis do sistema; nenhuma conta de
teste os tem. Todas têm `users.users.read`; as duas primeiras, também
`users.users.reactivate`; e só `reativador-completo`, `users.personalData.read`.

Sem `structures.properties.read`, a lista mostra "Você não tem acesso a esta
área". Sem `structures.properties.create`, o botão "Cadastrar propriedade" some
e a rota `/properties/new` mostra o aviso de ação sem permissão. Sem
`structures.properties.update`, as ações do detalhe somem, e a
rota `/properties/[id]/edit` mostra o mesmo aviso. A interface só esconde o que
não foi concedido; recusar a operação continua sendo do servidor.

### Status de uma propriedade

Os três valores válidos vivem em `src/services/properties/property-status.js`,
com os rótulos que o formulário e o card exibem:

| Valor | Rótulo |
| --- | --- |
| `active` | Ativa |
| `implementation` | Em implantação |
| `inactive` | Inativa |

O cadastro só oferece Ativa e Em implantação (RN-ORG-199). A edição não oferece
Inativa: inativar é a ação própria do detalhe (`inactivateProperty`), e a
reativar é a ação "Reativar" do detalhe da propriedade inativa
(`activateProperty`, TASK-ORG-024), que pede o responsável e devolve a
propriedade como `active`. As propriedades inativas das fixtures são Porto
Velho (`property-6`), São Luís (`property-13`), Goiânia (`property-17`), Araras
(`property-25`) e Joinville (`property-31`); o mock não volta ao estado inicial
entre testes, então cada teste que reativa usa uma delas.

### Setores (TASK-ORG-006)

`src/services/mocks/fixtures/sectors-fixtures.js` traz 21 setores, cada um com
`id`, `code` (`SET-0001`, que não vai para a tela), `name`, `type`
(`operational`, `administrative`, `support`), `collaboratorsCount` e `status`
(`active`, `inactive`).

`presence` e `propertiesCount` não ficam nas fixtures: são derivados, a cada
resposta, dos tipos de propriedade aos quais o setor está vinculado (ADR-017).
`presence` é uma lista, na ordem `hotels`, `headquarters`; `propertiesCount`
conta as propriedades das fixtures desses tipos (24 hotéis e 6 sedes).
Manutenção existe nos dois tipos; Qualidade é ativa e não está em tipo algum,
com `presence: []`; Marketing é inativo e também sem vínculo.

Os colaboradores são fixos e seguem a proporção da rede: cerca de 1600 nos
setores operacionais dos hotéis (Recepção, Governança e Copa), 200 nos setores
administrativos das sedes e poucos nos de apoio (Manutenção, Lavanderia,
Tecnologia e Operações).

- `listSectors({ page, pageSize, search, filters, sortBy, sortOrder })`: mesmo
  formato paginado e mesma ordenação de `listProperties`. Sem `filters.status`, os
  inativos ficam de fora (RN-ORG-167); `status: "inactive"` os devolve. A busca
  é pelo nome, ignorando caixa e acento; `presence` seleciona os setores cuja
  lista contém o valor. Página fora do intervalo cai na última.
- `getSectorPresenceRanking({ metric, limit })`: todos os setores **ativos**
  (ou os `limit` primeiros), do maior para o menor por `propertiesCount` (o
  padrão) ou `collaboratorsCount` (`"collaborators"`), com `max` para a escala.
  O gráfico mostra 6 linhas por vez e rola o restante. Métrica desconhecida cai
  em propriedades.
- `exportSectorsReport({ search, filters })`: o próprio arquivo, como a resposta
  `text/csv` da API: `{ bytes, contentType, fileName }`, com os setores que a
  busca e os filtros selecionam, sem paginar. Formato do ADR-018: colunas Setor,
  Tipo, Presença, Propriedades, Colaboradores e Status; `;`; UTF-8 com BOM;
  aspas duplas com duplicação interna; linhas em `\r\n`; rótulos em português
  (presença como "Hotéis, Sedes"). A tela entrega o arquivo como no modo real.
- `getPropertyTypeSectors(type)`: `{ type, sectors, etag }`, com `sectors` em
  `SectorRef`. Tipo fora de `hotel` e `headquarters`: 400 `VALIDATION_ERROR`,
  `details.field: "type"`.
- `replacePropertyTypeSectors(type, { sectorIds }, { etag, roles })`: substitui
  a lista completa, de uma vez, e devolve `{ type, sectors, etag }` com a versão
  seguinte. Repetidos contam uma vez.

Recusas de `replacePropertyTypeSectors`, iguais às do contrato, sem aplicar
nada:

| Situação | Erro |
| --- | --- |
| Sem `structures.propertyTypeSectors.update` | 403 `FORBIDDEN`, com `details.requiredPermission` |
| Sem `etag` | 428 `PRECONDITION_REQUIRED` |
| `etag` de uma versão anterior (outra substituição antes) | 412 `PRECONDITION_FAILED` |
| `sectorIds` ausente, com item que não é texto ou com id inexistente | 400 `VALIDATION_ERROR`, `details.field: "sectorIds"` |
| Retirar setor com colaboradores em alguma propriedade do tipo (só o setor que já estava no tipo nas fixtures; o incluído durante a execução não tem usuários nas propriedades do tipo e é retirado) | 409 `SECTOR_HAS_LINKED_USERS`, com `details.sectors[].properties[]` (`id`, `name`, `linkedUsersCount`, `effects.pendingInvitationsCount`) e o total de convites da operação em `details.effects` |
| Retirar setor só com convites pendentes (`MOCK_SECTOR_PENDING_INVITATIONS`) | Grava a retirada e cancela os convites: eles não impedem (ADR-052) |
| Retirar Jurídico da Sede (`MOCK_TYPE_SECTORS_UNAVAILABLE`) | 503 `SERVICE_UNAVAILABLE`, como o Serviço de Usuários fora do ar, já na consulta prévia |

Só setores com zero colaboradores (Qualidade e Marketing) podem ser retirados de
um tipo; para exercitar a retirada, inclua Qualidade e depois a retire. Incluída
em Hotéis, a retirada cancela os 2 convites dela (ADR-052).

`replacePropertyTypeSectors` devolve também `effects`, com os convites cancelados
dos setores retirados; a substituição que só acrescenta devolve zero.
`getPropertyTypeSectorsRemovalImpact(type, { sectorIds }, { roles })` é a consulta
prévia: `{ blocked, code, details }`, com o mesmo `details` da recusa. `sectorIds`
são os setores que sairiam; fora de 1 a 100, ou com setor que não está no tipo,
400 `VALIDATION_ERROR` com `details.field: "sectorId"`.

| Entrada | Resultado |
| --- | --- |
| Busca `erro` em `exportSectorsReport` | 500 `INTERNAL_SERVER_ERROR` |
| Incluir Qualidade no tipo Sede (`MOCK_TYPE_SECTORS_CONFLICT`) | 412 `PRECONDITION_FAILED`, como se outra pessoa tivesse incluído Qualidade antes; a lista recarregada já a traz, e a nova tentativa passa |

#### Cadastro, edição e inativação de setor (TASK-ORG-013)

Os setores vigentes ficam em `src/services/mocks/sectors-store.js`: os das
fixtures mais os cadastrados e editados na execução, com a versão que vira o
`ETag`. Os mocks de setores, de propriedades e do setor na propriedade leem
daqui.

- `getSectorFormOptions()`: `{ types }` com os três tipos.
- `getSector(id)`: `{ sector, etag }`, ativo ou inativo.
- `createSector({ name, type }, { roles })`: nasce ativo, com `presence: []`,
  contagens em zero, `code` sequencial e `jobTitles` resolvidos. `jobTitleIds`
  é aceito e validado, mas a tela não o envia.
- `updateSector(id, { name, type }, { etag, roles })` e
  `inactivateSector(id, { etag, roles })`: com `If-Match`, devolvem
  `{ sector, etag }` com a versão seguinte. A inativação devolve também
  `effects`, cancela os convites pendentes do setor e esvazia a lista de cargos
  dele; os cargos continuam ativos e nos demais setores (ADR-052).
- `getSectorInactivationImpact(id, { roles })`: consulta prévia da inativação,
  `{ blocked, code, details }`, com o mesmo `details` da recusa.

| Situação | Erro |
| --- | --- |
| Sem `structures.sectors.create` (cadastro) ou `structures.sectors.update` (edição e inativação) | 403 `FORBIDDEN` |
| Setor inexistente | 404 `SECTOR_NOT_FOUND` |
| Nome vazio, tipo fora dos três ou campo desconhecido | 400 `VALIDATION_ERROR`, com `details.field` |
| Nome de outro setor, sem diferenciar maiúsculas e acentos | 409 `SECTOR_ALREADY_EXISTS` |
| Sem `etag` / `etag` de versão anterior | 428 `PRECONDITION_REQUIRED` / 412 `PRECONDITION_FAILED` |
| Inativar setor já inativo | 409 `SECTOR_ALREADY_INACTIVE` |
| Reativar setor ativo (`activateSector`, TASK-ORG-024; Marketing é o inativo das fixtures) | 409 `SECTOR_ALREADY_ACTIVE` |
| Inativar setor vinculado a tipo de propriedade (colaboradores e convites não bloqueiam, ADR-052) | 409 `SECTOR_HAS_LINKED_USERS`, com `details.propertyTypes` e, em `details.effects`, `pendingInvitationsCount` e `removedJobTitlesCount` |

| Entrada | Resultado |
| --- | --- |
| Nome `erro` no cadastro ou na edição | 500 `INTERNAL_SERVER_ERROR` |
| Nome `conflito` na edição (`MOCK_SECTOR_CONFLICT_NAME`) | 412, como se outra pessoa tivesse salvo antes |
| Inativar Qualidade | Passa e cancela 2 convites: é o único setor ativo sem tipo de propriedade |
| Inativar Recepção | 409 pelo tipo Hotéis, com 3 convites em `details.effects` |

Os convites pendentes por setor e propriedade ficam em
`MOCK_SECTOR_PENDING_INVITATIONS` e são sintéticos, como os colaboradores do
setor: não aparecem na lista de convites de Usuários. O convite cancelado não é
contado de novo na mesma execução.

#### Cargos do setor (TASK-ORG-013)

`src/services/mocks/sector-job-titles-store.js` guarda a lista de cargos de cada
setor e sua versão, a partir dos setores que as fixtures de cargos indicam. Um
mesmo cargo pode estar em vários setores (RN-ORG-201). O detalhe do setor mostra
a lista só para leitura; a alteração fica em Vínculos → Setores (TASK-ORG-018).

- `getSectorJobTitles(id)`: `{ sectorId, jobTitles, etag }`, cada cargo com
  `collaboratorsCount`, contado nos usuários do mock.
- `listSectorPropertyManagement(id, { page, pageSize, search, filters })`: as
  propriedades dos tipos do setor, com o responsável principal e a equipe do
  mock do setor na propriedade.
- Com `setMockUsersServiceAvailable(false)`, os números de colaboradores vêm
  `null`, e os nomes dos responsáveis, ausentes (SPEC-011).
- `replaceSectorJobTitles(id, { jobTitleIds }, { etag, roles })`: substitui a
  lista completa, de uma vez. Repetidos contam uma vez. Devolve também `effects`,
  com os convites cancelados dos cargos retirados.
- `getSectorJobTitlesRemovalImpact(id, { jobTitleIds }, { roles })`: consulta
  prévia da retirada, `{ blocked, code, details }`, com o mesmo `details` da
  recusa. `jobTitleIds` são os cargos que sairiam; fora de 1 a 100, ou com cargo
  que não está na lista, 400 `VALIDATION_ERROR` com `details.field: "jobTitleId"`.

| Situação | Erro |
| --- | --- |
| Sem `structures.sectorJobTitles.update` | 403 `FORBIDDEN` |
| Sem `etag` / `etag` desatualizado | 428 / 412 |
| Setor inativo | 409 `SECTOR_ALREADY_INACTIVE` |
| Cargo inexistente, ou inativo que ainda não estava na lista | 400 `VALIDATION_ERROR`, `details.field: "jobTitleIds"` |
| Retirar, de setor com colaboradores, cargo com ocupantes (`MOCK_JOB_TITLE_LINKED_USERS`); convites não bloqueiam (ADR-052) | 409 `JOB_TITLE_HAS_LINKED_USERS`, com `details.jobTitles[]` (`id`, `name`, `linkedUsersCount`, `effects.pendingInvitationsCount`) e o total de convites da operação em `details.effects` |
| Retirar Auxiliar de Copa da Copa (`MOCK_SECTOR_JOB_TITLES_UNAVAILABLE`) | 503 `SERVICE_UNAVAILABLE`, já na consulta prévia |

A lista gravada vale para o filtro `sectorType` de `listJobTitles`.

Para ver a retirada bloqueada em Vínculos → Setores, desmarque Recepcionista na
Recepção; desmarcar só Concierge conclui e cancela 1 convite. Para ver o conflito (412), grave a lista de outro
aparelho, ou pelo serviço, com a tela aberta.

### Cargos (TASK-ORG-006 e TASK-ORG-013)

`fixtures/job-titles-fixtures.js` traz 13 cargos no formato `JobTitle` (`id`,
`code`, `name`, `description`, `parentJobTitleId`, `status`), um deles inativo,
e, só no mock, os setores que listam cada cargo no início da execução, ponto de
partida da lista de cargos de cada setor. Os cargos vigentes, com os
cadastrados e editados na execução, ficam em
`src/services/mocks/job-titles-store.js`.

`listJobTitles({ page, pageSize, search, status, sectorType, descendantOf, sortBy, sortOrder }, { roles })`
devolve `{ items, pagination }` ordenado pelo nome ou, com `sortBy: "createdAt"`,
pela ordem de cadastro. Sem `status`, os inativos ficam de fora; `search` procura
trecho do nome, ignorando caixa e acento; `descendantOf` devolve os cargos
inferiores na árvore, e página vazia para cargo inexistente.

| Situação | Erro |
| --- | --- |
| Sem `structures.jobTitles.read` | 403 `FORBIDDEN` |
| `pageSize` fora de 1 a 100 ou `status` desconhecido | 400 `VALIDATION_ERROR`, com `details.field` |
| Busca `erro` | 500 `INTERNAL_SERVER_ERROR` |

`getJobTitle(id, { roles })`, `createJobTitle(input, { roles })`,
`updateJobTitle(id, input, { roles })`, `inactivateJobTitle(id, { roles })` e
`activateJobTitle(id, { roles })` seguem o contrato, sem `If-Match` (TASK-DOC-042). O cadastro nasce ativo, com
`code` sequencial; a edição substitui nome e descrição e mantém o cargo
superior. O `parentJobTitleId` no corpo é recusado como campo desconhecido,
como no contrato. Reativar um cargo ativo volta 409 `JOB_TITLE_ALREADY_ACTIVE`;
Auditor Noturno é o cargo inativo das fixtures (TASK-ORG-024).

`updateJobTitleParent(id, { parentJobTitleId }, { roles })` muda só o cargo
superior (ADR-030); `null` põe o cargo no topo. Exige
`structures.jobTitles.update`. O próprio cargo, um cargo inexistente ou um
cargo inativo, como Auditor Noturno, voltam 400 `VALIDATION_ERROR` com
`details.field: "parentJobTitleId"`; um cargo abaixo deste na árvore volta 409
`JOB_TITLE_HIERARCHY_CYCLE` (por exemplo, Recepcionista como superior do Gerente
Geral).

| Situação | Erro |
| --- | --- |
| Sem `structures.jobTitles.read`, `.create` ou `.update` | 403 `FORBIDDEN` |
| Cargo inexistente | 404 `JOB_TITLE_NOT_FOUND` |
| Nome vazio ou campo desconhecido (inclusive `sectorId` e `parentJobTitleId`) | 400 `VALIDATION_ERROR`, com `details.field` |
| Nome de outro cargo, sem diferenciar maiúsculas e acentos | 409 `JOB_TITLE_ALREADY_EXISTS` |
| Inativar cargo já inativo | 409 `JOB_TITLE_ALREADY_INACTIVE` |
| Inativar Recepcionista ou Camareira (ocupantes) | 409 `JOB_TITLE_HAS_LINKED_USERS`, com `details.linkedUsersCount` e, em `details.effects`, `pendingInvitationsCount` e `subordinatesCount` |
| Nome `erro` no cadastro ou na edição | 500 `INTERNAL_SERVER_ERROR` |

Analista de Suporte, Analista Financeiro e Agente de Reservas, por exemplo, podem
ser inativados. Convites pendentes e cargos inferiores não bloqueiam (ADR-052):
inativar Concierge cancela 1 convite, e inativar Gerente de Recepção ou Gerente
Geral passa os cargos diretamente abaixo, ativos e inativos, ao superior do cargo
inativado, ou ao topo. `inactivateJobTitle` devolve o cargo com o campo
`effects`. `getJobTitleInactivationImpact(id, { roles })` é a consulta prévia,
`{ blocked, code, details }`, com o mesmo `details` da recusa.

#### Perfis do cargo (TASK-ORG-013)

`src/services/job-title-roles/` segue `listRoles`, `getJobTitleRoles` e
`replaceJobTitleRoles` do contrato de Usuários (ADR-030), com a API e o mock.
`fixtures/roles-fixtures.js` traz seis perfis: o `admin`, protegido, e cinco de
exemplo (Colaborador, Gerente de hotel, Governança, Recepção e Recursos
Humanos), cada um com permissões iniciais (`MOCK_ROLES` e
`seedPermissionsOf`), e os perfis iniciais dos cargos das fixtures
(`MOCK_JOB_TITLE_ROLE_SEEDS`). Agente de Reservas começa sem perfil, como um
cargo cuja segunda etapa do cadastro falhou. Os perfis de cada cargo e as
permissões de cada perfil gravados na execução ficam só em memória
(`src/services/mocks/roles-store.js`); cargo sem perfil devolve lista vazia.

| Situação | Erro |
| --- | --- |
| Sem `users.roles.read` (listar e consultar) ou `users.jobTitleRoles.update` (gravar) | 403 `FORBIDDEN` |
| Cargo inexistente ou inativo | 400 `VALIDATION_ERROR`, `details.field: "jobTitleId"` |
| Lista vazia ou perfil inexistente | 400 `VALIDATION_ERROR`, `details.field: "roles"` |
| Lista com o `admin` | 409 `ROLE_IS_PROTECTED` |
| Cargo de nome `Falha nos perfis` (`MOCK_JOB_TITLE_ROLES_FAILURE_NAME`) | 503 `SERVICE_UNAVAILABLE`, sem gravar: cadastrar esse cargo pela tela mostra "Perfis não gravados" |

#### Permissões do perfil (TASK-ORG-018)

`getRole(code, { roles })`, `listPermissions({ service }, { roles })` e
`replaceRolePermissions(code, { permissions }, { roles })` seguem o contrato de
Usuários (ADR-007 e ADR-030). O catálogo (`MOCK_PERMISSION_CATALOG`) tem as
permissões que o app conhece e mais `auth.audit.read`, cada uma com a descrição
e os escopos aceitos (`allowedScopes`). O `admin` vem com `protected: true` e
sem permissões listadas.

| Situação | Erro |
| --- | --- |
| Sem `users.roles.read` (consultar) ou `users.roles.update` (gravar) | 403 `FORBIDDEN` |
| Perfil inexistente | 404 `ROLE_NOT_FOUND` |
| Código fora do catálogo, repetido, `users.adminRole.assign` ou escopo não aceito | 400 `VALIDATION_ERROR`, com o código em `details.field` |
| Permissões do `admin` | 409 `ROLE_IS_PROTECTED` |
| Perfil Governança (`MOCK_ROLE_PERMISSIONS_FAILURE_CODE`) | 503 `SERVICE_UNAVAILABLE`, sem gravar, como a Auth API indisponível |

### Usuários (TASK-USER-008)

`src/services/users/users-service.js` segue as operações do contrato de Usuários
do `docs-sura` (`listUsers`, `getUser`, `inactivateUser`, `inviteUser`,
`listInvitations`, `resendInvitation` e `cancelInvitation`), com o contexto de
quem pergunta (`{ roles, userId }`) no segundo argumento. A fachada escolhe
entre a API (`users-service.api.js`) e o mock, como as demais.

As três operações de opções seguem o contrato de Usuários desde a SPEC-019. No
mock, elas montam a resposta no formato do contrato (`StructureOptions` e
`TransferOptions`) e passam pelo adaptador `services/users/structure-options.js`,
o mesmo que o modo real usa, com uma chamada por tela (veja
[api-contract.md](api-contract.md#usuários)):

- `getInvitationOptions(context)`: o que o escopo trava, em `scope`, e as
  propriedades, setores e cargos ativos no alcance. Com escopo, só os cargos
  inferiores ao da conta (ADR-030).
- `getUserFilterOptions(context)`: propriedades, setores e cargos dos filtros da
  lista, no alcance da conta, com todos os cargos do setor, e a árvore (`tree`).
  Sem `context`, nada é cortado.
- `getTransferOptions(userId, context)`: os destinos da transferência, cortados
  como no convite, e `current`, o vínculo oficial do usuário (TASK-USER-018,
  SPEC-019); exige `users.users.transfer`, devolve 404 para usuário que não
  existe e 409 para inativo ou em situação que não se transfere.
- `reactivateUser(id, { officialLink }, idempotencyKey, context)` e
  `getReactivationOptions(context)` (SPEC-016): exigem `users.users.reactivate`, que,
  entre as contas de teste, só a do administrador tem. O reativado entra com `MOCK_TEMPORARY_PASSWORD` e
  troca a senha; quem foi inativado antes de concluir o autocadastro o conclui em
  seguida.

O escopo de cada conta de teste está em `MOCK_INVITATION_SCOPES`, o cargo dela
em `MOCK_SCOPE_JOB_TITLE_IDS` e o superior de cada cargo em
`MOCK_JOB_TITLE_PARENT_IDS`.

Os dados ficam em `fixtures/users-fixtures.js`: cerca de 30 usuários ligados às
propriedades e setores das outras fixtures, convites e um cadastro pendente.
Na inativação e na transferência, o mock consulta e aplica o efeito sobre os
responsáveis da propriedade no mock de propriedades, como o Serviço de Usuários
faz com as operações internas de Estrutura Organizacional (SPEC-013). O usuário
é ligado às responsabilidades pelo nome. Os
convites são datados a partir do início da execução, então "pendente" está
sempre dentro do prazo e "expirado" sempre fora dele.

| Cenário | Como reproduzir | Resultado |
| --- | --- | --- |
| Inativos só com filtro | Lista sem filtro de situação | Só os inativos não aparecem; convites cancelados e bloqueados aparecem |
| Busca por e-mail | Buscar `carlos.menezes@` com `gestor@sura.test` e com `admin@sura.test` | Sem `users.personalData.read`, só o nome é considerado e nada aparece (ADR-055); com ela, Carlos Menezes |
| Administrador único | `listUsers` com `filters.role: "admin"` e `status: "active"` (aviso no topo de Vínculos para a conta `admin`) | `totalItems` 1: só Marina Souza tem o `admin` (`MOCK_ADMIN_USER_EMAILS`); os demais perfis não têm usuários no mock |
| Dados pessoais restritos | Lista e detalhe com `gestor@sura.test` | CPF, e-mail e telefone vêm mascarados (`maskedCpf`, `maskedEmail` e `maskedPhone`), e o endereço não vem; no próprio cadastro, vem tudo |
| Último responsável | Inativar **Ana Prado**, ou transferi-la para outra propriedade | 409 `USER_IS_LAST_PROPERTY_MANAGER`, com `details.propertyIds`; nada muda |
| Principal com outros responsáveis | Inativar **Carla Meneses**, ou transferi-la para outra propriedade, sem `primaryManagers` | 409 `USER_IS_PRIMARY_PROPERTY_MANAGER`, com `details.properties` (`propertyId`, `propertyName` e `remainingManagers`); nada muda. Com `primaryManagers` de um dos que ficam, conclui e troca o principal |
| `primaryManagers` inválido | Propriedade em que a pessoa não é a principal, propriedade repetida ou alguém que não fica | 400 `VALIDATION_ERROR`, `details.field: "primaryManagers"` |
| Responsável adicional | Inativar **Eduarda Nogueira** | Concluída; ela deixa de responder pela Rede Andrade Belém |
| Destino com 5 responsáveis | Transferir **Eduarda Nogueira** para a Rede Andrade Belo Horizonte | Concluída, com `warnings` `PROPERTY_MANAGERS_LIMIT_REACHED`; ela sai da Rede Andrade Belém e não entra no destino |
| Responsável por outras propriedades | Transferir **Gabriel Assunção** | Os dois hotéis continuam com ele (FR-014) |
| Inativação indisponível | Inativar **Paulo Indisponível** | 503 `SERVICE_UNAVAILABLE`; o usuário continua ativo |
| Motivo ausente | Inativar sem motivo | 400 `VALIDATION_ERROR`, `details.field: "reason"` |
| Transferência | Transferir **Marina Souza** para outra propriedade, ou **Ana Prado** para outro setor da Sede Curitiba (admin ou RH) | O vínculo oficial muda na hora; o resumo do setor da propriedade não muda, porque as contagens de colaboradores do mock são sintéticas. `transferUser` devolve `{ user, warnings }` |
| Troca de cargo sem perfis | `transferUser` com cargo novo e `roles: []` | 409 `USER_WITHOUT_ROLES`, exceto para Marina Souza (`MOCK_ADMIN_USER_EMAILS`) |
| Reativação | Reativar **Fábio Siqueira** ou **Gil Moraes** (admin) | 200, com o vínculo novo; a mesma chave devolve a mesma resposta, e com outro vínculo, 409 `IDEMPOTENCY_KEY_REUSED` |
| Reativação com o cadastro pendente | Inativar `debora.campos@gmail.com` e reativar (admin) | 200, com `status` `registration_pending` e sem `name`; depois da troca da senha temporária, o autocadastro |
| Reativação recusada | Reativar quem não está inativo; sem `users.users.reactivate`; com propriedade, setor ou cargo ausente ou fora da estrutura (só chamando o serviço) | 409 `USER_INVALID_STATE`; 403 `FORBIDDEN`; 400 `VALIDATION_ERROR`, com o campo em `details.field`, sem o prefixo `officialLink.`. Nada muda |
| Reativação indisponível | Reativar **Hugo Indisponível** | 503 `SERVICE_UNAVAILABLE` na primeira tentativa de cada execução; a repetição conclui |
| Cargo sem perfil | Reativar ou convidar com o cargo **Sem perfil**, do setor Governança | 409 `JOB_TITLE_WITHOUT_ROLES`; nada muda |
| Destino igual | `transferUser` com a propriedade, o setor e o cargo atuais | 409 `TRANSFER_SAME_DESTINATION` (a tela desabilita "Transferir" antes) |
| Transferência indisponível | Transferir **Paulo Indisponível** | 503 `SERVICE_UNAVAILABLE`; o vínculo continua o mesmo |
| Fora do alcance | Transferir **Patrícia Alves**, da Sede São Paulo (`MOCK_TRANSFER_OUT_OF_REACH_EMAIL`) | 403 `FORBIDDEN`, sempre |
| Vínculo mudou | `transferUser` com `expectedLink` diferente do vínculo atual | 409 `USER_LINK_CHANGED`; incompleto ou com campo desconhecido, 400 `VALIDATION_ERROR` em `expectedLink` |
| Transferência em lote | `/properties/property-4/collaborators` (Rede Andrade Manaus), com `admin@sura.test` | Seis colaboradores, um sem nome, e o bloco de convites. Para a Rede Andrade Belém, todos vão. Para uma sede, quem é da Recepção é recusado, porque o setor não existe lá |
| E-mail já usado | Convidar `carlos.menezes@redeandrade.com.br` ou `debora.campos@gmail.com` | 409 `USER_EMAIL_ALREADY_IN_USE` |
| Convite pendente | Convidar `ana.lima@gmail.com` | 409 `USER_INVITATION_ALREADY_PENDING` |
| Usuário inativo | Convidar `joao.pereira@redeandrade.com.br` | 409 `USER_EMAIL_BELONGS_TO_INACTIVE_USER`; com `admin@sura.test`, "Reativar usuário" aparece e abre o detalhe dele; com as demais contas, só o aviso |
| Convite cancelado | Convidar `convite.cancelado@gmail.com` | Aceito: o registro volta a `invited` |
| Cargo sem perfil | Convidar um e-mail que comece com `sem-perfil` | 409 `JOB_TITLE_WITHOUT_ROLES`; o campo Cargo mostra a recusa e os dados ficam no formulário |
| Falha no envio | Convidar um e-mail que comece com `falha-envio` | 503 na primeira tentativa de cada e-mail na execução; a repetição é aceita sem duplicar |
| Fora do escopo | Convidar para outra propriedade com `gestor@sura.test` (só chamando o serviço: a tela trava o campo) | 403 `FORBIDDEN` |
| Reenvio indisponível | Reenviar `reenvio.falha@gmail.com` (admin) | 503; o convite continua na lista |
| Cancelamento indisponível | Cancelar `cancelamento.falha@gmail.com` (admin) | 503; o convite continua na lista |
| Convidado já trocou a senha | Reenviar ou cancelar `ja.aceito@gmail.com` (admin) | 409 `USER_INVALID_STATE`; o convite sai da lista |

Cada conta vê só os convites que ela mesma enviou: `gestor@sura.test` tem três
(dois pendentes e um expirado) e `admin@sura.test` tem os dos cenários acima.

### Primeiro acesso: senha temporária, nova senha e autocadastro

Todo convite do mock tem a mesma senha temporária, `Convite@2026`
(`MOCK_TEMPORARY_PASSWORD`). Ela vale para quem está na situação `invited`,
inclusive quem foi convidado pela tela de convite na execução atual.

| Conta | Senha | Resultado |
| --- | --- | --- |
| `primeiro.acesso@gmail.com` | `Convite@2026` | Sessão restrita (`passwordChangeRequired: true`): abre "Crie uma nova senha" e, depois, o autocadastro |
| `falha-cadastro@gmail.com` | `Convite@2026` | Mesmo fluxo; concluir o autocadastro falha na primeira tentativa (503) e passa na repetição |
| `carlos.rocha@gmail.com` (convite expirado) | `Convite@2026` | 401 `AUTH_TEMPORARY_PASSWORD_EXPIRED`, com a mensagem de senha vencida |
| `debora.campos@gmail.com` (cadastro pendente) | `123456` | Entra direto no autocadastro, como quem fechou o app no meio |
| Quem já trocou a senha nesta execução | a nova senha | A temporária deixa de valer; com o cadastro pendente, volta ao autocadastro |

`changePassword({ accessToken, currentPassword, newPassword })` recusa a nova
senha igual à atual (`RN-AUTH-40`) ou fora da política com
`VALIDATION_ERROR` em `newPassword`. Senhas trocadas ficam só na memória da
execução.

No autocadastro:

| Cenário | Como reproduzir | Resultado |
| --- | --- | --- |
| CEP encontrado | `80010-000`, `01310-100` ou `69005-000` | Estado, cidade, logradouro e bairro preenchidos e travados |
| CEP de cidade com CEP único | `85960-000` | Só estado e cidade preenchidos e travados; logradouro e bairro livres |
| Consulta de CEP indisponível | `99999-503` | 503 `SERVICE_UNAVAILABLE`, como o Serviço de Usuários fora do ar: texto do USR 17.10 e preenchimento manual liberado |
| CEP não encontrado | Qualquer outro CEP com 8 dígitos | `ADDRESS_NOT_FOUND`: preenchimento manual liberado |
| CPF já usado | CPF de um usuário que já concluiu o cadastro nesta execução | 409 `USER_CPF_ALREADY_IN_USE` |
| Muitas tentativas com CPF já usado | 5 recusas por CPF já usado do mesmo usuário em 24 horas | A partir da 6ª chamada, 429 `USER_CPF_ATTEMPTS_EXCEEDED`, com `retryAfterSeconds` até 24 horas depois da primeira recusa, mesmo com CPF livre (ADR-057) |
| Vários campos inválidos | Corpo com mais de um campo fora da regra | 400 `VALIDATION_ERROR` com `details.fields`, todos os recusados na ordem do corpo, como o servidor (SPEC-017) |
| Foto recusada | Arquivo cujo nome contém "recusad" | A verificação devolve `rejected`; concluir o cadastro citando essa foto responde 400 só em `photoFileId`, depois das demais verificações, e a etapa Perfil mostra a foto recusada (USR 17.16) |
| Foto recusada depois do cadastro | Arquivo cujo nome contém "recusa-depois" | O cadastro é concluído; depois, o perfil traz `photoStatus: rejected` e o app abre o aviso "Sua foto foi recusada" (USR 17.21) |
| Tipo de foto não aceito | Imagem que não seja JPEG, PNG, WebP ou HEIC | O app recusa na escolha, no estado do USR 17.14; o envio também responde 400 em `contentType`, como a API |
| Foto ainda em verificação | Arquivo cujo nome contém "em-verificacao" | O cadastro é concluído, e o perfil traz `photoStatus: verifying` |
| Falha ao enviar a foto | Arquivo cujo nome contém "falha-envio" | O primeiro envio de cada nome responde 503; a repetição é aceita (USR 17.19 e 17.24) |

O perfil de `admin@sura.test`, `gestor@sura.test` e `rh@sura.test`, que não estão na
lista de usuários, traz o nome que o Chat simulado usa. O das outras contas de teste vem
sem nome, e o menu mostra "Usuário".

A primeira consulta de perfil (`getMyProfile`) depois da troca de senha passa o
convidado a `registration_pending`, como no ADR-026. Com foto, o perfil traz
`photoStatus`: `rejected` para as fotos recusadas do mock, `verifying` para as
que não saem da verificação e `approved` para as demais. `updateMyProfile` só troca ou remove a foto e exige `active`.

### Arquivos

O mock segue o [contrato de Arquivos](https://github.com/SURA-Team/docs-sura/blob/main/docs/04-contratos/openapi/arquivos.openapi.yaml)
e serve às telas da
[TASK-ARQ-005](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/frontend/task-arq-005-telas-de-arquivos.md).
`src/services/mocks/fixtures/files-fixtures.js` traz 18 imagens liberadas, dois
documentos liberados ("Manual do colaborador", em PDF, e "Escala de dezembro",
em XLSX), dois arquivos de cenário que aparecem na busca e dois que só abrem
pelo endereço direto. As imagens servidas são as fotos locais das propriedades,
e o PDF é `assets/mocks/manual-do-colaborador.pdf`, de 3 páginas.

Permissões por papel, só no mock (o contrato ainda não tem matriz):

| Conta | `files.files.read` | `files.files.create` |
| --- | --- | --- |
| `admin@sura.test` e `rh@sura.test` | Sim | Sim |
| `gestor@sura.test` | Sim | Não: o envio mostra "Sem permissão para enviar" |
| Demais contas | Não: a lista mostra "Você não tem acesso aos arquivos" e o menu esconde Arquivos | Não |

| Cenário | Como reproduzir | Resultado |
| --- | --- | --- |
| Erro de carregamento da lista | Buscar `falha` | HTTP 503 |
| Período inválido | `uploadedFrom` igual ou posterior a `uploadedTo` | HTTP 400 `VALIDATION_ERROR` |
| Liberação | Enviar uma imagem ou um documento qualquer | `quarantined` e, depois de 20 vezes a latência (5 s no padrão) contadas da confirmação (`completeFileUpload`), `released`; o arquivo passa a aparecer na busca. Sem a confirmação, a contingência verifica depois de 40 vezes a latência (10 s no padrão) contadas da chegada do conteúdo |
| Andamento do envio | Enviar um arquivo qualquer | `onProgress` em 4 passos até o tamanho total |
| Recusa na verificação | Nome do arquivo com `recusad` | `removed` depois do mesmo intervalo |
| Falha no envio do conteúdo | Nome do arquivo com `falha-envio` | `NETWORK_ERROR` depois da metade do andamento; a nova tentativa reaproveita o registro |
| Tipo ou tamanho recusado | Escolher um tipo fora da política da finalidade (`MOCK_UPLOAD_POLICY`), ou acima do limite do tipo | O app recusa antes de enviar; o mock também responde `VALIDATION_ERROR` em `contentType` ou `sizeBytes` |
| Acesso expirado | Abrir "Teste – acesso que expira em 30 s" | O acesso de leitura vale 30 s, em vez dos 15 minutos do ADR-015 |
| Falha ao carregar a pré-visualização | Abrir "Teste – falha ao carregar" | HTTP 503 em `getFilePreviewUrl` |
| Em verificação | Abrir `/files/file-em-verificacao` | `getFilePreviewUrl` responde 409 `FILE_IN_QUARANTINE` |
| Arquivo indisponível | Abrir `/files/file-removido` ou um identificador inexistente | HTTP 404 `FILE_NOT_FOUND` |
| Pré-visualização de PDF (SPEC-001) | Abrir "Manual do colaborador" | O PDF de exemplo é baixado para a memória e aberto no visualizador local |
| Prévia indisponível (SPEC-001) | Abrir "Escala de dezembro" | Tipo sem pré-visualização: a tela mostra só as informações, sem pedir URL de leitura |
| Responsável pelo envio (SPEC-001) | Abrir o filtro da lista | `getFileUploaderOptions` devolve quem enviou arquivos liberados da biblioteca, do envio mais recente para o mais antigo; o app as mostra em ordem alfabética |
| URLs em lote (SPEC-001) | `getFileReadUrls` com até 100 identificadores | Só os liberados que a pessoa pode ler. A foto de perfil vai a qualquer pessoa autenticada; o mock não guarda o vínculo de perfil e trata toda foto liberada como vigente |

A política do mock (`MOCK_UPLOAD_POLICY`) aceita imagens em todas as
finalidades, documentos na biblioteca (`general`) e no Chat, e áudio só no
Chat. O anexo do Chat exige `files.chatAttachments.create`, que no mock só o
administrador tem (ADR-054, item 4: nenhum perfil a recebe automaticamente
além do `admin`); as demais finalidades, `files.files.create`.

A busca devolve só arquivos `released` da biblioteca (`purpose: general`):
removidos, fotos de perfil e de propriedade e anexos do Chat nunca aparecem, como no contrato, e os em verificação também ficam de fora enquanto a
pendência da TASK-ARQ-004 não for decidida. O nome do responsável pelo envio
(`uploadedByName`, em `getFile` e `searchFiles`) sai de `MOCK_FILE_UPLOADERS`; no
contrato ele é resolvido pelo Serviço de Usuários e pode não vir, e então a tela
mostra só a data.
Os arquivos da base inicial têm `sizeBytes` de 2,4 MB, e os enviados guardam o
tamanho informado no `createFile`.
O `createFile` aceita o `uploadBatchId` opcional (SPEC-040): valor que não é
texto, ou texto vazio, recebe 400 `VALIDATION_ERROR` com `details.field =
uploadBatchId`. O mock o guarda à parte, sem devolvê-lo nas respostas;
`getMockUploadBatchId(fileId)` o mostra aos testes. O mock de Arquivos não cria
avisos na central.

#### Pastas (SPEC-002)

`src/services/files/folders-service.mock.js` serve as 15 operações de pasta do
[contrato de Arquivos](../../../docs/04-contratos/openapi/arquivos.openapi.yaml)
e o `folderId` de `searchFiles` e `createFile`, com o acesso do
[ADR-054](../../../docs/02-arquitetura/adrs/ADR-054-modelo-de-acesso-as-pastas-de-arquivos.md)
calculado no próprio mock. Os dados ficam em
`src/services/mocks/fixtures/folders-fixtures.js`: 9 pastas na Sede (Financeiro e
RH) e no Hotel Batel, 6 concessões (uma individual já vencida) e 6 PDFs dentro
das pastas, somados aos arquivos da biblioteca.

Cada conta faz um papel no acesso às pastas:

| Conta | Papel no mock | O que dá para ver |
| --- | --- | --- |
| `rh@sura.test` | Responsável pelo Financeiro da Sede | Cria pastas na raiz, gere o acesso de Contratos, Fiscal e "Pasta vazia" e dá acesso por pessoa |
| `gestor@sura.test` | Responsável pelo Hotel Batel | Gere o acesso das pastas do Batel; nas do Financeiro, vê "Quem pode acessar" só para leitura (ARQ 02.21). Sem `files.files.create`, não cria, renomeia nem exclui pasta (ARQ 02.15) |
| `gestor-setor@sura.test` | Colaboradora do RH, sem responsabilidade | Vê as pastas concedidas ao perfil Gestor e "Notas fiscais 2026" no início, sem a pasta-mãe (ARQ 02.49); a concessão individual dela em Contratos está vencida |
| `admin@sura.test` | Administrador | Vê o nome das pastas da raiz com cadeado, sem o conteúdo (FR-024); ao tocar, vê a opção de abrir o acesso de emergência (ARQ 02.35) |

Nenhuma conta tem `files.folders.readAll`: a visão da Diretoria (ARQ 02.08) só
aparece nos testes automatizados. Os nomes de quem recebe ou concede acesso saem
de `MOCK_USER_NAMES` e, para as demais pessoas, dos usuários ativos do mock de
Usuários (`mockUserName`); a busca de pessoa da concessão individual usa o
`listUsers` do mock.

| Cenário | Como reproduzir | Resultado |
| --- | --- | --- |
| Falha ao criar ou renomear | Nome de pasta `falha` | HTTP 503 |
| Nome repetido | Criar "2025" ou "2026" dentro de Contratos | HTTP 409 `FOLDER_NAME_ALREADY_EXISTS` (ARQ 02.11) |
| Pasta com conteúdo | Excluir Contratos | HTTP 409 `FOLDER_NOT_EMPTY` (ARQ 02.14) |
| Pasta vazia | Abrir ou excluir "Pasta vazia" | ARQ 02.03 e 02.13 |
| Sem acesso | Com `gestor-setor@sura.test`, abrir `/files/folders/folder-fotos` | HTTP 403 `FOLDER_ACCESS_DENIED` (ARQ 02.07) |
| Acesso de emergência | Com `admin@sura.test`, abrir `/files/folders/folder-contratos` e abrir o acesso | Vale 1 hora, também nas subpastas 2025 e 2026; uma segunda abertura na mesma pasta responde 409 `EMERGENCY_ACCESS_ALREADY_OPEN` |
| Aviso aos responsáveis | Abrir o acesso de emergência em Contratos com `admin@sura.test` e entrar com `rh@sura.test`, sem recarregar o app | A central mostra "Acesso de emergência em Contratos" (ARQ 02.43), e o toque abre o detalhe (ARQ 02.44) |

O estado das pastas e das concessões vive na memória do processo e volta ao
inicial quando o app recarrega.

### Chat (SPEC-022, SPEC-024 e SPEC-032)

`src/services/chat/chat-service.js` segue as 18 operações públicas do
[Contrato OpenAPI de Chat](../../../docs/04-contratos/openapi/chat.openapi.yaml),
com o contexto de quem pergunta (`{ roles, userId }`) no último argumento. A
operação interna `syncChatMember` não existe no app. O mock
(`chat-service.mock.js`) guarda tudo em memória e monta os dados de
`src/services/mocks/fixtures/chat-fixtures.js`:

- **Colegas:** as contas de teste ativas e os colaboradores ativos e inativos das
  fixtures de Usuários, com cargo e propriedade. O diretório só devolve nome,
  cargo e propriedade, nunca e-mail nem telefone.
- **Canais automáticos:** cada colaborador ativo participa do canal geral e do
  canal da propriedade em que está lotado; o canal da propriedade é criado na
  primeira vez.
- **Conversas de exemplo**, vistas por `admin@sura.test`: canal geral, canal da
  Sede Curitiba (`property-1`), conversa 1 pra 1 com Carlos Menezes, conversa 1
  pra 1 só leitura com João Pereira (inativo), o grupo "Turno da noite" (dono),
  o grupo "Equipe de Manaus" (de `gestor@sura.test`) e o canal manual
  "Gerentes regionais" (dono; `rh@sura.test` liberado para publicar).
- **Mensagens de exemplo** (SPEC-024), numeradas por `seq` em cada conversa,
  com as marcas de leitura de `admin@sura.test`: a conversa 1 pra 1 com Carlos
  Menezes e o grupo "Equipe de Manaus" chegam com mensagem não lida, e o canal
  geral fica sem mensagens. Cada participante vê só as mensagens a partir da
  entrada dele na conversa.
- **Formatação** (SPEC-032): no grupo "Equipe de Manaus", duas mensagens de
  exemplo trazem os seis formatos como o colaborador os digita (negrito,
  itálico, tachado, código, listas e links). A prévia da última mensagem na
  lista (`lastMessage.body`) vem sem a marcação, pelo `plainText`, como no
  servidor.
- **Prévias de link** (SPEC-032), em `link-preview.mock.js`, sem buscar página
  nenhuma: `createLinkPreview` devolve `ready` para `exemplo.com.br` e
  `www.exemplo.com.br`, com título, descrição, nome do site e uma imagem de
  exemplo local, e a prévia vale 60 minutos; os demais, `unavailable`. O
  `sendMessage` com `linkPreviewId` liga a prévia à mensagem só quando ela é de
  quem envia, pronta, não vencida, ainda não usada e do primeiro link do texto;
  senão, a mensagem sai sem prévia, sem erro. A mensagem ligada traz
  `linkPreview`. `loadLinkPreviewImage` devolve a imagem de exemplo, a da
  prévia pendente só a quem a pediu e a da mensagem só a quem a vê no período
  vigente.

Permissões por papel, só no mock:

| Conta | `chat.generalChannel.publish` | `chat.channels.create` | `chat.channels.manage` |
| --- | --- | --- | --- |
| `admin@sura.test` | Sim | Sim | Sim |
| `rh@sura.test` | Sim | Sim | Não |
| `gestor@sura.test` e `gestor-setor@sura.test` | Não | Sim | Não |
| Demais contas | Não | Não | Não |

| Cenário | Como reproduzir | Resultado |
| --- | --- | --- |
| Conversa que a pessoa não vê | Abrir uma conversa inexistente ou de que a conta não participa | HTTP 404 `CONVERSATION_NOT_FOUND` |
| Colega inativo | Abrir conversa ou adicionar `user-4` (João Pereira) | HTTP 409 `CONVERSATION_USER_UNAVAILABLE`, com `details.unavailableUserIds`; a conversa já existente volta só leitura |
| Ação que a conversa não admite | Sair do canal geral, do canal da propriedade ou da conversa 1 pra 1; gerenciar grupo de outro dono | HTTP 409 `CONVERSATION_ACTION_NOT_ALLOWED` |
| Dono sai sem sucessor | Sair de "Turno da noite" como `admin@sura.test` sem `newOwnerId` | HTTP 409 `CONVERSATION_OWNER_SUCCESSOR_REQUIRED` |
| Canal manual sem permissão | Criar canal sem `chat.channels.create`, ou gerenciar canal de outro dono sem `chat.channels.manage` | HTTP 403 `FORBIDDEN`, com `details.requiredPermission` |
| Conta inativa | Entrar com `inativo@sura.test` | Lista vazia; abrir ou criar conversa responde `CONVERSATION_ACTION_NOT_ALLOWED` |
| Mensagem inválida | Enviar texto vazio, só de espaços, acima de 4.000 caracteres (por ponto de código) ou com caractere de controle, ou `clientMessageId` que não seja UUID | HTTP 400 `VALIDATION_ERROR` |
| Envio repetido | Repetir `sendMessage` com o mesmo `clientMessageId` | O mesmo texto devolve a mesma mensagem (HTTP 200); outro texto, HTTP 409 `MESSAGE_CLIENT_ID_CONFLICT` |
| Sem permissão de escrever | Enviar no canal geral sem `chat.generalChannel.publish` | HTTP 403 `FORBIDDEN`, com `details.requiredPermission` |
| Conversa que não aceita mensagem | Enviar na conversa só leitura, no canal manual sem liberação ou com a conta inativa | HTTP 409 `CONVERSATION_ACTION_NOT_ALLOWED` |
| Prévia indisponível | `createLinkPreview` com um endereço fora de `exemplo.com.br` | HTTP 200 com `status: unavailable`, sem `preview` |
| Endereço ou prévia inválidos | `createLinkPreview` com `url` que não seja `http` ou `https` ou acima de 2.048 caracteres; `sendMessage` com `linkPreviewId` que não seja UUID (inclusive `null`) | HTTP 400 `VALIDATION_ERROR`, em `url` ou `linkPreviewId` |
| Prévia com conta inativa | `createLinkPreview` com `inativo@sura.test` | HTTP 409 `CONVERSATION_ACTION_NOT_ALLOWED` |
| Imagem que a pessoa não vê | `loadLinkPreviewImage` de prévia inexistente, `unavailable`, pendente de outra conta ou de mensagem fora do período vigente | HTTP 404 `LINK_PREVIEW_NOT_FOUND` |

A lista e o histórico paginam por cursor: o cursor é opaco, só vale com o
mesmo `limit` e, inválido, responde `VALIDATION_ERROR` em `cursor`. A conversa
1 pra 1 nova aparece só para quem a abriu até a primeira mensagem.

Histórico por períodos (SPEC-026): o mock guarda o `seq` da entrada e da
saída de cada período e mostra a cada pessoa só as mensagens dos próprios
períodos. `listConversationMessages` aceita `afterSeq`, `beforeSeq` ou
`aroundSeq` (um por chamada; dois respondem `VALIDATION_ERROR` com o segundo
em `details.field`) e devolve `hasMoreBefore` e `hasMoreAfter`, em
`chat-message-window.mock.js`. Quem saiu, foi removido ou foi transferido lê a
conversa, as mensagens e o histórico só para leitura, e a conversa continua na
lista, com `viewer.leftAt` e `viewer.leftReason`. Entre com
`gestor-setor@sura.test` para ver as quatro conversas de exemplo de que a
conta não participa mais: "Comissão de eventos" (dois períodos, saiu), "Escala
de feriados" (removida), o canal da Sede São Paulo (transferida) e o canal do
Rede Andrade Goiânia (propriedade inativada).

A conexão em tempo real (SPEC-024) também é simulada, em
`src/services/chat/realtime/realtime-client.mock.js`: o
`createRealtimeTicket` do mock devolve um ticket de 60 segundos e uma conexão
de 15 minutos, e o `MockRealtimeSocket` faz o papel do `WebSocket`, com o
mesmo contrato. A mensagem gravada pelo mock chega como `message.created` a
todas as conexões abertas dos participantes, inclusive às do autor, com o
`clientMessageId` só para ele. Nos testes, `simulateIncomingMessage` (do mock
de cliente) faz um colega escrever, e `simulateMockRealtimeDrop` derruba as
conexões abertas. As mensagens ficam só na memória, como o resto do Chat.

Edição e exclusão (SPEC-031): `editMessage` e `deleteMessage` aplicam o prazo
de 15 minutos do envio (`editableUntil`, só ao autor; depois, 409
`MESSAGE_WINDOW_EXPIRED`) e a moderação por `viewer.canModerateMessages` (dono
do grupo ou do canal manual, ou `chat.messages.moderate`, que o perfil `admin`
tem). A mensagem excluída sai só com os campos do aviso (`deletion`), também
na prévia; editar a excluída responde 404 `MESSAGE_NOT_FOUND`, e excluir de
novo devolve o aviso. Cada mudança chega como `message.updated` a quem entrou
na conversa até o envio. Nos testes, `Date.now` adiantado passa do prazo.

Reações (SPEC-030): `reactions-service.mock.js` guarda uma reação por pessoa
por mensagem; o mesmo emoji de novo não muda nada nem gera evento, outro troca,
e a retirada sem reação não faz nada. Reage quem participa hoje, inclusive quem
só lê o canal geral; a conversa só leitura e a 1 pra 1 com a restrição recebem
409, a mensagem excluída ou invisível 404 e o emoji inválido 400 (validação
mínima: até 16 pontos de código, sem letra, espaço, controle nem só dígitos). Cada
mudança chega como `message.reactionsUpdated` aos participantes de hoje, e
`listConversationMessages` traz `reactions` com o `reactedByMe` de quem pergunta.
Os testes chamam `resetReactionsMock` junto com `resetChatMock`.

Menções (SPEC-030): `sendMessage` e `editMessage` do mock conferem `mentions`
como o servidor: o trecho começa com `@`, cabe no texto e não se sobrepõe a
outro (senão 400 em `mentions`); `user` só de quem participa hoje, sem ser o
autor (400 `mention_not_participant`); `everyone` nunca na conversa 1 pra 1
(403 `MENTION_NOT_ALLOWED`). A regra de quem escreve no canal já vale antes.
As menções são gravadas na ordem do texto e devolvidas em `mentions`; a edição
sem elas as tira.

Citações e threads (SPEC-030): o mock lê `replyTo` na hora, como o servidor:
a edição da original aparece na citação, a excluída sai só com `deletion`, e a
de antes do período de quem lê sai como `unavailable`. `replyToMessageId` e
`threadRootId` juntos dão 400 em `threadRootId`; o alvo inexistente, de outra
conversa, excluído, fora do período de quem envia ou, na thread, já resposta
em thread dá 404. A resposta em thread fica fora de
`listConversationMessages`, da prévia e do `hasUnread`, sai em
`listThreadMessages` (cursor por deslocamento) e reenvia a origem por
`message.updated`, com `thread.replyCount` novo.

Figurinhas (SPEC-030): `sendMessage` do mock aceita `kind: sticker` com um
`stickerId` do pacote fixo (`features/chat/sticker-model.js`) e responde 400,
como o servidor, à figurinha fora da lista, com `body` ou `mentions`, sem id e
ao `stickerId` em texto; o mesmo `clientMessageId` com outra figurinha é 409. A
mensagem sai com `sticker.id`, e `editMessage` recusa a figurinha com 409
`KIND_NOT_EDITABLE`.

Criar tarefa pelo Chat (SPEC-030): `task-notices-service.mock.js` confere a
tarefa no mock de Tarefas (`mockTaskSummaryOf`, no lugar de `getTaskSummary`):
só quem a criou, nos primeiros 10 minutos e, com origem, na conversa dela, e
nunca de um lembrete; qualquer falha é 404 `TASK_NOT_FOUND`. O aviso fica no
mock do Chat (`appendMockTaskNotice`), um por tarefa e conversa, com
`kind: taskCreated` e `task`, e sai em `message.created`; a repetição devolve o
já gravado, sem conferir a tarefa de novo. A conversa só leitura, ou em que a pessoa não
publica, responde 409. `getMessageReference` do mock devolve `available`,
`deleted` ou `removed` pela exclusão da SPEC-031 e 404 fora dos períodos de
quem pergunta. Nos `kind` sem texto, o mock não manda `body`, como o servidor.

Status de entrega e leitura (SPEC-025): o mock guarda o recibo de cada
mensagem e destinatário, fora dos canais, e devolve `deliveryStatus` só nas
mensagens do próprio colaborador; no grupo, também `readCount` e
`recipientsCount` (DEC-085 q1), na mensagem e nos itens de `receipt.updated`.
A entrega vem do `confirmDelivery` mandado
pela conexão e das buscas (`listConversations`, `getConversation` e
`listConversationMessages`); a leitura, do avanço da marca
(`markConversationRead` e o envio). Cada mudança chega como `receipt.updated`
só às conexões do autor, com até 100 mensagens por evento; o `message.updated`
não traz o status. As mensagens de exemplo do colaborador já lidas pelos
colegas começam lidas. `getMessageInfo` responde 404 `MESSAGE_NOT_FOUND`
(também na excluída), 409 para mensagem de outro autor ou de canal e, com
`setChatMessageInfoMockScenario`, demora (`"slow"`) ou responde 503
(`"error"`). Nos testes, `simulateRecipientDelivery` e `simulateRecipientRead`
fazem um colega receber e ler, e `setMockConversationRequestPending` deixa a
conversa 1 pra 1 em Solicitações para ele: quem enviou recebe
`viewer.awaitingCounterpartAcceptance` e vê só "entregue" até o aceite.

Anexos (SPEC-029): `sendMessage` aceita `kind` `image` (1 a 10 arquivos, com
legenda opcional), `document` ou `audio` (1 arquivo, sem legenda; o áudio com
`durationSeconds` de 1 a 300) e confere cada `fileId` no mock de Arquivos
(`mockChatAttachmentFile`): finalidade `chatAttachment`, enviado por quem
envia a mensagem, não reprovado e de um tipo do `kind`. Qualquer falha é o
mesmo HTTP 400 em `attachments`. A mensagem sai com os anexos em `verifying`
até a verificação simulada do mock de Arquivos terminar; a cada mudança, o mock
manda `message.updated`. O anexo reprovado (nome com `recusad`) só aparece ao
autor. `getMessageAttachmentUrl` responde 409 `FILE_IN_QUARANTINE` em
verificação, 404 `MESSAGE_NOT_FOUND` fora dos períodos de quem pergunta, na
excluída ou no anexo reprovado de outra pessoa, e, liberado, a URL de 15
minutos com o conteúdo enviado nesta execução. Só o administrador anexa
(`files.chatAttachments.create`).

Presença (SPEC-027): o mock da conexão responde a `presence.subscribe` com
`presence.updated`, primeiro o estado de cada colega assinado e depois só as
mudanças. Fica online quem tem conexão aberta no mock ou está em
`MOCK_ONLINE_USER_IDS`; os demais colegas ativos ficam ausentes. Inativado,
desconhecido e perfil restrito, para quem não tem a permissão de conversar com
ele, ficam `hidden`, com a mesma regra do servidor. Nos testes,
`setMockPresence` troca o estado de um colega, e a assinatura fora do contrato
é ignorada sem resposta.

### Tarefas (SPEC-035, SPEC-036, SPEC-038 e SPEC-039)

`src/services/tasks/tasks-service.js` segue `createTask`, `getTask`,
`listAssigneeOptions`, `listMyTasks`, `updateTask`, `changeTaskStatus`,
`returnTask`, `deleteTask`, `getTeamAccess`, `getTeamPanel`,
`listTeamMemberTasks`, `searchTasks` e `listSearchAssignees` do
[Contrato OpenAPI de Gerenciamento de Tarefas](../../../docs/04-contratos/openapi/gerenciamento-de-tarefas.openapi.yaml),
com a chave do pedido (`Idempotency-Key`), a versão da tarefa (`If-Match`) nas
alterações e o contexto de quem pergunta
(`{ roles, userId }`). O mock (`tasks-service.mock.js`) começa sem tarefas e
guarda as criadas em memória:

- **Permissões:** todas as contas têm `tasks.tasks.create`, `tasks.tasks.read` e
  `tasks.tasks.update`, como no backend (ADR-047).
- **Lembrete:** sem `assigneeId`, ou com o `id` de quem cria, a tarefa é um
  lembrete (`reminder: true`).
- **Colegas:** os colaboradores das fixtures do Chat, com a propriedade da
  lotação. `listAssigneeOptions` devolve os ativos da mesma propriedade de quem
  pede, sem ele, pelo nome, com o cargo e sem foto (`photoUrl` ausente). Só
  esses colegas podem ser o responsável.
- **Variações da escolha do responsável e da busca:**
  `setTasksMockScenario("empty")` devolve a lista de colegas vazia, e
  `setTasksMockScenario("error")`, HTTP 503 em `listAssigneeOptions` e em
  `searchTasks`, até `resetTasksMock()` ou `setTasksMockScenario(null)`. Nenhuma
  conta de teste tem a lista vazia por padrão.
- **Repetição:** a mesma chave da mesma conta devolve a tarefa já criada, e o
  corpo repetido é ignorado.
- **Origem no Chat:** `source` (`chatMessage`, `conversationId` e `messageId`)
  é guardado e devolvido sem consultar o Chat. Para abrir o formulário como a
  partir do Chat, use a rota `/tasks/new` com `text`, `conversationId` e
  `messageId` (frame 35.15).
- **Atraso:** `overdue` é calculado com o relógio do aparelho, só no mock; no
  servidor, vale o fuso `TASKS_TIME_ZONE`.
- **Minhas tarefas:** `listMyTasks` monta os blocos (`reminders`, `received` e
  `sent`), os grupos, a ordem, as contagens e as páginas. As concluídas são as
  dos últimos 30 dias. Como o mock começa sem tarefas, as três abas abrem vazias
  até a primeira criação; para ver uma tarefa em **Recebidas**, crie-a com uma
  conta para um colega da mesma propriedade e entre com a conta dele sem
  recarregar o aplicativo, porque as tarefas ficam em memória.
- **Pessoas:** `getTask` devolve quem criou, o responsável e quem devolveu, com
  o cargo; o item da lista, só a pessoa que o bloco mostra, sem o cargo. As
  alterações respondem sem as pessoas.
- **Versão:** cada alteração soma 1 à `version`. O pedido que não muda nada
  devolve a tarefa sem somar.
- **Painel da equipe (SPEC-038):** `gestor@sura.test` é gestor dos setores do
  Hotel de Manaus (propriedade 4) que têm gente nas fixtures de usuários
  (Recepção, Governança, Copa e Manutenção) e da Recepção da propriedade 8, de
  outra propriedade: o painel mostra o filtro, e quem é da propriedade 8 vem com
  `canAssign` falso. `gestor-setor@sura.test` é gestor só do Financeiro da
  propriedade 1, sem filtro. As demais contas não são gestor de ninguém. A
  equipe são os usuários ativos das fixtures nessas unidades. Os indicadores e
  os números de cada pessoa contam as tarefas atribuídas a ela por outra pessoa,
  sem lembretes, devolvidas nem excluídas; como o mock começa sem tarefas, o
  painel abre zerado até `gestor@sura.test` atribuir uma tarefa a alguém da
  equipe. O gestor lê, pelo painel, as tarefas das pessoas da equipe; as
  alterações dele numa tarefa que não criou respondem 409.
- **Busca:** `searchTasks` procura o texto no título e na descrição, sem acento
  e sem caixa, pelo começo das palavras, só no que quem pede vê, com os filtros
  de status, responsável e prazo e a ordem do servidor (abertas pelo prazo, sem
  prazo no fim, depois as concluídas). Com `scope = team`, o gestor procura nas
  tarefas atribuídas à equipe dele por outra pessoa, sem os lembretes dela, e cada
  item vem com `box = team`; quem não é gestor recebe 403
  `TASK_TEAM_NOT_MANAGER`. `listSearchAssignees` devolve os responsáveis do mesmo
  alcance, pelo nome, com o cargo.

| Cenário | Como reproduzir | Resultado |
| --- | --- | --- |
| Título vazio ou só com espaços | Salvar sem título | HTTP 400 `VALIDATION_ERROR`, `details.field = title`, `details.reason = required` |
| Hora sem data | Enviar `dueTime` sem `dueDate` | HTTP 400 `VALIDATION_ERROR`, `details.reason = due_time_without_date` |
| Data ou hora inexistente | `dueDate` 2026-02-31 ou `dueTime` 24:00 | HTTP 400 `VALIDATION_ERROR`, `details.reason = invalid_format` |
| Colega da mesma propriedade | `gestor@sura.test` escolhe um colega da propriedade 4 | HTTP 201, `reminder: false`; o colega também vê a tarefa |
| Responsável inelegível | Enviar `assigneeId` de outra propriedade, inativo ou inexistente | HTTP 400 `VALIDATION_ERROR`, `details.reason = assignee_not_eligible` |
| Nenhum colega | `setTasksMockScenario("empty")` | Lista vazia em `listAssigneeOptions` |
| Falha ao carregar colegas | `setTasksMockScenario("error")` | HTTP 503 em `listAssigneeOptions` |
| Tarefa de outra pessoa | Consultar o lembrete de outra conta, ou um `id` inexistente | HTTP 404 `TASK_NOT_FOUND` |
| Versão antiga | Alterar a tarefa com a `version` de antes de outra alteração | HTTP 412 `PRECONDITION_FAILED` |
| Alteração sem versão | Alterar a tarefa sem a `version` | HTTP 428 `PRECONDITION_REQUIRED` |
| Ação que não cabe | O responsável edita a tarefa que outra pessoa criou; excluir tarefa que não é lembrete; devolver lembrete | HTTP 409 `TASK_ACTION_NOT_ALLOWED` |
| Edição sem campo | Enviar `updateTask` com o corpo vazio | HTTP 400 `VALIDATION_ERROR`, `details.reason = empty_update` |
| Tarefa devolvida | `returnTask` com o motivo | Sem corpo; quem devolveu deixa de ver a tarefa (404), e quem criou a vê em Enviadas com `returned` |
| Quem não é gestor | `getTeamPanel` ou `listTeamMemberTasks` com uma conta que não é gestor | HTTP 403 `TASK_TEAM_NOT_MANAGER`, `details` vazio; `getTeamAccess` responde `isManager: false` |
| Unidade que não é do gestor | `getTeamPanel` com `propertyId` ou `sectorId` de outra unidade | HTTP 400 `VALIDATION_ERROR` no campo |
| Pessoa fora da equipe | `listTeamMemberTasks` de quem não é da equipe | HTTP 404 `TASK_NOT_FOUND` |
| Gestor altera tarefa da equipe | `updateTask`, `changeTaskStatus` ou `returnTask` do gestor numa tarefa que ele não criou | HTTP 409 `TASK_ACTION_NOT_ALLOWED` |
| Equipe sem ninguém | `setTasksMockScenario("empty")` | `getTeamPanel` com `members` vazio |
| Falha ao carregar o painel | `setTasksMockScenario("error")` | HTTP 503 em `getTeamPanel` |
| Busca com uma letra | `searchTasks` com `q` de 1 caractere | HTTP 400 `VALIDATION_ERROR`, `details.field = q` |
| Busca sem texto e sem filtro | `searchTasks` sem parâmetros | HTTP 400 `VALIDATION_ERROR`, `details.reason = required` |
| Prazo rápido com período | `due` junto com `dueFrom` ou `dueTo` | HTTP 400 `VALIDATION_ERROR`, `details.field = due` |
| Busca da equipe | `gestor@sura.test` atribui uma tarefa a alguém da equipe e busca com `scope = team` | A tarefa, com `box = team` |
| Busca da equipe por quem não é gestor | `searchTasks` com `scope = team` e outra conta | HTTP 403 `TASK_TEAM_NOT_MANAGER` |
| Falha da busca | `setTasksMockScenario("error")` | HTTP 503 em `searchTasks` |

### Notificações (SPEC-040)

`src/services/notifications/notifications-service.js` segue as sete operações
públicas do
[Contrato OpenAPI de Notificações](../../../docs/04-contratos/openapi/notificacoes.openapi.yaml).
O mock (`notifications-service.mock.js`) guarda em memória uma central por
colaborador (`{ userId }` de quem pergunta) e os aparelhos registrados:

- **Avisos iniciais:** cada conta recebe, na primeira leitura, uma cópia dos
  avisos de `src/services/mocks/fixtures/notifications-fixtures.js`: dois de
  hoje, não lidos (arquivo liberado e convite cancelado), e três de ontem e de dias antes,
  já lidos (arquivo recusado, foto de perfil recusada e um arquivo que não existe
  mais, cujo toque abre o NOTIF 40.10). As datas contam do momento da leitura, e
  os textos são os do catálogo do
  [modelo de dados da SPEC-040](../../../specs/040-notificacoes-do-sura/data-model.md).
  O convite cancelado existe só no mock: o `users-api` ainda não o publica
  (história 3 da SPEC-040, que espera a SPEC-010). O toque nele só o marca como
  lido, e a central continua aberta. Os avisos do mock não trazem `groupId`.
- **Lido:** idempotente; o aviso de outra conta é ignorado sem erro. A resposta
  traz o `unreadCount` atualizado.
- **Aparelho:** um registro por `deviceIdentifier`; o mesmo token em outro
  aparelho substitui o anterior. `getMockPushDevices()` mostra os registros.
- **Push:** não há push no modo mock. `addMockNotification(userId, aviso)` põe
  um aviso na central, como se o servidor o tivesse processado; serve aos testes.
- **Avisos de tarefa (SPEC-037):** o mock de Tarefas põe os avisos de mudança na
  central de quem recebe, com as regras e os textos do servidor: criar para um
  colega e trocar o responsável ("Nova tarefa" e, para o antigo, "Tarefa passada a
  outra pessoa"), concluir e devolver (para quem criou) e mudar o prazo (para o
  responsável). Quem agiu não é avisado, e o lembrete não avisa ninguém. Os avisos
  de prazo não são simulados: dependem da rotina do `tasks-api`.
- **Variações:** `setNotificationsMockScenario("empty")` (central vazia),
  `"error"` (HTTP 503) e `"offline"` (sem conexão, `status: 0`), até
  `resetNotificationsMock()` ou `setNotificationsMockScenario(null)`.

| Cenário | Como reproduzir | Resultado |
| --- | --- | --- |
| Lista de IDs vazia ou com mais de 100 | `markNotificationsAsRead({ notificationIds: [] })` | HTTP 400 `VALIDATION_ERROR`, `details.field = notificationIds` |
| As duas formas juntas | Enviar `notificationIds` e `items` | HTTP 400 `VALIDATION_ERROR` |
| Módulo desconhecido | `items.module` fora da lista | HTTP 400 `VALIDATION_ERROR`, `details.field = items.module` |
| Plataforma inválida | `registerPushDevice` com `platform` diferente de `android` e `ios` | HTTP 400 `VALIDATION_ERROR`, `details.field = platform` |
| Sem conexão | `setNotificationsMockScenario("offline")` | Falha de rede (`status: 0`); com a central já carregada, NOTIF 40.06; sem nada carregado, 40.07 |
| Central vazia | `setNotificationsMockScenario("empty")` | Lista vazia e contador zero |
| Serviço fora do ar | `setNotificationsMockScenario("error")` | HTTP 503 `SERVICE_UNAVAILABLE` |

## Organização do código

```text
src/config/env.js                     isMockModeEnabled(), getMockLatencyMs(), getApiBaseUrl()
src/services/service-mode.js          selectServiceImplementation(real, mock)
src/services/mocks/
  mock-latency.js                     latência artificial e espera do cenário de timeout
  fixtures/auth-fixtures.js           contas, papéis, cenários, tokens e payload de login
  fixtures/properties-fixtures.js     dataset de propriedades
  fixtures/property-form-fixtures.js  opções do cadastro (tipos, status, estados, responsáveis)
  fixtures/permissions-fixtures.js    permissões por papel
  fixtures/property-sector-fixtures.js equipe do setor na propriedade
  fixtures/history-fixtures.js        itens do histórico da estrutura
  fixtures/sectors-fixtures.js        dataset de setores e vocabulário (tipo, presença, status)
  fixtures/job-titles-fixtures.js     catálogo de cargos
  fixtures/users-fixtures.js          usuários, convites, cargos e escopo do convite
  fixtures/files-fixtures.js          arquivos, responsáveis pelo envio e cenários
  fixtures/chat-fixtures.js           colegas e conversas de exemplo do Chat
  property-type-sectors-store.js      setores vigentes de cada tipo de propriedade e sua versão
  sectors-store.js                    setores vigentes (fixtures, cadastrados e editados) e sua versão
  sector-job-titles-store.js          lista de cargos de cada setor e sua versão
  job-titles-store.js                 cargos vigentes (fixtures, cadastrados e editados)
src/services/auth/
  auth-service.js                     fachada pública: escolhe entre API e mock
  auth-service.api.js                 implementação real (HTTP)
  auth-service.mock.js                implementação mockada
  parse-session-response.js           montagem da sessão, compartilhada pelas duas
src/services/properties/
  properties-service.js               fachada pública: escolhe entre API e mock
  properties-service.api.js           implementação real (contrato de Estrutura Organizacional)
  properties-service.mock.js          implementação mockada
src/services/files/
  files-service.js                    fachada pública: escolhe entre API e mock
  files-service.api.js                envio em duas etapas (`POST /files` e URL assinada)
  files-service.mock.js               implementação mockada
src/services/property-sectors/
  property-sectors-service.js         fachada pública (API ou mock)
  property-sectors-service.api.js     implementação real (SPEC-009)
  property-sectors-service.mock.js    implementação local
src/services/permissions/
  permissions-service.js              fachada pública: escolhe entre API e mock
  permissions-service.api.js          implementação real (`GET /auth/me/permissions`)
  permissions-service.mock.js         implementação local
src/services/sectors/
  sectors-service.js                  fachada pública: escolhe entre API e mock
  sectors-service.api.js              implementação real (contrato de Estrutura Organizacional)
  sectors-service.mock.js             implementação mockada
src/services/job-titles/
  job-titles-service.js               fachada pública: escolhe entre API e mock
  job-titles-service.api.js           implementação real (`/job-titles`)
  job-titles-service.mock.js          implementação mockada
src/services/users/
  users-service.js                    fachada pública: escolhe entre API e mock (perfil próprio só mock)
  users-service.api.js                implementação real (contrato de Usuários)
  users-service.mock.js               implementação mockada
src/services/files/
  files-service.js                    fachada pública: escolhe entre API e mock
  files-service.api.js                implementação real (HTTP e envio pela URL assinada)
  files-service.mock.js               implementação mockada
  file-types.js                       vocabulário do contrato (situações, tipos, limites)
  local-file.js                       leitura do arquivo escolhido no aparelho, com `expo-file-system` (conteúdo e tamanho)
  local-file.web.js                   leitura do arquivo escolhido no navegador
  local-file-error.js                 erro `FILE_READ_FAILED` da leitura
src/services/chat/
  chat-service.js                     fachada pública: escolhe entre API e mock
  chat-service.api.js                 implementação real (contrato de Chat)
  chat-service.mock.js                implementação mockada
  chat-types.js                       vocabulário do contrato (tipos, papéis, ações, códigos de erro e eventos)
  link-preview.mock.js                prévias de link do mock (SPEC-032)
  link-preview-image.js               imagem da prévia no Android e no iOS (`expo-image` com `Authorization`)
  link-preview-image.web.js           imagem da prévia no web (busca autenticada e `URL.createObjectURL`)
  link-preview-image-route.js         rota e `cachePolicy` da imagem, comuns às duas
  realtime/realtime-client.js         conexão em tempo real (WebSocket), reconexão e interação
  realtime/realtime-client.mock.js    conexão em tempo real mockada (MockRealtimeSocket)
  realtime/user-activity.js           última interação do colaborador, só na memória
src/services/tasks/
  tasks-service.js                    fachada pública: escolhe entre API e mock
  tasks-service.api.js                implementação real (contrato de Gerenciamento de Tarefas)
  tasks-service.mock.js               implementação mockada
  tasks-types.js                      vocabulário do contrato (status, limites e códigos de erro)
src/services/notifications/
  notifications-service.js            fachada pública: escolhe entre API e mock
  notifications-service.api.js        implementação real (contrato de Notificações)
  notifications-service.mock.js       implementação mockada
  notification-types.js               vocabulário do contrato (módulos, tipos, telas e limites)
```

A decisão entre mock e API real acontece **apenas** em
`src/services/service-mode.js`, consumido pela fachada do serviço. Telas,
componentes, hooks e providers não contêm nenhuma condicional de modo e
continuam importando os mesmos módulos de sempre, com as mesmas assinaturas:

- `login({ email, password })`
- `forgotPassword({ email })`
- `verifyPasswordCode({ email, code })`
- `resetPassword({ resetToken, newPassword })`
- `listProperties({ page, pageSize, search, filters, sortBy, sortOrder })`
- `getProperty(id)`
- `getPropertyFormOptions()`
- `listPropertyManagers({ query, limit })`
- `createProperty(input, { roles })`
- `updateProperty(id, input, { etag, roles })`
- `inactivateProperty(id, { etag, roles })`
- `uploadImage({ uri, name, contentType, sizeBytes, purpose })`
- `getUserPermissions({ roles })`
- `getUserGrants({ roles })`
- `listSectors({ page, pageSize, search, filters, sortBy, sortOrder })`
- `getSectorPresenceRanking({ metric, limit })`
- `exportSectorsReport({ search, filters })`
- `searchFiles(params, { roles })`
- `getFile(fileId, { roles })`
- `getFilePreviewUrl(fileId, { roles })`
- `sendFile({ uri, name, contentType, sizeBytes, purpose }, { roles, userId }, { pendingUpload, onProgress, signal })`
- `getFileUploadPolicy()`
- `completeFileUpload(fileId, { roles, userId })`
- `renewFileUploadUrl(fileId, { roles, userId })`
- `getFileUploaderOptions({ page, pageSize }, { roles })`
- `getFileReadUrls(fileIds, { roles, userId })`
- `downloadFileBytes(url, { signal })`, que baixa o conteúdo para a memória e, no mock, lê do aparelho o arquivo enviado na execução
- `getPropertyTypeSectors(type)`
- `replacePropertyTypeSectors(type, { sectorIds }, { etag, roles })`
- `getSectorFormOptions()`
- `getSector(id)`
- `createSector(input, { roles })`
- `updateSector(id, input, { etag, roles })`
- `inactivateSector(id, { etag, roles })`
- `getSectorJobTitles(id)`
- `replaceSectorJobTitles(id, { jobTitleIds }, { etag, roles })`
- `listJobTitles(params, { roles })`
- `getJobTitle(id, { roles })`
- `createJobTitle(input, { roles })`
- `listRoles(params, { roles })`
- `getJobTitleRoles(jobTitleId, { roles })`
- `replaceJobTitleRoles(jobTitleId, { roles: codes }, { roles })`
- `updateJobTitle(id, input, { roles })`
- `inactivateJobTitle(id, { roles })`

As implementações real e mockada de login compartilham
`parse-session-response.js`, então as duas produzem exatamente a mesma sessão
para o `AuthProvider`.

## O que continua real no modo mock

A persistência de sessão **não** é mockada. `expo-secure-store` no Android e iOS
e `sessionStorage` na web continuam sendo usados normalmente, porque são
armazenamento local do dispositivo e não dependem de rede.

## Limitações conhecidas

- No mock, a foto "enviada" é só a URI local, guardada na memória da execução.
- Editar, inativar, reativar ou mudar vínculos no mock não acrescenta item ao
  histórico; só a troca de responsáveis do setor na propriedade acrescenta.
- O perfil próprio e o autocadastro passaram à API real com os mocks desligados
  (TASK-USER-022).
- O mock não persiste alterações entre execuções: cada início do aplicativo volta
  ao estado inicial das fixtures. Uma propriedade, um setor ou um cargo criado
  vive só na memória da execução atual.
