---
tipo: adr
status: aprovado
identificador: ADR-017
decisao: aceito
modulo: estrutura-organizacional
area: arquitetura
atualizado_em: 2026-11-09
aprovado_por: Eduardo Kipper
aprovado_em: 2026-11-09
tags:
  - tipo/adr
  - status/aprovado
  - decisao/aceito
  - modulo/estrutura-organizacional
  - area/arquitetura
---

# ADR-017 — Presença multivalorada e vínculo atômico de setores

| Campo | Valor |
|---|---|
| Status | Aceito |
| Data | 2026-10-05 |
| Decisores | Eduardo Kipper |
| Revisão | Substitui a versão aceita em 2026-09-23 quanto ao vínculo de setores, que passa da propriedade ao tipo de propriedade. Revisão de 2026-10-20: a permissão do vínculo passa a ter três partes, conforme a TASK-DOC-045. Revisão de 2026-11-09: convites pendentes deixam de impedir a retirada de setor do tipo e passam a ser cancelados, com notificação no aplicativo a quem enviou cada convite, por decisões de Eduardo Kipper de 2026-10-31 e 2026-11-05, registradas na [TASK-DOC-066](../../09-tasks/documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md) |

## Contexto

O contrato anterior restringia um setor a hotéis ou a sedes, como se a presença fosse um valor único. Um mesmo setor pode existir nos dois tipos de propriedade. Também não havia contrato para manter os vínculos entre setor e propriedade.

A versão de 2026-09-23 deste ADR vinculava os setores a cada propriedade, por `PUT /properties/{id}/sectors`. Em 2026-10-05, Eduardo Kipper revisou essa decisão a partir de discussão da equipe: os setores passam a ser vinculados ao **tipo de propriedade**, e todas as propriedades de um tipo assumem os mesmos setores, com os cargos já vinculados a eles. Assim, a estrutura de setores é mantida uma vez por tipo, e não repetida em cada hotel.

## Decisão

### Vínculo pelo tipo de propriedade

Os setores são vinculados ao tipo de propriedade — hoje `hotel` e `headquarters`, conforme `PropertyType` no contrato —, e não a uma propriedade específica.

| Elemento | Comportamento |
|---|---|
| Setores de uma propriedade | Exatamente os setores vinculados ao tipo dela; não há inclusão nem retirada individual |
| Propriedade cadastrada depois do vínculo | Assume, desde o cadastro, os setores do seu tipo |
| Cargos | Os cargos de cada setor ficam disponíveis em todas as propriedades do tipo |
| Tipo da propriedade | Definido no cadastro e **imutável** depois dele |

A imutabilidade do tipo evita que uma propriedade troque de conjunto de setores fora da operação de vínculo.

A decisão trata apenas de quais setores existem em cada propriedade. Os responsáveis específicos do setor na propriedade continuam definidos por propriedade.

### Presença derivada

`sector.presence` é uma **lista somente leitura**, sempre calculada a partir dos tipos de propriedade aos quais o setor está vinculado.

- Retirado o setor de um tipo, esse tipo sai da lista;
- um setor sem vínculo algum tem lista vazia, e isso é estado válido;
- não existe estado em que `presence` divirja dos vínculos, porque ela não é armazenada de forma independente.

### Substituição atômica dos vínculos

`PUT /property-types/{type}/sectors` substitui **a lista completa** de `sectorIds` do tipo, em uma única operação. `GET /property-types/{type}/sectors` devolve a lista vigente.

`PUT /properties/{id}/sectors` deixa de existir.

### Controle otimista de concorrência

A substituição da lista completa exige controle otimista, sob pena de duas atualizações simultâneas descartarem silenciosamente a alteração uma da outra:

| Elemento | Comportamento |
|---|---|
| `GET /property-types/{type}/sectors` | Devolve o header `ETag` com a versão atual dos setores do tipo |
| `PUT /property-types/{type}/sectors` | Exige o header `If-Match` com esse valor |
| Divergência entre `If-Match` e versão atual | HTTP 412 com `PRECONDITION_FAILED` |
| Ausência do header | HTTP 428 com `PRECONDITION_REQUIRED` |

A versão dos setores do tipo é uma **coluna inteira por tipo de propriedade, incrementada a cada substituição**. O `ETag` é esse valor.

A propriedade mantém a própria versão, com o mesmo controle em `GET /properties/{id}`, `PUT /properties/{id}` e `POST /properties/{id}/inactivate`: duas telas abertas sobre a mesma propriedade não podem se sobrescrever. Como os setores deixam de ser escritos na propriedade, a substituição de setores do tipo não incrementa a versão das propriedades.

### Tratamento dos `sectorIds`

Falha total, sem aplicação parcial:

| Situação | Resultado |
|---|---|
| Id inexistente | HTTP 400, nada é aplicado |
| Id não autorizado | HTTP 403, nada é aplicado |
| Ids repetidos no envio | Tratados como conjunto, sem erro |
| Retirada de setor que tem usuários ativos em qualquer propriedade do tipo | HTTP 409 com `SECTOR_HAS_LINKED_USERS`, nada é aplicado; `details` identifica as propriedades e as contagens que bloquearam e, em `effects`, os convites pendentes que seriam cancelados |
| Retirada de setor com convites pendentes e sem usuários ativos nas propriedades do tipo | A retirada é aplicada; os convites pendentes do setor nas propriedades do tipo são cancelados, e quem enviou cada convite é notificado no aplicativo, com o motivo |
| Retirada de setor com o Serviço de Usuários indisponível | HTTP 503 com `SERVICE_UNAVAILABLE`, nada é aplicado |

A atomicidade é o ponto: o estado final é exatamente o que o cliente enviou, ou nada muda. Duplicados não geram erro porque a intenção é inequívoca — a lista é um conjunto. O bloqueio por usuários vale para o tipo inteiro: basta uma propriedade com usuários no setor para recusar a retirada.

Os convites pendentes não impedem a retirada desde a revisão de 2026-11-09: eles são cancelados para que nenhum convite fique apontando para um setor que o tipo não tem mais, e o convidado pode receber novo convite. Opção não escolhida: os convites pendentes impedirem a retirada, como na versão de 2026-10-05. O mecanismo de notificações no aplicativo e a operação do contrato de Usuários que cancela os convites em lote ainda não existem e são dependências da TASK-ORG-060.

O código `SECTOR_HAS_LINKED_USERS` entra no catálogo do [ADR-019](ADR-019-respostas-autorizacao.md).

### Permissões

| Operação | Permissão |
|---|---|
| `GET /property-types/{type}/sectors` | `structures.sectors.read` |
| `PUT /property-types/{type}/sectors` | `structures.propertyTypeSectors.update` |

A alteração atinge todas as propriedades do tipo de uma só vez, por isso tem permissão própria, separada da edição de propriedade e da edição de setor.

Em 2026-10-20, Eduardo Kipper decidiu que o código dessa permissão segue o formato de três partes do `PermissionCode`, do Contrato OpenAPI de Usuários: o recurso aninhado recebe nome composto em camelCase (`propertyTypeSectors`), sem quarta parte. O nome anterior, de quatro partes, não podia ser registrado no catálogo de permissões.

## Consequências

- Representa a realidade sem duplicar setores por tipo de propriedade;
- mantém a estrutura de setores uma vez por tipo, em vez de repeti-la em cada propriedade; em troca, não há como uma propriedade ter um setor que as demais do mesmo tipo não têm;
- elimina por construção a inconsistência entre `presence` e vínculos;
- a atualização atômica simplifica o estado esperado pelo frontend, que envia o conjunto pretendido e não uma sequência de operações;
- a tela que esperava um valor único de presença precisa ser alterada;
- o cliente passa a enviar a lista completa ao atualizar, e não apenas a diferença;
- o cliente precisa guardar o `ETag` da leitura e tratar o HTTP 412 recarregando a lista antes de nova tentativa;
- o backend mantém duas versões independentes: a da propriedade e a dos setores de cada tipo;
- uma retirada pode ser bloqueada por uma única propriedade do tipo; a interface precisa mostrar quais propriedades bloquearam, a partir de `details`;
- com a revisão de 2026-11-09, a retirada pode cancelar convites pendentes; a interface informa quantos serão cancelados, conforme a TASK-UX-022, e o contrato de Usuários precisa de uma operação que cancele os convites em lote;
- com o tipo imutável, `type` deixa de ser aceito em `PUT /properties/{id}` e passa a ser recusado com HTTP 400, conforme o [ADR-011](ADR-011-validacao-http-400-segura-e-estrita.md); corrigir um tipo cadastrado errado exige inativar a propriedade e cadastrar outra;
- um setor sem vínculo algum continua existindo com lista vazia, o que a interface precisa saber exibir;
- a nova permissão `structures.propertyTypeSectors.update` precisa constar da [Matriz de permissões de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/matriz-de-permissoes.md);
- a [FEAT-ORG-002 — Vínculo de setores à propriedade](../../03-modulos/estrutura-organizacional/features/feat-org-002-vinculo-de-setores-a-propriedade.md), a [TASK-ORG-002 — Controle otimista e vínculo atômico de setores](../../09-tasks/backend/task-org-002-controle-otimista-e-vinculo-de-setores.md), a [TASK-ORG-006 — Ajustar o aplicativo às decisões de Estrutura Organizacional](../../09-tasks/frontend/task-org-006-ajustes-do-aplicativo-de-estrutura.md) e o contrato, na [TASK-DOC-038](../../09-tasks/documentacao/task-doc-038-completar-contrato-de-estrutura-para-as-features.md), precisam refletir esta revisão;
- as [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md), que descrevem o vínculo Setor × Propriedade na seção 4.2 e em `RN-ORG-55` a `RN-ORG-58`, precisam ser revistas.

