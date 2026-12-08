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
- [Contrato OpenAPI — Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml) (valor `all` do schema `StatusFilter`, já descrito, em `AJUSTE_APROVADO`) e [Contrato OpenAPI — Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml) (ainda sem operações de opções).
- Substitui as Tasks TASK-ORG-050, TASK-USER-033, TASK-USER-037 e TASK-DOC-073 (ADR-039). A TASK-DOC-057, que decidiu o filtro de situação, já está concluída e não entra aqui.

### O que já está entregue e fica fora

- A decisão e a documentação do filtro de situação: opções "Todas / Ativas / Inativas" nas listas de propriedades, setores e cargos, "Todas" como padrão, sem status múltiplo e sem opção ou selo "Em implantação" (TASK-DOC-057 e DEC-012).
- O valor `all` do filtro de situação já descrito no contrato de Estrutura Organizacional.
- A lista de usuários com os chips de situação e as duas requisições de "Convite pendente" (a junção continua no aplicativo, conforme a DEC-012).
- O desenho das telas: nada muda visualmente; esta spec não altera tela, fluxo nem layout.

### O que falta fazer (resumo)

1. O serviço de Estrutura Organizacional passar a aceitar `status=all` nas listagens de propriedades, setores e cargos e na exportação do relatório de setores (hoje recusa o valor).
2. O contrato de Usuários ganhar as operações de opções do filtro da lista, do convite e da transferência, e o Serviço de Usuários implementá-las, com o escopo e as travas aplicados no servidor.
3. O aplicativo passar a usar essas operações e o `status=all`, em vez de montar as opções no cliente com várias chamadas.

## Esclarecimentos

### Sessão 2026-12-04

Decisão já registrada, aplicada sem nova pergunta:

- Q: As opções de setor e cargo do filtro da lista de usuários respeitam o escopo de leitura do colaborador? → A: sim; as três consultas de opções (filtro de usuários, convite e transferência) devolvem a árvore propriedade → setor → cargo já cortada pelo escopo e pelas travas no servidor, com `fixed` para o que o escopo trava, e o servidor valida de novo ao gravar (DOC-073 q1, Eduardo Kipper, 2026-11-06).

Perguntas desta sessão:

- Q: As telas de detalhe do setor e de inativação de usuário entram nesta spec, com operação própria do servidor? → A: não; ficam para uma spec própria, que define as operações do servidor.
- Q: O que o convite e a transferência mostram quando a Estrutura Organizacional está indisponível ao montar as opções? → A: os campos de propriedade, setor e cargo ficam bloqueados, o envio fica desabilitado e um alerta, por exemplo "Não foi possível carregar as opções. Tente novamente.", oferece "Tentar novamente"; os demais campos preenchidos são mantidos. Decisão de tela da UX/UI: registrada como pedido, que confirma o texto.

## Cenários de usuário e testes *(obrigatório)*

### História de usuário 1 - Lista com "Todas" mostra todas as situações, vinda do servidor (Prioridade: P1)

Quem abre as listas de Propriedades, Setores ou Cargos vê, por padrão, os registros ativos e inativos juntos, com a contagem e o total de páginas corretos. Ao escolher "Ativas" ou "Inativas", a lista passa a mostrar só aquela situação. O mesmo vale para o relatório de setores exportado a partir da lista.

**Por que esta prioridade**: a opção "Todas" é o padrão decidido das três listas e hoje o servidor recusa o valor; sem isso, a verificação das listas contra o serviço real fica bloqueada.

**Teste independente**: com registros ativos e inativos cadastrados, pedir cada lista com `status=all`, `active`, `inactive` e sem `status`, e conferir os itens, o total de itens e o total de páginas. Entrega valor sozinha, sem as opções de Usuários.

**Cenários de aceite**:

1. **Dado** que existem propriedades ativas e inativas, **quando** o colaborador abre a lista de Propriedades com a opção padrão "Todas", **então** a lista mostra as propriedades de todas as situações e o total de itens e de páginas corresponde à quantidade real.
2. **Dado** o mesmo cenário em Setores e em Cargos, **quando** a opção "Todas" é aplicada, **então** o resultado inclui os inativos, com paginação coerente.
3. **Dado** a lista aberta em "Todas", **quando** o colaborador escolhe "Ativas" (ou "Inativas"), **então** cada item devolvido tem a situação pedida.
4. **Dado** uma consulta sem `status`, **quando** a lista é pedida, **então** os inativos não são devolvidos (comportamento atual preservado; o filtro das telas não usa esse caso).
5. **Dado** um valor de situação fora de `all`, `active` e `inactive`, ou mais de um valor, **quando** a lista é pedida, **então** a resposta é recusada por validação (HTTP 400, `VALIDATION_ERROR`), sem detalhe técnico.
6. **Dado** a lista de Setores filtrada por uma situação, **quando** o colaborador exporta o relatório de setores, **então** o arquivo usa os mesmos filtros da lista, inclusive a situação.
7. **Dado** que o colaborador sem a permissão de leitura da entidade pede a lista, **quando** a consulta é feita, **então** a resposta é a de sem permissão (HTTP 403), como nas demais situações.

