# Plano de implementação: Vínculos — setores do tipo, cargos do setor e cargo superior

**Branch da spec**: `docs/SPEC-008-vinculos` | **Data**: 2026-12-04 | **Spec**: [spec.md](spec.md)

**Entrada**: especificação da funcionalidade em `specs/008-vinculos/spec.md`

**Observação**: este arquivo é do Tech Lead (ADR-039, item 4): as decisões técnicas da funcionalidade ficam aqui. Uma dúvida do dev durante a implementação indica que o plano precisa de ajuste.

## Resumo

As telas de Vínculos → Propriedades, Setores e Cargos, entregues pela TASK-ORG-018, passam a seguir a revisão de telas (página REVIEW TELAS do Figma, conferida em 2026-12-04), conforme a sessão de clarificação de 2026-11-27: fonte única VINC 03.x para os setores do tipo (FR-019), "+ Adicionar" que abre o cadastro e volta com o item marcado (FR-018) e os mesmos cadastros da SPEC-006 e da SPEC-007 (FR-020).

A abordagem técnica (detalhada na [pesquisa](research.md)):

- **só o aplicativo muda**: o contrato já tem todas as operações e recusas, e o ajuste do `org-api` nas retiradas (convites que não impedem, `details.effects`, 503) é da SPEC-010 (D1);
- barra de ação fixa com **Cancelar** e **Salvar alterações (N)**, N pela diferença simétrica entre a seleção e a lista carregada (D2), e os rótulos revisados **Sim, descartar**, **Recarregar e revisar**, **Salvar troca** e **Voltar** (D3);
- **Limpar seleção** nos setores do tipo (D4) e "+ Adicionar" no fim da lista do bloco (D5);
- volta do cadastro com o item marcado por um módulo de passagem em memória e o parâmetro `origin=links` (D6);
- tela do cargo superior no desenho do VINC 05.2, com a escolha recusada mantida no campo, e o bloco de perfis preservado (D7);
- bloqueios de retirada sem convites como impedimento, nos textos e no mock, e com **Ver colaboradores** (DOC-066 b8) (D8), e o botão fixo de adicionar nas listas (D9);
- os botões de adicionar cargo de Vínculos com as mesmas permissões do cadastro de cargo (`JOB_TITLE_FORM_PERMISSIONS`, da SPEC-020) (D13);
- registro das decisões na Especificação de UX/UI — Vínculos, na FEAT-ORG-008 e nas Mensagens, nesta branch (D12).

Não há tabela, coluna, migração, serviço, rota, campo de contrato nem dependência nova.

## Contexto técnico

**Linguagem e versão**: JavaScript no aplicativo React Native com Expo SDK 58 (`apps/mobile`).

**Dependências principais**: Expo Router e os componentes de `apps/mobile/src/components/ui/` (`AppModal`, `Button`, `Card`, `InlineAlert`, `InlineNotice`, `SelectField`, `StateCard`, `Pagination`, `SearchFilterBar`); módulos de `features/links/`; Jest com `jest-expo` e React Native Testing Library. Nenhuma dependência nova.

**Armazenamento**: N/A. O item recém-cadastrado passa entre as telas em memória, sem persistência (D6). O rascunho dos cadastros é da SPEC-014.

**Testes**: Jest no aplicativo, no modo de mock, com os casos de [contracts/regras-do-aplicativo.md](contracts/regras-do-aplicativo.md); verificação manual dos detalhes visuais pelo [guia de validação](quickstart.md). Sem testes de backend, porque o backend não muda.

**Plataforma alvo**: aplicativo Android e iOS.

**Partes afetadas**: `apps/mobile` e, na documentação, a [Especificação de UX/UI — Vínculos](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-vinculos.md), a [FEAT-ORG-008 — Vínculos](../../docs/03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md) o [Conteúdo e Mensagens — Vínculos](../../docs/05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-vinculos.md) e a seção 4.5 do [Conteúdo e Mensagens — Estrutura Organizacional](../../docs/05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-estrutura-organizacional.md) (D12).

