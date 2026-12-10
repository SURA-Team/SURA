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

## Dependências entre specs

Dependências declaradas neste `spec.md` com specs que ainda não têm merge na `dev`:

- SPEC-008 — Vínculos: destino da ação **Vincular a propriedades** da confirmação do cadastro (SET 06.25, FR-006) (confirmar na trilha de specs).

## Telas e frames do Figma

Frames da página SPEC 006 — SETORES, seção Mobile, do arquivo WIREFRAME ([página](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3120-4590)). Os frames trazem os textos e os estados de cada tela; esta spec não copia propriedades visuais. Onde o frame diverge da seção 6 da Especificação de UX/UI ou das Mensagens de Estrutura Organizacional (por exemplo, **Cadastrar setor** no lugar de **Adicionar setor** e **Carregar a versão mais nova** no lugar de **Recarregar versão atual**), vale o frame, e o ajuste desses documentos é da UX/UI.

| Tela | Frames | Estados que se aplicam | Depende de |
| --- | --- | --- | --- |
| Lista de setores | [SET 06.01 · Preenchida (Propriedades)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3120-4593), [SET 06.02 · Painel por Colaboradores](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3120-4853), [SET 06.03 · Colaboradores indisponíveis](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3120-5095), [SET 06.04 · Mostrar mais carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3120-5334), [SET 06.05 · Erro ao carregar mais](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3120-5518), [SET 06.06 · Leitura sem cadastro](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3120-5706) | Inicial, preenchido, carregamento (mais itens), erro (mais itens), indisponível (colaboradores) | — |
| Lista, estados | [SET 06.07 · Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3120-5940), [SET 06.08 · Vazio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3120-6035), [SET 06.09 · Sem resultados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3120-6100), [SET 06.10 · Erro ao carregar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3120-6177), [SET 06.11 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3120-6249), [SET 06.12 · Sem conexão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3120-6299) | Carregamento, vazio, sem resultados, erro, sem permissão, offline | — |
| Filtros e ordenação | [SET 06.13 · Filtros, painel aberto](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3120-6556), [SET 06.14 · Opções de Tipo de setor](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3120-6746), [SET 06.15 · Lista filtrada](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3120-6948), [SET 06.16 · Ordenação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3120-7152) | Inicial, preenchido | — |
| Exportar relatório | [SET 06.17 · Gerando o arquivo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3120-7273), [SET 06.18 · Arquivo baixado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3120-7515), [SET 06.19 · Falha](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3120-7770), [SET 06.20 · Com filtros aplicados](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3120-8012) | Carregamento, sucesso, erro | — |
| Cadastro | [SET 06.21 · Dados (inicial)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3121-5593), [SET 06.22 · Dados (preenchido)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3121-5688), [SET 06.23 · Tipo do setor](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3121-5781), [SET 06.24 · Revisão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3121-5872), [SET 06.25 · Concluído](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3121-5966) | Inicial, preenchido, sucesso | SPEC-008 (confirmar na trilha) |
| Cadastro, estados | [SET 06.26 · Campos obrigatórios](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3121-6052), [SET 06.27 · Enviando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3121-6154), [SET 06.28 · Nome já usado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3121-6250), [SET 06.30 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3121-6375), [SET 06.31 · Sem conexão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3121-6385) | Erro, carregamento, sem permissão, offline | — |
| Detalhe do setor | [SET 06.32 · Preenchido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3121-6479), [SET 06.33 · Setor sem cargos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3121-6655), [SET 06.34 · Setor sem presença](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3121-6791), [SET 06.35 · Só leitura](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3121-6917), [SET 06.36 · Setor inativo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3121-7075) | Preenchido, vazio (sem cargos ou sem presença), inativo | — |
| Detalhe, estados | [SET 06.37 · Carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3121-7251), [SET 06.38 · Colaboradores indisponíveis](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3121-7309), [SET 06.39 · Erro ao carregar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3121-7486), [SET 06.40 · Setor não encontrado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3121-7538), [SET 06.41 · Sem conexão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3121-7596) | Carregamento, indisponível (colaboradores), erro, não encontrado, offline | — |
| Inativar setor | [SET 06.42 · Confirmação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3123-6396), [SET 06.43 · Inativando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3123-6432), [SET 06.44 · Bloqueio por tipo de propriedade](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3123-6464), [SET 06.45 · Serviço de Usuários indisponível](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3123-6490), [SET 06.46 · Setor mudou](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3123-6502), [SET 06.47 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3123-6514), [SET 06.48 · Setor inativado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3123-6519) | Confirmação, carregamento, erro (bloqueio e conflito), indisponível, sem permissão, sucesso | — |
| Edição | [SET 06.49 · Dados gerais](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3123-6606), [SET 06.50 · Nome alterado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3123-6695), [SET 06.51 · Antes de confirmar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3123-6796), [SET 06.52 · Tipo alterado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3123-6801), [SET 06.53 · Salvando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3123-6888), [SET 06.54 · Alterações salvas](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3123-6977) | Inicial, preenchido, confirmação, carregamento, sucesso | — |
| Edição, estados | [SET 06.55 · Nome já usado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3123-7045), [SET 06.56 · Nome obrigatório](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3123-7136), [SET 06.57 · Conflito de edição](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3123-7246), [SET 06.58 · Ver alterações](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3123-7251), [SET 06.59 · Descartar alterações](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3123-7332), [SET 06.60 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3123-7344), [SET 06.61 · Sem conexão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3123-7354) | Erro (validação e conflito), confirmação, sem permissão, offline | — |

