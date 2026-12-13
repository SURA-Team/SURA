# Plano de implementação: Transferência de colaboradores

**Branch da spec**: `feat/SPEC-018-transferencia-de-colaboradores` | **Data**: 2026-12-13 | **Spec**: [spec.md](spec.md)

**Entrada**: especificação da funcionalidade em `specs/018-transferencia-de-colaboradores/spec.md`

**Observação**: este arquivo é do Tech Lead (ADR-039, item 4): as decisões técnicas da funcionalidade ficam aqui. Uma dúvida do dev durante a implementação indica que o plano precisa de ajuste.

## Resumo

Da propriedade, quem tem a permissão seleciona vários colaboradores, escolhe uma propriedade de destino e transfere todos, vendo quem foi e quem não foi. Cada um mantém o setor e o cargo.

Quase tudo é aplicativo. O servidor já transfere uma pessoa com todas as regras; o lote repete essa operação. O `spec.md` ainda traz três `[NEEDS CLARIFICATION]`, já respondidas pela [DEC-075](https://suricatotask.lovable.app/decisoes), que este plano segue.

- **Lote:** N chamadas de `transferUser`, em sequência, no aplicativo. Uma recusa não para o lote; uma falha de rede ou de serviço para ([D1 e D7](research.md)).
- **`users-api`:** `transferUser` ganha o campo opcional `expectedLink` e o 409 `USER_LINK_CHANGED`, para não mover quem outra pessoa já moveu ([D2](research.md#d2-expectedlink-em-transferinput-e-409-user_link_changed)). A resposta passa a mascarar os dados pessoais (ADR-055; [D3](research.md#d3-dados-pessoais-na-resposta-de-transferuser-adr-055-item-1)).
- **`org-api`:** `listPropertyLinkedUsers` ganha a contagem opcional de convites pendentes ([D5](research.md#d5-convites-pendentes-só-a-contagem-t18-e-dec-075-q2)).
- **Aplicativo:** uma rota nova, com lista, destino, confirmação, andamento e resultado ([D9](research.md#d9-uma-rota-com-as-etapas-num-redutor)). "Ver colaboradores" do bloqueio da inativação passa a abri-la ([D10](research.md#d10-entrada-pelo-bloqueio-da-inativação-dec-075-q6)).

Não há serviço, tabela, migração nem dependência nova.

## Contexto técnico

**Linguagem e versão**: Python 3.12 (`users-api` e `org-api`); JavaScript no aplicativo React Native com Expo.

**Dependências principais**: FastAPI, Pydantic v2 e SQLAlchemy; Expo Router e React Native. Nenhuma nova.

**Armazenamento**: PostgreSQL de cada serviço (ADR-001), sem mudança de schema ([modelo de dados](data-model.md)).

**Testes**: pytest em `tests/unit` e `tests/contract`; Jest no aplicativo. Não há consulta nova ao banco; o histórico já tem teste de integração em `test_PostgresTransfer.py`.

**Plataforma alvo**: serviços em contêineres gerenciados (ADR-002); aplicativo Android e iOS.

**Partes afetadas**: `apps/mobile`, `services/users-api`, `services/org-api` e os contratos de Usuários e de Estrutura Organizacional.

**Metas de desempenho**: SC-001, 10 colaboradores em menos de 2 minutos. O envio das 10 transferências deve ficar abaixo de 60 s; acima disso, a operação em lote no servidor volta ao Tech Lead (D1). A lista ganha uma chamada interna, só na primeira página sem filtro.

**Restrições**: nenhuma transferência em condição que a individual recusaria (SC-003); dados pessoais mascarados pelo servidor (ADR-055); mensagens sem código técnico (FR-015).

**Escala e escopo**: 2 operações alteradas, 1 rota nova no aplicativo com 24 frames, e o lote limitado ao tamanho da propriedade.

## Verificação da constituição

*BLOQUEIO: precisa passar antes da pesquisa da Fase 0. Confira de novo depois do desenho da Fase 1.*

| Princípio | Situação | Como é atendido |
| --- | --- | --- |
| I. Spec primeiro | Passa, com ajustes pedidos | As três `[NEEDS CLARIFICATION]` do `spec.md` têm resposta na DEC-075. Os ajustes de texto estão em [Ajustes do `spec.md`](#ajustes-do-specmd) |
| II. Contrato primeiro e compatível | Passa | Contratos alterados nesta branch, antes do código. Só acréscimos opcionais, menos a saída do `email` completo para quem não tem a permissão, que é mão única e tem o ADR-055 |
| III. Serviços donos dos próprios dados | Passa | A contagem de convites vem do `users-api` por API, sem réplica. A transferência continua no `users-api` (ADR-016) |
| IV. Segurança, autorização e LGPD | Passa, com espera | Permissão, escopo e travas continuam por colaborador, no servidor. A máscara segue o ADR-055; o código dela espera o merge do PR #205 |
| V. Auditoria e observabilidade | Passa | Um evento `USER_TRANSFERRED` por colaborador, como hoje. Cada chamada tem a sua correlação |
| VI. Testes em camadas | Passa | Cada cenário de aceite tem teste automatizado no `tasks.md` |
| VII. Telas e estados | Passa, com pendências | Estados e frames na spec. O Figma não foi conferido neste planejamento, e os estados do destino da DEC-075 q5 ainda não têm frame ([Pendências](#pendências)) |
| VIII. Clientes sem regra de negócio | Passa | O aplicativo só organiza as chamadas e traduz as respostas. A conferência do vínculo fica no servidor (D2) |
| IX. Simplicidade | Passa | Sem operação em lote, sem estado global e sem rota por etapa |

**Depois do desenho da Fase 1**: a verificação continua igual. O desenho acrescentou `expectedLink` e `pendingInvitationsCount`, os dois opcionais e justificados na pesquisa.

## Contratos e decisões do acervo

- **Contratos** (alterados nesta branch, sem mexer no cabeçalho nem em `info.version`, C11):
  - [Contrato OpenAPI de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml), só `transferUser`, que volta a `AJUSTE_APROVADO`:
    - `TransferInput.expectedLink`, opcional, e o 409 `USER_LINK_CHANGED`;
    - `TransferEnvelope.data` em `User`, completo ou mascarado, e a regra na descrição.
  - [Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), só `listPropertyLinkedUsers`, que volta a `AJUSTE_APROVADO`: `pendingInvitationsCount`, opcional.
  - `listProperties`, `countPropertyUserLinks` e `inactivateProperty` são usadas como estão.
- **ADRs**:
  - **Espera merge**: ADR-055 — Mascaramento de dados pessoais em Usuários ([PR #205](https://github.com/SURA-Team/SURA/pull/205)). O código da máscara não recebe merge antes dele.
  - **Seguidos**: ADR-001, ADR-007, ADR-008, ADR-010, ADR-011, ADR-012, ADR-016, ADR-019, ADR-021, ADR-030, ADR-039 e ADR-040.
  - **Novo**: nenhum.
- **Decisões**: DEC-075 (q1 a q6), DOC-069 e as T14 a T18 e C11 do Tech Lead (2026-12-09). Com a DEC-075 q3, a T17 fica dispensada.

### Decisões aceitas de antemão

Detalhe, motivo e como desfazer na [pesquisa](research.md).

| Id | Decisão |
| --- | --- |
| D2 | `expectedLink` opcional em `transferUser` e 409 `USER_LINK_CHANGED` |
| D3 | `TransferEnvelope.data` fica em `User`; merge na ordem #205, #196 e #198 |
| D5 | `pendingInvitationsCount` em `listPropertyLinkedUsers`, sem listar os convites |
| D6 | Destino por `listProperties`; sem reaproveitar `getUserTransferOptions`; permissão só com escopo mostra o PROP 18.17 |
| D7 | Recusa não para o lote; falha de rede ou de serviço para; a nova tentativa reconhece quem já foi |
| D9 | Uma rota, com as etapas num redutor |

### Dependências e conflitos com outros PRs

| PR | O que esta spec espera, ou onde as duas mexem | Resolução |
| --- | --- | --- |
| #145, SPEC-009 | Base desta branch: `jobTitle` e `search` da lista | O PR #198 fica em rascunho até o merge dela (ADR-039, item 3) |
| #205, ADR-055 | Código da máscara | Merge antes do código que depende dele |
| #196, SPEC-015 | `User` com os campos mascarados; `TransferEnvelope.data`; `api/transfer.py`; teste de regressão da T003 dela | A 015 entra antes. No conflito do contrato, vale `User`, e `transferUser` sai da descrição de `UserWithEmail`. `UserDetails` não muda aqui: a linha "Transferir usuário" continua abrindo a transferência individual |
| #189, SPEC-010 | `pendingInvitationsCount` no `users-api` (T011) e o token de serviço nos clientes do `org-api` (T015); pop-up do bloqueio da propriedade (T067 e T069) | Só a história 4 espera. No pop-up, "Ver colaboradores" mantém o destino da D10 |
| #199, SPEC-019 | `transfer.jsx` e `users-service.*` | Só `transferUser` muda aqui, com um campo a mais. Quem entrar depois junta |
| #195, SPEC-016 | `usuarios.openapi.yaml`, na linha de `TransferEnvelope.data` que ela herda da SPEC-015 | Operações diferentes. O conflito é o mesmo da SPEC-015 e se resolve do mesmo jeito |
| SPEC-013 (na `dev`) | `warnings` e os dois 409 dos responsáveis | Tratados na D8, sem mudança nela |

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/018-transferencia-de-colaboradores/
├── spec.md
├── plan.md              # Este arquivo
├── research.md          # D1 a D11 e as perguntas para a conferência com o Figma
├── data-model.md        # Campos do contrato e estados do lote
├── quickstart.md        # Roteiro e medições
├── checklists/
└── tasks.md             # Saída do /speckit-tasks
```

Sem pasta `contracts/`: o contrato oficial já traz tudo o que muda.

### Código-fonte (raiz do repositório)

```text
services/users-api/
├── src/users_api/
│   ├── api/transfer.py                          # expectedLink, 409 USER_LINK_CHANGED, máscara
│   ├── application/errors.py                    # UserLinkChangedError
│   ├── application/user_transfer_service.py     # conferência do vínculo esperado
│   └── domain/transfer.py                       # TransferRequest.expected_link
└── tests/{unit,contract}/

services/org-api/
├── src/org_api/
│   ├── api/presenters.py                        # pendingInvitationsCount
│   ├── application/property_service.py          # list_linked_users pede a contagem
│   └── infrastructure/clients/users_api_collaborator_counter.py
└── tests/{unit,contract}/

apps/mobile/src/
├── app/properties/_layout.jsx                   # rota nova
├── app/properties/[id]/index.jsx                # destino de "Ver colaboradores"
├── app/properties/[id]/collaborators.jsx        # novo: a tela
├── features/properties/
│   ├── collaborator-transfer-model.js           # novo: seleção, corpo, estados e conclusão
│   ├── collaborator-transfer-batch.js           # novo: execução em sequência
│   ├── collaborator-transfer-reasons.js         # novo: resposta → motivo → texto
│   ├── use-collaborator-transfer.js             # novo: redutor das etapas
│   └── components/
│       ├── LinkedCollaboratorsStep/             # novo: lista, busca, seleção e convites
│       ├── LinkedCollaboratorsStates/           # novo: PROP 18.04 a 18.10
│       ├── TransferDestinationStep/             # novo: destino e estados
│       └── TransferBatchResult/                 # novo: andamento e resultado
└── services/
    ├── permissions/permissions-service.js       # USERS_LINKS_READ
    ├── properties/properties-service{,.api,.mock}.js   # listPropertyLinkedUsers
    └── users/users-service{,.api,.mock}.js      # expectedLink
```

**Decisão de estrutura**: segue as camadas de cada serviço e o padrão de serviço duplo do aplicativo. As regras do lote ficam em módulos puros, testados sem tela.

## Pendências

### Tela e escopo: DEC-109

As perguntas abaixo estão na [DEC-109](https://suricatotask.lovable.app/decisoes), pendente com a UX/UI e PO desde 2026-12-13. O Figma estava desconectado, e os PROP 18.18 a 18.24 não foram abertos: se um frame já trouxer a resposta, vale o frame.

**Título**: SPEC-018: textos e avisos do resultado da transferência em lote

**Contexto**: a DEC-075 decidiu que o resultado mostra os recusados com o motivo. O servidor devolve motivos que a spec não cita: os da SPEC-013 (responsável único e principal) e os de quem mudou depois de a lista ser aberta. Falta o texto deles, o lugar do aviso de limite de responsáveis e a tela da falha de serviço.

- **q1 [tela]** `[NEEDS CLARIFICATION]` Quais são os textos dos motivos de recusa? Recomendação, na linguagem da transferência individual:

  | Motivo (D8) | Texto recomendado |
  | --- | --- |
  | `sectorMissing` | A propriedade de destino não tem o setor deste colaborador. |
  | `jobTitleMissing` | O cargo deste colaborador não está disponível na propriedade de destino. |
  | `destinationUnavailable` | A propriedade de destino não está mais disponível. |
  | `outOfReach` | Seu perfil não permite transferir este colaborador. |
  | `notAvailable` | Este colaborador não está mais ativo. |
  | `linkChanged` | Os dados deste colaborador mudaram. Atualize a lista e confira. |
  | `alreadyThere` | Este colaborador já está na propriedade de destino. |
  | `lastManager` | É o único responsável pela propriedade. Indique outro responsável e transfira pelo detalhe do usuário. |
  | `primaryManager` | É o responsável principal. Transfira pelo detalhe do usuário para escolher o novo principal. |
  | `generic` | Não foi possível transferir este colaborador. |

  Motivo: dizem o que fazer, sem código técnico (FR-015).
- **q2 [tela]** `[NEEDS CLARIFICATION]` Onde aparece o aviso de que o transferido não virou responsável pelo destino, que já tem 5? Recomendação: abaixo do nome dele, entre os transferidos, com o texto da transferência individual (PROP 13.29). Motivo: o aviso é de uma pessoa, e não do lote.
- **q3 [tela]** `[NEEDS CLARIFICATION]` Quando o lote para por falha do serviço, e não da conexão, o PROP 18.22 vale com qual texto? Recomendação: a mesma tela, com o texto do PROP 18.09. Motivo: o cenário 3.2 junta os dois casos, e só a causa muda.
- **q4 [tela]** `[NEEDS CLARIFICATION]` Como aparece o colaborador em cadastro pendente, que ainda não tem nome? Recomendação: "Cadastro pendente" no lugar do nome, com o cargo e o setor. Motivo: o SC-004 pede que cada recusado seja identificado, e o e-mail é dado pessoal.
- **q5 [escopo]** Além do bloqueio da inativação, o detalhe da propriedade ganha outra entrada para "Colaboradores vinculados"? Recomendação: não, no MVP. Motivo: o objetivo é esvaziar a propriedade para inativar, e nenhum requisito pede outra entrada. Sem ela, quem não pode inativar a propriedade só transfere um a um. Não trava tarefa.

### Frames a desenhar

Indisponível e sem conexão na escolha do destino (DEC-075 q5). Os textos já estão decididos; só a conferência espera.

### Ajustes do `spec.md`

Pedidos à PO; este plano já segue as decisões.

1. Trocar as três `[NEEDS CLARIFICATION]` (histórias 3, 4 e 5) pelas respostas da DEC-075 q1, q2 e q3, e tirar "a confirmar" e "depende da pergunta" do FR-004, do FR-009 e das premissas.
2. Substituir "Frame sem requisito" e "Propostas dos frames" pela DEC-075 q4: sem "Selecionar todos".
3. FR-013 e "Telas a desenhar": os textos dos PROP 18.09 e 18.10 valem para o destino (q5).
4. Premissa do ponto de entrada e dependência da TASK-ORG-031: "Ver colaboradores" abre esta tela (q6).
5. Premissa da permissão: a lista exige também `structures.properties.read` e `users.links.read` (T14).
6. História 2 e FR-006: citar o responsável único, o principal e o aviso de limite, da SPEC-013 (T16).
7. História 4 e SC-005: os convites são cancelados ao inativar a propriedade (SPEC-010); não precisam ser tratados antes.
8. FR-016: o contrato muda em dois pontos, o `expectedLink` (D2) e a máscara da resposta (ADR-055).
9. "Dependências entre specs": SPEC-009 (base), SPEC-010 (contagem de convites) e SPEC-015 (máscara).
10. Cenário 2.2: com a propriedade atual desabilitada, o destino igual só acontece quando outra pessoa já fez a transferência. Vale citar o caso.

## Acompanhamento de complexidade

| Violação | Por que é necessária | Alternativa mais simples descartada porque |
|----------|----------------------|--------------------------------------------|
| O plano segue para as tarefas com quatro `[NEEDS CLARIFICATION]` de tela (Fluxo de desenvolvimento, "Decisão que falta") | São textos e o lugar de um aviso, decididos pela UX/UI. Por orientação do Tech Lead para o modo direto, cada ponto fica marcado na tarefa que depende dele, que não começa antes da resposta | Esperar pararia 18 cenários por textos isolados; decidir aqui tomaria o lugar da UX/UI |
| A contagem de convites usa uma chamada do `org-api` ao `users-api` que hoje sai sem o token de serviço do ADR-031 (princípio IV) | É a exceção já registrada na SPEC-009 e na SPEC-013. Aqui ela não chega ao merge: a tarefa espera a SPEC-010, que passa a enviar o token (T015 dela) | Criar o envio do token nesta spec repetiria o trabalho da SPEC-010 |