**Metas de desempenho**: SC-001 (alterar os setores de um tipo em até 1 minuto). Nenhuma requisição nova: a volta do cadastro reaproveita a releitura dos itens ativos que a seleção já faz ao ganhar o foco.

**Restrições**: o aplicativo não decide bloqueio, ciclo nem situação; só apresenta as recusas do servidor (princípio VIII). Nenhuma tela mostra código de permissão nem código interno de cargo (ADR-019, RN-ORG-109 e RN-ORG-110). Sem quantidade de propriedades do tipo (FR-017).

**Escala e escopo**: 6 telas em `app/links/` (2 de Propriedades, 2 de Setores, 2 de Cargos), 2 cadastros (`app/sectors/new.jsx` e `app/job-titles/new.jsx`, só o parâmetro de origem), os módulos de `features/links/`, o mock de setores e 4 documentos do acervo.

## Verificação da constituição

*BLOQUEIO: precisa passar antes da pesquisa da Fase 0. Confira de novo depois do desenho da Fase 1.*

| Princípio | Situação | Como é atendido |
| --- | --- | --- |
| I. Spec primeiro | Passa, com ajustes da spec | `spec.md` esclarecido em 2026-11-27, sem `[NEEDS CLARIFICATION]`; spec e plano nesta branch, antes do código. A pendência 6 corrige no `spec.md` a contradição sobre os textos, antes do `/speckit-implement` da parte afetada |
| II. Contrato primeiro e compatível | Passa | Nenhuma rota, campo ou evento novo ou alterado (D1). As telas usam só operações do contrato oficial. Enquanto a SPEC-010 não entrega o ajuste das retiradas, o aplicativo segue o contrato pelos mocks (ADR-021) |
| III. Serviços donos dos próprios dados | Passa | Nenhum acesso a banco; o aplicativo lê Estrutura Organizacional e Usuários só pelas APIs |
| IV. Segurança, autorização e LGPD | Passa | Sem permissão nova, token ou escopo: `structures.sectors.read`, `structures.propertyTypeSectors.update`, `structures.sectorJobTitles.update`, `structures.jobTitles.read` e `.update`, `structures.sectors.create`; os botões de adicionar cargo passam a exigir as permissões do cadastro de cargo (`JOB_TITLE_FORM_PERMISSIONS`, da SPEC-020: `structures.jobTitles.create`, `users.roles.read` e `users.jobTitleRoles.update`) (D13). Nenhuma das permissões de Vínculos aceita escopo (SPEC-020). O servidor continua quem decide. O item recém-cadastrado em memória é só `{ id, name }` de setor ou cargo, sem dado pessoal |
| V. Auditoria, histórico e observabilidade | Passa | As gravações e a auditoria delas não mudam (ADR-008). Sem log novo no aplicativo |
| VI. Testes em camadas | Passa | Funções puras (contagem de mudanças, textos de bloqueio, passagem do item) em testes unitários do aplicativo; telas no modo de mock com as tabelas de [contracts/regras-do-aplicativo.md](contracts/regras-do-aplicativo.md), cobrindo cada cenário de aceite; verificação manual dos detalhes visuais no [guia de validação](quickstart.md), com o resultado no PR |
| VII. Telas e estados | Passa, com pedidos à UX/UI | Frames e estados na spec, conferidos no Figma em 2026-12-04. Faltam decisões de texto e de layout (pendências 1 a 5); o código usa os rótulos dos cenários da spec e marca `PENDENTE` o que é provisório |
| VIII. Clientes sem regra de negócio | Passa | Bloqueios, ciclo e situação vêm das respostas 409 e 400; o aplicativo só conta mudanças da própria seleção e escolhe textos |
| IX. Simplicidade | Passa | Um módulo novo pequeno (`created-item-handoff.js`) e um de textos movido de `features/properties/` para `features/links/` porque só Vínculos o usa (D8); nenhuma dependência, serviço ou reorganização além disso |

**Depois do desenho da Fase 1**: a verificação continua igual. O desenho não acrescentou nada além do que está acima.

