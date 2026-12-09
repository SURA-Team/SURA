# Especificação da funcionalidade: Escopo das permissões no backend e no aplicativo

**Branch da spec**: `docs/SPEC-020-escopo-de-permissoes`

**Tarefa no Suricato**: SPEC-020

**Criada em**: 2026-11-23

**Entrada**: descrição de quem pediu: "Escopo das permissões no backend e no aplicativo. Use o número 020 e o nome curto `escopo-de-permissoes` (pasta specs/020-escopo-de-permissoes/). Use como base as Tasks TASK-USER-035, TASK-USER-036, TASK-DOC-075, TASK-DOC-081 (docs/09-tasks/), a referência ADR-007 e as decisões já registradas no acervo. Descreva só o que ainda falta fazer, sem repetir o que já está entregue."

## Referências do acervo

Esta spec descreve só o que falta. O que já está decidido ou entregue fica nestas fontes e não é repetido aqui.

- [ADR-007 — Modelo de autorização](../../docs/02-arquitetura/adrs/ADR-007-modelo-de-autorizacao.md): modelo de permissão com escopo, vocabulário fechado (`self`, `team`, `sector`, `property`, `managementChain`), resolução pela Auth API, indisponibilidade com HTTP 503 (*fail closed*).
- Decisão DOC-075, pergunta q1 (Eduardo Kipper, 2026-11-06, Suricato, confirmada): o limite por propriedade e setor segue o ADR-007; cada serviço confere o escopo da própria operação, olhando o recurso acessado; o aplicativo recebe o `scope` em `/auth/me/permissions` e pode bloquear a ação antes do 403.
- Decisão DOC-075, pergunta q2 (Eduardo Kipper, 2026-11-06): em ação sem permissão, **o botão some**. O aviso de sem permissão continua existindo, porque a pessoa pode perder a permissão depois de a tela ser desenhada e o servidor é quem decide.
- [ADR-019 — Respostas e erros de autorização](../../docs/02-arquitetura/adrs/ADR-019-respostas-autorizacao.md): 403 `FORBIDDEN` para recurso fora do alcance, 503 `SERVICE_UNAVAILABLE` quando a permissão não é resolvida.
- [ADR-030 — Perfis por cargo, hierarquia de cargos e administrador inicial](../../docs/02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md): alcance do escopo em convite, transferência e inativação (cargo inferior, travas do `admin`).
- [ADR-036 — Permissões dos responsáveis do setor na propriedade](../../docs/02-arquitetura/adrs/ADR-036-permissoes-dos-responsaveis-do-setor-na-propriedade.md) e [ADR-035 — Histórico da estrutura](../../docs/02-arquitetura/adrs/ADR-035-historico-da-estrutura-no-detalhe-e-permissao-propria.md): `structures.propertySectorManagers.update` e `structures.history.read` aceitam o escopo `property`.
- [Matriz de Permissões — Estrutura Organizacional](../../docs/03-modulos/estrutura-organizacional/matriz-de-permissoes.md), [Matriz de Permissões — Usuários](../../docs/03-modulos/usuarios/matriz-de-permissoes.md) e [Matriz de Permissões — Arquivos](../../docs/03-modulos/arquivos/matriz-de-permissoes.md): escopos aceitos por permissão, decididos por Eduardo Kipper em 2026-10-22 e 2026-10-28 (TASK-DOC-051).
- Contratos: [Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml), [Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml) e [Arquivos](../../docs/04-contratos/openapi/arquivos.openapi.yaml) (extensão `x-sura-permissao` de cada operação).
- Especificações de UX/UI: [Estrutura Organizacional](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), [Usuários](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md), [Arquivos](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-arquivos.md) e [Vínculos](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-vinculos.md).
- Tasks de origem, substituídas por esta spec: TASK-USER-035, TASK-USER-036, TASK-DOC-075 e TASK-DOC-081.

### O que já está entregue e fica fora desta spec

