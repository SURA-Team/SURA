# Especificação da funcionalidade: Contadores e dados agregados das telas

**Branch da spec**: `docs/SPEC-011-contadores-das-telas`

**Tarefa no Suricato**: SPEC-011 — Contadores e dados agregados das telas

**Criada em**: 2026-11-23

**Entrada**: descrição de quem pediu: "Contadores e dados agregados das telas. Use como base as Tasks TASK-ORG-059, TASK-DOC-065 (docs/09-tasks/), a referência FEAT-ORG-001, 003, 005 e 008 e as decisões já registradas no acervo. Descreva só o que ainda falta fazer, sem repetir o que já está entregue."

## Referências do acervo

Esta spec substitui as Tasks [TASK-DOC-065](../../docs/09-tasks/documentacao/task-doc-065-dados-agregados-e-contadores-exibidos.md) (decisão e registro nos contratos) e [TASK-ORG-059](../../docs/09-tasks/backend/task-org-059-dados-agregados-e-contadores.md) (disponibilização no servidor). Ela descreve só o que as telas revisadas exibem e o acervo ainda não define.

- Feature Specs: [FEAT-ORG-001](../../docs/03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md) (propriedades), [FEAT-ORG-003](../../docs/03-modulos/estrutura-organizacional/features/feat-org-003-cadastro-e-manutencao-de-setores.md) (setores), [FEAT-ORG-005](../../docs/03-modulos/estrutura-organizacional/features/feat-org-005-catalogo-de-cargos.md) (cargos) e [FEAT-ORG-008](../../docs/03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md) (Vínculos).
- Contratos: [Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) e [Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml).
- ADRs: [ADR-016](../../docs/02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md) (colaboradores vêm do Serviço de Usuários), [ADR-001](../../docs/02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md) (cada serviço é dono dos próprios dados) e [ADR-030](../../docs/02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md) (cargo do catálogo, sem setor próprio).
- Tasks das telas que consomem estes dados: [TASK-ORG-029](../../docs/09-tasks/frontend/task-org-029-atualizar-a-lista-de-propriedades.md), [TASK-ORG-031](../../docs/09-tasks/frontend/task-org-031-atualizar-o-detalhe-e-a-inativacao-da-propriedade.md), [TASK-ORG-036](../../docs/09-tasks/frontend/task-org-036-atualizar-a-lista-de-setores.md), [TASK-ORG-038](../../docs/09-tasks/frontend/task-org-038-atualizar-o-detalhe-e-a-inativacao-do-setor.md), [TASK-ORG-041](../../docs/09-tasks/frontend/task-org-041-atualizar-a-lista-de-cargos.md), [TASK-ORG-043](../../docs/09-tasks/frontend/task-org-043-atualizar-o-detalhe-e-a-inativacao-do-cargo.md) e [TASK-ORG-046](../../docs/09-tasks/frontend/task-org-046-atualizar-os-setores-do-tipo-de-propriedade-em-vinculos.md). A revisão delas é da [TASK-DOC-079](../../docs/09-tasks/documentacao/task-doc-079-rever-as-tasks-visuais-com-pendencias-ou-conflitos.md).
- Dependências abertas no acervo: a decisão de vários responsáveis por propriedade (TASK-DOC-083) e as contagens por setor e cargo no Serviço de Usuários (TASK-ORG-060 e TASK-ORG-063).

**O que já existe e não é refeito aqui**: `Property.collaboratorsCount` (hoje obrigatório no contrato), `Property.jobTitlesCount` (ausente quando o Serviço de Usuários não responde), `Sector.collaboratorsCount` (nulo quando o Serviço de Usuários não responde) e a contagem de colaboradores por setor dentro da propriedade, com a mesma regra de indisponibilidade (DOC-068). O modelo de indisponibilidade desses campos é o ponto de partida desta spec.

## Cenários de usuário e testes *(obrigatório)*

As telas revisadas no Figma (página REVIEW TELAS, arquivo `3MlgOKlfzupVt9GX9dqxdw`, levantamento de 2026-10-28) exibem dados que os contratos não trazem. Esta spec decide, dado a dado, o que entra no MVP e como cada um se comporta; os que não forem aprovados ficam registrados como **não exibidos**.

### História de usuário 1 - Decidir quais dados entram no MVP (Prioridade: P1)

A PO decide, para cada dado agregado listado na tabela "Dados em decisão", se ele entra ou não no MVP, e registra quem decidiu e quando. Sem essa decisão, nada dos demais itens pode ser especificado, contratado ou implementado.

**Por que esta prioridade**: todas as demais histórias dependem dela; um dado não aprovado não gera contrato nem implementação.

