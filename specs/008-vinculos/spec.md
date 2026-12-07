# Especificação da funcionalidade: Vínculos — setores do tipo, cargos do setor e cargo superior

**Branch da spec**: `docs/SPEC-008-vinculos`

**Tarefa no Suricato**: SPEC-008 — Vínculos: setores do tipo, cargos do setor e cargo superior

**Criada em**: 2026-11-23

**Entrada**: descrição de quem pediu: "Vínculos: setores do tipo, cargos do setor e cargo superior. Use como base as Tasks TASK-ORG-033, TASK-ORG-046, TASK-ORG-047, TASK-ORG-048, TASK-ORG-049, TASK-DOC-071 (docs/09-tasks/), a referência FEAT-ORG-008 e as decisões já registradas no acervo. Descreva só o que ainda falta fazer, sem repetir o que já está entregue."

## Referências do acervo

Esta spec descreve só o que ainda falta fazer na revisão de telas de Vínculos (Figma, página REVIEW TELAS, seção VÍNCULOS → Mobile). O comportamento atual está nestes documentos e não é copiado aqui.

- [FEAT-ORG-008 — Vínculos](../../docs/03-modulos/estrutura-organizacional/features/feat-org-008-vinculos.md), com [FEAT-ORG-002](../../docs/03-modulos/estrutura-organizacional/features/feat-org-002-vinculo-de-setores-a-propriedade.md), [FEAT-ORG-004](../../docs/03-modulos/estrutura-organizacional/features/feat-org-004-vinculo-de-cargos-ao-setor.md) e [FEAT-ORG-005](../../docs/03-modulos/estrutura-organizacional/features/feat-org-005-catalogo-de-cargos.md);
- [Especificação de UX/UI — Vínculos](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-vinculos.md) (seções 5.1 a 5.4, 6.2 a 6.4 e 7.1), [Conteúdo e Mensagens — Vínculos](../../docs/05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-vinculos.md) e [Fluxo do Usuário — Vínculos](../../docs/05-experiencia-do-usuario/userflows/fluxo-de-vinculos.md);
- [Especificação de UX/UI — Estrutura Organizacional](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), seção 5.6, e seção 4.5 do [Conteúdo e Mensagens — Estrutura Organizacional](../../docs/05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-estrutura-organizacional.md);
- [Matriz de permissões de Estrutura Organizacional](../../docs/03-modulos/estrutura-organizacional/matriz-de-permissoes.md), seção 6, e [Regras de negócio de Estrutura Organizacional](../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md): `RN-ORG-200`, `RN-ORG-201`, `RN-ORG-203`, `RN-ORG-137` e `RN-ORG-55` a `RN-ORG-58`;
- [Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml): `getPropertyTypeSectors`, `replacePropertyTypeSectors`, `getSectorJobTitles`, `replaceSectorJobTitles`, `listJobTitles` (com `descendantOf`), `getJobTitle` e `updateJobTitleParent`;
- [ADR-017](../../docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md), [ADR-020](../../docs/02-arquitetura/adrs/ADR-020-catalogo-cargos-rota-propria.md) e [ADR-030](../../docs/02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md);
- Tasks substituídas por esta spec: [TASK-ORG-033](../../docs/09-tasks/frontend/task-org-033-atualizar-os-setores-do-tipo-de-propriedade.md), [TASK-ORG-046](../../docs/09-tasks/frontend/task-org-046-atualizar-os-setores-do-tipo-de-propriedade-em-vinculos.md), [TASK-ORG-047](../../docs/09-tasks/frontend/task-org-047-atualizar-os-cargos-do-setor-em-vinculos.md), [TASK-ORG-048](../../docs/09-tasks/frontend/task-org-048-atualizar-o-cargo-superior-em-vinculos.md), [TASK-ORG-049](../../docs/09-tasks/frontend/task-org-049-ajustar-os-cadastros-de-setor-e-de-cargo-sem-vinculos.md) e [TASK-DOC-071](../../docs/09-tasks/documentacao/task-doc-071-resolver-as-divergencias-das-telas-de-vinculos.md);
- Já entregues ou decididas, e fora desta spec: as telas de Vínculos da [TASK-ORG-018](../../docs/09-tasks/frontend/task-org-018-telas-de-vinculos.md); a árvore de cargos no backend ([TASK-ORG-057](../../docs/09-tasks/backend/task-org-057-arvore-de-cargos.md)); o seletor que oculta o próprio cargo e os descendentes ([TASK-ORG-067](../../docs/09-tasks/frontend/task-org-067-excluir-descendentes-do-seletor-de-cargo-superior.md) e DEC-014, UX/UI, 2026-11-16); os bloqueios de retirada e o cancelamento de convites, decididos na [TASK-DOC-066](../../docs/09-tasks/documentacao/task-doc-066-bloqueios-de-inativacao-e-de-retirada-de-vinculo.md), com o backend entregue pela SPEC-010.

