# Modelo de dados: Transferência de colaboradores

Nenhuma tabela, coluna ou migração nova. O vínculo, o histórico e a auditoria são os da transferência individual, no `users-api`. O lote não é gravado: existe só na tela.

## No contrato

| Campo | Onde | Regra |
| --- | --- | --- |
| `expectedLink` | `TransferInput` (Usuários) | Opcional, `OfficialLink` completo. `null` e campo desconhecido são recusados com 400 (ADR-011). Diferente do vínculo atual: 409 `USER_LINK_CHANGED` ([D2](research.md#d2-expectedlink-em-transferinput-e-409-user_link_changed)) |
| `data` | `TransferEnvelope` (Usuários) | `User`, completo ou mascarado (ADR-055; [D3](research.md#d3-dados-pessoais-na-resposta-de-transferuser-adr-055-item-1)) |
| `pendingInvitationsCount` | resposta de `listPropertyLinkedUsers` (Estrutura) | Opcional, inteiro de 0 para cima. Só na primeira página, sem `sectorId` e sem `search` ([D5](research.md#d5-convites-pendentes-só-a-contagem-t18-e-dec-075-q2)) |

## No `users-api`

- `TransferRequest.expected_link`: `OfficialLinkIds` ou `None`.
- `UserLinkChangedError`, que vira 409 `USER_LINK_CHANGED`.

Ordem das conferências de `UserTransferService.transfer`: permissão, usuário e situação, trava do `admin`, destino igual, **vínculo esperado**, corpo, destino em Estrutura, alcance e travas, responsáveis, gravação. Só a conferência em negrito é nova.

## No aplicativo

### Selecionado

| Campo | Origem |
| --- | --- |
| `id`, `name` | `LinkedUser` |
| `sectorId`, `sectorName` | `LinkedUser.sector` |
| `jobTitleId`, `jobTitleName` | `LinkedUser.jobTitle`, que pode faltar |

### Lote

| Campo | Regra |
| --- | --- |
| `originPropertyId` | A propriedade da tela |
| `destination` | `{ id, name }`, sempre diferente da origem |
| `items` | Os selecionados, na ordem da seleção. Nunca vazio e sem repetição |
| `results` | Um por item |

Corpo de cada chamada: `propertyId` do destino, `sectorId` e `jobTitleId` do item, e `expectedLink` com a origem e os mesmos setor e cargo. Nunca leva `roles` nem `primaryManagers`.

### Resultado por colaborador

| Estado | Significado | Próximos |
| --- | --- | --- |
| `pending` | Ainda não enviado | `transferred`, `refused`, `notProcessed` |
| `transferred` | Confirmado pelo servidor; pode ter `warnings` | nenhum |
| `refused` | Recusado, com `reason` ([D8](research.md#d8-recusas-e-o-que-a-tela-diz)) | volta a `pending` em "Tentar novamente" |
| `notProcessed` | O lote parou antes; `unanswered` marca o que ficou sem resposta | volta a `pending` em "Tentar novamente", mantendo `unanswered` |

### Conclusão do lote

| Resultado | Tela |
| --- | --- |
| Todos `transferred` | PROP 18.20 |
| Algum `notProcessed` | PROP 18.22 |
| `transferred` e `refused` | PROP 18.21 |
| Todos `refused` | PROP 18.23 |

### Etapas da tela

`list` → `destination` → `confirm` → `sending` → `result`. De `result`, volta a `sending` (nova tentativa), à lista recarregada, sem a seleção dos transferidos, ou ao detalhe da propriedade. Em `sending`, "voltar" não faz nada.
