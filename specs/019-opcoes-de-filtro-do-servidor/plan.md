# Plano de implementação: Opções de filtro e situação "Todas" vindas do servidor

**Branch da spec**: `feat/SPEC-019-opcoes-de-filtro-do-servidor` | **Data**: 2026-12-10 | **Spec**: [spec.md](spec.md)

**Entrada**: especificação da funcionalidade em `specs/019-opcoes-de-filtro-do-servidor/spec.md`, na passada de 2026-12-09 (DEC-070, commit `745bbdfb`).

**Observação**: plano do Tech Lead, escrito no modo direto em 2026-12-10. As decisões técnicas de mão dupla que faltavam foram aplicadas com a recomendação e marcadas como "Decisão (Tech Lead, aceita de antemão no modo direto, 2026-12-10)" no [research.md](research.md), com Motivo e Como desfazer. Uma dúvida do dev durante a implementação vira proposta de ajuste deste plano.

## Resumo

A spec tira do aplicativo a montagem das opções de propriedade, setor e cargo e faz a lista de Propriedades aceitar "Todas":

1. **`org-api`**: `listProperties` aceita `status=all` (e recusa valor repetido ou fora de `all`, `active` e `inactive`), com o `StatusFilter` da SPEC-006; e uma operação interna nova, `getActiveStructureTree`, devolve a estrutura ativa inteira ao `users-api` numa chamada, com token de serviço (T12).
2. **`users-api`**: três operações de leitura novas, `getUserFilterOptions`, `getInvitationOptions` e `getUserTransferOptions`, com um esquema comum de árvore (`StructureOptions`, com `fixed` por campo), já cortado pelo escopo (ADR-007, SPEC-020) e pelas travas de cargo (ADR-030) no servidor (T13 e C9).
3. **Aplicativo**: "Todas" na lista de Propriedades (`status=all`); uma chamada por tela no filtro, no convite e na transferência; os estados de carregamento, indisponível, sem permissão e sem conexão dos frames USR 19.01 a 19.19; o modo simulado no formato do contrato.

As decisões estão em [research.md](research.md) (D1 a D12), as regras de montagem em [data-model.md](data-model.md), os casos de teste em [contracts/casos-de-teste-das-opcoes.md](contracts/casos-de-teste-das-opcoes.md) e o roteiro de validação em [quickstart.md](quickstart.md).

## Contexto técnico

**Linguagem e versão**: Python 3.12 (serviços); JavaScript com React Native e Expo (aplicativo).

**Dependências principais**: FastAPI, Pydantic, SQLAlchemy e `httpx` nos serviços; `sura-common` (`service_auth`, logs e correlação); Expo Router e Jest com React Native Testing Library no aplicativo. Nenhuma dependência nova.

**Armazenamento**: nenhum dado novo. Leitura do PostgreSQL do `org-api` (propriedades, tipos e setores, setores e cargos, cargos) e do `users-api` (vínculo oficial e perfis), cada um no próprio banco (ADR-001).

**Testes**: pytest em `tests/unit`, `tests/contract` e `tests/integration` de cada serviço; Jest no aplicativo; verificação manual dos estados visuais no [guia de validação](quickstart.md) e conferência com o Figma.

**Plataforma alvo**: serviços em contêiner gerenciado (ADR-002); aplicativo Android e iOS.

**Partes afetadas**: `services/org-api`, `services/users-api`, `apps/mobile`, `infra/compose/gateway/nginx.conf`, `docs/04-contratos/openapi/` e, na entrega, `docs/03-modulos/usuarios/features/` e `docs/05-experiencia-do-usuario/especificacoes/` (FR-008 e FR-015).

