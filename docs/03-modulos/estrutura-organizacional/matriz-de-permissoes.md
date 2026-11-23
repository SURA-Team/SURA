---
tipo: referencia
aliases:
  - Matriz de Permissões — Estrutura Organizacional
status: aprovado
modulo: estrutura-organizacional
area: produto
atualizado_em: 2026-11-17
tags:
  - tipo/referencia
  - status/aprovado
  - modulo/estrutura-organizacional
  - area/produto
---

# Matriz de Permissões — Estrutura Organizacional

**S.U.R.A. — Estrutura Organizacional**

## Finalidade

Mapear as permissões usadas pela Estrutura Organizacional, o que cada uma autoriza e os escopos que aceita, para que seja possível saber, a partir do código de uma permissão, quais operações ela libera. A seção 8 registra os perfis que hoje possuem cada permissão.

As operações e as permissões são as do [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml) e do [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml). Em caso de divergência, vale o contrato.

> **Fontes originais:** a versão anterior desta matriz, organizada por perfis fictícios (Recursos Humanos, Gestor, Coordenação, Direção e outros), era uma conversão do [Google Docs](https://docs.google.com/document/d/1AvUDMx7QjofdBHtA9J0vERHFLKkSHZT0EOAB7UanBBA/edit) e do [PDF](https://drive.google.com/file/d/1mEUfE4DBCP-s87lsUGQi5lTrDPrfSG-L/view) originais. Por decisão de Eduardo Kipper de 2026-10-28, registrada na [TASK-DOC-051 — Finalizar a Matriz de permissões da Estrutura Organizacional](../../09-tasks/documentacao/task-doc-051-finalizar-a-matriz-de-permissoes-da-estrutura-organizacional.md), a matriz passou a ser organizada pelas permissões. As fontes originais e o histórico do repositório guardam a versão anterior.

## 1. Como as permissões são concedidas

O servidor cria somente o perfil `admin` ao ser iniciado. Cabe ao administrador criar os demais perfis no Serviço de Usuários e atribuir a cada um as permissões correspondentes. Pode executar uma operação quem recebe a permissão que o contrato exige para ela, conforme o [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md). Essa decisão é de Eduardo Kipper, de 2026-10-28, registrada na TASK-DOC-051.

Cada permissão concedida a um perfil é um par formado pelo código da permissão (`permission`) e por um escopo (`scope`), conforme o ADR-007:

- sem escopo, a permissão é irrestrita;
- com escopo, a permissão vale apenas dentro dele. O vocabulário é fechado: `self`, `team`, `sector`, `property` e `managementChain`;
- o escopo só pode ser um dos que a permissão aceita, declarados pelo serviço dono no catálogo de permissões (`allowedScopes`). A coluna "Escopos aceitos" das tabelas abaixo mostra esses valores. "Nenhum" indica que a permissão só pode ser concedida sem escopo.

A regra de avaliação do escopo no backend e no aplicativo é definida na [TASK-DOC-075 — Definir a avaliação do escopo das permissões no backend e no aplicativo](../../09-tasks/documentacao/task-doc-075-definir-a-avaliacao-do-escopo-das-permissoes.md).

O `admin` recebe implicitamente todas as permissões registradas, sem escopo, inclusive as registradas depois, e as permissões dele não são editáveis, conforme o [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md).

> **Recorte do MVP:** por decisão de Eduardo Kipper de 2026-10-22, registrada na seção "Recorte do MVP para perfis" da [TASK-ORG-018 — Implementar as telas de Vínculos](../../09-tasks/frontend/task-org-018-telas-de-vinculos.md), o único perfil do MVP é o `admin`. Os efeitos dessa decisão no menu Vínculos estão na seção 6.

## 2. Permissões de propriedades

| Permissão | O que permite | Operações | Escopos aceitos |
| --- | --- | --- | --- |
| `structures.properties.read` | Listar e consultar propriedades, obter os valores de preenchimento do formulário, buscar os responsáveis, listar os colaboradores vinculados à propriedade e consultar o setor dentro da propriedade, com os responsáveis dele. | `listProperties`, `getProperty`, `getPropertyFormOptions`, `listPropertyManagers`, `listPropertyLinkedUsers`, `getPropertySector` e `getPropertySectorManagers` | `property` |
| `structures.properties.create` | Cadastrar propriedade e consultar o endereço pelo CEP no cadastro. | `createProperty` e `lookupPropertyAddressByPostalCode` | Nenhum |
| `structures.properties.update` | Editar, inativar e reativar propriedade e consultar o endereço pelo CEP na edição. | `updateProperty`, `inactivateProperty`, `activateProperty` e `lookupPropertyAddressByPostalCode` | Nenhum |
| `structures.properties.manage` | Não autoriza nenhuma operação. Marca os usuários que podem ser escolhidos como responsáveis de propriedade. | Nenhuma. É lida por `listPropertyManagers` e por `listPropertyManagerCandidates`, do Contrato OpenAPI de Usuários | `property` |
| `structures.propertySectorManagers.update` | Substituir os responsáveis específicos do setor na propriedade, com o principal. | `replacePropertySectorManagers` | `property` |

A consulta do endereço pelo CEP (`lookupPropertyAddressByPostalCode`) aceita `structures.properties.create` ou `structures.properties.update`: basta uma das duas, porque serve ao cadastro e à edição. É o Serviço de Estrutura Organizacional quem consulta o ViaCEP, pela decisão DOC-058 do Suricato, pergunta q2, e pelo [ADR-027 — Consulta de endereço por CEP com ViaCEP](../../02-arquitetura/adrs/ADR-027-consulta-de-endereco-por-cep-com-viacep.md). A permissão é decisão do executor da TASK-DOC-058 de 2026-11-17.

## 3. Permissões de setores

| Permissão | O que permite | Operações | Escopos aceitos |
| --- | --- | --- | --- |
| `structures.sectors.read` | Listar e consultar setores, obter os valores de preenchimento do formulário, consultar o ranking de presença, exportar o relatório de setores em CSV e consultar os setores do tipo de propriedade e os cargos do setor. | `listSectors`, `getSector`, `getSectorFormOptions`, `getSectorPresenceRanking`, `exportSectorsReport`, `getPropertyTypeSectors` e `getSectorJobTitles` | Nenhum |
| `structures.sectors.create` | Cadastrar setor. | `createSector` | Nenhum |
| `structures.sectors.update` | Editar, inativar e reativar setor. | `updateSector`, `inactivateSector` e `activateSector` | Nenhum |
| `structures.propertyTypeSectors.update` | Substituir os setores vinculados a um tipo de propriedade (`hotel` ou `headquarters`). A alteração atinge de uma só vez todas as propriedades do tipo. | `replacePropertyTypeSectors` | Nenhum |
| `structures.sectorJobTitles.update` | Substituir os cargos vinculados ao setor. | `replaceSectorJobTitles` | Nenhum |

A substituição dos responsáveis do setor na propriedade usa a permissão própria `structures.propertySectorManagers.update` (seção 2), pela decisão DOC-068 do Suricato, pergunta q9. Ela aceita o escopo `property`, por decisão do executor da TASK-DOC-068 de 2026-11-17: concedida com esse escopo, vale só para a propriedade de quem a tem. As duas decisões estão no [ADR-036 — Permissões dos responsáveis do setor na propriedade](../../02-arquitetura/adrs/ADR-036-permissoes-dos-responsaveis-do-setor-na-propriedade.md). Só pode ser escolhido como responsável o colaborador do setor naquela propriedade (DOC-068, q8), e não quem tem `structures.properties.manage`. A consulta do setor na propriedade e dos responsáveis dele usa `structures.properties.read`, porque é um recurso da propriedade, e o escopo `property` dessa permissão limita a consulta à propriedade de quem a tem; `structures.sectors.read` não tem escopo.

A permissão `structures.propertyTypeSectors.update` é separada da edição de propriedade e da edição de setor porque atinge todas as propriedades do tipo, conforme a revisão de 2026-10-05 do [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md).

## 4. Permissões de cargos

| Permissão | O que permite | Operações | Escopos aceitos |
| --- | --- | --- | --- |
| `structures.jobTitles.read` | Listar o catálogo de cargos, consultar um cargo e consultar os cargos superiores dele. | `listJobTitles`, `getJobTitle` e `getJobTitleAncestors` | Nenhum |
| `structures.jobTitles.create` | Cadastrar cargo. | `createJobTitle` | Nenhum |
| `structures.jobTitles.update` | Editar, ativar e inativar um cargo e definir o cargo superior dele. | `updateJobTitle`, `activateJobTitle`, `inactivateJobTitle` e `updateJobTitleParent` | Nenhum |
| `structures.jobTitles.delete` | Excluir cargo. | `deleteJobTitle` | Nenhum |

Inativar e reativar usam a mesma permissão da edição em propriedades, setores e cargos. Por decisão de Eduardo Kipper de 2026-10-28, registrada na TASK-DOC-051, inativa e reativa quem tem essa permissão.

Por decisão de Eduardo Kipper de 2026-10-28, registrada na TASK-DOC-051, `structures.properties.read` e `structures.properties.manage` aceitam o escopo opcional `property`. Concedida com esse escopo, `structures.properties.read` limita a consulta à propriedade de quem a recebe, inclusive os colaboradores vinculados a ela. Já `structures.properties.manage` torna a pessoa candidata a responsável apenas da própria propriedade. Concedidas sem escopo, as duas valem para todas as propriedades. Por decisão de Eduardo Kipper de 2026-11-06, `structures.history.read` também aceita o escopo `property` (seção 9). As demais permissões `structures.*` não aceitam escopo.

Hoje, todas as permissões `structures.*` ainda são registradas sem escopos aceitos (`allowedScopes: []`), porque o `org-api` não avalia escopo, conforme a decisão D6 da [TASK-ORG-020 — Implementar as opções do formulário e a busca de responsáveis de propriedade](../../09-tasks/backend/task-org-020-opcoes-do-formulario-e-responsaveis-de-propriedade.md). Enquanto o catálogo do `org-api` não registrar `property` nessas duas permissões, elas só podem ser concedidas sem escopo.

> **PENDENTE:** registrar `allowedScopes: [property]` em `structures.properties.read`, `structures.properties.manage` e `structures.propertySectorManagers.update` (ADR-036) no catálogo do `org-api` e no Contrato OpenAPI de Estrutura Organizacional, e avaliar o escopo nas operações correspondentes, conforme a regra a ser definida na TASK-DOC-075. A avaliação do escopo no `org-api` está prevista na TASK-USER-035; a mudança no catálogo e no contrato, na TASK-DOC-081.

## 5. Permissões de Usuários usadas pela Estrutura Organizacional

As permissões abaixo são do Serviço de Usuários, dono dos dados de colaboradores, perfis e convites, conforme o [ADR-016 — Mutações de colaboradores no Serviço de Usuários](../../02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md). A Estrutura Organizacional apenas consulta vínculos e contagens e não expõe rotas de mutação sobre usuários. Elas aparecem aqui porque as telas da Estrutura Organizacional dependem delas. A fonte completa delas é a [Matriz de Permissões — Usuários](../usuarios/matriz-de-permissoes.md), inclusive as travas de cargo inferior e de `admin` da transferência e da inativação. A redução desta seção a uma referência àquela matriz fica na [TASK-DOC-081 — Registrar os escopos aceitos nos contratos de Usuários e de Estrutura Organizacional](../../09-tasks/documentacao/task-doc-081-registrar-os-escopos-aceitos-nos-contratos.md).

| Permissão | O que permite | Operações | Escopos aceitos |
| --- | --- | --- | --- |
| `users.roles.read` | Listar e consultar perfis, ver as permissões de um perfil e ver os perfis de um cargo. | `listRoles`, `getRole`, `listPermissions` e `getJobTitleRoles` | Nenhum |
| `users.roles.create` | Cadastrar perfil. | `createRole` | Nenhum |
| `users.roles.update` | Editar um perfil e substituir as permissões dele. | `updateRole` e `replaceRolePermissions` | Nenhum |
| `users.jobTitleRoles.update` | Substituir os perfis de um cargo. | `replaceJobTitleRoles` | Nenhum |
| `users.invitations.create` | Convidar funcionário e consultar, reenviar e cancelar os convites. O escopo trava os campos do vínculo no convite. | `inviteUser`, `listInvitations`, `resendInvitation` e `cancelInvitation` | `property` e `sector` |
| `users.users.transfer` | Transferir o usuário de propriedade ou de setor. | `transferUser` | `property` e `sector` |
| `users.users.inactivate` | Encerrar o vínculo organizacional do usuário. | `inactivateUser` | Nenhum |

Os escopos aceitos de `users.invitations.create` e `users.users.transfer` seguem o contrato, conforme a [TASK-USER-014 — Registrar o catálogo de permissões de Usuários](../../09-tasks/backend/task-user-014-registrar-catalogo-de-permissoes-de-usuarios.md).

`users.roles.*`, `users.jobTitleRoles.update` e `users.users.inactivate` não aceitam escopo e só podem ser concedidas sem restrição, por decisão de Eduardo Kipper de 2026-10-22, confirmada em 2026-10-28 na TASK-DOC-051. Perfis valem para todo o sistema, e o encerramento do vínculo não pode ser limitado à propriedade ou ao setor de quem o executa. A decisão resolve, para essas permissões, a pendência de escopos da TASK-USER-014.

Convites pendentes vinculados a uma propriedade, um setor ou um cargo impedem que eles sejam inativados (`RN-ORG-16`, `RN-ORG-58`, `RN-ORG-63` e `RN-ORG-100`). Consultar, reenviar e cancelar ficam restritos aos convites enviados pela própria pessoa, conforme a [FEAT-USER-012 — Convite de funcionário](../usuarios/features/feat-user-012-convite-de-funcionario.md).

## 6. Menu Vínculos

Por decisão de Eduardo Kipper de 2026-10-09, registrada na [TASK-DOC-043 — Documentar o menu de Vínculos e tirar os vínculos dos cadastros](../../09-tasks/documentacao/task-doc-043-documentar-o-menu-de-vinculos.md), os vínculos de Estrutura Organizacional e de perfis são mantidos no menu **Vínculos**, descrito na [FEAT-ORG-008 — Vínculos](features/feat-org-008-vinculos.md). O menu aparece para quem tem ao menos uma das permissões da tabela abaixo e só mostra os tipos de vínculo que a pessoa pode ver ou editar. O menu não cria permissões novas.

| Tipo de vínculo | Ação | Permissão | Operação |
| --- | --- | --- | --- |
| Propriedades | Ver os setores do tipo de propriedade | `structures.sectors.read` | `getPropertyTypeSectors` |
| Propriedades | Alterar os setores do tipo de propriedade | `structures.propertyTypeSectors.update` | `replacePropertyTypeSectors` |
| Setores | Ver os cargos do setor | `structures.sectors.read` (desenho provisório no contrato) | `getSectorJobTitles` |
| Setores | Alterar os cargos do setor | `structures.sectorJobTitles.update` | `replaceSectorJobTitles` |
| Cargos | Ver os cargos e o cargo superior | `structures.jobTitles.read` | `listJobTitles` e `getJobTitle` |
| Cargos | Ver os perfis do cargo | `users.roles.read` | `getJobTitleRoles` |
| Cargos | Alterar os perfis do cargo | `users.jobTitleRoles.update` | `replaceJobTitleRoles` |
| Cargos | Alterar o cargo superior na árvore de cargos | `structures.jobTitles.update` | `updateJobTitleParent` |
| Perfis | Ver os perfis e as permissões do perfil | `users.roles.read` | `listRoles`, `getRole` e `listPermissions` |
| Perfis | Alterar as permissões do perfil | `users.roles.update` | `replaceRolePermissions` |

O botão "adicionar" de cada tipo leva ao cadastro de setor, de cargo ou de perfil, que exige a permissão de cadastro correspondente: `structures.sectors.create`, `structures.jobTitles.create` ou `users.roles.create`. O cadastro do cargo lista os perfis por `listRoles` e grava os perfis na segunda etapa por `replaceJobTitleRoles`. Por isso, ele também depende de `users.roles.read` e de `users.jobTitleRoles.update` (ADR-030).

Em Perfis, ao conceder uma permissão, a pessoa escolhe também o escopo, entre os escopos aceitos pela permissão, conforme a [Especificação de UX/UI — Vínculos](../../05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-vinculos.md).

Por decisão de Eduardo Kipper de 2026-10-28, registrada na TASK-DOC-051, o tipo Cargos aparece em Vínculos para quem tem ao menos uma das leituras do tipo, `structures.jobTitles.read` ou `users.roles.read`. A lista de cargos e o cargo superior exigem `structures.jobTitles.read`, e o bloco de perfis do cargo exige `users.roles.read`. A parte cuja leitura falta fica oculta.

No MVP, pelo recorte de 2026-10-22 descrito na seção 1, o tipo Perfis e os perfis do cargo aparecem somente para quem tem o perfil `admin`, independentemente das permissões da tabela acima. Depois do MVP, voltam a depender somente das permissões.

## 7. Ações sem permissão no contrato

Estas ações constavam do material de origem, mas nenhuma operação dos contratos as atende hoje e, portanto, não existe permissão para elas. Elas ficam registradas para não se perderem. Uma nova permissão só entra nesta matriz junto com a operação correspondente no contrato.

- Excluir propriedade e excluir setor.
- Visualizar a hierarquia (geral, por propriedade, por setor e por cargo), visualizar os subordinados de um gestor, consultar a cadeia de gestão, validar a hierarquia e exportar o organograma.
- Consultar o histórico organizacional do usuário e auditar as alterações de vínculo. O histórico da propriedade, do setor e do cargo tem operações e permissão próprias desde a TASK-DOC-064 (seção 9).
- Gerar relatórios por propriedade, por cargo e de gestores, consultar vínculos inconsistentes e exportar dados organizacionais. O relatório de setores já existe, em `exportSectorsReport`.
- Gerenciar múltiplos vínculos de um usuário.

O responsável pelo setor, que constava desta lista, passou a ser atendido pela [TASK-DOC-068](../../09-tasks/documentacao/task-doc-068-decidir-as-acoes-do-setor-na-propriedade.md), com a operação `replacePropertySectorManagers` e a permissão `structures.propertySectorManagers.update` (seção 2). Os pontos sobre o responsável da propriedade continuam com a TASK-DOC-083.

## 8. Perfis que possuem cada permissão

Hoje existe apenas o perfil `admin`, que possui todas as permissões sem escopo. Esta tabela será adaptada quando houver outros perfis cadastrados, com uma coluna para cada perfil e o escopo concedido em cada permissão.

| Permissão | `admin` |
| --- | --- |
| `structures.properties.read` | Sem escopo |
| `structures.properties.create` | Sem escopo |
| `structures.properties.update` | Sem escopo |
| `structures.properties.manage` | Sem escopo |
| `structures.propertySectorManagers.update` | Sem escopo |
| `structures.sectors.read` | Sem escopo |
| `structures.sectors.create` | Sem escopo |
| `structures.sectors.update` | Sem escopo |
| `structures.propertyTypeSectors.update` | Sem escopo |
| `structures.sectorJobTitles.update` | Sem escopo |
| `structures.jobTitles.read` | Sem escopo |
| `structures.jobTitles.create` | Sem escopo |
| `structures.jobTitles.update` | Sem escopo |
| `structures.jobTitles.delete` | Sem escopo |
| `structures.history.read` | Sem escopo |
| `users.roles.read` | Sem escopo |
| `users.roles.create` | Sem escopo |
| `users.roles.update` | Sem escopo |
| `users.jobTitleRoles.update` | Sem escopo |
| `users.invitations.create` | Sem escopo |
| `users.users.transfer` | Sem escopo |
| `users.users.inactivate` | Sem escopo |

## 9. Permissão de histórico

| Permissão | O que permite | Operações | Escopos aceitos |
| --- | --- | --- | --- |
| `structures.history.read` | Consultar o histórico da propriedade, do setor, do setor na propriedade e do cargo, completo e recente, e exportar o histórico do setor na propriedade em CSV. | `listPropertyHistory`, `listSectorHistory`, `listPropertySectorHistory`, `exportPropertySectorHistory`, `listJobTitleHistory` e o campo `history` de `getProperty` | `property` |

Por decisão de Eduardo Kipper de 2026-11-06, registrada na decisão DOC-064 do Suricato e na [TASK-DOC-064 — Definir o histórico e o "Ver alterações" da Estrutura Organizacional](../../09-tasks/documentacao/task-doc-064-historico-e-ver-alteracoes.md), a consulta ao histórico de propriedade, setor e cargo exige `structures.history.read`, com escopo `property`, e no MVP só o Administrador a recebe. A decisão de mão única está no [ADR-035 — Histórico da estrutura no detalhe e permissão própria de consulta](../../02-arquitetura/adrs/ADR-035-historico-da-estrutura-no-detalhe-e-permissao-propria.md). Esta seção fica depois da 8 para não mudar a numeração das seções citadas por outros documentos.

O histórico do setor na propriedade (`listPropertySectorHistory` e `exportPropertySectorHistory`, em CSV) entra no MVP pela decisão DOC-068 do Suricato, perguntas q17 e q18. Como é um recurso da propriedade, o escopo `property` se aplica a ele sem a pendência abaixo.

> **PENDENTE:** definir como o escopo `property` de `structures.history.read` se aplica ao histórico do setor, presente em várias propriedades (ADR-017), e ao do cargo, que é um catálogo sem propriedade (`RN-ORG-201`).

## Referências

- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml)
- [Contrato OpenAPI de Usuários](../../04-contratos/openapi/usuarios.openapi.yaml)
- [ADR-007 — Modelo de autorização](../../02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md)
- [ADR-019 — Respostas e erros de autorização](../../02-arquitetura/adrs/ADR-019-respostas-autorizacao.md)
- [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md)
- [Regras de negócio de Estrutura Organizacional](regras-de-negocio.md)
- [Casos de uso de Estrutura Organizacional](casos-de-uso.md)
- [Overview do módulo de Estrutura Organizacional](README.md)
