# Plano de implementação: Contadores e dados agregados das telas

**Branch da spec**: `feat/SPEC-011-contadores-das-telas` | **Data**: 2026-12-18 | **Spec**: [spec.md](spec.md)

**Entrada**: especificação da funcionalidade em `specs/011-contadores-das-telas/spec.md`

**Observação**: este arquivo é do Tech Lead (ADR-039, item 4). Foi redigido em modo direto, com as decisões novas listadas para o veto dele na seção "Decisões técnicas". Uma dúvida do dev durante a implementação indica que o plano precisa de ajuste.

## Resumo

As telas de propriedades, cargos, setores e Vínculos passam a mostrar números e nomes que hoje faltam: os avatares do card da propriedade, os indicadores e os "N vinculados" dos cargos, o "Resumo do cargo" com a prévia de colaboradores, "Cargos do setor" com a quantidade, o bloco "Gestão por unidade" e a quantidade de propriedades por tipo.

A abordagem técnica, detalhada na [pesquisa](research.md):

- **Nada de banco novo e nenhuma migração.** Os números são calculados na hora da consulta (D9). O `org-api` os monta e o `users-api` dá só as contagens de colaboradores, porque quem ocupa cada cargo é dado de Usuários (ADR-001 e ADR-016, DEC-068 q2).
- **Três operações internas novas em Usuários:** `countJobTitleUserLinks` (colaboradores e propriedades por cargo, e por cargo dentro de um setor), `listPropertyUserPreviews` (até três colaboradores por propriedade) e `listJobTitleUserPreviews` (até três colaboradores de um cargo e o total) (D1, D5 e D6).
- **Uma regra de representação só** para todos os números: `null` é "indisponível"; campo omitido é "fora do alcance de quem consulta", sem total parcial (D3).
- **Uma operação nova em Estrutura:** `listSectorPropertyManagement`, o bloco "Gestão por unidade", com busca, filtros e "Mostrar mais" (D7). Os demais dados entram como campos novos de respostas que já existem.
- **Aplicativo:** os componentes dos frames PROP 11, CARG 11, SET 11 e VINC 11 dentro das telas atuais (D10). A história 3 (Vínculos) espera o merge da SPEC-008, sem empilhar (D11).

## Contexto técnico

**Linguagem e versão**: Python 3.12 (`org-api` e `users-api`); JavaScript no aplicativo React Native com Expo (`apps/mobile`).

**Dependências principais**: as dos serviços. Nenhuma dependência nova no backend nem no aplicativo.

**Armazenamento**: nenhum novo. `org-api` e `users-api` só leem ([modelo de dados](data-model.md)).

**Testes**:

- **`users-api` e `org-api`:** pytest em `tests/unit` (soma dos indicadores, regra de null e de omissão, busca do bloco), `tests/contract` (contra o contrato oficial) e `tests/integration` (consulta com Usuários fora e com escopo `property`).
- **Aplicativo:** Jest e React Native Testing Library.
- **Por cenário:** os casos estão em [contracts/README.md](contracts/README.md).

**Plataforma alvo**: os contêineres atuais (ADR-002). Aplicativo Android e iOS.

**Partes afetadas**:

- `services/users-api`: três rotas internas de leitura;
- `services/org-api`: campos novos em `listProperties`, `listJobTitles`, `getJobTitle`, `getSectorJobTitles` e `getPropertyTypeSectors`; a rota `listSectorPropertyManagement`; o cliente de Usuários;
- `apps/mobile`: as quatro áreas de telas acima;
- no acervo, já alterados nesta branch: os contratos de [Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml) e de [Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml).

**Metas de desempenho**:

- SC-002 (números no mesmo carregamento, sem consulta por item): a lista de propriedades faz 3 chamadas a Usuários por página, em paralelo (contagens, cargos e prévias), e a de cargos, 1 por 100 cargos do resultado (D2).
- O Serviço de Usuários lento vale como indisponível, no tempo limite que o cliente atual já usa (D8).

**Restrições**:

- **LGPD e segurança (constituição, IV):**
  - o número ou o nome só aparece para quem pode ver a tela, e o escopo é o de Usuários, avaliado por ele (ADR-007);
  - os avatares e a prévia do cargo mostram só nome, sem e-mail, telefone nem CPF;
  - o log traz contagens e correlação, sem nome de pessoa.
- **Falhas:** o Serviço de Usuários fora do ar nunca derruba a tela (FR-004).
- **Offline:** o número não é calculado no aparelho.

**Escala e escopo**:

- 4 operações novas (3 em Usuários, 1 em Estrutura) e 8 campos novos, sem tabela;
- no aplicativo, 4 áreas de tela e 1 bloco novo, "Gestão por unidade".

