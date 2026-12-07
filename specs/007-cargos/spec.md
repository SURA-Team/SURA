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
| Conflito de edição (CARG 04.2) | O cargo não tem controle otimista; o frame não é usado | Decisão do Tech Lead de 2026-10-09 (TASK-DOC-042), seção 7.4 |
| "Ver vínculos" no bloqueio (CARG 03.2) | O bloqueio oferece **Ver colaboradores**, que abre a tela de usuários filtrada pelo cargo | Decisão do Tech Lead e da UX/UI de 2026-11-03 (TASK-DOC-066) |
| "Transfira os colaboradores" no bloqueio | O bloqueio é só por ocupantes ativos; convites pendentes e cargos inferiores não bloqueiam | Decisões de 2026-10-31, 2026-11-05 e 2026-11-09 (TASK-DOC-066) |

Os frames CARG 01, 02.1, 02.2, 02.8 e 03 ainda mostram setor e código e não mostram os perfis; os ajustes de frame são da UX/UI (TASK-UX-015) e não são feitos por esta spec. Onde o frame diverge da regra acima, vale a regra.

### Divergências encontradas na conferência com o Figma (2026-12-07)

Na conferência das telas com os frames (item 8 de Spec-Driven Development do `AGENTS.md`), as telas passaram a seguir os frames. Onde o frame contradiz uma regra ou não desenha o que a regra pede, vale o que está abaixo até a UX/UI ajustar o frame (TASK-UX-015):

| Frame | O que o frame mostra | O que a tela faz | Fonte |
| --- | --- | --- | --- |
| CARG 03 | Subtítulo "Resumo, equipe e atividade recente." | A tela fica sem subtítulo: a equipe é da SPEC-011 e o histórico, da SPEC-012 | FR-004 e FR-013 |
| CARG 03 | "Atualizado em" no formato DD/MM/AA | dd/mm/aaaa, como nas demais especificações de UX/UI | Especificações de UX/UI de Usuários e de Arquivos |
| CARG 03 | Sem reativação | No cargo inativo, o bloco "Reativar cargo", com o texto da seção 6.4 das Mensagens, no lugar do bloco de inativação | FR-023; DEC-030 q1 |
| CARG 03.1 | Título com o nome do cargo e a linha "Nenhum colaborador vinculado a este cargo" | Título e texto da seção 6.2 das Mensagens; a caixa só com "Histórico mantido · dá para reativar depois", porque o contrato não tem a contagem prévia | FR-015; DEC-031 q2 |
| CARG 03.2 | Título "Não dá para inativar {nome}" | Título e texto da seção 6.2 das Mensagens | FR-016 |
| CARG 02.2 e VINC 07.4 | Sem os perfis | O perfil aparece no card do nome, abaixo dele | `RN-ORG-107`, ADR-030 |
| CARG 02.8 | "{nome} cadastrado!", com o setor | "Cargo cadastrado", com o texto da seção 3.3 das Mensagens | FR-011 |
| CARG 01 | Seta "Nome ↓" na ordem padrão, de A a Z | Seta para cima na ordem de A a Z, como manda a seção 4.4 | Seção 4.4 da especificação de UX/UI |

## Clarificações

### Sessão 2026-11-27

- Q: Os dados de colaboradores (indicadores da lista, quantidade por card e seção "Colaboradores vinculados" do detalhe) entram nesta spec? → A: Não. Ficam para a SPEC-011 (Contadores e dados agregados das telas): a lista sai sem indicadores e sem quantidade por card, e o detalhe sai sem a seção de colaboradores.
- Q: O painel "Filtrar cargos" mantém um filtro de setor, e qual? → A: Não. O filtro "Setor" sai do painel, que fica só com a situação; o filtro por tipo de setor (`sectorType`), que o contrato já tem, pode entrar depois em outra spec, se a UX/UI o desenhar.
- Q: A reativação de cargo inativo entra nesta spec? → A: Não. Fica para uma spec própria, depois dos frames da UX/UI; até lá o cargo inativo não tem caminho de volta no aplicativo. *(Substituída pela DEC-030 q1, abaixo.)*

### Decisões de 2026-12-03 ([DEC-030](https://suricatotask.lovable.app/decisoes))

