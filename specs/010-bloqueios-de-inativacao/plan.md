# Plano de implementação: Bloqueios de inativação e cancelamento de convites

**Branch da spec**: `feat/SPEC-010-bloqueios-de-inativacao` | **Data**: 2026-12-08, revisto em 2026-12-10, 2026-12-14 e 2026-12-15 | **Spec**: [spec.md](spec.md)

**Entrada**: especificação da funcionalidade em `specs/010-bloqueios-de-inativacao/spec.md`

**Observação**: este arquivo é do Tech Lead (ADR-039, item 4): as decisões técnicas da funcionalidade ficam aqui. Uma dúvida do dev durante a implementação indica que o plano precisa de ajuste.

## Resumo

A Estrutura Organizacional passa a recusar a inativação e a retirada só pelos impedimentos decididos na TASK-DOC-066, com as contagens reais do Serviço de Usuários. Ao concluir, cancela os convites pendentes afetados, retira os cargos da lista do setor inativado e religa os cargos de baixo do cargo removido. O aplicativo mostra, antes de confirmar, quantos convites serão cancelados e, depois de concluir, quantos foram cancelados. As decisões de mão única dos bloqueios estão no [ADR-052 — Bloqueios de inativação e de retirada de vínculo](../../docs/02-arquitetura/adrs/ADR-052-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md), que este plano segue.

A abordagem técnica, detalhada na [pesquisa](research.md):

- **Uma operação só entre os dois serviços** (D1, esclarecimento de 2026-12-08):
  - cada uma das cinco operações que cancelam convites roda no `org-api` numa transação única;
  - o cancelamento é chamado antes da confirmação, e a transação só é confirmada depois do sucesso dele;
  - com falha do `users-api`, há uma repetição com a mesma chave (D5) e depois 503, sem nada gravado;
  - a exceção rara da spec fica registrada em auditoria e log (D13).
- **Cancelamento em lote no `users-api`:**
  - operação interna nova, `cancelPendingInvitations`, por alvos (D3);
  - revoga a senha temporária antes de mudar a situação (D2);
  - grava o motivo, a origem e a chave em cada cancelamento (D12).
- **Contagens:**
  - `countPropertyUserLinks` passa a devolver os convites pendentes;
  - operação interna nova `countStructureUserLinks`, para setor, cargo e par setor e cargo, com o mesmo filtro do cancelamento (D4).
- **Consulta prévia:** cinco operações de leitura no `org-api`, que usam a mesma avaliação da recusa (D6).
- **Efeitos:** retirada da lista de cargos do setor inativado (D8) e herança do cargo superior (D7). Saem `JOB_TITLE_HAS_ACTIVE_SUBORDINATES` e `activeResponsibilitiesCount`.
- **Autenticação entre serviços:** o `org-api` passa a enviar o token de serviço ao `users-api`, e o `users-api`, à Auth API (D11).
- **Conclusão:** a resposta 200 das cinco operações traz `effects.cancelledInvitationsCount`, opcional, com a quantidade de convites de fato cancelados (D19, DEC-061 q2).
- **Aplicativo:** as cinco confirmações chamam a consulta prévia antes de abrir (D16); o aviso de sucesso mostra a quantidade cancelada, lida da resposta (D19); os bloqueios e o 503 seguem os frames 10.x da página da spec no Figma (D20).

Os bloqueios, os efeitos e a consulta prévia seguem o ADR-052, já na `dev`. A revisão do ADR-026, feita nesta branch em 2026-12-08, registra as decisões de mão única do convite: o cancelamento pela Estrutura Organizacional, sem ser quem convidou; a ordem da revogação; e os dados novos (D12).

O aviso a quem enviou o convite cancelado não é desta spec: vai para a SPEC-040 — Notificações do SURA (DEC-060, que substitui a DEC-048 q1 nesse ponto). Nenhuma tela desta spec promete o aviso.

## Contexto técnico

**Linguagem e versão**: Python 3.12 (`users-api` e `org-api`); JavaScript no aplicativo React Native com Expo (`apps/mobile`).

**Dependências principais**: FastAPI, Pydantic v2, SQLAlchemy e Alembic nos serviços, e `httpx` nos clientes; `sura-common` (`service_auth`) para o token de serviço no `org-api`; Jest com `jest-expo` no aplicativo. Nenhuma dependência nova.