---

### História de usuário 2 - Opções do convite com campos travados pelo escopo, aplicados no servidor (Prioridade: P1)

Quem convida um colaborador recebe do servidor as opções de propriedade, setor e cargo já limitadas ao seu escopo, e os campos que o escopo fixa vêm indicados como travados. Hoje, no modo real, o aplicativo não recebe o escopo e, por isso, nenhuma trava funciona.

**Por que esta prioridade**: é a única história que corrige comportamento hoje errado (travas do convite não aplicadas no modo real) e tem efeito de segurança (ADR-007 e ADR-030).

**Teste independente**: com um colaborador de escopo `property` e outro de escopo `sector`, abrir "Convidar colaborador" e conferir as opções oferecidas e os campos travados (frame USR 02.7).

**Cenários de aceite**:

1. **Dado** um gerente de hotel (escopo `property`), **quando** abre "Convidar colaborador", **então** a propriedade vem preenchida e travada, e setor e cargo mostram só opções do alcance dele.
2. **Dado** um gerente de setor da sede (escopo `sector`), **quando** abre o convite, **então** propriedade e setor vêm travados e só o cargo é escolhido.
3. **Dado** um colaborador sem escopo, **quando** abre o convite, **então** nenhum campo vem travado e todas as propriedades ativas aparecem.
4. **Dado** um colaborador com escopo, **quando** as opções de cargo são montadas, **então** só aparecem cargos permitidos pela hierarquia de cargos do ADR-030.
5. **Dado** que o colaborador troca a propriedade ou o setor, **quando** as opções dependentes são atualizadas, **então** setor e cargo escolhidos são limpos e as novas opções respeitam o escopo.
6. **Dado** um colaborador sem `users.invitations.create`, **quando** as opções do convite são pedidas, **então** a resposta é de sem permissão (HTTP 403).
7. **Dado** que o servidor ainda recusa o envio por propriedade ou setor fora do escopo, **quando** o convite é enviado, **então** vale o comportamento atual (pop-up de sem permissão, USR 07.1).

---

### História de usuário 3 - Opções do filtro da lista de usuários vindas do servidor (Prioridade: P2)

Quem abre o painel "Filtrar usuários" recebe as opções de Propriedade, Setor e Cargo prontas, em uma única chamada ao servidor, em vez de o aplicativo consultar propriedades, setores e cargos um a um.

**Por que esta prioridade**: reduz as chamadas e o tempo de abertura do filtro e tira do cliente a montagem de opções, mas a lista já funciona sem isso.

**Teste independente**: abrir o painel de filtros e verificar que as opções chegam por uma única chamada, com as mesmas opções que o filtro já oferece hoje (setores e cargos ativos, propriedades ativas dentro do escopo).

**Cenários de aceite**:

1. **Dado** um colaborador com `users.users.read`, **quando** ele abre "Filtrar usuários", **então** as opções de propriedade, setor e cargo vêm de uma única chamada e o aplicativo não consulta as listagens de Estrutura Organizacional.
2. **Dado** um colaborador com permissão de escopo `property` ou `sector`, **quando** as opções de propriedade são montadas, **então** só aparecem propriedades dentro do escopo (ADR-007).
3. **Dado** um colaborador sem a permissão de leitura de usuários, **quando** as opções são pedidas, **então** a resposta é de sem permissão (HTTP 403) e o painel não oferece filtros.
4. **Dado** que a chamada falha, **quando** o painel é aberto, **então** ele mostra o estado de erro com "Tentar novamente", sem opções parciais.
5. **Dado** um parâmetro desconhecido na chamada, **quando** o servidor a recebe, **então** a recusa é por validação (ADR-011).

---

### História de usuário 4 - Opções da transferência com origem, destino e travas aplicados no servidor (Prioridade: P2)

