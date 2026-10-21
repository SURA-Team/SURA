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
(incluindo `getLoginErrorMessage`) continua valendo sem alteração.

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

### `forgotPassword({ email })`

| Entrada | Resultado |
| --- | --- |
| Qualquer e-mail válido | Sucesso, com a mesma mensagem para conta existente ou não. |
| `erro@sura.test` | `ApiRequestError` 500 `INTERNAL_SERVER_ERROR`. |
| E-mail sem formato válido | `ApiRequestError` 400 `VALIDATION_ERROR`. |

A resposta de sucesso inclui `resetToken` com o token mockado, para encadear o
fluxo de redefinição durante o desenvolvimento.

### `resetPassword({ resetToken, newPassword })`

| Entrada | Resultado |
| --- | --- |
| `sura-mock-reset-token` e senha com 6+ caracteres | Sucesso, com `message`. |
| `sura-mock-reset-token-expirado` | `ApiRequestError` 400 `PASSWORD_RESET_TOKEN_EXPIRED`. |
| Qualquer outro token | `ApiRequestError` 400 `PASSWORD_RESET_TOKEN_INVALID`. |
| Token vazio | `ApiRequestError` 400 `VALIDATION_ERROR`. |
| Senha com menos de 6 caracteres | `ApiRequestError` 400 `VALIDATION_ERROR`, com `details.field` igual a `newPassword`. |

Os códigos e status são os do contrato de Autenticação e Acessos.

### `listProperties`, `getPropertyFormOptions` e `getUserPermissions`

Não possuem cenário de erro determinístico: sempre resolvem com sucesso após a
latência configurada. A tela de propriedades trata rejeições mesmo assim, com
`catch` e `finally`, exibindo mensagem de erro em vez de loading infinito.

`listProperties` também devolve o que foi criado por `createProperty` na
execução atual, sempre no topo da lista, e já com as edições de `updateProperty`
aplicadas.

### `searchPropertyManagers({ query, limit })`

Simula a consulta ao banco de responsáveis. Sempre resolve com sucesso após a
latência configurada, devolvendo no máximo `limit` itens (padrão 8) com `id`,
`name`, `phone` e `email`. A comparação ignora caixa e acento, então `joao`
encontra `João Mendonça` e `mendonca` também.

A fixture inteira nunca é exposta: mesmo sem texto, a resposta vem cortada pelo
limite. O campo de responsável no cadastro consome só isto — não existe mais uma
lista completa carregada de antemão.

### `getUserPermissions({ roles })`

As permissões são resolvidas a partir dos papéis da sessão. O endpoint real vai
derivá-los do próprio token e ignorar o que o cliente mandar; no mock eles
chegam por parâmetro porque não há sessão para consultar. Sem papéis, cai no
perfil comum.

| Papel | Permissões |
| --- | --- |
| `admin` | `structures.properties.read`, `structures.properties.create`, `structures.properties.update`, `structures.sectors.read`, `structures.sectors.create`, `people.collaborators.personal-data.read`, `users.users.read`, `users.users.inactivate`, `users.invitations.create`, `users.personalData.read` |
| `hr` | as mesmas do `admin` |
| `manager` | `structures.properties.read`, `structures.sectors.read`, `users.users.read`, `users.invitations.create` |
| `employee` | `structures.properties.read`, `structures.sectors.read` |
| desconhecido | nenhuma |

Sem `structures.properties.create`, o botão "Adicionar Propriedade" some da
listagem e a rota `/properties/new` responde com um aviso de acesso negado. Sem
`structures.properties.update`, o lápis do card e os botões de ação dos detalhes
somem, e a rota `/properties/[id]/edit` responde com o mesmo aviso. A interface
apenas esconde o que não foi concedido — recusar a operação continua sendo
responsabilidade do servidor.

### `createProperty(values)`

Assinatura: `createProperty(values, { roles })`. O segundo argumento é o contexto
de quem está criando.

