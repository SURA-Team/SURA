# Especificação da funcionalidade: Vínculos — setores do tipo, cargos do setor e cargo superior

**Branch da spec**: `docs/SPEC-008-vinculos`

**Tarefa no Suricato**: SPEC-008 — Vínculos: setores do tipo, cargos do setor e cargo superior

**Criada em**: 2026-11-23

**Entrada**: descrição de quem pediu: "Vínculos: setores do tipo, cargos do setor e cargo superior. Use como base as Tasks TASK-ORG-033, TASK-ORG-046, TASK-ORG-047, TASK-ORG-048, TASK-ORG-049, TASK-DOC-071 (docs/09-tasks/), a referência FEAT-ORG-008 e as decisões já registradas no acervo. Descreva só o que ainda falta fazer, sem repetir o que já está entregue."

## Referências do acervo

Esta spec descreve só o que ainda falta fazer na revisão de telas de Vínculos (Figma, página SPEC 008 — VÍNCULOS; ver "Telas e frames do Figma"). O comportamento atual está nestes documentos e não é copiado aqui.

- [FEAT-ORG-008 — Vínculos](../../docs/03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md), com [FEAT-ORG-002](../../docs/03-modulos/estrutura-organizacional/features/feat-org-002-vinculo-de-setores-a-propriedade.md), [FEAT-ORG-004](../../docs/03-modulos/estrutura-organizacional/features/feat-org-004-vinculo-de-cargos-ao-setor.md) e [FEAT-ORG-005](../../docs/03-modulos/estrutura-organizacional/features/feat-org-005-catalogo-de-cargos.md);
- [Especificação de UX/UI — Vínculos](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-vinculos.md) (seções 5.1 a 5.4, 6.2 a 6.4 e 7.1), [Conteúdo e Mensagens — Vínculos](../../docs/05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-vinculos.md) e [Fluxo do Usuário — Vínculos](../../docs/05-experiencia-do-usuario/userflows/fluxo-de-vinculos.md);
- [Especificação de UX/UI — Estrutura Organizacional](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), seção 5.6, e seção 4.5 do [Conteúdo e Mensagens — Estrutura Organizacional](../../docs/05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-estrutura-organizacional.md);
- [Matriz de permissões de Estrutura Organizacional](../../docs/03-modulos/estrutura-organizacional/matriz-de-permissoes.md), seção 6, e [Regras de negócio de Estrutura Organizacional](../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md): `RN-ORG-200`, `RN-ORG-201`, `RN-ORG-203`, `RN-ORG-137` e `RN-ORG-55` a `RN-ORG-58`;
- [Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml): `getPropertyTypeSectors`, `replacePropertyTypeSectors`, `getSectorJobTitles`, `replaceSectorJobTitles`, `listJobTitles` (com `descendantOf`), `getJobTitle` e `updateJobTitleParent`;
- [ADR-017](../../docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md), [ADR-020](../../docs/02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md) e [ADR-030](../../docs/02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md);
- Tasks substituídas por esta spec: [TASK-ORG-033](../../docs/09-tasks/frontend/task-org-033-atualizar-os-setores-do-tipo-de-propriedade.md), [TASK-ORG-046](../../docs/09-tasks/frontend/task-org-046-atualizar-os-setores-do-tipo-de-propriedade-em-vinculos.md), [TASK-ORG-047](../../docs/09-tasks/frontend/task-org-047-atualizar-os-cargos-do-setor-em-vinculos.md), [TASK-ORG-048](../../docs/09-tasks/frontend/task-org-048-atualizar-o-cargo-superior-em-vinculos.md), [TASK-ORG-049](../../docs/09-tasks/frontend/task-org-049-ajustar-os-cadastros-de-setor-e-de-cargo-sem-vinculos.md) e [TASK-DOC-071](../../docs/09-tasks/documentacao/task-doc-071-resolver-as-divergencias-das-telas-de-vinculos.md);
- Já entregues ou decididas, e fora desta spec: as telas de Vínculos da [TASK-ORG-018](../../docs/09-tasks/frontend/task-org-018-telas-de-vinculos.md); a árvore de cargos no backend ([TASK-ORG-057](../../docs/09-tasks/backend/task-org-057-arvore-de-cargos.md)); o seletor que oculta o próprio cargo e os descendentes ([TASK-ORG-067](../../docs/09-tasks/frontend/task-org-067-excluir-descendentes-do-seletor-de-cargo-superior.md) e DEC-014, UX/UI, 2026-11-16); os bloqueios de retirada e o cancelamento de convites, decididos na [TASK-DOC-066](../../docs/09-tasks/documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md), com o backend entregue pela SPEC-010.

## Escopo desta spec

**Dentro**: levar ao aplicativo a revisão de telas dos tipos Propriedades (setores do tipo), Setores (cargos do setor) e Cargos (cargo superior) do menu Vínculos, com os estados e avisos dos frames revisados; ajustar os cadastros de setor e de cargo aos frames de Vínculos, conforme as decisões já tomadas (FR-018 a FR-020); e registrar no acervo as decisões de UX e de Produto sobre as divergências entre os frames revisados e as fontes aprovadas (antiga TASK-DOC-071).

**Fora**: o menu e a escolha dos tipos de vínculo, e o tipo Perfis com os perfis do cargo e as permissões do perfil (tratados à parte, na TASK-ORG-045 e na decisão sobre Perfis); alteração dos frames, que é da UX/UI; mudança de contrato ou de backend, que já cobrem estas telas; mecanismo de notificações no aplicativo.