## Verificação da constituição

*BLOQUEIO: precisa passar antes da pesquisa da Fase 0. Confira de novo depois do desenho da Fase 1.*

| Princípio | Situação | Como é atendido |
| --- | --- | --- |
| I. Spec primeiro | Passa | `spec.md` sem `[NEEDS CLARIFICATION]`. Planejada sobre a `dev`, sem empilhar. A história 3 espera o merge da SPEC-008 (regra 4 do `AGENTS.md` não é usada) |
| II. Contrato primeiro e compatível | Passa | Os dois contratos estão nesta branch, antes do código, e passam no lint do Redocly. Só acrescentam operações e campos opcionais; `Property.collaboratorsCount` passa a aceitar `null`, o que o código já devolve (D4). Segue ADR-010, ADR-011, ADR-012 e ADR-019 |
| III. Serviços donos dos próprios dados | Passa | Estrutura não lê o banco de Usuários: pede por API (ADR-001). Sem dado replicado |
| IV. Segurança, autorização e LGPD | Passa | Sem permissão nova. As leituras novas de Usuários exigem `users.links.read` ou `users.users.read`, com o token de quem consulta. Sem contagem parcial (ADR-007) |
| V. Auditoria, histórico e observabilidade | Passa | Só leitura: sem evento de auditoria nem histórico. Logs JSON com correlação e contagens |
| VI. Testes em camadas | Passa | Cada cenário de aceite tem caso em [contracts/README.md](contracts/README.md) |
| VII. Telas e estados | Passa, com pendências da UX/UI | Estados e frames PROP 11, CARG 11, SET 11 e VINC 11 estão na spec. Pendências abaixo |
| VIII. Clientes sem regra de negócio | Passa | Soma, escopo, omissão e busca são do servidor. O app só mostra o que vem, e o total do **Ver todos** vem pronto |
| IX. Simplicidade | Passa | Sem cache novo, fila nem serviço novo. Reaproveita o cliente de Usuários, com timeout, retentativa e circuit breaker (D8) |

**Depois do desenho da Fase 1**: a verificação continua igual.

## Contratos e decisões do acervo

- **Contratos:**
  - **Alterado, neste PR:** [Contrato OpenAPI de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml), com `countJobTitleUserLinks`, `listPropertyUserPreviews` e `listJobTitleUserPreviews`.
  - **Alterado, neste PR:** [Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), com `listSectorPropertyManagement` e os campos novos. O resumo está em [contracts/README.md](contracts/README.md).
  - **Usa, sem alterar:** `countPropertyUserLinks`, `countSectorUserLinks` e `lookupUsersByIds`, de Usuários.
- **ADRs seguidos:** ADR-001, ADR-002, ADR-007, ADR-010, ADR-011, ADR-012, ADR-016, ADR-017, ADR-019 e ADR-030. Nenhum é alterado.
- **Decisões do Suricato:** DOC-065 q1 e q2, DEC-028 q2, DOC-068 q6 a q8, DOC-070 q4, DEC-012, DEC-067 q1 a q3 e DEC-068 q1 e q2, citadas no `spec.md`, na aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes). A DOC-065 q1 precisa ser atualizada no Suricato (avatares e "Colaboradores vinculados" entraram), como o `spec.md` já registra.
- **Conflitos com PRs abertos** (AGENTS.md, "Como agir", item 5):
  - **#143, SPEC-008:** as telas VINC 11.01, 11.02 e 11.04 são dela. O campo `propertiesCount` de `getPropertyTypeSectors` é aditivo e não conflita com o plano dela, que não altera o contrato. A história 3 só é implementada depois do merge.
  - **#145, SPEC-009 e #150, SPEC-013:** já têm merge. O bloco "Gestão por unidade" usa os responsáveis do setor na propriedade que elas entregaram.
  - **#193, SPEC-012:** já tem merge; o histórico não é tocado.
  - **#146, SPEC-010:** sem conflito de código. Ela ajusta `replacePropertyTypeSectors`, que esta spec não altera.
  - Os contratos de Usuários e de Estrutura também são editados por outras specs abertas (ex.: SPEC-038, `getUserManagedUnits` e o filtro `sectorId`). As edições são em operações diferentes; o conflito, se houver, é só de cabeçalho e do README, e se resolve mantendo os dois lados.

## Decisões técnicas

Todas são **proposta do Tech Lead no modo direto** (2026-12-18), listadas para veto. O motivo e o modo de desfazer de cada uma estão na [pesquisa](research.md), no item de mesmo número.