**Armazenamento**: PostgreSQL de cada serviço (ADR-001).
- **`users-api`:** migração `user033a`, com cinco colunas novas em `invitation_cancellations` e índices em `user_official_links`.
- **`org-api`:** sem migração ([modelo de dados](data-model.md)).

**Testes**: pytest em `tests/unit`, `tests/contract` e `tests/integration` dos dois serviços; Jest no aplicativo. Os casos estão em [contracts/casos-de-teste.md](contracts/casos-de-teste.md).

**Plataforma alvo**: serviços em contêineres gerenciados (ADR-002); aplicativo Android e iOS.

**Partes afetadas**:
- código: `services/users-api`, `services/org-api` e `apps/mobile`;
- contratos de Usuários e de Estrutura Organizacional;
- ADR-026 (revisto nesta branch) e ADR-052 (seguido);
- Mensagens e especificações de UX/UI, pela UX/UI (FR-018 a FR-022).

**Metas de desempenho**: nenhuma meta nova.
- A recusa e a consulta prévia fazem uma ou duas contagens no `users-api`, com o timeout atual de 2 s.
- O cancelamento revoga uma credencial por convite na Auth API, com timeout de 15 s no total (D10).
- A transação do `org-api` fica aberta durante essas chamadas, em ações de administração raras (D18).

**Restrições**: segurança e LGPD (constituição, IV). As rotas internas seguem o ADR-031, e o cancelamento revoga a credencial temporária antes de mudar a situação (ADR-026 revisto). Nenhuma resposta ou log traz senha ou token.

**Escala e escopo**: 6 operações de Estrutura Organizacional alteradas; 5 consultas prévias novas; 2 operações internas novas e 1 ajustada no Serviço de Usuários; 5 confirmações no aplicativo.

## Verificação da constituição

*BLOQUEIO: precisa passar antes da pesquisa da Fase 0. Confira de novo depois do desenho da Fase 1.*

