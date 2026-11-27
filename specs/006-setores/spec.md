# Especificação da funcionalidade: Setores — lista, cadastro, detalhe, edição e relatório

**Branch da spec**: `docs/SPEC-006-setores`

**Tarefa no Suricato**: SPEC-006 — Setores: lista, cadastro, detalhe, edição e relatório (chave provisória `SPEC-006`, enquanto o Suricato não der chave à tarefa criada à mão)

**Criada em**: 2026-11-23

**Entrada**: descrição de quem pediu: "Setores: lista, cadastro, detalhe, edição e relatório. Use o número 006 e o nome curto `setores` (pasta specs/006-setores/). Use como base as Tasks TASK-ORG-036, TASK-ORG-037, TASK-ORG-038, TASK-ORG-039, TASK-ORG-040, TASK-ORG-061 (docs/09-tasks/), a referência FEAT-ORG-003 e as decisões já registradas no acervo. Descreva só o que ainda falta fazer, sem repetir o que já está entregue."

## Referências do acervo

Esta spec descreve só o que falta em relação ao que já existe. O comportamento atual, as regras e o contrato ficam nas fontes abaixo e não são copiados aqui.

- [FEAT-ORG-003 — Cadastro e manutenção de setores e relatório do setor](../../docs/03-modulos/estrutura-organizacional/features/feat-org-003-cadastro-e-manutencao-de-setores.md): fluxo, regras (`RN-ORG-61` a `RN-ORG-73`, `RN-ORG-166`, `RN-ORG-170`, `RN-ORG-182`, `RN-ORG-200`), critérios de aceite e as decisões de 2026-10-09, 2026-10-31, 2026-11-03, 2026-11-05, 2026-11-09 e 2026-11-10.
- [Especificação de UX/UI — Estrutura Organizacional](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), seção 6 (Setores), seções 4.1 a 4.6 (estados, conflito, carga e ordenação, etapas e rascunho, histórico) e a seção 11 (frames que faltam desenhar).
- [Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml): `listSectors`, `createSector`, `getSector`, `updateSector`, `inactivateSector`, `activateSector`, `getSectorPresenceRanking`, `getSectorFormOptions`, `getSectorJobTitles` e `exportSectorsReport`. O filtro por tipo de propriedade já existe como `presence` em `listSectors` e `exportSectorsReport`.
- [ADR-017](../../docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md) (presença e concorrência), [ADR-018](../../docs/02-arquitetura/adrs/ADR-018-exportacao-csv-direta-localizada.md) (CSV direto), [ADR-011](../../docs/02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md) e [ADR-019](../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md).
- [TASK-DOC-067](../../docs/09-tasks/documentacao/task-doc-067-setores-filtro-por-propriedade-cargos-e-relatorio.md) (decisão DOC-067, de 2026-11-09), [TASK-DOC-066](../../docs/09-tasks/documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md) e [TASK-DOC-065](../../docs/09-tasks/documentacao/task-doc-065-dados-agregados-e-contadores-exibidos.md): origem das decisões e das pendências citadas abaixo.
- Tasks substituídas por esta spec (ADR-039), em `docs/09-tasks/`: TASK-ORG-036, TASK-ORG-037, TASK-ORG-038, TASK-ORG-039, TASK-ORG-040 e TASK-ORG-061.

**Já entregue e fora desta spec**: as telas de setores do aplicativo e o mock de cliente (TASK-ORG-013); o contrato completo de setores (TASK-DOC-038); a reativação de setor (TASK-ORG-024 e `activateSector`); o ranking de presença e o relatório em CSV no `org-api`; o menu Vínculos, onde os cargos do setor são escolhidos (TASK-ORG-018, FEAT-ORG-008). **Também fora**: a coluna Propriedades vazia no CSV (TASK-ORG-062, defeito sem decisão pendente); o cadastro de setor sem a etapa de cargos aberto pelos botões de Vínculos (TASK-ORG-049); o setor na propriedade (TASK-ORG-035); os dados agregados no backend (TASK-ORG-059) e os bloqueios de inativação no backend (TASK-ORG-060); o bloco "Histórico recente" no detalhe, que não está nas Tasks substituídas.