O aviso 'Rascunho salvo' (SPEC-014) foi ocultado dos frames de entrega desta spec (SET 06.21 a 06.24, 06.26 a 06.28 e 06.31), conforme as Regras para telas do SURA (E2). Não implementar. O SET 06.29 ("Continuar de onde parou?") saiu da tabela pelo mesmo motivo; o texto "O rascunho continua salvo." do SET 06.31 também não é implementado (ver Clarificações, sessão 2026-12-10).

Componentes do Design System, citados pelo nome (seção 10 da Especificação de UX/UI): Stepper (etapas do cadastro), Input e Select (nome e tipo), Button (ações e barra fixa), Card (setor e resumo), Badge & Chip (situação e filtros), Search (busca), Pop-Up (confirmações, bloqueio e sem permissão), Alert (erros), Loader (carregando), Toast/aviso (alterações salvas).

> **Campos obrigatórios e opcionais (DEC-063 q2):** no cadastro, os campos opcionais levam "(opcional)" no rótulo e os obrigatórios ficam sem marca; na edição, os rótulos ficam sem o sufixo (FR-006 e FR-014).

> **Divergência resolvida:** por decisão de Eduardo Kipper de 2026-11-09 (DOC-067), o cadastro e a edição não têm etapa nem seção de cargos, e o relatório não tem tela própria; a página da spec segue essa decisão (SET 06.21 a 06.25 e 06.49 sem cargos; o estado "gerando" e a falha do relatório ficam na própria lista, SET 06.17 a 06.19, FR-016). Os frames antigos de cargos no cadastro e na edição e do relatório em tela não estão na página e não são implementados.

> **Divergência resolvida:** o frame SET 06.25 traz **Vincular a propriedades**, **Ver setor** e **Cadastrar outro setor**, e a seção 6.2 da Especificação de UX/UI traz **Ver setor** e **Voltar à lista**. Vale o frame (FR-006); o ajuste da seção 6.2 é da UX/UI.

> **Frame sem requisito:** a ordenação dos SET 06.01 e 06.16 ("Ordenar: Nome", com Nome ou Data de cadastro e Crescente ou Decrescente) vai além do "Ordenar: A–Z" da FR-002, embora o contrato já aceite `sortBy` (`name` ou `createdAt`) e `sortOrder`. A PO decide se entra. A paginação de "Presente em" no detalhe (SET 06.32) entrou nesta spec (FR-021, DEC-063 q1).

## Clarificações

### Sessão 2026-11-27