**Frames do Figma** (arquivo WIREFRAME `3MlgOKlfzupVt9GX9dqxdw`, página REVIEW TELAS, [seção VÍNCULOS → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-22796) e [seção PROPRIEDADES → Mobile](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-7492)): os links estão na seção "Telas e estados". Os componentes são os do Design System do arquivo; as propriedades visuais valem as do frame e não são repetidas aqui.

## Escopo desta spec

**Dentro**: levar ao aplicativo a revisão de telas dos tipos Propriedades (setores do tipo), Setores (cargos do setor) e Cargos (cargo superior) do menu Vínculos, com os estados e avisos dos frames revisados; ajustar os cadastros de setor e de cargo aos frames de Vínculos, conforme as decisões já tomadas (FR-018 a FR-020); e registrar no acervo as decisões de UX e de Produto sobre as divergências entre os frames revisados e as fontes aprovadas (antiga TASK-DOC-071).

**Fora**: o menu e a escolha dos tipos de vínculo, e o tipo Perfis com os perfis do cargo e as permissões do perfil (tratados à parte, na TASK-ORG-045 e na decisão sobre Perfis); alteração dos frames, que é da UX/UI; mudança de contrato ou de backend, que já cobrem estas telas; mecanismo de notificações no aplicativo.

## Clarificações

### Sessão 2026-11-27

- Q: Qual tela vale para editar os setores de um tipo de propriedade: Vínculos → Propriedades (VINC 03.2 e VINC 14) ou a da seção Propriedades (PROP 06.x)? → A: Vínculos → Propriedades (VINC 03.2 e VINC 14), sem edição de setores na tela de propriedade; a tela PROP 06.x não vale.
- Q: Nas seleções de Vínculos, o "+ Adicionar setor" e o "+ Adicionar cargo" abrem o cadastro ou a tela de lista completa (VINC 15, 16 e 16.1)? E, ao concluir o cadastro, a pessoa volta com o item novo já marcado? → A: Abrem o cadastro, e a pessoa volta à seleção com o item novo já marcado; a lista completa (VINC 15, 16 e 16.1) não vale. *(Revista na sessão de 2026-12-07, pela DEC-045.)*
- Q: Os cadastros abertos pelos botões de Vínculos são os mesmos das specs de Setores e de Cargos, mesmo que o frame VINC 07.3 não peça os perfis do cargo? → A: Sim. O cadastro de cargo pede ao menos um perfil, como na SPEC-007, e o frame VINC 07.3 é ajustado pela UX/UI.

### Sessão 2026-12-07

- Q: Revendo a resposta da sessão de 2026-11-27 e a DOC-071 q4: nas seleções de Vínculos (VINC 03.2 e VINC 04.2), a tela mostra só os itens já vinculados, e o "+ Adicionar setor" e o "+ Adicionar cargo" abrem a lista completa (VINC 15, 16 e 16.1), em vez de abrir direto o cadastro? → A: Sim (DEC-045, Bee, 2026-12-07). As seleções mostram só os itens vinculados; o "+ Adicionar" abre a lista completa, com busca, os itens que já estão na seleção marcados e desabilitados e "+ Cadastrar novo"; nada é gravado antes de **Salvar alterações**, com o aviso de alcance no caso do tipo (VINC 14). Substitui a resposta de 2026-11-27 e a DOC-071 q4 nessas seleções; o cadastro passa a ser aberto pela lista completa.

