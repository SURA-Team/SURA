# Especificação da funcionalidade: Cargos — lista, cadastro, detalhe e inativação

**Branch da spec**: `docs/SPEC-007-cargos`

**Tarefa no Suricato**: SPEC-007 — Cargos: lista, cadastro, detalhe e inativação

**Criada em**: 2026-11-23

**Entrada**: descrição de quem pediu: "Cargos: lista, cadastro, detalhe e inativação. Use o número 007 e o nome curto `cargos` (pasta specs/007-cargos/). Use como base as Tasks TASK-ORG-041, TASK-ORG-042, TASK-ORG-043, TASK-DOC-070 (docs/09-tasks/), a referência FEAT-ORG-005 e as decisões já registradas no acervo. Descreva só o que ainda falta fazer, sem repetir o que já está entregue."

## Referências do acervo

Esta spec descreve só o que falta levar ao aplicativo e ao serviço para o catálogo de cargos ficar como a revisão de telas e as decisões do acervo pedem. O comportamento de negócio já decidido não é repetido aqui.

- [FEAT-ORG-005 — Catálogo de cargos e colaboradores do cargo](../../docs/03-modulos/estrutura-organizacional/features/feat-org-005-catalogo-de-cargos.md): fluxo, exceções e critérios de aceite do catálogo.
- [Regras de negócio de Estrutura Organizacional](../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md): `RN-ORG-78`, `RN-ORG-81` a `RN-ORG-90`, `RN-ORG-96` a `RN-ORG-100`, `RN-ORG-106` a `RN-ORG-110`, `RN-ORG-165`, `RN-ORG-167` a `RN-ORG-170` e `RN-ORG-201` a `RN-ORG-203`.
- [Especificação de UX/UI — Estrutura Organizacional](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md): seções 4 (padrões comuns) e 7 (Cargos), com os estados de cada tela.
- [Conteúdo e Mensagens — Estrutura Organizacional](../../docs/05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-estrutura-organizacional.md): textos de cadastro (3.3), inativação (6.2) e colaboradores indisponíveis (6.3).
- [ADR-020 — Catálogo de cargos em rota própria](../../docs/02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md) e [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../docs/02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md).
- [Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml): `listJobTitles`, `createJobTitle`, `getJobTitle`, `inactivateJobTitle`, `activateJobTitle` e `listJobTitleHistory`; e o [Contrato OpenAPI de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml), `replaceJobTitleRoles`.
- Tasks substituídas por esta spec (ADR-039): [TASK-ORG-041](../../docs/09-tasks/frontend/task-org-041-atualizar-a-lista-de-cargos.md), [TASK-ORG-042](../../docs/09-tasks/frontend/task-org-042-atualizar-o-cadastro-de-cargo.md), [TASK-ORG-043](../../docs/09-tasks/frontend/task-org-043-atualizar-o-detalhe-e-a-inativacao-do-cargo.md) e [TASK-DOC-070](../../docs/09-tasks/documentacao/task-doc-070-resolver-as-divergencias-das-telas-de-cargos.md).
- Já entregue e fora desta spec: as telas de cargos da [TASK-ORG-013](../../docs/09-tasks/frontend/task-org-013-telas-de-setores-e-cargos.md); a edição de cargo ([TASK-ORG-044](../../docs/09-tasks/frontend/task-org-044-atualizar-a-edicao-de-cargo.md), concluída); a árvore de cargos e o cargo superior, em Vínculos → Cargos ([TASK-ORG-048](../../docs/09-tasks/frontend/task-org-048-atualizar-o-cargo-superior-em-vinculos.md)); o mecanismo de rascunho dos formulários (SPEC-014); os impedimentos e efeitos da inativação no serviço (SPEC-010); o "Histórico recente" do detalhe do cargo (SPEC-012); a reativação de cargo, já entregue pela TASK-ORG-024; e a exclusão de cargo, que o aplicativo não oferece no MVP (decisão de Eduardo Kipper de 2026-10-13, seção 7.5 da especificação de UX/UI).

### Divergências das telas já resolvidas pelo acervo

A TASK-DOC-070 pedia a classificação das divergências entre os frames revisados da página REVIEW TELAS e as fontes aprovadas. O acervo já traz a regra para a maioria delas, e esta spec a adota sem reabrir:

| Divergência do frame | Regra que vale | Fonte |
| --- | --- | --- |
| Setor no cargo (card, cadastro, revisão, confirmação, detalhe) | O cargo não tem setor; os setores o escolhem em Vínculos → Setores | `RN-ORG-107`, `RN-ORG-201`, FEAT-ORG-005, seção 7 da especificação de UX/UI |
| Código `CAR-xxxx` visível | O código não aparece em nenhuma tela | `RN-ORG-88`; decisão de Bianca Volpato de 2026-10-08 |
| Cadastro sem "Perfis do cargo" | O cadastro exige ao menos um perfil, sem o `admin` | `RN-ORG-107`, ADR-030 |
| Conflito de edição (frame de conflito da edição, na REVIEW TELAS) | O cargo não tem controle otimista; o frame não é usado | Decisão do Tech Lead de 2026-10-09 (TASK-DOC-042), seção 7.4 |
| "Ver vínculos" no bloqueio da inativação | O bloqueio oferece **Ver colaboradores**, que abre a tela de usuários filtrada pelo cargo | Decisão do Tech Lead e da UX/UI de 2026-11-03 (TASK-DOC-066) |
| "Transfira os colaboradores" no bloqueio | O bloqueio é só por ocupantes ativos; convites pendentes e cargos inferiores não bloqueiam | Decisões de 2026-10-31, 2026-11-05 e 2026-11-09 (TASK-DOC-066) |

Os frames de lista, cadastro e detalhe da página REVIEW TELAS mostravam setor e código e não mostravam os perfis. Os frames da página "SPEC 007 — CARGOS" (seção "Telas e frames do Figma") já seguem as regras desta tabela; ela fica como registro de onde cada regra vem. Onde um frame diverge da regra acima, vale a regra.

## Clarificações

### Sessão 2026-11-27

- Q: Os dados de colaboradores (indicadores da lista, quantidade por card e seção "Colaboradores vinculados" do detalhe) entram nesta spec? → A: Não. Ficam para a SPEC-011 (Contadores e dados agregados das telas): a lista sai sem indicadores e sem quantidade por card, e o detalhe sai sem a seção de colaboradores.
- Q: O painel "Filtrar cargos" mantém um filtro de setor, e qual? → A: Não. O filtro "Setor" sai do painel, que fica só com a situação; o filtro por tipo de setor (`sectorType`), que o contrato já tem, pode entrar depois em outra spec, se a UX/UI o desenhar.
- Q: A reativação de cargo inativo entra nesta spec? → A: Não. Fica para uma spec própria, depois dos frames da UX/UI; até lá o cargo inativo não tem caminho de volta no aplicativo. *(Substituída pela DEC-030 q1, abaixo.)*

### Decisões de 2026-12-03 ([DEC-030](https://suricatotask.lovable.app/decisoes))

