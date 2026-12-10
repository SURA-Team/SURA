# Plano de implementação: Bloqueios de inativação e cancelamento de convites

**Branch da spec**: `feat/SPEC-010-bloqueios-de-inativacao` | **Data**: 2026-12-08, revisto em 2026-12-10 | **Spec**: [spec.md](spec.md)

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
| I. Spec primeiro | Passa, com pendências da PO e da UX/UI | `spec.md` revisado (comentário no #189), esclarecido em 2026-12-07, 2026-12-08 e 2026-12-09 (DEC-060, DEC-061 q2 e DEC-033 q5) e com os frames da página da spec no Figma. Os dois frames sem requisito e os dois pontos de UX/UI de "Telas e estados" ficam marcados como `[NEEDS CLARIFICATION]` só nas tarefas de tela que dependem deles (Pendências); o backend não depende deles. Spec, plano, contratos e ADR estão na branch da spec, antes do código |
| II. Contrato primeiro e compatível | Passa | Os dois contratos são alterados neste PR (abaixo). Há só acréscimos: operações novas, `details.effects.removedJobTitlesCount`, `effects.cancelledInvitationsCount` opcional nas respostas 200 das cinco operações (D19) e a declaração do token de serviço que o `users-api` já exige. Sai `JOB_TITLE_HAS_ACTIVE_SUBORDINATES`, que o contrato já não previa desde a TASK-DOC-066. `camelCase`, `/api/v1`, validação e respostas de autorização seguem o ADR-010, o ADR-011, o ADR-012 e o ADR-019 |
| III. Serviços donos dos próprios dados | Passa | O convite continua só no `users-api`, e o `org-api` o cancela por API (D3). Nada é replicado. O `sura-common` só fornece o provedor de token que já existe |
| IV. Segurança, autorização e LGPD | Passa | As decisões de mão única estão no ADR-052 (bloqueios) e no ADR-026 revisto neste PR (D12 e D14). As rotas internas exigem o token de serviço fora de `local` e `test` (D11). A consulta prévia usa a permissão e o escopo da ação. O cancelamento revoga a credencial (D2) |
| V. Auditoria e observabilidade | Passa | Auditoria por convite no `users-api` e por operação no `org-api`, com a `operationKey` ligando as duas. A exceção da spec gera um evento com `success=false` e um log de erro. A correlação é propagada nas chamadas (D13) |
| VI. Testes em camadas | Passa | Cada cenário de aceite tem caso na [tabela de casos de teste](contracts/casos-de-teste.md) e tarefa no `tasks.md`. Os cenários 4.1 a 4.4, 4.6 a 4.8 têm teste Jest; o 4.5, revisão de textos, tem verificação manual, com o resultado na descrição do PR |
| VII. Telas e estados | Passa, com pendências da UX/UI | Estados e frames 10.x estão na spec. O estado da confirmação quando a consulta prévia falha (FR-018) não tem frame, e o título do CARG 10.05 diverge do PROP 10.05 e do SET 10.05: os dois são da UX/UI e travam só as tarefas de tela que dependem deles (Pendências) |
| VIII. Clientes sem regra de negócio | Passa | O aplicativo só mostra o que a consulta prévia e a resposta da operação devolvem. A contagem e o bloqueio são do servidor (D16 e D19) |
| IX. Simplicidade | Passa | Sem serviço, fila, tabela ou dependência nova. A transação única vale só para as cinco operações, sem unit of work genérico (D1). Uma contagem nova cobre setor, cargo e par setor e cargo (D4) |

**Depois do desenho da Fase 1**: a verificação continua igual. O desenho acrescentou as cinco consultas prévias e as duas operações internas, já cobertas nos princípios II e IV.

**Revisão de 2026-12-10**: continua igual. O campo `effects` (D19) é acréscimo opcional, e a conferência dos frames 10.x (D20) não acrescenta serviço nem dependência.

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
  - **Seguido:** [ADR-052 — Bloqueios de inativação e de retirada de vínculo](../../docs/02-arquitetura/adrs/ADR-052-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md), da DOC-066: o que bloqueia, o que não bloqueia, o cancelamento dos convites, o 409 único com `details.effects`, o 503 e a consulta prévia. Divergência conhecida: o item 3 e a segunda consequência do ADR-052 ainda dizem que quem enviou o convite é avisado por notificação no aplicativo, e a DEC-060 levou esse aviso à SPEC-040. Este plano segue a DEC-060; a revisão do texto do ADR-052 fica fora desta spec (Pendências).
  - **Revisto neste PR:** [ADR-026 — Convite e credencial temporária](../../docs/02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md), com a seção "Cancelamento pela Estrutura Organizacional" (D2, D12 e D14). O texto dessa seção ainda cita a SPEC-028 como destino do aviso; vale a DEC-060.
  - **Seguidos:** ADR-001, ADR-007, ADR-008, ADR-010, ADR-011, ADR-012, ADR-017, ADR-019, ADR-021, ADR-025, ADR-029, ADR-030 e ADR-031.
- **Conflitos com PRs abertos** (AGENTS.md, "Como agir", item 5):
  - **#144 (SPEC-005), #142 (SPEC-006), #141 (SPEC-007) e #143 (SPEC-008):** os mocks e as telas delas seguem o contrato atual, que este PR só amplia. A ordem e a divisão das telas estão em D17. As decisões 4 da SPEC-005, 3 da SPEC-006, 5 da SPEC-007 e 3 da SPEC-008, que deixavam pontos para este plano, ficam atendidas assim:
    - o aplicativo das retiradas é da SPEC-008;
    - a quantidade de convites nas confirmações é desta spec;
    - o 503 da tela de cargo segue a SPEC-007, até a conferência com o CARG 10.05 (D20).
  - **SPEC-005 e SPEC-006 (DEC-061 q1):** o PROP 05.24 e o SET 06.48 ficam sem o número de convites cancelados até o contrato trazê-lo. O contrato passa a trazê-lo neste PR (`effects.cancelledInvitationsCount`, D19). As duas specs não precisam mudar: o campo é opcional, e os mocks e as telas delas continuam válidos. A troca do aviso de sucesso pelo PROP 10.04 e pelo SET 10.04 é desta spec, sobre a versão delas (D17 e D20).
  - **SPEC-040 — Notificações do SURA (DEC-060):** o aviso a quem enviou o convite cancelado é dela, e não mais da SPEC-028 (#165). O motivo, a origem e a `operationKey` gravados aqui são a base desse aviso. O NOTIF 10.01 da página da spec no Figma é dela e não é implementado aqui.
  - **SPEC-011 (mapa-G1, T4 e C2):** as operações de bloqueio desta spec, inclusive o uso de `countStructureUserLinks`, continuam a devolver 403 `FORBIDDEN` quando quem chama tem `users.links.read` só com escopo (D14). Só a SPEC-011 converte esse 403 em número ausente, e só nos campos agregados dela. O campo de propriedades distintas por cargo entra em `countStructureUserLinks` como opcional, pela SPEC-011, depois do merge desta (T1).
  - **SPEC-012 (mapa-G1, C5 e T9):** os efeitos automáticos desta spec (retirada dos cargos do setor inativado, religação dos cargos de baixo) geram item de histórico pela SPEC-012, no mesmo `before_commit` (D1). Esta spec não grava histórico funcional (D13).
  - **Os mesmos arquivos de contrato** são alterados por várias specs abertas. O segundo PR a receber merge resolve o conflito de texto.
- **Regras em revisão:** `RN-ORG-16`, `RN-ORG-58`, `RN-ORG-62` a `RN-ORG-64`, `RN-ORG-100` e `RN-ORG-101` ainda tratam convites e responsabilidades como impedimento. A conciliação é da TASK-DOC-052. Esta spec segue a TASK-DOC-066 e o contrato.

## Decisões aceitas de antemão (revisão de 2026-12-10)

Decisões de mão dupla tomadas no modo direto. O detalhe está na [pesquisa](research.md).

- **D19 — Quantidade cancelada na resposta de sucesso.** Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10): as respostas 200 de `inactivateProperty`, `inactivateSector`, `inactivateJobTitle`, `replacePropertyTypeSectors` e `replaceSectorJobTitles` ganham `effects.cancelledInvitationsCount`, ao lado de `data`, em envelopes próprios dessas operações; o servidor sempre o envia, com zero quando nada foi cancelado; o aplicativo trata a ausência como zero. Motivo: a DEC-061 q2 pede a quantidade de fato cancelada na conclusão, e só a resposta da operação a conhece; `data` continua a mesma entidade de `getProperty`, `getSector`, `getJobTitle` e das listas, que as SPEC-005 a SPEC-008 já leem; o nome espelha `details.effects` do 409. Como desfazer: o campo é opcional e ainda não está nas lojas; basta tirá-lo do contrato e do `org-api` e voltar os `$ref` aos envelopes antigos, e o aviso de sucesso volta ao texto das specs das telas.
- **D20 — Bloqueios, 503 e conclusão no aplicativo pelos frames 10.x.** Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10): esta spec confere com os frames PROP, SET, CARG e VINC 10.x as telas de bloqueio, de 503 e de conclusão que as SPEC-005 a SPEC-008 entregarem, e ajusta o que divergir (título, "O que impede" separado do que seria cancelado, contagens zero, só **Entendi** em Vínculos, **Tentar novamente** e **Fechar** no 503, quantidade cancelada no aviso de sucesso), sobre a versão delas na `dev` (D17). As telas continuam das specs donas. Motivo: a página da spec no Figma substitui os PROP, SET e CARG 03.x e os VINC 12.1 e 14, e os FR-018 a FR-020 e os cenários 4.2 a 4.4 e 4.7 e 4.8 estão nesta spec. Como desfazer: tirar as tarefas de ajuste do `tasks.md` e devolver a conferência às specs das telas.

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/010-bloqueios-de-inativacao/
├── spec.md
├── plan.md                      # Este arquivo
├── research.md                  # Fase 0: decisões técnicas D1 a D20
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
│   ├── infrastructure/clients/users_api_*       # token de serviço, countStructureUserLinks e cancelPendingInvitations
│   ├── infrastructure/repositories/postgres_*   # transação única com before_commit (D1)
│   ├── api/routes/*.py                          # cinco consultas prévias e `effects` na resposta 200 (D19)
│   ├── api/errors.py                            # effects, sem JOB_TITLE_HAS_ACTIVE_SUBORDINATES
│   └── settings.py                              # segredo do serviço e timeout do cancelamento
└── tests/unit, tests/contract e tests/integration

apps/mobile/src/
├── services/properties/, sectors/, job-titles/, property-sectors/   # consulta prévia na API e no mock
├── features/properties/, sectors/, job-titles/, links/              # confirmações, bloqueios, 503 e aviso de sucesso com as quantidades (D19 e D20)
└── app/properties/[id]/, sectors/[id]/, job-titles/[id]/, links/    # consulta prévia antes da confirmação
```

**Decisão de estrutura**: a regra de impedimento e efeito fica numa avaliação por operação no `org-api`, usada pela ação e pela consulta prévia. O alvo do convite fica no domínio do `users-api`, usado pela contagem e pelo cancelamento. As transações únicas ficam nos repositórios que já gravam cada operação.

## Ordem de entrega

Tudo na branch `feat/SPEC-010-bloqueios-de-inativacao`, no PR #189, conforme o item 3 do ADR-039:

1. **Feito em 2026-12-08:** plano, pesquisa, modelo de dados, casos de teste, guia de validação, os dois contratos, a revisão do ADR-026 e o ajuste da spec (D10).
   **Revisão de 2026-12-10:** conferência com a passada da PO no `spec.md` (frames 10.x, DEC-060, DEC-061 q2 e DEC-033 q5), com o ADR-052 e com o mapa-G1 (T4); `effects.cancelledInvitationsCount` no contrato (D19) e conferência dos frames (D20).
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
      - retirada dos cargos.
   3. **Aplicativo:** confirmações, aviso de sucesso e conferência dos bloqueios e do 503 com os frames 10.x; as tarefas que dependem dos pontos da PO e da UX/UI (Pendências) esperam a resposta.
   4. **Fim:**
      - `x-sura-status` atualizado nos dois contratos;
      - pendências do `README.md` do `org-api` (linhas 320 e 332) retiradas.
4. **Implantação:** o `users-api` antes do `org-api`, porque o `org-api` passa a chamar as operações novas. O segredo do `org-api` entra no gerenciador de segredos antes da implantação fora de `local`.

## Pendências que não bloqueiam o plano

- **DEC-083** ([aba Decisões do Suricato](https://suricatotask.lovable.app/decisoes), criada em 2026-12-10, pendente): q1 e q2 de UX/UI, q3 e q4 da PO, com as recomendações abaixo.
- **PO** (frames sem requisito, "Telas e estados" do `spec.md`). Cada um trava só a tarefa de tela correspondente, marcada `[NEEDS CLARIFICATION]` no `tasks.md`:
  - quantos cargos logo abaixo passam ao cargo superior, no CARG 10.01 e no CARG 10.02 (recomendação da PO: entra no FR-024; a consulta prévia já devolve `effects.subordinatesCount`);
  - a ação **Abrir Vínculos → Propriedades** no SET 10.03 (recomendação da PO: entra no FR-019).
- **UX/UI** (FR-018 a FR-022). Travam só as tarefas de tela correspondentes:
  - o estado da confirmação quando a consulta prévia falha, sem frame;
  - o título do CARG 10.05 ("Não foi possível salvar"), diferente do PROP 10.05 e do SET 10.05 ("Não foi possível inativar agora");
  - a validação dos textos de 2026-11-07 e a linha da Especificação de UX/UI — Vínculos que ainda promete o aviso.
  Resolvidos pelos frames 10.x: a confirmação da retirada de cargo da lista do setor (VINC 10.04 e VINC 10.05) e o bloqueio dela (VINC 10.06, no lugar do VINC 12.2).
- **Decisões de outros:** a DOC-066 b8 diz que todo bloqueio por usuários vinculados tem **Ver colaboradores**, e a DEC-033 q5 deixa as retiradas em Vínculos só com **Entendi**; a spec pede o ajuste da b8 a Eduardo Kipper. Este plano segue a DEC-033 q5, mais recente e da UX/UI.
- **Destino do aviso alinhado à DEC-060 neste PR (2026-12-10):** o item 3 e a segunda consequência do ADR-052, a seção "Cancelamento pela Estrutura Organizacional" do ADR-026 e a descrição de `cancelPendingInvitations` no contrato de Usuários passam a apontar a SPEC-040 — Notificações do SURA, e não mais a SPEC-028 ou a notificação no aplicativo. Falta só o esclarecimento de 2026-12-07 do `spec.md` (a Bianca).
- **Fora do escopo, com impacto:**
  - Convite criado ou aceito durante a operação pode escapar do cancelamento (D15). Recomendação: conferir a estrutura no primeiro acesso do convidado, numa spec própria.
  - A SPEC-040 precisa incluir o aviso do convite cancelado (DEC-060).

## Análise de 2026-12-10 (`/speckit-analyze`)

Brechas resolvidas neste plano e no `tasks.md`:
- Tarefas marcadas `[P]` que escreviam no mesmo arquivo de teste (T009 e T010; T019 a T021, T025 e T026; T034 a T040; T057 a T063) passaram a arquivos próprios.
- T076 deixou de citar linhas do `README.md` do `org-api` e passou a citar as pendências pelo texto.
- FR-021, FR-022 e SC-005 são entregas da UX/UI: o `tasks.md` registra a dependência e as conferências (T064 e T074), sem tarefa de código.
- As quatro tarefas `[NEEDS CLARIFICATION]` (T070 a T073) são de tela e dependem da PO ou da UX/UI. Nenhuma decisão técnica deste plano está em aberto: o backend e as demais tarefas de tela seguem.

Ajustes do `spec.md` levados à PO (a spec é dela; não foram feitos aqui):
- citar o ADR-052 nas referências, como fonte dos bloqueios;
- na última frase do FR-024, apontar para `effects.cancelledInvitationsCount` (D19), já no contrato;
- nas premissas, registrar que esta spec confere e ajusta os bloqueios, o 503 e os avisos de sucesso das SPEC-005 a SPEC-008 aos frames 10.x (D20);
- na entidade "Efeito", acrescentar que a quantidade cancelada volta na resposta da operação concluída;
- opcional: o SC-003 pode passar a citar os cenários 4.1 a 4.4 e 4.6 a 4.8, que o `tasks.md` já automatiza;
- responder os dois frames sem requisito (CARG 10.01 e 10.02; SET 10.03).

## Acompanhamento de complexidade

Sem violações a justificar.