- Q: O bloco "Responsáveis por hotel" (gerente e equipe de cada hotel) entra no detalhe do setor nesta spec? → A: Não. Fica para a SPEC-011 (Contadores e dados agregados das telas); o detalhe sai sem o bloco.
- Q: Quem pode exportar o relatório de setores: qualquer pessoa que lê setores, ou só quem tiver permissão própria de exportação? → A: Quem tem a permissão de leitura de setores, como no ADR-018; a auditoria de cada exportação (FR-017) cobre o risco, e uma permissão própria pode ser acrescentada depois.
- Q: Ao inativar um setor, a confirmação deve informar quantos cargos vão sair da lista dele? → A: Sim. A confirmação informa a quantidade, a partir da lista de cargos do setor que o detalhe já mostra, sem operação nova no contrato; o texto é validado pela UX/UI.
- Q: Qual alteração na edição do setor abre o pop-up "Antes de confirmar"? → A: Só a troca de nome. A troca de tipo não abre o pop-up, e o seletor "Seção da edição" deixa de existir, porque a edição fica só com os dados gerais.
- Q: Quais ações a confirmação de "Setor cadastrado" oferece? → A: **Vincular a propriedades**, **Ver setor** e **Cadastrar outro setor**, como no frame SET 02.8; o destino de **Vincular a propriedades** é Vínculos (SPEC-008), e o texto e o desenho finais são validados pela UX/UI.

### Sessão 2026-12-09

- Q: A conclusão da inativação do setor (SET 06.48) mostra o número de convites cancelados? → A: Não, até a SPEC-010 entregar o número: a conclusão aparece sem o número de convites cancelados, como o PROP 05.21. A API não tem o número depois de inativar, e a SPEC-010 passa a mostrá-lo (DEC-061 q2). (DEC-061 q1, Bee, 2026-12-09)
- Q: A paginação de "Presente em" no detalhe do setor (SET 06.32) entra nesta spec? → A: Sim, com "Mostrar mais" no padrão das listas (DEC-044 q2 e DEC-046 q1). Se o contrato não paginar, o Tech Lead ajusta o `plan.md`. A ordenação por Nome ou Data, crescente ou decrescente (SET 06.01 e 06.16), não foi decidida. (DEC-063 q1, Bee, 2026-12-09)
- Q: Como o cadastro e a edição indicam os campos obrigatórios e os opcionais? → A: "(opcional)" entra no rótulo dos campos opcionais, só no cadastro; os obrigatórios ficam sem marca, e na edição o rótulo fica sem o sufixo. (DEC-063 q2, Bee, 2026-12-09)

### Sessão 2026-12-10

- Q: O rascunho do cadastro ("Rascunho salvo" e "Continuar de onde parou?", SET 06.29) entra nesta spec? → A: Não; o rascunho sai desta spec, como na DEC-079 q2 da SPEC-001, e volta quando existir o mecanismo de rascunho (SPEC-014), com o parecer do Jurídico; "Cancelar" sai sem pop-up e sem guardar rascunho. A SPEC-014 não é dependência direta desta spec (Regras para telas do SURA, E2; decisão da UX/UI de 2026-12-10, a registrar na aba Decisões do Suricato).

## Cenários de usuário e testes *(obrigatório)*

### História de usuário 1 - Encontrar e comparar setores na lista (Prioridade: P1)

O colaborador com permissão de leitura de setores abre "Setores" e vê a presença de cada setor nos hotéis e nas sedes, busca e filtra a lista e navega pelos resultados.

**Por que esta prioridade**: é a porta de entrada de todas as ações de setor, e as telas atuais ainda não seguem a revisão do Figma (painel de presença, filtros, paginação e estados).

**Teste independente**: com o `org-api` real ou o mock do contrato, um colaborador com permissão abre a lista e usa painel, busca, filtros, ordenação e "Mostrar mais".

**Cenários de aceite**:

1. **Dado** um colaborador com permissão, **quando** abre a lista, **então** vê o painel "Presença nos hotéis e sedes", que alterna entre Propriedades e Colaboradores, com o setor de maior alcance destacado e uma barra por setor, e abaixo os cards de "Todos os setores" em ordem alfabética, como em SET 06.01 e 06.02.
2. **Dado** a lista aberta, **quando** o colaborador troca a métrica do painel para Colaboradores, **então** o painel mostra o alcance por colaboradores; **e** se o Serviço de Usuários não responder, o painel mostra a lista sem o valor de colaboradores, com o aviso do SET 06.03 e sem erro de tela (`value` e `max` nulos no contrato).
3. **Dado** a lista com mais setores do que cabem na página, **quando** o colaborador toca em "Mostrar mais", **então** a lista acrescenta os próximos itens e mostra "Mostrando X de Y setores" (SET 06.01); **e** enquanto carrega e em falha, a lista mostra os estados SET 06.04 e 06.05.
4. **Dado** o painel de filtros, **quando** o colaborador escolhe "Tipo de propriedade" (Hotel ou Sede), "Tipo de setor" ou "Situação" e toca em "Ver <N> setores", **então** a lista mostra só os setores que atendem aos filtros, com o total do resultado filtrado, como em SET 06.13, 06.14 e 06.15.
5. **Dado** o painel de filtros, **quando** o colaborador toca em "Limpar", **então** os filtros voltam ao padrão (situação "Todas") e a lista volta ao resultado completo.
6. **Dado** uma busca ou filtro sem resultado, **quando** a lista é atualizada, **então** aparece o estado "Sem resultados" (SET 06.09), sem o painel de presença.
7. **Dado** que não há setor cadastrado, **quando** abre a lista, **então** aparece o estado "Vazio" (SET 06.08), com o botão **Cadastrar setor** para quem tem permissão.
8. **Dado** uma falha ao carregar, **quando** a lista é aberta, **então** aparece o estado de erro (SET 06.10) com a opção de tentar de novo; **e** durante o carregamento aparece o estado SET 06.07.
9. **Dado** um colaborador sem permissão de leitura, **quando** abre a lista, **então** vê o aviso do frame SET 06.11.
10. **Dado** a lista, **quando** o colaborador com permissão de cadastro rola a tela, **então** o botão **Cadastrar setor** continua fixo no rodapé, como em SET 06.01; **e** quem só tem leitura vê a lista sem o botão (SET 06.06).

---

### História de usuário 2 - Cadastrar um setor (Prioridade: P1)

O colaborador com permissão informa o nome e o tipo do setor, revisa e cadastra. O setor nasce ativo, sem cargos e sem presença; os cargos e a presença são definidos em Vínculos.

**Por que esta prioridade**: é a única forma de criar um setor, e a revisão de telas traz etapas, erros e conclusão novos.

**Teste independente**: com o `org-api` real ou o mock, um colaborador com permissão cadastra um setor com nome inédito e o vê na lista e no detalhe.

**Cenários de aceite**:

1. **Dado** um colaborador com permissão, **quando** abre o cadastro, **então** vê o indicador de etapas (Dados e Revisão) com o tempo estimado, como em SET 06.21 e SET 06.24, **e** nenhuma etapa de cargos.
2. **Dado** a etapa Dados sem nome ou sem tipo, **quando** tenta avançar, **então** o cadastro não avança e o campo ausente é indicado como em SET 06.26.
3. **Dado** nome e tipo preenchidos, **quando** o colaborador revisa e toca em **Cadastrar setor**, **então** vê o estado "Enviando" (SET 06.27) e, ao fim, a confirmação de cadastro concluído (SET 06.25).
4. **Dado** um nome já usado por outro setor, mesmo com outras maiúsculas ou acentos, **quando** o colaborador envia, **então** o cadastro volta à etapa Dados, com o campo Nome em destaque e a mensagem de duplicidade (SET 06.28).
5. *(Saiu desta spec: o rascunho do cadastro e o "Continuar de onde parou?" voltam quando existir o mecanismo de rascunho da SPEC-014. Ver Clarificações, sessão 2026-12-10.)*
6. **Dado** um colaborador sem permissão de cadastro, **quando** tenta cadastrar, **então** vê o aviso do frame SET 06.30.
7. **Dado** um setor cadastrado, **quando** o colaborador o abre, **então** nenhuma tela mostra o código interno (`RN-ORG-66`).

---

### História de usuário 3 - Consultar o detalhe e inativar o setor (Prioridade: P2)

O colaborador abre o setor, vê o resumo e os cargos, e o Administrador inativa o setor, com confirmação e, quando houver, o bloqueio.

**Por que esta prioridade**: completa o ciclo do setor; a inativação envolve regras de bloqueio já decididas e dados ainda pendentes.

**Teste independente**: com o mock do contrato, o colaborador abre um setor com presença, com e sem cargos, e inativa um setor sem vínculo com tipo de propriedade.

**Cenários de aceite**:

