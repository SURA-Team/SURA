# Especificação da funcionalidade: Opções de filtro e situação "Todas" vindas do servidor

**Branch da spec**: `feat/SPEC-019-opcoes-de-filtro-do-servidor`

**Tarefa no Suricato**: SPEC-019

**Criada em**: 2026-11-23

**Entrada**: descrição de quem pediu: "Opções de filtro e situação "Todas" vindas do servidor. Use o número 019 e o nome curto `opcoes-de-filtro-do-servidor` (pasta specs/019-opcoes-de-filtro-do-servidor/). Use como base as Tasks TASK-ORG-050, TASK-USER-033, TASK-USER-037, TASK-DOC-073 (docs/09-tasks/), a referência FEAT-USER-008 e 012 e as decisões já registradas no acervo. Descreva só o que ainda falta fazer, sem repetir o que já está entregue."

## Referências do acervo

Esta spec descreve só o que falta. O comportamento atual e as decisões já tomadas estão nestes documentos, que não são copiados aqui:

- [FEAT-USER-008 — Busca de usuários e perfis](../../docs/03-modulos/usuarios/features/feat-user-008-busca-de-usuarios-e-perfis.md) e [FEAT-USER-012 — Convite de funcionário](../../docs/03-modulos/usuarios/features/feat-user-012-convite-de-funcionario.md); [FEAT-USER-005 — Transferência de usuário](../../docs/03-modulos/usuarios/features/feat-user-005-transferencia-de-usuario.md), que usa as mesmas opções do convite.
- `RN-ORG-167` a `RN-ORG-170` (inativos nas listagens e filtro de situação), nas [Regras de Negócio — Estrutura Organizacional](../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md).
- [Especificação de UX/UI — Estrutura Organizacional](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), seção 4.1 (estados e filtro de situação das listas), e [Especificação de UX/UI — Usuários](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md), seções 5.1 (convite), 9 (lista) e 12 (transferência).
- [ADR-007 — Modelo de autorização](../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md) (escopo das permissões), [ADR-030 — Perfis por cargo e hierarquia de cargos](../../docs/02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md) (travas por cargo) e [ADR-011 — Validação HTTP 400](../../docs/02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md).
- Decisões DOC-057 (q2 e q3, Tech Lead, 2026-10-28) e DEC-012 (Tech Lead, 2026-11-16, com a q1 atualizada em 2026-11-17), da aba Decisões do Suricato: a situação é filtrada uma por vez, sem status múltiplo, e "Todas" nas listas de Estrutura Organizacional envia `status=all`; "Convite pendente" continua com duas requisições juntadas no aplicativo.
- [Contrato OpenAPI — Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) (valor `all` do schema `StatusFilter`, já descrito, em `AJUSTE_APROVADO`) e [Contrato OpenAPI — Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml), com as três operações novas desta spec: `getUserFilterOptions` (opções do filtro de usuários), `getInvitationOptions` (opções do convite) e `getUserTransferOptions` (opções da transferência). A SPEC-015 (lista, filtro e convite de usuários) e a SPEC-018 (transferência de colaboradores) usam essas operações.
- Substitui as Tasks TASK-ORG-050, TASK-USER-033, TASK-USER-037 e TASK-DOC-073 (ADR-039). A TASK-DOC-057, que decidiu o filtro de situação, já está concluída e não entra aqui.

### O que já está entregue e fica fora

