---
tipo: task
status: rascunho
identificador: TASK-DOC-066
execucao: concluida
modulo: estrutura-organizacional
area: documentacao
atualizado_em: 2026-11-10
aprovado_por: Guilherme Fischer
aprovado_em: 2026-11-11
tags:
  - tipo/task
  - status/rascunho
  - execucao/concluida
  - area/documentacao
  - modulo/estrutura-organizacional
---

# TASK-DOC-066 — Definir os bloqueios de inativação e de retirada de vínculo

## Objetivo

Levar ao PO a decisão sobre a lista fechada de impedimentos à inativação de propriedade, setor e cargo e à retirada de vínculos, e registrá-la nas regras, nas Feature Specs, nas mensagens e no contrato, com os códigos de erro e os detalhes das respostas.

## Contexto

Categoria: documentação. Módulo: Estrutura Organizacional. Origem: levantamento de impactos da revisão de telas de 2026-10-28.

| Caso | Frame da REVIEW TELAS | Acervo e código (`SURA`, `origin/dev`) |
|---|---|---|
| Propriedade | PROP 03.2 mostra um só número | A FEAT-ORG-001 pede usuários e convites separados; o backend não bloqueia por convites (`RN-ORG-16`; org-api, `property_service.py:222`) |
| Setor | SET 03.2 trata cargos ativos como impedimento | A `RN-ORG-94` está descontinuada; o backend conta usuários e convites como zero (`property_type_sector_link_inspector.py:3-6`) |
| Cargo | CARG 03.2 não cita convites nem subordinados | O backend nunca bloqueia (`job_title_usage_inspector.py:31-36`), e `JOB_TITLE_HAS_ACTIVE_SUBORDINATES` não existe |
| Retirada de vínculo | VINC 12.1 e VINC 12.2 | O backend não recusa a retirada com ocupantes (`sector_job_title_service.py:105`) |

O destino de "Ver vínculos" e "Ver colaboradores" não está definido. A [TASK-ORG-043](../../../docs/09-tasks/frontend/task-org-043-atualizar-o-detalhe-e-a-inativacao-do-cargo.md) exige que "Ver vínculos" leve "aos vínculos do cargo", tela que não existe.

Hoje é possível inativar cargo e setor com pessoas vinculadas.

## Repositório e branch

- **Repositório:** `SURA-Team/docs-sura`
- **Branch de trabalho:** `docs/task-doc-066-bloqueios-de-inativacao`
- **Branch base:** `main`
- **Responsável:** Guilherme Fischer

## Escopo

- Levar ao PO as perguntas da seção Pendências e registrar as respostas, com quem decidiu e a data;
- registrar os impedimentos no [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) e nas Feature Specs. Nas [Regras de Negócio — Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão), só entram a ressalva da `RN-ORG-137` e a regra nova da retirada de cargo do setor, sem reutilizar identificadores descontinuados. As `RN-ORG-56` a `RN-ORG-58`, `RN-ORG-61` a `RN-ORG-64`, `RN-ORG-84`, `RN-ORG-85`, `RN-ORG-100` e `RN-ORG-101` não são alteradas, e a conciliação delas fica para a [TASK-DOC-052 — Finalizar as Regras de negócio da Estrutura Organizacional](../../../docs/09-tasks/documentacao/task-doc-052-finalizar-as-regras-de-negocio-da-estrutura-organizacional.md);
- registrar o comportamento nas Feature Specs [FEAT-ORG-001](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md), [FEAT-ORG-003](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-003-cadastro-e-manutencao-de-setores.md), [FEAT-ORG-005](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-005-catalogo-de-cargos.md) e [FEAT-ORG-008](../../../docs/03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md);
- registrar os textos nas [Conteúdo e Mensagens — Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-estrutura-organizacional.md) e nas [Conteúdo e Mensagens — Vínculos](../../../docs/05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-vinculos.md);
- registrar no [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) os códigos de erro e os campos de `details` das respostas 409 de cada caso;
- registrar o destino de "Ver vínculos" e "Ver colaboradores";
- propor as novas versões dos documentos `aprovado` em `rascunhos/`, no caminho espelhado; editar as regras de negócio no lugar.

## Fora do escopo

- Escolher os impedimentos sem decisão;
- a implementação, na TASK-ORG-060;
- a revisão das Tasks visuais afetadas, na TASK-DOC-079.

## Regras e referências

