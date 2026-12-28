# Casos de teste: Responsáveis de propriedade e de setor

Esta tabela não substitui os contratos oficiais. Os contratos ficam no [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) e no [Contrato OpenAPI de Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml). Ela liga cada cenário de aceite do [spec.md](../spec.md) à camada de teste que o cobre (constituição, princípio VI).

Camadas: **U** unitário (`tests/unit`), **C** contrato (`tests/contract`), **I** integração (`tests/integration`), **J** Jest no aplicativo.

## Fixtures

| Nome | Situação |
| --- | --- |
| P1 | Propriedade ativa com um responsável (A, principal) |
| P2 | Propriedade ativa com dois responsáveis (A principal, B adicional) |
| P5 | Propriedade ativa com 5 responsáveis |
| PI | Propriedade inativa, sem responsáveis |
| R | Usuário com vínculo oficial na sede, adicional em dois hotéis (gerente regional) |
| C1, C2 | Candidatos válidos (`managerCandidate` verdadeiro) |
| NC | Usuário que não é candidato |

## História 1: cadastro e consulta

| Cenário | Caso | Camada | Serviço |
| --- | --- | --- | --- |
| 1.1 | `createProperty` com C1 principal e C2 adicional; `getProperty` e `listProperties` trazem `managers` com os dois, principal primeiro, e `managerId` e `managerName` iguais ao principal | U, C, I | `org-api` |
| 1.2 | `createProperty` com um item sem `primary`: ele é o principal | U, C | `org-api` |
| 1.3 | Dois itens sem principal; dois principais: 400, `details.field` igual a `managers`, nada gravado | U, C | `org-api` |
| 1.4 | NC na lista; `id` repetido: 400 em `managers[<posição>].id`, sem o valor | U, C | `org-api` |
| 1.5 | `lookupUsersByIds` sem resposta: 503, nada gravado | U, C | `org-api` |
| FR-011 | 6 itens: 400 em `managers` | U, C | `org-api` |
| FR-007 | `listPropertyManagers` com a mesma resposta de hoje; `property_managers` só com o `user_id`, sem dado de usuário | C, I | `org-api` |
| D1 | `managerId` no corpo: 400 em `managerId` | C | `org-api` |
| Borda | `lookupUsersByIds` sem resposta na leitura: `managers` sem `name`, 200 | C | `org-api` |
| Tela | Cadastro com dois responsáveis e principal; detalhe com todos e destaque do principal; card com o principal | J | `apps/mobile` |

## História 2: edição

| Cenário | Caso | Camada | Serviço |
| --- | --- | --- | --- |
| 2.1 | P1 mais C1 como adicional: A continua principal; só C1 é conferido em `lookupUsersByIds` | U, C | `org-api` |
| 2.2 | P2 com B principal e A adicional numa só edição | U, C | `org-api` |
| 2.3 | P2 sem A e com B sem `primary` marcado, numa lista de dois com C1: 400, nada gravado | U, C | `org-api` |
| 2.4 | Propriedade ativa com `managers` vazio ou ausente: 400 | U, C | `org-api` |
| 2.5 | `If-Match` desatualizado: 412; a troca de responsáveis incrementa a versão | C, I | `org-api` |
| 2.6 | Sem `structures.properties.update`: 403; o aplicativo não oferece a edição | C, J | `org-api`, `apps/mobile` |
| 2.7 | P5 mais um: 400; o aplicativo não oferece "Adicionar responsável" com 5 | U, C, J | `org-api`, `apps/mobile` |
| FR-009 | Toda mudança da lista grava `PROPERTY_MANAGERS_CHANGED` na auditoria. O registro `managersChanged` no histórico é da SPEC-012, por decisão do Tech Lead de 2026-12-06 (FR-009 do spec.md) | U, I | `org-api` |

## História 3: reativação

| Cenário | Caso | Camada | Serviço |
| --- | --- | --- | --- |
| 3.1 | PI reativada com C1 e C2: `active`, com os dois | U, C | `org-api` |
| 3.2 | Sem `managers`, ou com NC: 400, continua `inactive` | U, C | `org-api` |
| 3.3 | Propriedade ativa: 409 `PROPERTY_NOT_INACTIVE` | C | `org-api` |
| Tela | Pop-up de reativação com um ou mais responsáveis | J | `apps/mobile` |

## História 4: quem lê "o responsável"

