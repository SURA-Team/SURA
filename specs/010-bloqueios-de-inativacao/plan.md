# Plano de implementação: Bloqueios de inativação e cancelamento de convites

**Branch da spec**: `feat/SPEC-010-bloqueios-de-inativacao` | **Data**: 2026-12-08 | **Spec**: [spec.md](spec.md)

**Entrada**: especificação da funcionalidade em `specs/010-bloqueios-de-inativacao/spec.md`

**Observação**: este arquivo é do Tech Lead (ADR-039, item 4): as decisões técnicas da funcionalidade ficam aqui. Uma dúvida do dev durante a implementação indica que o plano precisa de ajuste.

## Resumo

A Estrutura Organizacional passa a recusar a inativação e a retirada só pelos impedimentos decididos na TASK-DOC-066, com as contagens reais do Serviço de Usuários. Ao concluir, cancela os convites pendentes afetados, retira os cargos da lista do setor inativado e religa os cargos de baixo do cargo removido. O aplicativo mostra, antes de confirmar, quantos convites serão cancelados.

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
- **Aplicativo:** as cinco confirmações chamam a consulta prévia antes de abrir (D16).

A revisão do ADR-026 registra as decisões de mão única: o cancelamento pela Estrutura Organizacional, sem ser quem convidou; a ordem da revogação; e os dados novos (D12).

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
- ADR-026;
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
| I. Spec primeiro | Passa | `spec.md` revisado (comentário no #189) e esclarecido em 2026-12-07 e 2026-12-08, sem `[NEEDS CLARIFICATION]`. O ajuste de texto do planejamento, sobre a substituição que só acrescenta (D10), foi levado ao `spec.md`. Spec, plano, contratos e ADR estão na branch da spec, antes do código |
| II. Contrato primeiro e compatível | Passa | Os dois contratos são alterados neste PR (abaixo). Há só acréscimos: operações novas, `details.effects.removedJobTitlesCount` e a declaração do token de serviço que o `users-api` já exige. Sai `JOB_TITLE_HAS_ACTIVE_SUBORDINATES`, que o contrato já não previa desde a TASK-DOC-066. `camelCase`, `/api/v1`, validação e respostas de autorização seguem o ADR-010, o ADR-011, o ADR-012 e o ADR-019 |
| III. Serviços donos dos próprios dados | Passa | O convite continua só no `users-api`, e o `org-api` o cancela por API (D3). Nada é replicado. O `sura-common` só fornece o provedor de token que já existe |
| IV. Segurança, autorização e LGPD | Passa | As decisões de mão única estão no ADR-026 revisto neste PR (D12 e D14). As rotas internas exigem o token de serviço fora de `local` e `test` (D11). A consulta prévia usa a permissão e o escopo da ação. O cancelamento revoga a credencial (D2) |
| V. Auditoria e observabilidade | Passa | Auditoria por convite no `users-api` e por operação no `org-api`, com a `operationKey` ligando as duas. A exceção da spec gera um evento com `success=false` e um log de erro. A correlação é propagada nas chamadas (D13) |
| VI. Testes em camadas | Passa | Cada cenário de aceite tem caso na [tabela de casos de teste](contracts/casos-de-teste.md). Os cenários 4.2 a 4.5 são de textos e frames e têm verificação manual, com o resultado na descrição do PR |
| VII. Telas e estados | Passa, com pendências da UX/UI | Estados e frames estão na spec. O estado de falha da consulta prévia, o frame da confirmação de retirada de cargo e o link do VINC 12.2 são da UX/UI (FR-018 a FR-020) e travam só as tarefas de tela (Pendências) |
| VIII. Clientes sem regra de negócio | Passa | O aplicativo só mostra o que a consulta prévia devolve. A contagem e o bloqueio são do servidor (D16) |
| IX. Simplicidade | Passa | Sem serviço, fila, tabela ou dependência nova. A transação única vale só para as cinco operações, sem unit of work genérico (D1). Uma contagem nova cobre setor, cargo e par setor e cargo (D4) |

**Depois do desenho da Fase 1**: a verificação continua igual. O desenho acrescentou as cinco consultas prévias e as duas operações internas, já cobertas nos princípios II e IV.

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
      - o texto do aviso a quem convidou passa a apontar para a SPEC-028 (DEC-048 q1);
      - o 503 cita o Serviço de Usuários;
    - `inactivateSector` ganha `details.effects.removedJobTitlesCount` e perde a pendência da contagem dos cargos, decidida em 2026-12-07;
    - as seis operações continuam `AJUSTE_APROVADO` até a implementação.
  - A pasta `contracts/` desta spec só tem a [tabela de casos de teste](contracts/casos-de-teste.md), que não substitui os contratos oficiais.
- **ADRs**:
  - **Revisto neste PR:** [ADR-026 — Convite e credencial temporária](../../docs/02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md), com a seção "Cancelamento pela Estrutura Organizacional" (D2, D12 e D14).
  - **Seguidos:** ADR-001, ADR-007, ADR-008, ADR-010, ADR-011, ADR-012, ADR-017, ADR-019, ADR-021, ADR-025, ADR-029, ADR-030 e ADR-031.
- **Conflitos com PRs abertos** (AGENTS.md, "Como agir", item 5):
  - **#144 (SPEC-005), #142 (SPEC-006), #141 (SPEC-007) e #143 (SPEC-008):** os mocks e as telas delas seguem o contrato atual, que este PR só amplia. A ordem e a divisão das telas estão em D17. As decisões 4 da SPEC-005, 3 da SPEC-006, 5 da SPEC-007 e 3 da SPEC-008, que deixavam pontos para este plano, ficam atendidas assim:
    - o aplicativo das retiradas é da SPEC-008;
    - a quantidade de convites nas confirmações é desta spec;
    - o 503 da tela de cargo segue a SPEC-007.
  - **#165, SPEC-028 (Notificações):** o aviso a quem enviou o convite cancelado é dela (DEC-048 q1), e a spec dela ainda não o menciona. O motivo, a origem e a `operationKey` gravados aqui são a base desse aviso.
  - **Os mesmos arquivos de contrato** são alterados por várias specs abertas. O segundo PR a receber merge resolve o conflito de texto.
- **Regras em revisão:** `RN-ORG-16`, `RN-ORG-58`, `RN-ORG-62` a `RN-ORG-64`, `RN-ORG-100` e `RN-ORG-101` ainda tratam convites e responsabilidades como impedimento. A conciliação é da TASK-DOC-052. Esta spec segue a TASK-DOC-066 e o contrato.

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/010-bloqueios-de-inativacao/
├── spec.md
├── plan.md                      # Este arquivo
├── research.md                  # Fase 0: decisões técnicas D1 a D18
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
│   ├── api/routes/*.py                          # cinco consultas prévias
│   ├── api/errors.py                            # effects, sem JOB_TITLE_HAS_ACTIVE_SUBORDINATES
│   └── settings.py                              # segredo do serviço e timeout do cancelamento
└── tests/unit, tests/contract e tests/integration

apps/mobile/src/
├── services/properties/, sectors/, job-titles/, property-sectors/   # consulta prévia na API e no mock
├── features/properties/, sectors/, job-titles/, links/              # confirmações com as quantidades
└── app/properties/[id]/, sectors/[id]/, job-titles/[id]/, links/    # consulta prévia antes da confirmação
```

**Decisão de estrutura**: a regra de impedimento e efeito fica numa avaliação por operação no `org-api`, usada pela ação e pela consulta prévia. O alvo do convite fica no domínio do `users-api`, usado pela contagem e pelo cancelamento. As transações únicas ficam nos repositórios que já gravam cada operação.

## Ordem de entrega

Tudo na branch `feat/SPEC-010-bloqueios-de-inativacao`, no PR #189, conforme o item 3 do ADR-039:

1. **Neste commit:** plano, pesquisa, modelo de dados, casos de teste, guia de validação, os dois contratos, a revisão do ADR-026 e o ajuste da spec (D10).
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
   3. **Aplicativo:** depois das entregas da UX/UI (Pendências).
   4. **Fim:**
      - `x-sura-status` atualizado nos dois contratos;
      - pendências do `README.md` do `org-api` (linhas 320 e 332) retiradas.
4. **Implantação:** o `users-api` antes do `org-api`, porque o `org-api` passa a chamar as operações novas. O segredo do `org-api` entra no gerenciador de segredos antes da implantação fora de `local`.

## Pendências que não bloqueiam o plano

- **UX/UI** (FR-018 a FR-022, pedidas no comentário de revisão do #189). Travam só as tarefas de tela da história 4:
  - o estado da confirmação quando a consulta prévia falha;
  - o frame da confirmação de retirada de cargo da lista do setor;
  - o link do VINC 12.2;
  - a validação dos textos de 2026-11-07;
  - a linha da Especificação de UX/UI — Vínculos que ainda promete o aviso.
- **Fora do escopo, com impacto:**
  - Convite criado ou aceito durante a operação pode escapar do cancelamento (D15). Recomendação: conferir a estrutura no primeiro acesso do convidado, numa spec própria.
  - A SPEC-028 precisa incluir o aviso do convite cancelado (DEC-048 q1).

## Acompanhamento de complexidade

Sem violações a justificar.