- `RN-ORG-16` e `RN-ORG-94` (descontinuada), nas [Regras de Negócio — Estrutura Organizacional](../../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md) (status: em revisão);
- [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../../docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md);
- [ADR-019 — Respostas e erros de autorização](../../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md);
- [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), operações de inativação e de retirada de vínculo.

## Dependências

- Decisão do PO;
- destrava a TASK-ORG-060 (bloqueios completos no backend);
- afeta as Tasks visuais [TASK-ORG-031](../../../docs/09-tasks/frontend/task-org-031-atualizar-o-detalhe-e-a-inativacao-da-propriedade.md), [TASK-ORG-038](../../../docs/09-tasks/frontend/task-org-038-atualizar-o-detalhe-e-a-inativacao-do-setor.md), [TASK-ORG-043](../../../docs/09-tasks/frontend/task-org-043-atualizar-o-detalhe-e-a-inativacao-do-cargo.md), [TASK-ORG-046](../../../docs/09-tasks/frontend/task-org-046-atualizar-os-setores-do-tipo-de-propriedade-em-vinculos.md) e [TASK-ORG-047](../../../docs/09-tasks/frontend/task-org-047-atualizar-os-cargos-do-setor-em-vinculos.md), cujos critérios de bloqueio só são verificáveis no mock enquanto a TASK-ORG-060 não for feita;
- a TASK-DOC-052 incorpora as regras criadas aqui.

## Critérios de aceite

- [x] Existe uma lista fechada de impedimentos para a inativação de propriedade, de setor e de cargo e para a retirada de setor do tipo e de cargo do setor, com quem decidiu e a data.
- [x] Cada impedimento tem código de erro e campos de `details` definidos na resposta 409 do contrato.
- [x] As mensagens de bloqueio de cada caso estão registradas nas Mensagens de Estrutura Organizacional ou de Vínculos.
- [x] O destino das ações "Ver vínculos" e "Ver colaboradores" está registrado na especificação ou na Feature Spec correspondente.
- [x] Nenhuma regra nova reutiliza identificador descontinuado.

## Pendências

As três pendências originais desta Task foram decididas na página de decisões e na página de esclarecimentos da TASK-DOC-066, publicadas no claude.ai:

