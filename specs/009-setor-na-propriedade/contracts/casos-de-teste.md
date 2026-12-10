# Casos de teste: Setor dentro da propriedade

Cada cenário de aceite das histórias 1 e 2 da [spec](../spec.md) e cada caso de borda tem ao menos um teste automatizado (constituição, princípio VI). O histórico do setor na propriedade (antiga história 3) passou para a SPEC-012 (DEC-020).

Camadas: **U** unitário, **C** contrato (HTTP com `TestClient` ou `httpx.MockTransport`), **I** integração com PostgreSQL, **A** aplicativo (Jest), **M** verificação manual, com o resultado na descrição do PR.

## História 1 — Ver o setor dentro da propriedade

| Cenário | O que o teste confere | Camadas |
| --- | --- | --- |
| US1-1 | `getPropertySector` devolve `link.status` `withCollaborators`, responsáveis com o principal, `collaboratorsCount`, `jobTitles` e `ETag`; a tela mostra situação, responsáveis, 5 colaboradores com nome e cargo e os cargos | C (`org-api`), A |
| US1-1 | Convite pendente sem colaborador ativo dá `withCollaborators` | U, C |
| US1-2 | Lista vazia: `managers` vazio e `reference.source` `property` com o responsável da propriedade; a tela mostra "vale o responsável da propriedade" | U, C, A |
| US1-3 | `listPropertyLinkedUsers?sectorId` pagina, e o total é igual a `collaboratorsCount`; "Ver todos" carrega de 10 em 10 | C (`org-api` e `users-api`), I (`users-api`), A |
| US1-3 | `LinkedUser.jobTitle` vem do cargo do `org-api` e é omitido quando o cargo não existe | C |
| US1-4 | Propriedade inexistente, setor inexistente e setor fora do tipo dão 404 `PROPERTY_NOT_FOUND` ou `SECTOR_NOT_FOUND`; a tela mostra o estado de não encontrado | C, A |
| US1-5 | Sem `structures.properties.read`, ou só com escopo de outra propriedade, dá 403; inexistente com escopo dá 403 (DEC-016, q1); a tela mostra sem permissão | C, A |
| US1-6 | No detalhe da propriedade, o toque no setor abre o PROP 09.03 no modo API; "+n setores" mostra os demais na mesma tela | A |
| D6 | `Property.sectors[].linkStatus` presente; omitido com o `users-api` fora; o aplicativo esconde `withoutCollaborators` e mostra todos sem o campo | C, A |

## História 2 — Trocar os responsáveis

| Cenário | O que o teste confere | Camadas |
| --- | --- | --- |
| US2-1 | Troca válida com principal devolve 200, a lista nova e o `ETag` novo; o evento `PropertySectorManagersReplaced` tem só identificadores | C, I, A |
| US2-2 | Um único item vira o principal com `primary` falso ou omitido | U, C |
| US2-3 | Dois ou mais sem principal dão 400 `managers`; a tela exige escolher o principal antes de enviar | U, C, A |
| US2-4 | Lista vazia é aceita, e a referência volta à propriedade | U, C |
| US2-5 | Mais de 5, `userId` repetido e pessoa que não é colaboradora do setor (ou não está `active`) dão 400 com o `details.field` certo e nada é gravado | U, C, A |
| US2-6 | `If-Match` antigo dá 412; sem `If-Match`, 428; duas trocas simultâneas: uma passa e a outra recebe 412; a tela relê e avisa | C, I, A |
| US2-7 | Sem `structures.propertySectorManagers.update` (com `structures.properties.read`), a ação não aparece e o `PUT` dá 403 | C, A |
| US2-8 | Propriedade inativa dá 409 `PROPERTY_ALREADY_INACTIVE`, e a tela informa | C, A |
| US2-9 | `applyUserPropertyManagerChange` com `transfer` para outro setor ou outra propriedade retira o usuário da lista de origem e mantém a do par de destino; com `inactivation`, retira de todas; as regras do principal da tabela de encerramento automático se aplicam; `sectorEffects` e `PropertySectorManagersEnded` com o `operationId`. Usa o código da SPEC-013, empilhada | U, C, I |
| US2-9 | `checkUserPropertyManagerChange` devolve `sectorEffects` sem gravar e sem bloquear; repetir o `apply` com a mesma chave não aplica de novo | C, I |
| US2-9 | O `users-api` envia `destinationSectorId` na transferência | C (`users-api`) |

## Casos de borda

| Caso | O que o teste confere | Camadas |
| --- | --- | --- |
| Setor sem colaboradores | `link.status` `withoutCollaborators`; setor oculto no detalhe da propriedade | C, A |
| Propriedade inativa | `inactivateProperty` apaga os responsáveis dos setores e grava `PropertySectorManagersEnded` com `propertyInactivated`; `reference.manager` omitido | C, I |
| Setor retirado do tipo | `replacePropertyTypeSectors` apaga os responsáveis do setor em todas as propriedades do tipo; depois, o detalhe responde 404 e a tela volta ao detalhe da propriedade | C, I, A |
| `users-api` indisponível | Leitura: 200 sem nomes, `collaboratorsCount` e `link.status` nulos. Troca: 503 e nada gravado. A tela mostra o erro de serviço indisponível | C, A |
| Troca sem quem entra | Manter só quem já é responsável não consulta o `users-api` | C |
| Sem conexão | A tela mostra o estado offline e não permite salvar | A |
| Troca sem mudança | Mesma lista e mesmo principal: 200 com a versão atual, sem evento | U, C |

## Contrato de Usuários

| Caso | O que o teste confere | Camadas |
| --- | --- | --- |
| `listPropertyUserLinks?sectorId` | Só o setor pedido; total igual a `linkedUsersCount` de `countSectorUserLinks` | C, I |
| `listPropertyUserLinks?search` | Busca no nome, sem diferenciar maiúsculas e acentos; não encontra pelo e-mail | C, I |
| `lookupUsersByIds` | Itens na ordem pedida, repetidos uma vez, inexistentes omitidos, até 100 identificadores; `status` sempre presente | C |
| `lookupUsersByIds?sectorId` | `sectorCollaborator` verdadeiro só com vínculo no par e situação de colaborador; `sectorId` sem `propertyId` dá 400 | C |
| Rota interna | `lookupUsersByIds` em `INTERNAL_OPERATION_CONSUMERS` e no teste `test_internal_service_auth_contract.py` | C |

## Verificação manual

| Caso | Como verificar |
| --- | --- |
| Estados visuais do PROP 09.03 e do PROP 09.14 | Comparar com os frames da UX/UI no aparelho, nos modos mock e API, e registrar as capturas no PR |
| SC-003 (troca em até 1 minuto) | Cronometrar a troca de responsáveis a partir do detalhe, com um setor de 20 colaboradores |