- O escopo de `users.users.transfer` no `users-api` (TASK-USER-017).
- A entrega das permissões efetivas, com `code` e `scope`, pela Auth API e a leitura delas no aplicativo (TASK-AUTH-040); o aplicativo hoje lê só o `code`.
- O pop-up "Sem permissão para esta ação" e o tratamento do 403 nas telas, e os campos travados pelo escopo no convite e na transferência (ver [Telas e frames do Figma](#telas-e-frames-do-figma)).
- A decisão de UX sobre o padrão de ação sem permissão (DOC-075 q2) e o texto das três especificações de UX/UI ("a ação não é oferecida a quem não tem a permissão").
- As matrizes de permissões de Usuários e de Arquivos e os escopos aceitos decididos (TASK-DOC-051).

### O que falta (lacunas confirmadas no código e no acervo em 2026-11-23)

- No `org-api` e no `users-api`, as verificações de permissão só reconhecem a permissão **sem** escopo: quem tem a permissão com escopo é tratado como quem não a tem (exceto `transferUser`).
- O catálogo de permissões do `org-api` registra todas as permissões sem escopos aceitos (`allowedScopes` vazio); o do `users-api` registra `users.users.read` e `users.links.read` sem escopo. Por isso, esses escopos ainda não podem ser concedidos a perfis.
- Os contratos de Usuários e de Estrutura Organizacional não informam os escopos aceitos de cada permissão nem o efeito do escopo em `users.users.read`, `users.links.read`, `structures.properties.read` e `structures.properties.manage`.
- O aplicativo ignora o `scope` das permissões efetivas e, em Arquivos, mostra "Enviar arquivo" a todos que leem a lista, com o 403 só depois do envio.
- Na tela Vínculos, a falha da consulta do aviso de administrador único é silenciosa.
- Documentos ainda dizem que Usuários não tem matriz de permissões ou citam os perfis da versão anterior da Matriz de Estrutura Organizacional (lista da TASK-DOC-081).

## Esclarecimentos

### Sessão 2026-11-24

- P: Quem pode consultar usuários só do próprio setor vê as pessoas desse setor em todas as propriedades ou só na propriedade onde trabalha? → R: Só o setor dela na propriedade dela, como na transferência: o setor é o par "propriedade e setor" do vínculo oficial de quem consulta. Decisão de Eduardo Kipper em 2026-11-24.
- P: Quem tem permissão de consulta com escopo `property` ou `sector` e não tem vínculo oficial com nenhuma propriedade recebe uma recusa ou uma lista vazia? → R: Recusa, com 403 `FORBIDDEN`, como já vale no convite e na transferência (ADR-030); a tela mostra "sem permissão". Decisão de Eduardo Kipper em 2026-11-24.
- P: Quem tem `structures.properties.manage` com escopo `property` e ainda não tem vínculo oficial pode ser escolhido como responsável de alguma propriedade? → R: Não. Sem vínculo, não é candidato em nenhuma propriedade; numa propriedade nova, o responsável precisa ter a permissão sem escopo. Decisão de Eduardo Kipper em 2026-11-24.
- P (no planejamento): Quem tem `structures.history.read` com escopo `property` vê o histórico de um setor e o de um cargo, que não pertencem a uma só propriedade? → R: Não. Recebe 403 `FORBIDDEN`; só quem tem a permissão sem escopo vê esses dois históricos. O histórico da propriedade e o do setor na propriedade ficam limitados à propriedade de quem consulta. Decisão de Eduardo Kipper em 2026-11-24.
- P (no planejamento): Quem consulta usuários com escopo `property` ou `sector` vê usuários inativos, que não têm mais vínculo oficial? → R: Não. O inativo fica fora do alcance de qualquer escopo e só aparece para quem tem `users.users.read` sem escopo. Decisão de Eduardo Kipper em 2026-11-24.

## Telas e frames do Figma

Frames da página SPEC 020 — ESCOPO DE PERMISSÕES, seção Mobile, do arquivo WIREFRAME ([página](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3147-4590)). Os frames trazem os textos e os estados de cada tela; esta spec não copia propriedades visuais. Tela, fluxo e layout são decididos pela UX/UI; a página desenha só os estados que esta spec afeta.

| Tela | Frames | Estados que se aplicam |
| --- | --- | --- |
| Estrutura Organizacional — propriedades | [PROP 20.01 · Lista no alcance da sua propriedade](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3147-4598), [PROP 20.02 · Lista vazia pelo alcance](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3147-4675), [PROP 20.03 · Fora do alcance, sem permissão após o servidor recusar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3147-4734), [PROP 20.04 · Permissões carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3147-4748), [PROP 20.05 · Erro ao ler as permissões](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3147-4831), [PROP 20.06 · Permissões indisponíveis](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3147-4894) | Preenchido (ação oferecida só a quem pode, dentro do alcance), vazio, sem permissão (pop-up depois do 403), carregamento e erro das permissões, indisponível (503) |
| Usuários | [USR 20.01 · Lista no alcance do seu setor](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3147-4958), [USR 20.02 · Lista vazia pelo alcance](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3147-5049), [USR 20.03 · Lista sem permissão de convite](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3147-5099), [USR 20.04 · Fora do alcance, sem permissão após o servidor recusar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3147-5189) | Preenchido, vazio, ação oculta, sem permissão |
| Arquivos | [ARQ 20.01 · Pasta sem permissão de envio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3147-5728), [ARQ 20.02 · Envio recusado pelo servidor](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3147-5351), [ARQ 20.03 · Sem permissão para a lista](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3147-5356) | "Enviar arquivo" oculto sem `files.files.create`, sem permissão (pop-up depois do 403 e tela da lista) |
| Vínculos — administrador único | [VINC 20.01 · Aviso de administrador único](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3147-5404), [VINC 20.02 · Erro ao verificar administradores](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3147-5494), [VINC 20.03 · Verificando administradores](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3147-5583) | Preenchido (aviso), carregamento, erro da consulta do aviso |

Os estados "inicial", "sucesso", "confirmação" e "offline" não mudam por esta spec e seguem os frames das páginas de cada tela. Os campos travados pelo escopo continuam como no convite (USR 15.19, da página SPEC 015) e na transferência (USR 19.11, da página SPEC 019).

> **Telas a desenhar:** as listas e as ações de Setores e de Cargos com permissão restrita, a ação oculta e o 403 fora do alcance na transferência e na inativação de usuários. A página desenha o padrão em Propriedades e na lista de Usuários; a UX/UI desenha as demais telas ou confirma que seguem esse padrão.

> **Frame sem requisito:** o aviso informativo do alcance no topo das listas ("Você vê só as propriedades a que tem acesso.", PROP 20.01; "Você vê os usuários da Recepção do Hotel Batel, que é onde você tem acesso.", USR 20.01) não tem requisito nesta spec, e a própria página o marca como proposta. A PO decide se entra.

## Cenários de usuário e testes *(obrigatório)*

### História de usuário 1 - Quem tem permissão com escopo acessa só o que o escopo alcança (Prioridade: P1)

Um perfil recebe uma permissão limitada à propriedade ou ao setor da pessoa (por exemplo, consultar usuários só da própria propriedade). Hoje o sistema trata essa pessoa como se não tivesse a permissão. Passa a reconhecer o escopo: libera o que está no alcance e recusa o que está fora.

**Por que esta prioridade**: sem isso, o escopo existe no cadastro de perfis, mas não tem efeito. É a base das demais histórias.

**Teste independente**: usar três usuários de teste (permissão com escopo `property`, com escopo `sector` e sem escopo), cada um com um vínculo oficial, e chamar as operações cobertas contra recursos de propriedades e setores dentro e fora do alcance.

**Cenários de aceite**:

1. **Dado** um usuário com a permissão no escopo `property`, **quando** ele consulta ou altera um recurso da própria propriedade, **então** a operação é permitida.
2. **Dado** o mesmo usuário, **quando** ele acessa um recurso de outra propriedade, **então** o sistema responde 403 `FORBIDDEN`, no formato do ADR-019.
3. **Dado** um usuário com a permissão no escopo `sector`, **quando** ele acessa recursos, **então** só alcança os do próprio setor na própria propriedade, e o mesmo setor em outra propriedade fica fora do alcance.
4. **Dado** um usuário com a permissão sem escopo, **quando** ele usa a operação, **então** o acesso é o mesmo de hoje.
5. **Dado** uma listagem de usuários, vínculos ou contagens, **quando** quem consulta tem a permissão com escopo, **então** a lista e o total (`totalItems`) trazem só o que está no alcance e são coerentes entre si (PROP 20.01 e USR 20.01).
6. **Dado** que a permissão não pôde ser resolvida, **quando** o usuário tenta a operação, **então** ela é impedida com 503 `SERVICE_UNAVAILABLE`.
7. **Dado** um usuário com a permissão de consulta no escopo `property` ou `sector` e sem vínculo oficial, **quando** ele consulta usuários, vínculos ou propriedades, **então** o sistema responde 403 `FORBIDDEN`, e não uma lista vazia.
8. **Dado** um usuário com `structures.properties.manage` no escopo `property`, **quando** alguém escolhe o responsável de uma propriedade, **então** ele só é candidato na propriedade do próprio vínculo oficial; sem vínculo, não é candidato em nenhuma, e é recusado com 400 `VALIDATION_ERROR` em `managerId`, como o não candidato de hoje.
9. **Dado** um usuário com `users.users.read` no escopo `property` ou `sector`, **quando** ele lista usuários com o filtro de inativos ou abre o detalhe de um inativo, **então** a lista vem vazia e o detalhe responde 403 `FORBIDDEN`; quem tem a permissão sem escopo continua vendo os inativos.
10. **Dado** um usuário com `structures.history.read` no escopo `property`, **quando** ele consulta o histórico da própria propriedade, **então** vê o histórico; **quando** consulta o histórico de outra propriedade, de um setor ou de um cargo, **então** recebe 403 `FORBIDDEN`.

---

### História de usuário 2 - O catálogo e o contrato dizem os escopos aceitos (Prioridade: P1)

Quem administra perfis só pode conceder uma permissão com escopo quando o serviço dono declara que a aceita. Os contratos e as matrizes precisam dizer a mesma coisa que os catálogos registrados.

**Por que esta prioridade**: a história 1 só tem efeito se o administrador conseguir conceder as permissões com escopo, e o contrato é a fonte de verdade para o aplicativo e para o backend (constituição, princípio II).

**Teste independente**: conferir, permissão por permissão, o escopo aceito no contrato, na matriz e no catálogo registrado, e tentar conceder a um perfil um escopo aceito e um não aceito.

**Cenários de aceite**:

1. **Dado** a tabela de escopos decididos (`structures.properties.read`, `structures.properties.manage`, `structures.propertySectorManagers.update` e `structures.history.read`: `property`; `users.users.read`, `users.invitations.create` e `users.users.transfer`: `property` e `sector`; `users.links.read`: `property`; demais permissões `structures.*` e `users.*`: nenhum), **quando** o catálogo de cada serviço é registrado, **então** os `allowedScopes` coincidem com a tabela.
2. **Dado** um perfil, **quando** o administrador concede uma permissão com um escopo que ela não aceita, **então** o sistema recusa.
3. **Dado** o contrato de Usuários e o de Estrutura Organizacional, **quando** alguém consulta uma permissão `users.*` ou `structures.*`, **então** o contrato informa os escopos aceitos e o efeito do escopo em `users.users.read`, `users.links.read`, `structures.properties.read` e `structures.properties.manage`.
4. **Dado** o acervo em `docs/`, **quando** procurado, **então** nenhum documento da lista da TASK-DOC-081 diz que Usuários não tem matriz de permissões nem cita os perfis da versão anterior da Matriz.

---

### História de usuário 3 - O aplicativo esconde a ação que a pessoa não pode fazer (Prioridade: P2)

A pessoa só vê as ações que pode fazer. "Enviar arquivo" só aparece para quem tem `files.files.create`; as ações de Estrutura Organizacional, Usuários e Arquivos seguem a permissão e o escopo da pessoa. O servidor continua decidindo: se a pessoa perder a permissão depois de a tela abrir, o 403 mostra o aviso de sem permissão.

**Por que esta prioridade**: reduz o erro tardio (hoje o 403 só vem depois do envio), mas o backend já protege os dados; é melhoria de experiência que vem depois da história 1.

**Teste independente**: abrir cada tela com um usuário com a permissão, sem ela e com ela restrita por escopo, e conferir quais ações aparecem; forçar um 403 do servidor e conferir o aviso.

**Cenários de aceite**:

1. **Dado** um usuário sem `files.files.create`, **quando** ele abre a lista de arquivos, **então** "Enviar arquivo" não aparece, e nenhuma requisição de criação é feita (ARQ 20.01).
2. **Dado** um usuário sem a permissão de uma ação (cadastrar, editar, inativar, convidar, transferir), **quando** ele abre a tela, **então** o botão da ação não aparece, como "Convidar colaborador" no USR 20.03.
3. **Dado** um usuário com a permissão restrita por escopo, **quando** ele vê uma propriedade ou um setor fora do alcance, **então** as ações sobre ele não aparecem, conforme a regra de escopo do servidor.
4. **Dado** uma ação que apareceu e cuja permissão foi retirada depois, **quando** o servidor responde 403, **então** a tela mostra o aviso "Sem permissão para esta ação" (PROP 20.03, USR 20.04 e ARQ 20.02).
5. **Dado** que o aplicativo não consegue ler as permissões, **quando** a tela carrega, **então** nenhuma ação protegida aparece (*fail closed*): enquanto as permissões carregam, as ações aguardam (PROP 20.04); se a leitura falha, a tela avisa e oferece "Tentar novamente" (PROP 20.05); e, com o serviço indisponível, mostra que não foi possível verificar o acesso (PROP 20.06).

---

### História de usuário 4 - Falha do aviso de administrador único deixa de ser silenciosa (Prioridade: P3)

Quem administra perfis vê, na tela Vínculos, um aviso quando existe um só administrador ativo. Se a consulta que alimenta o aviso falhar, hoje a tela não diz nada. Passa a mostrar um estado de erro.

**Por que esta prioridade**: corrige uma falha pontual e não depende das regras de escopo.

**Teste independente**: simular a falha da consulta e abrir Vínculos com um usuário `admin`.

**Cenários de aceite**:

1. **Dado** um usuário `admin`, **quando** a consulta do aviso falha, **então** a tela mostra o estado de erro com "Tentar novamente" (VINC 20.02), e não dá a impressão de que há mais de um administrador.
2. **Dado** que a consulta responde, **quando** há um só administrador ativo, **então** o aviso de administrador único aparece como hoje (VINC 20.01); enquanto a consulta não responde, a tela mostra o estado de verificação (VINC 20.03).

---

### Casos de borda

- Usuário com escopo `property` ou `sector` e sem vínculo oficial com nenhuma propriedade: a consulta é recusada com 403 `FORBIDDEN` (FR-011).
- Propriedade nova: ninguém tem vínculo com ela ainda, então só quem tem `structures.properties.manage` sem escopo pode ser o responsável dela (no MVP, o `admin`). Depois que alguém é vinculado à propriedade, quem tem a permissão com escopo `property` passa a ser candidato nela (FR-011).
- Usuário inativo: a inativação encerra o vínculo oficial, então o inativo fica fora do alcance de qualquer escopo e só aparece para quem tem `users.users.read` sem escopo (FR-009).
- Histórico do setor e do cargo: o setor existe em várias propriedades (ADR-017) e o cargo é um catálogo sem propriedade, então esses dois históricos só aparecem para quem tem `structures.history.read` sem escopo (FR-009).
- Setor que existe em várias propriedades (ADR-017): o escopo `sector` alcança só o setor de quem consulta na propriedade dele (FR-012).
- Escopo `self`, `team` ou `managementChain`: nenhuma permissão `structures.*` ou `users.*` os aceita hoje, então ficam fora desta spec.
- `files-api`: nenhuma permissão de Arquivos aceita escopo; a recusa da permissão com escopo (*fail closed*) permanece.
- A resposta 403 por recurso fora do alcance não revela dados do recurso; só informa a permissão exigida, como no ADR-019.
- Permissão retirada com a tela aberta: o servidor decide, e a tela mostra o aviso (história 3, cenário 4).
- Lista vazia porque o escopo não alcança nenhum registro, com a pessoa tendo a permissão: a tela mostra o estado vazio da própria tela, e não "sem permissão" (PROP 20.02 e USR 20.02). Só quem não tem vínculo oficial recebe 403 (FR-011).

## Requisitos *(obrigatório)*

### Requisitos funcionais

**Backend (Estrutura Organizacional e Usuários)**

- **FR-001**: O sistema DEVE avaliar o escopo (`property` e `sector`) em cada operação do `org-api` e do `users-api` cuja permissão aceita escopo no catálogo, e DEVE tratar a permissão com escopo como concedida dentro do alcance, nunca como ausente.
- **FR-002**: O sistema DEVE recusar com 403 `FORBIDDEN`, no formato do ADR-019, o acesso a recurso fora do alcance do escopo.
- **FR-003**: O sistema DEVE filtrar as listagens, as buscas e as contagens pelo alcance do escopo de quem consulta, com `totalItems` coerente com os itens devolvidos.
- **FR-004**: O sistema DEVE manter o acesso atual de quem tem a permissão sem escopo.
- **FR-005**: O sistema DEVE impedir a operação com 503 `SERVICE_UNAVAILABLE` quando a permissão não puder ser resolvida (ADR-007), sem conceder acesso por omissão.
- **FR-006**: O alcance de `users.invitations.create` e de `users.users.transfer` DEVE seguir o ADR-030 e o contrato (cargo inferior, propriedade e setor do solicitante); o escopo de `transferUser` já entregue NÃO muda.
- **FR-007**: Cada serviço DEVE registrar no catálogo de permissões os escopos aceitos decididos: `structures.properties.read`, `structures.properties.manage`, `structures.propertySectorManagers.update` e `structures.history.read` com `property`; `users.users.read`, `users.invitations.create` e `users.users.transfer` com `property` e `sector`; `users.links.read` com `property`; as demais, sem escopo.
- **FR-008**: O sistema DEVE recusar a concessão a um perfil de um escopo que a permissão não aceita.
- **FR-009**: `structures.properties.read` com escopo `property` DEVE limitar a consulta da propriedade e dos colaboradores vinculados à propriedade de quem a recebe; `structures.properties.manage` com escopo `property` DEVE tornar a pessoa candidata a responsável apenas da própria propriedade; `users.users.read` e `users.links.read` DEVEM limitar usuários, vínculos e contagens ao alcance do escopo, e o usuário inativo, sem vínculo oficial, fica fora do alcance de qualquer escopo; `structures.history.read` com escopo `property` DEVE limitar o histórico da propriedade e o do setor na propriedade à propriedade de quem a recebe, e o histórico do setor e o do cargo DEVEM ser recusados com 403 a quem a tem só com escopo.
- **FR-010**: O `files-api` DEVE continuar recusando a permissão com escopo (*fail closed*), porque nenhuma permissão de Arquivos aceita escopo.
- **FR-011**: Quem tem `users.users.read`, `users.links.read` ou `structures.properties.read` com escopo `property` ou `sector` e não tem vínculo oficial com nenhuma propriedade DEVE receber 403 `FORBIDDEN`, e não uma lista vazia, como no convite e na transferência (ADR-030). Quem tem `structures.properties.manage` com escopo `property` e não tem vínculo oficial NÃO DEVE ser candidato a responsável em nenhuma propriedade; numa propriedade nova, o responsável precisa ter a permissão sem escopo.
- **FR-012**: O escopo `sector` nas consultas (`users.users.read`) DEVE alcançar só os usuários do setor de quem consulta na propriedade dele, ou seja, o par "propriedade e setor" do vínculo oficial, como já vale na transferência (`transferUser`), porque o mesmo setor existe em várias propriedades (ADR-017).

**Contratos e documentação**

- **FR-013**: Os contratos de Usuários e de Estrutura Organizacional DEVEM informar, em cada permissão, os escopos aceitos e, para `users.users.read`, `users.links.read`, `structures.properties.read` e `structures.properties.manage`, o efeito do escopo.
- **FR-014**: O README dos contratos e a descrição do contrato de Usuários DEVEM apontar para as matrizes de Usuários, de Estrutura Organizacional e de Arquivos; nenhum documento de `docs/` DEVE dizer que Usuários não tem matriz de permissões.
- **FR-015**: A seção 5 da Matriz de Estrutura Organizacional DEVE virar referência à Matriz de Usuários, e as marcações PENDENTE sobre escopo das matrizes (que citam as TASK-DOC-075, TASK-DOC-081 e TASK-USER-035) DEVEM ser resolvidas ou reapontadas para esta spec.
- **FR-016**: Os documentos listados na TASK-DOC-081 que ainda citam os perfis da versão anterior da Matriz, o "desenho provisório" da inativação ou o status "em revisão" DEVEM ser corrigidos para citar as permissões; a pendência de escopo por perfil na consulta (FEAT-USER-004 e TASK-USER-006) DEVE apontar para a Matriz de Usuários.
- **FR-017**: A regra de avaliação do escopo no backend e no aplicativo DEVE ficar registrada no ADR-007 (ou em ADR novo que o altere, por ser decisão de mão única), com o padrão "ação sem permissão fica oculta" (DOC-075 q2) refletido nas três especificações de UX/UI.

**Aplicativo**

- **FR-018**: O aplicativo DEVE ler e expor o `scope` das permissões efetivas, e não só o `code`.
- **FR-019**: O aplicativo NÃO DEVE oferecer ações de Estrutura Organizacional, Usuários e Arquivos a quem não tem a permissão exigida, nem, quando há escopo, sobre recurso fora do alcance; o servidor continua decidindo, e o tratamento do 403 permanece.
- **FR-020**: O aplicativo DEVE conferir `files.files.create` antes de oferecer o envio de arquivo, sem fazer nenhuma requisição de criação para quem não a tem (ARQ 20.01).
- **FR-021**: A falha da consulta do aviso de administrador único DEVE mostrar um estado de erro, em vez de silêncio (VINC 20.02).
- **FR-022**: Se as permissões efetivas não puderem ser lidas, o aplicativo NÃO DEVE conceder ação por omissão (*fail closed*), como nos PROP 20.04 a 20.06.
- **FR-023**: As operações alteradas e as regras do aplicativo DEVEM ter testes para os três perfis de escopo (`property`, `sector` e sem escopo).

### Entidades principais

- **Permissão com escopo**: código da permissão mais um escopo opcional do vocabulário fechado do ADR-007, concedido a um perfil.
- **Alcance**: conjunto de propriedades e setores que o escopo de quem executa a operação abrange, a partir do vínculo oficial da pessoa.
- **Catálogo de permissões**: lista que cada serviço registra, com os escopos aceitos de cada permissão.
- **Permissões efetivas**: lista de `code` e `scope` que a Auth API devolve ao aplicativo.

## Critérios de sucesso *(obrigatório)*

### Resultados mensuráveis

- **SC-001**: Em 100% das operações cobertas, um usuário com a permissão no escopo `property` acessa os recursos da própria propriedade e é recusado nos de outra, verificado por testes automatizados com os três perfis de escopo.
- **SC-002**: Em 100% das listagens cobertas, o total exibido é igual ao número de registros que a pessoa pode alcançar, para os três perfis de escopo.
- **SC-003**: Nenhuma permissão com escopo é tratada como ausente nas operações cobertas.
- **SC-004**: Em 100% das permissões `structures.*` e `users.*`, os escopos aceitos coincidem entre contrato, matriz e catálogo registrado.
- **SC-005**: Uma pessoa sem a permissão de uma ação não vê a ação em nenhuma das telas de Estrutura Organizacional, Usuários e Arquivos, e uma pessoa sem `files.files.create` não consegue iniciar o envio de arquivo.
- **SC-006**: Quando o servidor recusa uma ação por falta de permissão, a pessoa vê o aviso de sem permissão em 100% dos casos desenhados, sem ficar numa tela travada.
- **SC-007**: A falha da consulta do aviso de administrador único mostra o estado de erro em 100% dos casos.

## Premissas

- O escopo vale a partir do vínculo oficial da pessoa (propriedade e setor); a Estrutura Organizacional resolve o alcance e `managementChain`, conforme o ADR-007.
- A regra de avaliação segue o ADR-007 e a decisão DOC-075; o que o ADR não dizia (vínculo ausente, setor em várias propriedades) foi decidido nos Esclarecimentos, e nada foi inferido.
- O vocabulário fica nos cinco valores do ADR-007; acrescentar um valor exige ADR novo e está fora desta spec.
- O padrão da ação sem permissão é "o botão some" (DOC-075 q2), com o aviso de sem permissão mantido para a perda de permissão com a tela aberta e para o 403.
- A tela de Vínculos, com o aviso de administrador único, existe no aplicativo; o estado de erro da consulta do aviso está no VINC 20.02.
- O MVP tem apenas o perfil `admin`, sem escopo; as histórias de escopo valem para perfis cadastrados depois e devem ser verificadas com perfis de teste.
- Depende da [TASK-DOC-051](../../docs/09-tasks/documentacao/task-doc-051-finalizar-a-matriz-de-permissoes-da-estrutura-organizacional.md) (matrizes) e da [TASK-AUTH-040](../../docs/09-tasks/frontend/task-auth-040-consumir-permissoes-efetivas-no-aplicativo.md) (permissões efetivas no aplicativo).
- Destrava a TASK-USER-033 (opções de filtro, convite e transferência, decisão DOC-073) e, por ela, os campos travados da TASK-USER-024; também contribui para a verificação das TASK-ARQ-008, TASK-ARQ-009 e TASK-ORG-045 contra a API real.
- Mudança de contrato ou de catálogo vai no PR da spec e do plano, antes do código (constituição, princípio II); esta spec só descreve o quê.