## Cenários de usuário e testes *(obrigatório)*

### História de usuário 1 - Editar os setores de um tipo de propriedade (Prioridade: P1)

Quem tem permissão escolhe Sede ou Hotéis, vê os setores do tipo com a contagem "X de Y selecionados", desmarca setores ou acrescenta outros pela lista completa, vê na barra fixa a quantidade de mudanças em "Salvar alterações (N)", confirma o aviso de que a troca vale para todo o tipo e salva.

**Por que esta prioridade**: é a única forma de mudar os setores das propriedades, e a fonte única da tela é a família VINC 03.x (FR-019).

**Teste independente**: com um tipo que tenha setores, marcar um setor novo, salvar e ver a lista atualizada; entrega a edição completa dos setores do tipo.

**Cenários de aceite**:

1. **Dado** que a pessoa pode editar o tipo, **quando** abre Propriedades, **então** vê Sede e Hotéis com a quantidade de setores de cada um e "Pode editar", como no frame VINC 03.1.
2. **Dado** a seleção aberta (VINC 03.2), **quando** muda uma marca, **então** o botão passa a mostrar "Salvar alterações (N)" com a quantidade de mudanças, e "Cancelar" fica disponível.
3. **Dado** alterações pendentes, **quando** toca em salvar, **então** aparece o aviso "Esta troca vale para todo o tipo" (VINC 14), com "Salvar troca" e "Voltar", e a gravação só acontece após "Salvar troca".
4. **Dado** que a gravação deu certo, **quando** termina, **então** aparece "Alterações salvas" (VINC 09.1).
5. **Dado** alterações pendentes, **quando** a pessoa cancela ou sai da tela, **então** é pedida a confirmação "Descartar alterações?" com "Sim, descartar" e "Continuar editando" (VINC 10.1); sem alterações, a tela fecha sem perguntar.
6. **Dado** que outra pessoa alterou a lista durante a edição, **quando** a pessoa salva, **então** nada é gravado, aparece "Esta lista foi alterada" com "Recarregar e revisar" (VINC 11.1), e a alteração da outra pessoa não é sobrescrita.
7. **Dado** um setor retirado que tem usuários ativos nas propriedades do tipo, **quando** a pessoa salva, **então** nada muda e aparece o bloqueio (VINC 12.1) com as propriedades que impediram a retirada, **Ver colaboradores** e **Entendi** (DOC-066 b8); os convites pendentes não impedem a retirada e são cancelados, como na TASK-DOC-066.
8. **Dado** nenhum setor marcado, **quando** a pessoa salva, **então** a gravação não é enviada e aparece o erro de nenhum setor selecionado.
9. **Dado** a seleção, **quando** a pessoa usa **Limpar seleção**, **então** todas as marcas são removidas e o contador volta a "0 de Y" (comportamento descrito no frame PROP 06.3, que não vale; a UX/UI confirma o desenho em VINC 03.2).
10. **Dado** a seleção aberta (VINC 03.2), **quando** é exibida, **então** mostra só os setores que já estão no tipo, e não todos os setores ativos (DEC-045).
11. **Dado** a seleção, **quando** a pessoa toca em "+ Adicionar setor", **então** abre "Adicionar setor" (VINC 15), com busca, os setores ativos, os que já estão na seleção marcados como "já vinculado" e desabilitados, o contador "N novos selecionados" e "+ Cadastrar novo setor" (só para quem pode cadastrar); ao tocar em "Adicionar N setores", volta à seleção com os setores novos marcados e "Salvar alterações (N)", sem gravar; **Cancelar** volta sem acrescentar nada.
12. **Dado** a lista completa, **quando** a busca não encontra setor, **então** aparece "Nenhum resultado" com a orientação de conferir a escrita ou cadastrar um setor novo, e "+ Cadastrar novo setor" (como no VINC 16.1).

---

### História de usuário 2 - Editar os cargos de um setor (Prioridade: P1)

Quem tem permissão filtra a lista de setores, abre um setor, desmarca cargos do setor ou acrescenta cargos ativos do catálogo pela lista completa e salva.