Quem transfere um usuário recebe do servidor as opções de destino já limitadas ao seu alcance: só combinações válidas de propriedade, setor e cargo, com as travas de hierarquia de cargos e a regra de que a transferência nunca atribui nem remove o `admin`.

**Por que esta prioridade**: completa a mesma lacuna do convite para a transferência; depende do mesmo desenho de travas, e a tela de transferência ainda não tem frame.

**Teste independente**: com um colaborador de escopo `property` e outro de escopo `sector`, abrir "Transferir usuário" e conferir que só aparecem destinos dentro do alcance e cargos inferiores ao dele.

**Cenários de aceite**:

1. **Dado** um colaborador com `users.users.transfer` e escopo `property`, **quando** abre "Transferir usuário", **então** o destino só oferece a propriedade dele, os setores ativos nela e cargos inferiores ao cargo dele.
2. **Dado** escopo `sector`, **quando** as opções são montadas, **então** propriedade e setor vêm travados e só cargos inferiores ao dele são oferecidos.
3. **Dado** um colaborador sem escopo, **quando** abre a transferência, **então** qualquer cargo do setor escolhido é oferecido (ADR-030).
4. **Dado** o usuário a transferir, **quando** as opções são montadas, **então** os campos de destino começam com o vínculo atual e a origem é mostrada só para leitura.
5. **Dado** um colaborador sem `users.users.transfer`, **quando** as opções são pedidas, **então** a resposta é de sem permissão (HTTP 403).
6. **Dado** que as opções ainda carregam ou falham, **quando** a tela é aberta, **então** ela mostra "Carregando…" com os campos desabilitados, ou "Não foi possível carregar as opções de destino." com "Tentar novamente" e "Transferir" desabilitado (textos propostos na especificação de UX/UI de Usuários, seção 12.5).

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

- Estrutura Organizacional indisponível quando o Serviço de Usuários monta as opções: as opções não aparecem parciais; no convite e na transferência, os campos de propriedade, setor e cargo ficam bloqueados, com alerta e "Tentar novamente", e os demais campos são mantidos (FR-014).
- Propriedade, setor ou cargo inativado entre a abertura da tela e o envio: o envio é recusado por validação e a tela indica o campo ("Esta opção não está mais disponível. Escolha outra.", proposto na especificação de Usuários).
- Colaborador com escopo restrito sem nenhuma opção disponível (por exemplo, nenhum cargo inferior): a tela mostra o campo sem opções e o envio fica bloqueado pela validação de campo obrigatório; nenhuma opção fora do alcance é oferecida.
- Lista de Estrutura Organizacional com `status=all` e mais de uma página: o total e a ordem alfabética por nome se mantêm entre as páginas.
- Registros inativos: continuam consultáveis só pelas listas principais em "Todas" ou "Inativas"; as listas de seleção seguem sem inativos por padrão (`RN-ORG-167`).
- Offline: a tela mostra o estado de erro de carregamento, sem usar opções antigas guardadas no aparelho.

## Estados por tela *(constituição, princípio VII)*

Os textos e o comportamento já estão nas especificações de UX/UI citadas; esta spec só registra que os estados abaixo se aplicam quando as opções passam a vir do servidor.

| Tela | Estados que se aplicam | Frames |
| --- | --- | --- |
| Lista de Propriedades, Setores e Cargos (filtro "Situação") | Inicial (opção "Todas"), carregamento, vazio, preenchido, nenhum resultado, erro, sem permissão | [PROP 01.7](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2235-1465), [SET 01.7](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2235-2305), [CARG 01.7](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2235-3430); carregamento em [PROP 01.5](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2235-1136), [SET 01.5](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2235-1653) e [CARG 01.5](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2235-2541); os demais estados em 01.2, 01.3, 01.4 e 01.6 de cada lista (seção 4.1 da especificação de Estrutura Organizacional) |
| Painel "Filtrar usuários" | Inicial, carregamento das opções, preenchido, erro ao carregar opções, sem permissão, offline | [USR 01.1](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2103-961), [USR 01.7](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2330-2672); estados da lista em USR 01.2 a 01.6 (seção 9) |
| Convidar colaborador | Inicial, carregamento das opções, preenchido, campos travados, erro de validação, enviando, sucesso, erro, sem permissão, offline | [USR 02.1](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2185-1094), [USR 02.7](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2324-5558), [USR 02.8](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2324-5647), [USR 02.11](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2324-5916), [USR 07.1](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2305-3688) |
| Transferir usuário | Inicial, carregamento das opções, preenchido, campos travados, erro de validação, confirmação, enviando, sucesso, erro, indisponível, sem permissão, offline | Sem frame de Usuários: os estados estão listados para desenho na seção 14.1 da especificação de UX/UI de Usuários; padrão de texto em [PROP 10](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2414-4601), [PROP 09.1](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2414-4698) e [PROP 09.2](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2414-4730) |