- A decisão e a documentação do filtro de situação: opções "Todas / Ativas / Inativas" nas listas de propriedades, setores e cargos, "Todas" como padrão, sem status múltiplo e sem opção ou selo "Em implantação" (TASK-DOC-057 e DEC-012).
- O valor `all` do filtro de situação já descrito no contrato de Estrutura Organizacional.
- A lista de usuários com os chips de situação e as duas requisições de "Convite pendente" (a junção continua no aplicativo, conforme a DEC-012).
- O desenho das telas existentes: nada muda visualmente, salvo a transferência individual, que passa a seguir os frames USR 19.08 a 19.19 (DEC-114 q1), e a "Situação" da lista de Propriedades, que vira pílula (DEC-114 q3). Os estados novos das opções e a transferência individual estão na página SPEC 019 do WIREFRAME (ver [Telas e frames do Figma](#telas-e-frames-do-figma)).

### O que falta fazer (resumo)

1. O serviço de Estrutura Organizacional passar a aceitar `status=all` na listagem de propriedades (hoje recusa o valor). Setores, cargos e o relatório de setores ficam com a SPEC-006 (Setores) e a SPEC-007 (Cargos) (DEC-070 q1).
2. O contrato de Usuários ganhar as operações de opções do filtro da lista, do convite e da transferência, e o Serviço de Usuários implementá-las, com o escopo e as travas aplicados no servidor.
3. O aplicativo passar a usar essas operações e o `status=all`, em vez de montar as opções no cliente com várias chamadas.
4. A tela de transferência individual passar a seguir os frames USR 19.08 a 19.19 inteiros (DEC-114 q1).

## Esclarecimentos

### Sessão 2026-12-04

Decisão já registrada, aplicada sem nova pergunta:

- Q: As opções de setor e cargo do filtro da lista de usuários respeitam o escopo de leitura do colaborador? → A: sim; as três consultas de opções (filtro de usuários, convite e transferência) devolvem a árvore propriedade → setor → cargo já cortada pelo escopo e pelas travas no servidor, com `fixed` para o que o escopo trava, e o servidor valida de novo ao gravar (DOC-073 q1, Eduardo Kipper, 2026-11-06).

Perguntas desta sessão:

- Q: As telas de detalhe do setor e de inativação de usuário entram nesta spec, com operação própria do servidor? → A: não; ficam para uma spec própria, que define as operações do servidor.
- Q: O que o convite e a transferência mostram quando a Estrutura Organizacional está indisponível ao montar as opções? → A: os campos de propriedade, setor e cargo ficam bloqueados, o envio fica desabilitado e um alerta, por exemplo "Não foi possível carregar as opções. Tente novamente.", oferece "Tentar novamente"; os demais campos preenchidos são mantidos. Decisão de tela da UX/UI: registrada como pedido, que confirma o texto. *(Substituída pela DEC-070 q3.)*

### Sessão 2026-12-09

- Q: O que fica na história 1? → A: só a lista de propriedades; setores, cargos e o relatório de setores ficam com a SPEC-006 (Setores) e a SPEC-007 (Cargos). (DEC-070 q1, Bee, 2026-12-09)
- Q: Como aparecem o campo sem nenhuma opção no alcance e a transferência com escopo `sector`? → A: o campo sem opção no alcance aparece desabilitado, com "Nenhuma opção disponível", no padrão do USR 19.11; na transferência com escopo `sector`, a propriedade e o setor aparecem travados. A UX/UI desenha depois. (DEC-070 q2, Bee, 2026-12-09)
- Q: Qual é o alerta quando a Estrutura Organizacional está indisponível ao montar as opções? → A: como no USR 19.17: "Opções indisponíveis", com "Tentar novamente", os campos bloqueados e "Transferir" desabilitado. (DEC-070 q3, Bee, 2026-12-09)

### Sessão 2026-12-14

Telas conferidas com o Figma (DEC-114, Bee, 2026-12-14):

- Q: A transferência individual segue os frames USR 19.08 a 19.19 inteiros, no lugar da tela atual ("Vínculo atual", "Novo vínculo" e pop-up "Colaborador transferido")? → A: sim, entregue por esta spec, com requisito próprio (FR-017). (q1)
- Q: "Perfis do novo cargo" e a escolha do novo responsável da SPEC-013 (PROP 13.27), que a tela atual tem e os frames não mostram, continuam? → A: continuam, abaixo de "Onde vai trabalhar"; a UX/UI acrescenta o frame. (q2)
- Q: A "Situação" da lista de Propriedades sai do painel "Filtrar propriedades" e vira a pílula "Situação: Todas", com a dica '"Todas" inclui ativos e inativos.'? → A: sim, como no PROP 19.01; a UX/UI desenha a pílula aberta com "Todas", "Ativas" e "Inativas". (q3)
- Q: Os estados de opções do convite e do filtro de usuários (USR 19.01 a 19.07 e 19.22) entram nas telas atuais do aplicativo? → A: não, só nas telas novas da SPEC-015; o aplicativo das histórias 2 e 3 espera a SPEC-015. (q4)
- Q: O alerta do USR 19.07 mantém "O rascunho continua salvo."? → A: não enquanto não houver rascunho; a frase entra só quando a SPEC-014 for entregue. (q5)
- Q: Na transferência, "Transferir" fica habilitado com o destino vazio, como no USR 19.08? → A: não; fica desabilitado até propriedade, setor e cargo estarem escolhidos, como no USR 19.21 e no convite (USR 19.05 e 19.22). (q6)
- Q: Com um campo sem nenhuma opção no alcance, vale o botão desabilitado dos USR 19.21 e 19.22 ou o bloqueio pela validação de campo obrigatório? → A: vale o frame, com o botão desabilitado. (q7)
- Q: Sem permissão ao abrir o convite ou o painel "Filtrar usuários", o que aparece? → A: no convite, o pop-up do USR 15.22, e "Entendi" volta à lista de usuários; no filtro, a UX/UI desenha o estado. (q8)
- Q: Quando aparece o USR 19.18 ("Você não tem permissão para transferir usuários.") e para onde leva "Entendi"? → A: ao abrir a transferência e no envio; "Entendi" volta ao detalhe do usuário. (q9)
- Q: O que aparece na transferência sem internet ao carregar os destinos? → A: o padrão do USR 19.07 (campos "Indisponível" com cadeado, "Transferir" desabilitado e "Tentar novamente"), com o texto da UX/UI em frame novo. (q10)
- Q: O painel "Filtrar usuários" tem filtro de data? → A: segue os frames da SPEC-015; sem filtro de data, o texto do USR 19.03 passa a "Os filtros de situação continuam funcionando." (q11)

## Dependências entre specs

Specs ainda sem merge na `dev` que este `spec.md` declara como base das telas ("as páginas das specs que entregam essas telas", seção "Telas e frames do Figma"):

- SPEC-005 — Propriedades: a lista de Propriedades, com o filtro de situação, em que o PROP 19.01 acrescenta "Todas" (confirmar na trilha de specs).
- SPEC-015 — lista, filtro e convite de usuários: o painel "Filtrar usuários" e o formulário de convite (USR 19.01 a 19.07 e 19.22), e os frames USR 15.19 e USR 15.22, que valem para esta spec. O aplicativo das histórias 2 e 3 espera as telas da SPEC-015 (DEC-114 q4) (confirmar na trilha de specs).

A SPEC-020 — Escopo das permissões, citada no FR-016 e nas Premissas, já está na `dev` e não entra aqui.

## Telas e frames do Figma

Frames da página SPEC 019 — OPÇÕES DE FILTRO DO SERVIDOR, seção Mobile, do arquivo WIREFRAME ([página](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3146-4590)). Os frames trazem os textos e os estados de cada tela; esta spec não copia propriedades visuais.

| Tela | Frames | Estados que se aplicam | Depende de |
| --- | --- | --- | --- |
| Situação "Todas" na lista de Propriedades | [PROP 19.01 · Propriedades](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3146-4593) | Inicial (opção "Todas"), preenchido | SPEC-005 (confirmar na trilha) |
| Filtro de usuários — opções | [USR 19.01 · Opções carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3146-4953), [USR 19.02 · Opções do seu alcance](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3146-5064), [USR 19.03 · Erro ao carregar as opções](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3146-5165), [USR 19.04 · Sem conexão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3146-5269) | Carregamento, preenchido, erro, offline | SPEC-015 (confirmar na trilha) |
| Convite — opções | [USR 19.05 · Opções carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3146-5373), [USR 19.06 · Estrutura indisponível](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3146-5460), [USR 19.07 · Sem conexão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3146-5558) | Carregamento, indisponível, offline | SPEC-015 (confirmar na trilha) |
| Transferir usuário | [USR 19.08 · Inicial](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3146-5650), [USR 19.09 · Opções carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3146-5739), [USR 19.10 · Preenchido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3146-5813), [USR 19.11 · Campos travados pelo escopo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3146-5902), [USR 19.12 · Confirmação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3146-6014), [USR 19.13 · Enviando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3146-6019), [USR 19.20 · Campos travados pelo escopo do setor](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3342-8148), [USR 19.21 · Campo sem opção no alcance](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3342-8234) | Inicial, carregamento, preenchido, campos travados, campo sem opção, confirmação, enviando | — |
| Transferir usuário — estados | [USR 19.14 · Erro de validação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3146-6110), [USR 19.15 · Concluído](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3146-6206), [USR 19.16 · Falha no envio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3146-6268), [USR 19.17 · Estrutura indisponível](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3146-6364), [USR 19.18 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3146-6459), [USR 19.19 · Sem conexão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3146-6470) | Erro de validação, sucesso, erro, indisponível, sem permissão, offline | — |

A página traz só os estados que esta spec acrescenta. Os demais estados das listas de Propriedades, Setores e Cargos (carregamento, vazio, nenhum resultado, erro e sem permissão), do painel "Filtrar usuários" e do convite estão nas páginas das specs que entregam essas telas (SPEC 005 a 007 e SPEC 015), e não mudam. Desta spec, valem dois frames da página SPEC 015: o convite com campos travados pelo escopo (USR 15.19) e o pop-up de sem permissão do convite (USR 15.22).

Componentes do Design System: os já usados nas telas citadas (chips e campos de seleção do painel de filtros, campo travado com selo "Travado", alerta e pop-up de sem permissão), por nome, sem propriedades visuais copiadas.

> **Frames da DEC-070 q2:** o campo sem nenhuma opção no alcance de quem convida ou transfere aparece desabilitado, com "Nenhuma opção disponível" ([USR 19.21 · Transferir — Campo sem opção no alcance](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3342-8234) e [USR 19.22 · Convite — Campo sem opção no alcance](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3342-8329)); na transferência com escopo `sector`, a propriedade e o setor aparecem travados ([USR 19.20 · Transferir — Campos travados pelo escopo do setor](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3342-8148)).

> **Frames a desenhar (DEC-114):** a UX/UI acrescenta "Perfis do novo cargo" e a escolha do novo responsável abaixo de "Onde vai trabalhar" na transferência (q2), a pílula "Situação" aberta com "Todas", "Ativas" e "Inativas" (q3), o painel "Filtrar usuários" sem permissão (q8) e a transferência sem internet ao carregar os destinos, no padrão do USR 19.07 (q10).

> **Fora desta spec (DEC-070 q1):** os frames [SET 19.01 · Setores](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3146-4725) e [CARG 19.01 · Cargos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3146-4841) ("Todas" em Setores e em Cargos) ficam com a SPEC-006 (Setores) e a SPEC-007 (Cargos), que entregam essas listas e o relatório de setores.

## Cenários de usuário e testes *(obrigatório)*

### História de usuário 1 - Lista com "Todas" mostra todas as situações, vinda do servidor (Prioridade: P1)

Quem abre a lista de Propriedades vê, por padrão, os registros ativos e inativos juntos, com a contagem e o total de páginas corretos. Ao escolher "Ativas" ou "Inativas", a lista passa a mostrar só aquela situação. As listas de Setores e de Cargos e o relatório de setores ficam com a SPEC-006 (Setores) e a SPEC-007 (Cargos) (DEC-070 q1).

**Por que esta prioridade**: a opção "Todas" é o padrão decidido da lista e hoje o servidor recusa o valor; sem isso, a verificação da lista contra o serviço real fica bloqueada.

**Teste independente**: com propriedades ativas e inativas cadastradas, pedir a lista com `status=all`, `active`, `inactive` e sem `status`, e conferir os itens, o total de itens e o total de páginas. Entrega valor sozinha, sem as opções de Usuários.

**Cenários de aceite**:

1. **Dado** que existem propriedades ativas e inativas, **quando** o colaborador abre a lista de Propriedades com a opção padrão "Todas", **então** a lista mostra as propriedades de todas as situações e o total de itens e de páginas corresponde à quantidade real (PROP 19.01). A situação aparece na pílula "Situação: Todas" da própria lista, com a dica '"Todas" inclui ativos e inativos.', e não mais no painel "Filtrar propriedades" (DEC-114 q3).
2. *(Retirado: Setores e Cargos ficam com a SPEC-006 e a SPEC-007, DEC-070 q1.)*
3. **Dado** a lista aberta em "Todas", **quando** o colaborador escolhe "Ativas" (ou "Inativas"), **então** cada item devolvido tem a situação pedida.
4. **Dado** uma consulta sem `status`, **quando** a lista é pedida, **então** os inativos não são devolvidos (comportamento atual preservado; o filtro das telas não usa esse caso).
5. **Dado** um valor de situação fora de `all`, `active` e `inactive`, ou mais de um valor, **quando** a lista é pedida, **então** a resposta é recusada por validação (HTTP 400, `VALIDATION_ERROR`), sem detalhe técnico.
6. *(Retirado: o relatório de setores fica com a SPEC-006, DEC-070 q1.)*
7. **Dado** que o colaborador sem a permissão de leitura da entidade pede a lista, **quando** a consulta é feita, **então** a resposta é a de sem permissão (HTTP 403), como nas demais situações.

---

### História de usuário 2 - Opções do convite com campos travados pelo escopo, aplicados no servidor (Prioridade: P1)

Quem convida um colaborador recebe do servidor as opções de propriedade, setor e cargo já limitadas ao seu escopo, e os campos que o escopo fixa vêm indicados como travados. Hoje, no modo real, o aplicativo não recebe o escopo e, por isso, nenhuma trava funciona.

**Por que esta prioridade**: é a única história que corrige comportamento hoje errado (travas do convite não aplicadas no modo real) e tem efeito de segurança (ADR-007 e ADR-030).

**Teste independente**: com um colaborador de escopo `property` e outro de escopo `sector`, abrir "Convidar colaborador" e conferir as opções oferecidas e os campos travados (frame USR 15.19, da página SPEC 015).

**Cenários de aceite**:

1. **Dado** um gerente de hotel (escopo `property`), **quando** abre "Convidar colaborador", **então** a propriedade vem preenchida e travada, e setor e cargo mostram só opções do alcance dele.
2. **Dado** um gerente de setor da sede (escopo `sector`), **quando** abre o convite, **então** propriedade e setor vêm travados e só o cargo é escolhido.
3. **Dado** um colaborador sem escopo, **quando** abre o convite, **então** nenhum campo vem travado e todas as propriedades ativas aparecem.
4. **Dado** um colaborador com escopo, **quando** as opções de cargo são montadas, **então** só aparecem cargos permitidos pela hierarquia de cargos do ADR-030.
5. **Dado** que o colaborador troca a propriedade ou o setor, **quando** as opções dependentes são atualizadas, **então** setor e cargo escolhidos são limpos e as novas opções respeitam o escopo.
6. **Dado** um colaborador sem `users.invitations.create`, **quando** as opções do convite são pedidas, **então** a resposta é de sem permissão (HTTP 403), e o aplicativo mostra o pop-up do USR 15.22, cujo "Entendi" volta à lista de usuários (DEC-114 q8).
7. **Dado** que o servidor ainda recusa o envio por propriedade ou setor fora do escopo, **quando** o convite é enviado, **então** vale o comportamento atual (pop-up de sem permissão, USR 15.22, da página SPEC 015).
8. **Dado** o convite sem conexão (USR 19.07), **quando** o alerta aparece, **então** ele não diz "O rascunho continua salvo." enquanto a SPEC-014 não for entregue (DEC-114 q5).

Os estados de opções desta história entram só nas telas novas do convite da SPEC-015, e não na tela atual (DEC-114 q4).

---

### História de usuário 3 - Opções do filtro da lista de usuários vindas do servidor (Prioridade: P2)

Quem abre o painel "Filtrar usuários" recebe as opções de Propriedade, Setor e Cargo prontas, em uma única chamada ao servidor, em vez de o aplicativo consultar propriedades, setores e cargos um a um.

**Por que esta prioridade**: reduz as chamadas e o tempo de abertura do filtro e tira do cliente a montagem de opções, mas a lista já funciona sem isso.

**Teste independente**: abrir o painel de filtros e verificar que as opções chegam por uma única chamada, com as mesmas opções que o filtro já oferece hoje (setores e cargos ativos, propriedades ativas dentro do escopo).

**Cenários de aceite**:

1. **Dado** um colaborador com `users.users.read`, **quando** ele abre "Filtrar usuários", **então** as opções de propriedade, setor e cargo vêm de uma única chamada e o aplicativo não consulta as listagens de Estrutura Organizacional (USR 19.01 enquanto carregam, USR 19.02 com as opções).
2. **Dado** um colaborador com permissão de escopo `property` ou `sector`, **quando** as opções de propriedade são montadas, **então** só aparecem propriedades dentro do escopo (ADR-007, USR 19.02).
3. **Dado** um colaborador sem a permissão de leitura de usuários, **quando** as opções são pedidas, **então** a resposta é de sem permissão (HTTP 403) e o painel não oferece filtros, no estado que a UX/UI desenha (DEC-114 q8).
4. **Dado** que a chamada falha, **quando** o painel é aberto, **então** ele mostra o estado de erro com "Tentar novamente", sem opções parciais, e os filtros de situação continuam funcionando (USR 19.03). Se o painel da SPEC-015 tiver filtro de data, ele também continua; se não tiver, o texto do USR 19.03 passa a "Os filtros de situação continuam funcionando." (DEC-114 q11).
5. **Dado** um parâmetro desconhecido na chamada, **quando** o servidor a recebe, **então** a recusa é por validação (ADR-011).

Os estados de opções desta história entram só no painel "Filtrar usuários" da SPEC-015, e não no painel atual (DEC-114 q4).

---

### História de usuário 4 - Opções da transferência com origem, destino e travas aplicados no servidor (Prioridade: P2)

Quem transfere um usuário recebe do servidor as opções de destino já limitadas ao seu alcance: só combinações válidas de propriedade, setor e cargo, com as travas de hierarquia de cargos e a regra de que a transferência nunca atribui nem remove o `admin`.

**Por que esta prioridade**: completa a mesma lacuna do convite para a transferência; depende do mesmo desenho de travas.

**Teste independente**: com um colaborador de escopo `property` e outro de escopo `sector`, abrir "Transferir usuário" e conferir que só aparecem destinos dentro do alcance e cargos inferiores ao dele (USR 19.08 a 19.11).

**Cenários de aceite**:

1. **Dado** um colaborador com `users.users.transfer` e escopo `property`, **quando** abre "Transferir usuário", **então** o destino só oferece a propriedade dele, os setores ativos nela e cargos inferiores ao cargo dele, com a propriedade travada (USR 19.11).
2. **Dado** escopo `sector`, **quando** as opções são montadas, **então** propriedade e setor vêm travados e só cargos inferiores ao dele são oferecidos.
3. **Dado** um colaborador sem escopo, **quando** abre a transferência, **então** qualquer cargo do setor escolhido é oferecido (ADR-030).
4. **Dado** o usuário a transferir, **quando** as opções são montadas, **então** a origem é mostrada só para leitura ("Hoje: <cargo> · <setor> · <propriedade>") e os campos de destino começam vazios, como no USR 19.08; vale o frame, e não a proposta da seção 12.2 da especificação de UX/UI de Usuários de começar com o vínculo atual.
5. **Dado** um colaborador sem `users.users.transfer`, **quando** as opções são pedidas, **então** a resposta é de sem permissão (HTTP 403).
6. **Dado** que as opções ainda carregam ou falham, **quando** a tela é aberta, **então** ela mostra "Carregando os destinos…" com os campos desabilitados (USR 19.09), ou o alerta "Opções indisponíveis" com "Tentar novamente", os campos bloqueados e "Transferir" desabilitado (USR 19.17).
7. **Dado** a tela de transferência, **quando** ela é aberta, **então** segue os frames USR 19.08 a 19.19 inteiros: cartão "Hoje: <cargo> · <setor> · <propriedade>", bloco "Onde vai trabalhar", confirmação "Transferir <nome>?" com "Sim, transferir" e "Revisar" (USR 19.12), conclusão em tela cheia (USR 19.15) e alertas dos USR 19.16 e 19.19, no lugar de "Vínculo atual", "Novo vínculo" e do pop-up "Colaborador transferido" (DEC-114 q1).
8. **Dado** um cargo com perfis ou uma propriedade que pede novo responsável (SPEC-013, PROP 13.27), **quando** o destino é escolhido, **então** "Perfis do novo cargo" e a escolha do novo responsável aparecem abaixo de "Onde vai trabalhar" (DEC-114 q2).
9. **Dado** o destino incompleto, **quando** falta propriedade, setor ou cargo, **então** "Transferir" fica desabilitado (DEC-114 q6).
10. **Dado** quem não tem `users.users.transfer`, **quando** abre a transferência ou envia, **então** aparece o USR 19.18, e "Entendi" volta ao detalhe do usuário (DEC-114 q9).
11. **Dado** a transferência sem internet ao carregar os destinos, **quando** a tela abre, **então** os campos aparecem "Indisponível" com cadeado, "Transferir" fica desabilitado e há "Tentar novamente", no padrão do USR 19.07, com o texto do frame que a UX/UI desenha (DEC-114 q10).

---

### História de usuário 5 - Aplicativo sem paginação completa no cliente (Prioridade: P3)

Nenhuma tela do escopo percorre todas as páginas de uma listagem no aplicativo para montar opções; o modo de dados simulados continua funcionando com o mesmo formato de resposta.

**Por que esta prioridade**: consequência das histórias anteriores; só pode ser entregue depois que cada operação existir no contrato e no serviço.

**Teste independente**: no modo real, abrir o filtro, o convite e a transferência e verificar uma única chamada de opções cada; repetir no modo simulado.

**Cenários de aceite**:

1. **Dado** o modo real, **quando** cada uma das três telas de opções é aberta, **então** o aplicativo faz uma única chamada à operação correspondente e nenhuma às listagens de propriedades, setores ou cargos.
2. **Dado** o modo simulado, **quando** as mesmas telas são abertas, **então** as opções vêm dos dados simulados no mesmo formato de resposta do contrato (ADR-021).
3. **Dado** que a operação de opções de uma das telas ainda não existe no serviço, **quando** a tela é entregue, **então** ela usa os dados simulados do contrato e não monta as opções no cliente.

---

### Casos de borda

- Estrutura Organizacional indisponível quando o Serviço de Usuários monta as opções: as opções não aparecem parciais; no convite e na transferência, os campos de propriedade, setor e cargo ficam bloqueados, com alerta e "Tentar novamente", e os demais campos são mantidos (USR 19.06 e 19.17, FR-014).
- Propriedade, setor ou cargo inativado entre a abertura da tela e o envio: o envio é recusado por validação e a tela indica o campo, como no USR 19.14 da transferência ("Este setor não está ativo no <propriedade>.") e nos frames de validação do convite da página SPEC 015.
- Colaborador com escopo restrito sem nenhuma opção disponível (por exemplo, nenhum cargo inferior): o campo aparece desabilitado, com "Nenhuma opção disponível", como no USR 19.21 e no USR 19.22 (DEC-070 q2), e "Transferir" ou "Enviar convite" fica desabilitado, como nos frames (DEC-114 q7); nenhuma opção fora do alcance é oferecida.
- Lista de Propriedades com `status=all` e mais de uma página: o total e a ordem alfabética por nome se mantêm entre as páginas.
- Registros inativos: continuam consultáveis só pelas listas principais em "Todas" ou "Inativas"; as listas de seleção seguem sem inativos por padrão (`RN-ORG-167`).
- Offline: a tela mostra o aviso de sem internet, com "Tentar novamente", sem usar opções antigas guardadas no aparelho (USR 19.04, 19.07 e 19.19). Na transferência, sem internet ao carregar os destinos vale o padrão do USR 19.07 (DEC-114 q10).

## Requisitos *(obrigatório)*

### Requisitos funcionais

- **FR-001**: O sistema DEVE aceitar `status=all` na listagem de propriedades, devolvendo os registros de todas as situações, inclusive os inativos, com itens, total de itens e total de páginas calculados no servidor.
- **FR-002**: O sistema DEVE manter, sem `status`, o comportamento atual (inativos fora), e aceitar `active` e `inactive` como hoje; qualquer outro valor, ou mais de um valor, DEVE ser recusado por validação (HTTP 400, `VALIDATION_ERROR`, ADR-011).
- **FR-003**: *(Retirado: a exportação do relatório de setores fica com a SPEC-006, DEC-070 q1.)*
- **FR-004**: O contrato de Usuários DEVE descrever, antes da implementação, uma operação de opções para cada uma das três telas (filtro da lista de usuários, convite e transferência), com permissão, parâmetros, respostas, erros e exemplos, e DEVE declarar que o escopo (ADR-007) e as travas (ADR-030) são aplicados no servidor.
- **FR-005**: Cada operação de opções DEVE devolver o conjunto completo de opções em uma única chamada do cliente, sem exigir que o cliente percorra as páginas de propriedades, setores ou cargos.
- **FR-006**: As opções do convite DEVEM trazer só o que está no alcance do escopo de quem convida e DEVEM indicar quais campos o escopo trava, com o valor travado.
- **FR-007**: As opções da transferência DEVEM trazer só destinos dentro do alcance do escopo de quem transfere, com origem e destino válidos, cargos limitados pela hierarquia de cargos do ADR-030 e sem oferecer atribuição ou remoção do `admin`; sem escopo, qualquer cargo do setor.
- **FR-008**: As opções do filtro da lista de usuários DEVEM trazer só as propriedades ativas, e os setores e cargos delas, dentro do escopo da permissão de leitura do colaborador, na árvore propriedade → setor → cargo já cortada no servidor (DOC-073 q1). A seção 9 da especificação de Usuários, que limita ao escopo só a propriedade, é corrigida.
- **FR-009**: Cada operação de opções DEVE responder HTTP 403 a quem não tem a permissão correspondente (`users.users.read`, `users.invitations.create` e `users.users.transfer`) e DEVE recusar parâmetro desconhecido por validação (ADR-011), sem expor detalhe técnico.
- **FR-010**: O servidor DEVE consultar Estrutura Organizacional por API (ADR-001) para montar as opções, e o cliente NÃO DEVE montá-las com chamadas por item.
- **FR-011**: O aplicativo DEVE, no modo real, obter as opções do filtro, do convite e da transferência por uma única chamada cada, e NÃO DEVE percorrer todas as páginas de uma listagem nas telas do escopo. As telas de detalhe do setor e de inativação de usuário, que hoje também montam dados no cliente, ficam fora desta spec.
- **FR-012**: O aplicativo DEVE enviar `status=all` quando a opção "Todas" estiver escolhida na lista de Propriedades, e uma situação por vez nas demais opções (DEC-012). A situação DEVE ser escolhida na pílula "Situação" da própria lista, como no PROP 19.01, e não no painel "Filtrar propriedades" (DEC-114 q3).
- **FR-013**: O modo de dados simulados DEVE continuar funcionando, com o mesmo formato de resposta do contrato (ADR-021), coberto por testes automatizados.
- **FR-014**: Cada tela do escopo DEVE tratar os estados de carregamento, erro de carregamento das opções, sem permissão e offline conforme os frames da página SPEC 019 (USR 19.01 a 19.07, 19.09, 19.17, 19.18 e 19.19), sem outra alteração visual além da do FR-017 e da pílula de situação do FR-012. No convite e no filtro de usuários, esses estados entram só nas telas da SPEC-015 (DEC-114 q4). Quando Estrutura Organizacional estiver indisponível ao montar as opções do convite e da transferência, os campos de propriedade, setor e cargo DEVEM ficar bloqueados ("Indisponível"), o envio DEVE ficar desabilitado, e o alerta "Opções indisponíveis" DEVE oferecer "Tentar novamente", mantendo os demais campos preenchidos, como nos USR 19.06 e 19.17.
- **FR-015**: O contrato DEVE ser alterado no PR da spec e do plano, antes do PR de implementação, e as três operações novas (`getUserFilterOptions`, `getInvitationOptions` e `getUserTransferOptions`) DEVEM entrar como aprovadas e não implementadas (`APROVADO_NAO_IMPLEMENTADO`) até a entrega; a FEAT-USER-008 e a FEAT-USER-012 DEVEM citar as novas operações pelo identificador de operação do contrato.
- **FR-016**: As opções do convite e da transferência DEVEM seguir a avaliação do escopo das permissões da [SPEC-020 — Escopo das permissões no backend e no aplicativo](../020-escopo-de-permissoes/spec.md); esta spec NÃO redefine essa regra e depende dela (ver Premissas).
- **FR-017**: A tela de transferência individual DEVE seguir os frames USR 19.08 a 19.19 inteiros, no lugar da tela atual, mantendo "Perfis do novo cargo" e a escolha do novo responsável da SPEC-013 abaixo de "Onde vai trabalhar" (DEC-114 q1 e q2). "Transferir" DEVE ficar desabilitado até propriedade, setor e cargo estarem escolhidos e quando um campo não tem opção no alcance (q6 e q7). O USR 19.18 DEVE aparecer ao abrir a tela e no envio, e "Entendi" DEVE voltar ao detalhe do usuário (q9).

### Fora do escopo

- Aceitar mais de um `status` no mesmo pedido (status múltiplo) e `status=all` em `listUsers`: a lista de usuários continua com um valor por vez, e "Todos" continua sem os inativos (DOC-057 q3 e DEC-012).
- Juntar "Convite pendente" em uma única requisição: continua com duas requisições juntadas no aplicativo.
- Opção ou selo "Em implantação" na lista de propriedades.
- `status=all` nas listas de Setores e de Cargos e no relatório de setores: ficam com a SPEC-006 (Setores) e a SPEC-007 (Cargos) (DEC-070 q1).
- A avaliação geral do escopo das permissões nos serviços, que é da [SPEC-020 — Escopo das permissões no backend e no aplicativo](../020-escopo-de-permissoes/spec.md).
- Mudar telas, fluxo ou layout além do que está nos frames da página SPEC 019 e na DEC-114; novas opções de filtro.
- Os estados de opções nas telas atuais do convite e do filtro de usuários: entram só nas telas da SPEC-015 (DEC-114 q4).
- Edição de dados de outro usuário e reativação (ADR-034).
- As telas de detalhe do setor e de inativação de usuário, que também montam dados no cliente: ficam para uma spec própria, que define as operações do servidor (FR-011).

### Entidades principais

- **Opções do filtro da lista de usuários**: conjuntos de propriedades, setores e cargos que o colaborador pode usar para filtrar, já limitados ao escopo dele.
- **Opções do convite**: propriedades, setores e cargos oferecidos a quem convida, mais a indicação de quais campos o escopo trava e com qual valor.
- **Opções da transferência**: vínculo atual do usuário e destinos permitidos (propriedade, setor e cargo), mais os campos travados e a restrição de cargos pela hierarquia.
- **Situação do registro nas listas de Estrutura Organizacional**: `all`, `active` ou `inactive`, escolhida uma por vez; sem valor, os inativos ficam de fora.

## Critérios de sucesso *(obrigatório)*

### Resultados mensuráveis

- **SC-001**: Em 100% das consultas da lista de Propriedades com "Todas", o total de itens e de páginas mostrado é igual à quantidade real de registros de todas as situações.
- **SC-002**: Abrir o filtro de usuários, o convite ou a transferência gera uma única chamada de opções por tela, contra uma chamada por propriedade, setor e cargo hoje.
- **SC-003**: Em 100% dos testes com colaboradores de escopo restrito, nenhuma opção fora do alcance (propriedade, setor ou cargo) aparece no convite e na transferência.
- **SC-004**: Em 100% dos testes com escopo `property` e `sector`, os campos que o escopo fixa aparecem travados no convite, o que hoje não acontece no modo real.
- **SC-005**: As opções de uma tela aparecem em até 2 segundos em conexão normal para 95% das aberturas (valor proposto, a confirmar no plano).
- **SC-006**: Cada cenário de aceite desta spec tem ao menos um teste automatizado, ou verificação manual descrita quando for detalhe visual (constituição, princípio VI).

## Premissas

- Quem decide tela, fluxo e layout é a UX/UI; esta spec não altera o desenho aprovado das telas existentes e segue os frames da página SPEC 019, que acrescentam os estados das opções e a transferência individual.
- Os nomes e formatos das operações de opções, a representação dos campos travados e o desenho da consulta entre serviços ficam no plano, por serem decisão de "como"; o contrato é alterado no PR da spec e do plano.
- Os textos dos estados de carregamento e de erro das opções são os dos frames USR 19.01 a 19.19; onde divergem dos propostos na especificação de UX/UI de Usuários, vale o frame.
- A paginação, a ordem alfabética por nome e a permissão de leitura de cada lista já existem e não mudam.
- Dependência: a avaliação do escopo das permissões é da [SPEC-020 — Escopo das permissões no backend e no aplicativo](../020-escopo-de-permissoes/spec.md), que já está na `dev` e substitui a TASK-DOC-075 e a TASK-USER-035; as histórias 2 e 4 seguem essa avaliação. A história 1 não depende dela.
- Depende do Serviço de Estrutura Organizacional (propriedades, setores e cargos) e da Auth API para as permissões e o escopo, conforme os ADR-007, ADR-030 e ADR-031.
- Enquanto uma operação de opções não existir no serviço, o aplicativo usa os mocks gerados do contrato (ADR-021).
- O alvo de tempo do SC-005 é uma expectativa padrão de aplicativo móvel, sem requisito formal no acervo.