## Alternativas consideradas

Sobre o vínculo:

- **Vínculo por propriedade, da versão de 2026-09-23:** substituída por exigir que a mesma estrutura de setores seja repetida e mantida em cada hotel;
- **Herança do tipo com ajustes por propriedade:** rejeitada; toda propriedade tem exatamente os setores do seu tipo;
- **Tipos declarados no próprio setor, com `If-Match` do setor:** preterida em favor de manter, no tipo, a lista completa e atômica que esta decisão já adotava para a propriedade;
- **Retirar o setor apenas das propriedades sem usuários:** rejeitada por produzir propriedades do mesmo tipo com setores diferentes;
- **Permitir a troca de tipo da propriedade, com bloqueio:** rejeitada em favor do tipo imutável.

Sobre a presença:

- **Um tipo de presença por setor:** rejeitada pela limitação funcional, já que um setor pode existir em hotéis e em sedes;
- **Presença derivada mas preservando o último valor conhecido:** rejeitada por permitir `presence` que não corresponde a vínculo nenhum;
- **Presença derivada e sobrescrevível manualmente:** rejeitada por reabrir a inconsistência que esta decisão fecha;
- **Recusar a remoção do último vínculo:** rejeitada por travar reorganizações legítimas em que o setor fica temporariamente sem propriedade.

Sobre a atualização dos vínculos:

- **Rotas separadas de adicionar e remover:** rejeitada por facilitar estado parcial;
- **Última escrita vence:** rejeitada por aceitar a perda silenciosa de atualizações simultâneas;
- **Campo `expectedVersion` no corpo, com HTTP 409:** rejeitada por resolver o mesmo problema fora do mecanismo já previsto pelo HTTP.

Sobre a derivação da versão:

- **Hash do estado serializado:** preterida por exigir recálculo a cada leitura e por ser sensível à ordem de serialização dos campos;
- **`updated_at` como versão:** rejeitada porque duas escritas no mesmo instante de relógio podem gerar o mesmo valor, deixando passar a sobrescrita que o controle deveria impedir;
- **Controle apenas na substituição de setores:** rejeitada por deixar a edição do cadastro da propriedade com perda silenciosa.

Sobre os `sectorIds` e a recusa:

- **Aplicação parcial, devolvendo os rejeitados:** rejeitada por produzir exatamente o estado parcial que motivou descartar as rotas de adicionar e remover;
- **Duplicado como erro explícito:** rejeitada por recusar uma requisição cuja intenção era clara;
- **Sempre HTTP 400, sem distinguir não autorizado:** preterida por dificultar o diagnóstico de quem tem permissão parcial;
- **Reutilizar `PROPERTY_HAS_LINKED_USERS`:** rejeitada porque esse código descreve a inativação da propriedade, e não a retirada de um setor.

Sobre a permissão:

- **Reutilizar `structures.properties.update` ou `structures.sectors.update`:** rejeitada porque a alteração atinge todas as propriedades do tipo, e não uma propriedade ou um setor.

## Critérios de revisão

Reavaliar o controle otimista se ele mostrar-se excessivo para operações de baixa concorrência, e reavaliar a substituição total se a lista de setores de um tipo crescer a ponto de tornar o envio completo custoso. Reavaliar a herança pura se surgirem propriedades do mesmo tipo que precisem, de fato, de setores diferentes.

## Referências

- [Contrato OpenAPI de Estrutura Organizacional](../../04-contratos/openapi/estrutura-organizacional.openapi.yaml), esquemas `Sector` e `PropertyType`;
- [Regras de negócio de Estrutura Organizacional](../../03-modulos/estrutura-organizacional/regras-de-negocio.md), quanto a setores globais e vínculos Setor × Propriedade;
- [ADR-011 — Validação HTTP 400 segura e estrita](ADR-011-validacao-http-400-segura-e-estrita.md);
- [ADR-019 — Respostas e erros de autorização](ADR-019-respostas-autorizacao.md), origem dos códigos `PRECONDITION_FAILED`, `PRECONDITION_REQUIRED` e `SECTOR_HAS_LINKED_USERS` no catálogo;
- [ADR-020 — Catálogo de cargos em rota própria](ADR-020-catalogo-cargos-rota-propria.md);
- [HLD geral do SURA, seção 5.3](../hld/hld-geral-sura.md#53-microsserviços).