- q1: a reativação de cargo, já entregue pela TASK-ORG-024, é mantida; esta spec não a altera (FR-023).
- q2: o "Histórico recente" do detalhe do cargo fica com a SPEC-012; aqui o detalhe sai com nome, situação, descrição e data da última atualização (FR-013).
- q3: ajustes de texto: SPEC-014 e SPEC-010 no lugar da TASK-ORG-064 e da TASK-ORG-060; `structures.jobTitles.update` no lugar de "Administrador" na inativação (decisão de 2026-10-28, TASK-DOC-051); leitura de perfis entre as permissões do cadastro; e os complementos de convites e de cargos inferiores no bloqueio da inativação.

## Cenários de usuário e testes *(obrigatório)*

Frames de referência na página REVIEW TELAS do Figma, [seção CARGOS → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-13767). O cargo é sempre tratado como `jobTitle`, nunca como `role` (ADR-020).

### História de usuário 1 - Consultar o catálogo de cargos (Prioridade: P1)

O colaborador com permissão de leitura de cargos abre "Cargos" e vê o catálogo ordenado por nome, com um card por cargo (nome e situação). Pode buscar por trecho do nome, filtrar pela situação e carregar mais itens.

**Frames:** [CARG 01 · Lista](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-13999), [CARG 01.1 · Filtros abertos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-14542), [CARG 01.2 · Sem resultados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-14323), [CARG 01.3 · Vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-14367), [CARG 01.4 · Erro de carregamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-14406), [CARG 01.5 · Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-14451), [CARG 01.6 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-14512), [CARG 01.8 · Filtrada](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-15427) e [CARG 01.9 · Opções do filtro](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-15556). O CARG 01.7 (Filtro de situação) não existe mais na página REVIEW TELAS; o filtro de situação está no CARG 01.1 e no 01.9. Componentes do Design System conforme a seção 10 da especificação de UX/UI (por exemplo, Pagination, Button, badge de situação).

**Por que esta prioridade**: é a porta de entrada do catálogo e a única história que só lê; entrega valor sozinha, mesmo sem o cadastro.

**Teste independente**: com cargos de teste em situações diferentes, abrir a lista, buscar, filtrar e carregar mais, sem cadastrar nem inativar nada.

**Estados da tela:**

| Estado | Comportamento |
| --- | --- |
| Inicial / preenchido | "Cargos cadastrados" com "Mostrando X de Y cargos", cards e botão fixo **Adicionar cargo** (só para quem pode cadastrar). Situação padrão "Todas" (`RN-ORG-170`); ordenação por nome, de A a Z |
| Carregamento | Esqueleto da lista (CARG 01.5); o início do carregamento é anunciado a tecnologias assistivas |
| Vazio | Nenhum cargo cadastrado, com **Adicionar cargo** (CARG 01.3) |
| Sem resultados | Busca ou filtros sem retorno, com **Limpar busca** (CARG 01.2) |
| Filtrada | Filtros aplicados visíveis, com **Limpar filtros**, que volta à lista completa (CARG 01.8) |
| Erro | Falha de carregamento, com **Tentar novamente** (CARG 01.4); falha só de "Mostrar mais" não perde o que já foi carregado |
| Sem permissão | Aviso com **Voltar ao início** (CARG 01.6) |
| Indisponível | Não se aplica: a lista não depende do Serviço de Usuários |
| Offline | Mensagem de falta de conexão com **Tentar novamente**; nada do que foi digitado na busca é perdido |
| Confirmação e sucesso | Não se aplicam a esta tela |

**Cenários de aceite**:

1. **Dado** um colaborador com `structures.jobTitles.read`, **quando** abre "Cargos", **então** vê os cargos ordenados por nome, de A a Z, com situação "Todas", nenhum card mostra o código interno do cargo e nenhum card mostra setor.
2. **Dado** mais cargos do que cabem na primeira página, **quando** toca em "Mostrar mais", **então** a contagem "Mostrando X de Y cargos" cresce e os itens anteriores permanecem.
3. **Dado** o painel "Filtrar cargos", **quando** escolhe "Ativas" ou "Inativas" e toca em "Ver N cargos", **então** a lista mostra só aquela situação, com os filtros visíveis e **Limpar filtros** volta à lista completa.
4. **Dado** uma busca sem correspondência, **quando** a lista carrega, **então** aparece o estado "sem resultados" com **Limpar busca**.
5. **Dado** que a lista falha ao carregar, **quando** o colaborador toca em **Tentar novamente**, **então** a lista é pedida de novo.
6. **Dado** um colaborador sem `structures.jobTitles.read`, **quando** abre "Cargos", **então** vê o aviso "sem permissão" com **Voltar ao início**.
7. **Dado** a lista de cargos, **quando** carrega, **então** nenhum card mostra a quantidade de colaboradores e a tela não mostra indicadores (esses dados ficam para a SPEC-011).