**Por que esta prioridade**: a lista de cargos do setor alimenta convites e transferências.

**Teste independente**: abrir um setor, marcar um cargo e salvar; o cargo passa a constar do setor.

**Cenários de aceite**:

1. **Dado** a lista de setores (VINC 04.1), **quando** a pessoa busca ou filtra, **então** vê um card por setor com nome, tipos de propriedade, situação e quantidade de cargos, com paginação e o botão fixo **Adicionar setor** (só para quem pode cadastrar).
2. **Dado** nenhum resultado para a busca, **quando** a lista é exibida, **então** aparece o estado "sem resultados" com **Limpar busca** (VINC 04.1.3).
3. **Dado** a seleção "Cargos do setor" (VINC 04.2), **quando** a pessoa muda as marcas, **então** valem o contador "X de Y selecionados", a quantidade de mudanças no botão, "Cancelar", "Alterações salvas" (VINC 09.2) e "Descartar alterações" (VINC 10.2), como nos cenários 4 e 5 da história 1.
4. **Dado** nenhum cargo marcado, **quando** a pessoa salva, **então** a gravação é aceita, porque a lista vazia é permitida.
5. **Dado** um cargo retirado que tem ocupantes ativos no setor, **quando** a pessoa salva, **então** nada muda e aparece o bloqueio (VINC 12.2) com os cargos que impediram a retirada e a quantidade de ocupantes de cada um (`RN-ORG-203`), **Ver colaboradores** e **Entendi** (DOC-066 b8); convites pendentes são cancelados e não impedem.
6. **Dado** conflito de edição, **quando** a pessoa salva, **então** aparece "Esta lista foi alterada" com **Recarregar e revisar** (VINC 11.2).
7. **Dado** um setor inativo, **quando** a pessoa tenta gravar cargos, **então** nada muda e aparece a mensagem de setor inativo.
8. **Dado** a seleção "Cargos do setor" (VINC 04.2), **quando** é exibida, **então** mostra só os cargos que já estão no setor; "+ Adicionar cargo" abre "Adicionar cargo" (VINC 16 e 16.1), com o mesmo comportamento dos cenários 11 e 12 da história 1, e "+ Cadastrar novo cargo" só para quem pode cadastrar cargo (DEC-045).

---

### História de usuário 3 - Definir o cargo superior de um cargo (Prioridade: P1)

Quem tem permissão filtra a lista de cargos, abre um cargo, vê a árvore de cargos e escolhe o cargo superior ou deixa o cargo no topo, e salva só o cargo superior.

**Por que esta prioridade**: a árvore de cargos já está pronta no backend e no contrato, e as travas de convite e de transferência dependem dela.

**Teste independente**: abrir um cargo, escolher outro cargo ativo como superior e salvar; a lista mostra o novo cargo superior.

**Cenários de aceite**:

1. **Dado** a lista de cargos (VINC 05.1), **quando** é exibida, **então** cada card mostra nome, "Cargo superior: <cargo>" ou "Sem cargo superior", situação e a quantidade de perfis, com busca, **Filtros**, paginação e o botão fixo **Adicionar cargo** (só para quem pode cadastrar).
2. **Dado** a tela "Cargo superior — <cargo>" (VINC 05.2), **quando** é aberta, **então** mostra o bloco "Árvore de cargos" e o seletor, que oculta o próprio cargo e os cargos abaixo dele (DEC-014) e oferece a opção "Sem cargo superior".
3. **Dado** uma escolha, **quando** a pessoa muda o cargo superior, **então** o botão mostra "Salvar alterações (N)" e salvar não envia perfis nem o nome do cargo.
4. **Dado** que a árvore mudou depois de a tela abrir e o cargo escolhido passou a formar ciclo, **quando** a pessoa salva, **então** nada muda e o erro aparece no campo (VINC 13.1), com o botão de salvar desabilitado.
5. **Dado** um cargo escolhido que ficou inativo, **quando** a pessoa salva, **então** nada muda e o erro aparece no campo (VINC 13.2), com o botão de salvar desabilitado.
6. **Dado** nenhum outro cargo cadastrado, **quando** a pessoa abre o seletor, **então** aparece "Nenhum cargo disponível" com **Adicionar cargo** (VINC 05.2.2).

