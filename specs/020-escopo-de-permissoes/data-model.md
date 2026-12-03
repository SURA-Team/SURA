# Modelo de dados: Escopo das permissões no backend e no aplicativo

**Spec**: [spec.md](spec.md) | **Plano**: [plan.md](plan.md) | **Pesquisa**: [research.md](research.md)

Nenhuma tabela, coluna ou migração nova. A spec usa dados que já existem e acrescenta um tipo derivado, o alcance, que não é gravado.

## Dados existentes usados

| Dado | Onde fica | Uso nesta spec |
| --- | --- | --- |
| Concessão (`role_permissions`: perfil, permissão e `scope` opcional) | Banco do `users-api` | Origem do escopo. Chega aos serviços pela Auth API, em `GET /auth/me/permissions` (`code` e `scope`) |
| Catálogo (`permissions.allowed_scopes`) | Banco do `users-api`, registrado por cada serviço | Passa a ter os escopos aceitos da spec (FR-007). A atualização é feita pelo registro do catálogo, sem migração (pesquisa, D10) |
| Vínculo oficial (`user_official_links`: `user_id`, `property_id`, `sector_id` e `job_title_id`) | Banco do `users-api` | Base do alcance de quem faz a requisição. O convidado tem nele o vínculo indicado no convite; o inativo não tem vínculo |

## Escopos aceitos por permissão (FR-007)

| Permissão | Serviço | Escopos aceitos |
| --- | --- | --- |
| `structures.properties.read` | `org-api` | `property` |
| `structures.properties.manage` | `org-api` | `property` |
| `structures.propertySectorManagers.update` | `org-api` (declarada nesta spec) | `property` |
| `structures.history.read` | `org-api` (declarada nesta spec) | `property` |
| Demais `structures.*` | `org-api` | Nenhum |
| `users.users.read` | `users-api` | `property` e `sector` |
| `users.invitations.create` | `users-api` | `property` e `sector` (já registrado) |
| `users.users.transfer` | `users-api` | `property` e `sector` (já registrado) |
| `users.links.read` | `users-api` | `property` |
| Demais `users.*` | `users-api` | Nenhum |
| `files.*` | `files-api` | Nenhum (sem mudança) |

A fonte desses valores é a [Matriz de Permissões — Estrutura Organizacional](../../docs/03-modulos/estrutura-organizacional/matriz-de-permissoes.md), a [Matriz de Permissões — Usuários](../../docs/03-modulos/usuarios/matriz-de-permissoes.md) e o ADR-036. A tabela só os reúne para a implementação.

## Alcance (derivado, não gravado)

O alcance de quem faz a requisição, para uma permissão, é calculado a cada requisição a partir das concessões e do vínculo oficial:

| Concessões da permissão | Vínculo oficial | Alcance |
| --- | --- | --- |
| Alguma sem escopo | Qualquer | Irrestrito |
| Só com escopo | Ausente | Nenhum: a operação responde 403 (FR-011) |
| Só com escopo, com `property` | Presente | A propriedade do vínculo |
| Só com escopo, com `sector` | Presente | O par propriedade e setor do vínculo (FR-012) |
| `property` e `sector`, por perfis diferentes | Presente | A soma dos dois, que na prática é a propriedade |

Regras derivadas:

- o usuário inativo não tem vínculo oficial e fica fora de qualquer alcance (FR-009);
- o histórico do setor e o do cargo não pertencem a uma propriedade e ficam fora de qualquer alcance com escopo (FR-009);
- candidato a responsável com a concessão só com escopo: só na propriedade do próprio vínculo e quando a propriedade é informada (FR-011).

## Resposta nova: `UserOfficialLink`

Operação interna `getUserOfficialLink` do [Contrato OpenAPI de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml): `id` e, quando houver vínculo, `officialLink` com `propertyId`, `sectorId` e `jobTitleId`. Sem nomes e sem dados pessoais. O `org-api` não guarda a resposta.

## Aplicativo

| Dado | Origem | Forma no aplicativo |
| --- | --- | --- |
| Concessões | `GET /auth/me/permissions` | Lista de `{ code, scope }`; `scope` ausente quando não há escopo |
| Vínculo da própria pessoa | `GET /users/me` (`officialLink`) | `{ propertyId, sectorId }`, carregado só quando alguma concessão tem escopo |

Nada disso é gravado no dispositivo: os dois são lidos a cada sessão, como as permissões hoje.