| Entrada | Resultado |
| --- | --- |
| Formulário completo e válido | A propriedade criada, no mesmo formato que a listagem consome. |
| Campo obrigatório ausente ou inválido | `ApiRequestError` 400 `VALIDATION_ERROR`, com `details.field` apontando o campo. |
| `status: "inactive"` sem o papel `admin` | `ApiRequestError` 403 `PROPERTY_STATUS_FORBIDDEN`, com `details.field: "status"`. |
| CNPJ já cadastrado | `ApiRequestError` 409 `PROPERTY_ALREADY_EXISTS`, com `details.field: "document"`. |
| Nome `Propriedade com erro` | `ApiRequestError` 500 `INTERNAL_SERVER_ERROR`. |

A autorização roda depois de toda a validação de campo: primeiro o usuário fica
sabendo o que está errado no formulário, depois o que não lhe é permitido.

### `updateProperty(id, values)`

Assinatura: `updateProperty(id, values, { roles })`. Grava exatamente os mesmos
campos do cadastro e recusa as mesmas coisas — a validação é compartilhada.

| Entrada | Resultado |
| --- | --- |
| Formulário completo e válido | A propriedade atualizada, no mesmo formato que a listagem consome. |
| Identificador inexistente | `ApiRequestError` 404 `PROPERTY_NOT_FOUND`. |
| Papel sem `structures.properties.update` | `ApiRequestError` 403 `PROPERTY_UPDATE_FORBIDDEN`. |
| Campo obrigatório ausente ou inválido | `ApiRequestError` 400 `VALIDATION_ERROR`, com `details.field`. |
| Levar o status para `inactive` | `ApiRequestError` 403 `PROPERTY_STATUS_TRANSITION_FORBIDDEN`, com `details.field: "status"`. Vale para qualquer papel. |
| CNPJ de **outra** propriedade | `ApiRequestError` 409 `PROPERTY_ALREADY_EXISTS`. Salvar mantendo o próprio CNPJ é aceito. |
| Nome `Propriedade com erro` | `ApiRequestError` 500 `INTERNAL_SERVER_ERROR`. |

A permissão de editar é conferida **antes** da validação de campo: a recusa é da
operação inteira, não de um campo. Já a restrição de transição de status vem
depois, pela mesma razão do cadastro.

Inativar não se faz pela edição, e por papel nenhum — nem o `admin`: é a ação
"Inativar" da tela de detalhes, com o seu próprio fluxo (`inactivateProperty`). O que é recusado é
a **transição** para `inactive`, não o status em si: uma propriedade que já está
inativa continua podendo ser salva assim, senão corrigir o telefone de uma
unidade desativada exigiria reativá-la. Reativar pela edição é livre — a regra
protege a saída de serviço, não a volta. Coerente com isso, o formulário só
mostra "Inativa" no seletor quando esse já é o status gravado.

Colaboradores, setores e cargos não passam pelo formulário e são preservados. O
histórico ganha uma entrada `Dados cadastrais atualizados no S.U.R.A.` na data
corrente, sem apagar o que já havia.

A foto segue o que o formulário devolve: `{ isCurrent: true }` mantém a imagem
gravada, `{ uri }` troca por uma nova e `null` deixa a propriedade sem foto.

As edições ficam num mapa em memória e substituem a fixture original em
`listProperties` e `getPropertyById`. Recarregar o aplicativo volta ao estado
inicial.

### `inactivateProperty(id)`

Assinatura: `inactivateProperty(id, { roles })`. É o único caminho para
`inactive` depois do cadastro.

| Entrada | Resultado |
| --- | --- |
| Propriedade ativa ou em implantação, sem usuários vinculados | A propriedade com `status: "inactive"` e a entrada `Propriedade inativada no S.U.R.A.` no histórico. |
| Identificador inexistente | `ApiRequestError` 404 `PROPERTY_NOT_FOUND`. |
| Papel sem `structures.properties.update` | `ApiRequestError` 403 `PROPERTY_INACTIVATE_FORBIDDEN`. |
| Propriedade já inativa | `ApiRequestError` 409 `PROPERTY_ALREADY_INACTIVE`. |
| Propriedade com usuários vinculados | `ApiRequestError` 409 `PROPERTY_HAS_LINKED_USERS`, com `details.linkedUsersCount`. |

