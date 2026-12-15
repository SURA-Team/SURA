# Especificação da funcionalidade: Histórico de propriedades, setores e cargos

**Branch da spec**: `feat/SPEC-012-historico-da-estrutura`

**Tarefa no Suricato**: SPEC-012

**Criada em**: 2026-11-23

**Entrada**: descrição de quem pediu: "Histórico de propriedades, setores e cargos. Use o número 012 e o nome curto `historico-da-estrutura` (pasta specs/012-historico-da-estrutura/). Use como base as Tasks TASK-ORG-058 (docs/09-tasks/), a referência FEAT-ORG-006 e as decisões já registradas no acervo. Descreva só o que ainda falta fazer, sem repetir o que já está entregue."

## Referências do acervo

O que já está decidido e documentado não é repetido aqui. Esta spec descreve só o que falta entregar.

- [FEAT-ORG-006 — Histórico de propriedades, setores e cargos](../../docs/03-modulos/estrutura-organizacional/features/feat-org-006-historico-da-estrutura-organizacional.md): atores, ações registradas, fluxo, filtros e critérios de aceite do histórico.
- [ADR-029 — Histórico funcional separado da trilha de auditoria](../../docs/02-arquitetura/adrs/ADR-029-historico-funcional-separado-da-auditoria.md) e [ADR-035 — Histórico da estrutura no detalhe e permissão própria de consulta](../../docs/02-arquitetura/adrs/ADR-035-historico-da-estrutura-no-detalhe-e-permissao-propria.md): onde o histórico fica, ações, 5 alterações no detalhe e permissão `structures.history.read`.
- [ADR-008 — Retenção e integridade da auditoria](../../docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md): a auditoria continua separada e é emitida como hoje.
- Regras `RN-ORG-147` a `RN-ORG-160` (conteúdo, imutabilidade e retenção), `RN-ORG-161` a `RN-ORG-166` (consultas), `RN-ORG-20`, `RN-ORG-23`, `RN-ORG-69` e `RN-ORG-90`, nas [Regras de negócio de Estrutura Organizacional](../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md).
- [Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml): operações `listPropertyHistory`, `listSectorHistory`, `listJobTitleHistory`, `listPropertySectorHistory` e `exportPropertySectorHistory`, campo `Property.history` e schemas `HistoryEntry`, `HistoryChange`, `HistoryActor` e `HistoryAction`, já descritos (TASK-DOC-064 e TASK-DOC-068), ainda não implementados.
- [Especificação de UX/UI — Estrutura Organizacional](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), seções 4.3 ("Ver alterações") e 4.6 (Histórico), e a [Matriz de permissões](../../docs/03-modulos/estrutura-organizacional/matriz-de-permissoes.md).
- Task substituída por esta spec: [TASK-ORG-058](../../docs/09-tasks/backend/task-org-058-operacoes-de-historico.md). Contexto: [TASK-DOC-064](../../docs/09-tasks/documentacao/task-doc-064-historico-e-ver-alteracoes.md) e [TASK-DOC-068](../../docs/09-tasks/documentacao/task-doc-068-decidir-as-acoes-do-setor-na-propriedade.md), do histórico do setor na propriedade.
- Escopo recebido da [SPEC-009](../009-setor-na-propriedade/spec.md) pela DEC-020: a antiga história 3 (consulta e exportação do histórico do setor na propriedade, frames PROP 09.30 a 09.41), o antigo FR-006 e o registro de `managersChanged` na troca e no encerramento automático do responsável do setor na propriedade.

## Situação atual (o que falta)

Já está entregue ou decidido: a Feature Spec, as regras, o ADR-029 e o ADR-035, o contrato das operações de histórico e a especificação de UX/UI. O que falta:

- O `org-api` não grava nem devolve histórico: não existe registro de histórico, nenhuma operação de consulta está implementada e `getProperty` não devolve `history` no formato `HistoryEntry`.
- Os detalhes de propriedade, setor e cargo não mostram o "Histórico recente"; não existem o histórico completo, os filtros nem a exportação do histórico do setor na propriedade; "Ver alterações" no conflito de edição da propriedade já existe, pela comparação da SPEC-005 (FR-021), e o do setor é da SPEC-006.
- Os três pontos do contrato que estavam sem decisão foram resolvidos na seção "Esclarecimentos"; o contrato é ajustado no PR do plano. A última alteração na propriedade e no setor deixou de ser necessária na revisão dos frames de 2026-12-09 (FR-015).

## Esclarecimentos

### Sessão 2026-12-02

- P: Quais vínculos geram um item da ação "Vínculos", e em qual histórico esse item aparece? → R: Três vínculos da estrutura: o setor na propriedade, criado ou encerrado pela mudança dos setores do tipo de propriedade (item no histórico da propriedade e no do setor); o cargo na lista de cargos do setor (item no histórico do setor e no do cargo); e o cargo superior na árvore de cargos (item no histórico do cargo). Os vínculos de colaboradores ficam fora, porque pertencem ao Serviço de Usuários (ADR-016) e têm histórico próprio (FEAT-USER-007). Decisão de Eduardo Kipper em 2026-12-02.
- P: O nome de quem fez a alteração e o nome das referências (responsável, setores) são gravados no item ou consultados no Serviço de Usuários na leitura? → R: Gravados no item, como eram no momento da alteração; a leitura não consulta o Serviço de Usuários, e o item continua mostrando o nome antigo se a pessoa for inativada ou mudar de nome. Segue a decisão de Bianca Volpato de 2026-11-11 sobre `HistoryChange` ("nome da referência no momento da alteração"). Muda formato persistido: decisão de mão única, com ADR. Decisão de Eduardo Kipper em 2026-12-02.
- P: De onde "Ver alterações" lê quem alterou e quando, se quem edita não tem `structures.history.read`? → R: A propriedade e o setor passam a trazer a última alteração (quem fez, com nome, e quando), e "Ver alterações" mostra esse dado ao lado dos campos alterados, que continuam vindo da comparação entre a versão aberta e a atual; com várias edições no meio, aparece a mais recente. O cargo fica fora, porque não tem controle otimista. Cumpre a DOC-064 q3 sem ampliar a permissão de histórico. Decisão de Eduardo Kipper em 2026-12-02.
- P: O histórico do setor na propriedade (tela PROP 05.2, exportação em CSV e gravação de `managersChanged` na troca e no encerramento automático do responsável) fica nesta spec ou na SPEC-009? → R: Nesta spec, que desenha o histórico de toda a estrutura de uma vez. A SPEC-009 fica com o detalhe, a troca de responsáveis e a auditoria (ADR-008). Decisão DEC-020, de Bianca Volpato, em 2026-12-02.
- P: As trocas de responsáveis do setor na propriedade feitas entre a entrega da SPEC-009 e a desta spec entram no histórico? → R: Não. O histórico começa a valer na entrega desta spec, sem preencher itens a partir da auditoria; essas trocas ficam só na auditoria (ADR-008), que continua separada do histórico (ADR-029). Decisão de Bianca Volpato em 2026-12-02, detalhe da DEC-020.
- Referência, sem nova pergunta: o escopo `property` de `structures.history.read` já foi decidido na [SPEC-020](../020-escopo-de-permissoes/spec.md) (FR-009, decisão de Eduardo Kipper em 2026-11-24).

### Sessão 2026-12-09