Componentes do Design System: os já usados nas telas citadas (chips e campos de seleção do painel de filtros, campo travado com selo "Travado", alerta e pop-up de sem permissão), por nome, sem propriedades visuais copiadas.

## Requisitos *(obrigatório)*

### Requisitos funcionais

- **FR-001**: O sistema DEVE aceitar `status=all` nas listagens de propriedades, setores e cargos e na exportação do relatório de setores, devolvendo os registros de todas as situações, inclusive os inativos, com itens, total de itens e total de páginas calculados no servidor.
- **FR-002**: O sistema DEVE manter, sem `status`, o comportamento atual (inativos fora), e aceitar `active` e `inactive` como hoje; qualquer outro valor, ou mais de um valor, DEVE ser recusado por validação (HTTP 400, `VALIDATION_ERROR`, ADR-011).
- **FR-003**: A exportação do relatório de setores DEVE usar os mesmos filtros da listagem de setores, inclusive a situação.
- **FR-004**: O contrato de Usuários DEVE descrever, antes da implementação, uma operação de opções para cada uma das três telas (filtro da lista de usuários, convite e transferência), com permissão, parâmetros, respostas, erros e exemplos, e DEVE declarar que o escopo (ADR-007) e as travas (ADR-030) são aplicados no servidor.
- **FR-005**: Cada operação de opções DEVE devolver o conjunto completo de opções em uma única chamada do cliente, sem exigir que o cliente percorra as páginas de propriedades, setores ou cargos.
- **FR-006**: As opções do convite DEVEM trazer só o que está no alcance do escopo de quem convida e DEVEM indicar quais campos o escopo trava, com o valor travado.
- **FR-007**: As opções da transferência DEVEM trazer só destinos dentro do alcance do escopo de quem transfere, com origem e destino válidos, cargos limitados pela hierarquia de cargos do ADR-030 e sem oferecer atribuição ou remoção do `admin`; sem escopo, qualquer cargo do setor.
- **FR-008**: As opções do filtro da lista de usuários DEVEM trazer só as propriedades ativas, e os setores e cargos delas, dentro do escopo da permissão de leitura do colaborador, na árvore propriedade → setor → cargo já cortada no servidor (DOC-073 q1). A seção 9 da especificação de Usuários, que limita ao escopo só a propriedade, é corrigida.
- **FR-009**: Cada operação de opções DEVE responder HTTP 403 a quem não tem a permissão correspondente (`users.users.read`, `users.invitations.create` e `users.users.transfer`) e DEVE recusar parâmetro desconhecido por validação (ADR-011), sem expor detalhe técnico.
- **FR-010**: O servidor DEVE consultar Estrutura Organizacional por API (ADR-001) para montar as opções, e o cliente NÃO DEVE montá-las com chamadas por item.
- **FR-011**: O aplicativo DEVE, no modo real, obter as opções do filtro, do convite e da transferência por uma única chamada cada, e NÃO DEVE percorrer todas as páginas de uma listagem nas telas do escopo. As telas de detalhe do setor e de inativação de usuário, que hoje também montam dados no cliente, ficam fora desta spec.
- **FR-012**: O aplicativo DEVE enviar `status=all` quando a opção "Todas" estiver escolhida nas listas de Propriedades, Setores e Cargos, e uma situação por vez nas demais opções (DEC-012).
- **FR-013**: O modo de dados simulados DEVE continuar funcionando, com o mesmo formato de resposta do contrato (ADR-021), coberto por testes automatizados.
- **FR-014**: Cada tela do escopo DEVE tratar os estados de carregamento, erro de carregamento das opções, sem permissão e offline conforme as especificações de UX/UI citadas, sem alteração visual. Quando Estrutura Organizacional estiver indisponível ao montar as opções do convite e da transferência, os campos de propriedade, setor e cargo DEVEM ficar bloqueados, o envio DEVE ficar desabilitado, e um alerta, por exemplo "Não foi possível carregar as opções. Tente novamente.", DEVE oferecer "Tentar novamente", mantendo os demais campos preenchidos; o texto final é da UX/UI.
- **FR-015**: O contrato DEVE ser alterado no PR da spec e do plano, antes do PR de implementação, e as operações novas DEVEM entrar com a situação de implementação do contrato coerente com o código (`AJUSTE_APROVADO` até a entrega); a FEAT-USER-008 e a FEAT-USER-012 DEVEM citar as novas operações pelo identificador de operação do contrato.
- **FR-016**: As opções do convite e da transferência DEVEM seguir a regra de avaliação de escopo da TASK-DOC-075 e a avaliação do escopo da TASK-USER-035; esta spec NÃO redefine essa regra e depende dela (ver Premissas).