1. **Dado** um setor, **quando** o colaborador abre o detalhe, **então** vê o resumo (nome, situação, quantidade de propriedades e de colaboradores) e as propriedades em que o setor está ativo, como em SET 06.32 (`RN-ORG-166`); **e** um setor sem presença aparece como em SET 06.34.
2. **Dado** um setor com cargos, **quando** o colaborador abre o detalhe, **então** vê "Cargos do setor", com sigla, nome, quantidade de colaboradores e **Ver** em cada cargo (SET 06.32); **e** um setor sem cargos aparece como em SET 06.33.
3. **Dado** um colaborador com permissão de edição, **quando** abre o detalhe, **então** vê as ações **Editar setor** e **Inativar setor** (bloco no fim da tela, com a explicação do efeito), como em SET 06.32; **e** quem só tem leitura vê o detalhe sem essas ações (SET 06.35).
4. **Dado** um Administrador, **quando** toca em **Inativar setor** num setor sem vínculo com tipo de propriedade, **então** vê a confirmação de inativação (SET 06.42), com a quantidade de cargos que saem da lista do setor, e, confirmada, o setor é inativado (SET 06.43 e 06.48), mesmo com cargos ativos na lista dele; **e** os cargos saem da lista desse setor e continuam ativos nos demais.
5. **Dado** um setor vinculado a algum tipo de propriedade, **quando** o Administrador tenta inativá-lo, **então** vê o bloqueio (SET 06.44) com os tipos de propriedade em que o setor está, e **Ver colaboradores** abre a tela de usuários filtrada pelo setor.
6. **Dado** um setor com convites pendentes, **quando** é inativado, **então** os convites são cancelados e quem enviou cada um é notificado no aplicativo, com o motivo; a tela do setor inativado (SET 06.48) aparece sem o número de convites cancelados até a SPEC-010 entregá-lo (DEC-061 q1).
7. **Dado** que o Serviço de Usuários está indisponível, **quando** o Administrador inativa um setor, **então** a inativação é recusada, nada é alterado e o setor continua ativo (SET 06.45).
8. **Dado** um colaborador sem permissão de inativar, **quando** tenta inativar, **então** vê o aviso do frame SET 06.47.
9. **Dado** um setor inativo, **quando** o colaborador com permissão abre o detalhe, **então** a ação **Reativar** aparece no lugar de **Inativar**, como em SET 06.36 (já entregue; esta spec só a posiciona junto aos novos botões).
10. **Dado** um setor presente em mais propriedades do que cabem na página, **quando** o colaborador toca em "Mostrar mais" em "Presente em", **então** o detalhe acrescenta as próximas propriedades e mostra "Mostrando X de Y propriedades", como em SET 06.32, no padrão das listas (DEC-063 q1).

---

### História de usuário 4 - Editar os dados gerais do setor (Prioridade: P2)

O colaborador com permissão altera o nome e o tipo do setor. A troca de nome é confirmada antes e fica no histórico.

**Por que esta prioridade**: a edição já existe, mas a revisão de telas traz confirmação, conflito e descarte novos.

**Teste independente**: com o mock, o colaborador edita o nome, confirma e vê a alteração salva; uma segunda edição com versão antiga é recusada.

**Cenários de aceite**:

1. **Dado** um colaborador com permissão, **quando** abre a edição, **então** vê os dados gerais do setor (SET 06.49), **sem** seção de cargos, e o aviso de que as alterações ficam no histórico do setor.
2. **Dado** uma troca de nome, **quando** o colaborador confirma, **então** vê antes o aviso "Antes de confirmar" (SET 06.50 e 06.51), com **Confirmar mesmo assim** e **Cancelar**.
3. **Dado** uma edição válida, **quando** o colaborador salva, **então** vê o estado salvando (SET 06.53) e a confirmação de alterações salvas (SET 06.54), e a troca de nome fica no histórico com o nome anterior e o novo.
4. **Dado** que o setor mudou depois de carregado (HTTP 412), **quando** o colaborador salva, **então** nada é salvo e aparece o aviso SET 06.57, com **Ver alterações** (SET 06.58) e **Carregar a versão mais nova**.
5. **Dado** alterações não salvas, **quando** o colaborador tenta sair, **então** vê a confirmação de descarte (SET 06.59).
6. **Dado** um nome já usado por outro setor, **quando** o colaborador salva, **então** a edição é recusada com a mensagem de duplicidade (SET 06.55).
7. **Dado** um colaborador sem permissão de edição, **quando** tenta editar, **então** vê o aviso do frame SET 06.60.