- P: "Ver alterações" mostra quem fez a última alteração e quando, como pediam o FR-015 e a resposta de 2026-12-02, ou só os campos alterados, como o HIST 12.22? → R: Só os campos alterados, com o valor de quando o colaborador abriu a edição e o da versão atual, como o HIST 12.22. A propriedade e o setor não ganham a última alteração, e quem precisa saber quem alterou e quando consulta o histórico, com `structures.history.read`. Seguir a tela não fere segurança nem contrato: o campo ainda não estava no contrato, e a tela mostra menos dado a quem não tem a permissão. Substitui, nesta spec, a decisão DOC-064 (q3) e a resposta de Eduardo Kipper de 2026-12-02 sobre "Ver alterações"; a decisão no Suricato precisa ser atualizada, e a seção 4.3 da especificação de UX/UI de Estrutura Organizacional também (revisão dos frames do Figma, 2026-12-09).
- P: O histórico do setor na propriedade mostra a entrada e a saída de colaboradores no setor, como o item "Bruno Alves entrou no setor" do PROP 09.30 e a opção "Entradas e saídas" do filtro do PROP 09.31? → R: Não. Vínculos de colaboradores pertencem ao Serviço de Usuários (ADR-016), têm histórico próprio (FEAT-USER-007) e não existem em `HistoryAction` no contrato; seguir a tela mudaria o dado gravado e o contrato. A tela segue o PROP 09.30 e o PROP 09.31 com os itens das ações do FR-013 e das trocas de responsáveis, sem o item de entrada de colaborador e sem a opção "Entradas e saídas" (revisão dos frames do Figma, 2026-12-09).
- P: O filtro do histórico do cargo (HIST 12.12) traz "Cargo superior", mas não a inclusão ou a retirada do cargo da lista de cargos do setor. Como fica? → R: O filtro segue as opções do HIST 12.12. A opção "Cargo superior" filtra a ação Vínculos (`linksChanged`), porque o contrato filtra por ação, e por isso traz também a inclusão e a retirada do cargo da lista de cargos do setor (FR-013). A UX/UI pode trocar o rótulo por um que cubra os dois vínculos, sem mudar a regra (revisão dos frames do Figma, 2026-12-09).
- P: A SPEC-012 continua uma spec só ou se divide? → R: Continua uma spec só. A história 4 ("Ver alterações", P3) vira spec de continuação se travar mais de 3 dias úteis (DEC-069 q1, Bee, 2026-12-09).

## Dependências entre specs

Specs sem merge na `dev` que este `spec.md` declara como dependência:

- SPEC-009 — Setor dentro da propriedade: a troca de responsáveis do setor na propriedade e o encerramento automático, em que esta spec grava o histórico, e o detalhe do setor na propriedade (PROP 09.03) de que o HIST 12.26 parte (Premissas; DEC-020).
- SPEC-006 — Setores: o detalhe do setor, com o "Histórico recente", e a comparação do conflito de edição do setor (histórias 3 e 4).
- SPEC-007 — Cargos: o detalhe do cargo, com o "Histórico recente" (história 3).
- SPEC-010 — Bloqueios de inativação: os efeitos da inativação do setor e da remoção do cargo, que geram itens de vínculo (FR-013).
- SPEC-013 — Vários responsáveis, já na `dev`: a lista de responsáveis gravada em `managersChanged` (FR-016).

## Telas e frames do Figma

Frames da página SPEC 012 — HISTÓRICO DA ESTRUTURA, seção Mobile, do arquivo WIREFRAME ([página](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3136-4590)). Os frames trazem os textos e os estados de cada tela; esta spec não copia propriedades visuais. O histórico do setor na propriedade e a exportação em CSV, recebidos da SPEC-009 pela DEC-020, estão nesta página, na seção "Histórico do setor na propriedade": a entrada pelo detalhe do setor na propriedade ([HIST 12.26 · Setor na propriedade — Detalhe com acesso ao histórico](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3346-5038)) e os frames PROP 09.30 a 09.41, que vieram da página SPEC 009 e mantêm o nome para os links continuarem valendo. O detalhe do setor na propriedade da SPEC-009 ([PROP 09.03 · Setor — Detalhes](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-4732)) não mostra o acesso ao histórico; o HIST 12.26 é esse mesmo detalhe com o acesso.