---

### História de usuário 2 - Cadastrar um cargo (Prioridade: P1)

O colaborador com permissão de cadastro (RH e Administrador) toca em **Adicionar cargo**, informa o nome, escolhe ao menos um perfil, informa a descrição se quiser, revisa e cadastra. O cargo nasce ativo, sem setor, e o código é gerado pelo sistema e não aparece.

**Frames:** [CARG 02.1 · Dados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-13826), [CARG 02.2 · Revisão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-14259), [CARG 02.5 · Erros de validação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-15099), [CARG 02.6 · Enviando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-15169), [CARG 02.7 · Nome duplicado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-15328), [CARG 02.8 · Concluído](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-15402), [CARG 07.1 · Sem permissão — Cadastrar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-15843), e, para o cadastro aberto por Vínculos, [VINC 07.3](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-23704) e [VINC 07.4](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-23762). O campo de perfis ainda não tem frame (seção 7.2 da especificação de UX/UI).

**Por que esta prioridade**: sem cadastro, o catálogo não cresce; é a ação que mais gera valor depois da consulta.

**Teste independente**: cadastrar um cargo novo e vê-lo na lista, ativo e com os perfis gravados, sem usar detalhe nem inativação.

**Estados da tela:**

| Estado | Comportamento |
| --- | --- |
| Inicial | Etapa 1 de 2 (Dados) com "Etapa X de 2 · cerca de 1 min" (seção 4.5); campos Nome, Perfis do cargo e Descrição; se houver rascunho, o aviso "Continuar de onde parou?" |
| Preenchido | Etapa 2 (Revisão): nome, perfis, situação "Ativo" e descrição; **Voltar** e **Cadastrar cargo** |
| Erro de validação | Nome vazio, nenhum perfil escolhido ou perfil inválido: campo em destaque com a mensagem associada ao campo (CARG 02.5); o cadastro não avança |
| Carregamento / envio | Botão com "Enviando…" e sem toque duplo (CARG 02.6) |
| Erro | Nome já usado: "Já existe um cargo com este nome no SURA." no campo Nome (CARG 02.7). Falha genérica: "Não foi possível salvar. Tente novamente." Cargo criado e perfis não gravados: o cargo fica sem perfil, a tela avisa e oferece concluir em Vínculos → Cargos |
| Sucesso | Pop-up "Cargo cadastrado" com **Ver cargo**, **Voltar à lista** e **Cadastrar outro cargo**, com o texto da seção 3.3 das Mensagens, sem setor e sem código (CARG 02.8) |
| Sem permissão | Aviso do frame CARG 07.1; a ação não é oferecida a quem não tem `structures.jobTitles.create` |
| Indisponível | Serviço de Usuários fora do ar: o cargo pode ser criado, mas os perfis não são gravados (cenário "perfis não gravados"); nada é perdido do que foi preenchido |
| Offline | Mensagem de falta de conexão; o rascunho no aparelho preserva o preenchido (seção 4.5) |
| Confirmação | Cancelar sai do cadastro e mantém o rascunho, sem pop-up de descarte (seção 4.5) |
| Vazio | Não se aplica |

**Cenários de aceite**:

1. **Dado** o cadastro na etapa de dados, **quando** o colaborador não informa o nome, **então** o campo é indicado como obrigatório e o cadastro não avança.
2. **Dado** o cadastro na etapa de dados, **quando** não escolhe nenhum perfil, **então** não é possível concluir e o perfil `admin` não é oferecido.
3. **Dado** nome, perfil e descrição válidos, **quando** confirma em **Cadastrar cargo**, **então** o botão mostra "Enviando…", o cargo é criado ativo, os perfis são gravados e aparece "Cargo cadastrado" com as três ações, sem setor e sem código.
4. **Dado** um nome já usado por outro cargo, **quando** confirma, **então** o cadastro é recusado com a mensagem de duplicidade no campo Nome.
5. **Dado** que a gravação dos perfis falha depois de criado o cargo, **quando** a resposta chega, **então** a tela avisa e oferece concluir em Vínculos → Cargos.
6. **Dado** o cadastro preenchido pela metade, **quando** o colaborador sai e volta, **então** o formulário abre vazio com o aviso "Continuar de onde parou?" e o selo "Rascunho salvo" aparece ao sair de cada campo preenchido (comportamento do mecanismo de rascunho da SPEC-014; esta spec só o usa no cadastro de cargo).
7. **Dado** um colaborador sem `structures.jobTitles.create`, **quando** abre a lista, **então** não vê **Adicionar cargo**; se chegar ao cadastro, vê o aviso de sem permissão.
8. **Dado** o cadastro aberto pelo botão de adicionar de Vínculos → Cargos, **quando** o colaborador o conclui, **então** é o mesmo cadastro da tela de cargos, sem setor.