### Fora do escopo

- Aceitar mais de um `status` no mesmo pedido (status múltiplo) e `status=all` em `listUsers`: a lista de usuários continua com um valor por vez, e "Todos" continua sem os inativos (DOC-057 q3 e DEC-012).
- Juntar "Convite pendente" em uma única requisição: continua com duas requisições juntadas no aplicativo.
- Opção ou selo "Em implantação" na lista de propriedades.
- A avaliação geral do escopo das permissões nos serviços (TASK-USER-035) e a regra definida na TASK-DOC-075.
- Mudar telas, fluxo ou layout; desenhar os frames da transferência; novas opções de filtro.
- Edição de dados de outro usuário e reativação (ADR-034).
- As telas de detalhe do setor e de inativação de usuário, que também montam dados no cliente: ficam para uma spec própria, que define as operações do servidor (FR-011).

### Entidades principais

- **Opções do filtro da lista de usuários**: conjuntos de propriedades, setores e cargos que o colaborador pode usar para filtrar, já limitados ao escopo dele.
- **Opções do convite**: propriedades, setores e cargos oferecidos a quem convida, mais a indicação de quais campos o escopo trava e com qual valor.
- **Opções da transferência**: vínculo atual do usuário e destinos permitidos (propriedade, setor e cargo), mais os campos travados e a restrição de cargos pela hierarquia.
- **Situação do registro nas listas de Estrutura Organizacional**: `all`, `active` ou `inactive`, escolhida uma por vez; sem valor, os inativos ficam de fora.

## Critérios de sucesso *(obrigatório)*

### Resultados mensuráveis

- **SC-001**: Em 100% das consultas das listas de Propriedades, Setores e Cargos com "Todas", o total de itens e de páginas mostrado é igual à quantidade real de registros de todas as situações.
- **SC-002**: Abrir o filtro de usuários, o convite ou a transferência gera uma única chamada de opções por tela, contra uma chamada por propriedade, setor e cargo hoje.
- **SC-003**: Em 100% dos testes com colaboradores de escopo restrito, nenhuma opção fora do alcance (propriedade, setor ou cargo) aparece no convite e na transferência.
- **SC-004**: Em 100% dos testes com escopo `property` e `sector`, os campos que o escopo fixa aparecem travados no convite, o que hoje não acontece no modo real.
- **SC-005**: As opções de uma tela aparecem em até 2 segundos em conexão normal para 95% das aberturas (valor proposto, a confirmar no plano).
- **SC-006**: Cada cenário de aceite desta spec tem ao menos um teste automatizado, ou verificação manual descrita quando for detalhe visual (constituição, princípio VI).

## Premissas

- Quem decide tela, fluxo e layout é a UX/UI; esta spec não altera o desenho aprovado e nenhum frame novo é criado por ela.
- Os nomes e formatos das operações de opções, a representação dos campos travados e o desenho da consulta entre serviços ficam no plano, por serem decisão de "como"; o contrato é alterado no PR da spec e do plano.
- Os textos propostos na especificação de UX/UI de Usuários (estados de carregamento e de erro das opções) valem até a UX decidir diferente.
- A paginação, a ordem alfabética por nome e a permissão de leitura de cada lista já existem e não mudam.
- Dependência: a regra de avaliação de escopo (TASK-DOC-075) e a avaliação do escopo nos serviços (TASK-USER-035) eram dependências bloqueantes das Tasks de origem das opções do convite e da transferência; as histórias 2 e 4 só podem ser implementadas depois delas. A história 1 não depende delas.
- Depende do Serviço de Estrutura Organizacional (propriedades, setores e cargos) e da Auth API para as permissões e o escopo, conforme os ADR-007, ADR-030 e ADR-031.
- Enquanto uma operação de opções não existir no serviço, o aplicativo usa os mocks gerados do contrato (ADR-021).
- O alvo de tempo do SC-005 é uma expectativa padrão de aplicativo móvel, sem requisito formal no acervo.
