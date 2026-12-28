# Plano de implementação: Histórico de propriedades, setores e cargos

**Branch da spec**: `feat/SPEC-012-historico-da-estrutura` | **Data**: 2026-12-13 | **Spec**: [spec.md](spec.md)

**Entrada**: especificação da funcionalidade em `specs/012-historico-da-estrutura/spec.md`

**Observação**: este arquivo é do Tech Lead (ADR-039, item 4): as decisões técnicas da funcionalidade ficam aqui. Uma dúvida do dev durante a implementação indica que o plano precisa de ajuste.

## Resumo

Toda alteração de propriedade, setor, cargo e responsáveis passa a gerar um item de histórico que ninguém altera nem apaga. Quem tem `structures.history.read` consulta o histórico no aplicativo, com filtros, e exporta em CSV o do setor na propriedade. O conflito de edição ganha o que falta em "Ver alterações".

A abordagem, detalhada na [pesquisa](research.md):

- **Armazenamento:** uma tabela nova no `org-api`, só de inserção e leitura, com gatilho de recusa (D1 e D2, pelo ADR-058).
- **Gravação:** um registrador único monta o item, e o repositório o grava na mesma transação da alteração. Os nomes são gravados no item, e o Serviço de Usuários fora do ar não impede a alteração (D3).
- **Conteúdo:** um item por registro e por ação (D5), com os três vínculos da estrutura (D6) e a origem dos efeitos automáticos (D4).
- **Consulta:** cinco operações que o contrato já descrevia e `history` no detalhe da propriedade, com o escopo da SPEC-020 (D8 e D10).
- **CSV:** gerado em fluxo, com teto de 50.000 itens e evento de auditoria (D9).
- **Aplicativo:** uma tela comum às quatro consultas, o bloco "Histórico recente" nos três detalhes e os estados que faltam em "Ver alterações" (D11 a D13).

Não há serviço, fila nem dependência nova. Há uma migração. O `users-api` não muda.

## Contexto técnico

**Linguagem e versão**: Python 3.12 (`org-api`); JavaScript no aplicativo React Native com Expo (`apps/mobile`).

**Dependências principais**: FastAPI, Pydantic v2, SQLAlchemy e Alembic; Jest com `jest-expo`. Nenhuma dependência nova.

**Armazenamento**: PostgreSQL do `org-api` (ADR-001), com a tabela `structure_history_entries` ([modelo de dados](data-model.md)).

**Testes**: pytest em `tests/unit`, `tests/contract` e `tests/integration`; Jest no aplicativo. Os casos estão em [Casos de teste](contracts/casos-de-teste.md).

**Plataforma alvo**: serviço em contêiner gerenciado (ADR-002); aplicativo Android e iOS.

**Partes afetadas**: `services/org-api`, `apps/mobile` e o Contrato OpenAPI de Estrutura Organizacional.

**Metas de desempenho**: primeira página em até 2 segundos num registro com 1.000 itens (SC-005). Cada alteração faz no máximo uma consulta de nomes a mais, com limite de 1 segundo por lote de 100 nomes. `getProperty` ganha uma leitura por índice, só para quem tem a permissão.

**Restrições**: histórico imutável (FR-003); leitura sem o Serviço de Usuários (FR-014); autorização com escopo (SPEC-020 e DEC-016); dado pessoal guardado por tempo indeterminado, com a validação jurídica do ADR-029 em aberto.

**Escala e escopo**: 5 operações novas no código e `history` em `getProperty`; as operações de escrita de propriedade, setor, cargo, vínculos e responsáveis passam a gravar item; 4 telas de histórico, 3 blocos em detalhes e 2 telas de edição.

## Verificação da constituição

*BLOQUEIO: precisa passar antes da pesquisa da Fase 0. Confira de novo depois do desenho da Fase 1.*

