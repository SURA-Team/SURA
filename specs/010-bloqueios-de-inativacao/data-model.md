# Modelo de dados: Bloqueios de inativação e cancelamento de convites

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Pesquisa**: [research.md](research.md)

Os nomes de tabela e coluna são os do código atual. As decisões estão na pesquisa, citadas por D1 a D25.

## Serviço de Usuários (`users-api`)

### Convite pendente

O convite pendente não é uma tabela própria: é o usuário em `users.status` igual a `invited` ou `invitation_expired`. O vínculo indicado no convite fica em `user_official_links` (`property_id`, `sector_id`, `job_title_id`), e quem convidou, em `users.invited_by`. Não muda nesta spec.

### Alvo de cancelamento e de contagem (novo, só no domínio)

Valor de domínio, sem tabela (D3 e D4).

| Campo | Tipo | Regra |
| --- | --- | --- |
| `property_ids` | conjunto de identificadores, opcional | De 1 a 1.000 |
| `sector_id` | identificador, opcional | — |
| `job_title_id` | identificador, opcional | — |

- O alvo precisa ter pelo menos um campo.
- Um usuário entra no alvo quando o vínculo dele corresponde a todos os campos informados.
- **Convites do alvo:** os usuários em `invited` ou `invitation_expired`.
- **Colaboradores do alvo:** os usuários em `active`, `registration_pending` ou `blocked`.

### `invitation_cancellations` (alterada, migração `user033a`)

Já existe, com um registro por cancelamento: `id`, `user_id`, `requested_by`, `requested_at` e `revoked_at`. Ganha colunas anuláveis, porque os cancelamentos individuais anteriores não as têm (D12):

| Coluna | Tipo | Regra |
| --- | --- | --- |
| `operation_key` | texto até 64, indexado | Chave da operação de Estrutura Organizacional (D5). Nula no cancelamento individual |
| `reason` | texto até 64 | Um destes: `property_inactivated`, `sector_inactivated`, `job_title_inactivated`, `sector_removed_from_property_type`, `job_title_removed_from_sector`. Nulo no cancelamento individual |
| `origin_operation` | texto até 64 | `operationId` de Estrutura Organizacional: `inactivateProperty`, `inactivateSector`, `inactivateJobTitle`, `replacePropertyTypeSectors` ou `replaceSectorJobTitles` |
| `origin_resource_type` | texto até 32 | `property`, `sector`, `job_title` ou `property_type` |
| `origin_resource_id` | texto até 255 | Identificador do recurso em Estrutura Organizacional |

- `requested_by` recebe o usuário que fez a operação em Estrutura Organizacional, lido do token encaminhado (D14).
- Com mais de 100 alvos, a chave dos blocos seguintes ganha o sufixo `:<n>` (D24).
- A coluna `operation_key` é única por usuário: um índice único em (`operation_key`, `user_id`) impede o registro duplicado na retomada.

### `user_official_links` (índices novos)

São criados índices em `sector_id` e em `job_title_id` (D12). Os dados não mudam.

### Ciclo do cancelamento em lote (D2)

```text
convite pendente (invited | invitation_expired)
   │  1. registro pendente em invitation_cancellations (operation_key, motivo, origem)
   │     — a situação não muda
   │  2. revokeTemporaryPassword na Auth API (Idempotency-Key = id do registro)
   │     — se falhar: 503; a situação continua pendente; o registro fica para a retomada
   ▼  3. situação → invitation_cancelled; revoked_at; evento cancelled; auditoria;
        envios incompletos do convite apagados (D23)
convite cancelado (invitation_cancelled)
```

Regras do ciclo:
- **Saiu da situação pendente entre os passos 1 e 3** (convite aceito ou cancelado por quem convidou): o registro pendente da chave é apagado, e o convite não entra na quantidade.
- **Cancelamento pendente de outra chave ou individual** para o mesmo usuário: é substituído, como no cancelamento individual atual.
- **Quantidade devolvida:** o número de registros confirmados com a chave, inclusive os confirmados em chamadas anteriores com a mesma chave (D5).