A confirmação digitando o nome da propriedade é só da interface: o serviço não
recebe o texto. A recusa por usuários vinculados traz a contagem para que a tela
leve ao desvínculo mesmo quando a sua cópia da propriedade está desatualizada.

Por ora a inativação usa a mesma permissão da edição. **Se o produto decidir que
inativar é mais restrito que editar**, basta criar uma permissão própria em
`PERMISSIONS` e trocá-la em `inactivateProperty` e na tela de detalhes.

### Colaboradores vinculados

Na interface eles se chamam **colaboradores vinculados**; no código e no
contrato continuam `linkedUsers`, `userIds` e afins.

Assinaturas:

- `listPropertyLinkedUsers(propertyId, { roles })`
- `inactivateLinkedUsers(propertyId, userIds, { roles })`
- `moveLinkedUsers(propertyId, userIds, targetPropertyId, { roles })`

Os usuários são gerados em `fixtures/property-users-fixtures.js` a partir de
`collaboratorsCount`, com `id`, `name`, `cpf`, `email` e `sector`. O CPF é
fictício, mas tem dígitos verificadores válidos e não se repete dentro da mesma
propriedade. A lista de cada propriedade nasce na primeira consulta e, a partir
daí, é ela quem manda: mover ou inativar alguém atualiza `collaboratorsCount` e
registra a operação no histórico (das duas propriedades, ao mover).

**CPF e e-mail são dados pessoais.** `listPropertyLinkedUsers` só os devolve
para quem tem `people.collaborators.personal-data.read` (`admin` e `hr`); para
os demais papéis, e sem contexto, os dois campos não existem na resposta. A tela
não mostra o que não veio e não oferece buscar por CPF ou e-mail. **No backend
real essa omissão precisa acontecer no servidor** — filtrar no app deixaria o
dado trafegando e em memória no aparelho.

A busca da tela é local: nome, e-mail e setor ignoram caixa e acento; uma busca
só com dígitos e pontuação de CPF procura apenas no CPF, inteiro ou pela metade.

| Entrada | Resultado |
| --- | --- |
| Seleção válida | A propriedade de origem atualizada. |
| Identificador inexistente | `ApiRequestError` 404 `PROPERTY_NOT_FOUND`. |
| Papel sem `structures.properties.update` | `ApiRequestError` 403 `PROPERTY_USERS_UPDATE_FORBIDDEN`. |
| Seleção vazia, fora do formato ou com usuário de outra propriedade | `ApiRequestError` 400 `VALIDATION_ERROR`, `details.field: "userIds"`. Nada é aplicado. |
| Mover sem destino, para a própria ou para uma inexistente | `ApiRequestError` 400 `VALIDATION_ERROR`, `details.field: "targetPropertyId"`. |
| Mover para uma propriedade inativa | `ApiRequestError` 409 `TARGET_PROPERTY_INACTIVE`. |

No backend real, inativar um usuário é operação do cadastro de usuários, que o
app ainda não tem; no mock a pessoa só deixa de constar na propriedade.

### Status de uma propriedade

Os três valores válidos vivem em `src/services/properties/property-status.js`,
com os rótulos que o formulário e o card da listagem exibem:

| Valor | Rótulo |
| --- | --- |
| `active` | Ativa |
| `implementation` | Em implantação |
| `inactive` | Inativa |

O valor `review` ("Em análise") não existe mais — não há dado antigo a preservar,
porque as propriedades nunca saíram das fixtures locais. Quando o backend
assumir, confirmar se ele usa este mesmo vocabulário.

Duas regras diferentes cercam o status `inactive`, uma em cada operação:

- **Cadastro**: nascer inativa é privilégio do papel `admin`. Permissão para
  criar não basta — o RH cadastra apenas como `active` ou `implementation`.
- **Edição**: ninguém leva uma propriedade para `inactive` pelo formulário, nem
  o `admin`. Inativar é a ação "Inativar" da tela de detalhes
  (`inactivateProperty`); desativar uma unidade de carona com a correção de
  outro campo seria um efeito colateral escondido dentro de "Salvar alterações".