| Cenário | Caso | Camada | Serviço |
| --- | --- | --- | --- |
| 4.1 | `getPropertySector` de P2 sem responsável do setor: `reference.source` igual a `property` e `reference.manager` igual a A | C | `org-api` |
| 4.2 | Responsável do setor não aparece em `managers` da propriedade, e vice-versa | U | `org-api` |
| 4.3 | Gestor derivado (`RN-ORG-118`) é o principal de `managers` | U | `users-api` |

## História 5: transferência e inativação

| Cenário | Caso | Camada | Serviço |
| --- | --- | --- | --- |
| 5.1 | Inativar B de P2: segue, B sai de P2. Inativar A de P1: 409 `USER_IS_LAST_PROPERTY_MANAGER` com `details.propertyIds`, sem alterar a situação nem revogar sessões | U, C, I | `users-api`, `org-api` |
| 5.2 | Transferir B de P2 para P1: B sai de P2 e entra em P1 como adicional | U, C, I | `users-api`, `org-api` |
| 5.3 | Transferir A de P1 para P2: 409 `USER_IS_LAST_PROPERTY_MANAGER`, nada muda | U, C | `users-api`, `org-api` |
| 5.4 | Transferir R: os dois hotéis continuam com R; `effects` vazio | U, C | `org-api` |
| 5.5 | Inativar ou transferir A de P2 com `primaryManagers` igual a B: concluída, B principal | U, C, I | `users-api`, `org-api` |
| 5.6 | Mesmo caso sem `primaryManagers`: 409 `USER_IS_PRIMARY_PROPERTY_MANAGER`, com `propertyName` e `remainingManagers` (`id` e `name`), nada muda | U, C | `users-api`, `org-api` |
| 5.7 | Transferir B de P2 para P5: concluída, B sai de P2 e não entra em P5; `warnings` com `PROPERTY_MANAGERS_LIMIT_REACHED` | U, C | `users-api`, `org-api` |
| 5.8 | `primaryManagers` com usuário que não fica, ou com propriedade em que ele não é o principal: 400 | U, C | `users-api`, `org-api` |

## Operações internas e falhas

| Caso | Camada | Serviço |
| --- | --- | --- |
| `applyUserPropertyManagerChange` repetido com a mesma chave e o mesmo corpo devolve o resultado gravado, sem aplicar de novo | U, I | `org-api` |
| Mesma chave com outra operação (outro `userId`, tipo, origem ou destino): 409 `OPERATION_ID_CONFLICT` | U, C | `org-api` |
| Mesma chave e mesma operação, com outro `requestedBy` ou sem `primaryManagers` (retomada da inativação por outra pessoa): devolve o resultado gravado, sem 409 (research, D5) | U, C | `org-api`, `users-api` |
| Transferência na mesma propriedade (troca de setor): `effects` vazio, sem chamar `apply` | U | `users-api` |
| `check` ou `apply` sem resposta: `transferUser` responde 503, e nada muda no `users-api` | U, C | `users-api` |
| Inativação com `apply` sem resposta: 503; a nova chamada retoma com o mesmo `inactivationId` | U, I | `users-api` |
| Ordem da transferência: invalidação da Auth API, `apply` e commit; falha na Auth API não chama `apply` | U | `users-api` |
| Token de serviço ausente ou de outro serviço: 401 nas duas operações internas (ADR-031) | C | `org-api` |
| Migração: propriedade não inativa (`active`, depois da `20261202_org052a`) com `manager_id` vira uma linha principal; propriedade inativa fica sem linhas; `downgrade` recria a coluna com o principal | I | `org-api` |

## Verificação manual

O passo de escolha do novo principal na transferência está nos frames PROP 13.27 a PROP 13.29 (spec, Telas e frames do Figma), e a verificação dele vai na descrição do PR (T079). O da inativação (PROP 13.24 a PROP 13.26) é da SPEC-015, que reescreve a tela (T078).

| Caso | Como verificar |
| --- | --- |
| Telas das histórias 1, 2, 3 e 5 contra os frames do spec.md | Conferência com o Figma (T068 a T071), registrada tela por tela na descrição do PR |
| `lookupUsersByIds` pelo gateway | `GET /api/v1/users/lookup` pelo ponto de entrada responde 404, como as demais rotas internas do `users-api` (ADR-031); a regra fica em `infra/compose/gateway/nginx.conf`, sem teste automatizado |