**O que esta spec cobre**: levar ao aplicativo a revisão de telas de Setores do Figma, conforme as decisões já registradas, e conferir no `org-api` que o filtro por tipo de propriedade (`presence`) e a exportação com os mesmos filtros da lista se comportam como o contrato manda.

## Telas e frames do Figma

Frames da página REVIEW TELAS, seção SETORES → Mobile, do arquivo WIREFRAME ([seção](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-11127)). Os frames citados foram conferidos no Figma pelo MCP. O comportamento e os textos de cada tela estão na Especificação de UX/UI, seção 6; esta spec não copia propriedades visuais.

| Tela | Frames | Estados que se aplicam |
| --- | --- | --- |
| Lista de setores | [SET 01 · Lista](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-11281), [SET 01.8 · Filtrada](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-13361) | Inicial, preenchido |
| Lista, filtros | [SET 01.1 · Filtros abertos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-12174), [SET 01.7 · Filtro de situação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-12383), [SET 01.9 · Opções do filtro](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-13514) | Inicial, preenchido |
| Lista, demais estados | [SET 01.2 · Sem resultados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-11935), [SET 01.3 · Vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-11984), [SET 01.4 · Erro de carregamento](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-12028), [SET 01.5 · Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-12078), [SET 01.6 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-12144) | Vazio, erro, carregamento, sem permissão |
| Cadastro | [SET 02.1 · Dados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-11476), [SET 02.3 · Revisão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-11637) | Inicial, preenchido |
| Cadastro, estados | [SET 02.5 · Erros de validação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-12601), [SET 02.6 · Enviando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-12679), [SET 02.7 · Nome duplicado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-12873), [SET 02.8 · Concluído](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-12946), [SET 07.1 · Sem permissão — Cadastrar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-13747) | Erro, carregamento, sucesso, sem permissão |
| Detalhe | [SET 03 · Detalhes](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-11741), [SET 03 · Detalhes — Setor sem cargos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-11887), [SET 03.3 · Cargos do setor](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-12971) | Preenchido, vazio (sem cargos) |
| Inativação | [SET 03.1 · Confirmação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-12854), [SET 03.2 · Bloqueio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-12862), [SET 07 · Sem permissão — Inativar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-12964) | Confirmação, erro (bloqueio), sem permissão |
| Edição | [SET 04.1 · Dados gerais](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-11128), [SET 04 · Pop-up Atenção](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-11729) | Inicial, preenchido, confirmação |
| Edição, estados | [SET 04.5 · Alterações salvas](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-12773), [SET 04.6 · Conflito de edição](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-12846), [SET 04.7 · Descartar alterações](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-12956), [SET 07.2 · Sem permissão — Editar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-13754) | Sucesso, erro (conflito), confirmação, sem permissão |

**Frames que deixam de ser usados**, por decisão de Eduardo Kipper de 2026-11-09 (DOC-067): [SET 02.2 · Cadastrar — Cargos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-11539), [SET 04.4 · Editar — Cargos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-11195) e os frames do relatório em tela [SET 05](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-13166), [SET 05.1](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-13228) e [SET 05.2](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-13294). O relatório não tem tela: o estado "gerando" e a falha são mostrados na própria lista, durante e depois de **Exportar relatório** (FR-016).

Componentes do Design System, citados pelo nome (seção 10 da Especificação de UX/UI): Stepper (etapas do cadastro), Input e Select (nome e tipo), Button (ações e barra fixa), Card (setor e resumo), Badge & Chip (situação e filtros), Search (busca), Pop-Up (confirmações, bloqueio e sem permissão), Alert (erros), Loader (carregando), Toast/aviso (alterações salvas e rascunho).

Estados sem frame, listados na seção 11 da Especificação de UX/UI e a desenhar pela UX/UI: botões de editar e inativar no detalhe; opções dos filtros de tipo de setor; filtro "Tipo de propriedade" no lugar de "Propriedade" (SET 01.9); indicação dos campos obrigatórios e opcionais; o mesmo tempo estimado em todas as etapas do cadastro e o aviso "Continuar de onde parou?"; "Mostrar mais 10" e "Mostrando 10 de <total>" com os estados de carregando e de erro; tela "Ver alterações" do conflito de edição.