## Contratos e decisões do acervo

- **Contrato**: nenhuma alteração. Operações consumidas do [Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml): `getPropertyTypeSectors`, `replacePropertyTypeSectors`, `listSectors`, `getSectorJobTitles`, `replaceSectorJobTitles`, `listJobTitles` (com `descendantOf`), `getJobTitle` e `updateJobTitleParent`; do contrato de Usuários, `getJobTitleRoles` e `replaceJobTitleRoles`, no bloco de perfis que continua.
- **`x-sura-status`**: sem mudança nesta spec. `replacePropertyTypeSectors` e `replaceSectorJobTitles` continuam `AJUSTE_APROVADO` até a SPEC-010.
- **ADRs vigentes seguidos**: ADR-007, ADR-017, ADR-019, ADR-020, ADR-021 e ADR-030. Não há decisão de mão única nova.
- **Decisões citadas**: sessão de clarificação de 2026-11-27 (FR-018 a FR-020); DOC-071 q1, q2, q4 e q5 (perfis em Vínculos, "Sem cargo superior", "+ Adicionar" abre o cadastro, edição dos setores do tipo em Vínculos); DEC-014 (seletor sem o próprio cargo e os de baixo); DOC-066 a8, a9, a16, a17, b6, b7 e b8 e TASK-DOC-066 (convites não impedem as retiradas; textos e títulos das Mensagens; **Ver colaboradores** nas retiradas bloqueadas); DEC-031 q4 (complemento dos convites sem o aviso a quem convidou, por analogia); SPEC-020 (`JOB_TITLE_FORM_PERMISSIONS`).

### Conflitos com decisões e PRs abertos (AGENTS.md, "Como agir", item 5)