| Tela | Frames | Estados que se aplicam | Depende de |
| --- | --- | --- | --- |
| Histórico recente nos detalhes | [HIST 12.01 · Propriedade](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3136-4593), [HIST 12.02 · Setor](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3136-4705), [HIST 12.03 · Cargo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3136-4793), [HIST 12.04 · Vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3136-4881), [HIST 12.05 · Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3136-4932), [HIST 12.06 · Erro](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3136-4997), [HIST 12.07 · Sem permissão (bloco oculto)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3136-5053) | Carregamento, vazio, preenchido, erro, sem permissão (o bloco não aparece e nada o substitui) | — |
| Linha do tempo e filtros | [HIST 12.08 · Propriedade — Linha do tempo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3136-5101), [HIST 12.09 · Setor — Linha do tempo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3136-5213), [HIST 12.10 · Cargo — Linha do tempo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3136-5312), [HIST 12.11 · Propriedade — Filtros abertos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3136-5393), [HIST 12.12 · Cargo — Filtros abertos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3136-5496), [HIST 12.13 · Propriedade — Filtrada](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3136-5593) | Preenchido, filtrado | — |
| Estados do histórico | [HIST 12.14 · Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3136-5672), [HIST 12.15 · Vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3136-5754), [HIST 12.16 · Sem resultados no filtro](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3136-5811), [HIST 12.17 · Período inválido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3136-5875), [HIST 12.18 · Erro de carregamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3136-6001), [HIST 12.19 · Serviço indisponível](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3136-6065), [HIST 12.20 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3136-6129), [HIST 12.21 · Erro ao carregar mais](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3136-6193) | Carregamento, vazio, sem resultados no filtro, período inválido, erro, indisponível, sem permissão, erro ao carregar mais | — |
| "Ver alterações" no conflito de edição | [HIST 12.22 · Preenchido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3136-6283), [HIST 12.23 · Erro ao carregar a versão atual](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3136-6355), [HIST 12.24 · Descartar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3136-6429), [HIST 12.25 · Revisar sobre a versão atual](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3136-6434) | Preenchido, erro, confirmação (descartar), revisar | — |
| Histórico do setor na propriedade, com exportação em CSV (seção "Histórico do setor na propriedade") | [HIST 12.26 · Setor na propriedade — Detalhe com acesso ao histórico](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3346-5038), [PROP 09.30 · Preenchido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3167-6375), [PROP 09.31 · Filtros](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3167-6496), [PROP 09.32 · Filtrado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3167-6659), [PROP 09.33 · Exportando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3167-6749), [PROP 09.34 · Exportação concluída](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3167-6870), [PROP 09.35 · Erro na exportação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3167-7000), [PROP 09.36 · Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3167-7119), [PROP 09.37 · Vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3167-7211), [PROP 09.38 · Sem resultados do filtro](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3167-7278), [PROP 09.39 · Erro ao carregar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3167-7353), [PROP 09.40 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3167-7427), [PROP 09.41 · Sem conexão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3167-7485) | Entrada pelo detalhe, carregamento, preenchido, vazio, sem resultados do filtro, erro, exportando, exportação concluída, erro na exportação, sem permissão, offline | SPEC-009 (confirmar na trilha) |

Componentes do Design System, pelo nome: "HIST / Item da linha do tempo", "HIST / Ícone do evento" e "HIST / Filtros do histórico".

> **Divergência resolvida:** vale o HIST 12.22: "Ver alterações" mostra só os campos alterados, sem quem fez a última alteração nem quando, e a propriedade e o setor não ganham esse dado (FR-015). Seguir a tela não fere segurança nem contrato e substitui a decisão DOC-064 (q3) nesta spec (Esclarecimentos, sessão 2026-12-09).

> **Divergência resolvida:** vale a regra (FR-013 e ADR-016): vínculos de colaboradores não entram neste histórico, porque mudariam o dado gravado e o contrato. O PROP 09.30 e o PROP 09.31 valem sem o item "Bruno Alves entrou no setor" e sem a opção "Entradas e saídas" do filtro.

> **Divergência resolvida:** valem as opções do HIST 12.12, e o contrato decide o resultado: "Cargo superior" filtra a ação Vínculos (`linksChanged`), que no cargo inclui também a inclusão e a retirada da lista de cargos do setor (FR-013). Um rótulo que cubra os dois vínculos fica a critério da UX/UI.