---

### História de usuário 3 - Ver o detalhe do cargo (Prioridade: P2)

O colaborador abre um cargo e vê nome, situação, descrição ("Sobre o cargo") e data da última atualização. Ações de **Editar cargo** e **Inativar cargo** e, no cargo inativo, **Reativar cargo**, já entregue (FR-023), só para quem tem permissão. O "Histórico recente" do detalhe é da SPEC-012 (DEC-030 q2).

**Frames:** [CARG 03 · Detalhes](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-13884) e [CARG 07 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-15420). O frame mostra setor, código e "Propriedades", que não valem (tabela de divergências).

**Por que esta prioridade**: a consulta do detalhe é pré-requisito da inativação e da leitura do histórico, mas o catálogo e o cadastro já entregam valor sem ela.

**Teste independente**: abrir o detalhe de um cargo ativo e de um inativo, com e sem descrição.

**Estados da tela:**

| Estado | Comportamento |
| --- | --- |
| Carregamento | Esqueleto do detalhe |
| Preenchido | Nome, situação, "Sobre o cargo", data da última atualização (`RN-ORG-165`), bloco de ações com a explicação do efeito (DEC-031 q2). O "Histórico recente" (seção 4.6) é da SPEC-012 |
| Vazio | Cargo sem descrição: a seção "Sobre o cargo" não mostra texto vazio. |
| Erro | Cargo inexistente (`JOB_TITLE_NOT_FOUND`): texto da seção 3.2 das Mensagens e volta à lista; falha de carregamento: **Tentar novamente** |
| Indisponível | Não se aplica: o detalhe não depende do Serviço de Usuários |
| Sem permissão | Sem `structures.jobTitles.read`, o aviso de sem permissão; sem permissão de editar ou inativar, as ações não são oferecidas e, se acionadas, o pop-up "Sem permissão para esta ação" (CARG 07) |
| Offline | Mensagem de falta de conexão com **Tentar novamente** |
| Inicial, sucesso e confirmação | Não se aplicam (a confirmação está na história 4) |

**Cenários de aceite**:

1. **Dado** um cargo ativo, **quando** o colaborador abre o detalhe, **então** vê nome, situação, descrição e data da última atualização, sem setor e sem código.
2. **Dado** o detalhe de um cargo, **quando** abre, **então** não mostra a seção de colaboradores vinculados (ela fica para a SPEC-011).
3. **Dado** um cargo inativo, **quando** o detalhe abre, **então** a situação aparece como inativa, **Inativar cargo** não é oferecido e **Reativar cargo** é oferecido a quem tem `structures.jobTitles.update` (FR-023).
4. **Dado** um colaborador sem permissão de edição, **quando** abre o detalhe, **então** **Editar cargo** não é oferecido.

---

### História de usuário 4 - Inativar um cargo (Prioridade: P2)

Quem tem `structures.jobTitles.update` inativa um cargo que saiu de uso. O aplicativo pede confirmação. Com ocupantes ativos, a inativação é bloqueada e informa a quantidade. Sem ocupantes, é concluída, os convites pendentes são cancelados e cada cargo diretamente abaixo passa a ter como superior o cargo superior do inativado.

**Frames:** [CARG 03.1 · Inativar — Confirmação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-15309), [CARG 03.2 · Inativar — Bloqueio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-15317) e [CARG 07 · Sem permissão — Inativar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-15420). O frame CARG 03.2 traz "Ver vínculos" e "Transfira os colaboradores", que ficam substituídos conforme a tabela de divergências.

**Por que esta prioridade**: tira o cargo de uso sem apagá-lo, mas depende do detalhe e é menos frequente que consultar e cadastrar.

**Teste independente**: inativar um cargo sem ocupantes e tentar inativar um com ocupantes ativos.