---

### História de usuário 5 - Exportar o relatório de setores em CSV (Prioridade: P2)

O colaborador com permissão de leitura aplica busca e filtros na lista e exporta o relatório, que é um arquivo CSV gerado na hora e baixado direto, sem tela própria.

**Por que esta prioridade**: o contrato e o `org-api` já exportam; falta o aplicativo e o backend respeitarem o filtro por tipo de propriedade e os estados de geração e falha.

**Teste independente**: com o `org-api` real, o colaborador filtra por "Hotel" e exporta; o arquivo traz só as linhas da lista filtrada.

**Cenários de aceite**:

1. **Dado** a lista com busca e filtros aplicados, **quando** o colaborador toca em **Exportar relatório**, **então** o arquivo CSV traz exatamente os setores da lista filtrada, sem paginação, como avisa o SET 06.20 (com a situação "Todas", envia `status=all`).
2. **Dado** o filtro "Tipo de propriedade" = Hotel, **quando** o colaborador exporta, **então** o arquivo traz as mesmas linhas da lista com esse filtro.
3. **Dado** a exportação em andamento, **quando** o colaborador olha a ação, **então** ela fica bloqueada e mostra que está gerando (SET 06.17); **e** ao concluir, a lista avisa que o relatório foi exportado (SET 06.18); **e** em falha, a tela informa o erro e permite tentar de novo (SET 06.19).
4. **Dado** o arquivo exportado, **quando** aberto no Excel em português do Brasil, **então** abre com as colunas Setor, Tipo, Presença, Propriedades, Colaboradores e Status, conforme o ADR-018.
5. **Dado** cada exportação, **quando** concluída, **então** a auditoria registra usuário, instante, filtros e quantidade de linhas.
6. **Dado** um colaborador sem permissão de leitura de setores, **quando** abre a lista, **então** não vê a ação de exportar e a exportação direta é recusada.

---

### Casos de borda

- Um setor sem vínculo com tipo de propriedade mostra presença vazia, com o texto da seção 5.1 das Mensagens, na lista e no detalhe (SET 06.34).
- Serviço de Usuários indisponível: a contagem de colaboradores fica vazia na lista, no detalhe, no painel e no CSV, sem derrubar a tela (SET 06.03 e 06.38).
- Filtro por tipo de propriedade sem setor correspondente leva ao estado "Sem resultados", não ao erro.
- Valor inválido ou desconhecido nos parâmetros de `listSectors` e `exportSectorsReport` é recusado com HTTP 400 e `VALIDATION_ERROR` (ADR-011).
- Edição ou inativação com versão desatualizada é recusada (HTTP 412), e a tela recarrega a situação atual (4.3 da Especificação de UX/UI; SET 06.46 e 06.57).
- Reativação de setor já ativo: nada é alterado e a tela recarrega a situação atual.
- Nome com caixa ou acentos diferentes de um nome existente conta como duplicado (`RN-ORG-67`).
- Sem conexão: as ações mostram o estado offline e não alteram o setor (SET 06.12, 06.31, 06.41 e 06.61).

## Requisitos *(obrigatório)*

### Requisitos funcionais

Lista

- **FR-001**: O aplicativo DEVE mostrar na lista o painel "Presença nos hotéis e sedes" (Propriedades ou Colaboradores), com o setor de maior alcance destacado e uma barra por setor, nos estados em que a lista tem resultados (SET 06.01 a 06.06) e DEVE ocultá-lo nos estados vazio, sem resultados e erro.
- **FR-002**: O aplicativo DEVE oferecer busca de setor, painel de filtros ("Tipo de propriedade", "Tipo de setor" e "Situação", com "Limpar" e "Ver <N> setores"), ordenação ("Ordenar: A–Z") e o total de setores (SET 06.13 a 06.16).
- **FR-003**: O aplicativo DEVE mostrar cada setor num card com nome, situação, "Presente em" (hotéis, sedes ou os dois), quantidade de hotéis/sedes e de colaboradores, e DEVE paginar com "Mostrando X de Y setores" e "Mostrar mais".
- **FR-004**: O filtro "Tipo de propriedade" (Hotel ou Sede) DEVE usar `presence`, e a lista NÃO DEVE ter filtro por propriedade (decisão DOC-067 de 2026-11-09). O `org-api` DEVE devolver em `listSectors` só os setores cuja presença contém o valor e `totalItems` do resultado filtrado.
- **FR-005**: A lista DEVE ter os estados carregando, vazio, sem resultados, erro de carregamento e sem permissão, e o botão fixo **Cadastrar setor** só para quem tem `structures.sectors.create` (SET 06.07 a 06.11 e 06.06).