## Cenários de usuário e testes

### História de usuário 1 - O sistema grava o histórico de cada alteração (Prioridade: P1)

Cada alteração de propriedade, setor e cargo que a FEAT-ORG-006 define como ação (cadastro, edição, inativação, reativação, troca de responsáveis, vínculos) passa a gerar um item de histórico, com responsável, data e hora, valores anteriores e novos e motivo, quando houver.

**Por que esta prioridade**: sem o registro, nenhuma consulta ou tela tem o que mostrar, e o histórico não pode ser reconstruído depois.

**Teste independente**: alterar um registro e conferir o item gravado, sem tela alguma.

**Cenários de aceite**:

1. **Dado** uma propriedade existente, **quando** um dado cadastral é editado, **então** existe um item de edição com o campo, o valor anterior, o novo, o responsável e a data e hora.
2. **Dado** um setor ou cargo, **quando** o nome muda, **então** o item de edição registra a troca de nome.
3. **Dado** um registro, **quando** é inativado ou reativado, **então** o item correspondente é gravado.
4. **Dado** uma troca de responsáveis (inclusive do setor na propriedade), **então** o item de troca de responsáveis é gravado; **dado** um responsável específico do setor na propriedade que é transferido para fora do setor ou da propriedade, ou inativado, **quando** a responsabilidade dele é encerrada automaticamente (ADR-036, item 4, e `RN-ORG-111`), **então** o item `managersChanged` também é gravado no histórico do setor naquela propriedade.
5. **Dado** uma alteração recusada por validação de negócio ou bloqueada, **então** nenhum item de histórico é gravado.
6. **Dado** uma alteração que falha, **então** nenhum item fica gravado sem a alteração, e nenhuma alteração fica sem o item.
7. **Dado** um item gravado, **quando** alguém tenta alterá-lo ou excluí-lo, **então** a tentativa é impedida, inclusive pela conta com que a aplicação acessa o histórico.
8. **Dado** a alteração, **então** a trilha de auditoria continua sendo emitida como hoje, independente do histórico.
9. **Dado** a mudança dos setores de um tipo de propriedade, **quando** ela cria ou encerra o setor numa propriedade, **então** o item de vínculos é gravado no histórico dessa propriedade e no do setor; **dado** a inclusão ou a retirada de um cargo da lista de cargos do setor, **então** o item é gravado no histórico do setor e no do cargo; **dado** a troca do cargo superior, **então** o item é gravado no histórico do cargo.

---

### História de usuário 2 - O Administrador consulta o histórico completo, com filtros (Prioridade: P1)

O colaborador com `structures.history.read` abre o histórico completo do registro, da alteração mais recente para a mais antiga, e filtra por período e tipo de ação.

**Por que esta prioridade**: é o objetivo da FEAT-ORG-006.

**Teste independente**: consultar o histórico de um registro com alterações conhecidas, com e sem filtros.

**Cenários de aceite**:

1. **Dado** um registro com alterações, **quando** o histórico completo é aberto, **então** os itens aparecem do mais recente ao mais antigo, com data e hora, quem fez, ação, campos com valor anterior e novo e motivo (HIST 12.08 a 12.10).
2. **Dado** o filtro por período ou por tipo de ação (HIST 12.11 a 12.13), **então** só as alterações que atendem a ele aparecem; sem resultado, aparece o estado "sem resultados" (HIST 12.16). No histórico do cargo, a opção "Cargo superior" (HIST 12.12) filtra a ação Vínculos e traz também a inclusão e a retirada do cargo da lista de cargos do setor.
3. **Dado** um período inválido, **então** o estado de período inválido é mostrado (HIST 12.17) e a consulta não é feita.
4. **Dado** um colaborador sem `structures.history.read`, **quando** tenta o histórico completo, **então** é informado da falta de permissão (HIST 12.20).
5. **Dado** qualquer consulta, **então** nenhum item de histórico é criado (`RN-ORG-153`).
6. **Dado** o histórico do setor na propriedade (PROP 09.30), **então** ele traz os itens do setor e as trocas de responsáveis daquela propriedade, do mais recente ao mais antigo, no mesmo formato do histórico da propriedade (seção 4.6 da especificação de UX/UI), sem entradas e saídas de colaboradores no setor, nem como item nem como opção do filtro (PROP 09.31; FR-013); **quando** o colaborador toca em exportar, **então** recebe um CSV com as colunas do contrato e os mesmos filtros, sem paginação (PROP 09.33 a 09.35); **dado** um colaborador sem `structures.history.read`, **então** a ação "Ver histórico" não aparece no detalhe do setor na propriedade (HIST 12.26, sem o acesso).
7. **Dado** um colaborador com `structures.history.read` só com escopo `property`, **quando** consulta o histórico da própria propriedade ou do setor nela, **então** vê o histórico; **quando** consulta o de outra propriedade, de um setor ou de um cargo, **então** recebe a recusa por falta de permissão (FR-009 da SPEC-020).