1. **SPEC-006 (PR #142) e SPEC-007, conclusão do cadastro.** As duas mostram a confirmação de três ações ao concluir; esta spec volta à seleção com o item marcado. **Resolução recomendada**: o parâmetro `origin=links` separa os casos (D6); sem ele, vale a confirmação daquelas specs. O segundo PR a receber merge em `app/sectors/new.jsx` e `app/job-titles/new.jsx` mantém os dois caminhos. É a mesma resolução que os planos da SPEC-006 (conflito 4) e da SPEC-007 (conflito 6) já recomendam.
2. **SPEC-007, perfis em Vínculos → Cargos.** O pop-up "Perfis não gravados" da SPEC-007 leva a `app/links/job-titles/[id].jsx`. **Resolução**: o bloco de perfis continua nessa tela (D7), como a SPEC-007 pede.
3. **SPEC-010 (PR #146), retiradas.** Entrega no `org-api` o que esta spec apresenta: é dependência (abaixo). As duas specs mexem nos textos de bloqueio: a SPEC-010 revisa as Mensagens (FR-021 dela) e os frames (FR-020); esta altera o código do aplicativo e o mock (D8). A história 3 da SPEC-010 pede ainda, na confirmação de retirada, a quantidade de convites que serão cancelados e uma confirmação nova para a retirada de cargo do setor, sem frame. **Resolução recomendada**: esta spec entrega os textos de bloqueio do aplicativo e o mock pelo contrato; a confirmação com a quantidade de convites fica com a SPEC-010, depois da consulta prévia da TASK-UX-022, e entra sobre o aviso de alcance e a barra desta spec. Quem escreve o plano da SPEC-010 registra que o aplicativo das retiradas é desta spec.
4. **SPEC-011 (PR #147), quantidade de propriedades do tipo.** A Q1 da SPEC-011 decide se o VINC 03.1 e o VINC 14 mostram a quantidade. **Resolução**: esta spec segue o FR-017 (sem a quantidade); se a SPEC-011 a aprovar, ela a acrescenta no card e no aviso de alcance.
5. **SPEC-020 (já na `dev`), permissão de cadastrar cargo.** A SPEC-020 fez o botão "Cadastrar cargo" de `app/job-titles/index.jsx` exigir `JOB_TITLE_FORM_PERMISSIONS`, mas os botões de adicionar cargo de Vínculos continuam só com `structures.jobTitles.create`. **Resolução**: esta spec os alinha à mesma constante (D13), avaliada sobre as permissões da sessão, e não sobre a lista de `linkPermissionsOf`, que tira as de perfis de quem não tem o papel `admin`, como em `app/job-titles/index.jsx`; e a tabela da seção 4 da Especificação de UX/UI — Vínculos é atualizada (D12).
6. **Mensagens × DOC-066 b8.** A seção 5.1 do Conteúdo e Mensagens — Vínculos e a seção 4.5 de Estrutura Organizacional dão só **Entendi** às retiradas bloqueadas; a DOC-066 b8, de 2026-11-05, acrescenta **Ver colaboradores** a todo bloqueio causado por usuários vinculados. **Resolução**: vale a decisão (D8); as duas seções das Mensagens são alinhadas nesta branch (D12), e o frame, pela UX/UI (pendência 5).
7. **SPEC-005, SPEC-006 e SPEC-007, filtro da lista de usuários pela rota.** **Ver colaboradores** abre `app/users/index.jsx` filtrada por `sectorId` ou `jobTitleId`, a mesma leitura de parâmetro que aquelas specs acrescentam. **Resolução**: a função única combinada no conflito 7 do plano da SPEC-007; o primeiro PR a receber merge a cria com as três chaves, e os seguintes a usam.
8. **Código atual × FR-019.** O aviso de alcance e o bloqueio dos setores do tipo moram em `features/properties/` com comentários do PROP 06.x, que não vale. **Resolução**: saem para `features/links/` (D3 e D8); nenhuma tela de propriedade os usa.

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/008-vinculos/
├── spec.md
├── plan.md                         # Este arquivo
├── research.md                     # Fase 0: decisões técnicas D1 a D13
├── data-model.md                   # Fase 1: dados lidos, recusas e estado das telas
├── quickstart.md                   # Fase 1: guia de validação
├── contracts/
│   └── regras-do-aplicativo.md     # Fase 1: regras das telas com os casos de teste
├── checklists/
│   └── requirements.md
└── tasks.md                        # Fase 2 (/speckit-tasks)
```

### Código-fonte (raiz do repositório)

```text
apps/mobile/src/
├── features/
│   ├── links/
│   │   ├── components/
│   │   │   ├── SelectionActions/index.jsx      # barra fixa, Cancelar de texto, Salvar alterações (N), Recarregar e revisar (D2 e D3)
│   │   │   └── LinkChecklist/index.jsx         # onClear (Limpar seleção) e footer (+ Adicionar) (D4 e D5)
│   │   ├── created-item-handoff.js             # novo: item recém-cadastrado para a seleção (D6)
│   │   ├── link-blocked-removal.js             # movido de features/properties/property-type-sectors-model.js; recebe describeBlockedJobTitles; textos sem convites (D8)
│   │   ├── link-dialogs.js                     # Sim, descartar; aviso de alcance; bloqueios com Ver colaboradores (D3 e D8)
│   │   ├── link-messages.js                    # countSelectionChanges (D2); describeBlockedJobTitles sai para link-blocked-removal.js (D8)
│   │   ├── use-leave-guard.js                  # sem mudança de regra; usa o novo descarte
│   │   └── __tests__/                          # um arquivo por história (link-property-type-sectors, link-sector-job-titles, link-job-title-parent, link-created-item), unitários novos (selection-actions, created-item-handoff, link-blocked-removal); link-model.test.js e link-screens.test.js ajustados
│   └── properties/
│       ├── property-dialogs.js                 # sai typeSectorsReachDialog e sectorRemovalBlockedDialog (D3 e D8)
│       └── property-type-sectors-model.js      # sai para features/links/link-blocked-removal.js (D8)
├── services/
│   ├── sectors/sectors-service.mock.js         # convites não bloqueiam; details.effects; 503 (D8)
│   └── mocks/fixtures/                         # convites sem usuários, 503, conflito e ciclo (D8)
└── app/
    ├── links/
    │   ├── properties/[type].jsx               # barra fixa, alcance, Limpar seleção, + Adicionar, volta com o item (D2 a D6, D8)
    │   ├── sectors/index.jsx                   # Adicionar setor na barra fixa (D9)
    │   ├── sectors/[id].jsx                    # barra fixa, + Adicionar, volta com o item, bloqueio, permissão do + Adicionar cargo (D2, D3, D5, D6, D8 e D13)
    │   ├── job-titles/index.jsx                # Adicionar cargo na barra fixa, com as permissões do cadastro (D9 e D13)
    │   └── job-titles/[id].jsx                 # VINC 05.2, barra fixa, recusa mantida no campo, perfis preservados; permissão do Adicionar cargo (D7 e D13)
    ├── users/index.jsx                         # lê sectorId e jobTitleId da rota, pela função única da SPEC-005 a 007 (D8)
    ├── sectors/new.jsx                         # origin=links: oferece o setor e volta (D6)
    └── job-titles/new.jsx                      # origin=links: oferece o cargo e volta, inclusive após "Perfis não gravados" (D6)

apps/mobile/docs/
├── product-status.md                           # situação de Vínculos
└── testing.md                                  # roteiro manual de Vínculos, se mudar
```

**Decisão de estrutura**: nenhum diretório novo. Um módulo novo (`created-item-handoff.js`) e um movido (`link-blocked-removal.js`, de `features/properties/` para `features/links/`), porque só Vínculos o usa depois do FR-019. O resto muda nos arquivos que já existem.

## Ordem de entrega

Tudo nesta branch e neste PR (ADR-039, item 3):

1. Spec e plano (este commit).
2. Ajustes do `spec.md` da pendência 6, pela PO, antes do `/speckit-implement`.
3. Aplicativo, sobre os mocks (ADR-021):
   1. mock e fixtures (D8), que os testes das telas usam;
   2. funções puras e componentes comuns: `countSelectionChanges`, textos de bloqueio, `created-item-handoff`, `SelectionActions` e `LinkChecklist` (D2 a D6 e D8), e a permissão dos botões de adicionar cargo (D13);
   3. Propriedades — setores do tipo (história 1);
   4. Setores — lista e cargos do setor (história 2);
   5. Cargos — lista e cargo superior (história 3);
   6. cadastros com `origin=links` (história 4).
4. Registro das decisões no acervo (história 5, D12), depois das respostas das pendências 1 a 5.
5. Depois do merge da SPEC-010: roteiro do modo API do [guia de validação](quickstart.md); depois do merge da SPEC-006, da SPEC-007 e da SPEC-014: cenários 1 e 2 da história 4. Resultado na descrição do PR.

## Dependências

- **SPEC-010 (PR #146)**: o ajuste de `replacePropertyTypeSectors` e `replaceSectorJobTitles` no `org-api` (convites não impedem, `details.effects`, 503). Até o merge, os cenários 7 da história 1 e 5 da história 2 são verificados no modo de mock; no modo API, depois (D1).
- **SPEC-006 (PR #142), SPEC-007 e SPEC-014 (PR #149)**: o conteúdo dos cadastros ("Etapa X de 2", barra fixa, perfis no cadastro de cargo, "Rascunho salvo"). Não bloqueiam as histórias 1 a 3 nem os cenários 3 e 4 da história 4 (D11).
- **UX/UI**: as pendências 1 a 5 não bloqueiam a implementação, mas o PR só passa a pronto para revisão com elas respondidas ou com o provisório aceito pela UX/UI.

## Pendências que não bloqueiam o plano

As pendências 1 a 5 são de texto, tela e layout, da UX/UI, e vão juntas para a [aba Decisões do Suricato](https://suricatotask.lovable.app/decisoes), na **DEC-033** ("SPEC-008 (Vínculos) — textos e telas pendentes", criada em 2026-12-04), com as perguntas q1 a q5 na ordem abaixo e a resposta recomendada. A pendência 6 é ajuste do `spec.md`, pela PO. Os comentários `PENDENTE` do código citam "item N" desta lista.

Já decidido e fora desta lista: o "+ Adicionar" abre o cadastro (DOC-071 q4), a edição dos setores do tipo fica em Vínculos → Propriedades (DOC-071 q5), os perfis continuam em Vínculos (DOC-071 q1), "Sem cargo superior" fica (DOC-071 q2), o seletor oculta o próprio cargo e os de baixo (DEC-014) e as retiradas bloqueadas têm **Ver colaboradores** e **Entendi** (DOC-066 b8).

**Textos e telas (UX/UI)**

1. **Rótulos revisados.** Os cenários da spec adotam **Sim, descartar**, **Recarregar e revisar**, **Salvar alterações (N)** e, no VINC 14, **Esta troca vale para todo o tipo** com **Salvar troca** e **Voltar**; o Conteúdo e Mensagens — Vínculos (3.2) e a seção 4.5 de Estrutura Organizacional ainda trazem **Descartar**, **Recarregar**, "Alterar o tipo {tipo}?", **Aplicar a todas** e **Cancelar**. Recomendado: adotar os rótulos dos frames revisados e alinhar as Mensagens nesta branch; no VINC 14, sem a quantidade de propriedades (FR-017), o texto "Os setores marcados passam a valer em todas as propriedades do tipo {tipo}. Setores desmarcados deixam de ser oferecidos nelas." (D3).
2. **Limpar seleção.** Sem frame na família VINC 03.x. Recomendado: botão de texto ao lado do contador "X de Y selecionados", desabilitado com 0 marcados (D4).
3. **Posição do bloco de perfis no VINC 05.2.** A DOC-071 q1 manteve os perfis em Vínculos e pediu o bloco no frame; o VINC 05.2 revisado ainda mostra só a "Árvore de cargos" e um único salvar. Recomendado: o bloco de perfis abaixo da "Árvore de cargos", com **Cancelar** e "Salvar perfil" dentro dele, e a barra fixa só para o cargo superior (D7).
4. **Complemento dos convites nos bloqueios VINC 12.1 e 12.2.** As Mensagens (4.5 de Estrutura Organizacional e 5.1 de Vínculos) dizem "…serão cancelados, e quem enviou cada um será avisado". Recomendado: tirar "e quem enviou cada um será avisado" até o aviso existir (SPEC-028), como na DEC-031 q4 para a inativação de cargo; o trecho volta quando o aviso for entregue (D8).
5. **Ajustes de frame.** Recomendado: VINC 12.1 e 12.2 sem convites como impedimento, com a lista das propriedades (12.1) ou dos cargos com os ocupantes (12.2) e com **Ver colaboradores** e **Entendi** (DOC-066 a16, a17 e b8); VINC 07.3 com o campo de perfis (FR-020); VINC 13.1 com o texto do ciclo da seção 6.2 das Mensagens — Vínculos; VINC 05.2 com o bloco de perfis (item 3). O código segue as Mensagens e as decisões, e não esses frames.

**Ajustes do `spec.md` (PO)**

6. **Contradições, referências e decisões já tomadas.** (a) Feito em 2026-12-04: o FR-016 e o cenário 2 da história 5 deixaram de citar `rascunhos/` e passaram a dizer "alterado no próprio arquivo, nesta branch". (b) A frase final de "Telas e estados" ("onde o frame diverge do texto aprovado, vale o texto aprovado") e o FR-017 ("vale o texto da seção 4.5") contradizem os cenários 3 e 5 da história 1 e o FR-007, que usam os rótulos dos frames: alinhar à resposta do item 1. (c) A premissa sobre os bloqueios cita a TASK-ORG-060 "ainda sem Task de backend": trocar pela SPEC-010. (d) O FR-018 e o FR-019 passam a citar a DOC-071 q4 e q5, além da sessão de clarificação. (e) O cenário 5 da história 2 e o cenário 7 da história 1 passam a citar **Ver colaboradores** (DOC-066 b8).

## Acompanhamento de complexidade

Sem violações a justificar.