| Nº | Decisão | Motivo | Como desfazer |
| --- | --- | --- | --- |
| D1 | Uma operação nova em Usuários, `countJobTitleUserLinks` (`GET /users/job-title-link-counts`, até 100 cargos, `sectorId` opcional), devolve `linkedUsersCount` e `propertiesCount` por cargo | Quem ocupa o cargo é dado de Usuários (ADR-016, DEC-068 q2); uma operação serve a lista, o detalhe, o indicador e "Cargos do setor" | Remover a rota e os campos; nada é gravado |
| D2 | O indicador "Colaboradores" é a **soma** dos `linkedUsersCount` dos cargos do resultado; os ids vêm do banco de Estrutura e a consulta vai em lotes de 100 | O vínculo oficial é um só por pessoa, então a soma conta cada pessoa uma vez (caso de borda da spec) | Operação que devolve o total |
| D3 | `null` = indisponível; campo **omitido** = fora do alcance (Usuários recusa com `FORBIDDEN` porque o escopo é só `property`). Nenhum dos dois vira zero | FR-004, FR-009, DEC-067 q3 e ADR-007: nem total parcial, nem zero | Trocar a omissão por um campo `scope` |
| D4 | `Property.collaboratorsCount` passa a `nullable` no contrato; o código já devolve `null` (`property_service.py`) | O contrato dizia inteiro e o código não, então o contrato é que estava errado (FR-010) | Reverter a linha do contrato |
| D5 | `listPropertyUserPreviews` (Usuários, `users.users.read`, até 100 propriedades, `limit` 3) e `collaboratorPreviews` em `listProperties`, com o token de quem consulta | FR-016 e FR-017: só pessoas que ele pode ver; uma consulta por página, não por card | Remover o campo; o card mostra só o número |
| D6 | `getJobTitle` traz `linkedUsers`, de `listJobTitleUserPreviews` (até 3 pessoas e `totalCount`), com o token de quem consulta; Usuários omite o total quando o escopo é `property` | `listUsers` inclui convidados (FR-006); o app não conhece escopo (VIII) | Remover o campo |
| D7 | `listSectorPropertyManagement`: as propriedades dos tipos de `presence`, o principal do setor da tabela própria, nomes por `lookupUsersByIds`, `teamCount` por `countSectorUserLinks` só da página; busca por nome do responsável em memória | O bloco é por propriedade e a busca cruza dois serviços (FR-012 e FR-013); a lista de hotéis de um setor é pequena (dezenas) | Busca só pelo nome da propriedade |
| D8 | Reaproveitar o cliente de Usuários do `org-api` (`users_api_collaborator_counter`): timeout, retentativa só em leitura, circuit breaker e a conversão de 403 em "fora do alcance" | Constituição, IX; mesmo comportamento das contagens atuais | — |
| D9 | Sem migração, sem tabela e sem cache novo: cada número é calculado na consulta | Premissa da spec ("valor calculado na hora") e simplicidade | — |
| D10 | O aplicativo mostra o que o servidor devolve, dentro das telas atuais, sem regra de soma nem de escopo; o esqueleto de carregamento é o do frame | VIII; SC-002 | — |
| D11 | A história 3 (Vínculos) usa `propertiesCount` de `getPropertyTypeSectors`, contado só no banco de Estrutura (ativas e inativas); só é implementada depois do merge da SPEC-008 | DEC-067 q1; a tela é da SPEC-008, e empilhar sobre ela duplicaria arquivos | Implementar sobre a branch dela, em rascunho |

## Pendências que não bloqueiam o plano

- **UX/UI** (já constam da spec, em "Telas a desenhar"):
  - a seção "Colaboradores vinculados" do detalhe do cargo **sem** nenhum colaborador;
  - no bloco "Gestão por unidade": a busca, o painel de Filtros, o card com 0 e com vários responsáveis, e os estados vazio e sem resultados. Até haver frame, vale o padrão da lista de propriedades (DEC-067 q3).
- **PO:**
  - atualizar a DOC-065 q1 no Suricato, que ainda diz que os avatares e a "Equipe" ficam fora;
  - o **Ver todos (N)** conta só colaboradores (FR-006), mas a lista de usuários que ele abre também mostra convidados com o cargo, e por isso pode trazer mais nomes que N. Recomendação: manter o N de colaboradores e a lista como está.
- **Specs irmãs:** a SPEC-008 precisa do merge antes da história 3.
- **Implantação:** nenhuma etapa, além da ordem: `users-api` antes do `org-api`. Com o `users-api` antigo, as chamadas novas dão 404, e o `org-api` as trata como indisponível (D3), sem derrubar a tela.

## Dependências