| Princípio | Situação | Como é atendido |
| --- | --- | --- |
| I. Spec primeiro | Passa | `spec.md` revisado (comentário no #189), esclarecido de 2026-12-07 a 2026-12-10 (DEC-060, DEC-061 q2, DEC-033 q5 e DEC-083) e com os frames da página da spec no Figma. Não há dúvida em aberto. Spec, plano, contratos e ADR estão na branch da spec, antes do código |
| II. Contrato primeiro e compatível | Passa | Os dois contratos são alterados neste PR (abaixo). Há só acréscimos: operações novas, `details.effects.removedJobTitlesCount`, `effects.cancelledInvitationsCount` opcional nas respostas 200 das cinco operações (D19) e a declaração do token de serviço que o `users-api` já exige. Sai `JOB_TITLE_HAS_ACTIVE_SUBORDINATES`, que o contrato já não previa desde a TASK-DOC-066. `camelCase`, `/api/v1`, validação e respostas de autorização seguem o ADR-010, o ADR-011, o ADR-012 e o ADR-019 |
| III. Serviços donos dos próprios dados | Passa | O convite continua só no `users-api`, e o `org-api` o cancela por API (D3). Nada é replicado. O `sura-common` só fornece o provedor de token que já existe |
| IV. Segurança, autorização e LGPD | Passa | As decisões de mão única estão no ADR-052 (bloqueios) e no ADR-026 revisto neste PR (D12 e D14). As rotas internas exigem o token de serviço fora de `local` e `test` (D11). A consulta prévia usa a permissão e o escopo da ação. O cancelamento revoga a credencial (D2) |
| V. Auditoria e observabilidade | Passa | Auditoria por convite no `users-api` e por operação no `org-api`, com a `operationKey` ligando as duas. A exceção da spec gera um evento com `success=false` e um log de erro. A correlação é propagada nas chamadas (D13) |
| VI. Testes em camadas | Passa | Cada cenário de aceite tem caso na [tabela de casos de teste](contracts/casos-de-teste.md) e tarefa no `tasks.md`. Os cenários 4.1 a 4.4 e 4.6 a 4.9 têm teste Jest; o 4.5, revisão de textos, tem verificação manual, com o resultado na descrição do PR |
| VII. Telas e estados | Passa | Estados e frames 10.x estão na spec. A falha da consulta prévia segue o padrão do 10.05 (DEC-083 q1), e o título do CARG 10.05 é "Não foi possível inativar agora" (DEC-083 q2) |
| VIII. Clientes sem regra de negócio | Passa | O aplicativo só mostra o que a consulta prévia e a resposta da operação devolvem. A contagem e o bloqueio são do servidor (D16 e D19) |
| IX. Simplicidade | Passa | Sem serviço, fila, tabela ou dependência nova. A transação única vale só para as cinco operações, sem unit of work genérico (D1). Uma contagem nova cobre setor, cargo e par setor e cargo (D4) |

**Depois do desenho da Fase 1**: a verificação continua igual. O desenho acrescentou as cinco consultas prévias e as duas operações internas, já cobertas nos princípios II e IV.

**Revisão de 2026-12-10**: continua igual. O campo `effects` (D19) é acréscimo opcional, e a conferência dos frames 10.x (D20) não acrescenta serviço nem dependência.

**Revisão de 2026-12-14**: continua igual. As decisões D21 a D25 não acrescentam rota, schema, serviço nem dependência.

## Contratos e decisões do acervo

- **Contratos** (alterados neste PR):
  - [Contrato OpenAPI de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml):
    - operação interna nova `cancelPendingInvitations` (`POST /users/invitations/pending-cancellations`), com `APROVADO_NAO_IMPLEMENTADO` (FR-012, FR-013 e FR-016);
    - operação interna nova `countStructureUserLinks` (`GET /users/structure-link-counts`), com `APROVADO_NAO_IMPLEMENTADO` (FR-011);
    - em `countPropertyUserLinks`, a pendência passa a citar esta spec (FR-010), e o status continua `AJUSTE_APROVADO`;
    - `countPropertyUserLinks` e `countSectorUserLinks` declaram o token de serviço e `X-Forwarded-Authorization` (D11);
    - parâmetro `ForwardedAuthorization` e schemas novos.
  - [Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml):
    - cinco consultas prévias novas, com `APROVADO_NAO_IMPLEMENTADO` (FR-017);
    - nas seis operações:
      - as pendências do cancelamento em lote e da consulta prévia dão lugar às operações novas;
      - o texto do aviso a quem convidou passa a apontar para a SPEC-040 — Notificações do SURA (DEC-048 q1 e DEC-060), sem promessa de aviso nas telas;
      - a descrição cita o ADR-052;
      - a resposta 200 ganha `effects.cancelledInvitationsCount`, opcional, nos schemas novos `CompletedOperationEffects`, `PropertyInactivationEnvelope`, `SectorInactivationEnvelope`, `JobTitleInactivationEnvelope`, `PropertyTypeSectorsReplacementEnvelope` e `SectorJobTitlesReplacementEnvelope`, com o mesmo `data` de antes (D19, DEC-061 q2). `deleteJobTitle` não cancela convites e não muda;
      - o 503 cita o Serviço de Usuários;
    - `inactivateSector` ganha `details.effects.removedJobTitlesCount` e perde a pendência da contagem dos cargos, decidida em 2026-12-07;
    - as seis operações continuam `AJUSTE_APROVADO` até a implementação.
    - validação: `npx @redocly/cli lint` sem erro nem aviso em 2026-12-10, como na `dev`.
  - A pasta `contracts/` desta spec só tem a [tabela de casos de teste](contracts/casos-de-teste.md), que não substitui os contratos oficiais.
- **ADRs**:
  - **Seguido:** [ADR-052 — Bloqueios de inativação e de retirada de vínculo](../../docs/02-arquitetura/adrs/ADR-052-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md), da DOC-066: o que bloqueia, o que não bloqueia, o cancelamento dos convites, o 409 único com `details.effects`, o 503 e a consulta prévia. O aviso a quem enviou o convite já está apontado para a SPEC-040 (DEC-060).
  - **Revisto neste PR:** [ADR-026 — Convite e credencial temporária](../../docs/02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md), com a seção "Cancelamento pela Estrutura Organizacional" (D2, D12 e D14).
  - **Seguidos:** ADR-001, ADR-007, ADR-008, ADR-010, ADR-011, ADR-012, ADR-017, ADR-019, ADR-021, ADR-025, ADR-029, ADR-030 e ADR-031.
- **Conflitos com outras specs** (AGENTS.md, "Como agir", item 5):
  - **SPEC-005 (já na `dev`), #142 (SPEC-006), #141 (SPEC-007) e #143 (SPEC-008), ainda fora da `dev` em 2026-12-14:** os mocks e as telas delas seguem o contrato atual, que este PR só amplia. A ordem e a divisão das telas estão em D17. A ordem de merge é SPEC-006 e SPEC-007 → SPEC-008 → SPEC-012 → esta spec (DEC-122 q1), e as verificações no modo API que essas specs deixavam para depois desta vieram para cá (T082 a T084, D31). As decisões 4 da SPEC-005, 3 da SPEC-006, 5 da SPEC-007 e 3 da SPEC-008, que deixavam pontos para este plano, ficam atendidas assim:
    - o aplicativo das retiradas é da SPEC-008;
    - a quantidade de convites nas confirmações é desta spec;
    - o 503 da tela de cargo segue o CARG 10.05, com o título da DEC-083 q2 (D20).
  - **SPEC-013 (já na `dev`):** os responsáveis da propriedade ficam em `property_managers`, e a inativação os encerra e audita `endedResponsibilities`. A transação única de D1 mantém essa gravação, e os metadados de D13 se somam aos dela.
  - **SPEC-005 e SPEC-006 (DEC-061 q1):** o PROP 05.24 e o SET 06.48 ficam sem o número de convites cancelados até o contrato trazê-lo. O contrato passa a trazê-lo neste PR (`effects.cancelledInvitationsCount`, D19). As duas specs não precisam mudar: o campo é opcional, e os mocks e as telas delas continuam válidos. A troca do aviso de sucesso pelo PROP 10.04 e pelo SET 10.04 é desta spec, sobre a versão delas (D17 e D20).
  - **SPEC-040 — Notificações do SURA (DEC-060):** o aviso a quem enviou o convite cancelado é dela, e não mais da SPEC-028 (#165). O motivo, a origem e a `operationKey` gravados aqui são a base desse aviso. O NOTIF 10.01 da página da spec no Figma é dela e não é implementado aqui.
  - **SPEC-011 (mapa-G1, T4 e C2):** as operações de bloqueio desta spec, inclusive o uso de `countStructureUserLinks`, continuam a devolver 403 `FORBIDDEN` quando quem chama tem `users.links.read` só com escopo (D14). Só a SPEC-011 converte esse 403 em número ausente, e só nos campos agregados dela. O campo de propriedades distintas por cargo entra em `countStructureUserLinks` como opcional, pela SPEC-011, depois do merge desta (T1).
  - **SPEC-012 (mapa-G1, C5 e T9; DEC-122 q1):** a SPEC-012 recebe merge antes desta. Os itens de histórico dos efeitos automáticos desta spec (retirada dos cargos do setor inativado, religação dos cargos de baixo) passam a ser gravados aqui, com o `history` da SPEC-012, na transação única e antes do `before_commit` (D1 e D31). Vieram da SPEC-012 a T028 e a parte do FR-013 e do cenário 1.9 sobre esses efeitos. Fora isso, esta spec não grava histórico funcional (D13).
  - **Os mesmos arquivos de contrato** são alterados por várias specs abertas. O segundo PR a receber merge resolve o conflito de texto.
- **Regras em revisão:** `RN-ORG-16`, `RN-ORG-58`, `RN-ORG-62` a `RN-ORG-64`, `RN-ORG-100` e `RN-ORG-101` ainda tratam convites e responsabilidades como impedimento. A conciliação é da TASK-DOC-052. Esta spec segue a TASK-DOC-066 e o contrato.

## Decisões aceitas de antemão (revisão de 2026-12-10)

Decisões de mão dupla tomadas no modo direto. O detalhe está na [pesquisa](research.md).

- **D19 — Quantidade cancelada na resposta de sucesso.** Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10): as respostas 200 de `inactivateProperty`, `inactivateSector`, `inactivateJobTitle`, `replacePropertyTypeSectors` e `replaceSectorJobTitles` ganham `effects.cancelledInvitationsCount`, ao lado de `data`, em envelopes próprios dessas operações; o servidor sempre o envia, com zero quando nada foi cancelado; o aplicativo trata a ausência como zero. Motivo: a DEC-061 q2 pede a quantidade de fato cancelada na conclusão, e só a resposta da operação a conhece; `data` continua a mesma entidade de `getProperty`, `getSector`, `getJobTitle` e das listas, que as SPEC-005 a SPEC-008 já leem; o nome espelha `details.effects` do 409. Como desfazer: o campo é opcional e ainda não está nas lojas; basta tirá-lo do contrato e do `org-api` e voltar os `$ref` aos envelopes antigos, e o aviso de sucesso volta ao texto das specs das telas.
- **D20 — Bloqueios, 503 e conclusão no aplicativo pelos frames 10.x.** Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10): esta spec confere com os frames PROP, SET, CARG e VINC 10.x as telas de bloqueio, de 503 e de conclusão que as SPEC-005 a SPEC-008 entregarem, e ajusta o que divergir (título, "O que impede" separado do que seria cancelado, contagens zero, só **Entendi** em Vínculos, **Tentar novamente** e **Fechar** no 503, quantidade cancelada no aviso de sucesso), sobre a versão delas na `dev` (D17). As telas continuam das specs donas. Motivo: a página da spec no Figma substitui os PROP, SET e CARG 03.x e os VINC 12.1 e 14, e os FR-018 a FR-020 e os cenários 4.2 a 4.4 e 4.7 e 4.8 estão nesta spec. Como desfazer: tirar as tarefas de ajuste do `tasks.md` e devolver a conferência às specs das telas.

