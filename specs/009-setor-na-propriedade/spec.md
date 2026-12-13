# Especificação da funcionalidade: Setor dentro da propriedade

**Branch da spec**: `docs/SPEC-009-setor-na-propriedade`

**Tarefa no Suricato**: SPEC-009 — Setor dentro da propriedade (chave provisória `SPEC-NNN`, enquanto o Suricato não der chave à tarefa criada à mão)

**Criada em**: 2026-11-23

**Entrada**: descrição de quem pediu: "Setor dentro da propriedade. Use como base as Tasks TASK-ORG-035, TASK-ORG-063, TASK-ORG-066 (docs/09-tasks/), a referência FEAT-ORG-002 e as decisões já registradas no acervo. Descreva só o que ainda falta fazer, sem repetir o que já está entregue."

## Referências do acervo

O comportamento decidido já está no acervo e **não é repetido aqui**. Esta spec descreve só o que falta entregar: a implementação das operações no serviço de Estrutura Organizacional, a alteração do contrato de Usuários que elas exigem (FR-011) e as telas no aplicativo (o detalhe do setor, PROP 09.03, e a edição dos responsáveis, PROP 09.14), hoje em mock. O histórico do setor na propriedade (PROP 09.30 a 09.41 e HIST 12.26, na página SPEC 012 do Figma) é da SPEC-012 ([PR #148](https://github.com/SURA-Team/SURA/pull/148)) (DEC-020).

- [FEAT-ORG-002 — Vínculo de setores ao tipo de propriedade](../../docs/03-modulos/estrutura-organizacional/features/feat-org-002-vinculo-de-setores-a-propriedade.md), fluxo principal, passo 6, e seção "Pendências" (decisão DOC-068 do Suricato, do Tech Lead).
- [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md): os setores da propriedade vêm do tipo dela; por isso não existe "Inativar setor nesta propriedade".
- [ADR-036 — Permissões dos responsáveis do setor na propriedade](../../docs/02-arquitetura/adrs/ADR-036-permissoes-dos-responsaveis-do-setor-na-propriedade.md): `structures.propertySectorManagers.update` e a perda da responsabilidade ao sair do setor.
- [ADR-008 — Retenção e integridade da auditoria](../../docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md).
- Regras: `RN-ORG-38`, `RN-ORG-41` a `RN-ORG-51`, `RN-ORG-111`, `RN-ORG-164` e `RN-ORG-171` ([Regras de negócio de Estrutura Organizacional](../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md)).
- Contrato oficial já descrito, com `x-sura-status: APROVADO_NAO_IMPLEMENTADO`: `getPropertySector`, `getPropertySectorManagers`, `replacePropertySectorManagers` e o filtro `sectorId` de `listPropertyLinkedUsers` ([Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml)).
- [Especificação de UX/UI — Estrutura Organizacional](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), seção 5.7, e mensagens da seção 4.6.
- Tasks substituídas por esta spec (ADR-039): [TASK-ORG-035](../../docs/09-tasks/frontend/task-org-035-atualizar-o-setor-na-propriedade.md), [TASK-ORG-063](../../docs/09-tasks/backend/task-org-063-setor-na-propriedade.md) e [TASK-ORG-066](../../docs/09-tasks/frontend/task-org-066-integrar-o-setor-na-propriedade-com-a-api.md).

## O que já existe e fica fora desta spec

- Os setores do tipo de propriedade e a edição da lista em Vínculos → Propriedades (FEAT-ORG-002, `replacePropertyTypeSectors`).
- O contrato, as regras e as permissões acima, já aprovados no acervo.
- As telas de propriedades, em mock (TASK-ORG-012).

**Fora do escopo**: "Inativar setor nesta propriedade" e "Exportar dados" do setor (não existem, decisão DOC-068 q11, q13 e q15); alterar os setores de uma única propriedade; novos perfis de permissão; o histórico do setor na propriedade, com as telas PROP 09.30 a 09.41, a exportação em CSV e a gravação de `managersChanged`, que ficam com a SPEC-012 (DEC-020); a foto nas listas de pessoas, que é decidida à parte para todas as listas do SURA (DEC-021 e DEC-025).

## Clarificações

### Sessão 2026-11-27

- Q: A alteração do contrato de Usuários (filtro por setor, contagem de convites pendentes por setor e propriedade, aviso de inativação e transferência) entra nesta spec ou numa spec própria que a antecede? → A: Entra nesta spec, no PR da spec e do plano, antes do código; as SPEC-010 e SPEC-018 esperam o merge dela para usar esse contrato.
- Q: A UX/UI aprova as propostas da seção 5.7 (principal destacado com "Tornar principal"; busca por nome entre os colaboradores do setor; 5 colaboradores no detalhe e "Ver todos" com 20 por página)? → A: Aprova as três primeiras (principal destacado, busca por nome e 5 no detalhe), e "Ver todos" segue o passo de 10 por página das outras listas, em vez de 20.
- Q: No detalhe da propriedade, o que acontece ao tocar num setor e ao tocar no chip "+n setores"? → A: Tocar num setor abre o PROP 05; "+n setores" mostra os demais setores na própria tela do detalhe, sem tela nova. Os estados que faltam nos frames seguem o padrão das telas de propriedades e a UX/UI os desenha antes da implementação.

### Sessão 2026-12-02

- Q: O histórico do setor na propriedade (história 3, FR-006 e o registro no histórico do FR-005 e dos cenários 1 e 9 da história 2) fica nesta spec ou na SPEC-012? → A: Vai para a SPEC-012, que desenha o histórico de toda a estrutura de uma vez e grava `managersChanged` na troca e no encerramento automático do responsável do setor. Esta spec fica com o detalhe, a troca de responsáveis e a auditoria (ADR-008). Até a SPEC-012 ser entregue, "Ver histórico" no PROP 05 fica oculto no modo API. Decisão DEC-020, de Bianca Volpato, em 2026-12-02.
- Q: A lista de colaboradores do setor mostra a foto de cada pessoa? → A: Não nesta spec: mostra as iniciais no avatar, o nome e o cargo. A foto nas listas de pessoas vale para todas as listas do SURA e é decidida à parte (DEC-025). Decisão DEC-021, de Bianca Volpato, em 2026-12-02.

### Sessão 2026-12-09

- Q: Nos textos montados para qualquer nome, como a propriedade e o setor aparecem? → A: "da propriedade &lt;nome&gt;" e "do setor &lt;nome&gt;", como nas mensagens de bloqueio; vale também para a SPEC-013 (DEC-078 q1, Bee, 2026-12-09)
- Q: O ícone num círculo de fundo nos pop-ups entra nesta spec? → A: Não. Vira um Retoque à parte, para todos os pop-ups, fora desta spec e da SPEC-013 (DEC-078 q7, Bee, 2026-12-09)
- Q: Quem atualiza a seção 5.7 da especificação de UX/UI de Estrutura Organizacional com os frames PROP 09? → A: A UX/UI (DEC-078 q8, Bee, 2026-12-09)
- Q: Os textos de conflito, propriedade inativa e serviço indisponível da edição dos responsáveis (PROP 09.24, 09.25 e 09.27) estão validados? → A: Sim; ficam validados, e a seção 4.6 do Conteúdo e Mensagens de Estrutura Organizacional é atualizada com eles pela UX/UI (DEC-078 q9, Bee, 2026-12-09)

## Dependências entre specs

Dependências declaradas neste `spec.md` com specs que ainda não têm merge na `dev`:

- SPEC-013 — Responsáveis de propriedade e de setor: o aviso de transferência e de inativação de usuário vem das operações internas `checkUserPropertyManagerChange` e `applyUserPropertyManagerChange` da SPEC-013, que esta spec estende depois do merge dela (FR-011) (confirmar na trilha de specs).
- SPEC-012 — Histórico da estrutura: o histórico do setor na propriedade (HIST 12.26 e PROP 09.30 a PROP 09.41, na página SPEC 012) e a gravação de `managersChanged` são entregues por ela (DEC-020; FR-005 e FR-006); até lá, o acesso ao histórico fica oculto no modo API (confirmar na trilha de specs).

## Telas e frames do Figma

Frames da página SPEC 009 — SETOR NA PROPRIEDADE, seção Mobile, do arquivo WIREFRAME ([página](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-4590)). Os frames trazem os textos e os estados de cada tela (constituição, princípio VII); esta spec não copia propriedades visuais. As mensagens de conflito, propriedade inativa e indisponível da edição dos responsáveis (PROP 09.24, 09.25 e 09.27) estão validadas, e a UX/UI as leva à seção 4.6 do Conteúdo e Mensagens de Estrutura Organizacional ([DEC-078](https://suricatotask.lovable.app/decisoes) q9). Nos textos montados com um nome, a tela usa "da propriedade &lt;nome&gt;" e "do setor &lt;nome&gt;", como nas mensagens de bloqueio (DEC-078 q1). O ícone num círculo de fundo nos pop-ups é um Retoque à parte, fora desta spec (DEC-078 q7).

| Tela | Frames | Estados que se aplicam | Depende de |
| --- | --- | --- | --- |
| Setores na propriedade | [PROP 09.01 · Setores em chips](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-4593), [PROP 09.02 · "+4 setores" aberto](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-4666) | Preenchido | — |
| Detalhe do setor | [PROP 09.03 · Detalhes (preenchido)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-4732), [PROP 09.04 · Sem responsável específico](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-4884), [PROP 09.05 · Ver todos os colaboradores](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-5028), [PROP 09.06 · Só leitura](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-5174) | Preenchido, sem responsável específico (vale o da propriedade), sem permissão de editar | SPEC-013 (confirmar na trilha) |
| Detalhe, estados | [PROP 09.07 · Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-5314), [PROP 09.08 · Sem colaboradores](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-5377), [PROP 09.09 · Erro ao carregar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-5477), [PROP 09.10 · Não encontrado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-5529), [PROP 09.11 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-5581), [PROP 09.12 · Serviço indisponível](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-5633), [PROP 09.13 · Sem conexão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-5752) | Carregamento, vazio (sem colaboradores), erro, setor ou propriedade não encontrados, sem permissão, indisponível (503), offline | — |
| Ver todos e busca, estados | [PROP 09.42 · Ver todos — Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3257-41353), [PROP 09.43 · Ver todos — Vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3257-41483), [PROP 09.44 · Ver todos — Erro ao carregar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3257-41590), [PROP 09.45 · Ver todos — Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3257-41702), [PROP 09.46 · Ver todos — Serviço indisponível](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3257-41814), [PROP 09.47 · Ver todos — Sem conexão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3257-41926), [PROP 09.48 · Editar responsáveis — Busca sem resultados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3257-42037) | Carregamento, vazio, erro, sem permissão, indisponível (503), offline, sem resultados da busca | — |
| Editar responsáveis | [PROP 09.14 · Inicial](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-5904), [PROP 09.15 · Buscar colaborador](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-6011), [PROP 09.16 · Com alterações](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-6116), [PROP 09.17 · Limite de 5](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-6231), [PROP 09.18 · Principal obrigatório](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-6373), [PROP 09.19 · Lista vazia](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-6477) | Inicial (lista atual), preenchido (edição), erro de validação (limite de 5, principal obrigatório), vazio (vale o responsável da propriedade) | SPEC-013 (confirmar na trilha) |
| Editar responsáveis, estados | [PROP 09.20 · Pessoa fora do setor](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-6603), [PROP 09.21 · Descartar alterações](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-6732), [PROP 09.22 · Salvando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-6737), [PROP 09.23 · Alterações salvas](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-6854), [PROP 09.24 · Lista alterada (conflito)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-7026), [PROP 09.25 · Propriedade inativa](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-7038), [PROP 09.26 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-7050), [PROP 09.27 · Serviço indisponível](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-7062), [PROP 09.28 · Erro ao salvar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-7182), [PROP 09.29 · Sem conexão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-7302) | Erro de validação (pessoa fora do setor), confirmação de descarte, carregamento (salvando), sucesso, conflito de edição (412), propriedade inativa, sem permissão, indisponível (503), erro, offline | SPEC-013 (confirmar na trilha) |
| Histórico do setor (da SPEC-012, DEC-020; frames na [página SPEC 012 — HISTÓRICO DA ESTRUTURA](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3136-4590), seção "Histórico do setor na propriedade") | [HIST 12.26 · Setor na propriedade — Detalhe com acesso ao histórico](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3346-5038), [PROP 09.30 · Preenchido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3167-6375), [PROP 09.31 · Filtros](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3167-6496), [PROP 09.32 · Filtrado (trocas de responsáveis)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3167-6659), [PROP 09.33 · Exportando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3167-6749), [PROP 09.34 · Exportação concluída](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3167-6870), [PROP 09.35 · Erro na exportação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3167-7000), [PROP 09.36 · Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3167-7119), [PROP 09.37 · Vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3167-7211), [PROP 09.38 · Sem resultados do filtro](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3167-7278), [PROP 09.39 · Erro ao carregar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3167-7353), [PROP 09.40 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3167-7427), [PROP 09.41 · Sem conexão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3167-7485) | Fora desta spec: a entrada e os estados são da SPEC-012 | SPEC-012 (confirmar na trilha) |

Componentes do Design System: os mesmos das telas de propriedades já entregues (TASK-ORG-012), citados pelo nome nos frames.

> **Histórico do setor:** os frames do detalhe desta página (PROP 09.03 e seguintes) não mostram o acesso "Histórico do setor nesta propriedade", e a edição (PROP 09.14 a 09.23) não fala em histórico. O acesso está desenhado no HIST 12.26 e os frames do histórico, PROP 09.30 a 09.41, ficam na página SPEC 012, porque o histórico é da SPEC-012 (DEC-020). Os nomes PROP 09.xx foram mantidos para os links continuarem valendo.

> **Frame sem requisito:** o PROP 09.05 ("Ver todos") tem o campo "Buscar colaborador", e o PROP 09.02 tem "Mostrar menos" para recolher os setores de "+n setores". A busca por nome da spec é só na edição dos responsáveis (FR-012). Decidido na [DEC-076](https://suricatotask.lovable.app/decisoes), em 2026-12-09: os dois ficam fora desta spec, e a UX/UI os tira dos frames; se a PO os quiser, entram numa spec de continuação.

## Cenários de usuário e testes

### História de usuário 1 - Ver o setor dentro da propriedade (Prioridade: P1)

O colaborador abre uma propriedade, toca num setor e vê o "Detalhes do setor" com dados reais: situação, responsáveis específicos, colaboradores e cargos.

**Por que esta prioridade**: é a base da tela de edição e a primeira ligação do aplicativo com a API real neste fluxo.

**Teste independente**: com a propriedade e o setor existentes, abrir o detalhe no modo API e conferir os dados contra o que o serviço devolve, sem usar o mock.

**Cenários de aceite**:

1. **Dado** um setor do tipo da propriedade com colaboradores, **quando** o colaborador com `structures.properties.read` e `users.links.read` abre o detalhe, **então** vê a situação "Com colaboradores", os responsáveis específicos (com o principal), os colaboradores (iniciais no avatar, nome e cargo abaixo do nome) e a quantidade de cargos ativos do setor (`RN-ORG-164`), como no PROP 09.03. Sem `users.links.read`, a contagem e a situação não aparecem, e a lista mostra a mensagem de sem permissão ([DEC-059](https://suricatotask.lovable.app/decisoes); [DEC-057](https://suricatotask.lovable.app/decisoes), q6 e q9).
2. **Dado** um setor sem responsável específico, **quando** abre o detalhe, **então** a tela indica que vale o responsável da propriedade (`RN-ORG-46` e `RN-ORG-48`), como no PROP 09.04.
3. **Dado** mais colaboradores do que cabem no detalhe, **quando** toca em "Ver todos", **então** vê a lista completa paginada dos colaboradores do setor naquela propriedade (PROP 09.05, com os estados nos PROP 09.42 a 09.47).
4. **Dado** um setor que não é do tipo da propriedade ou que não existe, **quando** o detalhe é pedido, **então** o colaborador vê a mensagem de setor ou propriedade não encontrados (PROP 09.10), e nada é exibido.
5. **Dado** um colaborador sem `structures.properties.read` para aquela propriedade, **quando** tenta abrir o detalhe, **então** é recusado (HTTP 403, ADR-019) e vê a tela de sem permissão (PROP 09.11).
6. **Dado** o detalhe da propriedade com setores em chips, **quando** o colaborador toca num setor, **então** abre o detalhe do setor (PROP 09.03); **e** ao tocar em "+n setores", os demais setores aparecem na própria tela do detalhe, também em chips que abrem o PROP 09.03, sem tela nova (PROP 09.01 e 09.02).

---

### História de usuário 2 - Trocar os responsáveis do setor na propriedade (Prioridade: P1)

Quem tem `structures.propertySectorManagers.update` abre "Editar responsáveis" (PROP 09.14), define de 0 a 5 responsáveis específicos entre os colaboradores do setor naquela propriedade, marca o principal e salva.

**Por que esta prioridade**: é a única ação de alteração do setor na propriedade e a razão de a tela existir.

**Teste independente**: trocar a lista de responsáveis e reabrir o detalhe, que mostra a nova lista; a auditoria registra a troca.

**Cenários de aceite**:

1. **Dado** um setor com colaboradores, **quando** o colaborador autorizado escolhe até 5 responsáveis, define o principal e salva, **então** o detalhe passa a mostrar a nova lista, com o aviso do PROP 09.23, e a troca fica na auditoria (ADR-008).
2. **Dado** a lista de responsáveis com um único nome, **quando** salva, **então** esse responsável é o principal (`RN-ORG-44`).
3. **Dado** que o principal foi removido e restam outros, **quando** tenta salvar, **então** a tela exige escolher o novo principal antes (`RN-ORG-38` e `RN-ORG-47`), como no PROP 09.18.
4. **Dado** a lista vazia, **quando** salva, **então** o setor passa a valer o responsável da propriedade (`RN-ORG-46`), como avisa o PROP 09.19.
5. **Dado** mais de 5 responsáveis, **ou** a mesma pessoa repetida, **ou** alguém que não é colaborador do setor naquela propriedade, **quando** envia, **então** nada é alterado, e a tela mostra o erro de validação (HTTP 400, ADR-011), como nos PROP 09.17 e 09.20.
6. **Dado** que a lista foi alterada por outra pessoa durante a edição, **quando** salva, **então** a alteração é recusada (HTTP 412), a tela avisa e oferece atualizar a tela (PROP 09.24).
7. **Dado** um colaborador com `structures.properties.read`, mas sem `structures.propertySectorManagers.update`, **quando** abre o detalhe, **então** não vê a ação de editar responsáveis (PROP 09.06), e o serviço recusa a troca (HTTP 403, PROP 09.26).
8. **Dado** uma propriedade inativa, **quando** a troca é enviada, **então** é recusada com `PROPERTY_ALREADY_INACTIVE`, e a tela informa o motivo (PROP 09.25).
9. **Dado** um responsável específico que é transferido para fora do setor ou da propriedade, **quando** a transferência é concluída, **então** a responsabilidade dele é encerrada (ADR-036, item 4).

---

### Casos de borda

- Setor sem colaboradores na propriedade: o selo "Com colaboradores" não aparece (`withoutCollaborators`) e, no detalhe da propriedade, o setor fica oculto até alguém ser transferido ou convidado para ele (DOC-068 q5 e q13).
- Convite pendente no setor naquela propriedade conta para a situação "Com colaboradores" (q13); usa a contagem de convites pendentes por setor e propriedade que o contrato de Usuários já oferece (`pendingInvitationsCount`, em `countSectorUserLinks`).
- Propriedade inativa: sem responsáveis (`RN-ORG-21`); a troca é recusada.
- Setor retirado do tipo de propriedade ou inativado durante a edição: o serviço responde setor não encontrado, e a tela mostra a mensagem do PROP 09.10, com a ação "Voltar à propriedade".
- Serviço de Usuários indisponível ao conferir colaboradores ou nomes: a tela mostra o erro de serviço indisponível (HTTP 503, PROP 09.12, 09.27 e 09.46) e nada é gravado.
- Responsável que é inativado: perde a responsabilidade (`RN-ORG-111`).
- Sem conexão: o aplicativo mostra o estado offline, sem permitir salvar (PROP 09.13, 09.29 e 09.47).

## Requisitos

### Requisitos funcionais

- **FR-001**: O sistema DEVE devolver o detalhe do setor numa propriedade (situação, responsáveis específicos com o principal, indicação de que vale o da propriedade, quantidade de colaboradores ativos e cargos) a quem tem `structures.properties.read`, conforme o contrato. A quantidade de colaboradores, a situação e a lista de colaboradores exigem também `users.links.read` ([DEC-059](https://suricatotask.lovable.app/decisoes)).
- **FR-002**: O sistema DEVE listar os colaboradores do setor numa propriedade, paginados, pelo filtro `sectorId` de `listPropertyLinkedUsers`, com total igual à contagem de colaboradores do detalhe.
- **FR-003**: O sistema DEVE permitir consultar e substituir a lista de responsáveis específicos (de 0 a 5, com um principal quando houver algum), com `If-Match`, só a quem tem `structures.propertySectorManagers.update`, e só com colaboradores do setor naquela propriedade.
- **FR-004**: O sistema DEVE encerrar a responsabilidade específica de quem deixa o setor ou a propriedade ou é inativado (ADR-036, `RN-ORG-111`).
- **FR-005**: O sistema DEVE registrar na auditoria (ADR-008) cada troca de responsáveis. O registro no histórico do setor na propriedade é da SPEC-012 (DEC-020).
- **FR-006**: Removido (DEC-020). A consulta e a exportação do histórico do setor na propriedade são da SPEC-012. Até ela ser entregue, o aplicativo NÃO DEVE mostrar o acesso "Histórico do setor nesta propriedade" no detalhe do setor (PROP 09.03) no modo API; o acesso está desenhado no HIST 12.26, da SPEC-012.
- **FR-007**: O sistema DEVE responder 404 a propriedade ou setor inexistente, ou setor que não é do tipo da propriedade, e 403 a quem não tem a permissão, conforme o contrato e o ADR-019.
- **FR-008**: O aplicativo DEVE mostrar o detalhe do setor (PROP 09.03 a 09.13 e 09.42 a 09.47) e a edição dos responsáveis (PROP 09.14 a 09.29 e 09.48) com dados da API real no modo API, mantendo o mock no modo mock, e DEVE tratar os erros definidos no contrato.
- **FR-009**: O aplicativo DEVE esconder as ações para quem não tem a permissão e NÃO DEVE oferecer "Inativar setor nesta propriedade" nem "Exportar dados" do setor.
- **FR-010**: O aplicativo NÃO DEVE conter a regra de negócio dos responsáveis; pode validar para resposta rápida, mas a regra vale no servidor.
- **FR-011**: O sistema DEVE obter do Serviço de Usuários a lista dos colaboradores por setor, com busca por nome, e a conferência de quem entra na lista de responsáveis do setor (`lookupUsersByIds`). O contrato de Usuários ainda não as oferece, e esta spec DEVE acrescentá-las ao contrato e ao Serviço de Usuários, no PR da spec e do plano, antes do código (sessão de clarificação de 2026-11-27). A contagem de convites pendentes por setor e propriedade já existe no contrato (`pendingInvitationsCount`, em `countSectorUserLinks`). O aviso de transferência e inativação de usuário vem das operações internas `checkUserPropertyManagerChange` e `applyUserPropertyManagerChange` da SPEC-013, que esta spec estende depois do merge dela.
- **FR-012**: A edição dos responsáveis DEVE mostrar o principal destacado, com a ação "Tornar principal", e oferecer busca por nome entre os colaboradores do setor naquela propriedade (sessão de clarificação de 2026-11-27). O detalhe DEVE mostrar 5 colaboradores, e "Ver todos" DEVE paginar no mesmo passo de 10 por página das outras listas do aplicativo (PROP 09.03, 09.05, 09.14 e 09.15).

### Entidades principais

- **Setor na propriedade**: o setor visto numa propriedade, que existe pelo tipo da propriedade; tem situação "Com colaboradores" ou "Sem colaboradores", cargos e colaboradores, e não tem situação própria de inativação.
- **Responsável do setor na propriedade**: colaborador do setor naquela propriedade, de 0 a 5 por setor, com um principal.

## Critérios de sucesso

### Resultados mensuráveis

- **SC-001**: Todos os cenários de aceite das histórias 1 e 2 passam com testes automatizados ou verificação manual descrita no PR de implementação.
- **SC-002**: No modo API, o detalhe do setor (PROP 09.03) e a edição dos responsáveis (PROP 09.14) funcionam sem nenhuma chamada ao mock, e o detalhe deixa de depender do mock nos dois modos.
- **SC-003**: Um colaborador autorizado troca os responsáveis de um setor em até 1 minuto, a partir do detalhe.
- **SC-004**: 100% das trocas de responsáveis aparecem na auditoria.
- **SC-005**: Nenhuma ação "Inativar setor nesta propriedade" ou "Exportar dados" do setor aparece no aplicativo, e a contagem de colaboradores do detalhe é igual à da lista completa.

## Premissas

- No MVP o único perfil é o `admin`, com todas as permissões sem escopo (ADR-036 e ADR-030); o escopo `property` só é avaliado quando o serviço passar a avaliá-lo.
- Os nomes dos responsáveis vêm de `lookupUsersByIds` do Serviço de Usuários (TASK-DOC-084).
- `reference.manager` traz o responsável único da propriedade, como o contrato está hoje; muda se a TASK-DOC-083 passar a ter vários responsáveis por propriedade.
- A situação de cada setor em `Property.sectors` (para ocultar setores sem colaboradores no detalhe da propriedade) é acréscimo opcional ao contrato, a descrever no plano.
- O detalhe mostra 5 colaboradores e a lista completa de "Ver todos" pagina de 10 em 10, como as outras listas do aplicativo; a proposta de 20 por página da seção 5.7 da especificação de UX/UI não foi adotada, e o ajuste dessa seção é da UX/UI, que a atualiza com os frames PROP 09 (DEC-078 q8).
- A alteração do contrato de Usuários feita por esta spec também serve às SPEC-010 (contagem de convites pendentes) e SPEC-018 (colaboradores vinculados e transferência), que esperam o merge dela para usar o contrato (regra 4 do Spec-Driven Development do AGENTS.md).
- O PR de implementação segue a Definição de Pronto: testes de contrato do serviço conferidos contra o contrato oficial e testes de serviço do aplicativo.
- O dono da spec é o dev responsável no Suricato; a validação é de quem não é o dono.