> **Divergência resolvida:** o frame SET 02.8 traz **Vincular a propriedades**, **Ver setor** e **Cadastrar outro setor**, e a seção 6.2 da Especificação de UX/UI traz **Ver setor** e **Voltar à lista**. Vale o frame (FR-006); o ajuste da seção 6.2 é da UX/UI.

## Clarificações

### Sessão 2026-11-27

- Q: O bloco "Responsáveis por hotel" (gerente e equipe de cada hotel) entra no detalhe do setor nesta spec? → A: Não. Fica para a SPEC-011 (Contadores e dados agregados das telas); o detalhe sai sem o bloco.
- Q: Quem pode exportar o relatório de setores: qualquer pessoa que lê setores, ou só quem tiver permissão própria de exportação? → A: Quem tem a permissão de leitura de setores, como no ADR-018; a auditoria de cada exportação (FR-017) cobre o risco, e uma permissão própria pode ser acrescentada depois.
- Q: Ao inativar um setor, a confirmação deve informar quantos cargos vão sair da lista dele? → A: Sim. A confirmação informa a quantidade, a partir da lista de cargos do setor que o detalhe já mostra, sem operação nova no contrato; o texto é validado pela UX/UI.
- Q: Qual alteração na edição do setor abre o pop-up "Antes de confirmar"? → A: Só a troca de nome. A troca de tipo não abre o pop-up, e o seletor "Seção da edição" deixa de existir, porque a edição fica só com os dados gerais.
- Q: Quais ações a confirmação de "Setor cadastrado" oferece? → A: **Vincular a propriedades**, **Ver setor** e **Cadastrar outro setor**, como no frame SET 02.8; o destino de **Vincular a propriedades** é Vínculos (SPEC-008), e o texto e o desenho finais são validados pela UX/UI.

## Cenários de usuário e testes *(obrigatório)*

### História de usuário 1 - Encontrar e comparar setores na lista (Prioridade: P1)

O colaborador com permissão de leitura de setores abre "Setores" e vê a presença de cada setor nos hotéis e nas sedes, busca e filtra a lista e navega pelos resultados.

**Por que esta prioridade**: é a porta de entrada de todas as ações de setor, e as telas atuais ainda não seguem a revisão do Figma (painel de presença, filtros, paginação e estados).

**Teste independente**: com o `org-api` real ou o mock do contrato, um colaborador com permissão abre a lista e usa painel, busca, filtros, ordenação e "Mostrar mais".

**Cenários de aceite**:

1. **Dado** um colaborador com permissão, **quando** abre a lista, **então** vê o painel "Presença nos hotéis e sedes", que alterna entre Propriedades e Colaboradores, com o setor de maior alcance destacado e uma barra por setor, e abaixo os cards de "Todos os setores" em ordem alfabética, como em SET 01.
2. **Dado** a lista aberta, **quando** o colaborador troca a métrica do painel para Colaboradores, **então** o painel mostra o alcance por colaboradores; **e** se o Serviço de Usuários não responder, o painel mostra a lista sem o valor de colaboradores, sem erro de tela (`value` e `max` nulos no contrato).
3. **Dado** a lista com mais setores do que cabem na página, **quando** o colaborador toca em "Mostrar mais", **então** a lista acrescenta os próximos itens e mostra "Mostrando X de Y setores".
4. **Dado** o painel de filtros, **quando** o colaborador escolhe "Tipo de propriedade" (Hotel ou Sede), "Tipo de setor" ou "Situação" e toca em "Ver <N> setores", **então** a lista mostra só os setores que atendem aos filtros, com o total do resultado filtrado, como em SET 01.1, 01.7, 01.8 e 01.9.
5. **Dado** o painel de filtros, **quando** o colaborador toca em "Limpar", **então** os filtros voltam ao padrão (situação "Todas") e a lista volta ao resultado completo.
6. **Dado** uma busca ou filtro sem resultado, **quando** a lista é atualizada, **então** aparece o estado "Sem resultados" (SET 01.2), sem o painel de presença.
7. **Dado** que não há setor cadastrado, **quando** abre a lista, **então** aparece o estado "Vazio" (SET 01.3), com o botão **Adicionar setor** para quem tem permissão.
8. **Dado** uma falha ao carregar, **quando** a lista é aberta, **então** aparece o estado de erro (SET 01.4) com a opção de tentar de novo; **e** durante o carregamento aparece o estado SET 01.5.
9. **Dado** um colaborador sem permissão de leitura, **quando** abre a lista, **então** vê o aviso do frame SET 01.6.
10. **Dado** a lista, **quando** o colaborador com permissão de cadastro rola a tela, **então** o botão **Adicionar setor** continua fixo no rodapé, como em SET 01.