## Clarificações

### Sessão 2026-11-27

- Q: Qual tela vale para editar os setores de um tipo de propriedade: Vínculos → Propriedades (VINC 03.2 e VINC 14) ou a da seção Propriedades (PROP 06.x)? → A: Vínculos → Propriedades (VINC 03.2 e VINC 14), sem edição de setores na tela de propriedade; a tela PROP 06.x não vale.
- Q: Nas seleções de Vínculos, o "+ Adicionar setor" e o "+ Adicionar cargo" abrem o cadastro ou a tela de lista completa (VINC 15, 16 e 16.1)? E, ao concluir o cadastro, a pessoa volta com o item novo já marcado? → A: Abrem o cadastro, e a pessoa volta à seleção com o item novo já marcado; a lista completa (VINC 15, 16 e 16.1) não vale. *(Revista na sessão de 2026-12-07, pela DEC-045.)*
- Q: Os cadastros abertos pelos botões de Vínculos são os mesmos das specs de Setores e de Cargos, mesmo que o frame VINC 07.3 não peça os perfis do cargo? → A: Sim. O cadastro de cargo pede ao menos um perfil, como na SPEC-007, e o frame VINC 07.3 é ajustado pela UX/UI.

### Sessão 2026-12-07

- Q: Revendo a resposta da sessão de 2026-11-27 e a DOC-071 q4: nas seleções de Vínculos (VINC 03.2 e VINC 04.2), a tela mostra só os itens já vinculados, e o "+ Adicionar setor" e o "+ Adicionar cargo" abrem a lista completa (VINC 15, 16 e 16.1), em vez de abrir direto o cadastro? → A: Sim (DEC-045, Bee, 2026-12-07). As seleções mostram só os itens vinculados; o "+ Adicionar" abre a lista completa, com busca, os itens que já estão na seleção marcados e desabilitados e "+ Cadastrar novo"; nada é gravado antes de **Salvar alterações**, com o aviso de alcance no caso do tipo (VINC 14). Substitui a resposta de 2026-11-27 e a DOC-071 q4 nessas seleções; o cadastro passa a ser aberto pela lista completa. *(Substituída pela DEC-045 q1.)*

### Sessão 2026-12-09

- Q: Nas seleções de Vínculos (VINC 08.06 e VINC 08.29), vale a DEC-045 (só os itens vinculados, e o "+ Adicionar" abre a lista completa) ou a tela (todos os itens ativos, os vinculados marcados, e o "+ Adicionar" abre direto o cadastro)? → A: Vale a tela. A seleção mostra todos os setores ativos, ou todos os cargos ativos do catálogo, com os vinculados marcados e o contador "X de Y selecionados" sobre eles (VINC 08.06 e 08.29); o "+ Adicionar setor" e o "+ Adicionar cargo" abrem direto o cadastro da SPEC-006 ou da SPEC-007 e, ao concluir, a pessoa volta à seleção com o item novo marcado e o aviso "Setor cadastrado e marcado. Salve para aplicar." ou "Cargo cadastrado e marcado. Salve para aplicar." (VINC 08.13 e 08.34); nada é gravado antes de **Salvar alterações**. Não há lista completa. Volta a valer a resposta de 2026-11-27 e a DOC-071 q4; a DEC-046, que detalhava a lista completa, perde o objeto (revisão dos frames do Figma, 2026-12-09; confirmada no Suricato: DEC-045 q1, Bee, 2026-12-09).
- Q: Os bloqueios de retirada de setor do tipo e de cargo do setor (VINC 08.20 e 08.41) têm **Ver colaboradores** e **Entendi**, como decidiu a DOC-066 b8, ou só **Entendi**, como na tela? → A: Só **Entendi**, como na tela. O pop-up continua listando o que impediu a retirada (as propriedades com as pessoas ativas, ou os cargos com os ocupantes) e dizendo que os convites pendentes não impedem. Substitui a DOC-066 b8 nesta spec (revisão dos frames do Figma, 2026-12-09; confirmada no Suricato, sem **Ver colaboradores** nos VINC 12.1 e 12.2: DEC-033 q5, Bee, 2026-12-09).
- Q: As seleções mostram o selo "Adicionado", "Retirado" ou "Novo" em cada item mudado (VINC 08.07, 08.11, 08.13, 08.30 e 08.34)? → A: Sim, o selo entra nas seleções, sem mudar o contrato (FR-021) (DEC-064 q1, Bee, 2026-12-09)
- Q: O que acontece ao salvar os cargos do setor sem nenhum cargo marcado (VINC 08.31)? → A: O VINC 08.31 é uma confirmação, com **Salvar mesmo assim** e **Voltar**, e nada é gravado antes dela (cenário 4 da história 2 e FR-022) (DEC-064 q2, Bee, 2026-12-09)
- Q: Qual o texto do botão fixo das listas de Vínculos? → A: O do frame VINC 08.xx; se o frame não o mostrar, "Adicionar setor" (ou "Adicionar cargo"). Não copia o "Cadastrar setor" da SPEC-006 (FR-009) (DEC-064 q3, Bee, 2026-12-09)

## Dependências entre specs

Dependências declaradas neste `spec.md` com specs que ainda não têm merge na `dev`:

