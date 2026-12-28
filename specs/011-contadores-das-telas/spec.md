# Especificação da funcionalidade: Contadores e dados agregados das telas

**Branch da spec**: `feat/SPEC-011-contadores-das-telas`

**Tarefa no Suricato**: SPEC-011 — Contadores e dados agregados das telas

**Criada em**: 2026-11-23

**Entrada**: descrição de quem pediu: "Contadores e dados agregados das telas. Use como base as Tasks TASK-ORG-059, TASK-DOC-065 (docs/09-tasks/), a referência FEAT-ORG-001, 003, 005 e 008 e as decisões já registradas no acervo. Descreva só o que ainda falta fazer, sem repetir o que já está entregue."

## Referências do acervo

Esta spec substitui as Tasks [TASK-DOC-065](../../docs/09-tasks/documentacao/task-doc-065-dados-agregados-e-contadores-exibidos.md) (decisão e registro nos contratos) e [TASK-ORG-059](../../docs/09-tasks/backend/task-org-059-dados-agregados-e-contadores.md) (disponibilização no servidor). Ela descreve só o que as telas revisadas exibem e o acervo ainda não entrega.

- Decisões da aba [Decisões do Suricato](https://suricatotask.lovable.app/decisoes):
  - **DOC-065** q1: quais dados entram no MVP. q2: de qual serviço vem cada número; quanto à quantidade de propriedades e de colaboradores por cargo, corrigida pela DEC-068 q2.
  - **DEC-028** q2: a quantidade de colaboradores por cargo do setor e "Responsáveis por hotel" saem da SPEC-006 e vêm para esta spec.
  - **DOC-068** q6 a q8: o setor tem de 0 a 5 responsáveis em cada propriedade, escolhidos entre os colaboradores do setor ali.
  - **DOC-070** q4: o filtro "Setor" da lista de cargos vira "Tipo de setor".
  - **DEC-012**: a situação "Todas" é o padrão das listas.
  - **DEC-067** q1 a q3: a quantidade de propriedades por tipo, a saída do VINC 11.03 e o bloco do setor sem frame e o número fora do alcance.
  - **DEC-068** q1: quem aparece em cada hotel do bloco do setor. q2: a quantidade de propriedades e de colaboradores por cargo vem do Serviço de Usuários.
- Feature Specs: [FEAT-ORG-001](../../docs/03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md) (propriedades), [FEAT-ORG-003](../../docs/03-modulos/estrutura-organizacional/features/feat-org-003-cadastro-e-manutencao-de-setores.md) (setores), [FEAT-ORG-005](../../docs/03-modulos/estrutura-organizacional/features/feat-org-005-catalogo-de-cargos.md) (cargos) e [FEAT-ORG-008](../../docs/03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md) (Vínculos).
- Regras de negócio de Estrutura Organizacional: `RN-ORG-41` a `RN-ORG-54` (responsáveis do setor na propriedade) e `RN-ORG-201` (cargo do catálogo, sem setor próprio).
- Contratos: [Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) e [Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml).
- ADRs: [ADR-001](../../docs/02-arquitetura/adrs/ADR-001-persistencia-por-microsservico.md) (cada serviço é dono dos próprios dados), [ADR-007](../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) (avaliação do escopo, sem contagem parcial), [ADR-016](../../docs/02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md) (colaboradores vêm do Serviço de Usuários), [ADR-017](../../docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md) (o setor está nas propriedades dos tipos a que se vincula) e [ADR-030](../../docs/02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md) (cargo do catálogo, sem setor próprio).
- Specs que deixaram estes dados para esta: SPEC-006 (Setores, FR-011 e cenário 2 da história 3), SPEC-007 (Cargos, FR-004) e SPEC-008 (Vínculos, quantidade de propriedades do tipo na escolha do tipo e no aviso de alcance da troca dos setores).
- Tasks das telas que consomem estes dados: [TASK-ORG-029](../../docs/09-tasks/frontend/task-org-029-atualizar-a-lista-de-propriedades.md), [TASK-ORG-038](../../docs/09-tasks/frontend/task-org-038-atualizar-o-detalhe-e-a-inativacao-do-setor.md), [TASK-ORG-041](../../docs/09-tasks/frontend/task-org-041-atualizar-a-lista-de-cargos.md), [TASK-ORG-043](../../docs/09-tasks/frontend/task-org-043-atualizar-o-detalhe-e-a-inativacao-do-cargo.md) e [TASK-ORG-046](../../docs/09-tasks/frontend/task-org-046-atualizar-os-setores-do-tipo-de-propriedade-em-vinculos.md).

**O que já existe e não é refeito aqui**: `Property.collaboratorsCount` (hoje obrigatório no contrato), `Property.jobTitlesCount` (ausente quando o Serviço de Usuários não responde), `Sector.propertiesCount` e `Sector.collaboratorsCount` (este, nulo quando o Serviço de Usuários não responde), que formam o "Resumo do setor" do SET 11.01, e a contagem de colaboradores por setor dentro da propriedade, com a mesma regra de indisponibilidade (DOC-068). O modelo de indisponibilidade desses campos é o ponto de partida desta spec.

## Esclarecimentos

### Sessão 2026-12-07

- P: A DOC-065 q1 já decidiu quais dados entram no MVP? → R: Sim, quase todos. Entram os indicadores de cargos (ativos, inativos, total e colaboradores), "N vinculados" por cargo, as propriedades do cargo, os responsáveis por hotel e a quantidade de propriedades por tipo. Ficam fora os avatares do card da propriedade (o card mostra "N colaboradores") e a "Equipe" por hotel. A tabela "Dados desta spec" aplica essa decisão.
- P: "Gestão por unidade", no SET 03, é um dado agregado? → R: Não. Era um erro do frame: o subtítulo mostra o tipo do setor (Operacional, Administrativo ou Apoio), e o frame foi corrigido no Figma. Sai desta spec. Decisão de Eduardo Kipper em 2026-12-07.
- P: A quantidade de colaboradores por cargo do setor (SET 03.3), adiada da SPEC-006 pela DEC-028 q2, entra no MVP? → R: Sim. Decisão de Eduardo Kipper em 2026-12-07.
- P: Os indicadores da lista de cargos mostram o total do catálogo ou acompanham a busca e os filtros? → R: Acompanham a busca e os filtros aplicados. O filtro "Setor" já foi trocado por "Tipo de setor" (DOC-070 q4). Decisão de Eduardo Kipper em 2026-12-07.
- P: Quem aparece como responsável de cada hotel em "Responsáveis por hotel"? → R: Os responsáveis do setor naquela propriedade, de 0 a 5 (DOC-068 q6 e q7, `RN-ORG-41` a `RN-ORG-54`), e não o responsável da propriedade. Decisão de Eduardo Kipper em 2026-12-07.
- P: A seção "Colaboradores vinculados" do detalhe do cargo (CARG 03), uma lista de pessoas adiada da SPEC-007, entra no MVP? → R: Não. O detalhe mostra só os números "Colaboradores" e "Propriedades". Decisão de Eduardo Kipper em 2026-12-07.
- P: A busca e os filtros do bloco "Responsáveis por hotel" entram no MVP? → R: Sim, como no frame: busca pelo nome do hotel ou do responsável, filtros e "Mostrar mais". Decisão de Eduardo Kipper em 2026-12-07.
- P: Quais filtros o bloco "Responsáveis por hotel" oferece? → R: Situação do hotel, com "Todas" como padrão (DEC-012), e Região, os mesmos da lista de propriedades. Decisão de Eduardo Kipper em 2026-12-07.
- P: O que vê quem tem a permissão de leitura só com escopo de propriedade, quando o número soma propriedades fora do alcance dela? → R: O número não aparece, e o restante da tela funciona. Não há contagem parcial (ADR-007). Decisão de Eduardo Kipper em 2026-12-07.

### Sessão 2026-12-09

- P: Os avatares de colaboradores no card da propriedade (PROP 11.01) entram no MVP? → R: Sim, como no frame: o card mostra até três avatares, com as iniciais, de colaboradores da propriedade, junto de "N colaboradores"; sem colaboradores, "Nenhum colaborador", sem avatar (PROP 11.02); com o Serviço de Usuários fora, "Colaboradores indisponíveis", sem avatar (PROP 11.03). Os avatares mostram pessoas, e por isso só aparecem para quem pode consultar os usuários daquela propriedade (`users.users.read`, com o escopo da matriz de Usuários); para os demais, o card mostra só "N colaboradores". Substitui a DOC-065 q1 e o esclarecimento de 2026-12-07 nesse ponto; a decisão no Suricato precisa ser atualizada (revisão dos frames do Figma, 2026-12-09).
- P: A seção "Colaboradores vinculados" do detalhe do cargo (CARG 11.03) entra no MVP? → R: Sim, como no frame: abaixo do "Resumo do cargo", uma prévia de até três colaboradores do cargo, cada um com o avatar, o nome e a propriedade em que ocupa o cargo, e **Ver todos (N)**, que abre a lista de usuários filtrada pelo cargo; com o Serviço de Usuários fora, "Não foi possível carregar os colaboradores agora." com **Tentar novamente** (CARG 11.04). A lista mostra só as pessoas que quem consulta pode ver (`users.users.read`, com escopo); com a permissão só com escopo, **Ver todos** aparece sem o número, porque o total somaria propriedades fora do alcance (ADR-007); sem `users.users.read`, a seção não aparece. Substitui o esclarecimento de 2026-12-07 sobre essa seção (revisão dos frames do Figma, 2026-12-09).
- P: O bloco do detalhe do setor segue o frame "Gestão por unidade", com o "Responsável principal" e a "Equipe" de cada hotel? → R: Sim. O bloco se chama "Gestão por unidade", com o subtítulo "Cada hotel tem responsáveis próprios pela {setor}." (SET 11.01); cada hotel mostra o "Responsável principal", que é o principal do setor naquela propriedade (`RN-ORG-43` e `RN-ORG-44`), e a "Equipe", a quantidade de colaboradores do setor naquela propriedade, a mesma contagem por setor na propriedade que já existe. Os responsáveis continuam sendo de 0 a 5 por propriedade (DOC-068 q6 e q7); a tela mostra só o principal. Com a contagem indisponível, vale o aviso do SET 11.02 ("Não foi possível mostrar o tamanho das equipes agora. Os responsáveis aparecem normalmente."). A busca, os filtros e "Mostrar mais" do esclarecimento de 2026-12-07 continuam, e a busca passa a usar o nome do responsável principal. Substitui a DOC-065 q1 (a "Equipe" fora do MVP) e o esclarecimento de 2026-12-07 sobre quem aparece em cada hotel; a decisão no Suricato precisa ser atualizada (revisão dos frames do Figma, 2026-12-09).
- P: A quantidade de propriedades por tipo, em Vínculos, conta só as ativas? → R: Não. Conta as propriedades do tipo em todas as situações, ativas e inativas, e o texto do aviso de alcance fica como está (DEC-067 q1, Bee, 2026-12-09).
- P: O VINC 11.03 (quantidade de propriedades indisponível na escolha do tipo) fica na spec? → R: Não. O VINC 11.03 sai, e fica só o VINC 11.04, o aviso sem a quantidade (DEC-033 q1), para quando o número não vier (DEC-067 q2, Bee, 2026-12-09).
- P: Enquanto não há frame, o bloco do setor com os responsáveis por hotel segue o padrão da lista de propriedades, e o número que a pessoa não pode ver por alcance só não aparece? → R: Sim, as duas. O bloco segue a lista de propriedades: busca; Filtros com Situação, "Todas" como padrão, e Região; vazio e sem resultados com os textos dessa lista. O número fora do alcance só não aparece, sem virar zero nem "indisponível" (DEC-067 q3, Bee, 2026-12-09).
- P: Quem são os "Responsáveis por hotel" do detalhe do setor? → R: Os responsáveis do setor em cada propriedade, e não o responsável da propriedade, como no esclarecimento de 2026-12-07 (DEC-068 q1, Bee, 2026-12-09).
- P: De onde vem a quantidade de propriedades e de colaboradores por cargo? → R: Do Serviço de Usuários, porque quem ocupa cada cargo é dado de Usuários (ADR-016) e um serviço não lê o banco do outro (ADR-001). Corrige o "de onde" da DOC-065 q2 (DEC-068 q2, Eduardo Kipper, 2026-12-09).

## Dependências entre specs

Specs sem merge na `dev` que este `spec.md` declara como dependência ou como base das telas:

- SPEC-005 — Propriedades: a lista de propriedades em que entra o dado de colaboradores do card (PROP 11.01 a PROP 11.03; "specs de origem" das telas) (confirmar na trilha de specs).
- SPEC-006 — Setores: o detalhe do setor em que entram "Gestão por unidade" e "Cargos do setor" (SET 11.01 e SET 11.02; FR-011 e DEC-028 q2) (confirmar na trilha de specs).
- SPEC-007 — Cargos: a lista e o detalhe de cargos em que entram os indicadores e os vinculados (CARG 11.01 a CARG 11.04; FR-004) (confirmar na trilha de specs).
- SPEC-008 — Vínculos: a escolha do tipo e o aviso de alcance em que entra a quantidade de propriedades (VINC 11.01, VINC 11.02 e VINC 11.04) (confirmar na trilha de specs).
- SPEC-009 — Setor dentro da propriedade: os responsáveis do setor na propriedade, de que o bloco "Gestão por unidade" depende (Premissas) (confirmar na trilha de specs).
- SPEC-013 — Responsáveis de propriedade e de setor: os responsáveis do setor na propriedade, de que o bloco "Gestão por unidade" depende (Premissas) (confirmar na trilha de specs).

## Telas e frames do Figma

Frames da página SPEC 011 — CONTADORES E DADOS AGREGADOS, seção Mobile, do arquivo WIREFRAME ([página](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3135-4721)). Os frames trazem os textos e os estados de cada tela; esta spec não copia propriedades visuais. Carregando, erro, sem permissão e offline seguem os frames de cada tela nas páginas das specs de origem (SPEC-005 a SPEC-008).

| Tela | Frames | Estados que se aplicam | Depende de |
| --- | --- | --- | --- |
| Propriedades, colaboradores no card | [PROP 11.01 · Lista com colaboradores](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3135-4724), [PROP 11.02 · Sem colaboradores](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3135-4879), [PROP 11.03 · Colaboradores indisponíveis](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3135-4997) | Preenchido, vazio, indisponível | SPEC-005 (confirmar na trilha) |
| Cargos, indicadores e vinculados | [CARG 11.01 · Lista — Indicadores e vinculados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3135-5128), [CARG 11.02 · Lista — Colaboradores indisponíveis](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3135-5266), [CARG 11.03 · Detalhe — Colaboradores e propriedades](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3135-5405), [CARG 11.04 · Detalhe — Colaboradores indisponíveis](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3135-5496) | Preenchido, vazio ("Nenhum vinculado"), indisponível | SPEC-007 (confirmar na trilha) |
| Setor, dados por unidade | [SET 11.01 · Detalhe — Gestão por unidade e colaboradores por cargo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3135-5566), [SET 11.02 · Detalhe — Números indisponíveis](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3135-5702) | Preenchido, indisponível | SPEC-006, SPEC-009 e SPEC-013 (confirmar na trilha) |
| Vínculos, propriedades por tipo | [VINC 11.01 · Tipos com quantidade de propriedades](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3135-5841), [VINC 11.02 · Aviso de alcance com quantidade](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3135-5922), [VINC 11.04 · Aviso de alcance sem a quantidade](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3135-6009) | Preenchido, confirmação, indisponível | SPEC-008 (confirmar na trilha) |

> **Divergência resolvida:** vale a tela. Os avatares do card da propriedade entram no MVP (PROP 11.01), só para quem pode consultar os usuários da propriedade; os demais veem "N colaboradores" (esclarecimento de 2026-12-09, FR-016 e FR-017).

> **Divergência resolvida:** vale a tela. O detalhe do cargo mostra a seção "Colaboradores vinculados", com a prévia e **Ver todos (N)** (CARG 11.03 e 11.04), limitada às pessoas que quem consulta pode ver e sem o total para quem tem a permissão só com escopo (esclarecimento de 2026-12-09, FR-015 e FR-017).

> **Divergência resolvida:** vale a tela. O bloco do setor é "Gestão por unidade", com o "Responsável principal" do setor e a "Equipe" de cada hotel (SET 11.01 e 11.02); os responsáveis continuam de 0 a 5 por propriedade, e a tela mostra o principal (esclarecimento de 2026-12-09, FR-012).

> **Telas a desenhar:** a seção "Colaboradores vinculados" do detalhe do cargo sem nenhum colaborador. A UX/UI desenha.

> **Telas a desenhar:** no bloco "Responsáveis por hotel" do detalhe do setor, a busca, o painel de Filtros (Situação, com "Todas" como padrão, e Região, no padrão do filtro da lista de propriedades), o card da propriedade com 0 responsáveis e com vários (até 5) e os estados vazio (setor sem propriedades) e sem resultados (busca ou filtros sem resultado). A UX/UI desenha. Enquanto não há frame, o bloco segue o padrão da lista de propriedades, com a busca, os Filtros e os textos de vazio e de sem resultados dessa lista (DEC-067 q3). O número que não aparece por falta de alcance (FR-009) não precisa de frame: ele só não aparece (DEC-067 q3).

> **Frame retirado:** o VINC 11.03 (quantidade de propriedades por tipo indisponível) saiu da spec; quando o número não vier, vale só o VINC 11.04, o aviso sem a quantidade (DEC-067 q2).

## Cenários de usuário e testes *(obrigatório)*

As telas da página SPEC 011 do Figma (ver "Telas e frames do Figma") exibem dados que os contratos não trazem. A tabela "Dados desta spec" lista cada um, com a marca de MVP e a decisão que a sustenta.

### História de usuário 1 - Ver os números de cargos na lista e no detalhe (Prioridade: P1)

O colaborador com permissão de leitura de cargos vê, na lista e no detalhe, quantos cargos existem em cada situação e quantas pessoas ocupam cada cargo, sem esperar por uma consulta por item.

**Por que esta prioridade**: a SPEC-007 entregou a lista e o detalhe de cargos sem nenhum número, e o design prevê os indicadores e as quantidades por cargo.

**Teste independente**: abrir a lista e o detalhe de cargos com dados cadastrados e conferir que os números aparecem e batem com os cadastros.

**Cenários de aceite**:

1. **Dado** a lista de cargos sem busca nem filtro, **quando** o colaborador a abre, **então** vê os indicadores de cargos ativos, total de cargos, cargos inativos e colaboradores, na mesma carga da lista (CARG 11.01).
2. **Dado** a lista de cargos com uma busca ou um filtro aplicado, **quando** a lista é atualizada, **então** os quatro indicadores passam a contar só os cargos que atendem à busca e aos filtros. Por exemplo, com a situação "Ativos", "Cargos inativos" mostra 0.
3. **Dado** a lista de cargos, **quando** ela carrega, **então** cada card mostra "N vinculados", a quantidade de colaboradores que ocupam o cargo, ou "Nenhum vinculado" (CARG 11.01).
4. **Dado** o detalhe de um cargo, **quando** o colaborador o abre, **então** o "Resumo do cargo" mostra a quantidade de colaboradores do cargo e a de propriedades em que ele é ocupado (CARG 11.03).
5. **Dado** o detalhe de um cargo e quem pode consultar os usuários, **quando** ele abre, **então** a seção "Colaboradores vinculados" mostra até três colaboradores do cargo, cada um com o avatar, o nome e a propriedade, e **Ver todos (N)**, que abre a lista de usuários filtrada pelo cargo (CARG 11.03).
6. **Dado** o detalhe de um cargo e quem tem `users.users.read` só com escopo, **quando** ele abre, **então** a seção mostra só as pessoas no alcance dela e **Ver todos** sem o número; sem `users.users.read`, a seção não aparece (FR-017).

### História de usuário 2 - Ver os cargos e os responsáveis do setor em cada hotel (Prioridade: P1)

No detalhe do setor, o colaborador vê quantas pessoas ocupam cada cargo do setor e, para cada hotel em que o setor está, quem responde por ele ali.

**Por que esta prioridade**: a SPEC-006 entregou o detalhe do setor sem esses dois blocos (DEC-028 q2), que são o que o design prevê para acompanhar o setor na rede.

**Teste independente**: abrir o detalhe de um setor presente em vários hotéis, com responsáveis e cargos ocupados, e conferir os números, os nomes, a busca e os filtros.

**Cenários de aceite**:

1. **Dado** o detalhe de um setor com cargos, **quando** o colaborador o abre, **então** "Cargos do setor" mostra, em cada cargo, a quantidade de colaboradores que o ocupam no setor, somada em todas as propriedades (SET 11.01).
2. **Dado** o detalhe de um setor, **quando** o colaborador o abre, **então** "Gestão por unidade", com o subtítulo "Cada hotel tem responsáveis próprios pela {setor}.", lista as propriedades em que o setor está, cada uma com o nome, a situação, o "Responsável principal" do setor naquela propriedade e a "Equipe", com a quantidade de colaboradores do setor nela (SET 11.01).
3. **Dado** uma propriedade em que o setor tem de 1 a 5 responsáveis, **quando** o bloco é exibido, **então** o card dela mostra como "Responsável principal" o principal do setor ali (`RN-ORG-43` e `RN-ORG-44`), o mesmo da tela do setor na propriedade.
4. **Dado** o bloco "Gestão por unidade", **quando** o colaborador digita na busca, **então** a lista mostra só as propriedades cujo nome, ou o nome do responsável principal do setor nelas, contém o texto digitado.
5. **Dado** o bloco "Gestão por unidade", **quando** o colaborador aplica os filtros de situação e de região, **então** a lista mostra só as propriedades que atendem a eles. Sem filtro, a situação é "Todas".
6. **Dado** um setor presente em mais propriedades do que cabem na página, **quando** o colaborador toca em **Mostrar mais**, **então** a lista traz a página seguinte, com os mesmos busca e filtros ("Mostrando N de M hotéis" e "Mostrar mais", SET 11.01).

### História de usuário 3 - Ver quantas propriedades cada tipo tem em Vínculos (Prioridade: P2)

Em Vínculos → Propriedades, quem escolhe um tipo de propriedade vê quantas propriedades ele tem e, ao trocar os setores do tipo, quantas propriedades a troca atinge.

**Por que esta prioridade**: ajuda a medir o alcance da troca, mas a SPEC-008 já entrega as telas sem o número, com um texto que funciona sem ele (DEC-033 q1).

**Teste independente**: abrir Vínculos → Propriedades e o aviso de alcance da troca dos setores e conferir as quantidades contra o cadastro de propriedades.

**Cenários de aceite**:

1. **Dado** Vínculos → Propriedades, **quando** o colaborador abre a escolha do tipo (VINC 11.01), **então** cada tipo mostra a quantidade de propriedades dele, contando as ativas e as inativas (DEC-067 q1).
2. **Dado** o aviso de alcance da troca dos setores do tipo (VINC 11.02), **quando** ele aparece, **então** informa a quantidade de propriedades atingidas, ativas e inativas, com o texto do aviso como está (DEC-067 q1); sem o número, vale o aviso sem a quantidade (VINC 11.04, DEC-033 q1 e DEC-067 q2).

### História de usuário 4 - Tela que continua útil quando um número não pode ser mostrado (Prioridade: P1)

Os números de colaboradores e os responsáveis vêm do Serviço de Usuários (ADR-016). Quando ele não responde, ou quando o número soma propriedades fora do alcance de quem consulta, a tela segue funcionando e não mostra um número errado.

**Por que esta prioridade**: o SURA funciona 24 horas, e uma contagem não pode derrubar a lista nem exibir zero, ou um total parcial, como se fosse verdade.

**Teste independente**: simular o Serviço de Usuários indisponível e consultar com uma permissão só com escopo de propriedade, abrindo cada tela com dado agregado.

**Cenários de aceite**:

1. **Dado** o Serviço de Usuários indisponível, **quando** o colaborador abre qualquer tela desta spec, **então** a tela carrega com os demais dados, e cada número que depende desse serviço aparece como indisponível, nunca como zero (CARG 11.02, CARG 11.04 e SET 11.02).
2. **Dado** o Serviço de Usuários indisponível, **quando** o colaborador abre a lista de propriedades, **então** o card mostra "Colaboradores indisponíveis", sem avatares, igual aos demais contadores, e não como zero (PROP 11.03).
3. **Dado** o Serviço de Usuários de volta, **quando** o colaborador recarrega a tela, **então** os números voltam a aparecer.
4. **Dado** um dado que depende só de Estrutura Organizacional (cargos ativos, total e inativos e a quantidade de propriedades por tipo), **quando** o Serviço de Usuários está indisponível, **então** ele continua aparecendo normalmente.
5. **Dado** uma pessoa com a permissão de leitura só com escopo de propriedade, **quando** ela abre uma tela com um número que soma propriedades fora do alcance dela, **então** esse número não aparece, sem total parcial e sem virar zero nem "indisponível", e o restante da tela funciona (DEC-067 q3).
6. **Dado** a contagem das equipes indisponível no detalhe do setor, **quando** o bloco "Gestão por unidade" é exibido, **então** aparece o aviso "Não foi possível mostrar o tamanho das equipes agora. Os responsáveis aparecem normalmente.", a "Equipe" de cada hotel fica sem número, e os responsáveis principais continuam aparecendo enquanto os nomes puderem ser obtidos (SET 11.02).

### História de usuário 5 - Ver quem são os colaboradores no card da propriedade (Prioridade: P2)

Na lista de propriedades, quem pode consultar os usuários da propriedade vê, junto da quantidade, alguns dos colaboradores dela.

**Por que esta prioridade**: ajuda a reconhecer a equipe de cada propriedade, mas a lista funciona só com o número.

**Teste independente**: abrir a lista de propriedades com e sem a permissão de consultar usuários e conferir os avatares e a quantidade.

**Cenários de aceite**:

1. **Dado** uma propriedade com colaboradores e quem pode consultar os usuários dela, **quando** a lista de propriedades carrega, **então** o card mostra até três avatares, com as iniciais, e "N colaboradores" (PROP 11.01).
2. **Dado** uma propriedade sem colaboradores, **quando** a lista carrega, **então** o card mostra "Nenhum colaborador", sem avatar (PROP 11.02).
3. **Dado** quem não pode consultar os usuários daquela propriedade, **quando** a lista carrega, **então** o card mostra só "N colaboradores", sem avatar (FR-017).

### Dados desta spec

| Dado | Tela (frame do Figma) | Depende do Serviço de Usuários | Entra no MVP |
| --- | --- | --- | --- |
| Avatares de colaboradores no card da propriedade | Lista de propriedades — PROP 11.01 a PROP 11.03 | Sim | Sim (esclarecimento de 2026-12-09, que substitui a DOC-065 q1 neste ponto), só para quem pode consultar os usuários da propriedade |
| Indicadores da lista de cargos: ativos, total, inativos e colaboradores | Lista de cargos — CARG 11.01 e CARG 11.02 | Só "colaboradores" | Sim (DOC-065 q1), acompanhando a busca e os filtros |
| "N vinculados" em cada cargo | Lista de cargos — CARG 11.01 e CARG 11.02 | Sim | Sim (DOC-065 q1) |
| Colaboradores e propriedades do cargo, no "Resumo do cargo" | Detalhe do cargo — CARG 11.03 e CARG 11.04 | Sim (DEC-068 q2) | Sim (DOC-065 q1) |
| Seção "Colaboradores vinculados" (prévia de pessoas e **Ver todos (N)**) | Detalhe do cargo — CARG 11.03 e CARG 11.04 | Sim | Sim (esclarecimento de 2026-12-09), só com as pessoas que quem consulta pode ver |
| Colaboradores por cargo do setor | Detalhe do setor — SET 11.01 e SET 11.02 ("Cargos do setor") | Sim | Sim (DEC-028 q2 e esclarecimento de 2026-12-07) |
| "Gestão por unidade": responsável principal do setor em cada propriedade, com busca, filtros e "Mostrar mais" | Detalhe do setor — SET 11.01 e SET 11.02 (busca e filtros a desenhar; até lá, o padrão da lista de propriedades, DEC-067 q3) | Sim | Sim (DOC-065 q1 e esclarecimentos de 2026-12-07 e de 2026-12-09) |
| "Equipe" de cada hotel | Detalhe do setor — SET 11.01 e SET 11.02 | Sim | Sim (esclarecimento de 2026-12-09, que substitui a DOC-065 q1 neste ponto) |
| Quantidade de propriedades por tipo, ativas e inativas | Vínculos → Propriedades — VINC 11.01, VINC 11.02 e VINC 11.04 | Não | Sim (DOC-065 q1 e DEC-067 q1) |

### Estados das telas

Os estados valem para cada tela da tabela, no que diz respeito ao dado agregado. Os demais estados (carregando, vazio, sem resultados, erro de carregamento e sem permissão) já estão nos frames e nas specs de cada tela e não mudam.

| Estado | Comportamento do dado agregado |
| --- | --- |
| Inicial / carregando | O dado aparece junto com a tela, no mesmo carregamento, com o esqueleto do frame de carregando |
| Vazio | Sem itens, o contador mostra 0 e o avatar não é exibido ("Nenhum colaborador" no card da propriedade, PROP 11.02, e "Nenhum vinculado" no cargo, CARG 11.01). Sem propriedades, o bloco "Gestão por unidade" mostra o estado vazio da lista de propriedades, com os textos dela, até haver frame (DEC-067 q3) |
| Sem resultados | A busca ou os filtros do bloco "Gestão por unidade" sem resultado mostram o estado sem resultados da lista de propriedades, com os textos dela, até haver frame (DEC-067 q3) |
| Preenchido | O dado mostra o valor calculado na hora da consulta |
| Sucesso | Depois de uma ação que muda o número (cadastro, inativação, vínculo, troca de responsáveis), o número da tela reflete a mudança ao recarregar |
| Erro | A falha de toda a consulta segue o frame de erro de carregamento, com **Tentar novamente** |
| Indisponível | Com o Serviço de Usuários fora, o número ou o nome que depende dele aparece como "—" ou "indisponível", com um aviso, como no PROP 11.03 ("Colaboradores indisponíveis", sem avatares), CARG 11.02, CARG 11.04 ("Colaboradores vinculados" com **Tentar novamente**) e SET 11.02 (aviso do tamanho das equipes); o restante da tela funciona |
| Sem permissão | O dado agregado só aparece para quem pode ver a tela; sem permissão, vale o frame de sem permissão da tela. Com a permissão só com escopo, o número que soma propriedades fora do alcance só não aparece, sem virar zero nem "indisponível", e a tela segue (DEC-067 q3) |
| Confirmação | Os números usados em avisos de confirmação (como a quantidade de propriedades do VINC 11.02) seguem a regra de indisponibilidade; sem o número, o aviso usa o texto sem quantidade (VINC 11.04, DEC-033 q1) |
| Offline | Sem rede, a tela segue o comportamento offline do aplicativo; o número não é calculado no aparelho |

### Casos de borda

- Cargo ocupado por várias pessoas em várias propriedades: a pessoa conta uma vez em cada total, e a regra de contagem é a mesma das contagens que já existem (vínculo oficial; convite pendente não conta).
- Colaborador com vínculo em mais de uma propriedade: conta uma vez por propriedade e uma vez no total do cargo.
- Indicador "Colaboradores" da lista de cargos com filtro: conta uma vez cada pessoa que ocupa um dos cargos que atendem à busca e aos filtros.
- Cargo, setor ou propriedade inativos: o número continua aparecendo no detalhe, porque o registro inativo continua consultável.
- Setor presente em propriedade sem nenhum colaborador: aparece com 0, e não como indisponível; no bloco "Gestão por unidade", a propriedade aparece com a "Equipe" 0 e sem responsável principal.
- Responsável principal do setor que deixa o setor ou é inativado: some do card da propriedade, porque a responsabilidade se encerra, e o card passa a mostrar o novo principal (`RN-ORG-44` e `RN-ORG-47`).
- Busca que coincide com o nome da propriedade e com o do responsável principal: a propriedade aparece uma vez.
- Pessoa com `users.users.read` só com escopo: os avatares e a prévia de "Colaboradores vinculados" mostram só pessoas no alcance dela; o card de uma propriedade fora do alcance não mostra avatares.
- Lista com muitos itens e paginação: o dado de cada item vem da mesma consulta da página, sem consulta extra por item.
- Serviço de Usuários lento (acima do tempo aceito): tratado como indisponível, sem travar a tela.
- Serviço de Usuários indisponível durante a busca pelo nome do responsável principal: a busca pelo nome da propriedade continua funcionando, e os nomes dos responsáveis aparecem como indisponíveis, porque vêm do Serviço de Usuários (ADR-016).

## Requisitos *(obrigatório)*

### Requisitos funcionais

- **FR-001**: Cada dado da tabela "Dados desta spec" DEVE seguir a marca de MVP registrada nela, com a decisão citada pelo id.
- **FR-002**: Cada dado aprovado DEVE aparecer na tela indicada, calculado pelo sistema, sem exigir do aplicativo uma consulta por item da lista.
- **FR-003**: Cada dado que depende dos colaboradores DEVE vir do Serviço de Usuários, inclusive a quantidade de propriedades e de colaboradores por cargo (DEC-068 q2), e o Serviço de Estrutura Organizacional MUST NOT ler o banco dele (ADR-001 e ADR-016).
- **FR-004**: Com o Serviço de Usuários indisponível, a tela DEVE continuar respondendo, e cada número ou nome que depende dele DEVE aparecer como indisponível, nunca como zero.
- **FR-005**: Os dados que dependem só de Estrutura Organizacional DEVEM continuar aparecendo com o Serviço de Usuários indisponível.
- **FR-006**: A regra de quem é colaborador contado DEVE ser a das contagens existentes: vínculo oficial ativo; convite pendente não conta.
- **FR-007**: As telas MUST NOT mostrar os dados marcados como fora do MVP na tabela, nem reservar espaço para eles.
- **FR-008**: O campo e a operação de cada dado aprovado DEVEM estar nos contratos de Estrutura Organizacional e de Usuários antes da implementação.
- **FR-009**: O dado agregado DEVE respeitar a permissão de leitura da tela em que aparece; ninguém vê, pelo número, o que não poderia ver pela lista. Para quem tem a permissão só com escopo de propriedade, o número que soma propriedades fora do alcance MUST NOT aparecer, nem como total parcial (ADR-007), nem como zero ou "indisponível" (DEC-067 q3), e o restante da tela DEVE funcionar.
- **FR-010**: A quantidade de colaboradores de uma propriedade DEVE ter, quando o Serviço de Usuários não responde, o mesmo comportamento de indisponibilidade dos demais contadores.
- **FR-011**: Os indicadores da lista de cargos (ativos, total, inativos e colaboradores) DEVEM acompanhar a busca e os filtros aplicados na lista.
- **FR-012**: "Gestão por unidade" DEVE mostrar, em cada propriedade em que o setor está (ADR-017), o responsável principal do setor naquela propriedade (`RN-ORG-43` e `RN-ORG-44`, entre os de 0 a 5 da DOC-068 q6 e q7), sem criar um segundo cadastro de responsável, e a "Equipe", com a quantidade de colaboradores do setor naquela propriedade, pela contagem por setor na propriedade que já existe (SET 11.01 e SET 11.02).
- **FR-013**: A busca de "Gestão por unidade" DEVE encontrar a propriedade pelo nome dela ou pelo nome do responsável principal do setor nela, e os filtros DEVEM ser a situação da propriedade, com "Todas" como padrão (DEC-012), e a região, como na lista de propriedades.
- **FR-014**: "Cargos do setor" DEVE mostrar, em cada cargo, a quantidade de colaboradores que o ocupam no setor, somada em todas as propriedades.
- **FR-015**: O detalhe do cargo DEVE mostrar a seção "Colaboradores vinculados", com até três colaboradores do cargo (avatar, nome e propriedade) e **Ver todos (N)**, que abre a lista de usuários filtrada pelo cargo, e, com o Serviço de Usuários indisponível, o aviso com **Tentar novamente** (CARG 11.03 e CARG 11.04).
- **FR-016**: O card da propriedade na lista DEVE mostrar até três avatares, com as iniciais, de colaboradores da propriedade, junto de "N colaboradores"; sem colaboradores ou com o Serviço de Usuários indisponível, nenhum avatar (PROP 11.01 a PROP 11.03).
- **FR-017**: Os avatares do card da propriedade e a seção "Colaboradores vinculados" DEVEM mostrar só pessoas que quem consulta pode ver pela permissão `users.users.read`, com o escopo da matriz de permissões de Usuários; sem essa permissão, o card mostra só "N colaboradores", e a seção não aparece. Para quem tem a permissão só com escopo, **Ver todos** MUST NOT mostrar um total que some propriedades fora do alcance (ADR-007).

### Entidades principais

- **Contador ou dado agregado**: número ou resumo exibido numa tela e calculado a partir de cadastros que podem estar em serviços diferentes; tem a tela em que aparece, o serviço de origem e a regra de indisponibilidade.
- **Propriedade, Setor, Cargo e Tipo de propriedade**: os cadastros em que cada número é exibido; o cargo é do catálogo, sem setor próprio (ADR-030).
- **Responsável do setor na propriedade**: colaborador do setor numa propriedade que responde pelo setor ali, de 0 a 5 por propriedade, um deles o principal (`RN-ORG-41` a `RN-ORG-54`); "Gestão por unidade" mostra o principal.
- **Colaborador (vínculo oficial)**: a pessoa contada; vem do Serviço de Usuários.

## Critérios de sucesso *(obrigatório)*

### Resultados mensuráveis

- **SC-001**: 100% dos dados da tabela "Dados desta spec" têm a marca de MVP com a decisão citada pelo id.
- **SC-002**: Em cada tela com dado aprovado, o colaborador vê os números no mesmo carregamento da tela, sem etapa extra de espera por item.
- **SC-003**: Com o Serviço de Usuários indisponível, 100% das telas desta spec carregam com os demais dados, e nenhuma mostra zero no lugar do número indisponível.
- **SC-004**: Em 100% das conferências por amostra, o número exibido é igual ao obtido contando à mão nos cadastros e no Serviço de Usuários.
- **SC-005**: Nenhuma tela mostra um dado marcado como fora do MVP.
- **SC-006**: Com a permissão só com escopo de propriedade, nenhuma tela desta spec mostra um total parcial.

## Premissas

- Os contadores já existentes (`Property.collaboratorsCount`, `Property.jobTitlesCount`, `Sector.propertiesCount`, `Sector.collaboratorsCount` e a contagem por setor na propriedade) estão entregues e não são descritos de novo; só a indisponibilidade da propriedade é revista (FR-010). A forma como o contrato representa o número indisponível fica no plano.
- O código interno do cargo e do setor não aparece nas telas (`RN-ORG-66`, `RN-ORG-88`, DOC-070 q2), mesmo que o frame o mostre.
- Esta spec não decide tela, fluxo ou layout: os frames do Figma são a referência, e o que falta desenhar está no aviso "Telas a desenhar" da seção "Telas e frames do Figma".
- Os responsáveis do setor na propriedade são entregues pela SPEC-009 (Setor dentro da propriedade, PR #145) e pela SPEC-013 (Responsáveis de propriedade e de setor, PR #150). O bloco "Gestão por unidade" depende delas.
- A tabela "Dados desta spec" registra o que fica fora do MVP, para que o design, o frontend e o backend não o tratem como pendência.
- Os frames PROP 11.01 a 11.03, CARG 11.01 a 11.04, SET 11.01 e 11.02 e VINC 11.01 a 11.04 foram conferidos pelo MCP do Figma em 2026-12-09; as propriedades visuais não são copiadas aqui.