---

### História de usuário 2 - Cadastrar um setor (Prioridade: P1)

O colaborador com permissão informa o nome e o tipo do setor, revisa e cadastra. O setor nasce ativo, sem cargos e sem presença; os cargos e a presença são definidos em Vínculos.

**Por que esta prioridade**: é a única forma de criar um setor, e a revisão de telas traz etapas, erros e conclusão novos.

**Teste independente**: com o `org-api` real ou o mock, um colaborador com permissão cadastra um setor com nome inédito e o vê na lista e no detalhe.

**Cenários de aceite**:

1. **Dado** um colaborador com permissão, **quando** abre o cadastro, **então** vê o indicador de etapas (Dados e Revisão) com o tempo estimado e o aviso "Rascunho salvo", como em SET 02.1 e SET 02.3, **e** nenhuma etapa de cargos.
2. **Dado** a etapa Dados sem nome ou sem tipo, **quando** tenta avançar, **então** o cadastro não avança e o campo ausente é indicado como em SET 02.5.
3. **Dado** nome e tipo preenchidos, **quando** o colaborador revisa e toca em **Cadastrar setor**, **então** vê o estado "Enviando" (SET 02.6) e, ao fim, a confirmação de cadastro concluído (SET 02.8).
4. **Dado** um nome já usado por outro setor, mesmo com outras maiúsculas ou acentos, **quando** o colaborador envia, **então** o cadastro volta à etapa Dados, com o campo Nome em destaque e a mensagem de duplicidade (SET 02.7).
5. **Dado** um cadastro preenchido pela metade, **quando** o colaborador sai e volta, **então** o que foi preenchido é mantido e o aviso "Rascunho salvo" aparece.
6. **Dado** um colaborador sem permissão de cadastro, **quando** tenta cadastrar, **então** vê o aviso do frame SET 07.1.
7. **Dado** um setor cadastrado, **quando** o colaborador o abre, **então** nenhuma tela mostra o código interno (`RN-ORG-66`).

---

### História de usuário 3 - Consultar o detalhe e inativar o setor (Prioridade: P2)

O colaborador abre o setor, vê o resumo e os cargos, e o Administrador inativa o setor, com confirmação e, quando houver, o bloqueio.

**Por que esta prioridade**: completa o ciclo do setor; a inativação envolve regras de bloqueio já decididas e dados ainda pendentes.

**Teste independente**: com o mock do contrato, o colaborador abre um setor com presença, com e sem cargos, e inativa um setor sem vínculo com tipo de propriedade.

**Cenários de aceite**:

1. **Dado** um setor, **quando** o colaborador abre o detalhe, **então** vê o resumo (nome, situação, quantidade de propriedades e de colaboradores) e as propriedades em que o setor está ativo, como em SET 03 (`RN-ORG-166`).
2. **Dado** um setor com cargos, **quando** o colaborador abre o detalhe, **então** vê "Cargos do setor", com sigla, nome, quantidade de colaboradores e **Ver** em cada cargo (SET 03.3); **e** um setor sem cargos aparece como no frame "Setor sem cargos".
3. **Dado** um colaborador com permissão de edição, **quando** abre o detalhe, **então** vê as ações **Editar setor** e **Inativar setor** (bloco no fim da tela, com a explicação do efeito).
4. **Dado** um Administrador, **quando** toca em **Inativar setor** num setor sem vínculo com tipo de propriedade, **então** vê a confirmação "Inativar setor?" (SET 03.1), com a quantidade de cargos que saem da lista do setor, e, confirmada, o setor é inativado, mesmo com cargos ativos na lista dele; **e** os cargos saem da lista desse setor e continuam ativos nos demais.
5. **Dado** um setor vinculado a algum tipo de propriedade, **quando** o Administrador tenta inativá-lo, **então** vê o bloqueio (SET 03.2) com os tipos de propriedade em que o setor está, e **Ver colaboradores** abre a tela de usuários filtrada pelo setor.
6. **Dado** um setor com convites pendentes, **quando** é inativado, **então** os convites são cancelados e quem enviou cada um é notificado no aplicativo, com o motivo.
7. **Dado** que o Serviço de Usuários está indisponível, **quando** o Administrador inativa um setor, **então** a inativação é recusada, nada é alterado e o setor continua ativo.
8. **Dado** um colaborador sem permissão de inativar, **quando** tenta inativar, **então** vê o aviso do frame SET 07.
9. **Dado** um setor inativo, **quando** o colaborador com permissão abre o detalhe, **então** a ação **Reativar** aparece no lugar de **Inativar** (já entregue; esta spec só a posiciona junto aos novos botões).

---

### História de usuário 4 - Editar os dados gerais do setor (Prioridade: P2)

O colaborador com permissão altera o nome e o tipo do setor. A troca de nome é confirmada antes e fica no histórico.

**Por que esta prioridade**: a edição já existe, mas a revisão de telas traz confirmação, conflito e descarte novos.

**Teste independente**: com o mock, o colaborador edita o nome, confirma e vê a alteração salva; uma segunda edição com versão antiga é recusada.

**Cenários de aceite**:

1. **Dado** um colaborador com permissão, **quando** abre a edição, **então** vê os dados gerais do setor (SET 04.1), **sem** seção de cargos, e o aviso de que as alterações ficam no histórico do setor.
2. **Dado** uma troca de nome, **quando** o colaborador confirma, **então** vê antes o aviso "Antes de confirmar" (SET 04), com **Confirmar mesmo assim** e **Cancelar**.
3. **Dado** uma edição válida, **quando** o colaborador salva, **então** vê a confirmação de alterações salvas (SET 04.5), e a troca de nome fica no histórico com o nome anterior e o novo.
4. **Dado** que o setor mudou depois de carregado (HTTP 412), **quando** o colaborador salva, **então** nada é salvo e aparece o aviso SET 04.6, com **Ver alterações** e **Recarregar versão atual**.
5. **Dado** alterações não salvas, **quando** o colaborador tenta sair, **então** vê a confirmação de descarte (SET 04.7).
6. **Dado** um nome já usado por outro setor, **quando** o colaborador salva, **então** a edição é recusada com a mensagem de duplicidade.
7. **Dado** um colaborador sem permissão de edição, **quando** tenta editar, **então** vê o aviso do frame SET 07.2.

---

### História de usuário 5 - Exportar o relatório de setores em CSV (Prioridade: P2)

O colaborador com permissão de leitura aplica busca e filtros na lista e exporta o relatório, que é um arquivo CSV gerado na hora e baixado direto, sem tela própria.

**Por que esta prioridade**: o contrato e o `org-api` já exportam; falta o aplicativo e o backend respeitarem o filtro por tipo de propriedade e os estados de geração e falha.

**Teste independente**: com o `org-api` real, o colaborador filtra por "Hotel" e exporta; o arquivo traz só as linhas da lista filtrada.

**Cenários de aceite**:

1. **Dado** a lista com busca e filtros aplicados, **quando** o colaborador toca em **Exportar relatório**, **então** o arquivo CSV traz exatamente os setores da lista filtrada, sem paginação (com a situação "Todas", envia `status=all`).
2. **Dado** o filtro "Tipo de propriedade" = Hotel, **quando** o colaborador exporta, **então** o arquivo traz as mesmas linhas da lista com esse filtro.
3. **Dado** a exportação em andamento, **quando** o colaborador olha a ação, **então** ela fica bloqueada e mostra que está gerando; **e** em falha, a tela informa o erro e permite tentar de novo.
4. **Dado** o arquivo exportado, **quando** aberto no Excel em português do Brasil, **então** abre com as colunas Setor, Tipo, Presença, Propriedades, Colaboradores e Status, conforme o ADR-018.
5. **Dado** cada exportação, **quando** concluída, **então** a auditoria registra usuário, instante, filtros e quantidade de linhas.
6. **Dado** um colaborador sem permissão de leitura de setores, **quando** abre a lista, **então** não vê a ação de exportar e a exportação direta é recusada.

