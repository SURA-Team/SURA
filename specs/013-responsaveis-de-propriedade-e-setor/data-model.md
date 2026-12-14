# Modelo de dados: Responsáveis de propriedade e de setor

**Spec**: [spec.md](spec.md) | **Pesquisa**: [research.md](research.md)

Só o banco do `org-api` muda (ADR-001). O `users-api` não ganha tabela nem coluna: os dados das pessoas continuam lá, e a responsabilidade é de Estrutura Organizacional.

## Entidades

### Responsável da propriedade (`property_managers`, nova)

| Campo | Tipo | Regras |
| --- | --- | --- |
| `property_id` | texto (64), FK para `properties.id` | Parte da chave primária |
| `user_id` | texto (64) | Parte da chave primária. Identificador do Serviço de Usuários, sem chave estrangeira entre bancos (princípio III) |
| `is_primary` | booleano | Índice único parcial em `property_id` onde `is_primary` é verdadeiro: no máximo um principal por propriedade |
| `started_at` | data e hora com fuso | Início da responsabilidade |

Índice em `user_id`, para a transferência e a inativação acharem as propriedades do usuário.

Regras do domínio (a tabela não as garante sozinha):

- propriedade `active`: de 1 a 5 responsáveis, com exatamente um principal (`RN-ORG-31`, `RN-ORG-34`, FR-011);
- propriedade `inactive`: nenhum responsável (`RN-ORG-40`). A inativação da propriedade apaga as linhas e grava o encerramento no histórico e na auditoria (`RN-ORG-21`);
- um usuário aparece no máximo uma vez por propriedade (chave primária);
- um único responsável é sempre o principal (`RN-ORG-35`).

### Operação aplicada (`property_manager_changes`, nova)

Guarda o resultado das operações internas para a idempotência (D5).

| Campo | Tipo | Regras |
| --- | --- | --- |
| `operation_id` | texto (64), chave primária | `transferId` ou `inactivationId` do Serviço de Usuários |
| `user_id` | texto (64) | Usuário transferido ou inativado |
| `kind` | texto (16) | `transfer` ou `inactivation` |
| `request_hash` | texto (64) | Resumo da operação: `userId`, `kind`, `originPropertyId` e `destinationPropertyId`, sem `requestedBy` e `primaryManagers`, para a retomada por outra pessoa ou sem a escolha do principal (revisão do QA no #150). Mesma chave com outro resumo dá 409 |
| `result` | JSON | Efeitos aplicados e avisos, devolvidos de novo na repetição |
| `created_at` | data e hora com fuso | |

### Propriedade (`properties`, alterada)

- Sai a coluna `manager_id`. Os responsáveis passam a ficar em `property_managers`.
- `version` passa a ser incrementada também quando a lista de responsáveis muda (D8).

### Histórico da propriedade

A entrada `managersChanged` (enum `HistoryAction` do contrato) registra, em cada mudança da lista: quem fez, quando, a lista anterior e a nova (identificadores e principal) e a origem. A tabela do histórico é a da SPEC-012 (D8).

## Migração (Alembic, `org-api`)

1. Cria `property_managers` e `property_manager_changes`.
2. Copia `properties.manager_id` das propriedades não inativas (`active`; a migração roda depois da `20261202_org052a` da SPEC-005, que já passou a `active` as propriedades em `implementation`) com o valor preenchido para `property_managers`, com `is_primary` verdadeiro e `started_at` igual a `properties.updated_at`.
3. Remove `properties.manager_id`.

O `downgrade` recria a coluna, preenche com o principal de cada propriedade e remove as tabelas novas. Os adicionais se perdem no `downgrade`, que só serve para desfazer a implantação antes de haver adicionais. A migração altera dado já salvo e por isso está no ADR-040.

## Estados e transições da lista

```text
propriedade ativa ── edição / reativação ──► lista nova (1 a 5, um principal)
propriedade ativa ── inativação da propriedade ──► sem responsáveis
propriedade inativa ── reativação ──► lista nova (1 a 5, um principal)
responsável ── inativação do usuário ──► encerrado em todas as propriedades
responsável pela origem ── transferência para outra propriedade ──► encerrado na origem; adicional no destino, se houver vaga
```

Em toda transição que encerra o principal e mantém outros responsáveis, o novo principal vem na mesma requisição (FR-013). O servidor não promove ninguém (`RN-ORG-38`).
