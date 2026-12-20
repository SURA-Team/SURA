# Modelo de dados: Histórico de propriedades, setores e cargos

Banco do `org-api` (ADR-001). Regras de imutabilidade, nomes e transação: ADR-058 (PR #204) e [pesquisa](research.md), D1 a D6. Nenhuma tabela existente muda.

## Tabela `structure_history_entries`

| Coluna | Tipo | Nulo | Conteúdo |
| --- | --- | --- | --- |
| `sequence` | `BIGINT` gerado, chave primária | Não | Ordem de gravação; desempata itens do mesmo instante. Não sai na API |
| `id` | `VARCHAR(64)`, único | Não | Identificador do item (`HistoryEntry.id`), UUID |
| `target_type` | `VARCHAR(32)` | Não | `property`, `sector`, `propertySector` ou `jobTitle` |
| `property_id` | `VARCHAR(64)` | Sim | Preenchido em `property` e `propertySector` |
| `sector_id` | `VARCHAR(64)` | Sim | Preenchido em `sector` e `propertySector` |
| `job_title_id` | `VARCHAR(64)` | Sim | Preenchido em `jobTitle` |
| `action` | `VARCHAR(32)` | Não | `created`, `updated`, `inactivated`, `activated`, `managersChanged` ou `linksChanged` |
| `origin` | `VARCHAR(64)` | Sim | Origem do efeito automático (D4) |
| `occurred_at` | `TIMESTAMPTZ` | Não | Instante da alteração, o mesmo gravado no registro |
| `actor_id` | `VARCHAR(64)` | Não | Quem fez; no efeito de transferência ou inativação, `requestedBy` |
| `actor_name` | `TEXT` | Sim | Nome naquele momento; nulo quando não foi possível obter |
| `changes` | `JSONB` (`JSON` no SQLite) | Não | Lista de campos alterados; `[]` no cadastro, na inativação e na reativação |
| `reason` | `TEXT` | Sim | Motivo digitado; nenhuma operação o recebe hoje, sempre nulo |

O tamanho dos identificadores acompanha o das tabelas de origem.

**Restrições**

- `CHECK` de `target_type`, `action` e `origin` com os valores acima.
- `CHECK` da chave: cada `target_type` preenche só as colunas indicadas na tabela.
- Sem chave estrangeira: o histórico sobrevive à exclusão do cargo.

**Índices parciais**, um por tipo, todos terminados em `occurred_at DESC, sequence DESC`:

| Tipo | Colunas iniciais |
| --- | --- |
| `property` | `property_id` |
| `sector` | `sector_id` |
| `propertySector` | `property_id, sector_id` |
| `jobTitle` | `job_title_id` |

**Imutabilidade**, só no PostgreSQL (ADR-058): função `refuse_structure_history_change()`, gatilho por linha em `UPDATE` e `DELETE`, gatilho por instrução em `TRUNCATE`, e `REVOKE UPDATE, DELETE, TRUNCATE` de `PUBLIC` e do papel da aplicação.

**Migração**: `services/org-api/alembic/versions/20261213_spec012a_structure_history.py`. Nada é preenchido a partir da auditoria nem da migração da SPEC-005.

## Item de `changes`

```json
{
  "field": "managers",
  "previousValue": ["user-021"],
  "newValue": ["user-010", "user-021"],
  "previousReferences": [{ "id": "user-021", "name": "Paulo Lima" }],
  "newReferences": [
    { "id": "user-010", "name": "Marina Souza" },
    { "id": "user-021", "name": "Paulo Lima" }
  ]
}
```

`previousReferences` e `newReferences` só existem em `managers`, `sectors`, `jobTitles` e `parentJobTitleId`. Em `propertyTypes`, os valores são códigos.

## Tipos do domínio (`domain/history.py`)

| Tipo | Papel |
| --- | --- |
| `HistoryAction`, `HistoryOrigin` | Valores do contrato |
| `HistoryActor` | `id` e `name`, que pode ser nulo |
| `HistoryReference` | `id` e `name` |
| `FieldChange` | `field`, valor anterior, valor novo e referências |
| `HistoryEntry` | Item pronto para gravar, com o registro afetado |
| `HistoryFilter` | Período e ação |

`HistoryTarget`, de `domain/scope.py`, já existe e é reaproveitado.

## Regras

1. O item só é inserido na transação da alteração, pelo `HistoryRecorder` (FR-001).
2. Campo igual ao anterior não entra em `changes`; edição sem campo alterado não gera item.
3. Senha, token e segredo nunca entram (ADR-029): os campos aceitos são a lista fechada de D5 e D6.
4. Os itens de um registro vêm do mais novo ao mais antigo, por `occurred_at` e `sequence`.
5. A leitura não consulta outro serviço (FR-014), salvo o vínculo de quem tem a permissão só com escopo (ADR-007).

## Leitura do histórico do setor na propriedade

```text
(target_type = 'sector' e sector_id = S)
ou (target_type = 'propertySector' e property_id = P e sector_id = S)
```