---

### Casos de borda

- Um setor sem vínculo com tipo de propriedade mostra presença vazia, com o texto da seção 5.1 das Mensagens, na lista e no detalhe.
- Serviço de Usuários indisponível: a contagem de colaboradores fica vazia na lista, no detalhe, no painel e no CSV, sem derrubar a tela.
- Filtro por tipo de propriedade sem setor correspondente leva ao estado "Sem resultados", não ao erro.
- Valor inválido ou desconhecido nos parâmetros de `listSectors` e `exportSectorsReport` é recusado com HTTP 400 e `VALIDATION_ERROR` (ADR-011).
- Edição ou inativação com versão desatualizada é recusada (HTTP 412), e a tela recarrega a situação atual (4.3 da Especificação de UX/UI).
- Reativação de setor já ativo: nada é alterado e a tela recarrega a situação atual.
- Nome com caixa ou acentos diferentes de um nome existente conta como duplicado (`RN-ORG-67`).
- Sem conexão: as ações mostram o estado offline e não alteram o setor.

## Requisitos *(obrigatório)*

### Requisitos funcionais

Lista

- **FR-001**: O aplicativo DEVE mostrar na lista o painel "Presença nos hotéis e sedes" (Propriedades ou Colaboradores), com o setor de maior alcance destacado e uma barra por setor, nos estados em que a lista tem resultados (SET 01) e DEVE ocultá-lo nos estados vazio, sem resultados e erro.
- **FR-002**: O aplicativo DEVE oferecer busca de setor, painel de filtros ("Tipo de propriedade", "Tipo de setor" e "Situação", com "Limpar" e "Ver <N> setores"), ordenação ("Ordenar: A–Z") e o total de setores.
- **FR-003**: O aplicativo DEVE mostrar cada setor num card com nome, situação, "Presente em" (hotéis, sedes ou os dois), quantidade de hotéis/sedes e de colaboradores, e DEVE paginar com "Mostrando X de Y setores" e "Mostrar mais".
- **FR-004**: O filtro "Tipo de propriedade" (Hotel ou Sede) DEVE usar `presence`, e a lista NÃO DEVE ter filtro por propriedade (decisão DOC-067 de 2026-11-09). O `org-api` DEVE devolver em `listSectors` só os setores cuja presença contém o valor e `totalItems` do resultado filtrado.
- **FR-005**: A lista DEVE ter os estados carregando, vazio, sem resultados, erro de carregamento e sem permissão, e o botão fixo **Adicionar setor** só para quem tem `structures.sectors.create`.

Cadastro

- **FR-006**: O cadastro DEVE ter duas etapas (Dados e Revisão), com nome e tipo obrigatórios, indicador de etapas com tempo estimado, "Rascunho salvo" e barra de ação fixa. NÃO DEVE pedir cargos nem enviar `jobTitleIds`. Ao concluir, DEVE mostrar a confirmação de SET 02.8 com as ações **Vincular a propriedades**, **Ver setor** e **Cadastrar outro setor** (sessão de clarificação de 2026-11-27); o destino de **Vincular a propriedades** é Vínculos (SPEC-008)
- **FR-007**: O cadastro DEVE recusar nome ou tipo ausente, indicando o campo, e DEVE recusar nome já usado, sem diferenciar maiúsculas e acentos, voltando à etapa Dados com a mensagem de duplicidade.
- **FR-008**: O cadastro DEVE mostrar os estados enviando, erro de validação e sem permissão, e DEVE manter o rascunho ao sair e voltar.
- **FR-009**: O setor DEVE nascer ativo, sem cargos, com presença vazia e contagens em zero, e o código interno NÃO DEVE aparecer em nenhuma tela (`RN-ORG-66`).