---

### História de usuário 4 - Cadastros de setor e de cargo abertos pelos botões de adicionar (Prioridade: P2)

Os botões de adicionar de Vínculos abrem os mesmos cadastros de setor e de cargo das telas de Estrutura Organizacional, em duas etapas (Dados e Revisão), sem vínculos.

**Por que esta prioridade**: segue o conjunto de frames decidido no FR-020 e não bloqueia a edição dos vínculos.

**Teste independente**: tocar em **Adicionar setor** ou **Adicionar cargo** e concluir o cadastro.

**Cenários de aceite**:

1. **Dado** o cadastro de setor, **quando** é aberto, **então** mostra "Etapa X de 2" (Dados e Revisão), nome e tipo do setor, "Rascunho salvo" e barra de ação fixa, sem a etapa de cargos (VINC 07.1 e 07.2).
2. **Dado** o cadastro de cargo, **quando** é aberto, **então** mostra as mesmas etapas, com nome, ao menos um perfil e descrição, sem setor (VINC 07.3 e 07.4; o campo de perfis o frame ainda não traz).
3. **Dado** o botão fixo de adicionar das listas de Vínculos ou o "+ Cadastrar novo" da lista completa, **quando** é tocado, **então** abre o mesmo cadastro aberto pelas telas de setores e de cargos.
4. **Dado** o cadastro aberto pelo "+ Cadastrar novo" da lista completa, **quando** a pessoa o conclui, **então** volta à lista completa com o item recém-cadastrado já marcado entre os novos; ao tocar em "Adicionar N", volta à seleção com ele marcado, e a gravação só acontece em **Salvar alterações** (DEC-045).

---

### História de usuário 5 - Registrar as decisões sobre as divergências dos frames (Prioridade: P2)

UX e Produto decidem cada divergência entre os frames revisados e as fontes aprovadas, e a decisão é registrada no acervo, para que as telas acima tenham uma única fonte.

**Por que esta prioridade**: as pendências abaixo travam partes das histórias 1 a 4.

**Teste independente**: cada divergência da lista tem decisão, quem decidiu e a data, registrada na especificação de Vínculos, na FEAT-ORG-008 e no Conteúdo e Mensagens — Vínculos.

**Cenários de aceite**:

1. **Dado** a lista de divergências, **quando** UX e Produto decidem, **então** ficam registrados: a fonte única da edição dos setores do tipo; o conteúdo do card de cargo e a opção "Sem cargo superior"; o fluxo de "Adicionar" nas seleções; e o texto dos avisos VINC 12.1, VINC 12.2 e VINC 14.
2. **Dado** que um documento aprovado mude, **quando** a alteração é feita, **então** ela é feita no próprio arquivo, nesta branch, e aprovada pelo merge do PR.

---

### Casos de borda

- Pessoa só com leitura do tipo: a seleção abre só para consulta, com as caixas desabilitadas e sem "Salvar" nem "Cancelar" (seção 4 da especificação de Vínculos).
- Sem permissão de leitura ao chegar por link: estado "sem permissão", com o título mantido e o conteúdo trocado pelo aviso.
- Setor ou cargo inativo: não é oferecido para marcação.
- Falha do serviço na gravação, inclusive Serviço de Usuários indisponível em retirada de cargo (HTTP 503): nada é dado como salvo, e a pessoa pode tentar de novo pelo mesmo botão; a seleção permanece na tela.
- Setor inexistente ou não permitido ao salvar os setores do tipo (HTTP 400 e 403): nada muda, com as mensagens da seção 4.5 de Estrutura Organizacional.
- Quantidade de mudanças zero: "Salvar alterações" não fica habilitado.
- Perfis dos cargos: a revisão não deve remover o que já existe de perfis em Vínculos até a decisão sobre Perfis.

## Telas e estados *(obrigatório)*

Estados que se aplicam: inicial, carregamento, vazio, preenchido, sucesso, erro, indisponível, sem permissão, confirmação e offline. Indisponível é o erro de serviço indisponível (HTTP 503) na leitura e na gravação; offline segue o padrão do aplicativo (aviso de falha de conexão, com nova tentativa).