**Teste independente**: conferir que cada dado da tabela tem a marca "dentro" ou "fora" do MVP, com quem decidiu e a data.

**Cenários de aceite**:

1. **Dado** um dado da tabela, **quando** a PO o aprova, **então** ele recebe a marca "dentro do MVP", e as histórias 2 a 4 passam a valer para ele.
2. **Dado** um dado da tabela, **quando** a PO não o aprova, **então** ele fica registrado como "não exibido", e as telas não o mostram nem reservam espaço para ele.

### História de usuário 2 - Ver os totais e resumos de propriedades, setores e cargos nas listas e nos detalhes (Prioridade: P1)

O colaborador com permissão de leitura vê, nas telas de propriedades, setores, cargos e Vínculos, os números e resumos aprovados, sem esperar por uma consulta por item.

**Por que esta prioridade**: é o valor visível desta spec; sem ele, as telas revisadas ficam sem os números que o design prevê.

**Teste independente**: abrir cada tela com dados cadastrados e conferir que os números aprovados aparecem e batem com os cadastros.

**Cenários de aceite**:

1. **Dado** a lista de propriedades com vários itens, **quando** o colaborador a abre, **então** cada card mostra, se aprovado, os avatares e a quantidade de colaboradores da propriedade, na mesma carga da lista.
2. **Dado** a lista de cargos, **quando** o colaborador a abre, **então** vê, se aprovados, os indicadores (ativos, total, inativos e colaboradores) e, em cada card, a quantidade de colaboradores vinculados ao cargo.
3. **Dado** o detalhe de um cargo, **quando** o colaborador o abre, **então** vê, se aprovados, a quantidade de colaboradores e a de propriedades em que o cargo é ocupado.
4. **Dado** o detalhe de um setor, **quando** o colaborador o abre, **então** vê, se aprovados, "Gestão por unidade", "Responsáveis por hotel" (gerente e tamanho da equipe de cada hotel) e a quantidade de colaboradores por cargo do setor.
5. **Dado** Vínculos → Propriedades, **quando** o colaborador escolhe o tipo de propriedade, **então** vê, se aprovada, a quantidade de propriedades de cada tipo (VINC 03.1) e, no aviso do alcance da troca dos setores, a quantidade de propriedades afetadas (VINC 14).
6. **Dado** uma tela com N itens, **quando** ela é carregada, **então** os dados agregados de todos os itens vêm juntos, sem uma consulta por item.

### História de usuário 3 - Tela que continua útil quando o Serviço de Usuários não responde (Prioridade: P1)

Os números de colaboradores vêm do Serviço de Usuários (ADR-016). Quando ele não responde, a tela segue funcionando e não mostra um número errado.

**Por que esta prioridade**: o SURA funciona 24 horas, e uma contagem não pode derrubar a lista nem exibir zero como se fosse verdade.

**Teste independente**: simular o Serviço de Usuários indisponível e abrir cada tela com dado agregado.

**Cenários de aceite**:

1. **Dado** o Serviço de Usuários indisponível, **quando** o colaborador abre qualquer tela desta spec, **então** a tela carrega com os demais dados, e cada número que depende desse serviço aparece como indisponível, nunca como zero.
2. **Dado** o Serviço de Usuários de volta, **quando** o colaborador recarrega a tela, **então** os números voltam a aparecer.
3. **Dado** um dado que depende só de Estrutura Organizacional (por exemplo, cargos ativos e inativos), **quando** o Serviço de Usuários está indisponível, **então** ele continua aparecendo normalmente.

### História de usuário 4 - Registrar o que não entra no MVP (Prioridade: P2)

Cada dado fora do MVP fica escrito na Feature Spec correspondente como não exibido, para que o design, o frontend e o backend não o tratem como pendência.

**Por que esta prioridade**: evita retrabalho, mas só pode ser feito depois da história 1.

**Teste independente**: ler as FEAT-ORG-001, 003, 005 e 008 e achar, para cada dado fora do MVP, o registro de que não é exibido.

**Cenários de aceite**:

1. **Dado** um dado fora do MVP, **quando** as Feature Specs são revisadas, **então** cada uma registra que ele não é exibido.

### Dados em decisão