**Metas de desempenho**: SC-005, valor proposto (T13): opções em até 2 s em 95% das aberturas. Uma chamada do cliente e uma chamada entre serviços por tela; o `org-api` faz quatro consultas simples. Medição no [guia de validação](quickstart.md#7-tempo-de-resposta-sc-005-valor-proposto).

**Restrições**: princípio IV (escopo e travas no servidor, nada de opção fora do alcance); ADR-031 (rota interna só com token de serviço e fora do gateway); ADR-011 (parâmetro desconhecido ou repetido é 400); sem opções guardadas no aparelho quando sem conexão.

**Escala e escopo**: dezenas de propriedades e de setores e centenas de cargos: a estrutura ativa inteira cabe numa resposta sem paginação. Três telas de Usuários e uma lista de Estrutura Organizacional.

## Verificação da constituição

*Conferida antes da pesquisa e de novo depois do desenho (Fase 1). Resultado: passa, sem violação a justificar.*

| Princípio | Resultado | Como |
| --- | --- | --- |
| I. Spec primeiro | Passa | `spec.md` com a passada da DEC-070; este plano, o `tasks.md` e a alteração dos contratos antes do código, na mesma branch |
| II. Contrato primeiro e compatível | Passa | Só acréscimos: 4 operações novas, 12 esquemas novos e o texto de `status` de `listProperties`. `camelCase` (ADR-010), `/api/v1` (ADR-012), 400 estrito (ADR-011), 401/403 (ADR-019). `implementation` já tinha saído do contrato (ADR-037). Enquanto as operações não existirem no serviço, o aplicativo usa o mock no formato do contrato (ADR-021, cenário 3 da história 5) |
| III. Serviços donos dos próprios dados | Passa | O `users-api` lê a estrutura só pela API interna (`getActiveStructureTree`), sem banco alheio e sem dado replicado guardado; nada novo em `packages/` |
| IV. Segurança, autorização e LGPD | Passa | Escopo e travas aplicados no servidor (ADR-007, ADR-030, SPEC-020); a gravação continua conferindo tudo (`inviteUser`, `transferUser`); rota interna com token de serviço (ADR-031) e fora do gateway; nenhuma informação pessoal nova nas respostas; 403 sem detalhe |
| V. Auditoria e observabilidade | Passa | Leituras sem evento de auditoria próprio (nenhuma regra manda auditar a consulta de opções); 401 e 403 seguem a auditoria de acesso negado que já existe (`access_audit.py`); logs JSON com correlação na chamada entre serviços, sem token |
| VI. Testes em camadas | Passa | Unitários (corte da árvore, hierarquia, tradução do filtro), contrato (as 5 operações contra os contratos oficiais), integração (`status=all` e estrutura ativa no PostgreSQL; cliente `users-api` → `org-api`), Jest (telas e mock); cada cenário de aceite com teste no `tasks.md`, e verificação manual só para o visual |
| VII. Telas e estados | Passa, com 2 frames pendentes | Estados dos frames USR 19.01 a 19.19 e PROP 19.01; o campo sem opção e a transferência com escopo `sector` estão decididos (DEC-070 q2) e esperam o frame da UX/UI só para a conferência |
| VIII. Clientes sem regra de negócio | Passa | O aplicativo deixa de montar e cortar opções; só converte o formato e mostra o que vem |
| IX. Simplicidade | Passa | Nenhum serviço, dependência ou cache novo; uma operação interna com quatro consultas; reaproveita `Reach`, o `ServiceTokenProvider` e o circuit breaker que já existem |

## Contratos e decisões do acervo

- **Contratos** (alterados nesta branch; `npx @redocly/cli lint` sem erro nem aviso nos dois, com o `redocly.yaml` da raiz):
  - [Contrato OpenAPI — Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml): `listProperties` ganha no texto o efeito de `status=all` na contagem e a recusa de valor fora do `StatusFilter` ou repetido (continua `AJUSTE_APROVADO` até a entrega); operação interna nova `getActiveStructureTree` (`GET /structure-tree`, `APROVADO_NAO_IMPLEMENTADO`, `x-sura-consumidor: [usuarios]`, token de serviço) e esquemas `ActiveStructureTree`, `ActiveStructureProperty`, `ActiveStructurePropertyType`, `ActiveStructureSector` e `ActiveStructureJobTitle`.
  - [Contrato OpenAPI — Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml): operações novas `getUserFilterOptions` (`GET /users/filter-options`), `getInvitationOptions` (`GET /users/invitation-options`) e `getUserTransferOptions` (`GET /users/{id}/transfer-options`), todas `APROVADO_NAO_IMPLEMENTADO`, e esquemas `StructureOptions`, `FixedOptionFields`, `PropertyOption`, `SectorOption`, `StructureOptionsEnvelope`, `TransferOptions` e `TransferOptionsEnvelope`. As descrições citam a SPEC-015 e a SPEC-018 como consumidoras (C9).
  - **Cabeçalho dos dois arquivos não alterado** (C11): o último PR a receber merge resolve o cabeçalho e a "Origem da alteração". Texto desta spec para quem resolver: "SPEC-019 — Opções de filtro e situação "Todas" vindas do servidor: `status=all` em `listProperties`; operação interna `getActiveStructureTree`; operações `getUserFilterOptions`, `getInvitationOptions` e `getUserTransferOptions` e o esquema comum `StructureOptions` (T12, T13 e C9 do mapa de contrato do G1, DEC-070). Só acréscimos."
  - Na entrega (fase final do `tasks.md`): `x-sura-status` das operações novas e de `listProperties` passa a `IMPLEMENTADO` só se não houver outro ajuste pendente nelas; o texto de `inviteUser` que manda o cliente usar `listJobTitles` com `descendantOf` passa a citar `getInvitationOptions`.
- **ADRs seguidos**: ADR-001, ADR-007, ADR-010, ADR-011, ADR-012, ADR-017, ADR-019, ADR-021, ADR-030, ADR-031, ADR-037 e ADR-048. **Sem ADR novo**: nenhuma decisão é de mão única ([research D12](research.md#d12-teste-de-mão-única)).
- **Decisões citadas**: DEC-012 e DOC-057 q3 (uma situação por vez; "Todas" = `all`), DOC-073 q1 (árvore cortada pelo escopo no servidor), DEC-016 q1 (id inexistente com escopo = 403), DEC-070 q1 a q3 (escopo da história 1; campo sem opção; alerta "Opções indisponíveis"), e as respostas do Tech Lead de 2026-12-09 no mapa de contrato do G1: T12, T13, C1, C9 e C11.

### Decisões aceitas de antemão (modo direto, 2026-12-10)

Todas de mão dupla, com Motivo e Como desfazer no [research.md](research.md):

| Id | Decisão |
| --- | --- |
| D2 | `listProperties` recusa parâmetro de consulta repetido com 400 |
| D7 | Ramo sem opções no alcance fica na árvore com lista vazia (sem poda) |
| D8 | `getUserTransferOptions` repete as recusas de `transferUser` que não dependem do destino; id inexistente com escopo = 403 (DEC-016 q1) |
| D9 | Ajustes atuais do cliente do `org-api` (2 s, 1 retentativa, circuit breaker), 503 sem opções parciais e sem cache |

### Conflitos e riscos com outras specs

| Spec ou PR | Ponto de contato | Risco | Tratamento |
| --- | --- | --- | --- |
| SPEC-006 (#142) e SPEC-007 (#141) | `domain/status_filter.py` (as duas o criam); `status=all` de setores, cargos e relatório | Textual | A 019 cria só o enum com o mesmo nome e valores se chegar antes; quem entrar depois junta as funções ([research D1](research.md#d1-statusall-em-listproperties-e-o-statusfilter)) |
| SPEC-005 (#144) | `listProperties` (filtro `region`), `PropertyListQuery`, `property-list-filters.js` (mantém "Ativas" como padrão) | Textual e de comportamento | Vale "Todas" como padrão (ADR-048); quem entrar depois junta o texto ([research D3](research.md#d3-todas-no-aplicativo-na-lista-de-propriedades)) |
| SPEC-010 (#189) e SPEC-011 (#192) | O arquivo de Estrutura inteiro; a 011 também edita `listProperties` (`collaboratorsCount`) | Textual (C11) | Cada spec altera só as próprias operações |
| SPEC-012 (#193) e PR #204 (ADR-058) | Contrato de Estrutura (histórico) | Textual | Nenhuma operação em comum |
| SPEC-013 (#150) | `transferUser`, `transfer.jsx`, `user-transfer.js`, `users-service.*`; cliente do `users-api` para internas do `org-api` com token (T084 dela) | Alto no aplicativo | As tarefas de aplicativo da história 4 esperam o merge da SPEC-013 e o `git merge` da `dev` ([research D11](research.md#d11-ordem-e-dependências-da-implementação)); mesma constante de destino do token |
| SPEC-015 (#196) | Lista, filtro e convite (USR 15.x); o mapa do G2 (T2 c) previa as opções do filtro vindas da Estrutura | Médio | A 019 é dona das opções (C9); o plano da 015 consome `getUserFilterOptions` e `getInvitationOptions`. Se a 015 entrar antes, as tarefas de tela da 019 se aplicam às telas dela |
| SPEC-016 (#195) | Formulário de vínculo do convite reaproveitado na reativação | Baixo | Pode reaproveitar `getInvitationOptions`; decisão do plano da 016 |
| SPEC-018 (#198) | Destino da transferência em lote | Baixo | Pode reaproveitar `getUserTransferOptions` ou o mesmo corte; decisão do plano da 018 |
| SPEC-014 (#194) e SPEC-017 (#197) | Só o contrato de Usuários | Textual | Cabeçalho pelo C11 |
| SPEC-001 (#191) e SPEC-002 (#190) | Nenhum | — | — |
| PR #205 (ADR-055 a ADR-057) | ADRs de Usuários (CPF mascarado, reativação) | Nenhum | As opções não trazem dado pessoal |

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/019-opcoes-de-filtro-do-servidor/
├── spec.md
├── plan.md                                # este arquivo
├── research.md                            # D1 a D12
├── data-model.md                          # regras de montagem e tradução
├── quickstart.md                          # guia de validação
├── contracts/
│   └── casos-de-teste-das-opcoes.md       # massa e casos; o oficial fica em docs/04-contratos/
├── checklists/requirements.md
└── tasks.md                               # /speckit-tasks
```

### Código-fonte (raiz do repositório)

```text
services/org-api/
├── src/org_api/
│   ├── api/
│   │   ├── internal_auth.py                       # + getActiveStructureTree: {"usuarios"}
│   │   ├── routes/properties.py                   # listProperties: parâmetro repetido (D2)
│   │   ├── routes/structure_tree.py               # novo: GET /api/v1/structure-tree (D4)
│   │   └── schemas/listing.py, property.py        # status: StatusFilter; auxiliar de repetidos
│   ├── application/
│   │   ├── property_service.py                    # status: StatusFilter | None
│   │   └── active_structure_tree_queries.py       # novo: monta as 4 listas (D4)
│   ├── domain/status_filter.py                    # StatusFilter (da SPEC-006; criado aqui se ela não chegou)
│   ├── infrastructure/repositories/               # tradução do StatusFilter (postgres e memória)
│   └── main.py                                    # registra o roteador novo
└── tests/{unit,contract,integration}/

services/users-api/
├── src/users_api/
│   ├── api/routes.py                              # 3 rotas novas, antes de /{id}
│   ├── application/structure_options_queries.py   # novo: alcance + estrutura + corte (D5, D6, D8)
│   ├── application/ports/active_structure.py      # novo: porta da estrutura ativa
│   ├── domain/structure_options.py                # novo: corte da árvore e hierarquia (D6, D7)
│   └── infrastructure/clients/
│       ├── org_api_active_structure.py            # novo: cliente com token de serviço (D4, D9)
│       └── service_token.py                       # + destino estrutura-organizacional
└── tests/{unit,contract,integration}/

apps/mobile/src/
├── features/properties/property-list-filters.js   # "Todas" (D3)
├── services/properties/properties-service.mock.js # status=all no mock
├── services/users/
│   ├── structure-options.js                       # novo: adaptador do contrato (D10)
│   ├── users-service.api.js                       # 1 chamada por tela; sem listAll nas opções
│   └── users-service.mock.js                      # formato do contrato, corte por escopo
├── features/users/components/UserFilterPanel/     # estados USR 19.01 a 19.04
├── features/users/user-transfer.js                # destino vazio, origem "Hoje"
├── app/users/{index,invite}.jsx                   # estados USR 19.01 a 19.07
└── app/users/[id]/transfer.jsx                    # USR 19.08 a 19.19 (espera a SPEC-013)

infra/compose/gateway/nginx.conf                   # + transfer-options na regra de cliente
```

**Decisão de estrutura**: nenhum diretório novo. Arquivos novos só onde há responsabilidade nova: no `org-api`, a rota e a consulta da estrutura ativa; no `users-api`, o domínio do corte, o caso de uso, a porta e o cliente; no aplicativo, o adaptador do formato do contrato.

## Ordem de implementação

1. Contrato (feito nesta branch) e mock do aplicativo no formato do contrato (libera as telas em paralelo).
2. `org-api`: `status=all` (história 1, independente) e `getActiveStructureTree`.
3. `users-api`: domínio do corte, cliente e as três operações.
4. Aplicativo: "Todas"; filtro; convite; transferência (esta depois do merge da SPEC-013).
5. Fechamento: `x-sura-status`, gateway, FEAT-USER-008 e FEAT-USER-012, seção 9 da Especificação de UX/UI de Usuários, conferência com o Figma e medição do SC-005.

## Pendências

- **Frames (DEC-070 q2)**: campo sem opção no alcance e transferência com escopo `sector`. O comportamento entra no código; as duas conferências com o Figma esperam os frames da UX/UI.
- **Nenhum `[NEEDS CLARIFICATION]`** aberto neste plano.
- **Ajustes propostos ao `spec.md`** (para a PO; o `/speckit-analyze` de 2026-12-10 os achou, e nenhum bloqueia a implementação):
  1. FR-015: as operações novas entram como `APROVADO_NAO_IMPLEMENTADO` ("contrato definido, sem implementação", README dos contratos), e não `AJUSTE_APROVADO`, que vale para o que já existe; `listProperties` continua `AJUSTE_APROVADO` até a entrega.
  2. FR-016 e a premissa de dependência: trocar a TASK-DOC-075 e a TASK-USER-035 pela SPEC-020, que já está na `dev` e entregou a regra e a avaliação do escopo (C10 do mapa do G1); as histórias 2 e 4 deixam de estar bloqueadas.
  3. Referências: o contrato de Usuários deixa de estar "ainda sem operações de opções"; citar `getUserFilterOptions`, `getInvitationOptions` e `getUserTransferOptions`, e a SPEC-015 e a SPEC-018 como consumidoras (C9).
  4. `checklists/requirements.md`: retirar "3 em aberto: FR-008, FR-011 e FR-014" e a nota de que precisam de resposta antes do plano; o `spec.md` não tem marcador aberto.

## Acompanhamento de complexidade

Sem violações a justificar.