Cadastro

- **FR-006**: O cadastro DEVE ter duas etapas (Dados e Revisão), com nome e tipo obrigatórios, indicador de etapas com tempo estimado e barra de ação fixa. NÃO DEVE pedir cargos nem enviar `jobTitleIds`. Ao concluir, DEVE mostrar a confirmação de SET 06.25 com as ações **Vincular a propriedades**, **Ver setor** e **Cadastrar outro setor** (sessão de clarificação de 2026-11-27); o destino de **Vincular a propriedades** é Vínculos (SPEC-008). Os campos opcionais do cadastro DEVEM levar "(opcional)" no rótulo, e os obrigatórios ficam sem marca (DEC-063 q2).
- **FR-007**: O cadastro DEVE recusar nome ou tipo ausente, indicando o campo, e DEVE recusar nome já usado, sem diferenciar maiúsculas e acentos, voltando à etapa Dados com a mensagem de duplicidade.
- **FR-008**: O cadastro DEVE mostrar os estados enviando, erro de validação e sem permissão, e "Cancelar" DEVE sair sem pop-up e sem guardar rascunho (SET 06.26, 06.27 e 06.30; sessão de clarificação de 2026-12-10).
- **FR-009**: O setor DEVE nascer ativo, sem cargos, com presença vazia e contagens em zero, e o código interno NÃO DEVE aparecer em nenhuma tela (`RN-ORG-66`).

Detalhe e inativação

- **FR-010**: O detalhe DEVE mostrar nome, situação, quantidade de propriedades e de colaboradores, as propriedades em que o setor está ativo, os "Cargos do setor" (só leitura) e o setor sem cargos, e DEVE ter as ações **Editar setor** e **Inativar setor** (ou **Reativar**) conforme a permissão (SET 06.32 a 06.36).
- **FR-011**: O detalhe NÃO DEVE mostrar o bloco "Responsáveis por hotel" (gerente e equipe por hotel) nesta entrega. Ele fica para a SPEC-011 (Contadores e dados agregados das telas), onde a PO decide quais dados agregados entram no MVP (sessão de clarificação de 2026-11-27).
- **FR-012**: A inativação DEVE pedir confirmação; DEVE ser bloqueada apenas pelo vínculo com algum tipo de propriedade, mostrando os tipos em que o setor está, com **Ver colaboradores** abrindo a tela de usuários filtrada pelo setor; e DEVE ser recusada, sem alterar nada, com o Serviço de Usuários indisponível (SET 06.42 a 06.45). Cargos ativos na lista do setor NÃO DEVEM impedir; ao inativar, saem da lista do setor e continuam ativos nos demais.
- **FR-013**: Ao inativar, os convites pendentes associados ao setor DEVEM ser cancelados, e quem enviou cada convite DEVE ser notificado no aplicativo, com o motivo. Até a SPEC-010 entregar o número de convites cancelados, a conclusão (SET 06.48) DEVE aparecer sem ele (DEC-061 q1). O mecanismo e o texto da notificação ainda não estão documentados (ver Premissas). A confirmação da inativação DEVE informar a quantidade de cargos que saem da lista do setor, a partir da lista de cargos do setor que o detalhe já mostra (sessão de clarificação de 2026-11-27).
- **FR-021**: O detalhe DEVE paginar as propriedades de "Presente em", com "Mostrando X de Y propriedades" e "Mostrar mais", no padrão das listas (DEC-044 q2 e DEC-046 q1), como em SET 06.32 (DEC-063 q1). Se o contrato não paginar, o Tech Lead ajusta o `plan.md`.

Edição