Detalhe e inativação

- **FR-010**: O detalhe DEVE mostrar nome, situação, quantidade de propriedades e de colaboradores, as propriedades em que o setor está ativo, os "Cargos do setor" (só leitura) e o setor sem cargos, e DEVE ter as ações **Editar setor** e **Inativar setor** (ou **Reativar**) conforme a permissão.
- **FR-011**: O detalhe NÃO DEVE mostrar o bloco "Responsáveis por hotel" (gerente e equipe por hotel) nesta entrega. Ele fica para a SPEC-011 (Contadores e dados agregados das telas), onde a PO decide quais dados agregados entram no MVP (sessão de clarificação de 2026-11-27).
- **FR-012**: A inativação DEVE pedir confirmação; DEVE ser bloqueada apenas pelo vínculo com algum tipo de propriedade, mostrando os tipos em que o setor está, com **Ver colaboradores** abrindo a tela de usuários filtrada pelo setor; e DEVE ser recusada, sem alterar nada, com o Serviço de Usuários indisponível. Cargos ativos na lista do setor NÃO DEVEM impedir; ao inativar, saem da lista do setor e continuam ativos nos demais.
- **FR-013**: Ao inativar, os convites pendentes associados ao setor DEVEM ser cancelados, e quem enviou cada convite DEVE ser notificado no aplicativo, com o motivo; o mecanismo e o texto da notificação ainda não estão documentados (ver Premissas). A confirmação da inativação DEVE informar a quantidade de cargos que saem da lista do setor, a partir da lista de cargos do setor que o detalhe já mostra (sessão de clarificação de 2026-11-27).

Edição

- **FR-014**: A edição DEVE alterar só os dados gerais (nome e tipo), sem seção de cargos, com `If-Match`, e DEVE mostrar "Antes de confirmar" só na troca de nome (a troca de tipo não abre o pop-up), alterações salvas, conflito de edição (HTTP 412, com **Ver alterações** e **Recarregar versão atual**), descartar alterações e sem permissão. A troca de nome DEVE ficar no histórico com o nome anterior e o novo. Sem seção de cargos, a edição tem só os dados gerais e NÃO DEVE ter o seletor "Seção da edição" (sessão de clarificação de 2026-11-27).

Relatório

- **FR-015**: O relatório DEVE ser um CSV gerado na hora e baixado direto (ADR-018), sem tela própria, sem "data da última atualização" e sem geração em segundo plano, com os mesmos busca e filtros da lista (inclusive `presence`, `type` e `status`) e sem paginação.
- **FR-016**: Enquanto o arquivo é gerado, a ação **Exportar relatório** DEVE ficar bloqueada; em falha, DEVE informar o erro e permitir tentar de novo. O arquivo DEVE ser baixado com o cabeçalho `Authorization`, sem token em URL.
- **FR-017**: O `org-api` DEVE aceitar em `exportSectorsReport` os mesmos parâmetros de `listSectors` e DEVE registrar na auditoria, a cada exportação, usuário, instante, filtros e quantidade de linhas.
- **FR-018**: A exportação DEVE exigir a permissão de leitura de setores (`structures.sectors.read`, `RN-ORG-182` e ADR-018), sem permissão própria de exportação. Uma permissão separada só entra se a Matriz de permissões, hoje em revisão, a criar (sessão de clarificação de 2026-11-27).

Transversais

- **FR-019**: As telas DEVEM tratar os estados aplicáveis da constituição (inicial, carregando, vazio, preenchido, sucesso, erro, indisponível, sem permissão, confirmação e offline) e seguir os textos da seção 6 da Especificação de UX/UI e das Mensagens de Estrutura Organizacional.
- **FR-020**: O aplicativo DEVE consumir só as APIs do contrato, usando o mock gerado do contrato enquanto a API real não responder, e NÃO DEVE conter regra de negócio do servidor.

### Entidades principais