| Assunto | Decisão | Quem decidiu e quando |
| --- | --- | --- |
| Transferências pendentes | Não impedem nenhuma das ações; a `RN-ORG-137` recebe ressalva | Bianca Volpato e Eduardo Kipper, 2026-10-30 |
| Vários impedimentos ao mesmo tempo | Um único 409 por operação, com as contagens em `details` | Eduardo Kipper, 2026-10-30 |
| Serviço de Usuários indisponível | Recusa com 503 `SERVICE_UNAVAILABLE` | Eduardo Kipper, 2026-10-31 |
| Convites pendentes | Não impedem nenhuma das ações: são cancelados, e quem enviou cada convite é notificado no aplicativo, com o motivo | Eduardo Kipper, 2026-10-31 e 2026-11-05 |
| Inativação de propriedade | Impedida por usuários com vínculo ativo; o bloqueio mostra os usuários e, separados, os convites que seriam cancelados | Eduardo Kipper, 2026-10-31; Guilherme Fischer, 2026-11-07 |
| Inativação de setor | Impedida só pelo vínculo com tipo de propriedade; o bloqueio detalha só por tipo de propriedade | Eduardo Kipper, 2026-10-31 e 2026-11-10 |
| Cargos da lista do setor na inativação do setor | Não impedem: a inativação retira os cargos da lista do setor, e cada cargo continua ativo nos demais setores. Se o 409 ou a confirmação informam quantos cargos sairiam da lista continua PENDENTE | Eduardo Kipper, 2026-11-10, na revisão do PR #240 |
| Inativação de cargo | Impedida só por ocupantes ativos; os cargos inferiores herdam o cargo superior, também na exclusão, e passam ao topo quando o cargo removido está no topo da árvore | Eduardo Kipper, 2026-10-31, 2026-11-05 e 2026-11-09 |
| Retirada de setor do tipo | Impedida por usuários ativos em alguma propriedade do tipo | Eduardo Kipper, 2026-10-31 |
| Retirada de cargo do setor | Impedida por ocupantes ativos no setor (`RN-ORG-203`) | Eduardo Kipper, 2026-10-31 |
| Código do cargo | `JOB_TITLE_HAS_LINKED_USERS` na inativação e na retirada | Eduardo Kipper, 2026-10-31 |
| `details` dos 409 | As contagens que bloqueiam e, à parte, em `details.effects`, o que seria cancelado ou reorganizado; nome e forma aprovados | Guilherme Fischer, 2026-11-07; Eduardo Kipper, 2026-11-09 |
| Contagens com valor zero em `details` | Sempre aparecem | Eduardo Kipper, 2026-11-09 |
| Retirada de cargo com o Serviço de Usuários indisponível | Recusa com 503 `SERVICE_UNAVAILABLE`, nada é aplicado | Eduardo Kipper, 2026-11-09 |
| Destino da ação do bloqueio | **Ver colaboradores**, que abre a tela de usuários filtrada pela propriedade, pelo setor ou pelo cargo | Eduardo Kipper e Bianca Volpato, 2026-11-03 |
| Responsabilidades do setor | Continuam existindo, conforme a TASK-DOC-083, e não impedem a inativação do setor. A decisão de 2026-10-31, que as descontinuava, e a TASK-DOC-085, criada por Guilherme Fischer em 2026-11-06 para retirá-las do acervo, foram substituídas | Eduardo Kipper, 2026-11-09, na revisão do PR #240 |
| Quantidade de convites antes da confirmação | A operação de consulta prévia fica pendente no contrato até a TASK-UX-022 | Guilherme Fischer, 2026-11-07 |
| Responsável pela consulta prévia | O desenho no contrato e a implementação no backend ficam com Guilherme Fischer | Eduardo Kipper, 2026-11-10, na revisão do PR #240 |
| Convites a cancelar nas retiradas de setor do tipo e de cargo do setor | `details.effects.pendingInvitationsCount`, no nível de `details`, traz o total da operação, inclusive os convites das propriedades e dos cargos que não bloquearam. Opção não escolhida: contar só os convites das propriedades e dos cargos que bloquearam | Guilherme Fischer, 2026-11-10, na revisão do PR #240 |
| Ação do bloqueio da inativação do setor | Revista na TASK-UX-022, porque **Ver colaboradores** não leva ao que resolve o bloqueio. Opção não escolhida: trocar já a ação por uma que leve a Vínculos → Propriedades | Guilherme Fischer, 2026-11-10, na revisão do PR #240 |

Decisão de Guilherme Fischer de 2026-10-31: as regras de negócio citadas no Escopo não são alteradas nesta Task. Motivo: as decisões já tomadas não contradizem o texto delas, e as que dependem de Eduardo Kipper seguem para a TASK-DOC-052. Opção não escolhida: registrar os impedimentos nessas regras.

> **Registro — conclusão.** Evidência de cada critério, nos documentos desta branch:
>
> - critério 1: os impedimentos de cada caso, com quem decidiu e a data, estão nas operações `inactivateProperty`, `inactivateSector`, `inactivateJobTitle`, `replacePropertyTypeSectors` e `replaceSectorJobTitles` do [Contrato OpenAPI de Estrutura Organizacional](../../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) e nas FEAT-ORG-001, 003, 005 e 008; a tabela acima resume a lista;
> - critério 2: cada 409 dessas operações tem o código (`PROPERTY_HAS_LINKED_USERS`, `SECTOR_HAS_LINKED_USERS` ou `JOB_TITLE_HAS_LINKED_USERS`), a descrição dos campos de `details` e um exemplo; o contrato passa na validação OpenAPI;
> - critério 3: as mensagens de bloqueio de cada caso estão nas seções 4.4, 4.5, 5.2 e 6.2 das [Mensagens de Estrutura Organizacional](../../../docs/05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-estrutura-organizacional.md) e na seção 5.1 das [Mensagens de Vínculos](../../../docs/05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-vinculos.md), como textos propostos;
> - critério 4: **Ver colaboradores** e o filtro de cada caso estão nas FEAT-ORG-001, 003 e 005 e nas Mensagens de Estrutura Organizacional;
> - critério 5: a única regra nova é a `RN-ORG-203`, inédita; as regras descontinuadas, como a `RN-ORG-94`, não foram reutilizadas.

> **Registro — critério marcado com ressalva.** O critério 3 foi marcado com textos propostos, que a [TASK-UX-022](../../../docs/09-tasks/ux-ui/task-ux-022-especificar-o-aviso-de-convites-cancelados-e-o-detalhe-dos-bloqueios.md) valida, inclusive a confirmação que informa os convites a cancelar.