---

### História de usuário 3 - "Histórico recente" nos detalhes (Prioridade: P2)

Os detalhes da propriedade, do setor e do cargo mostram as 5 alterações mais recentes a quem tem a permissão.

**Por que esta prioridade**: depende do registro e da consulta (histórias 1 e 2).

**Teste independente**: abrir o detalhe com e sem a permissão.

**Cenários de aceite**:

1. **Dado** um colaborador com `structures.history.read`, **quando** abre o detalhe, **então** vê as 5 alterações mais recentes e o acesso ao histórico completo (HIST 12.01 a 12.03).
2. **Dado** um colaborador sem a permissão, **então** o bloco não aparece, nenhum aviso o substitui e a propriedade não traz o campo `history` (HIST 12.07).
3. **Dado** um registro sem alterações além do cadastro, **então** o bloco mostra o estado vazio (HIST 12.04) ou o item de cadastro (HIST 12.01).

---

### História de usuário 4 - "Ver alterações" no conflito de edição (Prioridade: P3)

No pop-up "Edição em conflito", "Ver alterações" mostra os campos que a outra pessoa alterou, com o valor de quando o colaborador abriu a edição e o da versão atual, e o colaborador descarta ou revisa as próprias mudanças.

**Por que esta prioridade**: completa o conflito de edição já entregue e não depende do registro do histórico; as histórias 1 a 3 entregam mais valor antes. Se travar mais de 3 dias úteis, esta história sai e vira spec de continuação (DEC-069 q1).

**Teste independente**: provocar o conflito (HTTP 412) com duas edições simultâneas.

**Cenários de aceite**:

1. **Dado** o conflito, **quando** o colaborador escolhe "Ver alterações", **então** vê os campos alterados pela outra pessoa, comparando a versão que abriu com a atual (HIST 12.22); se a versão atual não carrega, vê o erro do HIST 12.23.
2. **Dado** o conflito, **então** "Ver alterações" não mostra quem fez a última alteração nem quando (HIST 12.22), não exige `structures.history.read` e não consulta o histórico; se houve várias edições desde a versão que o colaborador abriu, os campos mostram a diferença até a versão atual.
3. **Dado** a escolha de descartar (com a confirmação do HIST 12.24), **então** o formulário passa a mostrar a versão atual, e o que o colaborador digitou é descartado.
4. **Dado** a escolha de revisar (HIST 12.25), **então** os campos que só a outra pessoa alterou ficam com o valor dela; no campo que os dois alteraram fica o valor de quem está editando, com o destaque e o aviso do HIST 12.25, como na SPEC-005; e o envio usa a versão atual.

### Casos de borda