| Tela | Estados | Frames |
| --- | --- | --- |
| Propriedades — tipo de propriedade | preenchido, carregando, erro de carregamento, sem permissão | [VINC 03.1](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-23035), [03.1.1](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-24365), [03.1.4](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-24417), [03.1.5](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-24452) |
| Propriedades — setores do tipo | preenchido, carregando, vazio, erro, sem permissão, confirmação (alcance, descartar), sucesso, conflito, retirada bloqueada | [VINC 03.2](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-23113), [03.2.1](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-24487), [03.2.2](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-24539), [03.2.4](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-24573), [03.2.5](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-24608), [09.1](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-25140), [10.1](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-25154), [11.1](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-24955), [12.1](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-25172), [14](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-25188); tela duplicada, que não vale (FR-019): [PROP 06.1](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-9705), [06.2](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-9713), [06.3](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-10041), [06.4](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-10111), [06.5](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-11037), [06.6](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-11117) |
| Setores — lista | preenchido, carregando, vazio, sem resultados, erro, sem permissão | VINC 04.1 e 04.1.1 a 04.1.5, nos links da [TASK-ORG-047](../../docs/09-tasks/frontend/task-org-047-atualizar-os-cargos-do-setor-em-vinculos.md) |
| Setores — cargos do setor | preenchido, carregando, vazio, erro, sem permissão, confirmação, sucesso, conflito, retirada bloqueada | VINC 04.2, 04.2.1 a 04.2.5, 09.2, 10.2, 11.2, 12.2, nos links da TASK-ORG-047 |
| Lista completa — adicionar setor ou cargo | preenchido, carregando, sem resultados, vazio, erro de carregamento | [VINC 15](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-25197) (setores do tipo), [16](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-25253) e [16.1](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-25309) (cargos do setor) (DEC-045) |
| Cargos — lista | preenchido, carregando, vazio, sem resultados, erro, sem permissão | VINC 05.1 e 05.1.1 a 05.1.5, nos links da [TASK-ORG-048](../../docs/09-tasks/frontend/task-org-048-atualizar-o-cargo-superior-em-vinculos.md) |
| Cargos — cargo superior | preenchido, carregando, vazio, erro, sem permissão, erro de escolha (ciclo, cargo inativo) | VINC 05.2, 05.2.1 a 05.2.5, 13.1 e 13.2, nos links da TASK-ORG-048 |
| Cadastros de setor e de cargo | preenchido em duas etapas, com rascunho salvo | VINC 07.1 a 07.4, nos links da [TASK-ORG-049](../../docs/09-tasks/frontend/task-org-049-ajustar-os-cadastros-de-setor-e-de-cargo-sem-vinculos.md) |

Os textos seguem o Conteúdo e Mensagens — Vínculos e a seção 4.5 de Estrutura Organizacional, exceto os rótulos revisados que os cenários de aceite adotam (**Salvar alterações (N)**, **Sim, descartar**, **Recarregar e revisar** e, no VINC 14, **Esta troca vale para todo o tipo** com **Salvar troca** e **Voltar**): esses seguem os frames revisados até a resposta da UX/UI na DEC-033 q1, e as Mensagens são alinhadas a eles (história 5).

## Requisitos *(obrigatório)*

### Requisitos funcionais