| Dado | Tela (frame do Figma) | Depende do Serviço de Usuários | Entra no MVP |
| --- | --- | --- | --- |
| Avatares de colaboradores no card da propriedade | Lista de propriedades — [PROP 01](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-8369) | Sim | Pendente de decisão da PO (ver Q1) |
| Indicadores da lista de cargos: ativos, total, inativos e colaboradores | Lista de cargos — [CARG 01](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-13999) | Só "colaboradores" | Pendente de decisão da PO (ver Q1) |
| "N vinculados" em cada cargo | Lista de cargos — CARG 01 | Sim | Pendente de decisão da PO (ver Q1) |
| Colaboradores do cargo e "Propriedades" do cargo | Detalhe do cargo — [CARG 03](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-13884) | Sim | Pendente de decisão da PO (ver Q1) |
| "Gestão por unidade" | Detalhe do setor — [SET 03](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-11741) | Sim | Pendente de decisão da PO (ver Q1) |
| "Responsáveis por hotel": gerente e tamanho da equipe | Detalhe do setor — SET 03 | Sim | Pendente de decisão da PO (ver Q1) |
| Colaboradores por cargo do setor | Detalhe do setor — [SET 03.3](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-12971) | Sim | Pendente de decisão da PO (ver Q1) |
| Quantidade de propriedades por tipo | Vínculos → Propriedades — [VINC 03.1](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-23035) e VINC 14 | Não | Pendente de decisão da PO (ver Q1) |

**Q1** [NEEDS CLARIFICATION: quais contadores e dados agregados entram no MVP? Decisão da PO, dado a dado, para: avatares do card da propriedade; indicadores de Cargos (ativos, total, inativos, colaboradores); "N vinculados" por cargo; "Propriedades" do cargo; "Gestão por unidade"; "Responsáveis por hotel" (gerente e equipe); colaboradores por cargo do setor; quantidade de propriedades por tipo (VINC 03.1 e 14)]

### Estados das telas

Os estados valem para cada tela da tabela, no que diz respeito ao dado agregado. Os demais estados (carregando, vazio, sem resultados, erro de carregamento e sem permissão) já estão nos frames e nas Tasks de cada tela e não mudam.

| Estado | Comportamento do dado agregado |
| --- | --- |
| Inicial / carregando | O dado aparece junto com a tela, no mesmo carregamento, com o esqueleto do frame de carregando |
| Vazio | Sem itens, o contador mostra 0 e o avatar não é exibido ("Nenhum colaborador", como no card da propriedade) |
| Preenchido | O dado mostra o valor calculado na hora da consulta |
| Sucesso | Depois de uma ação que muda o número (cadastro, inativação, vínculo), o número da tela reflete a mudança ao recarregar |
| Erro | Falha de toda a consulta segue o frame de erro de carregamento, com **Tentar novamente** |
| Indisponível | Com o Serviço de Usuários fora, o número que depende dele aparece como indisponível; o restante da tela funciona |
| Sem permissão | O dado agregado só aparece para quem pode ver a tela; sem permissão, vale o frame de sem permissão da tela |
| Confirmação | Os números usados em avisos de confirmação (como a quantidade de propriedades do VINC 14) seguem a regra de indisponibilidade; sem o número, o aviso não afirma uma quantidade |
| Offline | Sem rede, a tela segue o comportamento offline do aplicativo; o número não é calculado no aparelho |

### Casos de borda

- Cargo ocupado por várias pessoas em várias propriedades: a pessoa conta uma vez em cada total, e a regra de contagem é a mesma das contagens que já existem (vínculo oficial; convite pendente não conta).
- Cargo, setor ou propriedade inativos: o número continua aparecendo no detalhe, porque o registro inativo continua consultável.
- Colaborador com vínculo em mais de uma propriedade: conta uma vez por propriedade e uma vez no total do cargo.
- Setor presente em propriedade sem nenhum colaborador: aparece com 0, não como indisponível.
- Lista com muitos itens e paginação: o dado de cada item vem da mesma consulta da página, sem consulta extra por item.
- Serviço de Usuários lento (acima do tempo aceito): tratado como indisponível, sem travar a tela.
- Indicadores da lista de cargos com busca ou filtro aplicado: ver Q2.

## Requisitos *(obrigatório)*

### Requisitos funcionais