| Princípio | Situação | Como é atendido |
| --- | --- | --- |
| I. Spec primeiro | Passa | `spec.md` esclarecido em 2026-12-02 e 2026-12-09, sem `[NEEDS CLARIFICATION]`. O que precisa mudar nele foi aplicado em 2026-12-14 ([Ajustes do `spec.md`](#ajustes-do-specmd)) |
| II. Contrato primeiro e compatível | Passa | O contrato é alterado neste PR, antes do código. Só acréscimos opcionais (`origin`, `previousReferences`, `newReferences`) e pendências resolvidas. Nenhuma rota ou campo sai. A tela que espera o serviço usa mock |
| III. Serviços donos dos próprios dados | Passa | A tabela é do `org-api`. O nome do usuário é dado replicado: a origem é `lookupUsersByIds`, e a estratégia é não atualizar, porque o item guarda o nome daquele momento (ADR-058) |
| IV. Segurança, autorização e LGPD | Passa, com exceção justificada | Permissão e escopo já decididos (ADR-035, SPEC-020, DEC-016). O formato persistido com nome é decisão do ADR-058. A chamada a `lookupUsersByIds` ainda sai sem o token de serviço, exceção que já existe ([Acompanhamento de complexidade](#acompanhamento-de-complexidade)) |
| V. Auditoria e observabilidade | Passa | A auditoria não muda e continua separada (FR-012, ADR-029). Entra só o evento da exportação (ADR-018). A correlação segue na consulta de nomes |
| VI. Testes em camadas | Passa | Cada um dos 22 cenários tem teste automatizado em [Casos de teste](contracts/casos-de-teste.md). Imutabilidade e transação são provadas no PostgreSQL |
| VII. Telas e estados | Passa | Estados e frames estão na spec. Cada história com tela tem tarefa de conferência com o Figma |
| VIII. Clientes sem regra de negócio | Passa | O aplicativo esconde o bloco e valida o período só para resposta rápida; o servidor decide |
| IX. Simplicidade | Passa | Uma tabela, um registrador e uma tela comum, sem dependência nova |

**Depois do desenho da Fase 1**: a verificação continua igual.

## Contratos e decisões do acervo

- **Contrato** alterado neste PR: [Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), só no que é do histórico (D14):
  - `HistoryAction` diz quais vínculos entram; `HistoryOrigin` e `HistoryReference` são schemas novos;
  - `HistoryActor.name` nulo passa a significar "não foi possível obter na gravação";
  - `HistoryChange` ganha `previousReferences` e `newReferences`, e `HistoryEntry` ganha `origin`, todos opcionais;
  - `listPropertySectorHistory` descreve o encerramento automático, e `exportPropertySectorHistory`, o teto;
  - saem as três pendências de histórico do topo e a da exportação.
- **ADRs** seguidos: ADR-001, ADR-007, ADR-008, ADR-011, ADR-016, ADR-018, ADR-019, ADR-020, ADR-029, ADR-031, ADR-035, ADR-036, ADR-040 e [ADR-058](../../docs/02-arquitetura/adrs/ADR-058-historico-da-estrutura-so-de-insercao.md), já na `dev`. Não há ADR novo.
- **Decisões do Suricato**: DOC-064 (q1 a q3), DEC-016 (q1 e q7), DEC-020 (q1) e DEC-069 (q1).

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/012-historico-da-estrutura/
├── spec.md
├── plan.md              # Este arquivo
├── research.md          # Decisões técnicas D1 a D14
├── data-model.md        # Tabela, índices e formato do item
├── quickstart.md        # Como validar de ponta a ponta
├── contracts/
│   └── casos-de-teste.md   # Cenário de aceite → teste
├── checklists/
│   └── requirements.md
└── tasks.md             # Saída do /speckit-tasks
```

### Código-fonte (raiz do repositório)

```text
services/org-api/
├── alembic/versions/20261213_spec012a_structure_history.py      # novo
├── src/org_api/
│   ├── api/
│   │   ├── routes/{properties,sectors,job_titles}.py            # 5 rotas novas; history em getProperty
│   │   ├── schemas/history.py                                   # novo: filtros da consulta
│   │   ├── history_presenters.py                                # novo
│   │   ├── presenters.py                                        # Property.history
│   │   └── dependencies.py
│   ├── application/
│   │   ├── history_recorder.py                                  # novo
│   │   ├── history_service.py                                   # novo: consulta e exportação
│   │   ├── ports/history_repository.py                          # novo
│   │   └── {property,sector,job_title,property_type_sector,sector_job_title,property_sector,user_manager_change}_service.py
│   ├── domain/
│   │   ├── history.py                                           # novo
│   │   ├── history_report.py                                    # novo: linhas do CSV
│   │   ├── csv_report.py                                        # escrita em blocos
│   │   └── audit.py                                             # evento da exportação
│   ├── infrastructure/
│   │   ├── database/models/structure_history.py                 # novo
│   │   └── repositories/{postgres,in_memory}_history_repository.py   # novos; os demais recebem history
│   ├── seed_local.py
│   └── settings.py
└── tests/{unit,contract,integration}/

apps/mobile/src/
├── app/
│   ├── properties/[id]/{index,edit,history}.jsx                 # history.jsx novo
│   ├── properties/[id]/sectors/[sectorId]/{index,history}.jsx
│   ├── sectors/[id]/{index,edit,history}.jsx                    # history.jsx novo
│   └── job-titles/[id]/{index,history}.jsx                      # history.jsx novo
├── features/history/                                            # novo
├── features/properties/                                         # "Ver alterações"
├── features/sectors/                                            # "Ver alterações"
└── services/
    ├── history/                                                 # novo
    ├── property-sectors/                                        # sai o histórico antigo
    ├── permissions/
    └── mocks/fixtures/
```

**Decisão de estrutura**: o histórico fica no `org-api`, dono dos registros (ADR-001), nas camadas que o serviço já usa. No aplicativo, ganha pasta própria em `features/` e em `services/`, porque serve a três módulos de tela.

## Dependências e ordem

| O que | Espera | O que não espera |
| --- | --- | --- |
| Blocos e "Ver alterações" do setor | Merge da SPEC-006 | Propriedade |
| Bloco do cargo | Merge da SPEC-007 | Propriedade |
| PR pronto para revisão | Merge da SPEC-009 (#145), base desta branch (ADR-039, item 3) | Implementação |

A SPEC-010 entra depois desta (DEC-122 q1): ela grava os itens dos próprios efeitos (T080 e T081 dela) e mantém `history` antes do `before_commit` (D14).

**Entregas possíveis, em ordem:** história 1; história 2 no `org-api`; telas das histórias 2 e 3; história 4. A história 4 não depende das outras e vira spec de continuação se travar por mais de 3 dias úteis (DEC-069, q1).

## Ajustes do `spec.md`

O que já foi decidido e entra nas tarefas. Aplicado no `spec.md` pelo Tech Lead em 2026-12-14. A lista era:

1. **FR-016:** dizer que também gravam `managersChanged` a edição, a reativação e a inativação da propriedade, a transferência e a inativação de usuário e a retirada do setor do tipo (T9). Com os vários responsáveis da SPEC-013, o item traz a lista completa, com o principal primeiro.
2. **FR-013:** incluir os efeitos da SPEC-010: o setor inativado perde a lista de cargos, e os cargos abaixo do removido passam ao superior dele (C5). *Substituído em 2026-12-15 pela DEC-122 q1: esses itens passaram ao `spec.md` da SPEC-010.*
3. **FR-014 e caso de borda do nome:** se o Serviço de Usuários não responde na gravação, o item fica sem o nome, e a alteração não é impedida (T11).
4. **Caso de borda "Alteração sem campo alterado (por exemplo, só vínculo)":** contradiz o FR-014. O vínculo vem na lista de campos, com os nomes; a lista fica vazia no cadastro, na inativação e na reativação (D5 e D6).
5. **FR-002 ou FR-013:** o item de efeito automático traz a origem (`RN-ORG-20` e `RN-ORG-23`; D4).
6. **SC-001:** "um item por registro e por ação", porque uma operação pode gerar edição e troca de responsáveis (D5).
7. **Caso de borda novo:** a exclusão do cargo não gera item dele, porque não há ação para isso, e a consulta do cargo excluído responde "não encontrado" (D5 e D8).
8. **FR-005:** acima de 50.000 itens no filtro, a exportação é recusada, sem arquivo cortado (D9).
9. **Premissas:** o histórico começa na entrega, e a migração de dados da SPEC-005 não gera item (T9).
10. **Dependências:** acrescentar as SPEC-006, 007, 010 e 013. A SPEC-013 já está na `dev`.
11. **História 4:** citar a comparação da SPEC-005 (FR-021) e da SPEC-006. O estado atual da spec diz que "Ver alterações" não está entregue, e a da propriedade já está.
12. **`checklists/requirements.md`:** a nota de 3 perguntas abertas está vencida.
13. **Cenário 4.3 (Tech Lead, 2026-12-15):** dividido em 4.3 (descartar) e 4.4 (revisar), com o campo alterado pelos dois ficando com o valor de quem edita, como na SPEC-005 (D18 do [research.md](research.md)).

Em 2026-12-15, o item de `managers` passou a gravar o principal antes e depois, com dois campos opcionais no contrato (D17 do [research.md](research.md)).

Fora da spec, a resposta da DOC-064 (q3) no Suricato ainda pede quem alterou e quando em "Ver alterações"; a própria spec já diz que ela precisa ser atualizada.

## Pendências

1. **Figma:** desconectado em 2026-12-13. As tarefas de conferência abrem os frames antes do código. Podem virar pedido à UX/UI: a origem do efeito automático, o filtro por usuário do PROP 09.31, a forma de escolher o período e a diferença entre o HIST 12.22 e o PROP 05.40.
2. **PENDENTE (jurídico):** retenção de nomes por tempo indeterminado (ADR-029 e ADR-058). Não bloqueia a implementação.

## Acompanhamento de complexidade

| Violação | Por que é necessária | Alternativa mais simples descartada porque |
|----------|----------------------|--------------------------------------------|
| `lookupUsersByIds` sem o token de serviço do ADR-031 (princípio IV) | É o cliente que o `org-api` já usa, na mesma exceção das SPEC-009 e SPEC-013. O token nele é da TASK-USER-034 e da T015 da SPEC-010; a consulta de nomes do histórico passa a usá-lo junto, sem mudança aqui | Deixar o histórico sem nomes até lá perderia os nomes para sempre, porque o item não é preenchido depois |
