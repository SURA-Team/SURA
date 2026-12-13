# Modelo de dados: Usuários — lista, convite, detalhe e inativação

**Spec**: [spec.md](spec.md) | **Pesquisa**: [research.md](research.md)

Nenhuma tabela, coluna ou migração. O que muda são os objetos de leitura do `users-api` e o estado de tela do aplicativo. Os formatos públicos ficam no [Contrato OpenAPI de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml).

## 1. Objetos de leitura do `users-api`

### `UserRecord` (`domain/user_query.py`, alterado)

| Campo | Tipo | Regra |
| --- | --- | --- |
| `phone` | texto ou nulo, novo | Lido de `users.phone`, só com os dígitos (SPEC-021). Sai em `phone` ou `maskedPhone` (D3) |

### `Inviter` (`domain/invitation.py`, alterado)

| Campo | Tipo | Regra |
| --- | --- | --- |
| `name_is_email` | booleano, novo, padrão falso | Verdadeiro quando, sem nome, `name` recebeu o e-mail de quem convidou. Diz ao apresentador que o valor segue a regra do e-mail (D3) |

### `UserSearch` (`domain/user_query.py`, alterado)

| Campo | Tipo | Regra |
| --- | --- | --- |
| `statuses` | conjunto de `UserStatus` ou nulo; substitui `status` | Nulo: todas menos `inactive` (`RN-ORG-167`, DEC-072 q6). Preenchido: só as do conjunto |
| `search_email` | booleano, novo, padrão falso | Falso: `text` é procurado só no nome. Verdadeiro: também no e-mail (D4) |

### `UserStatusFilter` (`domain/user_query.py`, novo)

Os sete valores de `UserStatus` e `pendingInvitation`. `statuses_of(filter)`:

| Valor | Conjunto |
| --- | --- |
| `pendingInvitation` | `invited` e `invitation_expired` |
| Qualquer outro | A própria situação |

A regra do convidado sem envio concluído (`_VISIBLE`) continua valendo para o agregado.

## 2. Máscaras (`domain/personal_data.py`, novo)

Formatos do ADR-055, item 4 (PR #205), e do FR-026.

| Função | Entrada | Saída | Fora do formato |
| --- | --- | --- | --- |
| `mask_cpf` | 11 dígitos | `***.982.247-**` | Nulo: o campo é omitido |
| `mask_email` | `nome@dominio` | `a***@exemplo.com`, sempre com 3 asteriscos | Sem `@` ou com nome vazio: nulo |
| `mask_phone` | 11 dígitos (celular) | `(41) *****-8888` | Nulo |
| `mask_phone` | 10 dígitos (fixo) | `(41) ****-8888` | Nulo |

`can_see_full_data(principal, user_id)`: verdadeiro com `users.personalData.read` sem escopo ou quando `principal.user_id` é `user_id`.

| Quem pergunta | `cpf`, `email`, `phone` | `maskedCpf`, `maskedEmail`, `maskedPhone` | `address` |
| --- | --- | --- | --- |
| Com a permissão | Preenchidos | Omitidos | No detalhe |
| A própria pessoa | Preenchidos | Omitidos | No detalhe |
| Os demais | Omitidos | Preenchidos quando o dado existe | Omitido |

## 3. Estado de tela do aplicativo

### Escopo do convite (`features/users/invitation-scope.js`, novo)

`{ propertyId?, sectorId? }`, pela tabela do [research D6](research.md#d6-escopo-do-convite-sem-operação-nova).

### Lista (`features/users/user-list-pages.js` e `user-list-model.js`)

| Estado | Conteúdo |
| --- | --- |
| Páginas carregadas | `items` sem repetição, `loadedPages`, `pagination` da última resposta |
| Carregando mais | Separado do carregamento inicial: o botão mostra "Carregando…" e os cards ficam |
| Erro ao carregar mais | Separado do erro inicial: os cards ficam, e o alerta repete só a página que falhou |
| Ordem | `sortBy` (`name` ou `createdAt`) e `sortOrder`; não é guardada ao sair (DOC-056) |
| Rascunho dos filtros | Situação, propriedade, setor, cargo e período; só vira filtro aplicado em "Ver N usuários" |

Trocar busca, filtros ou ordem volta à primeira página e descarta a resposta de um pedido anterior que chegue depois.

### Resultado do envio (convite e inativação)

| Situação | Origem | Convite | Inativação |
| --- | --- | --- | --- |
| Sem internet | `isNetworkFailure(error)` | USR 15.35 | USR 15.55 |
| Indisponível ou outra falha | Demais erros sem tratamento próprio | USR 15.34 | USR 15.51 |
| Recusa com tratamento próprio | Código do contrato | Campo ou pop-up | Campo, bloco "Novo principal" ou pop-up |

Em nenhuma delas o resultado aparece como concluído (FR-023).
