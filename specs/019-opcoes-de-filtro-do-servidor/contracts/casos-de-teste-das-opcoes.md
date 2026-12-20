# Casos de teste das opções e do `status=all`

Esta pasta não substitui o contrato oficial. As operações estão em:

- [Contrato OpenAPI — Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml): `listProperties` (texto de `status`) e `getActiveStructureTree` (interna, nova), com os esquemas `StatusFilter` e `ActiveStructureTree`.
- [Contrato OpenAPI — Usuários](../../../docs/04-contratos/openapi/usuarios.openapi.yaml): `getUserFilterOptions`, `getInvitationOptions` e `getUserTransferOptions` (novas), com os esquemas `StructureOptions`, `FixedOptionFields`, `PropertyOption`, `SectorOption`, `TransferOptions` e os envelopes.

A tabela abaixo é a massa comum dos testes do servidor e do mock do aplicativo. Cada linha diz o cenário da spec que cobre.

## Massa

| Item | Valor |
| --- | --- |
| Propriedades | `p-batel` (hotel, ativa), `p-centro` (hotel, ativa), `p-sede` (sede, ativa), `p-velha` (hotel, inativa) |
| Setores do tipo `hotel` | `s-recepcao`, `s-governanca`, `s-antigo` (inativo) |
| Setores do tipo `headquarters` | `s-financeiro` |
| Cargos (superior) | `c-gerente-hotel` (topo) → `c-gerente-recepcao` → `c-recepcionista`; `c-gerente-hotel` → `c-camareira`; `c-diretor` (topo) → `c-analista`; `c-extinto` (inativo) |
| Cargos por setor | `s-recepcao`: gerente de recepção, recepcionista, extinto; `s-governanca`: camareira; `s-financeiro`: analista, diretor |
| Pessoas | `ana` (sem escopo, sem `admin`, cargo diretor na sede); `bruno` (escopo `property`, gerente de hotel no `p-batel`/`s-recepcao`); `carla` (escopo `sector`, gerente de recepção no `p-batel`/`s-recepcao`); `davi` (escopo `property`, sem vínculo oficial); `admin` (perfil `admin`) |

## `listProperties` (história 1)

| # | Pedido | Esperado | Cenário |
| --- | --- | --- | --- |
| L1 | `status=all` | 4 itens, `totalItems` 4, ordem por nome | H1.1, SC-001 |
| L2 | `status=all&pageSize=2` | páginas 1 e 2 com 2 itens cada, `totalPages` 2, ordem mantida | caso de borda |
| L3 | `status=active` | só ativas | H1.3 |
| L4 | `status=inactive` | só `p-velha` | H1.3 |
| L5 | sem `status` | as 3 ativas | H1.4 |
| L6 | `status=implementation`, `status=todas`, `status=active&status=inactive` | 400 `VALIDATION_ERROR`, sem ecoar o valor | H1.5 |
| L7 | sem `structures.properties.read` | 403 `FORBIDDEN` | H1.7 |
| L8 | `bruno` (escopo `property`), `status=all` | só `p-batel`, `totalItems` 1 | SPEC-020 combinado |

## `getActiveStructureTree` (interna)

| # | Pedido | Esperado |
| --- | --- | --- |
| A1 | sem parâmetros | só ativos: 3 propriedades, `s-antigo` e `c-extinto` fora; `parentJobTitleId` correto |
| A2 | parâmetro desconhecido | 400 `VALIDATION_ERROR` |
| A3 | sem token de serviço, fora de `local`/`test` | 401 `ServiceTokenFailed` |
| A4 | token de outro serviço (ex.: `chat`) | 403 `ServiceNotAllowed` |
| A5 | `/api/v1/structure-tree` pelo gateway | 404 |

## `getUserFilterOptions` (história 3)

| # | Quem | Esperado | Cenário |
| --- | --- | --- | --- |
| F1 | `ana` | 3 propriedades ativas, setores ativos do tipo, todos os cargos ativos dos setores; `fixed` nulo | H3.1 |
| F2 | `bruno` | só `p-batel`, com `s-recepcao` e `s-governanca` e todos os cargos ativos deles; `fixed.propertyId` = `p-batel` | H3.2 |
| F3 | `carla` | só `p-batel` → `s-recepcao`; `fixed` com propriedade e setor | H3.2 |
| F4 | sem `users.users.read` | 403 | H3.3 |
| F5 | `davi` | 403 | SPEC-020 FR-011 |
| F6 | Estrutura fora do ar | 503 `SERVICE_UNAVAILABLE`, nada parcial | H3.4 |
| F7 | parâmetro desconhecido | 400 | H3.5 |