**Estados da tela:**

| Estado | Comportamento |
| --- | --- |
| Confirmação | Pop-up "Inativar cargo?" / "Este cargo deixa de aparecer nas listas e não pode ser atribuído a novos colaboradores. O histórico é mantido.", com **Sim, inativar** e **Manter ativo** (CARG 03.1; texto da seção 6.2 das Mensagens) |
| Carregamento | Botão de confirmação em andamento, sem toque duplo |
| Sucesso | Aviso "Cargo inativado." (seção 3.3 das Mensagens); o detalhe passa a mostrar a situação inativa |
| Erro de bloqueio | `JOB_TITLE_HAS_LINKED_USERS`: pop-up "Não é possível inativar", com a quantidade de ocupantes informada pelo serviço e os complementos de convites pendentes e de cargos inferiores da seção 6.2 das Mensagens (DEC-031 q4), **Ver colaboradores** (abre a tela de usuários filtrada pelo cargo) e **Entendi** (CARG 03.2) |
| Erro | Falha genérica ou Serviço de Usuários indisponível (HTTP 503): nada é alterado, com "Não foi possível salvar. Tente novamente." |
| Sem permissão | Só quem tem `structures.jobTitles.update` inativa (decisão de 2026-10-28, TASK-DOC-051); quem não tem a permissão vê o pop-up de CARG 07 |
| Offline | Mensagem de falta de conexão; nada é alterado |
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
- Cargo inativado por outra pessoa enquanto o detalhe está aberto: a ação de inativar recarrega a situação atual, sem erro confuso.
- Cargo que ganha ocupantes entre a abertura da confirmação e o envio: a recusa do serviço manda, e o bloqueio mostra a quantidade atual.
- Lista com muitos cargos: "Mostrar mais" não duplica itens se a lista mudar entre as páginas.

## Requisitos *(obrigatório)*

### Requisitos funcionais

**Lista**

- **FR-001**: O aplicativo DEVE listar os cargos do catálogo, abrindo ordenados por nome, de A a Z, paginados por "Mostrar mais", com "N cargos" e o controle "Ordenar" acima da lista, "Mostrando X de Y cargos" e o botão fixo **Adicionar cargo** para quem pode cadastrar (ADR-020, seção 4.4 da especificação de UX/UI). O controle "Ordenar" troca o critério entre "Nome" e "Data" (`sortBy` com `name` ou `createdAt`) e a direção pela seta (`sortOrder`), e a ordem escolhida não é guardada (decisão da TASK-DOC-056; conferência com o Figma de 2026-12-07).
- **FR-002**: Cada card DEVE mostrar nome e situação, e NÃO DEVE mostrar setor, código do cargo (`RN-ORG-88`, `RN-ORG-201`) nem quantidade de colaboradores (FR-004).
- **FR-003**: A lista DEVE oferecer busca por trecho do nome, sem diferenciar maiúsculas de minúsculas, e o filtro de situação "Todas" (padrão), "Ativas" e "Inativas" (`RN-ORG-167` a `RN-ORG-170`), com **Limpar** e **Limpar filtros**.
- **FR-004**: A lista NÃO DEVE mostrar indicadores nem a quantidade de colaboradores por card, e o detalhe NÃO DEVE mostrar a seção "Colaboradores vinculados". Esses dados ficam para a SPEC-011 (Contadores e dados agregados das telas), onde a PO decide quais contadores entram no MVP (sessão de clarificação de 2026-11-27).
- **FR-005**: A lista DEVE ter os estados carregando, vazio, sem resultados, erro de carregamento, sem permissão, filtrada e offline, com as ações descritas na história 1.
- **FR-006**: O painel "Filtrar cargos" DEVE ter só o filtro de situação (Todas, Ativas e Inativas) e NÃO DEVE ter filtro de setor, porque o cargo não tem setor (`RN-ORG-201`). O ajuste do frame CARG 01.1 é da UX/UI (TASK-UX-015) (sessão de clarificação de 2026-11-27).

**Cadastro**