- SPEC-006 — Setores: o cadastro de setor aberto pelo "+ Adicionar setor" é a tela da SPEC-006 (SET 06.21 a SET 06.31; FR-018 a FR-020) (confirmar na trilha de specs).
- SPEC-007 — Cargos: o cadastro de cargo aberto pelo "+ Adicionar cargo" é a tela da SPEC-007 (CARG 07.14 a CARG 07.26; FR-018 a FR-020) (confirmar na trilha de specs).
- SPEC-010 — Bloqueios de inativação: os bloqueios de retirada dependem da contagem de ocupantes e do cancelamento de convites entregues no `org-api` pela SPEC-010 (VINC 08.20 e VINC 08.41; Premissas) (confirmar na trilha de specs).

## Telas e frames do Figma

Frames da página SPEC 008 — VÍNCULOS, seção Mobile, do arquivo WIREFRAME ([página](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3127-4590)). Os frames trazem os textos e os estados de cada tela; esta spec não copia propriedades visuais. Os componentes são os do Design System do arquivo. Os cadastros de setor e de cargo abertos por Vínculos são as telas da SPEC-006 e da SPEC-007, apontadas de propósito na última linha da tabela (FR-020).

Estados que se aplicam: inicial, carregamento, vazio, preenchido, sucesso, erro, indisponível, sem permissão, confirmação e offline. Indisponível é o erro de serviço indisponível (HTTP 503) na leitura e na gravação; offline segue o padrão do aplicativo (aviso de falha de conexão, com nova tentativa).

| Tela | Frames | Estados que se aplicam | Depende de |
| --- | --- | --- | --- |
| Propriedades — tipo de propriedade | [VINC 08.01 · Tipo de propriedade](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3127-4593), [VINC 08.02 · Tipo (só consulta)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3127-4674), [VINC 08.03 · Tipo carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3127-4741), [VINC 08.04 · Tipo com erro](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3127-4792), [VINC 08.05 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3127-4846) | Preenchido, só consulta, carregamento, erro, sem permissão | — |
| Setores do tipo | [VINC 08.06 · Inicial](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3127-4898), [VINC 08.07 · Com alterações](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3127-5015), [VINC 08.08 · Aviso de alcance](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3127-5152), [VINC 08.09 · Salvando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3127-5157), [VINC 08.10 · Alterações salvas](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3127-5280), [VINC 08.11 · Limpar seleção](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3127-5403), [VINC 08.12 · Só consulta](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3127-5520), [VINC 08.13 · Voltou do cadastro](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3127-5620) | Inicial, preenchido, confirmação (aviso de alcance), carregamento (salvando), sucesso, erro (nenhum setor marcado), só consulta | SPEC-006 (confirmar na trilha) |
| Setores do tipo — estados | [VINC 08.14 · Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3127-5751), [VINC 08.15 · Vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3127-5828), [VINC 08.16 · Erro de carregamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3127-5896), [VINC 08.17 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3127-5964), [VINC 08.18 · Descartar alterações](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3127-6035), [VINC 08.19 · Lista alterada (conflito)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3127-6046), [VINC 08.20 · Retirada bloqueada](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3127-6174), [VINC 08.21 · Serviço indisponível](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3127-6205), [VINC 08.22 · Sem conexão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3127-6332) | Carregamento, vazio, erro, sem permissão, confirmação (descartar), conflito, retirada bloqueada, indisponível, offline | SPEC-006, SPEC-010 (confirmar na trilha) |
| Setores — lista | [VINC 08.23 · Lista](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3127-6453), [VINC 08.24 · Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3127-6608), [VINC 08.25 · Vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3127-6695), [VINC 08.26 · Sem resultados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3127-6757), [VINC 08.27 · Erro de carregamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3127-6828), [VINC 08.28 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3127-6897) | Preenchido, carregamento, vazio, sem resultados, erro, sem permissão | SPEC-006 (confirmar na trilha) |
| Cargos do setor | [VINC 08.29 · Inicial](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3129-5640), [VINC 08.30 · Com alterações](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3129-5752), [VINC 08.31 · Nenhum cargo marcado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3129-5862), [VINC 08.32 · Alterações salvas](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3129-5974), [VINC 08.33 · Só consulta](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3129-6085), [VINC 08.34 · Voltou do cadastro](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3129-6181) | Inicial, preenchido, confirmação (nenhum cargo marcado), sucesso, só consulta | SPEC-007 (confirmar na trilha) |
| Cargos do setor — estados | [VINC 08.35 · Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3129-6304), [VINC 08.36 · Vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3129-6381), [VINC 08.37 · Erro de carregamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3129-6451), [VINC 08.38 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3129-6519), [VINC 08.39 · Descartar alterações](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3129-6590), [VINC 08.40 · Lista alterada (conflito)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3129-6601), [VINC 08.41 · Retirada bloqueada](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3129-6716), [VINC 08.42 · Setor inativo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3129-6738), [VINC 08.43 · Sem conexão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3129-6749) | Carregamento, vazio, erro, sem permissão, confirmação (descartar), conflito, retirada bloqueada, setor inativo, offline | SPEC-007, SPEC-010 (confirmar na trilha) |
| Cargos — lista | [VINC 08.44 · Lista](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3129-6857), [VINC 08.45 · Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3129-7012), [VINC 08.46 · Vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3129-7099), [VINC 08.47 · Sem resultados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3129-7161), [VINC 08.48 · Erro de carregamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3129-7232), [VINC 08.49 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3129-7301) | Preenchido, carregamento, vazio, sem resultados, erro, sem permissão | SPEC-007 (confirmar na trilha) |
| Cargo superior | [VINC 08.50 · Inicial](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3129-7362), [VINC 08.51 · Escolher cargo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3129-7442), [VINC 08.52 · Alterado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3129-7522), [VINC 08.53 · Sem cargo superior](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3129-7602), [VINC 08.54 · Alterações salvas](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3129-7676) | Inicial, preenchido, sucesso | — |
| Cargo superior — estados | [VINC 08.55 · Forma ciclo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3129-7792), [VINC 08.56 · Cargo inativo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3129-7875), [VINC 08.57 · Nenhum cargo disponível](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3129-7958), [VINC 08.58 · Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3129-8010), [VINC 08.59 · Erro de carregamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3129-8067), [VINC 08.60 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3129-8119), [VINC 08.61 · Sem conexão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3129-8177) | Erro de escolha (ciclo, cargo inativo), vazio, carregamento, erro, sem permissão, offline | SPEC-007 (confirmar na trilha) |
| Cadastros de setor e de cargo (telas da SPEC-006 e da SPEC-007) | [SET 06.21 · Cadastrar — Dados (inicial)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3121-5593) a SET 06.31, na [página SPEC 006 — SETORES](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3120-4590); [CARG 07.14 · Cadastrar — Dados (inicial)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3124-6036), [CARG 07.15 · Escolher perfis](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3124-6128) a CARG 07.26, na [página SPEC 007 — CARGOS](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3124-4590) | Inicial, preenchido em duas etapas, com rascunho salvo | SPEC-006, SPEC-007 (confirmar na trilha) |