- q1: a reativação de cargo, já entregue pela TASK-ORG-024, é mantida; esta spec não a altera (FR-023).
- q2: o "Histórico recente" do detalhe do cargo fica com a SPEC-012; aqui o detalhe sai com nome, situação, descrição e data da última atualização (FR-013).
- q3: ajustes de texto: SPEC-014 e SPEC-010 no lugar da TASK-ORG-064 e da TASK-ORG-060; `structures.jobTitles.update` no lugar de "Administrador" na inativação (decisão de 2026-10-28, TASK-DOC-051); leitura de perfis entre as permissões do cadastro; e os complementos de convites e de cargos inferiores no bloqueio da inativação.

### Sessão 2026-12-09 ([DEC-055](https://suricatotask.lovable.app/decisoes) e [DEC-056](https://suricatotask.lovable.app/decisoes))

- q1: o card "Perfis do cargo" entra no detalhe do cargo, lido por `getJobTitleRoles` e mostrado só para quem tem `users.roles.read` (como em Vínculos → Cargos, ORG-045 q3). Se o Serviço de Usuários falhar, o resto do detalhe aparece normalmente e o card mostra "Perfis indisponíveis no momento.", no padrão da seção 6.3 das Mensagens (FR-013, FR-014 e SC-006).
- Q: O que o card "Perfis do cargo" mostra num cargo sem nenhum perfil? → A: "Nenhum perfil definido." e, para quem tem `users.jobTitleRoles.update`, o botão **Concluir em Vínculos → Cargos**, como no CARG 07.23; quem não pode editar vê só o aviso (FR-013) (DEC-056 q1, Bee, 2026-12-09)
- Q: O que a lista mostra sem conexão quando nenhum cargo foi carregado ainda? → A: O erro de carregamento do CARG 07.10, com **Tentar novamente**; a faixa de sem conexão do CARG 07.13 fica para quando já há cargos na tela (FR-005) (DEC-056 q2, Bee, 2026-12-09)

### Sessão 2026-12-10 (respostas da UX/UI e [DEC-096](https://suricatotask.lovable.app/decisoes))

Respostas da UX/UI (Bianca Volpato) aos pontos da conferência das telas com os frames CARG 07.01 a 07.43:

- Q: A lista é um card por cargo ou um card único? → A: O card único do CARG 07.01, com uma linha por cargo e divisórias (FR-002).
- Q: No estado vazio, o botão de adicionar continua fixo no rodapé? → A: Sim, também no vazio, como no CARG 07.08 (DEC-096 q1, Bee, 2026-12-10; vale para as listas de propriedades, setores e cargos).
- Q: Sem resultados, a contagem continua? → A: Sim, com zero ("0 cargos"), como no CARG 07.09 (DEC-096 q2, Bee, 2026-12-10).
- Q: Qual o texto do erro de carregamento (CARG 07.10 e 07.33)? → A: O das Mensagens, "Verifique sua conexão e tente novamente.", e não o "Confira sua internet e tente novamente." do frame.
- Q: Na etapa 2 do cadastro, o texto acima do indicador é "cerca de 1 min" ou "última etapa"? → A: "cerca de 1 min", como no frame, nas duas etapas (FR-007).
- Q: Qual texto vale no "Cargo criado sem perfis" (CARG 07.23)? → A: O do frame: "\"{nome}\" foi cadastrado, mas os perfis não foram salvos. Sem perfil, o cargo não pode ser usado em convites.", com **Concluir em Vínculos → Cargos** e **Ver cargo**. A seção 6.3 das Mensagens de Vínculos, que ainda traz o pop-up antigo "Perfis não gravados", será atualizada.
- Q: O resultado do cadastro (CARG 07.18 e 07.23) é pop-up ou card? → A: Card na própria página, no lugar do formulário, como no frame.
- Q: Como aparece "Cargo inativado." (CARG 07.38)? → A: Num toast: a barra escura no rodapé, como no frame.
- Q: As faixas de sem conexão usam o texto único da DEC-031 q3? → A: Não. Cada faixa segue o texto e o comportamento do seu frame (CARG 07.13, 07.26, 07.34 e 07.42); sem **Tentar novamente** quando o frame não o mostra, e o aplicativo tira a faixa sozinho quando a conexão volta e libera o que estava bloqueado. Substitui a DEC-031 q3 (DEC-096 q3, Bee, 2026-12-10).
- Q: Como fica o card "Perfis do cargo" sem nenhum perfil? → A: Como nos frames novos CARG 07.44 (quem pode editar: "Nenhum perfil definido." e **Concluir em Vínculos → Cargos**) e CARG 07.45 (só leitura: só o aviso). O texto "Nenhum perfil definido." deixa de ser provisório (DEC-056 q1).
- Q: O rascunho do cadastro ("Rascunho salvo" e "Continuar de onde parou?", CARG 07.24) entra nesta spec? → A: Não; o rascunho sai desta spec, como na DEC-079 q2 da SPEC-001, e volta quando existir o mecanismo de rascunho (SPEC-014), com o parecer do Jurídico; "Cancelar" sai sem pop-up e sem guardar rascunho. A SPEC-014 não é dependência direta desta spec (Regras para telas do SURA, E2; [DEC-099](https://suricatotask.lovable.app/decisoes) q1 e q2, Bee, 2026-12-10).

## Dependências entre specs

Dependências declaradas neste `spec.md` com specs que ainda não têm merge na `dev`:

- SPEC-010 — Bloqueios de inativação: os impedimentos e os efeitos da inativação no serviço (bloqueio por ocupantes, convites cancelados e cargos inferiores, CARG 07.39) (confirmar na trilha de specs).
- SPEC-008 — Vínculos: o cadastro aberto pelo botão de adicionar de Vínculos → Cargos (FR-012) parte das telas VINC 08.44 e VINC 08.34 (confirmar na trilha de specs).

## Telas e frames do Figma

Frames da página SPEC 007 — CARGOS, seção Mobile, do arquivo WIREFRAME ([página](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3124-4590)), desenhados pela UX/UI em 2026-12-09 no lugar dos frames da página REVIEW TELAS. Os frames trazem os textos e os estados de cada tela; esta spec não copia propriedades visuais. Os números começam com "07" e não se confundem com os frames antigos de sem permissão da REVIEW TELAS. A nota "Propostas da UX/UI nesta página", ao lado dos frames, resume o que eles propõem: lista sem indicadores, controle "Ordenar", perfis do cargo no cadastro, "Cargo criado sem perfis", detalhe sem setor, código, propriedades nem colaboradores, e nenhuma tela de edição nem estado de conflito (FR-021).

| Tela | Frames | Estados que se aplicam | Depende de |
| --- | --- | --- | --- |
| Lista de cargos | [CARG 07.01 · Preenchida](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3124-4593), [CARG 07.02 · Ordenada por data](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3124-4778), [CARG 07.03 · Escolher a ordem](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3124-4909), [CARG 07.04 · Filtros, painel aberto](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3124-5046), [CARG 07.05 · Filtrada (Inativas)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3124-5191), [CARG 07.06 · Leitura sem cadastro](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3124-5297) | Inicial, preenchido, filtrada | — |
| Lista, estados | [CARG 07.07 · Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3124-5456), [CARG 07.08 · Vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3124-5545), [CARG 07.09 · Sem resultados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3124-5610), [CARG 07.10 · Erro ao carregar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3124-5679), [CARG 07.11 · Erro ao carregar mais](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3124-5744), [CARG 07.12 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3124-5869), [CARG 07.13 · Sem conexão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3124-5919) | Carregamento, vazio, sem resultados, erro, sem permissão, offline | — |
| Cadastro | [CARG 07.14 · Dados (inicial)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3124-6036), [CARG 07.15 · Escolher perfis](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3124-6128), [CARG 07.16 · Dados (preenchido)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3124-6225), [CARG 07.17 · Revisão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3124-6324), [CARG 07.18 · Cargo cadastrado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3124-6416) | Inicial, preenchido, sucesso | SPEC-008 (confirmar na trilha) |
| Cadastro, estados | [CARG 07.19 · Campos obrigatórios](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3124-6514), [CARG 07.20 · Enviando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3124-6621), [CARG 07.21 · Nome já usado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3124-6715), [CARG 07.22 · Falha ao salvar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3124-6822), [CARG 07.23 · Perfis não gravados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3124-6914), [CARG 07.25 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3124-6992), [CARG 07.26 · Sem conexão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3124-7002) | Erro de validação, carregamento, erro, indisponível (perfis não gravados), sem permissão, offline | — |
| Detalhe do cargo | [CARG 07.27 · Preenchido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3125-5649), [CARG 07.28 · Sem descrição](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3125-5728), [CARG 07.29 · Cargo inativo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3125-5803), [CARG 07.30 · Só leitura](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3125-5870) | Preenchido, vazio (sem descrição), cargo inativo, só leitura | — |
| Detalhe, estados | [CARG 07.31 · Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3125-5927), [CARG 07.32 · Cargo não encontrado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3125-5973), [CARG 07.33 · Erro ao carregar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3125-6024), [CARG 07.34 · Sem conexão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3125-6081), [CARG 07.35 · Sem permissão para esta ação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3125-6163), [CARG 07.43 · Perfis indisponíveis](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3264-5612), [CARG 07.44 · Cargo sem perfis](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3476-1500), [CARG 07.45 · Cargo sem perfis, só leitura](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3476-1559) | Carregamento, erro, offline, sem permissão, indisponível, vazio (sem perfis) | — |
| Inativar cargo | [CARG 07.36 · Confirmação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3125-6182), [CARG 07.37 · Inativando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3125-6209), [CARG 07.38 · Cargo inativado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3125-6218), [CARG 07.39 · Bloqueio por ocupantes](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3125-6305), [CARG 07.40 · Erro ou serviço indisponível](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3125-6333), [CARG 07.41 · Cargo já inativado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3125-6345), [CARG 07.42 · Sem conexão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3125-6356) | Confirmação, carregamento, sucesso, erro de bloqueio, erro, indisponível, offline | SPEC-010 (confirmar na trilha) |

O aviso 'Rascunho salvo' (SPEC-014) foi ocultado dos frames de entrega desta spec (CARG 07.15 a 07.17, 07.19 a 07.22 e 07.26), conforme as Regras para telas do SURA (E2). Não implementar. O CARG 07.24 ("Continuar de onde parou?") saiu da tabela pelo mesmo motivo; o texto "O rascunho continua salvo…" do CARG 07.26 também não é implementado (ver Clarificações, sessão 2026-12-10).

O cadastro aberto pelo botão de adicionar de Vínculos → Cargos (FR-012) parte das telas da SPEC-008: [VINC 08.44 · Cargos — Lista](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3129-6857) e [VINC 08.34 · Cargos do setor — Voltou do cadastro](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3129-6181), da página SPEC 008 — VÍNCULOS.

Componentes do Design System conforme a seção 10 da especificação de UX/UI (por exemplo, Button, folha inferior, chip de filtro e badge de situação).

> **Divergência com o frame:** a tela segue o frame (item 8 de Spec-Driven Development do `AGENTS.md`). Onde o frame contradiz uma regra, um texto aprovado ou uma decisão registrada, vale o que está na tabela abaixo até a UX/UI ajustar o frame ou o documento de origem.

| Frame | O que o frame mostra | O que a tela faz | Fonte |
| --- | --- | --- | --- |
| CARG 07.01 a 07.06, 07.11 e 07.13 (com o painel CARG 07.03) | Rótulo "Ordenar: Nome" ou "Ordenar: Data", com a seta da direção, que abre a folha "Ordenar cargos", com "Nome" ou "Data de cadastro", "Crescente" ou "Decrescente" e **Aplicar** | O rótulo do frame, "Ordenar: Nome" ou "Ordenar: Data" (conferência com o Figma de 2026-12-11), com o comportamento do controle "Ordenar" da seção 4.4: o toque no rótulo troca o critério e a seta troca a direção, sem a folha "Ordenar cargos", como nas listas de propriedades e de setores | Seção 4.4 da especificação de UX/UI (decisão da TASK-DOC-056) |
| CARG 07.12 | "Peça acesso a um administrador para ver os cargos." | Título, texto e ação da seção 3.1 das Mensagens | Seção 3.1 das Mensagens |
| CARG 07.25 e 07.35 | "Você não tem permissão para cadastrar cargos." e "…para editar ou inativar cargos." | "Seu perfil não permite <ação> cargos. Fale com o administrador do SURA." | Seção 3.1 das Mensagens |
| CARG 07.18 | "\"{nome}\" já pode ser escolhido pelos setores em Vínculos e usado nos convites." | Texto da seção 3.3 das Mensagens; o resumo com perfis e situação e as três ações seguem o frame | Seção 3.3 das Mensagens (texto proposto, a validar pela UX/UI) |
| CARG 07.31 | "Carregando o cargo…" | "Carregando" | Seção 3.2 das Mensagens |
| CARG 07.32 | "Este cargo não existe mais ou o link está errado." | Título, texto e ação da seção 3.2 das Mensagens | Seção 3.2 das Mensagens |
| CARG 07.36 e 07.37 | "Este cargo sai das listas e não pode ser dado a novos colaboradores. O histórico fica guardado." e **Sim, inativar cargo** | Texto e ações da seção 6.2 das Mensagens: **Sim, inativar** e **Manter ativo** | Seção 6.2 das Mensagens; DEC-031 q1 |
| CARG 07.39 | "12 colaboradores ativos têm este cargo. Passe essas pessoas para outro cargo antes de inativar.", com os dois complementos sempre visíveis e sem quantidade | Texto da seção 6.2 das Mensagens; cada complemento só aparece quando há convites pendentes ou cargos inferiores, com a quantidade | Seção 6.2 das Mensagens; DEC-031 q4 |
| CARG 07.29 e 07.38 | Selo "Inativo" com as cores do selo "Ativo" | Selo de situação inativa do Design System, com texto | FR-022 |
| CARG 07.27, 07.28, 07.34 e 07.42 | Card "Inativar cargo" com "O cargo sai das listas e não pode ser dado a novos colaboradores. O histórico fica guardado." | A mensagem da confirmação da seção 6.2 das Mensagens como explicação do efeito | DEC-031 q2 |
| CARG 07.10 e 07.33 | "Confira sua internet e tente novamente." no erro de carregamento | "Verifique sua conexão e tente novamente.", das Mensagens | Seção 4.1 da especificação de UX/UI; resposta da UX/UI de 2026-12-10 |
| CARG 07.23 | Texto "\"{nome}\" foi cadastrado, mas os perfis não foram salvos. Sem perfil, o cargo não pode ser usado em convites." | O texto do frame, e não o pop-up "Perfis não gravados" da seção 6.3 das Mensagens de Vínculos, até a UX/UI atualizar a seção | Resposta da UX/UI de 2026-12-10 |
| CARG 07.24 | Nota "Se você começar do zero, o rascunho é apagado.", sem a ação de começar do zero, e subtítulo "O cargo não tem setor." | Fora desta spec, com o rascunho (DEC-099 q1); quando o rascunho voltar com a SPEC-014, o subtítulo é o das demais etapas do cadastro | SPEC-014; CARG 07.14 |

> **Textos do frame no lugar dos documentos aprovados (conferência com o Figma de 2026-12-11):** a pedido do João, a tela segue o frame em dois pontos em que esta tabela seguia os documentos aprovados (D18 do `research.md`):
>
> - o botão fixo e a ação do estado vazio da lista são **Cadastrar cargo**, sem o ícone "+" (CARG 07.01, 07.05 e 07.07 a 07.11); a seção 7.1 da especificação de UX/UI diz **Adicionar cargo**;
> - o cadastro usa o aviso "Preencha os campos destacados para continuar.", "Informe o nome do cargo." e "Escolha pelo menos um perfil." (CARG 07.19), e o nome já usado mostra só o erro do campo, sem o aviso (CARG 07.21); a seção 3.4 das Mensagens diz "Corrija os campos destacados…", "Campo obrigatório." e "Selecione uma opção válida.". A edição, que não tem frame, usa a mesma mensagem no nome. O aviso no singular, "Preencha o campo destacado para continuar.", quando falta só um campo, não aparece em nenhum frame e segue o plural do frame.
>
> **PENDENTE (UX/UI):** atualizar a seção 7.1 da especificação de UX/UI e a seção 3.4 das Mensagens com esses textos, ou pedir a volta aos textos aprovados; validar o aviso no singular.

No cargo inativo, o CARG 07.29 tira **Editar cargo**, e a tela segue o frame: a situação já não muda pela edição (DOC-070 q5), e o card de ações oferece só **Reativar cargo**. O card "Perfis do cargo" dos frames vale ([DEC-055](https://suricatotask.lovable.app/decisoes) q1, 2026-12-09), com o estado "Perfis indisponíveis no momento." do CARG 07.43 e, no cargo sem nenhum perfil, "Nenhum perfil definido." com **Concluir em Vínculos → Cargos** para quem tem `users.jobTitleRoles.update` ([DEC-056](https://suricatotask.lovable.app/decisoes) q1; CARG 07.44 e 07.45); o ajuste do `plan.md` é do Tech Lead.

> **Pedidos à UX/UI:** atualizar a seção 4.4 se a folha "Ordenar cargos" passar a valer para todas as listas; validar o texto da seção 3.3 das Mensagens com o do CARG 07.18; alinhar ao texto da DEC-031 q2 o card "Inativar cargo", ou propor a troca dessa decisão; atualizar a seção 6.3 das Mensagens de Vínculos com o texto do CARG 07.23; corrigir o selo "Inativo" do CARG 07.29 e 07.38; e incluir no CARG 07.24 a ação de começar do zero.

> **Telas a desenhar:** a confirmação da reativação de cargo (FR-023, seção 6.4 das Mensagens) não tem frame na página da spec. A UX/UI desenha.

## Cenários de usuário e testes *(obrigatório)*

Os frames de cada tela estão na seção "Telas e frames do Figma", acima, e onde um frame diverge de uma regra vale a tabela de divergências dessa seção. O cargo é sempre tratado como `jobTitle`, nunca como `role` (ADR-020).

### História de usuário 1 - Consultar o catálogo de cargos (Prioridade: P1)

O colaborador com permissão de leitura de cargos abre "Cargos" e vê o catálogo ordenado por nome, num card único com uma linha por cargo (nome e situação). Pode buscar por trecho do nome, filtrar pela situação e carregar mais itens.

**Por que esta prioridade**: é a porta de entrada do catálogo e a única história que só lê; entrega valor sozinha, mesmo sem o cadastro.

**Teste independente**: com cargos de teste em situações diferentes, abrir a lista, buscar, filtrar e carregar mais, sem cadastrar nem inativar nada.

**Estados da tela:**

| Estado | Comportamento |
| --- | --- |
| Inicial / preenchido | "Cargos cadastrados" com "N cargos", "Ordenar", o card com as linhas dos cargos, "Mostrando X de Y cargos" com "Mostrar mais" e botão fixo **Cadastrar cargo** (CARG 07.01; ordenada por data, CARG 07.02). Quem só lê não vê o botão fixo (CARG 07.06). Situação padrão "Todas" (`RN-ORG-170`); ordenação por nome, de A a Z |
| Carregamento | Esqueleto da lista com "Carregando cargos…" (CARG 07.07); o início do carregamento é anunciado a tecnologias assistivas |
| Vazio | "Nenhum cargo cadastrado ainda", com **Cadastrar cargo** no bloco e no botão fixo (CARG 07.08; DEC-096 q1) |
| Sem resultados | Busca ou filtros sem retorno, com a contagem "0 cargos" e **Limpar busca** (CARG 07.09; DEC-096 q2) |
| Filtrada | Painel "Filtrar cargos" com a situação e "Ver N cargos" (CARG 07.04); com o filtro aplicado, "Filtros (1)", o chip do filtro e **Limpar filtros**, que volta à lista completa (CARG 07.05) |
| Erro | Falha de carregamento, com **Tentar novamente** (CARG 07.10). Falha só de "Mostrar mais": aviso "Não foi possível carregar mais itens." com **Tentar novamente** abaixo do botão, sem perder o que já foi carregado (CARG 07.11) |
| Sem permissão | Aviso com **Voltar ao início** (CARG 07.12), sem busca, filtros nem botão fixo |
| Indisponível | Não se aplica: a lista não depende do Serviço de Usuários |
| Offline | Com cargos já na tela: faixa "Sem internet. Sua busca continua aqui.", com **Tentar novamente** (DEC-096 q3); a busca digitada e a lista já carregada continuam na tela, e **Cadastrar cargo** fica desabilitado (CARG 07.13). Sem nenhum cargo carregado: o erro de carregamento, com **Tentar novamente** (CARG 07.10; DEC-056 q2) |
| Confirmação e sucesso | Não se aplicam a esta tela |

**Cenários de aceite**:

1. **Dado** um colaborador com `structures.jobTitles.read`, **quando** abre "Cargos", **então** vê os cargos ordenados por nome, de A a Z, com situação "Todas", nenhum card mostra o código interno do cargo e nenhum card mostra setor.
2. **Dado** mais cargos do que cabem na primeira página, **quando** toca em "Mostrar mais", **então** a contagem "Mostrando X de Y cargos" cresce e os itens anteriores permanecem.
3. **Dado** o painel "Filtrar cargos", **quando** escolhe "Ativas" ou "Inativas" e toca em "Ver N cargos", **então** a lista mostra só aquela situação, com os filtros visíveis e **Limpar filtros** volta à lista completa.
4. **Dado** uma busca sem correspondência, **quando** a lista carrega, **então** aparece o estado "sem resultados" com **Limpar busca**.
5. **Dado** que a lista falha ao carregar, **quando** o colaborador toca em **Tentar novamente**, **então** a lista é pedida de novo.
6. **Dado** um colaborador sem `structures.jobTitles.read`, **quando** abre "Cargos", **então** vê o aviso "sem permissão" com **Voltar ao início**.
7. **Dado** a lista de cargos, **quando** carrega, **então** nenhum card mostra a quantidade de colaboradores e a tela não mostra indicadores (esses dados ficam para a SPEC-011).
8. **Dado** que não há conexão, **quando** a lista falha sem nenhum cargo carregado, **então** aparece o erro de carregamento com **Tentar novamente** (CARG 07.10); **quando** a falha vem com cargos já na tela, **então** aparece a faixa de sem conexão e os cargos e a busca continuam na tela (CARG 07.13) (DEC-056 q2).

---

### História de usuário 2 - Cadastrar um cargo (Prioridade: P1)

O colaborador com permissão de cadastro (RH e Administrador) toca em **Cadastrar cargo**, informa o nome, escolhe ao menos um perfil, informa a descrição se quiser, revisa e cadastra. O cargo nasce ativo, sem setor, e o código é gerado pelo sistema e não aparece.

**Por que esta prioridade**: sem cadastro, o catálogo não cresce; é a ação que mais gera valor depois da consulta.

**Teste independente**: cadastrar um cargo novo e vê-lo na lista, ativo e com os perfis gravados, sem usar detalhe nem inativação.

**Estados da tela:**

| Estado | Comportamento |
| --- | --- |
| Inicial | Etapa 1 de 2 (Dados) com "Etapa X de 2" à esquerda e "cerca de 1 min" à direita, sobre uma barra por etapa (seção 4.5; CARG 07.14); campos Nome, Perfis do cargo e Descrição (CARG 07.14). "Perfis do cargo" abre a folha "Perfis do cargo", de seleção múltipla, sem o perfil Administrador e com **Confirmar (N)** (CARG 07.15); os perfis escolhidos aparecem em chips no campo (CARG 07.16). |
| Preenchido | Etapa 2 (Revisão): nome e perfis no mesmo card, situação "Ativo" e descrição; **Voltar** e **Cadastrar cargo** (CARG 07.17) |
| Erro de validação | Nome vazio ou nenhum perfil escolhido: aviso acima dos campos e campo em destaque com a mensagem associada a ele (CARG 07.19, com os textos da seção 3.4 das Mensagens); o cadastro não avança |
| Carregamento / envio | Botão com "Enviando…", **Voltar** desabilitado e sem toque duplo (CARG 07.20) |
| Erro | Nome já usado: "Já existe um cargo com este nome no SURA." no campo Nome, na etapa de dados (CARG 07.21). Falha genérica: aviso "Não foi possível salvar. Tente novamente." na revisão, com **Cadastrar cargo** disponível para tentar de novo (CARG 07.22). Cargo criado e perfis não gravados: card "Cargo criado sem perfis" na própria página, com o texto do frame, **Concluir em Vínculos → Cargos** e **Ver cargo** (CARG 07.23) |
| Sucesso | Card "Cargo cadastrado" na própria página, no lugar do formulário, com o resumo (perfis e situação), **Ver cargo**, **Voltar à lista** e **Cadastrar outro cargo**, com o texto da seção 3.3 das Mensagens, sem setor e sem código (CARG 07.18) |
| Sem permissão | Pop-up "Sem permissão para esta ação" com **Entendi** (CARG 07.25); a ação não é oferecida a quem não tem `structures.jobTitles.create` |
| Indisponível | Serviço de Usuários fora do ar: o cargo pode ser criado, mas os perfis não são gravados (CARG 07.23); nada é perdido do que foi preenchido |
| Offline | Faixa de sem internet do CARG 07.26, sem a frase "O rascunho continua salvo", que não é implementada (Clarificações, sessão 2026-12-10), sem **Tentar novamente** e com **Cadastrar cargo** desabilitado; quando a conexão volta, a faixa sai sozinha e o botão volta, sem reenviar (DEC-096 q3) |
| Confirmação | Cancelar sai do cadastro sem pop-up de descarte e sem guardar rascunho (DEC-099 q2) |
| Vazio | Não se aplica |

**Cenários de aceite**:

1. **Dado** o cadastro na etapa de dados, **quando** o colaborador não informa o nome, **então** o campo é indicado como obrigatório e o cadastro não avança.
2. **Dado** o cadastro na etapa de dados, **quando** não escolhe nenhum perfil, **então** não é possível concluir e o perfil `admin` não é oferecido.
3. **Dado** nome, perfil e descrição válidos, **quando** confirma em **Cadastrar cargo**, **então** o botão mostra "Enviando…", o cargo é criado ativo, os perfis são gravados e aparece "Cargo cadastrado" com as três ações, sem setor e sem código.
4. **Dado** um nome já usado por outro cargo, **quando** confirma, **então** o cadastro é recusado com a mensagem de duplicidade no campo Nome.
5. **Dado** que a gravação dos perfis falha depois de criado o cargo, **quando** a resposta chega, **então** a tela avisa e oferece concluir em Vínculos → Cargos.
6. *(Saiu desta spec: o rascunho do cadastro e o "Continuar de onde parou?" voltam quando existir o mecanismo de rascunho da SPEC-014. Ver Clarificações, sessão 2026-12-10.)*
7. **Dado** um colaborador sem `structures.jobTitles.create`, **quando** abre a lista, **então** não vê **Cadastrar cargo**; se chegar ao cadastro, vê o aviso de sem permissão.
8. **Dado** o cadastro aberto pelo botão de adicionar de Vínculos → Cargos, **quando** o colaborador o conclui, **então** é o mesmo cadastro da tela de cargos, sem setor.

---

### História de usuário 3 - Ver o detalhe do cargo (Prioridade: P2)

O colaborador abre um cargo e vê nome, situação, descrição ("Sobre o cargo"), data da última atualização e, com permissão de ler perfis, os perfis do cargo (DEC-055 q1). Ações de **Editar cargo** e **Inativar cargo** e, no cargo inativo, **Reativar cargo**, já entregue (FR-023), só para quem tem permissão. O "Histórico recente" do detalhe é da SPEC-012 (DEC-030 q2).

**Por que esta prioridade**: a consulta do detalhe é pré-requisito da inativação e da leitura do histórico, mas o catálogo e o cadastro já entregam valor sem ela.

**Teste independente**: abrir o detalhe de um cargo ativo e de um inativo, com e sem descrição, com e sem `users.roles.read`.

**Estados da tela:**

| Estado | Comportamento |
| --- | --- |
| Carregamento | Esqueleto do detalhe com o texto de carregamento da seção 3.2 das Mensagens (CARG 07.31) |
| Preenchido | Nome, situação, data da última atualização (`RN-ORG-165`), "Sobre o cargo", o card "Perfis do cargo" com os perfis em chips, só para quem tem `users.roles.read` (DEC-055 q1), e o card de ações com a explicação do efeito (DEC-031 q2): no cargo ativo, "Inativar cargo" e **Editar cargo** na barra fixa (CARG 07.27); no cargo inativo, só "Reativar cargo", sem **Editar cargo** (CARG 07.29). O "Histórico recente" (seção 4.6) é da SPEC-012 |
| Vazio | Cargo sem descrição: "Sobre o cargo" mostra "Nenhuma descrição informada." (CARG 07.28). Cargo sem nenhum perfil: o card "Perfis do cargo" mostra "Nenhum perfil definido." e, para quem tem `users.jobTitleRoles.update`, **Concluir em Vínculos → Cargos** (CARG 07.44); quem não pode editar vê só o aviso (CARG 07.45; DEC-056 q1) |
| Erro | Cargo inexistente (`JOB_TITLE_NOT_FOUND`): texto da seção 3.2 das Mensagens e **Voltar à lista** (CARG 07.32); falha de carregamento: "Não foi possível carregar o cargo" com **Tentar novamente** (CARG 07.33) |
| Indisponível | Serviço de Usuários fora do ar: o resto do detalhe aparece normalmente, e o card "Perfis do cargo" mostra "Perfis indisponíveis no momento." (CARG 07.43; DEC-055 q1) |
| Sem permissão | Sem `structures.jobTitles.read`, o aviso de sem permissão. Quem só lê vê o detalhe sem o card de ações e sem a barra fixa (CARG 07.30); se uma ação for recusada por falta de permissão, o pop-up "Sem permissão para esta ação" com **Entendi** (CARG 07.35) |
| Offline | Com o cargo já carregado, faixa "Sem internet. Você está vendo os últimos dados carregados.", com **Tentar novamente**, e os dados na tela (CARG 07.34; DEC-096 q3); sem dados carregados, o erro de carregamento |
| Inicial, sucesso e confirmação | Não se aplicam (a confirmação está na história 4) |

**Cenários de aceite**:

1. **Dado** um cargo ativo, **quando** o colaborador abre o detalhe, **então** vê nome, situação, descrição e data da última atualização, sem setor e sem código.
2. **Dado** o detalhe de um cargo, **quando** abre, **então** não mostra a seção de colaboradores vinculados (ela fica para a SPEC-011).
3. **Dado** um cargo inativo, **quando** o detalhe abre, **então** a situação aparece como inativa, **Inativar cargo** e **Editar cargo** não são oferecidos e **Reativar cargo** é oferecido a quem tem `structures.jobTitles.update` (FR-023).
4. **Dado** um colaborador sem permissão de edição, **quando** abre o detalhe, **então** **Editar cargo** não é oferecido.
5. **Dado** um cargo com perfis e um colaborador com `users.roles.read`, **quando** abre o detalhe, **então** vê o card "Perfis do cargo" com os perfis do cargo; sem `users.roles.read`, o card não aparece e o resto do detalhe abre normalmente.
6. **Dado** o Serviço de Usuários fora do ar, **quando** o colaborador abre o detalhe, **então** nome, situação, descrição e data aparecem normalmente e o card "Perfis do cargo" mostra "Perfis indisponíveis no momento.".
7. **Dado** um cargo sem nenhum perfil e um colaborador com `users.roles.read`, **quando** abre o detalhe, **então** o card "Perfis do cargo" mostra "Nenhum perfil definido." e, se ele tem `users.jobTitleRoles.update`, **Concluir em Vínculos → Cargos**; sem essa permissão, só o aviso (DEC-056 q1).

---

### História de usuário 4 - Inativar um cargo (Prioridade: P2)

Quem tem `structures.jobTitles.update` inativa um cargo que saiu de uso. O aplicativo pede confirmação. Com ocupantes ativos, a inativação é bloqueada e informa a quantidade. Sem ocupantes, é concluída, os convites pendentes são cancelados e cada cargo diretamente abaixo passa a ter como superior o cargo superior do inativado.

**Por que esta prioridade**: tira o cargo de uso sem apagá-lo, mas depende do detalhe e é menos frequente que consultar e cadastrar.

**Teste independente**: inativar um cargo sem ocupantes e tentar inativar um com ocupantes ativos.

**Estados da tela:**

| Estado | Comportamento |
| --- | --- |
| Confirmação | Pop-up "Inativar cargo?" / "Este cargo deixa de aparecer nas listas e não pode ser atribuído a novos colaboradores. O histórico é mantido.", com a caixa "Histórico mantido · dá para reativar depois", **Sim, inativar** e **Manter ativo** (CARG 07.36; texto da seção 6.2 das Mensagens) |
| Carregamento | Ícone de carregamento, botão "Inativando…" e **Manter ativo** desabilitados, sem toque duplo (CARG 07.37) |
| Sucesso | Toast "Cargo inativado." no rodapé (seção 3.3 das Mensagens; CARG 07.38); o detalhe passa a mostrar a situação inativa e o card "Reativar cargo" (CARG 07.38) |
| Erro de bloqueio | `JOB_TITLE_HAS_LINKED_USERS`: pop-up "Não é possível inativar", com a quantidade de ocupantes informada pelo serviço e os complementos de convites pendentes e de cargos inferiores da seção 6.2 das Mensagens (DEC-031 q4), **Ver colaboradores** (abre a tela de usuários filtrada pelo cargo) e **Entendi** (CARG 07.39) |
| Erro | Falha genérica ou Serviço de Usuários indisponível (HTTP 503): pop-up "Não foi possível salvar" / "Não foi possível salvar. Tente novamente. Nada foi alterado e o cargo continua ativo.", com **Tentar novamente** e **Fechar** (CARG 07.40). Cargo já inativado por outra pessoa (`JOB_TITLE_ALREADY_INACTIVE`, desenho provisório do contrato): pop-up "Este cargo já foi inativado", com **Ver situação atual**, que recarrega o detalhe (CARG 07.41) |
| Sem permissão | Só quem tem `structures.jobTitles.update` inativa (decisão de 2026-10-28, TASK-DOC-051); quem não tem a permissão vê o pop-up de CARG 07.35 |
| Offline | Faixa "Sem internet. Não foi possível inativar e nada foi alterado.", com **Tentar novamente**, que reabre a confirmação; nada é alterado, e o detalhe continua com a situação ativa (CARG 07.42; DEC-096 q3) |
| Inicial, vazio e preenchido | Não se aplicam |

**Cenários de aceite**:

1. **Dado** um cargo ativo sem ocupantes, **quando** quem tem `structures.jobTitles.update` toca em **Inativar cargo** e confirma, **então** o cargo fica inativo e deixa de ser oferecido em novos vínculos.
2. **Dado** um cargo com ocupantes ativos, **quando** confirma a inativação, **então** a inativação é recusada com a quantidade de ocupantes e **Ver colaboradores** abre a tela de usuários filtrada pelo cargo.
3. **Dado** um cargo com convites pendentes e sem ocupantes, **quando** é inativado, **então** a inativação é concluída e os convites passam a cancelados.
4. **Dado** um cargo com cargos inferiores ativos e sem ocupantes, **quando** é inativado, **então** é concluída e cada cargo diretamente abaixo passa a ter como superior o cargo superior do inativado (ou o topo, se o inativado estava no topo).
5. **Dado** a confirmação aberta, **quando** o colaborador toca em **Manter ativo**, **então** nada é alterado.
6. **Dado** um colaborador sem permissão de inativar, **quando** abre o detalhe, **então** a ação não é oferecida.

---

### Casos de borda

- Nome do cargo com espaços nas pontas ou só com espaços: tratado como vazio; unicidade conferida sem diferenciar maiúsculas de minúsculas (`RN-ORG-78`, `RN-ORG-81`).
- Nome muito longo, ou emoji e caracteres não latinos no nome e na descrição: o card e o detalhe não quebram o layout.
- Dois colaboradores cadastrando o mesmo nome ao mesmo tempo: o segundo recebe a mensagem de duplicidade; nunca existem dois cargos com o mesmo nome.
- Conexão perdida entre a criação do cargo e a gravação dos perfis: o cargo existe sem perfil, não recebe convite e a tela oferece concluir em Vínculos → Cargos.
- Cargo inativado por outra pessoa enquanto o detalhe está aberto: a confirmação mostra "Este cargo já foi inativado" e **Ver situação atual** recarrega o detalhe, sem erro confuso (CARG 07.41).
- Cargo que ganha ocupantes entre a abertura da confirmação e o envio: a recusa do serviço manda, e o bloqueio mostra a quantidade atual.
- Lista com muitos cargos: "Mostrar mais" não duplica itens se a lista mudar entre as páginas.

## Requisitos *(obrigatório)*

### Requisitos funcionais

**Lista**

- **FR-001**: O aplicativo DEVE listar os cargos do catálogo, abrindo ordenados por nome, de A a Z, paginados por "Mostrar mais", com "N cargos" e o controle "Ordenar" acima da lista, "Mostrando X de Y cargos" e o botão fixo **Cadastrar cargo** para quem pode cadastrar (ADR-020, seção 4.4 da especificação de UX/UI; nome do CARG 07.01, D18). O controle "Ordenar" troca o critério entre "Nome" e "Data" (`sortBy` com `name` ou `createdAt`) e a direção pela seta (`sortOrder`), e a ordem escolhida não é guardada (decisão da TASK-DOC-056; conferência com o Figma de 2026-12-07).
- **FR-002**: A lista DEVE mostrar os cargos num card único, com uma linha por cargo (CARG 07.01), e cada linha DEVE mostrar nome e situação, e NÃO DEVE mostrar setor, código do cargo (`RN-ORG-88`, `RN-ORG-201`) nem quantidade de colaboradores (FR-004).
- **FR-003**: A lista DEVE oferecer busca por trecho do nome, sem diferenciar maiúsculas de minúsculas, e o filtro de situação "Todas" (padrão), "Ativas" e "Inativas" (`RN-ORG-167` a `RN-ORG-170`), com **Limpar** e **Limpar filtros**.
- **FR-004**: A lista NÃO DEVE mostrar indicadores nem a quantidade de colaboradores por card, e o detalhe NÃO DEVE mostrar a seção "Colaboradores vinculados". Esses dados ficam para a SPEC-011 (Contadores e dados agregados das telas), onde a PO decide quais contadores entram no MVP (sessão de clarificação de 2026-11-27).
- **FR-005**: A lista DEVE ter os estados carregando, vazio, sem resultados, erro de carregamento, sem permissão, filtrada e offline, com as ações descritas na história 1. Sem conexão e sem nenhum cargo carregado, DEVE mostrar o erro de carregamento (CARG 07.10); a faixa de sem conexão (CARG 07.13) só aparece com cargos já na tela (DEC-056 q2).
- **FR-006**: O painel "Filtrar cargos" DEVE ter só o filtro de situação (Todas, Ativas e Inativas) e NÃO DEVE ter filtro de setor, porque o cargo não tem setor (`RN-ORG-201`), como no frame CARG 07.04 (sessão de clarificação de 2026-11-27).

**Cadastro**

- **FR-007**: O cadastro DEVE ter duas etapas (Dados e Revisão), com "Etapa X de 2 · cerca de 1 min", etapa concluída marcada e a barra de ação fixa (**Cancelar**/**Voltar** e **Continuar: Revisão**/**Cadastrar cargo**).
- **FR-008**: A etapa de dados DEVE pedir o nome (obrigatório e único em todo o SURA), ao menos um perfil do cargo, sem o `admin`, e a descrição (opcional). NÃO DEVE pedir setor (`RN-ORG-78`, `RN-ORG-81`, `RN-ORG-107`, `RN-ORG-108`, `RN-ORG-201`, ADR-030).
- **FR-009**: O cargo DEVE nascer ativo, com código gerado pelo sistema, único e nunca reutilizado, que não aparece em nenhuma tela (`RN-ORG-106`, `RN-ORG-109`, `RN-ORG-110`).
- **FR-010**: O cadastro DEVE gravar em duas etapas, criando o cargo e depois seus perfis; se os perfis falharem, DEVE avisar e oferecer concluir em Vínculos → Cargos, e o cargo sem perfil NÃO DEVE receber convite (ADR-030).
- **FR-011**: O cadastro DEVE tratar erro de validação, envio em andamento, nome duplicado (`JOB_TITLE_ALREADY_EXISTS`), concluído (com **Ver cargo**, **Voltar à lista** e **Cadastrar outro cargo**) e sem permissão, com os textos das Mensagens e o texto proposto da seção 3.3, que não cita setor.
- **FR-012**: O cadastro aberto pelos botões de adicionar de Vínculos DEVE ser o mesmo do catálogo de cargos.

**Detalhe**

- **FR-013**: O detalhe DEVE mostrar nome, situação, descrição, data da última atualização e, para quem tem `users.roles.read`, os perfis do cargo (`getJobTitleRoles`, DEC-055 q1); no cargo sem nenhum perfil, o card mostra "Nenhum perfil definido." e, para quem tem `users.jobTitleRoles.update`, **Concluir em Vínculos → Cargos** (DEC-056 q1). NÃO DEVE mostrar setor, código nem "Propriedades" do cargo. O "Histórico recente" (`listJobTitleHistory`, seção 4.6) é entregue pela SPEC-012 (DEC-030 q2).
- **FR-014**: O detalhe DEVE abrir mesmo com o Serviço de Usuários fora do ar: só o card "Perfis do cargo" depende dele e, na falha, mostra "Perfis indisponíveis no momento." (DEC-055 q1). A lista dos colaboradores que ocupam o cargo fica para a SPEC-011 (FR-004).

**Inativação**

- **FR-015**: A inativação DEVE ser ação de quem tem `structures.jobTitles.update` (decisão de 2026-10-28, TASK-DOC-051), com confirmação (**Sim, inativar** / **Manter ativo**) e o toast "Cargo inativado." no sucesso (CARG 07.38).
- **FR-016**: A inativação DEVE ser recusada com ocupantes ativos (`JOB_TITLE_HAS_LINKED_USERS`), informando a quantidade, com **Ver colaboradores**, que abre a tela de usuários filtrada pelo cargo, e **Entendi**. Convites pendentes e cargos inferiores ativos NÃO DEVEM bloquear (decisões do Tech Lead de 2026-10-30, 2026-10-31, 2026-11-05 e 2026-11-09; FEAT-ORG-005).
- **FR-017**: Quando concluída, a inativação DEVE cancelar os convites pendentes do cargo e DEVE passar cada cargo diretamente abaixo a ter como superior o cargo superior do inativado, ou ao topo (ADR-030). A notificação a quem enviou o convite segue o mecanismo de notificações, ainda não documentado (pendência da FEAT-ORG-005).
- **FR-018**: O cargo inativo NÃO DEVE ser oferecido em novos vínculos e DEVE continuar no histórico (`RN-ORG-98`).
- **FR-019**: O aplicativo NÃO DEVE oferecer exclusão de cargo no MVP.

**Transversais**

- **FR-020**: Toda ação DEVE respeitar a permissão: leitura (`structures.jobTitles.read` e, para os perfis no detalhe, `users.roles.read`, DEC-055 q1), cadastro (`structures.jobTitles.create` e, para os perfis, `users.roles.read` e `users.jobTitleRoles.update`, conforme a SPEC-020), edição e inativação (`structures.jobTitles.update`); ação sem permissão NÃO DEVE ser oferecida (seção 8 da especificação de UX/UI).
- **FR-021**: A edição do cargo NÃO DEVE ter estado de conflito de edição, porque o cargo não tem controle otimista.
- **FR-022**: A situação do cargo NÃO DEVE ser comunicada só por cor (o badge sempre tem texto), as mensagens de validação DEVEM estar associadas ao campo e os pop-ups DEVEM receber e devolver o foco (seção 9 da especificação de UX/UI). O layout DEVE ser responsivo (decisão de 2026-10-08).
- **FR-023**: Esta spec não altera a reativação de cargo, já entregue pela TASK-ORG-024 (seção 7.6 da especificação de UX/UI e `RN-ORG-83`). No detalhe, **Reativar cargo** fica no card de ações do cargo inativo, com o texto do frame (CARG 07.29; DEC-030 q1); a confirmação da reativação ainda não tem frame e segue a seção 6.4 das Mensagens.

### Entidades principais

- **Cargo (`jobTitle`)**: função do catálogo da Rede Andrade, com nome único em todo o SURA, descrição opcional, situação (ativo ou inativo), código interno não exibido e cargo superior na árvore de cargos. Não tem setor: os setores o escolhem em Vínculos → Setores.
- **Perfis do cargo**: perfis de autorização (`role`) associados ao cargo, mantidos no Serviço de Usuários; todo cargo ativo tem ao menos um, e o `admin` nunca é oferecido (ADR-030).
- **Ocupante**: colaborador com o cargo, informado pelo Serviço de Usuários; só ocupantes ativos bloqueiam a inativação.
- **Convite pendente**: convite a um colaborador para o cargo; cancelado automaticamente na inativação.
- **Histórico do cargo**: alterações do cargo mostradas no detalhe, separadas da auditoria (ADR-029).

## Critérios de sucesso *(obrigatório)*

### Resultados mensuráveis

- **SC-001**: Um colaborador com permissão cadastra um cargo válido, do toque em **Cadastrar cargo** na lista até a confirmação, em menos de 1 minuto.
- **SC-002**: Em 100% dos cargos cadastrados, o cargo nasce ativo, sem setor e com ao menos um perfil gravado ou o aviso de conclusão em Vínculos → Cargos.
- **SC-003**: Nenhuma tela de cargos (lista, cadastro, detalhe, inativação) exibe o código interno do cargo nem um setor do cargo, em nenhum estado.
- **SC-004**: Em 100% das tentativas de inativar cargo com ocupantes ativos, a inativação é bloqueada e a quantidade informada coincide com a dos ocupantes ativos.
- **SC-005**: Cada estado listado nas histórias (carregando, vazio, sem resultados, erro, sem permissão, indisponível e offline, quando se aplicam) é alcançável e tem verificação, e cada frame citado corresponde a um estado desta spec.
- **SC-006**: A lista e o detalhe abrem sem depender do Serviço de Usuários, que só é usado para gravar os perfis no cadastro, para mostrar os perfis no detalhe (com o card de indisponível na falha, DEC-055 q1) e para a quantidade de ocupantes no bloqueio da inativação.
- **SC-007**: Um colaborador sem permissão não consegue disparar nenhuma ação de cadastro ou de inativação.

## Premissas

- O contrato atual cobre `listJobTitles` (busca, situação, ordenação e paginação), `createJobTitle`, `getJobTitle`, `inactivateJobTitle` e `listJobTitleHistory`, e o Serviço de Usuários, `replaceJobTitleRoles`; o que faltar entra no contrato no PR do plano, antes da implementação (constituição, princípio II).
- A TASK-ORG-013 já entregou o serviço de cliente, o mock e os componentes do catálogo, que são reaproveitados; esta spec não os refaz.
- O cargo superior em Vínculos → Cargos (TASK-ORG-048) e a edição de cargo (TASK-ORG-044) são entregas à parte, que esta spec só referencia. O mecanismo de rascunho (SPEC-014) está fora desta spec (DEC-099 q2).
- O texto do card "Cargo cadastrado" (CARG 07.18) e o de "Cargo inativado." (CARG 07.38) estão propostos nas Mensagens; a UX/UI os valida. O do "Cargo criado sem perfis" (CARG 07.23) é o do frame (resposta da UX/UI de 2026-12-10). Onde o frame contradiz a regra, vale a regra, e o ajuste do frame é da UX/UI.
- "Ver colaboradores" abre a tela de usuários existente com o filtro por cargo; a spec não cria essa tela.
- Os frames novos (CARG 07.01 a 07.43) já saem sem indicadores, sem quantidade por card, sem colaboradores vinculados e sem o filtro "Setor" (FR-004 e FR-006). Os frames antigos da página REVIEW TELAS que ainda os mostram não são mais referência desta spec.
- O mecanismo e o texto da notificação ao solicitante do convite cancelado estão fora desta spec (pendência da FEAT-ORG-005).
- A avaliação do Jurídico sobre guardar rascunhos no aparelho (LGPD) é pendência da SPEC-014 e não bloqueia esta spec, que não tem rascunho.
- As `RN-ORG-100` e `RN-ORG-101` (em revisão) ainda tratam convites pendentes como impedimento, em conflito com a decisão de 2026-10-31; esta spec segue a decisão, e a conciliação das regras é da TASK-DOC-052.
- As telas maiores que o mobile estão fora do escopo por enquanto (decisão de 2026-10-08).
- Os frames foram tomados das listas das Tasks substituídas ao escrever esta spec e trocados, em 2026-12-09, pelos da página "SPEC 007 — CARGOS", lidos pelo MCP do Figma.