Decisões da revisão de 2026-12-14, todas de mão dupla e detalhadas na [pesquisa](research.md):

- **D21 — Quando o cancelamento é chamado.** Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-14): as três inativações e as retiradas sempre chamam `cancelPendingInvitations` antes de confirmar, mesmo com a contagem em zero; a substituição que só acrescenta e a retirada de setor de um tipo sem propriedade não chamam, e um alvo de `replacePropertyTypeSectors` nunca vai sem `propertyIds`. Motivo: a contagem pode mudar até a confirmação, e um alvo só com `sectorId` cancelaria os convites do setor em todas as propriedades. Como desfazer: trocar a condição no caso de uso.
- **D22 — Resultado desconhecido e recusa do cancelamento.** Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-14): sem resposta conclusiva depois da repetição, o `org-api` desfaz a transação, responde 503 e registra `InvitationCancellationWithoutStructureChange` com `cancellationOutcome: "unknown"`; uma resposta 4xx não é repetida, vira 503 e gera log de erro, sem esse evento. Motivo: os convites podem ter sido cancelados sem a estrutura mudar, e a spec pede o registro para correção manual; o 4xx é defeito de integração, e repetir não resolve. Como desfazer: retirar o registro do caminho sem resposta.
- **D23 — Envios incompletos.** Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-14): o cancelamento em lote apaga os envios incompletos do convite (`invitation_sends` sem `completed_at`), como o cancelamento individual. Motivo: a chave de um envio aberto, retomada depois, devolveria a senha já revogada. Como desfazer: retirar a exclusão do passo 3 do lote.
- **D24 — Mais de 100 itens retirados.** Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-14): as contagens e o cancelamento vão em blocos de 100; a partir do segundo bloco de cancelamento, a chave é `<operationKey>:<n>`. Motivo: `sectorIds` e `jobTitleIds` não têm limite no contrato, e as operações internas aceitam até 100. Como desfazer: retirar a divisão, com um limite no contrato.
- **D25 — `effects` nos serviços do aplicativo.** Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-14): `apiRequest` ganha a opção `withEffects`, no padrão de `withWarnings`; `inactivateProperty`, `inactivateSector` e as duas substituições devolvem `effects` ao lado dos campos atuais, e `inactivateJobTitle`, que devolve o próprio cargo, ganha o campo `effects` nele. Motivo: hoje o cliente HTTP descarta o que está fora de `data`, e as telas atuais continuam funcionando sem mudança. Como desfazer: retirar a opção e o campo.
- **D26 — Precisões da implementação.** Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-14): treze escolhas pequenas feitas no código, cada uma com motivo e como desfazer no [research.md](research.md#d26-precisões-da-implementação).

Decisões tomadas pelo Tech Lead em 2026-12-14, depois da implementação do backend:

- **D27 — Conflito da `operationKey`.** Decisão (Tech Lead, 2026-12-14): em `cancelPendingInvitations`, a mesma chave conflita só com outro motivo ou outra origem; "outros alvos" sai do 409 `IDEMPOTENCY_KEY_CONFLICT` no contrato de Usuários, e o código já se comporta assim. Motivo: a `user033a` não guarda os alvos, e o `org-api` gera uma chave por requisição e nunca a reusa com outros alvos. Como desfazer: devolver o texto ao contrato e gravar um resumo dos alvos numa sexta coluna, com revisão do ADR-026.
- **D28 — Textos do ADR-052.** Decisão (Tech Lead, 2026-12-14): o item 4 passa a citar `removedJobTitlesCount`, e a primeira e a quarta consequências, as operações e as consultas prévias que já estão nos contratos. Motivo: os três trechos descreviam o estado anterior a esta spec; a decisão do ADR não muda. Como desfazer: reverter os três trechos.
- **D29 — Segredo obrigatório no `org-api`.** Decisão (Tech Lead, 2026-12-14): fora de `local` e `test`, o `org-api` não sobe sem `SERVICE_CLIENT_SECRET`, como o `users-api`, o `chat-api` e o `tasks-api`; no Compose, ele passa a rodar com `SURA_ENV=local`, como os outros serviços. Motivo: sem o segredo, o Serviço de Usuários recusaria as contagens e o cancelamento, e a falha só apareceria no uso. Como desfazer: retirar a conferência de `settings.py` e voltar o `SURA_ENV` do Compose.
- **D30 — Parâmetro desconhecido nas consultas prévias de inativação.** Decisão (Tech Lead, 2026-12-14): as consultas de propriedade, setor e cargo respondem 400 `VALIDATION_ERROR` a qualquer parâmetro de consulta, como as duas de retirada. Motivo: é a regra do ADR-011, e as cinco consultas ficam iguais. Como desfazer: retirar a validação das três rotas e o 400 do contrato.

## Decisão de 2026-12-15

- **D31 — Última da estrutura a receber merge.** Decisão (Tech Lead, [DEC-122](https://suricatotask.lovable.app/decisoes) q1, 2026-12-15): esta spec recebe merge depois das SPEC-006, 007, 008 e 012. Ela passa a gravar no histórico da SPEC-012 os itens dos próprios efeitos (T080 e T081, que eram a T028 da SPEC-012) e assume as verificações no modo API que as outras deixavam para depois dela: a T037 da SPEC-006, a T045 da SPEC-007 e a T068 da SPEC-008 (T082 a T084). As telas (T057 a T064 e T067 a T074) continuam esperando só as SPEC-006, 007 e 008 na `dev`; o conflito de texto com a SPEC-012 nas telas de setor e de cargo é resolvido aqui. Motivo: as dependências entre as cinco specs formavam um ciclo, e nenhuma conseguia fechar as tarefas para o merge; o código depende num sentido só, porque as telas desta spec e da SPEC-012 ficam por cima das telas das SPEC-006 a 008, e a spec que entra por último é a que consegue gravar e verificar o que depende das anteriores. Como desfazer: devolver T080 e T081 à SPEC-012 como T028 e as verificações às specs de origem, com esta spec recebendo merge antes da SPEC-012.

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/010-bloqueios-de-inativacao/
├── spec.md
├── plan.md                      # Este arquivo
├── research.md                  # Fase 0: decisões técnicas D1 a D25
├── data-model.md                # Fase 1: dados novos e gravações
├── quickstart.md                # Fase 1: guia de validação
├── contracts/
│   └── casos-de-teste.md        # Fase 1: casos por cenário e camada
├── checklists/
│   └── requirements.md
└── tasks.md                     # Fase 2 (/speckit-tasks)
```

### Código-fonte (raiz do repositório)

```text
services/users-api/
├── alembic/versions/20261208_user033a_invitation_cancellation_origin.py   # D12
├── src/users_api/
│   ├── domain/invitation_target.py              # novo: alvo de contagem e de cancelamento (D3, D4)
│   ├── domain/invitation.py                     # motivo e origem do cancelamento
│   ├── domain/audit.py                          # metadata do cancelamento em lote
│   ├── application/invitation_batch_cancellation.py   # novo: cancelamento em lote (D2, D5)
│   ├── application/user_link_queries.py         # pendingInvitationsCount e countStructureUserLinks
│   ├── infrastructure/postgres_invitation_repository.py   # registros pendentes por chave e confirmação
│   ├── infrastructure/postgres_user_link_repository.py    # contagens pelo alvo
│   ├── infrastructure/database/models.py        # colunas novas e índices
│   ├── infrastructure/clients/auth_api_temporary_password_revoker.py   # token de serviço (D11)
│   ├── infrastructure/clients/auth_api_temporary_password_issuer.py    # token de serviço (D11)
│   ├── api/internal_auth.py                     # consumidores das rotas novas
│   └── api/routes.py e schemas.py               # rotas novas
└── tests/unit, tests/contract e tests/integration

services/org-api/
├── src/org_api/
│   ├── domain/operation_impact.py               # novo: avaliação (D6)
│   ├── application/property_service.py          # inativação e consulta prévia
│   ├── application/sector_service.py            # inativação, retirada dos cargos e consulta prévia
│   ├── application/job_title_service.py         # inativação, exclusão, herança e consulta prévia
│   ├── application/property_type_sector_service.py   # retirada com cancelamento e consulta prévia
│   ├── application/sector_job_title_service.py  # RN-ORG-203, cancelamento e consulta prévia
│   ├── application/ports/                       # contagens reais e cancelamento; saem os zeros fixos
│   ├── infrastructure/clients/service_token.py  # novo: emissão do token de serviço (D11)
│   ├── infrastructure/clients/users_api_*       # token de serviço, countStructureUserLinks e cancelPendingInvitations
│   ├── infrastructure/repositories/postgres_*   # transação única com before_commit (D1)
│   ├── api/routes/*.py                          # cinco consultas prévias e `effects` na resposta 200 (D19)
│   ├── api/errors.py                            # effects, sem JOB_TITLE_HAS_ACTIVE_SUBORDINATES
│   └── settings.py                              # segredo do serviço e timeout do cancelamento
└── tests/unit, tests/contract e tests/integration

apps/mobile/src/
├── services/http/client.js                                          # opção `withEffects` (D25)
├── services/properties/, sectors/, job-titles/                      # consulta prévia na API e no mock; as duas listas de Vínculos ficam em sectors/
├── features/properties/, sectors/, job-titles/, links/              # confirmações, bloqueios, 503 e aviso de sucesso com as quantidades (D19 e D20)
└── app/properties/[id]/, sectors/[id]/, job-titles/[id]/, links/    # consulta prévia antes da confirmação
```

**Decisão de estrutura**: a regra de impedimento e efeito fica numa avaliação por operação no `org-api`, usada pela ação e pela consulta prévia. O alvo do convite fica no domínio do `users-api`, usado pela contagem e pelo cancelamento. As transações únicas ficam nos repositórios que já gravam cada operação.

## Ordem de entrega

Tudo na branch `feat/SPEC-010-bloqueios-de-inativacao`, no PR #189, conforme o item 3 do ADR-039:

1. **Feito em 2026-12-08:** plano, pesquisa, modelo de dados, casos de teste, guia de validação, os dois contratos, a revisão do ADR-026 e o ajuste da spec (D10).
   **Revisão de 2026-12-10:** conferência com a passada da PO no `spec.md` (frames 10.x, DEC-060, DEC-061 q2 e DEC-033 q5), com o ADR-052 e com o mapa-G1 (T4); `effects.cancelledInvitationsCount` no contrato (D19) e conferência dos frames (D20).
   **Revisão de 2026-12-14:** conferência com o código da `dev` depois da SPEC-005 e da SPEC-013, respostas da DEC-083 e D21 a D25.
   **Revisão de 2026-12-15:** ordem de merge da DEC-122 q1 (D31).
2. **`/speckit-tasks` e `/speckit-analyze`:** o Tech Lead conclui o planejamento e leva as brechas a este plano.
3. **Implementação, nesta ordem:**
   1. **`users-api`:**
      - token de serviço nos clientes da Auth API;
      - migração e alvo;
      - contagens;
      - cancelamento em lote.
   2. **`org-api`:**
      - token de serviço;
      - avaliação e consultas prévias;
      - transação única e cancelamento nas cinco operações;
      - herança;
      - retirada dos cargos;
      - histórico dos efeitos (T080 e T081), depois do merge da SPEC-012 na `dev` (D31).
   3. **Aplicativo:** confirmações, aviso de sucesso e conferência dos bloqueios e do 503 com os frames 10.x. Os serviços do aplicativo (T066 e T079) não esperam; as telas (T057 a T064 e T067 a T074) esperam as SPEC-006, 007 e 008 na `dev` (D17).
   4. **Fim:**
      - `x-sura-status` atualizado nos dois contratos;
      - pendências do `README.md` do `org-api` ("Limites desta versão", convites pendentes, e "Uso do cargo") retiradas;
      - verificações no modo API vindas das SPEC-006, 007 e 008 (T082 a T084, D31).
4. **Implantação:** o `users-api` antes do `org-api`, porque o `org-api` passa a chamar as operações novas. O segredo do `org-api` entra no gerenciador de segredos antes da implantação fora de `local`.

## Pendências que não bloqueiam o plano

- **`spec.md` (DEC-122 q1):** o cenário 3.5, com a parte do cenário 1.9 e do FR-013 da SPEC-012 sobre os efeitos desta spec, ainda precisa entrar no `spec.md`, pela PO, e sair do `spec.md` da SPEC-012. T080 já o cita pelo número proposto.
- **Fora de `local` e `test`:** os demais clientes do `users-api` no `org-api` (vínculo oficial, candidatos a responsável e consulta de usuários) continuam sem token de serviço, com a TASK-USER-034. Esta spec não os altera (D11).
- **DOC-066 b8 e DEC-033 q5:** a b8 diz que todo bloqueio por usuários vinculados tem **Ver colaboradores**, e a DEC-033 q5 deixa as retiradas em Vínculos só com **Entendi**. A spec pede o ajuste da b8 a Eduardo Kipper. Este plano segue a DEC-033 q5, mais recente e da UX/UI.
- **DEC-075 q6:** no bloqueio da propriedade, **Ver colaboradores** passa a abrir a transferência em lote da SPEC-018, quando ela estiver na `dev`. Setor e cargo continuam com a busca filtrada.
- **Fora do escopo, com impacto:**
  - Convite criado ou aceito durante a operação pode escapar do cancelamento (D15). Recomendação: conferir a estrutura no primeiro acesso do convidado, numa spec própria.
  - A SPEC-040 precisa incluir o aviso do convite cancelado (DEC-060).

## Análise de 2026-12-10 (`/speckit-analyze`)

Brechas resolvidas neste plano e no `tasks.md`:
- Tarefas marcadas `[P]` que escreviam no mesmo arquivo de teste (T009 e T010; T019 a T021, T025 e T026; T034 a T040; T057 a T063) passaram a arquivos próprios.
- T076 deixou de citar linhas do `README.md` do `org-api` e passou a citar as pendências pelo texto.
- FR-021, FR-022 e SC-005 são entregas da UX/UI: o `tasks.md` registra a dependência e as conferências (T064 e T074), sem tarefa de código.
- As quatro tarefas de tela que dependiam da PO ou da UX/UI (T070 a T073) foram respondidas depois, na DEC-083.

Os ajustes do `spec.md` levados à PO em 2026-12-10 já estão na spec.

## Análise de 2026-12-14 (`/speckit-analyze`)

Conferência de spec, plano e tarefas com o código da `dev`. Brechas resolvidas aqui e no `tasks.md`:
- A DEC-083 foi respondida: T070 a T073 deixam de ter `[NEEDS CLARIFICATION]` e seguem as respostas q1 a q4. O cenário 4.9 fica coberto por T070.
- O `org-api` confere tokens de serviço, mas não os emite: T001 e T015 criam a configuração e o emissor.
- Os zeros fixos não estão nas portas, e sim nos inspetores de `infrastructure/repositories/`: T016 aponta os arquivos certos.
- `SectorLinkCount.blocks_removal` ainda bloqueia por convites, e o inspetor da retirada só devolve os setores bloqueados, sem o total: T031.
- O lote não tratava os envios incompletos, o resultado desconhecido, o 4xx nem mais de 100 itens (D21 a D24).
- A consulta prévia das retiradas usa `sectorId` e `jobTitleId` em `details.field`, e os erros atuais usam `sectorIds` e `jobTitleIds`: T065.
- O cliente HTTP do aplicativo descarta `effects`, as listas de Vínculos ficam em `services/sectors/`, e não em `property-sectors/`, e os mocks de cargo, de setor e da lista de cargos ainda bloqueiam por regras antigas: T066 (D25), com os testes em T079, nova.
- T057 a T064 e T067 a T074 ficam abertas até as SPEC-006, 007 e 008 estarem na `dev`.

## Acompanhamento de complexidade

Sem violações a justificar.