Nos dois casos a interface esconde a opção e o serviço recusa, porque as funções
são chamáveis direto. **No backend real essa autorização precisa ser validada no
servidor** — o que o app faz aqui é só evitar oferecer o que seria negado.

`details.field` é o que permite ao formulário levar o usuário de volta à etapa
do campo recusado. A região não é preenchida pelo usuário: vem do estado
escolhido, no mesmo vocabulário do filtro de região da listagem.

### Setores

`src/services/mocks/fixtures/sectors-fixtures.js` traz 20 setores, cada um com
`id`, `name`, `type` (`operational`, `administrative`, `support`), `presence`
(`hotels` ou `headquarters`; nenhum setor fica nos dois), `propertiesCount`,
`collaboratorsCount` e `status` (`active`, `inactive`).

`presence` e `propertiesCount` são contados a partir das propriedades de
`properties-fixtures.js` que listam o setor (24 hotéis e 6 sedes). Alguns
setores só existem nas unidades maiores — Manutenção e Lavanderia nos hotéis,
Operações, Jurídico e Controladoria nas sedes —, por isso as contagens variam.

Os colaboradores são fixos e seguem a proporção da rede: cerca de 1600 nos
setores operacionais dos hotéis (Recepção, Governança e Copa), 200 nos setores
das sedes e poucos nos de apoio (Manutenção, Lavanderia, Tecnologia e
Operações). O Comercial é dividido em Atendimento, Tarifário, Consistência e
Grupos e Eventos, todos só nas sedes, assim como Reservas, Eventos, Compras,
Tecnologia e Recursos Humanos.

- `listSectors({ page, pageSize, search, filters })`: mesmo formato paginado de
  `listProperties`. A busca é pelo nome, ignorando caixa e acento; os filtros são
  `presence` e `type`. Página fora do intervalo cai na última.
- `getSectorPresenceRanking({ metric, limit })`: todos os setores **ativos**
  (ou os `limit` primeiros), do maior para o menor por `propertiesCount` (o
  padrão) ou `collaboratorsCount` (`"collaborators"`), com `max` para a escala.
  O gráfico mostra 6 linhas por vez e rola o restante. Métrica desconhecida cai
  em propriedades.
- `exportSectorsReport({ search, filters })`: monta um CSV (separado por `;`)
  com todos os setores que a busca e os filtros selecionam, sem paginar, e
  devolve `fileName`, `mimeType`, `totalItems` e `content`. A tela só confirma a
  geração: salvar ou compartilhar o arquivo depende do endpoint real.

Nenhuma das três tem cenário de erro determinístico; a tela trata rejeições
mesmo assim.

### Usuários (TASK-USER-008)

`src/services/users/users-service.js` segue as operações do contrato de Usuários
do `docs-sura` (`listUsers`, `getUser`, `inactivateUser`, `inviteUser`,
`listInvitations`, `resendInvitation` e `cancelInvitation`), com o contexto de
quem pergunta (`{ roles, userId }`) no segundo argumento. O backend ainda não
expõe essas operações (TASK-USER-005, 006 e 007), então a fachada usa o mock
nos dois modos.

Duas operações não existem no contrato e só servem ao mock até as fontes
definirem o caminho:

- `getInvitationOptions(context)`: escopo da permissão de convite e as
  propriedades, setores e cargos ativos convidáveis. O escopo de cada conta de
  teste está em `MOCK_INVITATION_SCOPES`.
- `getUserFilterOptions()`: propriedades, setores e cargos dos filtros da lista.

Os dados ficam em `fixtures/users-fixtures.js`: cerca de 30 usuários ligados às
propriedades e setores das outras fixtures, convites e um cadastro pendente. Os
convites são datados a partir do início da execução, então "pendente" está
sempre dentro do prazo e "expirado" sempre fora dele.