- **SPEC-005, 006, 007, 009, 012 e 013:** já têm merge na `dev`.
- **SPEC-008:** só a história 3. As tarefas dessa parte esperam o merge dela.
- **SPEC-020 (escopo de propriedade):** já tem merge; é o que gera a omissão do D3.

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/011-contadores-das-telas/
├── spec.md
├── plan.md               # Este arquivo
├── research.md           # Fase 0: motivos e alternativas de D1 a D11
├── data-model.md         # Fase 1: sem tabela; formas das respostas e regra de cada número
├── quickstart.md         # Fase 1: guia de validação
├── contracts/
│   └── README.md         # Fase 1: mudanças nos contratos e casos de teste por cenário
├── checklists/
│   └── requirements.md
└── tasks.md              # Fase 2 (/speckit-tasks)
```

### Código-fonte (raiz do repositório)

```text
services/users-api/src/users_api/
├── application/
│   ├── job_title_link_count_queries.py     # D1 e D6
│   └── property_user_preview_queries.py    # D5
└── api/routes.py e api/schemas.py           # as três rotas internas, junto de `/users/link-counts`

services/org-api/src/org_api/
├── application/
│   ├── job_title_service.py                 # collaboratorsCount, propertiesCount, indicators e linkedUsers (D2, D3, D6)
│   ├── property_service.py                  # collaboratorPreviews (D5)
│   ├── sector_job_title_service.py          # collaboratorsCount por cargo do setor
│   ├── sector_property_management_service.py   # D7
│   └── property_type_sector_service.py      # propertiesCount (D11)
├── infrastructure/clients/users_api_collaborator_counter.py   # contagens por cargo e prévias (D8)
└── api/routes/sectors.py e job_titles.py    # rota nova e campos nos apresentadores

apps/mobile/src/features/
├── properties/components/                   # avatares e estados do card (PROP 11)
├── job-titles/components/                   # indicadores, "N vinculados", resumo e "Colaboradores vinculados" (CARG 11)
├── sectors/components/                      # "Cargos do setor" e "Gestão por unidade" (SET 11)
└── links/components/                        # quantidade por tipo e aviso de alcance (VINC 11, depois da SPEC-008)
```

**Decisão de estrutura**:

- Nada de reorganização: os arquivos novos seguem as camadas dos serviços (constituição, IX).
- A regra de soma, de `null` e de omissão fica em um só lugar do `org-api` (`application`), para que lista, detalhe e setor se comportem igual.
- A rota nova do bloco é registrada antes de `/sectors/{id}`, se a ordem de rotas importar.

## Ordem de implementação

Tudo nesta branch e neste PR (ADR-039, item 3):

1. **Fundação:** as três rotas de Usuários e o cliente do `org-api`, com a regra de `null` e de omissão (D1, D3, D5, D8). É o que tudo usa.
2. **História 1 (P1):** indicadores, "N vinculados", resumo e "Colaboradores vinculados" (D1, D2, D6) e as telas de cargos.
3. **História 2 (P1):** "Cargos do setor" e "Gestão por unidade" (D7) e as telas do setor.
4. **História 4 (P1):** a indisponibilidade e o alcance, com os testes de integração com Usuários fora e com escopo `property`. Cruza as outras histórias, então é conferida tela por tela.
5. **História 5 (P2):** os avatares do card da propriedade (D4 e D5).
6. **História 3 (P2):** a quantidade por tipo (D11), depois do merge da SPEC-008.
7. **Conferência com o Figma** de cada tela, com o resultado no PR.

## Conferência com o Figma

Os frames não foram abertos neste planejamento. Na implementação, cada tarefa de tela abre pelo MCP do Figma os frames da tabela de telas do `spec.md` (PROP 11.01 a 11.03, CARG 11.01 a 11.04, SET 11.01 e 11.02, VINC 11.01, 11.02 e 11.04) e confere a tela pronta contra eles. O resultado, tela por tela, vai na descrição do PR. O que o frame não desenha (as pendências da UX/UI acima) não é preenchido por escolha de quem implementa.

## Ajustes sugeridos ao `spec.md`

- Dizer que o indicador "Colaboradores" soma os cargos do resultado porque o vínculo oficial é um só por pessoa (caso de borda 3), e que o "propriedades" do cargo conta as propriedades distintas em que ele é ocupado.
- Acrescentar ao "Estados das telas" a regra de representação: indisponível é diferente de fora do alcance (FR-009 já a diz; o plano a fixa em D3).

## Acompanhamento de complexidade

Nenhuma violação a justificar. A busca do bloco "Gestão por unidade" pelo nome do responsável é feita em memória, sobre a lista de hotéis do setor; se a rede crescer a ponto de a lista passar de centenas, o plano deve ser revisto (D7, "Como desfazer").