- **Setor**: unidade da Rede Andrade com nome único, tipo (operacional, administrativo ou apoio), situação (ativo ou inativo) e código interno não exibido. Tem presença derivada dos tipos de propriedade a que está vinculado (pode ser vazia), quantidade de propriedades, quantidade de colaboradores (vazia se o Serviço de Usuários não responder) e uma lista de cargos mantida em Vínculos.
- **Presença do setor**: lista de tipos de propriedade (Hotel, Sede) em que o setor está; base do filtro "Tipo de propriedade" e do painel de presença.
- **Cargo do setor**: cargo do catálogo que consta da lista de cargos do setor; mostrado só para leitura nesta spec.
- **Relatório de setores**: arquivo CSV com Setor, Tipo, Presença, Propriedades, Colaboradores e Status, gerado na hora para os filtros da lista.

## Critérios de sucesso *(obrigatório)*

### Resultados mensuráveis

- **SC-001**: Um colaborador com permissão encontra um setor pela busca ou por filtro e chega ao detalhe em até 3 toques a partir da lista.
- **SC-002**: Um colaborador cadastra um setor, do primeiro toque em **Adicionar setor** à confirmação, em menos de 2 minutos.
- **SC-003**: 100% dos estados listados na tabela de frames (lista, cadastro, detalhe, inativação, edição e sem permissão) aparecem na situação correspondente, verificados por cenário de aceite.
- **SC-004**: O arquivo exportado com qualquer combinação de busca e filtros traz exatamente as linhas da lista com os mesmos filtros (diferença de 0 linhas), e 100% das exportações geram registro de auditoria.
- **SC-005**: Nenhuma tela do fluxo de setores exibe o código interno do setor (0 ocorrências de `SET-` nas telas).
- **SC-006**: Nenhuma edição ou inativação com versão desatualizada altera o setor (0 alterações indevidas em 100% das tentativas em conflito).
- **SC-007**: Nenhum dos frames SET 02.2, SET 04.4 e SET 05 a 05.2 é implementado, e o cadastro e a edição não enviam cargos (0 requisições com `jobTitleIds`).

## Premissas

- O cadastro e a edição do setor continuam sem cargos, e os cargos do setor são escolhidos só em Vínculos → Setores, como decidido em 2026-10-09 e confirmado em 2026-11-09 (DOC-067), apesar de os frames SET 02.2 e SET 04.4 ainda mostrarem cargos.
- O relatório continua um CSV direto (ADR-018), e o ADR-018 não muda; as operações de relatório em tela e a data de atualização, previstas como hipótese na TASK-ORG-061, não entram.
- O filtro de propriedade do frame SET 01.9 é, por decisão, o filtro por tipo de propriedade (`presence`), que já existe no contrato; por isso a TASK-ORG-061 se reduz a conferir esse filtro no `org-api` e na exportação, sem mudança de contrato. A coluna Propriedades do CSV é da TASK-ORG-062.
- O painel de presença usa `getSectorPresenceRanking`, que já devolve os números de toda a rede numa única consulta (métricas `properties` e `collaborators`), o que atende a pendência da TASK-ORG-036 sobre os dados do painel.
- As permissões usadas são as já definidas no contrato: `structures.sectors.read`, `structures.sectors.create` e `structures.sectors.update`; a inativação é do Administrador.
- O texto e o mecanismo da notificação de cancelamento de convites não estão documentados e dependem do serviço que a envia; esta spec só exige o efeito (FR-013).
- O repositório do aplicativo é `apps/mobile/` deste monorrepo, e o back-end é o `services/org-api`; as Tasks antigas citam `SURA-Team/sura-app`, hoje incorporado ao monorrepo.
- O bloco "Histórico recente" do detalhe e a tela de histórico completo (seção 4.6) ficam fora; a UX/UI ainda desenha os frames.
- O frame SET 03 ainda mostra o bloco "Responsáveis por hotel", que esta spec não entrega (FR-011); o ajuste do frame é da UX/UI.
- O frame SET 04.1 ainda pode mostrar o seletor "Seção da edição", que esta spec não entrega (FR-014); o ajuste do frame é da UX/UI.
- Depende da TASK-ORG-059 (dados agregados no backend) e da TASK-ORG-060 (bloqueios de inativação no backend) para os números e bloqueios com a API real; até lá o aplicativo usa o mock do contrato (ADR-021).