| Cenário | Como reproduzir | Resultado |
| --- | --- | --- |
| Inativos só com filtro | Lista sem filtro de situação | Inativos e convites cancelados não aparecem |
| CPF e endereço restritos | Detalhe com `gestor@sura.test` | Os dois campos não vêm na resposta |
| Último responsável | Inativar **Ana Prado** | 409 `USER_IS_LAST_PROPERTY_MANAGER`, com `details.propertyIds` |
| Inativação indisponível | Inativar **Paulo Indisponível** | 503 `SERVICE_UNAVAILABLE`; o usuário continua ativo |
| Motivo ausente | Inativar sem motivo | 400 `VALIDATION_ERROR`, `details.field: "reason"` |
| E-mail já usado | Convidar `carlos.menezes@redeandrade.com.br` ou `debora.campos@gmail.com` | 409 `USER_EMAIL_ALREADY_IN_USE` |
| Convite pendente | Convidar `ana.lima@gmail.com` | 409 `USER_INVITATION_ALREADY_PENDING` |
| Usuário inativo | Convidar `joao.pereira@redeandrade.com.br` | 409 `USER_EMAIL_BELONGS_TO_INACTIVE_USER` |
| Convite cancelado | Convidar `convite.cancelado@gmail.com` | Aceito: o registro volta a `invited` |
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
| CEP encontrado | `80010-000`, `01310-100` ou `69005-000` | Rua, bairro e cidade/UF preenchidos e travados |
| CEP de cidade com CEP único | `85960-000` | Só cidade/UF preenchida e travada; rua e bairro livres |
| CEP não encontrado | Qualquer outro CEP com 8 dígitos | `ADDRESS_NOT_FOUND`: preenchimento manual liberado |
| CPF já usado | CPF de um usuário que já concluiu o cadastro nesta execução | 409 `USER_CPF_ALREADY_IN_USE` |
| Foto recusada | Arquivo cujo nome contém "recusad" | A verificação devolve `rejected` |

A primeira consulta de perfil (`getMyProfile`) depois da troca de senha passa o
convidado a `registration_pending`, como no ADR-026.

### Arquivos