- **FR-007**: O cadastro DEVE ter duas etapas (Dados e Revisão), com "Etapa X de 2 · cerca de 1 min", etapa concluída marcada, o selo "Rascunho salvo" e a barra de ação fixa (**Cancelar**/**Voltar** e **Continuar: Revisão**/**Cadastrar cargo**).
- **FR-008**: A etapa de dados DEVE pedir o nome (obrigatório e único em todo o SURA), ao menos um perfil do cargo, sem o `admin`, e a descrição (opcional). NÃO DEVE pedir setor (`RN-ORG-78`, `RN-ORG-81`, `RN-ORG-107`, `RN-ORG-108`, `RN-ORG-201`, ADR-030).
- **FR-009**: O cargo DEVE nascer ativo, com código gerado pelo sistema, único e nunca reutilizado, que não aparece em nenhuma tela (`RN-ORG-106`, `RN-ORG-109`, `RN-ORG-110`).
- **FR-010**: O cadastro DEVE gravar em duas etapas, criando o cargo e depois seus perfis; se os perfis falharem, DEVE avisar e oferecer concluir em Vínculos → Cargos, e o cargo sem perfil NÃO DEVE receber convite (ADR-030).
- **FR-011**: O cadastro DEVE tratar erro de validação, envio em andamento, nome duplicado (`JOB_TITLE_ALREADY_EXISTS`), concluído (com **Ver cargo**, **Voltar à lista** e **Cadastrar outro cargo**) e sem permissão, com os textos das Mensagens e o texto proposto da seção 3.3, que não cita setor.
- **FR-012**: O cadastro aberto pelos botões de adicionar de Vínculos DEVE ser o mesmo do catálogo de cargos.

**Detalhe**

- **FR-013**: O detalhe DEVE mostrar nome, situação, descrição e data da última atualização, e NÃO DEVE mostrar setor, código nem "Propriedades" do cargo. O "Histórico recente" (`listJobTitleHistory`, seção 4.6) é entregue pela SPEC-012 (DEC-030 q2).
- **FR-014**: O detalhe DEVE funcionar sem depender do Serviço de Usuários: a lista dos colaboradores que ocupam o cargo fica para a SPEC-011 (FR-004).

**Inativação**

- **FR-015**: A inativação DEVE ser ação de quem tem `structures.jobTitles.update` (decisão de 2026-10-28, TASK-DOC-051), com confirmação (**Sim, inativar** / **Manter ativo**) e o aviso "Cargo inativado." no sucesso.
- **FR-016**: A inativação DEVE ser recusada com ocupantes ativos (`JOB_TITLE_HAS_LINKED_USERS`), informando a quantidade, com **Ver colaboradores**, que abre a tela de usuários filtrada pelo cargo, e **Entendi**. Convites pendentes e cargos inferiores ativos NÃO DEVEM bloquear (decisões do Tech Lead de 2026-10-30, 2026-10-31, 2026-11-05 e 2026-11-09; FEAT-ORG-005).
- **FR-017**: Quando concluída, a inativação DEVE cancelar os convites pendentes do cargo e DEVE passar cada cargo diretamente abaixo a ter como superior o cargo superior do inativado, ou ao topo (ADR-030). A notificação a quem enviou o convite segue o mecanismo de notificações, ainda não documentado (pendência da FEAT-ORG-005).
- **FR-018**: O cargo inativo NÃO DEVE ser oferecido em novos vínculos e DEVE continuar no histórico (`RN-ORG-98`).
- **FR-019**: O aplicativo NÃO DEVE oferecer exclusão de cargo no MVP.

**Transversais**

- **FR-020**: Toda ação DEVE respeitar a permissão: leitura (`structures.jobTitles.read`), cadastro (`structures.jobTitles.create` e, para os perfis, `users.roles.read` e `users.jobTitleRoles.update`, conforme a SPEC-020), edição e inativação (`structures.jobTitles.update`); ação sem permissão NÃO DEVE ser oferecida (seção 8 da especificação de UX/UI).
- **FR-021**: A edição do cargo NÃO DEVE ter estado de conflito de edição, porque o cargo não tem controle otimista.
- **FR-022**: A situação do cargo NÃO DEVE ser comunicada só por cor (o badge sempre tem texto), as mensagens de validação DEVEM estar associadas ao campo e os pop-ups DEVEM receber e devolver o foco (seção 9 da especificação de UX/UI). O layout DEVE ser responsivo (decisão de 2026-10-08).
- **FR-023**: Esta spec não altera a reativação de cargo, já entregue pela TASK-ORG-024; os frames dela ficam com a UX/UI (seção 7.6 da especificação de UX/UI e `RN-ORG-83`). No detalhe, **Reativar cargo** fica no bloco de ações do cargo inativo (DEC-030 q1).

### Entidades principais