- A lista de campos alterados fica vazia no cadastro, na inativação e na reativação. O vínculo vem na lista, com os nomes (FR-014).
- A exclusão do cargo não gera item dele, porque não há ação para isso, e a consulta do histórico do cargo excluído responde "não encontrado".
- Quem fez a alteração foi inativado ou mudou de nome: o item continua legível, com os nomes gravados no momento da alteração, e a consulta do histórico não depende do Serviço de Usuários (FR-014).
- O Serviço de Usuários não responde no momento da alteração: a alteração é concluída, e o item fica sem o nome (FR-014).
- Registro com muitos itens: a lista é paginada ("Mostrar mais", com o erro do HIST 12.21 se a página seguinte falhar), e a exportação em CSV traz todos os itens correspondentes, até o teto do FR-005.
- Inativação de propriedade que encerra o responsável: entra no histórico como troca de responsáveis (`RN-ORG-21` e `RN-ORG-23`).
- Setor presente em várias propriedades: o histórico do setor vale para todas; o da propriedade mostra só as trocas de responsáveis daquela propriedade.
- Senha, token e dados que o ADR-029 exclui nunca entram no histórico.
- Trocas de responsáveis do setor na propriedade feitas antes da entrega desta spec (já possíveis pela SPEC-009): ficam só na auditoria e não aparecem no histórico.

## Requisitos

### Requisitos funcionais

- **FR-001**: O sistema DEVE gravar um item de histórico junto de cada alteração que a FEAT-ORG-006 define como ação, e só se a alteração for concluída.
- **FR-002**: Cada item DEVE trazer ação, registro, responsável, data e hora, campos com valor anterior e novo e motivo, quando houver (`RN-ORG-147` a `RN-ORG-149`). O item de um efeito automático DEVE trazer também a origem, que diz qual alteração o causou (`RN-ORG-20` e `RN-ORG-23`).
- **FR-003**: O histórico DEVE ser imutável: itens não são alterados nem excluídos, nem pela aplicação (`RN-ORG-151` e `RN-ORG-158`).
- **FR-004**: A consulta DEVE existir para propriedade, setor, cargo e setor na propriedade, com filtros de período e de tipo de ação, da alteração mais recente para a mais antiga e paginada.
- **FR-005**: A exportação em CSV do histórico do setor na propriedade DEVE trazer todos os itens do filtro, com as colunas do contrato e sem paginação. Acima de 50.000 itens no filtro, a exportação DEVE ser recusada, sem arquivo cortado.
- **FR-006**: O detalhe da propriedade, do setor e do cargo DEVE trazer as 5 alterações mais recentes, só para quem tem `structures.history.read`.
- **FR-007**: Sem `structures.history.read`, as consultas DEVEM responder como as demais operações sem permissão, e o campo `history` não existe na propriedade.
- **FR-008**: A permissão `structures.history.read` DEVE valer para propriedade, setor e cargo, com o escopo `property` aplicado como no FR-009 da [SPEC-020](../020-escopo-de-permissoes/spec.md): com escopo, só o histórico da propriedade e o do setor na propriedade de quem consulta; o do setor e o do cargo exigem a permissão sem escopo.
- **FR-009**: Consultar o histórico NÃO DEVE gerar item de histórico, e alteração recusada ou bloqueada NÃO DEVE aparecer nele.
- **FR-010**: As telas DEVEM tratar todos os estados da seção "Telas e frames do Figma".
- **FR-011**: "Ver alterações" DEVE mostrar os campos alterados pela outra pessoa a partir da comparação entre a versão aberta e a atual.
- **FR-012**: A trilha de auditoria (ADR-008) DEVE continuar sendo emitida, separada do histórico.
- **FR-013**: A ação "Vínculos" DEVE ser gravada para três vínculos da estrutura, no histórico de cada registro afetado: o setor na propriedade, criado ou encerrado pela mudança dos setores do tipo de propriedade (histórico da propriedade e do setor); a inclusão ou a retirada de um cargo da lista de cargos do setor (histórico do setor e do cargo); e a troca do cargo superior na árvore de cargos (histórico do cargo). Entram também os efeitos da SPEC-010: o setor inativado que perde a lista de cargos e os cargos que passam ao superior do cargo removido. Vínculos de colaboradores NÃO DEVEM entrar neste histórico (ADR-016).
- **FR-014**: O item DEVE guardar o nome de quem fez a alteração e o nome de cada referência alterada (responsável, setores, cargos) como eram no momento da alteração, e a consulta do histórico NÃO DEVE depender do Serviço de Usuários. Se o Serviço de Usuários não responder na gravação, o item DEVE ficar sem o nome, e a alteração NÃO DEVE ser impedida.
- **FR-015**: "Ver alterações" NÃO DEVE mostrar quem fez a última alteração nem quando, nem exigir `structures.history.read` (HIST 12.22); a propriedade e o setor não ganham o dado da última alteração. Quem precisa saber quem alterou e quando consulta o histórico, com a permissão (FR-006 e FR-007).
- **FR-016**: O sistema DEVE gravar o item `managersChanged` no histórico do setor na propriedade em cada troca feita por `replacePropertySectorManagers` (SPEC-009) e em cada encerramento automático da responsabilidade específica (ADR-036, item 4, e `RN-ORG-111`), no mesmo momento da alteração (FR-001) (DEC-020). Também gravam `managersChanged` a edição, a reativação e a inativação da propriedade, a transferência e a inativação de usuário e a retirada do setor do tipo. Com os vários responsáveis da SPEC-013, o item traz a lista completa, com o principal primeiro.
- **FR-017**: O aplicativo DEVE passar a mostrar "Ver histórico" no detalhe do setor na propriedade (HIST 12.26; o PROP 09.03, da SPEC-009, é o mesmo detalhe sem o acesso) no modo API, só a quem tem `structures.history.read`; até esta spec ser entregue, a SPEC-009 o mantém oculto.