O mock segue o [contrato de Arquivos](https://github.com/SURA-Team/docs-sura/blob/main/docs/04-contratos/openapi/arquivos.openapi.yaml)
e serve às telas da
[TASK-ARQ-005](https://github.com/SURA-Team/docs-sura/blob/main/docs/09-tasks/frontend/task-arq-005-telas-de-arquivos.md).
`src/services/mocks/fixtures/files-fixtures.js` traz 18 imagens liberadas, dois
arquivos de cenário que aparecem na busca e dois que só abrem pelo endereço
direto. As imagens servidas são as fotos locais das propriedades.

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
| Liberação | Enviar uma imagem qualquer | `quarantined` e, depois de 20 vezes a latência (5 s no padrão), `released`; o arquivo passa a aparecer na busca |
| Recusa na verificação | Nome do arquivo com `recusad` | `removed` depois do mesmo intervalo |
| Falha no envio do conteúdo | Nome do arquivo com `falha-envio` | `NETWORK_ERROR` no envio do binário; o registro criado fica órfão |
| Tipo ou tamanho recusado | Escolher um arquivo que não seja JPEG, PNG, WebP ou HEIC, ou acima de 10 MB | O app recusa antes de enviar; o mock também responde `VALIDATION_ERROR` em `contentType` ou `sizeBytes` |
| Acesso expirado | Abrir "Teste – acesso que expira em 30 s" | O acesso de leitura vale 30 s, em vez dos 15 minutos do ADR-015 |
| Falha ao carregar a pré-visualização | Abrir "Teste – falha ao carregar" | HTTP 503 em `getFilePreviewUrl` |
| Em verificação | Abrir `/files/file-em-verificacao` | `getFilePreviewUrl` responde 409 `FILE_IN_QUARANTINE` |
| Arquivo indisponível | Abrir `/files/file-removido` ou um identificador inexistente | HTTP 404 `FILE_NOT_FOUND` |

A busca devolve só arquivos `released`: removidos e fotos de perfil nunca
aparecem, como no contrato, e os em verificação também ficam de fora enquanto a
pendência da TASK-ARQ-004 não for decidida. O nome do responsável pelo envio sai
de `MOCK_FILE_UPLOADERS`; no contrato ele pertence ao Serviço de Usuários.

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
  fixtures/property-users-fixtures.js usuários vinculados, gerados pela contagem
  fixtures/sectors-fixtures.js        dataset de setores e vocabulário (tipo, presença, status)
  fixtures/users-fixtures.js          usuários, convites, cargos e escopo do convite
  fixtures/files-fixtures.js          arquivos, responsáveis pelo envio e cenários
src/services/auth/
  auth-service.js                     fachada pública: escolhe entre API e mock
  auth-service.api.js                 implementação real (HTTP)
  auth-service.mock.js                implementação mockada
  parse-session-response.js           montagem da sessão, compartilhada pelas duas
src/services/properties/
  properties-service.js               fachada pública
  properties-service.mock.js          implementação local
src/services/permissions/
  permissions-service.js              fachada pública
  permissions-service.mock.js         implementação local
src/services/sectors/
  sectors-service.js                  fachada pública
  sectors-service.mock.js             implementação local
src/services/files/
  files-service.js                    fachada pública: escolhe entre API e mock
  files-service.api.js                implementação real (HTTP e envio pela URL assinada)
  files-service.mock.js               implementação mockada
  file-types.js                       vocabulário do contrato (situações, tipos, limites)
```

A decisão entre mock e API real acontece **apenas** em
`src/services/service-mode.js`, consumido pela fachada do serviço. Telas,
componentes, hooks e providers não contêm nenhuma condicional de modo e
continuam importando os mesmos módulos de sempre, com as mesmas assinaturas:

- `login({ email, password })`
- `forgotPassword({ email })`
- `resetPassword({ resetToken, newPassword })`
- `listProperties({ page, pageSize, search, filters })`
- `getPropertyFormOptions()`
- `searchPropertyManagers({ query, limit })`
- `createProperty(values, { roles })`
- `updateProperty(id, values, { roles })`
- `inactivateProperty(id, { roles })`
- `listPropertyLinkedUsers(propertyId, { roles })`
- `inactivateLinkedUsers(propertyId, userIds, { roles })`
- `moveLinkedUsers(propertyId, userIds, targetPropertyId, { roles })`
- `getUserPermissions({ roles })`
- `listSectors({ page, pageSize, search, filters })`
- `getSectorPresenceRanking({ metric, limit })`
- `exportSectorsReport({ search, filters })`
- `searchFiles(params, { roles })`
- `getFile(fileId, { roles })`
- `getFilePreviewUrl(fileId, { roles })`
- `sendFile({ uri, name, contentType, sizeBytes, purpose }, { roles, userId })`
- `getFileUploaderOptions({ roles })`

As implementações real e mockada de login compartilham
`parse-session-response.js`, então as duas produzem exatamente a mesma sessão
para o `AuthProvider`.

## O que continua real no modo mock

A persistência de sessão **não** é mockada. `expo-secure-store` no Android e iOS
e `sessionStorage` na web continuam sendo usados normalmente, porque são
armazenamento local do dispositivo e não dependem de rede.

## Limitações conhecidas

- O cadastro e a edição não enviam a foto a lugar nenhum: `createProperty` e
  `updateProperty` guardam apenas os campos que a listagem consome, e a URI
  escolhida pelo seletor fica na memória do formulário. O upload depende do
  endpoint real.
- `listProperties`, `getPropertyFormOptions`, `createProperty`,
  `updateProperty`, `inactivateProperty`, as operações de usuários vinculados,
  `getUserPermissions` e as operações de setores são dados locais: o backend
  ainda não expõe esses endpoints. Por isso essas fachadas usam a implementação local nos dois modos,
  e não alternam. Quando os endpoints existirem, basta criar `*-service.api.js` e
  trocar o re-export por `selectServiceImplementation`, como em
  `auth-service.js`. O contrato consumido pelas telas não muda.
- Não existe tela ou rota que receba o token de redefinição por deep link, então
  `resetPassword` ainda não é exercitado pela interface — apenas pelos testes.
- O mock não persiste alterações entre execuções: cada início do aplicativo volta
  ao estado inicial das fixtures. Uma propriedade criada vive só na memória da
  execução atual.
