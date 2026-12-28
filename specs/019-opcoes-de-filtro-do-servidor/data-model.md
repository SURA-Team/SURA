# Modelo de dados: Opções de filtro e situação "Todas" vindas do servidor

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Data**: 2026-12-10

Nenhuma tabela, coluna ou migração nova: tudo é leitura. Os esquemas de resposta estão nos contratos oficiais e não são copiados aqui; esta página descreve as estruturas internas e as regras de montagem.

## 1. `StatusFilter` (`org-api`, domínio)

| Item | Valor |
| --- | --- |
| Arquivo | `services/org-api/src/org_api/domain/status_filter.py` (dono: SPEC-006; ver [research D1](research.md#d1-statusall-em-listproperties-e-o-statusfilter)) |
| Membros | `ALL = "all"`, `ACTIVE = "active"`, `INACTIVE = "inactive"` |
| Contrato | esquema `StatusFilter` do [Contrato OpenAPI — Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) |

Tradução na consulta de propriedades (`PropertyQuery.status: StatusFilter | None`):

| `status` recebido | Condição no repositório | Regra |
| --- | --- | --- |
| omitido | situação diferente de `inactive` | `RN-ORG-169`, comportamento atual |
| `active` | situação igual a `active` | `RN-ORG-168` |
| `inactive` | situação igual a `inactive` | `RN-ORG-167` |
| `all` | sem condição de situação | ADR-048, item 2 |
| outro valor, `implementation` ou repetido | HTTP 400 `VALIDATION_ERROR` antes do repositório | ADR-011 e [research D2](research.md#d2-parâmetro-status-repetido) |

A contagem de `pagination.totalItems` e o cálculo de `totalPages` usam a mesma condição da página, junto com o escopo (SPEC-020) e os demais filtros.

## 2. Estrutura ativa (`org-api` → `users-api`)

Resposta de `getActiveStructureTree` (esquema `ActiveStructureTree` do contrato de Estrutura Organizacional). Só registros ativos.

| Lista | Campos | Origem no `org-api` |
| --- | --- | --- |
| `properties` | `id`, `name`, `type` | propriedades com situação `active` |
| `propertyTypeSectors` | `type`, `sectorIds` | vínculo tipo de propriedade → setor (ADR-017), só setores ativos |
| `sectors` | `id`, `name`, `jobTitleIds` | setores ativos e a lista de cargos de cada um, só cargos ativos |
| `jobTitles` | `id`, `name`, `parentJobTitleId` | cargos ativos e o cargo superior; superior ausente ou inativo vira `null` |

Ordem: cada lista por nome, alfabética; `sectorIds` e `jobTitleIds`, na ordem do nome do item referenciado.

## 3. Alcance de quem consulta (`users-api`)

Já existe: `Reach` em `domain/scope.py` (SPEC-020), resolvido por `resolve_reach(principal, permissão, links)`, mais o vínculo oficial de quem consulta (`OfficialLinkIds`: `property_id`, `sector_id`, `job_title_id`). Nada novo é gravado: o alcance é calculado a cada requisição.

| Permissão | Operação |
| --- | --- |
| `users.users.read` | `getUserFilterOptions` |
| `users.invitations.create` | `getInvitationOptions` |
| `users.users.transfer` | `getUserTransferOptions` |

## 4. Opções (`users-api`, domínio)

Função pura nova em `services/users-api/src/users_api/domain/structure_options.py`:

```text
build_structure_options(tree, reach, restrict_job_titles) -> StructureOptions
```

- `tree`: a estrutura ativa (seção 2), já convertida em objetos de domínio pelo cliente.
- `reach`: o alcance (seção 3).
- `restrict_job_titles`: verdadeiro no convite e na transferência (trava de cargo inferior do ADR-030); falso no filtro.

Regras, na ordem:

1. **Propriedades.** Sem restrição, todas de `tree.properties`. Com `property` em algum perfil, só a do vínculo; com só `sector`, também só a do vínculo. Se a propriedade do vínculo não está ativa, a lista fica vazia.
2. **Setores de cada propriedade.** Os de `propertyTypeSectors` do tipo dela. Com só `sector` (sem `property` nem concessão sem escopo), só o setor do vínculo, se estiver entre eles.
3. **Cargos de cada setor.** Os de `jobTitleIds` do setor. Com escopo e `restrict_job_titles`, só os descendentes do cargo de quem consulta (seção 5).
4. **`fixed`.** Sem restrição: ambos `null`. Restrito, com `property` em algum perfil: `propertyId` do vínculo. Só `sector`: `propertyId` e `sectorId` do vínculo.
5. **Ramos vazios** ficam na árvore com a lista vazia ([research D7](research.md#d7-ramo-sem-opções-no-alcance)).
6. **Ordem.** A da estrutura ativa (alfabética).

Estrutura devolvida (igual ao esquema `StructureOptions` do contrato de Usuários):

| Campo | Tipo | Observação |
| --- | --- | --- |
| `fixed.propertyId` | texto ou `null` | |
| `fixed.sectorId` | texto ou `null` | |
| `properties[]` | `id`, `name`, `sectors[]` | |
| `sectors[]` | `id`, `name`, `jobTitles[]` | |
| `jobTitles[]` | `id`, `name` | `NamedRef` |

Na transferência (`TransferOptions`), mais `currentLink`: o `OfficialLinkDetail` do usuário transferido, com os nomes tirados da mesma estrutura ativa quando os registros estão ativos e de `names` (consulta já usada por `getUser`) quando algum deles foi inativado; `null` para o usuário sem vínculo oficial.

## 5. Hierarquia de cargos

Mapa `parentJobTitleId` montado da lista `jobTitles`. "Inferior a X" = ter X na cadeia de superiores (sem incluir o próprio X). É o mesmo critério das travas que já existem (`_require_lower_job_title` no convite e `above` na transferência), que consultam `getJobTitleAncestors` por cargo; aqui a cadeia sai da resposta única. Um ciclo, que o `org-api` impede, encerra a subida para não entrar em laço.

## 6. Recusas da transferência antes das opções

Ordem, conforme [research D8](research.md#d8-recusas-de-getusertransferoptions-antes-das-opções):

1. `users.users.transfer` com ou sem escopo; só com escopo e sem vínculo oficial → 403.
2. Usuário inexistente → 404 sem escopo; 403 com escopo.
3. Situação `inactive` → 409 `USER_ALREADY_INACTIVE`; `invited`, `invitation_expired` ou `invitation_cancelled` → 409 `USER_INVALID_STATE`.
4. Transferido com o `admin` e quem consulta sem o `admin` → 403.
5. Quem consulta sem o `admin`: o cargo atual do transferido precisa ser inferior ao dele → senão 403.
6. Com escopo: a origem precisa estar no alcance → senão 403.
7. Estrutura ativa (503 se indisponível) e corte (seção 4).

## 7. Formato no aplicativo

O adaptador `apps/mobile/src/services/users/structure-options.js` converte a resposta do contrato no formato que as telas já usam:

| Contrato | Aplicativo |
| --- | --- |
| `fixed` (campos não nulos) | `scope: { propertyId?, sectorId? }` |
| `properties` | `properties` (mesma árvore) |
| `currentLink` | `current` (`{ property, sector, jobTitle }` ou `null`) |
| árvore, no filtro | `properties`, `sectors` e `jobTitles` planos, sem repetição, em ordem alfabética |