- **FR-001**: O sistema DEVE registrar, para cada dado da tabela "Dados em decisão", se ele entra ou não no MVP, com quem decidiu e a data.
- **FR-002**: Cada dado aprovado DEVE aparecer na tela indicada, calculado pelo sistema, sem exigir do aplicativo uma consulta por item da lista.
- **FR-003**: Cada dado que depende dos colaboradores DEVE vir do Serviço de Usuários, e o Serviço de Estrutura Organizacional MUST NOT ler o banco dele (ADR-001 e ADR-016).
- **FR-004**: Com o Serviço de Usuários indisponível, a tela DEVE continuar respondendo, e cada número que depende dele DEVE aparecer como indisponível, nunca como zero.
- **FR-005**: Os dados que dependem só de Estrutura Organizacional DEVEM continuar aparecendo com o Serviço de Usuários indisponível.
- **FR-006**: A regra de quem é colaborador contado DEVE ser a das contagens existentes: vínculo oficial ativo; convite pendente não conta.
- **FR-007**: Cada dado não aprovado DEVE ficar registrado na Feature Spec correspondente (FEAT-ORG-001, 003, 005 ou 008) como não exibido, e as telas MUST NOT mostrá-lo.
- **FR-008**: O comportamento de cada dado aprovado DEVE ficar registrado nas Feature Specs FEAT-ORG-001, 003, 005 e 008, e o campo e a operação nos contratos de Estrutura Organizacional e de Usuários, antes da implementação.
- **FR-009**: O dado agregado DEVE respeitar a permissão de leitura da tela em que aparece; ninguém vê, pelo número, o que não poderia ver pela lista.
- **FR-010**: A quantidade de colaboradores de uma propriedade DEVE ter, quando o Serviço de Usuários não responde, o mesmo comportamento de indisponibilidade dos demais contadores (ver Q3).
- **FR-011**: Os indicadores da lista de cargos, se aprovados, DEVEM ter a regra de escopo definida (ver Q2).
- **FR-012**: Os responsáveis por hotel do detalhe do setor DEVEM refletir os responsáveis da propriedade e do setor na propriedade, conforme a decisão sobre vários responsáveis (TASK-DOC-083), sem criar um segundo cadastro de responsável.

**Q2** [NEEDS CLARIFICATION: os indicadores da lista de cargos (ativos, total, inativos e colaboradores) mostram o total geral do catálogo ou acompanham a busca e os filtros aplicados? E o filtro "Setor" da lista de cargos, que conflita com o cargo do catálogo sem setor próprio (RN-ORG-201), segue a decisão da TASK-ORG-041?]

**Q3** [NEEDS CLARIFICATION: na propriedade, o contrato hoje declara `collaboratorsCount` obrigatório e não anulável e `jobTitlesCount` ausente na indisponibilidade; no setor, `collaboratorsCount` é `null`. Com o Serviço de Usuários indisponível, todos os contadores passam a vir sem valor (`null`), como em `Sector.collaboratorsCount`, ou ausentes? Pergunta herdada da TASK-ORG-056 e da TASK-DOC-065]

### Entidades principais

- **Contador ou dado agregado**: número ou resumo exibido numa tela e calculado a partir de cadastros que podem estar em serviços diferentes; tem a tela em que aparece, o serviço de origem e a regra de indisponibilidade.
- **Decisão de MVP do dado**: a marca "dentro" ou "fora" do MVP de cada dado, com quem decidiu e a data.
- **Propriedade, Setor, Cargo e Tipo de propriedade**: os cadastros em que cada número é exibido; o cargo é do catálogo, sem setor próprio (ADR-030).
- **Colaborador (vínculo oficial)**: a pessoa contada; vem do Serviço de Usuários.

## Critérios de sucesso *(obrigatório)*

### Resultados mensuráveis

- **SC-001**: 100% dos dados da tabela "Dados em decisão" têm a marca "dentro" ou "fora" do MVP, com quem decidiu e a data, antes de o plano ser aprovado.
- **SC-002**: Em cada tela com dado aprovado, o colaborador vê os números no mesmo carregamento da tela, sem etapa extra de espera por item.
- **SC-003**: Com o Serviço de Usuários indisponível, 100% das telas desta spec carregam com os demais dados, e nenhuma mostra zero no lugar do número indisponível.
- **SC-004**: Em 100% das conferências por amostra, o número exibido é igual ao obtido contando à mão nos cadastros e no Serviço de Usuários.
- **SC-005**: Nenhuma tela mostra um dado que a PO tenha marcado como fora do MVP.

## Premissas

- A decisão do que entra no MVP é da PO, e esta spec não escolhe por ela; até lá, a tabela "Dados em decisão" fica como pendência.
- Os contadores já existentes (`Property.collaboratorsCount`, `Property.jobTitlesCount`, `Sector.collaboratorsCount` e a contagem por setor na propriedade) estão entregues e não são descritos de novo; só a indisponibilidade da propriedade é revista (FR-010).
- O código interno do cargo e do setor não aparece nas telas (RN-ORG-88 e demais), mesmo que o frame o mostre; este ponto é da TASK-DOC-079.
- Esta spec não decide tela, fluxo ou layout: os frames do Figma são a referência, e a UX/UI decide qualquer mudança.
- Este trabalho depende da contagem de colaboradores por setor e por cargo no Serviço de Usuários (TASK-ORG-060 e TASK-ORG-063) e da decisão de vários responsáveis por propriedade (TASK-DOC-083).
- Os frames do Figma foram identificados pelos links das Tasks das telas (o MCP do Figma não foi consultado); as propriedades visuais não são copiadas aqui.