### `invitation_events`

O evento `cancelled` do cancelamento em lote leva em `details` os campos `reason`, `origin` (`operation`, `resourceType` e `resourceId`) e `operationKey`. A coluna `details` já é JSON, e o schema não muda.

## Serviço de Estrutura Organizacional (`org-api`)

Sem tabela, coluna ou migração nova. Mudam as gravações abaixo, cada uma numa transação única com o cancelamento antes da confirmação (D1).

| Operação | Gravação | Trava |
| --- | --- | --- |
| `inactivateProperty` | `properties`: situação `inactive`, versão + 1. `property_managers`: apagadas as linhas da propriedade, com `endedResponsibilities` na auditoria, como hoje (SPEC-013) | Linha da propriedade (`FOR UPDATE`) e `If-Match` |
| `inactivateSector` | `sectors`: situação `inactive`, versão + 1. `sector_job_titles` do setor apagadas, e `sector_job_title_versions` do setor com versão + 1 (D8) | Linha do setor (`FOR UPDATE`) e `If-Match` |
| `inactivateJobTitle` | `job_titles`: situação `inactive`. Os cargos com `parent_job_title_id` igual ao cargo passam ao superior dele (D7) | `pg_advisory_xact_lock(57001)` e a linha do cargo |
| `deleteJobTitle` | Religa os cargos de baixo (D7) e apaga o cargo. Não cancela convites | `pg_advisory_xact_lock(57001)` e a linha do cargo |
| `replacePropertyTypeSectors` | Substituição da lista e versão + 1, como hoje | Linha de versão (`FOR UPDATE`) e setores (`FOR SHARE`), como hoje |
| `replaceSectorJobTitles` | Substituição da lista e versão + 1, como hoje | Linha de versão (`FOR UPDATE`), setor e cargos (`FOR SHARE`), como hoje |

## Avaliação da operação (novo, só no domínio do `org-api`)

Valor devolvido por `assess_*` (D6), usado pela recusa e pela consulta prévia:

| Campo | Regra |
| --- | --- |
| `blocked` | Verdadeiro quando há impedimento |
| `code` | O código do 409 da operação, ou nulo |
| `details` | O mesmo `details` do 409, com as contagens de valor zero e `effects` |

Impedimentos e efeitos por operação (contrato de Estrutura Organizacional):

| Operação | Impede | Efeitos em `details.effects` |
| --- | --- | --- |
| Inativar propriedade | `linkedUsersCount` > 0 | `pendingInvitationsCount` |
| Inativar setor | Setor em algum tipo de propriedade (`propertyTypes`) | `pendingInvitationsCount` e `removedJobTitlesCount` |
| Inativar cargo | `linkedUsersCount` > 0 | `pendingInvitationsCount` e `subordinatesCount` |
| Excluir cargo | `sectorsCount` > 0 ou `linkedUsersCount` > 0 | — |
| Retirar setor do tipo | Algum par setor retirado e propriedade do tipo com `linkedUsersCount` > 0 | `pendingInvitationsCount`, por propriedade e no total |
| Retirar cargo do setor | Algum cargo retirado com `linkedUsersCount` > 0 no setor | `pendingInvitationsCount`, por cargo e no total |

## Efeitos da operação concluída (novo, só na resposta)

Nas cinco operações que cancelam convites, a resposta 200 traz, ao lado de `data`, o objeto `effects` (schema `CompletedOperationEffects`, D19). Não é gravado no `org-api`: vem da resposta de `cancelPendingInvitations`.

| Campo | Regra |
| --- | --- |
| `cancelledInvitationsCount` | Inteiro ≥ 0: a quantidade de convites cancelados com a `operationKey` da operação. Zero quando nada foi cancelado, inclusive na substituição de lista que só acrescenta. Sempre enviado pelo `org-api`; opcional no contrato, e o cliente trata a ausência como zero |