### Entidades principais

- **Item de histórico**: registro imutável de uma alteração de propriedade, setor ou cargo, com ação, registro afetado, responsável (identificador e nome no momento da alteração), data e hora, campos alterados e motivo.
- **Campo alterado**: nome do campo, valor anterior e valor novo; quando o campo é uma referência, guarda também o nome dela no momento da alteração.
- **Ação**: cadastro, edição, inativação, reativação, troca de responsáveis e vínculos.

## Critérios de sucesso

### Resultados mensuráveis

- **SC-001**: 100% das alterações definidas como ação geram um item por registro e por ação, porque uma operação pode gerar edição e troca de responsáveis, e 0% das recusadas ou bloqueadas geram item.
- **SC-002**: O Administrador chega ao histórico completo de um registro a partir do detalhe em até 2 interações e filtra por período e tipo de ação sem sair da tela.
- **SC-003**: 100% das consultas de colaboradores sem a permissão são recusadas, e 0% dos detalhes mostram o bloco ou um aviso no lugar dele.
- **SC-004**: Em 100% das tentativas testadas, nenhum item de histórico pode ser alterado ou excluído pela aplicação.
- **SC-005**: Em um registro com 1.000 itens, a primeira página do histórico aparece em até 2 segundos, em condições normais de uso.

## Premissas

- No MVP, só o Administrador tem `structures.history.read` (ADR-035); Recursos Humanos não vê o histórico.
- O contrato oficial já descreve as operações; ajustes decorrentes das respostas às perguntas abertas alteram o contrato no PR do plano.
- O histórico de usuários e perfis (FEAT-USER-007) e o de arquivos (FEAT-ARQ-006) estão fora desta spec.
- A retenção é por tempo indeterminado (`RN-ORG-157`).
- O histórico começa na entrega desta spec, e a migração de dados da SPEC-005 não gera item.
- A TASK-ORG-058 cobria só o `org-api` e deixava as telas fora; esta spec inclui as telas porque o histórico só entrega valor com elas, e o plano pode separar as entregas. A SPEC-012 continua uma spec só; só a história 4 pode virar spec de continuação, se travar mais de 3 dias úteis (DEC-069 q1).
- O nome de quem fez a alteração é obtido no momento da alteração e gravado no item (FR-014); a leitura não depende do Serviço de Usuários.
- A troca de responsáveis do setor na propriedade (`replacePropertySectorManagers`) e o encerramento automático são entregues pela SPEC-009; esta spec só acrescenta a gravação do histórico nesses dois pontos e pode ser entregue depois dela.