- **FR-014**: A edição DEVE alterar só os dados gerais (nome e tipo), sem seção de cargos, com `If-Match`, e DEVE mostrar "Antes de confirmar" só na troca de nome (a troca de tipo não abre o pop-up), alterações salvas, conflito de edição (HTTP 412, com **Ver alterações** e **Carregar a versão mais nova**), descartar alterações e sem permissão (SET 06.49 a 06.61). A troca de nome DEVE ficar no histórico com o nome anterior e o novo. Sem seção de cargos, a edição tem só os dados gerais e NÃO DEVE ter o seletor "Seção da edição" (sessão de clarificação de 2026-11-27). Na edição, os rótulos dos campos ficam sem o sufixo "(opcional)" (DEC-063 q2).

Relatório

- **FR-015**: O relatório DEVE ser um CSV gerado na hora e baixado direto (ADR-018), sem tela própria, sem "data da última atualização" e sem geração em segundo plano, com os mesmos busca e filtros da lista (inclusive `presence`, `type` e `status`) e sem paginação.
- **FR-016**: Enquanto o arquivo é gerado, a ação **Exportar relatório** DEVE ficar bloqueada; em falha, DEVE informar o erro e permitir tentar de novo (SET 06.17 a 06.19). O arquivo DEVE ser baixado com o cabeçalho `Authorization`, sem token em URL.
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
- **SC-002**: Um colaborador cadastra um setor, do primeiro toque em **Cadastrar setor** à confirmação, em menos de 2 minutos.
- **SC-003**: 100% dos estados listados na tabela de frames (lista, cadastro, detalhe, inativação, edição e sem permissão) aparecem na situação correspondente, verificados por cenário de aceite.
- **SC-004**: O arquivo exportado com qualquer combinação de busca e filtros traz exatamente as linhas da lista com os mesmos filtros (diferença de 0 linhas), e 100% das exportações geram registro de auditoria.
- **SC-005**: Nenhuma tela do fluxo de setores exibe o código interno do setor (0 ocorrências de `SET-` nas telas).
- **SC-006**: Nenhuma edição ou inativação com versão desatualizada altera o setor (0 alterações indevidas em 100% das tentativas em conflito).
- **SC-007**: Nenhuma etapa ou seção de cargos no cadastro e na edição e nenhuma tela de relatório é implementada, e o cadastro e a edição não enviam cargos (0 requisições com `jobTitleIds`).

## Premissas

- O cadastro e a edição do setor continuam sem cargos, e os cargos do setor são escolhidos só em Vínculos → Setores, como decidido em 2026-10-09 e confirmado em 2026-11-09 (DOC-067); os frames da página da spec já não mostram cargos no cadastro nem na edição.
- O relatório continua um CSV direto (ADR-018), e o ADR-018 não muda; as operações de relatório em tela e a data de atualização, previstas como hipótese na TASK-ORG-061, não entram.
- O filtro de propriedade é, por decisão, o filtro por tipo de propriedade (`presence`), como no SET 06.13, que já existe no contrato; por isso a TASK-ORG-061 se reduz a conferir esse filtro no `org-api` e na exportação, sem mudança de contrato. A coluna Propriedades do CSV é da TASK-ORG-062.
- O painel de presença usa `getSectorPresenceRanking`, que já devolve os números de toda a rede numa única consulta (métricas `properties` e `collaborators`), o que atende a pendência da TASK-ORG-036 sobre os dados do painel.
- As permissões usadas são as já definidas no contrato: `structures.sectors.read`, `structures.sectors.create` e `structures.sectors.update`; a inativação é do Administrador.
- O texto e o mecanismo da notificação de cancelamento de convites não estão documentados e dependem do serviço que a envia; esta spec só exige o efeito (FR-013).
- O repositório do aplicativo é `apps/mobile/` deste monorrepo, e o back-end é o `services/org-api`; as Tasks antigas citam `SURA-Team/sura-app`, hoje incorporado ao monorrepo.
- O bloco "Histórico recente" do detalhe e a tela de histórico completo (seção 4.6) ficam fora; a UX/UI ainda desenha os frames.
- Depende da TASK-ORG-059 (dados agregados no backend) e da TASK-ORG-060 (bloqueios de inativação no backend) para os números e bloqueios com a API real; até lá o aplicativo usa o mock do contrato (ADR-021).