Os textos seguem os frames; onde o Conteúdo e Mensagens — Vínculos ou a seção 4.5 de Estrutura Organizacional diverge, vale o frame, e as Mensagens são alinhadas a eles (história 5). Os rótulos que os cenários de aceite adotam vêm dos frames: **Salvar alterações (N)**, **Sim, descartar**, **Atualizar e revisar** e, no aviso de alcance (VINC 08.08), "A mudança vale para todas as propriedades deste tipo", com **Salvar alterações** e **Voltar**.

> **Divergência resolvida:** vale a tela. As seleções mostram todos os itens ativos, com os vinculados marcados (VINC 08.06 e 08.29), e o "+ Adicionar setor" e o "+ Adicionar cargo" abrem direto o cadastro e voltam com o item novo marcado (VINC 08.13 e 08.34), sem lista completa (VINC 15, 16 e 16.1) (esclarecimento de 2026-12-09 e [DEC-045](https://suricatotask.lovable.app/decisoes) q1, FR-002 e FR-018).

> **Divergência resolvida:** vale a tela. Os bloqueios de retirada (VINC 08.20 e 08.41) têm só **Entendi**, sem **Ver colaboradores**, e continuam listando o que impediu a retirada; substitui a DOC-066 b8 nesta spec (esclarecimento de 2026-12-09 e [DEC-033](https://suricatotask.lovable.app/decisoes) q5, cenário 7 da história 1, cenário 5 da história 2 e FR-008).

> **Divergência resolvida:** o selo "Adicionado", "Retirado" ou "Novo" em cada item mudado das seleções (VINC 08.07, 08.11, 08.13, 08.30 e 08.34) entra, sem mudar o contrato ([DEC-064](https://suricatotask.lovable.app/decisoes) q1, FR-021). O VINC 08.31 é uma confirmação (DEC-064 q2, FR-022), e o botão fixo das listas segue o texto do frame (DEC-064 q3, FR-009).

## Cenários de usuário e testes *(obrigatório)*

### História de usuário 1 - Editar os setores de um tipo de propriedade (Prioridade: P1)

Quem tem permissão escolhe Sede ou Hotéis, vê os setores ativos com os do tipo marcados e a contagem "X de Y selecionados", marca e desmarca setores ou cadastra um novo pelo "+ Adicionar setor", vê na barra fixa a quantidade de mudanças em "Salvar alterações (N)", confirma o aviso de que a troca vale para todo o tipo e salva.

**Por que esta prioridade**: é a única forma de mudar os setores das propriedades, e a fonte única da tela é a de Vínculos → Propriedades, VINC 08.06 a 08.22 (FR-019).

**Teste independente**: com um tipo que tenha setores, marcar um setor novo, salvar e ver a lista atualizada; entrega a edição completa dos setores do tipo.

**Cenários de aceite**:

1. **Dado** que a pessoa pode editar o tipo, **quando** abre Propriedades, **então** vê Sede e Hotéis com a quantidade de setores de cada um e "Pode editar", como no frame VINC 08.01; quem só pode ver vê "Só ver" (VINC 08.02).
2. **Dado** a seleção aberta (VINC 08.06), **quando** muda uma marca, **então** o item mudado mostra o selo "Adicionado" ou "Retirado", o botão passa a mostrar "Salvar alterações (N)" com a quantidade de mudanças, e "Cancelar" fica disponível (VINC 08.07; DEC-064 q1).
3. **Dado** alterações pendentes, **quando** toca em salvar, **então** aparece o aviso "A mudança vale para todas as propriedades deste tipo" (VINC 08.08), com "Salvar alterações" e "Voltar", e a gravação só acontece após "Salvar alterações" no aviso, com o andamento do VINC 08.09.
4. **Dado** que a gravação deu certo, **quando** termina, **então** aparece "Alterações salvas" (VINC 08.10).
5. **Dado** alterações pendentes, **quando** a pessoa cancela ou sai da tela, **então** é pedida a confirmação "Descartar alterações?" com "Sim, descartar" e "Continuar editando" (VINC 08.18); sem alterações, a tela fecha sem perguntar.
6. **Dado** que outra pessoa alterou a lista durante a edição, **quando** a pessoa salva, **então** nada é gravado, aparece "Esta lista foi alterada" com "Atualizar e revisar" (VINC 08.19), e a alteração da outra pessoa não é sobrescrita.
7. **Dado** um setor retirado que tem usuários ativos nas propriedades do tipo, **quando** a pessoa salva, **então** nada muda e aparece o bloqueio (VINC 08.20) com as propriedades que impediram a retirada e **Entendi** (esclarecimento de 2026-12-09); os convites pendentes não impedem a retirada e são cancelados, como na TASK-DOC-066.
8. **Dado** nenhum setor marcado, **quando** a pessoa salva, **então** a gravação não é enviada e aparece o erro "Marque pelo menos um setor para salvar." (VINC 08.11).
9. **Dado** a seleção, **quando** a pessoa usa **Limpar seleção**, **então** todas as marcas são removidas e o contador volta a "0 de Y" (VINC 08.11).
10. **Dado** a seleção aberta (VINC 08.06), **quando** é exibida, **então** mostra todos os setores ativos, com os que já estão no tipo marcados, e o contador "X de Y selecionados", em que Y é a quantidade de setores mostrados; um setor do tipo que ficou inativo aparece marcado, para poder ser desmarcado (esclarecimento de 2026-12-09).
11. **Dado** a seleção, **quando** a pessoa toca em "+ Adicionar setor" (só para quem pode cadastrar setor), **então** abre direto o cadastro de setor; ao concluir, volta à seleção com o setor novo marcado, as marcas anteriores mantidas, "Salvar alterações (N)" e o aviso "Setor cadastrado e marcado. Salve para aplicar.", sem gravar (VINC 08.13); ao cancelar o cadastro, volta sem marcar nada.
12. **Dado** nenhum setor ativo cadastrado, **quando** a seleção é aberta, **então** aparece "Nenhum setor ativo cadastrado", com **Adicionar setor** para quem pode cadastrar (VINC 08.15).

---

### História de usuário 2 - Editar os cargos de um setor (Prioridade: P1)

Quem tem permissão filtra a lista de setores, abre um setor, marca e desmarca os cargos ativos do catálogo, ou cadastra um novo pelo "+ Adicionar cargo", e salva.

**Por que esta prioridade**: a lista de cargos do setor alimenta convites e transferências.

**Teste independente**: abrir um setor, marcar um cargo e salvar; o cargo passa a constar do setor.

**Cenários de aceite**:

1. **Dado** a lista de setores (VINC 08.23), **quando** a pessoa busca ou filtra, **então** vê um card por setor com nome, tipos de propriedade, situação e quantidade de cargos, com paginação e o botão fixo **Adicionar setor** (só para quem pode cadastrar).
2. **Dado** nenhum resultado para a busca, **quando** a lista é exibida, **então** aparece o estado "sem resultados" com **Limpar busca** (VINC 08.26).
3. **Dado** a seleção "Cargos do setor" (VINC 08.29), **quando** a pessoa muda as marcas, **então** valem o contador "X de Y selecionados", o selo de cada item mudado (DEC-064 q1), a quantidade de mudanças no botão, "Cancelar" (VINC 08.30), "Alterações salvas" (VINC 08.32) e "Descartar alterações" (VINC 08.39), como nos cenários 4 e 5 da história 1.
4. **Dado** nenhum cargo marcado, **quando** a pessoa salva, **então** aparece a confirmação de que o setor vai ficar sem cargos (VINC 08.31), com **Salvar mesmo assim** e **Voltar**, sem gravar nada antes dela; **Salvar mesmo assim** grava a lista vazia, que é permitida, e **Voltar** fecha a confirmação sem gravar (DEC-064 q2).
5. **Dado** um cargo retirado que tem ocupantes ativos no setor, **quando** a pessoa salva, **então** nada muda e aparece o bloqueio (VINC 08.41) com os cargos que impediram a retirada e a quantidade de ocupantes de cada um (`RN-ORG-203`) e **Entendi** (esclarecimento de 2026-12-09); convites pendentes são cancelados e não impedem.
6. **Dado** conflito de edição, **quando** a pessoa salva, **então** aparece "Esta lista foi alterada" com **Atualizar e revisar** (VINC 08.40).
7. **Dado** um setor inativo, **quando** a pessoa tenta gravar cargos, **então** nada muda e aparece "Este setor está inativo" (VINC 08.42).
8. **Dado** a seleção "Cargos do setor" (VINC 08.29), **quando** é exibida, **então** mostra todos os cargos ativos do catálogo, com os do setor marcados; "+ Adicionar cargo", só para quem pode cadastrar cargo, abre direto o cadastro de cargo e volta com o cargo novo marcado e o aviso "Cargo cadastrado e marcado. Salve para aplicar.", sem gravar (VINC 08.34); sem nenhum cargo ativo, aparece "Nenhum cargo ativo no catálogo" com **Adicionar cargo** (VINC 08.36) (esclarecimento de 2026-12-09).

---

### História de usuário 3 - Definir o cargo superior de um cargo (Prioridade: P1)

Quem tem permissão filtra a lista de cargos, abre um cargo, vê a árvore de cargos e escolhe o cargo superior ou deixa o cargo no topo, e salva só o cargo superior.

**Por que esta prioridade**: a árvore de cargos já está pronta no backend e no contrato, e as travas de convite e de transferência dependem dela.

**Teste independente**: abrir um cargo, escolher outro cargo ativo como superior e salvar; a lista mostra o novo cargo superior.

**Cenários de aceite**:

1. **Dado** a lista de cargos (VINC 08.44), **quando** é exibida, **então** cada card mostra nome, "Cargo superior: <cargo>" ou "Sem cargo superior", situação e a quantidade de perfis, com busca, **Filtros**, paginação e o botão fixo **Adicionar cargo** (só para quem pode cadastrar).
2. **Dado** a tela "Cargo superior — <cargo>" (VINC 08.50), **quando** é aberta, **então** mostra o bloco "Árvore de cargos" e o seletor (VINC 08.51), que oculta o próprio cargo e os cargos abaixo dele (DEC-014) e oferece a opção "Sem cargo superior".
3. **Dado** uma escolha, **quando** a pessoa muda o cargo superior, **então** o botão mostra "Salvar alterações (N)" (VINC 08.52 e, sem cargo superior, VINC 08.53), salvar não envia perfis nem o nome do cargo, e ao fim aparece "Alterações salvas" (VINC 08.54).
4. **Dado** que a árvore mudou depois de a tela abrir e o cargo escolhido passou a formar ciclo, **quando** a pessoa salva, **então** nada muda e o erro aparece no campo (VINC 08.55), com o botão de salvar desabilitado.
5. **Dado** um cargo escolhido que ficou inativo, **quando** a pessoa salva, **então** nada muda e o erro aparece no campo (VINC 08.56), com o botão de salvar desabilitado.
6. **Dado** nenhum outro cargo cadastrado, **quando** a pessoa abre o seletor, **então** aparece "Nenhum cargo disponível" com **Adicionar cargo** (VINC 08.57).

---

### História de usuário 4 - Cadastros de setor e de cargo abertos pelos botões de adicionar (Prioridade: P2)

Os botões de adicionar de Vínculos abrem os mesmos cadastros de setor e de cargo das telas de Estrutura Organizacional, em duas etapas (Dados e Revisão), sem vínculos.

**Por que esta prioridade**: segue o conjunto de frames decidido no FR-020 e não bloqueia a edição dos vínculos.

**Teste independente**: tocar em **Adicionar setor** ou **Adicionar cargo** e concluir o cadastro.

**Cenários de aceite**:

1. **Dado** o cadastro de setor, **quando** é aberto, **então** mostra "Etapa X de 2" (Dados e Revisão), nome e tipo do setor, "Rascunho salvo" e barra de ação fixa, sem a etapa de cargos (SET 06.21 a 06.31, da SPEC-006).
2. **Dado** o cadastro de cargo, **quando** é aberto, **então** mostra as mesmas etapas, com nome, ao menos um perfil e descrição, sem setor (CARG 07.14 a 07.26, da SPEC-007, com os perfis no CARG 07.15).
3. **Dado** o botão fixo de adicionar das listas de Vínculos ou o "+ Adicionar setor" e o "+ Adicionar cargo" das seleções, **quando** é tocado, **então** abre o mesmo cadastro aberto pelas telas de setores e de cargos.
4. **Dado** o cadastro aberto pelo "+ Adicionar" de uma seleção, **quando** a pessoa o conclui, **então** volta à seleção com o item recém-cadastrado já marcado (VINC 08.13 e 08.34), e a gravação só acontece em **Salvar alterações** (esclarecimento de 2026-12-09).

---

### História de usuário 5 - Registrar as decisões sobre as divergências dos frames (Prioridade: P2)

UX e Produto decidem cada divergência entre os frames revisados e as fontes aprovadas, e a decisão é registrada no acervo, para que as telas acima tenham uma única fonte.

**Por que esta prioridade**: as pendências abaixo travam partes das histórias 1 a 4.

**Teste independente**: cada divergência da lista tem decisão, quem decidiu e a data, registrada na especificação de Vínculos, na FEAT-ORG-008 e no Conteúdo e Mensagens — Vínculos.

**Cenários de aceite**:

1. **Dado** a lista de divergências, **quando** UX e Produto decidem, **então** ficam registrados: a fonte única da edição dos setores do tipo; o conteúdo do card de cargo e a opção "Sem cargo superior"; o fluxo de "Adicionar" nas seleções; e o texto dos avisos VINC 08.20, VINC 08.41 e VINC 08.08.
2. **Dado** que um documento aprovado mude, **quando** a alteração é feita, **então** ela é feita no próprio arquivo, nesta branch, e aprovada pelo merge do PR.

---

### Casos de borda

- Pessoa só com leitura do tipo: a seleção abre só para consulta, com as caixas desabilitadas e sem "Salvar" nem "Cancelar" (seção 4 da especificação de Vínculos; VINC 08.12 e 08.33).
- Sem permissão de leitura ao chegar por link: estado "sem permissão", com o título mantido e o conteúdo trocado pelo aviso (VINC 08.05, 08.17, 08.28, 08.38, 08.49 e 08.60).
- Setor ou cargo inativo: não é oferecido para marcação.
- Falha do serviço na gravação, inclusive Serviço de Usuários indisponível em retirada de cargo (HTTP 503): nada é dado como salvo, e a pessoa pode tentar de novo pelo mesmo botão; a seleção permanece na tela (VINC 08.21). Sem conexão, as marcações ou a escolha continuam na tela (VINC 08.22, 08.43 e 08.61).
- Setor inexistente ou não permitido ao salvar os setores do tipo (HTTP 400 e 403): nada muda, com as mensagens da seção 4.5 de Estrutura Organizacional.
- Quantidade de mudanças zero: "Salvar alterações" não fica habilitado.
- Perfis dos cargos: a revisão não deve remover o que já existe de perfis em Vínculos até a decisão sobre Perfis.

## Requisitos *(obrigatório)*

### Requisitos funcionais

- **FR-001**: O aplicativo DEVE mostrar as telas de Propriedades (tipo e setores do tipo), de Setores (lista e cargos do setor) e de Cargos (lista e cargo superior) iguais aos frames revisados, com todos os estados da seção "Telas e frames do Figma".
- **FR-002**: Em cada seleção, o aplicativo DEVE mostrar todos os itens ativos (setores ativos, ou cargos ativos do catálogo), com os vinculados marcados e o contador "X de Y selecionados", mais o item vinculado que ficou inativo, marcado, para poder ser desmarcado; e a gravação DEVE enviar sempre a lista completa de itens marcados (VINC 08.06 e 08.29, esclarecimento de 2026-12-09).
- **FR-003**: A barra de ação fixa DEVE mostrar **Cancelar** e **Salvar alterações (N)**, com N igual à quantidade de mudanças em relação à lista carregada, e o salvar DEVE ficar desabilitado sem mudanças.
- **FR-004**: Em Propriedades, a gravação DEVE acontecer só depois do aviso de que a troca vale para todo o tipo, e a seleção DEVE ter ao menos um setor marcado.
- **FR-005**: O aplicativo DEVE oferecer **Limpar seleção** nos setores do tipo.
- **FR-006**: Salvar com sucesso DEVE mostrar "Alterações salvas", e cancelar ou sair com alterações DEVE pedir "Descartar alterações?".
- **FR-007**: Uma gravação sobre versão desatualizada dos setores do tipo ou dos cargos do setor DEVE ser recusada com o aviso "Esta lista foi alterada" e **Atualizar e revisar**, sem sobrescrever a alteração de outra pessoa.
- **FR-008**: Retirada de setor com usuários ativos nas propriedades do tipo, e retirada de cargo com ocupantes ativos no setor, DEVEM ser bloqueadas sem alterar a lista, mostrando o que impediu (propriedades; cargos com a quantidade de ocupantes), com a ação **Entendi** (VINC 08.20 e 08.41, esclarecimento de 2026-12-09). Convites pendentes NÃO DEVEM impedir a retirada, conforme a TASK-DOC-066.
- **FR-009**: A lista de setores e a lista de cargos DEVEM ter busca, **Filtros**, paginação e os estados de vazio e de sem resultados (com **Limpar busca**), e o botão fixo de adicionar só para quem tem permissão de cadastro, com o texto do frame VINC 08.xx ou, se o frame não o mostrar, "Adicionar setor" ou "Adicionar cargo", sem copiar o "Cadastrar setor" da SPEC-006 (DEC-064 q3).
- **FR-010**: Na tela do cargo superior, o seletor DEVE ocultar o próprio cargo e os cargos abaixo dele, oferecer "Sem cargo superior", e a gravação DEVE enviar só o cargo superior, sem perfis nem nome.
- **FR-011**: Escolher cargo que forma ciclo ou cargo inativo DEVE mostrar o erro no campo e desabilitar o salvar, sem alterar a árvore.
- **FR-012**: Os cadastros de setor e de cargo abertos pelos botões de adicionar DEVEM ser os mesmos abertos pelas telas de setores e de cargos, em duas etapas, sem vínculos, conforme a decisão do FR-020.
- **FR-013**: Quem não tem a permissão de edição do tipo DEVE ver a seleção só para consulta; quem não tem a de leitura DEVE ver o estado "sem permissão", sem o nome técnico da permissão.
- **FR-014**: As telas DEVEM consumir só as operações do contrato oficial e tratar o cargo como `jobTitle`, sem regra de negócio no cliente além da validação de resposta rápida.
- **FR-015**: A TASK-ORG-033 e a TASK-ORG-046 deixam de existir como Tasks separadas, substituídas por esta spec; a edição dos setores do tipo tem uma única tela de origem, definida no FR-019.
- **FR-016**: As decisões sobre as divergências dos frames DEVEM ser registradas na especificação de UX/UI — Vínculos, na FEAT-ORG-008 e no Conteúdo e Mensagens — Vínculos, com quem decidiu e a data; documentos aprovados são alterados no próprio arquivo, nesta branch.
- **FR-017**: Enquanto a fonte da quantidade de propriedades do tipo (VINC 08.01 e VINC 08.08) não for decidida, nem o card nem o aviso de alcance mostram a quantidade. O aviso de alcance segue o VINC 08.08 (cenário 3 da história 1), com o texto sem a quantidade, até a resposta da UX/UI na DEC-033 q1.
- **FR-018**: O "+ Adicionar setor" e o "+ Adicionar cargo" nas seleções (setores do tipo e cargos do setor) DEVEM abrir direto o cadastro de setor ou de cargo, e só aparecer para quem pode concluir esse cadastro. Ao concluir, o aplicativo DEVE voltar à seleção com o item recém-cadastrado marcado, as marcas anteriores mantidas e o aviso "Setor cadastrado e marcado. Salve para aplicar." ou "Cargo cadastrado e marcado. Salve para aplicar." (VINC 08.13 e 08.34), sem gravar; cancelar o cadastro volta sem marcar nada. A gravação continua exigindo **Salvar alterações**, com o aviso de alcance no caso do tipo (esclarecimento de 2026-12-09 e DEC-045 q1, Bee, 2026-12-09, que retomam a DOC-071 q4 e a resposta de 2026-11-27).
- **FR-019**: A edição dos setores do tipo DEVE ter como fonte única a tela de Vínculos → Propriedades (VINC 08.06 e VINC 08.08), sem edição de setores na tela de propriedade, como a TASK-ORG-018 entregou. A antiga tela de setores do tipo dentro de Propriedades NÃO DEVE ser implementada (sessão de clarificação de 2026-11-27 e DOC-071 q5).
- **FR-020**: Os cadastros de setor e de cargo abertos por Vínculos DEVEM ser os mesmos das telas de Setores e de Cargos (SPEC-006 e SPEC-007): o de setor pede nome e tipo, sem cargos; o de cargo pede nome, ao menos um perfil (sem o `admin`) e descrição opcional, sem setor (`RN-ORG-107`, `RN-ORG-201`, ADR-030). Valem os frames SET 06.21 a 06.31 e CARG 07.14 a 07.26, este com o campo de perfis no CARG 07.15 (sessão de clarificação de 2026-11-27).
- **FR-021**: Nas seleções (setores do tipo e cargos do setor), cada item mudado em relação à lista carregada DEVE mostrar o selo "Adicionado" ou "Retirado", e o item recém-cadastrado, o selo "Novo" (VINC 08.07, 08.11, 08.13, 08.30 e 08.34), sem mudança de contrato ([DEC-064](https://suricatotask.lovable.app/decisoes) q1).
- **FR-022**: Salvar os cargos do setor sem nenhum cargo marcado DEVE abrir antes a confirmação do VINC 08.31, com **Salvar mesmo assim** e **Voltar**, e nada DEVE ser gravado antes dela (DEC-064 q2).

### Entidades principais

- **Tipo de propriedade**: Sede ou Hotéis; tem a lista de setores ativos disponíveis nas propriedades do tipo.
- **Setor**: unidade da organização, ativa ou inativa, com tipo de setor; tem a lista de cargos do setor.
- **Cargo**: item do catálogo, ativo ou inativo, que pode constar da lista de vários setores; tem no máximo um cargo superior (ou nenhum, no topo da árvore) e uma quantidade de perfis.
- **Lista vinculada**: a seleção completa (setores do tipo ou cargos do setor) com a versão da leitura, usada para recusar edições desatualizadas.

## Critérios de sucesso *(obrigatório)*

### Resultados mensuráveis

- **SC-001**: Quem tem permissão de edição altera os setores de um tipo, da abertura da tela até "Alterações salvas", em até 1 minuto.
- **SC-002**: 100% dos estados listados na seção "Telas e frames do Figma" aparecem na situação correspondente, verificados um a um contra os frames.
- **SC-003**: Em 100% das tentativas de gravar sobre versão desatualizada, a alteração da outra pessoa é preservada.
- **SC-004**: Em 100% das retiradas bloqueadas, a lista não muda e a pessoa vê o que impediu a retirada.
- **SC-005**: Nenhuma escolha de cargo superior que forma ciclo ou cargo inativo é gravada.
- **SC-006**: Os 3 marcadores de clarificação desta spec têm decisão registrada, com a data, na seção Clarificações.

## Premissas

- A TASK-ORG-018 já entregou o menu Vínculos, os serviços, o mock de cliente e os componentes; esta spec só altera o que a revisão de telas muda.
- O contrato oficial de Estrutura Organizacional e a árvore de cargos no backend (TASK-ORG-057) já existem; não há mudança de contrato nem de backend prevista. Se o plano concluir que há, o contrato muda no PR do plano (constituição, princípio II).
- Os bloqueios de retirada dependem da contagem de ocupantes e do cancelamento de convites no Serviço de Usuários, entregues no `org-api` pela SPEC-010; até o merge dela, o aplicativo usa o mock do contrato (ADR-021).
- O tipo Perfis, os perfis do cargo e o menu de tipos ficam fora desta spec; o que já existe de perfis em Vínculos não é removido por ela.
- Pendências do acervo que esta spec não decide e que continuam registradas nas fontes: os filtros das listas de setores e de cargos; o que Vínculos → Cargos mostra a quem só tem uma das leituras; o mecanismo e o texto da notificação de cancelamento de convites. O conteúdo do card de cargo está no cenário 1 da história 3, pela DOC-071 q3 (Bee, 2026-11-15), e o rótulo "Sem cargo superior" foi mantido pela DOC-071 q2 (Bee, 2026-11-10).
- Os frames são os da página SPEC 008 — VÍNCULOS do WIREFRAME, e os dos cadastros, das páginas da SPEC-006 e da SPEC-007; as propriedades visuais valem as do frame.