> **Registro — documentos propostos.** Esta Task propôs, em `rascunhos/`, novas versões do contrato OpenAPI de Estrutura Organizacional, do ADR-017 (convites deixam de impedir a retirada de setor do tipo), do ADR-030 (herança do cargo superior), das FEAT-ORG-001, 003, 005 e 008, das Mensagens de Estrutura Organizacional e de Vínculos e da Especificação de UX/UI de Vínculos, e criou o rascunho da TASK-UX-022. As novas versões aprovadas por Eduardo Kipper em 2026-11-09 (contrato, ADR-017, ADR-030, FEAT-ORG-001, 003, 005 e 008 e TASK-ORG-060) foram promovidas para `docs/` em 2026-11-09. Em 2026-11-10, foram promovidas as novas versões da FEAT-ORG-005 e da TASK-ORG-060, aprovadas por João Emanuel Danielski, e as Mensagens de Estrutura Organizacional e de Vínculos, a Especificação de UX/UI de Vínculos e a TASK-UX-022, aprovadas por Bianca Volpato. Na revisão de Eduardo Kipper de 2026-11-10, a FEAT-ORG-005 e a TASK-ORG-060 voltaram a `rascunhos/`, para aprovação dele, e `docs/` voltou às versões de 2026-11-09; o contrato, a FEAT-ORG-003, a FEAT-ORG-008 e a TASK-UX-022 ganharam novas versões em `rascunhos/` com as decisões dele de 2026-11-10. O rascunho da TASK-DOC-085 foi retirado em 2026-11-09, pela decisão sobre as responsabilidades do setor; o identificador não deve ser reutilizado. Nas Regras de Negócio, entraram só a ressalva da `RN-ORG-137` e a `RN-ORG-203`.

> **Registro — impacto em outras Tasks**, sem alterá-las:
>
> - TASK-ORG-060: implementar os impedimentos acima, `details.effects`, o cancelamento dos convites com notificação e a herança do cargo superior; os convites e os cargos inferiores deixam de bloquear; retirar `activeResponsibilitiesCount` do 409 de `inactivateSector`. Dependências que ainda não existem, a registrar na TASK-ORG-060: operações do contrato de Usuários para cancelar os convites pendentes por propriedade, por setor e por cargo no setor e para contar os ocupantes por setor e cargo (hoje há só `cancelInvitation`, um convite por vez), e o mecanismo de notificações no aplicativo, com o serviço que as envia;
> - TASK-ORG-057: `JOB_TITLE_HAS_ACTIVE_SUBORDINATES` saiu do contrato; a TASK-ORG-060 retira a recusa entregue pela TASK-ORG-057 e aplica a herança do cargo superior na inativação e na exclusão;
> - TASK-ORG-031, 038 e 043: os bloqueios passam a ter **Ver colaboradores** e o título "Não é possível inativar"; os convites e, no cargo, os cargos inferiores deixam de ser impedimento;
> - TASK-ORG-046 e 047: as retiradas deixam de ser bloqueadas por convites, e o VINC 12.1 segue a seção 4.5 das Mensagens;
> - TASK-DOC-052: conciliar com as decisões desta Task as `RN-ORG-16`, `RN-ORG-56` a `RN-ORG-58`, `RN-ORG-61` a `RN-ORG-64`, `RN-ORG-84`, `RN-ORG-85`, `RN-ORG-100` e `RN-ORG-101`.

> **PENDENTE:** o mecanismo de notificações no aplicativo, o texto da notificação e o serviço que a envia não estão documentados.

> **PENDENTE:** a operação de consulta prévia da quantidade de convites a cancelar. O desenho no contrato e a implementação no backend ficam com Guilherme Fischer, por decisão de Eduardo Kipper de 2026-11-10, depois da TASK-UX-022. As Tasks serão criadas quando a TASK-UX-022 for concluída.

> **PENDENTE:** se o 409 de `inactivateSector` ou a confirmação informam quantos cargos seriam retirados da lista do setor, a decidir por Eduardo Kipper.

> **PENDENTE:** as operações de cancelamento de convites em lote e de contagem de ocupantes por setor e cargo são propostas no contrato de Usuários pela [TASK-DOC-086](../../../docs/09-tasks/documentacao/task-doc-086-cancelamento-de-convites-e-contagens-para-estrutura.md); a Task de backend que as implementa no `users-api` ainda não existe.