- **Cargo (`jobTitle`)**: função do catálogo da Rede Andrade, com nome único em todo o SURA, descrição opcional, situação (ativo ou inativo), código interno não exibido e cargo superior na árvore de cargos. Não tem setor: os setores o escolhem em Vínculos → Setores.
- **Perfis do cargo**: perfis de autorização (`role`) associados ao cargo, mantidos no Serviço de Usuários; todo cargo ativo tem ao menos um, e o `admin` nunca é oferecido (ADR-030).
- **Ocupante**: colaborador com o cargo, informado pelo Serviço de Usuários; só ocupantes ativos bloqueiam a inativação.
- **Convite pendente**: convite a um colaborador para o cargo; cancelado automaticamente na inativação.
- **Histórico do cargo**: alterações do cargo mostradas no detalhe, separadas da auditoria (ADR-029).

## Critérios de sucesso *(obrigatório)*

### Resultados mensuráveis

- **SC-001**: Um colaborador com permissão cadastra um cargo válido, do toque em **Adicionar cargo** até a confirmação, em menos de 1 minuto.
- **SC-002**: Em 100% dos cargos cadastrados, o cargo nasce ativo, sem setor e com ao menos um perfil gravado ou o aviso de conclusão em Vínculos → Cargos.
- **SC-003**: Nenhuma tela de cargos (lista, cadastro, detalhe, inativação) exibe o código interno do cargo nem um setor do cargo, em nenhum estado.
- **SC-004**: Em 100% das tentativas de inativar cargo com ocupantes ativos, a inativação é bloqueada e a quantidade informada coincide com a dos ocupantes ativos.
- **SC-005**: Cada estado listado nas histórias (carregando, vazio, sem resultados, erro, sem permissão, indisponível e offline, quando se aplicam) é alcançável e tem verificação, e cada frame citado corresponde a um estado desta spec.
- **SC-006**: A lista e o detalhe abrem sem depender do Serviço de Usuários, que só é usado para gravar os perfis no cadastro e para a quantidade de ocupantes no bloqueio da inativação.
- **SC-007**: Um colaborador sem permissão não consegue disparar nenhuma ação de cadastro ou de inativação.

## Premissas

- O contrato atual cobre `listJobTitles` (busca, situação, ordenação e paginação), `createJobTitle`, `getJobTitle`, `inactivateJobTitle` e `listJobTitleHistory`, e o Serviço de Usuários, `replaceJobTitleRoles`; o que faltar entra no contrato no PR do plano, antes da implementação (constituição, princípio II).
- A TASK-ORG-013 já entregou o serviço de cliente, o mock e os componentes do catálogo, que são reaproveitados; esta spec não os refaz.
- O mecanismo de rascunho (SPEC-014), o cargo superior em Vínculos → Cargos (TASK-ORG-048) e a edição de cargo (TASK-ORG-044) são entregas à parte, das quais esta spec depende ou que ela só referencia.
- O texto do pop-up "Cargo cadastrado", o de "Cargo inativado." e o do aviso de perfis não gravados estão propostos nas Mensagens ou ainda sem frame; a UX/UI os valida. Onde o frame diverge da regra, vale a regra, e o ajuste do frame é da UX/UI.
- "Ver colaboradores" abre a tela de usuários existente com o filtro por cargo; a spec não cria essa tela.
- Os frames CARG 01 e CARG 03 ainda mostram indicadores, quantidade por card e colaboradores vinculados, que esta spec não entrega (FR-004); o ajuste dos frames é da UX/UI (TASK-UX-015). O frame CARG 01.1 também mostra o filtro "Setor", que não vale (FR-006).
- O mecanismo e o texto da notificação ao solicitante do convite cancelado estão fora desta spec (pendência da FEAT-ORG-005).
- A avaliação do Jurídico sobre guardar rascunhos no aparelho (LGPD) é pendência da SPEC-014 e não bloqueia a definição desta spec, mas a implementação do rascunho no cadastro depende dela.
- As `RN-ORG-100` e `RN-ORG-101` (em revisão) ainda tratam convites pendentes como impedimento, em conflito com a decisão de 2026-10-31; esta spec segue a decisão, e a conciliação das regras é da TASK-DOC-052.
- As telas maiores que o mobile estão fora do escopo por enquanto (decisão de 2026-10-08).
- Os frames foram tomados das listas das Tasks substituídas; não foram reabertos no Figma ao escrever esta spec.