## `getInvitationOptions` (história 2)

| # | Quem | Esperado | Cenário |
| --- | --- | --- | --- |
| I1 | `bruno` | só `p-batel`; `fixed.propertyId`; em `s-recepcao`, gerente de recepção e recepcionista; em `s-governanca`, camareira | H2.1, H2.4 |
| I2 | `carla` | `p-batel` → `s-recepcao` → só recepcionista; `fixed` com propriedade e setor | H2.2, H2.4 |
| I3 | `ana` | todas as ativas, todos os cargos ativos; `fixed` nulo | H2.3 |
| I4 | sem `users.invitations.create` | 403 | H2.6 |
| I5 | `carla` com cargo sem inferiores no setor (ex.: recepcionista) | `s-recepcao` com `jobTitles` vazio (ramo mantido) | caso de borda, DEC-070 q2 |
| I6 | Estrutura fora do ar | 503 | caso de borda, FR-014 |

## `getUserTransferOptions` (história 4)

| # | Quem → transferido | Esperado | Cenário |
| --- | --- | --- | --- |
| T1 | `bruno` → recepcionista do `p-batel` | `currentLink` com nomes; destinos só `p-batel`; cargos inferiores a gerente de hotel; `fixed.propertyId` | H4.1, H4.4 |
| T2 | `carla` → recepcionista do `p-batel`/`s-recepcao` | `p-batel` → `s-recepcao` → recepcionista; `fixed` com os dois | H4.2 |
| T3 | `admin` (sem escopo) → camareira do `p-centro` | todos os destinos ativos, qualquer cargo ativo do setor; `fixed` nulo | H4.3 |
| T3a | `ana` (sem escopo, sem `admin`) → camareira do `p-centro` | 403: a camareira não está abaixo do diretor (trava 1 do ADR-030) | D8 |
| T4 | sem `users.users.transfer` | 403 | H4.5 |
| T5 | `bruno` → usuário de `p-centro` | 403 (origem fora do alcance) | D8 |
| T6 | `bruno` → gerente de hotel (mesmo cargo) | 403 (trava do cargo inferior) | D8 |
| T7 | `ana` → usuário com `admin` | 403 (trava do `admin`) | D8 |
| T8 | qualquer → inativo / convite pendente | 409 `USER_ALREADY_INACTIVE` / `USER_INVALID_STATE` | D8 |
| T9 | `ana` → id inexistente; `bruno` → id inexistente | 404; 403 | D8, DEC-016 q1 |
| T10 | `admin` → administrador inicial sem vínculo | `currentLink: null` e todos os destinos | D8 |
| T11 | Estrutura fora do ar | 503 | H4.6 |

## Aplicativo (histórias 1 a 5)

| # | Tela e situação | Esperado | Cenário |
| --- | --- | --- | --- |
| M1 | Propriedades, abertura | envia `status=all`; "Todas" escolhida | H1.1, FR-012 |
| M2 | Propriedades, "Ativas" / "Inativas" | envia `active` / `inactive` | H1.3 |
| M3 | Filtro de usuários, modo real | uma chamada a `/users/filter-options`, nenhuma a `/properties`, `/sectors` ou `/job-titles` | H3.1, H5.1 |
| M4 | Filtro, 503 | estado de erro com "Tentar novamente", sem opções; situação e data funcionam | H3.4 |
| M5 | Convite, `fixed` com propriedade | propriedade travada, setor e cargo do alcance | H2.1 |
| M6 | Convite, troca da propriedade ou do setor | setor e cargo limpos; novas opções do alcance | H2.5 |
| M7 | Convite, 403 no envio | pop-up de sem permissão (USR 15.22) | H2.7 |
| M8 | Convite e transferência, 503 | campos "Indisponível", envio desabilitado, alerta "Opções indisponíveis" com "Tentar novamente", demais campos mantidos | FR-014, DEC-070 q3 |
| M9 | Transferência, abertura | "Hoje: …" só leitura; destino vazio; "Carregando os destinos…" | H4.4, H4.6 |
| M10 | Campo sem opções no alcance | desabilitado com "Nenhuma opção disponível" | caso de borda, DEC-070 q2 |
| M11 | Sem conexão | aviso de sem internet com "Tentar novamente", sem opções guardadas | caso de borda |
| M12 | Modo simulado | as três telas recebem o formato do contrato; uma chamada ao serviço por tela | H5.2, H5.3 |
