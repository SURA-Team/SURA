---
tipo: adr
status: aprovado
identificador: ADR-036
decisao: aceito
modulo: estrutura-organizacional
area: arquitetura
atualizado_em: 2026-11-16
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - modulo/estrutura-organizacional
  - area/arquitetura
---

# ADR-036 — Permissões dos responsáveis do setor na propriedade

| Campo | Valor |
| --- | --- |
| Status | Aceito |
| Data | 2026-11-16 |
| Decisores | Executor da [TASK-DOC-068](../../09-tasks/documentacao/task-doc-068-decidir-as-acoes-do-setor-na-propriedade.md) |
| Decisão no Suricato | Não há: é decisão de mão única de quem executa a Task, registrada neste ADR, conforme o [ADR-032 — Quem decide e como se aprova](ADR-032-quem-decide-e-como-se-aprova.md) |

## Contexto

A TASK-DOC-068 levou ao [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml) os responsáveis específicos do setor dentro de cada propriedade: `getPropertySector` e `getPropertySectorManagers` para consultar e `replacePropertySectorManagers` para substituir a lista, com o principal (`RN-ORG-38` e `RN-ORG-41` a `RN-ORG-54`). Faltava dizer quem pode alterar essa lista e quem pode ser escolhido para ela.

O executor decidiu em 2026-11-15 reaproveitar permissões existentes, sem criar permissão nova. Na revisão do PR #250, a revisora apontou que reaproveitar permissão também "toca em permissões", pelo teste de mão única do ADR-032, e pediu este ADR. Pediu ainda que ele registre que `structures.properties.update` não aceita escopo.

## Decisão

1. **Substituir os responsáveis do setor exige `structures.properties.update`**, a mesma permissão que edita, inativa e reativa a propriedade. Quem edita o responsável da propriedade também edita os responsáveis dos setores nela.
2. **Pode ser responsável do setor o usuário `active` com `structures.properties.manage`**, o mesmo critério do responsável da propriedade (`RN-ORG-53` e `RN-ORG-131`). A permissão continua sem autorizar operação nenhuma: só marca quem pode ser escolhido, e a escolha usa `listPropertyManagers` e `listPropertyManagerCandidates`.
3. **Consultar o setor na propriedade exige `structures.properties.read`**, com o escopo `property`, que limita a consulta à propriedade de quem consulta. `structures.sectors.read` não serve, porque não aceita escopo e liberaria o detalhe de qualquer propriedade.

Nenhuma permissão é criada, e o catálogo de permissões do código (`allowedScopes`) não muda.

## Consequências

- **Sem escopo na substituição.** A Matriz de Permissões declara `structures.properties.update` como "Nenhum" escopo aceito. Quem a tem troca os responsáveis de setor em qualquer propriedade, enquanto a leitura fica limitada pelo escopo `property`. No MVP o efeito é nulo, porque o único perfil é o `admin`, que já tem todas as permissões sem escopo (recorte do MVP da seção 1 da [Matriz de Permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md)). Quando houver perfis além do `admin`, um perfil que só deva editar a própria propriedade não poderá receber essa permissão.
- **Concessão conjunta.** Quem recebe `structures.properties.update` para editar a propriedade passa a poder trocar os responsáveis dos setores dela, e vice-versa. Não há como conceder uma coisa sem a outra.
- **Elegibilidade compartilhada.** Quem pode ser responsável da propriedade pode ser responsável de qualquer setor dela, e não há como separar os dois grupos.
- **Implementação.** A TASK-ORG-063 implementa as operações com essas permissões, sem registrar permissão nova no catálogo.

## Alternativas consideradas

- **Permissão nova, `structures.sectorManagers.update`, para a substituição.** Foi a primeira proposta da TASK-DOC-068, trocada em 2026-11-15. Daria concessão separada da edição da propriedade, mas entraria no catálogo de permissões do código, e a separação não tem uso no MVP, com só o perfil `admin`.
- **Permissão de elegibilidade própria para o responsável do setor.** Exigiria uma nova consulta de candidatos no Serviço de Usuários. Não foi escolhida porque `listPropertyManagers` e `listPropertyManagerCandidates` já atendem.

Não foi avaliado aceitar o escopo `property` em `structures.properties.update`. Isso mudaria o catálogo de permissões e a edição da propriedade, e deve ser tratado à parte quando houver perfis além do `admin`.

## Referências

- [TASK-DOC-068 — Decidir as ações do setor dentro da propriedade](../../09-tasks/documentacao/task-doc-068-decidir-as-acoes-do-setor-na-propriedade.md)
- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml): `getPropertySector`, `getPropertySectorManagers` e `replacePropertySectorManagers`
- [Matriz de Permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md), seções 1 e 2
- [ADR-007 — Modelo de autorização](ADR-007-modelo-de-autorizacao.md)
- [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md)
- [ADR-032 — Quem decide e como se aprova](ADR-032-quem-decide-e-como-se-aprova.md)