- **FR-001**: O aplicativo DEVE mostrar as telas de Propriedades (tipo e setores do tipo), de Setores (lista e cargos do setor) e de Cargos (lista e cargo superior) iguais aos frames revisados, com todos os estados da seção "Telas e estados".
- **FR-002**: Em cada seleção, o aplicativo DEVE mostrar só os itens vinculados e os acrescentados pela lista completa, com o contador "X de Y selecionados"; a lista completa DEVE oferecer só itens ativos; e a gravação DEVE enviar sempre a lista completa de itens marcados (DEC-045).
- **FR-003**: A barra de ação fixa DEVE mostrar **Cancelar** e **Salvar alterações (N)**, com N igual à quantidade de mudanças em relação à lista carregada, e o salvar DEVE ficar desabilitado sem mudanças.
- **FR-004**: Em Propriedades, a gravação DEVE acontecer só depois do aviso de que a troca vale para todo o tipo, e a seleção DEVE ter ao menos um setor marcado.
- **FR-005**: O aplicativo DEVE oferecer **Limpar seleção** nos setores do tipo.
- **FR-006**: Salvar com sucesso DEVE mostrar "Alterações salvas", e cancelar ou sair com alterações DEVE pedir "Descartar alterações?".
- **FR-007**: Uma gravação sobre versão desatualizada dos setores do tipo ou dos cargos do setor DEVE ser recusada com o aviso "Esta lista foi alterada" e **Recarregar e revisar**, sem sobrescrever a alteração de outra pessoa.
- **FR-008**: Retirada de setor com usuários ativos nas propriedades do tipo, e retirada de cargo com ocupantes ativos no setor, DEVEM ser bloqueadas sem alterar a lista, mostrando o que impediu (propriedades; cargos com a quantidade de ocupantes). Convites pendentes NÃO DEVEM impedir a retirada, conforme a TASK-DOC-066.
- **FR-009**: A lista de setores e a lista de cargos DEVEM ter busca, **Filtros**, paginação e os estados de vazio e de sem resultados (com **Limpar busca**), e o botão fixo de adicionar só para quem tem permissão de cadastro.
- **FR-010**: Na tela do cargo superior, o seletor DEVE ocultar o próprio cargo e os cargos abaixo dele, oferecer "Sem cargo superior", e a gravação DEVE enviar só o cargo superior, sem perfis nem nome.
- **FR-011**: Escolher cargo que forma ciclo ou cargo inativo DEVE mostrar o erro no campo e desabilitar o salvar, sem alterar a árvore.
- **FR-012**: Os cadastros de setor e de cargo abertos pelos botões de adicionar DEVEM ser os mesmos abertos pelas telas de setores e de cargos, em duas etapas, sem vínculos, conforme a decisão do FR-020.
- **FR-013**: Quem não tem a permissão de edição do tipo DEVE ver a seleção só para consulta; quem não tem a de leitura DEVE ver o estado "sem permissão", sem o nome técnico da permissão.
- **FR-014**: As telas DEVEM consumir só as operações do contrato oficial e tratar o cargo como `jobTitle`, sem regra de negócio no cliente além da validação de resposta rápida.
- **FR-015**: A TASK-ORG-033 e a TASK-ORG-046 deixam de existir como Tasks separadas, substituídas por esta spec; a edição dos setores do tipo tem uma única tela de origem, definida no FR-019.
- **FR-016**: As decisões sobre as divergências dos frames DEVEM ser registradas na especificação de UX/UI — Vínculos, na FEAT-ORG-008 e no Conteúdo e Mensagens — Vínculos, com quem decidiu e a data; documentos aprovados são alterados no próprio arquivo, nesta branch.
- **FR-017**: Enquanto a fonte da quantidade de propriedades do tipo (VINC 03.1 e VINC 14) não for decidida, nem o card nem o aviso de alcance mostram a quantidade. O aviso de alcance segue o VINC 14 (cenário 3 da história 1), com o texto sem a quantidade, até a resposta da UX/UI na DEC-033 q1.
- **FR-018**: O "+ Adicionar setor" e o "+ Adicionar cargo" nas seleções (setores do tipo e cargos do setor) DEVEM abrir a lista completa dos frames VINC 15, 16 e 16.1, com busca por nome, os itens que já estão na seleção marcados como "já vinculado" e desabilitados, e "+ Cadastrar novo setor" ou "+ Cadastrar novo cargo" só para quem pode cadastrar. "Adicionar N" DEVE voltar à seleção com os itens escolhidos marcados, sem gravar. O cadastro aberto pela lista completa DEVE voltar a ela com o item recém-cadastrado já marcado. A gravação continua exigindo **Salvar alterações**, com o aviso de alcance no caso do tipo (DEC-045, que substitui a DOC-071 q4 e a resposta de 2026-11-27 nessas seleções).
- **FR-019**: A edição dos setores do tipo DEVE ter como fonte única a tela de Vínculos → Propriedades (VINC 03.2 e VINC 14), sem edição de setores na tela de propriedade, como a TASK-ORG-018 entregou. A tela PROP 06.x NÃO DEVE ser implementada (sessão de clarificação de 2026-11-27 e DOC-071 q5).
- **FR-020**: Os cadastros de setor e de cargo abertos por Vínculos DEVEM ser os mesmos das telas de Setores e de Cargos (SPEC-006 e SPEC-007): o de setor pede nome e tipo, sem cargos; o de cargo pede nome, ao menos um perfil (sem o `admin`) e descrição opcional, sem setor (`RN-ORG-107`, `RN-ORG-201`, ADR-030). Os frames VINC 07.1 a 07.4 valem, e o ajuste do VINC 07.3, que não traz o campo de perfis, é da UX/UI (sessão de clarificação de 2026-11-27).

### Entidades principais

- **Tipo de propriedade**: Sede ou Hotéis; tem a lista de setores ativos disponíveis nas propriedades do tipo.
- **Setor**: unidade da organização, ativa ou inativa, com tipo de setor; tem a lista de cargos do setor.
- **Cargo**: item do catálogo, ativo ou inativo, que pode constar da lista de vários setores; tem no máximo um cargo superior (ou nenhum, no topo da árvore) e uma quantidade de perfis.
- **Lista vinculada**: a seleção completa (setores do tipo ou cargos do setor) com a versão da leitura, usada para recusar edições desatualizadas.

## Critérios de sucesso *(obrigatório)*

### Resultados mensuráveis

- **SC-001**: Quem tem permissão de edição altera os setores de um tipo, da abertura da tela até "Alterações salvas", em até 1 minuto.
- **SC-002**: 100% dos estados listados na seção "Telas e estados" aparecem na situação correspondente, verificados um a um contra os frames.
- **SC-003**: Em 100% das tentativas de gravar sobre versão desatualizada, a alteração da outra pessoa é preservada.
- **SC-004**: Em 100% das retiradas bloqueadas, a lista não muda e a pessoa vê o que impediu a retirada.
- **SC-005**: Nenhuma escolha de cargo superior que forma ciclo ou cargo inativo é gravada.
- **SC-006**: Os 3 marcadores de clarificação desta spec têm decisão registrada, com a data, na seção Clarificações.

## Premissas

- A TASK-ORG-018 já entregou o menu Vínculos, os serviços, o mock de cliente e os componentes; esta spec só altera o que a revisão de telas muda.
- O contrato oficial de Estrutura Organizacional e a árvore de cargos no backend (TASK-ORG-057) já existem; não há mudança de contrato nem de backend prevista. Se o plano concluir que há, o contrato muda no PR do plano (constituição, princípio II).
- Os bloqueios de retirada dependem da contagem de ocupantes e do cancelamento de convites no Serviço de Usuários, entregues no `org-api` pela SPEC-010; até o merge dela, o aplicativo usa o mock do contrato (ADR-021).
- O tipo Perfis, os perfis do cargo e o menu de tipos ficam fora desta spec; o que já existe de perfis em Vínculos não é removido por ela.
- **Limpar seleção** (FR-005) só tem frame em PROP 06.3, que não vale (FR-019); até a UX/UI desenhá-la na família VINC 03.x, vale o comportamento descrito, sem decidir o desenho.
- O frame VINC 07.3 (cadastro de cargo) não traz o campo de perfis, que o cadastro exige (FR-020); o ajuste do frame é da UX/UI.
- Pendências do acervo que esta spec não decide e que continuam registradas nas fontes: os filtros das listas de setores e de cargos; o que Vínculos → Cargos mostra a quem só tem uma das leituras; o mecanismo e o texto da notificação de cancelamento de convites. O conteúdo do card de cargo está no cenário 1 da história 3, pela DOC-071 q3 (Bee, 2026-11-15), e o rótulo "Sem cargo superior" foi mantido pela DOC-071 q2 (Bee, 2026-11-10).
- Os frames foram identificados pelos links das Tasks; as propriedades visuais valem as do frame, e a conferência no Figma é feita na etapa do plano.
