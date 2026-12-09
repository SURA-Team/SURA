# Especificação da funcionalidade: Responsáveis de propriedade e de setor

**Branch da spec**: `docs/SPEC-013-responsaveis-de-propriedade-e-setor`

**Tarefa no Suricato**: SPEC-013

**Criada em**: 2026-11-23

**Entrada**: descrição de quem pediu: "Responsáveis de propriedade e de setor. Use como base as Tasks TASK-DOC-083 (docs/09-tasks/) e as decisões já registradas no acervo. Descreva só o que ainda falta fazer, sem repetir o que já está entregue."

## Referências do acervo

Decisão do Tech Lead de 2026-10-28 (registrada na [TASK-DOC-083](../../docs/09-tasks/documentacao/task-doc-083-definir-os-responsaveis-de-propriedade-e-de-setor.md)): uma propriedade pode ter vários responsáveis, e o setor tem responsáveis próprios.

- [Regras de negócio de Estrutura Organizacional](../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md): `RN-ORG-31` a `RN-ORG-40` (responsáveis da propriedade, com principal e adicionais), `RN-ORG-41` a `RN-ORG-54` (responsáveis do setor na propriedade), `RN-ORG-21` (inativação da propriedade), `RN-ORG-111` e `RN-USER-85` (inativação de usuário e último responsável).
- [FEAT-ORG-001 — Cadastro e manutenção de propriedades](../../docs/03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md) e [FEAT-ORG-002](../../docs/03-modulos/estrutura-organizacional/features/feat-org-002-vinculo-de-setores-a-propriedade.md).
- [Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml): hoje a propriedade tem um único responsável (`managerId` em `PropertyInput`, `PropertyUpdateInput`, `PropertyActivateInput` e `Property`, e `managerName` na leitura); `listPropertyManagers` busca candidatos; `reference.manager` de `getPropertySector` traz o responsável único (desenho provisório que aguarda esta spec).
- [Contrato OpenAPI de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml): `listPropertyManagerCandidates`, `lookupUsersByIds` e o bloqueio `USER_IS_LAST_PROPERTY_MANAGER`.
- [Matriz de Permissões — Estrutura Organizacional](../../docs/03-modulos/estrutura-organizacional/matriz-de-permissoes.md) e [ADR-036](../../docs/02-arquitetura/adrs/ADR-036-permissoes-dos-responsaveis-do-setor-na-propriedade.md).
- [Especificação de UX/UI de Estrutura Organizacional](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), seções 5.2, 5.3, 5.4, 5.7 e 5.8.

### Já entregue (não faz parte desta spec)

- Responsáveis do setor em cada propriedade, em hotel e em sede: consulta e troca (`getPropertySector`, `getPropertySectorManagers`, `replacePropertySectorManagers`), permissão `structures.propertySectorManagers.update`, limite de 0 a 5, principal, só colaboradores do setor na propriedade, e encerramento na transferência ou inativação (`RN-ORG-41` a `RN-ORG-54`, DOC-068, ADR-036, TASK-DOC-068). A edição desses responsáveis tem tela própria (PROP 05.1).
- Responsável único obrigatório na criação e na reativação da propriedade, e a busca de candidatos (TASK-DOC-047, TASK-ORG-020, TASK-ORG-056).
- O acesso por pastas em Arquivos (TASK-DOC-082) e os escopos das permissões (TASK-DOC-081) ficam fora desta spec; eles só consomem quem são os responsáveis.

### O que ainda falta (o que esta spec descreve)

As regras (`RN-ORG-33` a `RN-ORG-39`) já preveem vários responsáveis por propriedade, com um principal, mas o contrato, as telas e o comportamento ainda tratam um único responsável. Falta levar os vários responsáveis da propriedade ao contrato, às telas e às integrações que leem "o responsável".

## Clarifications

### Session 2026-11-25

- Q: Existe um número máximo de responsáveis por propriedade e, se existe, qual é? → A: Até 5 responsáveis por propriedade, igual ao limite do setor (`RN-ORG-42`).
- Q: Quando o usuário é transferido da propriedade X para a propriedade Y, o que acontece automaticamente com a responsabilidade dele pela propriedade X? → A: Vai junto com ele: deixa de ser responsável por X e passa a ser responsável por Y. O desligamento continua sendo a inativação do usuário (`RN-ORG-111`). O caso de quem responde por várias propriedades está na pergunta seguinte.
- Q: Quando o usuário transferido responde por mais de uma propriedade, quais responsabilidades acabam e quais continuam? → A: Só a responsabilidade pela propriedade de origem passa para a de destino; as demais continuam. Exemplo: o gerente regional, que responde como adicional por vários hotéis sem trabalhar em nenhum (`RN-ORG-51`), mantém os hotéis quando é transferido.
- Q: Quando o usuário inativado ou transferido é o responsável principal da propriedade e ela ainda tem outros responsáveis, quem escolhe o novo principal, e em que momento? → A: Quem inativa ou transfere escolhe o novo principal no mesmo fluxo, entre os responsáveis que ficam.
- Q: Quando o responsável é transferido para a propriedade Y e Y já tem 5 responsáveis, o que acontece? → A: A transferência é concluída: a responsabilidade pela propriedade de origem é encerrada, o usuário não vira responsável por Y, e a resposta avisa quem transferiu.

## Telas e estados

Frames do Figma (arquivo WIREFRAME, página REVIEW TELAS): [PROP 02.3 · Cadastrar — Contato](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-7970), [PROP 03 · Detalhes](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-7494), [PROP 04.3 · Editar — Contato](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-7908) e, como modelo de lista com principal já proposto para o setor, [PROP 05 · Setor — Detalhes](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-8049) e a edição PROP 05.1. Os frames de propriedade mostram **um único** responsável, e o pop-up de reativação ainda não foi desenhado: a tela com vários responsáveis e principal precisa ser desenhada pela UX/UI (seção 11 da especificação de UX/UI). Componentes do Design System: `Dropdown` (escolha do responsável), `Avatar`, `Badge & Chip` (indicação de "Principal"), `Text Button` ("Adicionar responsável", "Remover") e `Button`.

| Tela | Comportamento novo | Estados que se aplicam |
| --- | --- | --- |
| Cadastro de propriedade (etapa Contato) | O campo "Responsável" passa a aceitar um ou mais responsáveis, com um principal | inicial, preenchido, erro de validação, enviando, sucesso, indisponível (Serviço de Usuários), sem permissão |
| Detalhe da propriedade (Informações cadastrais) | Mostra todos os responsáveis, com o principal em destaque | carregando, preenchido, erro de carregamento, indisponível (nome do responsável ausente sem impedir a tela) |
| Edição de propriedade (etapa Contato) | Adicionar e remover responsáveis e trocar o principal | preenchido, erro de validação, enviando, alteração salva, conflito de edição, confirmação, sem permissão |
| Reativação de propriedade (pop-up) | Escolher um ou mais responsáveis | inicial, erro de validação, enviando, sucesso, indisponível |
| Lista de propriedades | Mostra o responsável principal no card | carregando, vazio, preenchido, erro |
| Inativação e transferência de usuário (Usuários): [USR 06 · Inativar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-18913), [USR 06.3 · Inativar — Bloqueio pelo último responsável](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-21001) e [PROP 09.1 · Transferir — Confirmação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-10332) | Quando o usuário é o principal de uma propriedade com outros responsáveis, pede o novo principal de cada propriedade afetada. Os frames existentes mostram a inativação, o bloqueio pelo último responsável e a confirmação da transferência; o passo da escolha do novo principal ainda não foi desenhado e depende de pedido à UX/UI | inicial, erro de validação, enviando, sucesso, indisponível, sem permissão |

O estado "offline" segue o que a especificação de UX/UI de Estrutura Organizacional já define para as telas do módulo; a escolha de responsáveis exige conexão.

## Cenários de usuário e testes *(obrigatório)*

### História de usuário 1 - Cadastrar e consultar uma propriedade com vários responsáveis (Prioridade: P1)

O colaborador com permissão de cadastro informa um ou mais responsáveis ao cadastrar a propriedade, marca qual é o principal e, depois, consulta o detalhe e a lista vendo todos eles.

**Por que esta prioridade**: é o que a decisão do Tech Lead de 2026-10-28 pede e o que o contrato ainda não permite.

**Teste independente**: cadastrar uma propriedade com dois responsáveis e conferir o detalhe e a lista.

**Cenários de aceite**:

1. **Dado** um colaborador com a permissão de cadastro, **quando** cadastra a propriedade com dois responsáveis elegíveis e um deles principal, **então** a propriedade é criada e o detalhe mostra os dois, com o principal em destaque (`RN-ORG-33` e `RN-ORG-34`).
2. **Dado** o cadastro com um único responsável, **quando** é concluído, **então** ele é o principal automaticamente (`RN-ORG-35`).
3. **Dado** o cadastro com dois ou mais responsáveis e nenhum principal, ou com mais de um principal, **quando** é enviado, **então** é recusado com `VALIDATION_ERROR` no campo dos responsáveis, e nada é gravado.
4. **Dado** um responsável que não é candidato (inativo ou sem a permissão que marca quem pode ser responsável) ou repetido, **quando** o cadastro é enviado, **então** é recusado com `VALIDATION_ERROR`, sem expor o valor.
5. **Dado** o Serviço de Usuários indisponível, **quando** o cadastro é enviado, **então** a resposta é `SERVICE_UNAVAILABLE` e nada é gravado.

---

### História de usuário 2 - Manter os responsáveis da propriedade (Prioridade: P1)

O colaborador com permissão de edição adiciona ou remove responsáveis e troca o principal.

**Por que esta prioridade**: sem isso a propriedade não acompanha as mudanças de quem responde por ela.

**Teste independente**: editar uma propriedade com dois responsáveis, trocar o principal e remover o antigo.

**Cenários de aceite**:

1. **Dado** uma propriedade com um responsável, **quando** outro é adicionado, **então** o primeiro continua principal e o novo é adicional (`RN-ORG-36`).
2. **Dado** dois responsáveis, **quando** o colaborador marca o adicional como principal, **então** o anterior pode ficar como adicional (`RN-ORG-37`).
3. **Dado** a remoção do principal com outros responsáveis restantes e nenhum novo principal indicado, **quando** salva, **então** é recusado, e o servidor não promove ninguém por conta própria (`RN-ORG-38`).
4. **Dado** a remoção do último responsável de uma propriedade ativa, **quando** salva, **então** é recusado (`RN-ORG-31` e `RN-ORG-39`).
5. **Dado** a edição aberta com versão desatualizada, **quando** salva, **então** a tela mostra o conflito de edição e nada é gravado.
6. **Dado** um colaborador sem a permissão de edição, **quando** tenta alterar os responsáveis, **então** a ação não é oferecida e, se enviada, é recusada com `FORBIDDEN`.
7. **Dado** uma propriedade com 5 responsáveis, **quando** o colaborador tenta adicionar o sexto, **então** a tela não oferece a adição e, se enviada, é recusada com `VALIDATION_ERROR`, e nada é gravado (FR-011).

---

### História de usuário 3 - Reativar a propriedade com responsáveis (Prioridade: P2)

Ao reativar uma propriedade inativa, o colaborador escolhe ao menos um responsável, com o principal; os anteriores não voltam sozinhos (`RN-ORG-21` e `RN-ORG-40`).

**Por que esta prioridade**: hoje a reativação pede um único `managerId`, e precisa ficar coerente com o cadastro.

**Teste independente**: reativar uma propriedade inativa escolhendo dois responsáveis.

**Cenários de aceite**:

1. **Dado** uma propriedade inativa, **quando** é reativada com um ou mais responsáveis elegíveis e um principal, **então** volta a Ativa com eles.
2. **Dado** a reativação sem responsável, ou com responsável que não é candidato, **quando** é enviada, **então** é recusada com `VALIDATION_ERROR` e a propriedade continua inativa.
3. **Dado** uma propriedade ativa, **quando** a reativação é pedida, **então** a resposta é `PROPERTY_NOT_INACTIVE`.

---

### História de usuário 4 - Quem lê "o responsável" continua funcionando (Prioridade: P2)

Quem hoje lê o responsável único passa a ler o principal da propriedade: a referência organizacional do setor na propriedade (`reference.manager`) e o gestor derivado do Serviço de Usuários (`RN-ORG-118`). O responsável do setor continua como está no contrato (ADR-036), e as duas responsabilidades não se confundem.

**Por que esta prioridade**: evita quebrar quem já consome o contrato e mantém o que a TASK-DOC-068 definiu.

**Teste independente**: consultar a referência organizacional e o gestor derivado numa propriedade com dois responsáveis.

**Cenários de aceite**:

1. **Dado** uma propriedade com vários responsáveis e um setor sem responsável próprio, **quando** o setor na propriedade é consultado, **então** a referência organizacional é o responsável principal da propriedade (`RN-ORG-46`).
2. **Dado** um responsável de setor em uma propriedade, **quando** é consultada a responsabilidade dele, **então** não se confunde com ser responsável da propriedade (`RN-ORG-52` e `RN-ORG-53`).
3. **Dado** um colaborador de uma propriedade com vários responsáveis, **quando** o gestor dele é derivado da estrutura (`RN-ORG-118`), **então** o gestor é o responsável principal da propriedade.

---

### História de usuário 5 - Transferir e inativar quem é responsável da propriedade (Prioridade: P2)

A inativação e a transferência de usuário passam a tratar o responsável que é um entre vários, inclusive o principal: a responsabilidade pela propriedade de origem acompanha quem é transferido, quem é o único responsável não sai sem substituto e o principal que sai deixa um sucessor escolhido no mesmo fluxo (FR-010 e FR-012 a FR-014).

**Por que esta prioridade**: sem isso, a transferência ou a inativação de um responsável deixaria a propriedade com o responsável errado, sem principal ou sem responsável.

**Teste independente**: inativar um usuário que seja um de dois responsáveis e transferir o principal de uma propriedade escolhendo o novo principal.

**Cenários de aceite**:

1. **Dado** uma propriedade com dois responsáveis, **quando** um deles é inativado, **então** a inativação segue e a responsabilidade dele é encerrada (`RN-ORG-111`); se era o último, é bloqueada com `USER_IS_LAST_PROPERTY_MANAGER` (`RN-USER-85`).
2. **Dado** um responsável adicional da propriedade X, **quando** é transferido para a propriedade Y, **então** deixa de ser responsável por X, com o histórico preservado, e passa a ser responsável adicional por Y (FR-012).
3. **Dado** o único responsável da propriedade X, **quando** a transferência dele para Y é pedida, **então** é bloqueada com `USER_IS_LAST_PROPERTY_MANAGER` até outro responsável ser definido para X, e nada é gravado (FR-012).
4. **Dado** um usuário com vínculo oficial na sede que responde como adicional pelos hotéis A e B, **quando** é transferido, **então** continua responsável por A e B (FR-014).
5. **Dado** o principal da propriedade X, com outro responsável restante, **quando** é inativado ou transferido e quem faz a operação escolhe o novo principal entre os que ficam, **então** a operação é concluída e X passa a ter o novo principal (FR-013).
6. **Dado** o mesmo caso, **quando** a operação é enviada sem o novo principal, **então** é recusada com `USER_IS_PRIMARY_PROPERTY_MANAGER`, a resposta indica as propriedades e os responsáveis que ficam, e nada é gravado (FR-013 e `RN-ORG-38`).
7. **Dado** um responsável adicional da propriedade X e a propriedade Y com 5 responsáveis, **quando** ele é transferido para Y, **então** a transferência é concluída, ele deixa de ser responsável por X, não vira responsável por Y, e a resposta avisa quem transferiu (FR-012).
8. **Dado** o mesmo caso, **quando** o novo principal informado não está entre os responsáveis que ficam, **então** é recusada com `VALIDATION_ERROR` e nada é gravado (FR-013).

### Casos de borda

- Propriedade inativa não tem responsáveis (`RN-ORG-40`); a leitura não traz a lista.
- Responsável cujo nome não vem do Serviço de Usuários: a tela mostra a propriedade sem o nome, sem impedir a resposta.
- Usuário escolhido duas vezes na mesma lista: recusado como repetido.
- Propriedades já gravadas com um único responsável: o responsável atual passa a ser o principal, sem perda de histórico.
- A troca de responsáveis fica no histórico da propriedade, separado da auditoria.
- Transferência para uma propriedade que já tem 5 responsáveis: a transferência segue, sem criar a responsabilidade no destino, com aviso a quem transferiu (FR-012).
- Gerente regional, com vínculo oficial fora dos hotéis pelos quais responde: a transferência dele não altera esses hotéis (FR-014).

## Requisitos *(obrigatório)*

### Requisitos funcionais

- **FR-001**: O sistema DEVE permitir que uma propriedade ativa tenha um ou mais responsáveis ativos, com exatamente um principal (`RN-ORG-31` a `RN-ORG-35`).
- **FR-002**: O sistema DEVE aceitar os responsáveis, com o principal, no cadastro, na edição e na reativação da propriedade, e recusar com `VALIDATION_ERROR`, sem expor o valor, lista repetida, sem principal quando há dois ou mais, com mais de um principal, ou com quem não é candidato.
- **FR-003**: O sistema DEVE exigir a escolha explícita de um novo principal quando o principal é retirado e sobram outros, sem promoção automática (`RN-ORG-38`).
- **FR-004**: O sistema DEVE impedir que uma propriedade ativa fique sem responsável ativo, exceto na inativação da propriedade (`RN-ORG-39` e `RN-ORG-40`).
- **FR-005**: O sistema DEVE mostrar todos os responsáveis, com o principal em destaque, no detalhe da propriedade, e o principal na lista.
- **FR-006**: O contrato oficial de Estrutura Organizacional DEVE passar de responsável único (`managerId`, `managerName` e `reference.manager`) a uma lista de responsáveis com indicação de principal, de forma que o aplicativo já publicado continue funcionando (princípio II da constituição). A forma da transição é decisão do plano; remover ou mudar campo que outro serviço usa exige ADR.
- **FR-007**: O sistema DEVE manter a escolha de candidatos por `listPropertyManagerCandidates` do Serviço de Usuários, sem replicar usuários no banco de Estrutura Organizacional.
- **FR-008**: O sistema DEVE manter sem mudança o contrato e as regras do responsável do setor na propriedade (consulta, troca, permissão `structures.propertySectorManagers.update`, limite de 5, principal e encerramento; `RN-ORG-41` a `RN-ORG-54` e ADR-036), que esta spec só usa para a referência organizacional (`RN-ORG-46`) e para separar as duas responsabilidades (`RN-ORG-52` e `RN-ORG-53`). A implementação desse responsável é da SPEC-009. O acesso às pastas em Arquivos (na sede, o responsável da propriedade não acessa as pastas dos setores; no hotel, quem responde pelas pastas é o responsável da propriedade; decisão de 2026-10-28) é da TASK-DOC-082, que lê os responsáveis definidos aqui.
- **FR-009**: O sistema DEVE registrar no histórico da propriedade a troca de responsáveis, com quem fez e quando, e na auditoria os eventos que a regra do módulo manda auditar. O registro no histórico é entregue pela SPEC-012, que cria o histórico da propriedade, por decisão do Tech Lead de 2026-12-06; esta spec entrega o registro na auditoria.
- **FR-010**: O sistema DEVE aplicar `RN-ORG-111` e `RN-USER-85` à inativação de usuário que é um entre vários responsáveis: encerra a responsabilidade dele e só bloqueia se for o último.
- **FR-011**: O sistema DEVE limitar a 5 o número de responsáveis ativos por propriedade, igual ao limite do setor (`RN-ORG-42`), e recusar com `VALIDATION_ERROR` no campo dos responsáveis o cadastro, a edição ou a reativação com mais de 5.
- **FR-012**: Quando um responsável da propriedade de origem (X) é transferido para outra propriedade (Y), o sistema DEVE, na mesma operação, encerrar a responsabilidade dele por X, com preservação do histórico, e torná-lo responsável adicional por Y (`RN-ORG-36`). Se Y já tem 5 responsáveis (FR-011), a transferência é concluída sem torná-lo responsável por Y, e a resposta avisa quem transferiu. Se ele era o único responsável de X, a transferência DEVE ser bloqueada até outro responsável ser definido para X (`RN-ORG-39`, no mesmo sentido de `RN-USER-85`). O desligamento é a inativação do usuário e encerra a responsabilidade (`RN-ORG-111`).
- **FR-014**: Na transferência, o sistema DEVE alterar só a responsabilidade pela propriedade de origem (a do vínculo oficial anterior); as responsabilidades por outras propriedades continuam sem mudança (`RN-ORG-50` e `RN-ORG-51`). Se o usuário não respondia pela propriedade de origem, a transferência não altera nenhum responsável de propriedade.
- **FR-013**: Quando o usuário inativado ou transferido é o principal de uma propriedade e sobram outros responsáveis, o sistema DEVE exigir que quem inativa ou transfere escolha, no mesmo fluxo, o novo principal entre os responsáveis que ficam, para cada propriedade afetada. Sem essa escolha, a operação é recusada com `USER_IS_PRIMARY_PROPERTY_MANAGER`, indicando as propriedades e os responsáveis que ficam; com um principal que não está entre os que ficam, é recusada com `VALIDATION_ERROR`. Nos dois casos, nada é gravado, e o servidor não promove ninguém por conta própria (`RN-ORG-34` e `RN-ORG-38`). Para a escolha, basta a permissão da própria operação (ADR-040).

### Entidades principais

- **Responsável da propriedade**: usuário ativo, elegível, ligado a uma propriedade ativa, com a marca de principal ou adicional; os dados do usuário pertencem ao Serviço de Usuários.
- **Responsável do setor na propriedade**: já existente (`RN-ORG-41` a `RN-ORG-54`); aparece aqui só para a referência organizacional e para a separação entre as duas responsabilidades.
- **Histórico da propriedade**: registra a troca de responsáveis.

## Critérios de sucesso *(obrigatório)*

### Resultados mensuráveis

- **SC-001**: Uma propriedade pode ser cadastrada, editada e reativada com mais de um responsável, e 100% dos cenários de aceite das histórias 1 a 3 passam em teste automatizado.
- **SC-002**: Em 100% das tentativas de deixar uma propriedade ativa sem responsável, ou sem principal, a operação é recusada e nada é gravado.
- **SC-003**: Depois da mudança, nenhuma resposta do contrato de Estrutura Organizacional traz o responsável só como campo único, e o aplicativo publicado continua funcionando durante a transição.
- **SC-004**: O colaborador troca o principal e mantém o antigo como adicional em uma única edição, sem passos extras.
- **SC-005**: O contrato do responsável do setor na propriedade (`getPropertySector`, `getPropertySectorManagers` e `replacePropertySectorManagers`) e a permissão `structures.propertySectorManagers.update` não mudam, exceto pela referência organizacional, que passa a ser o principal da propriedade (`RN-ORG-46`); e as duas responsabilidades não se confundem (cenário 2 da história 4).

## Premissas

- Quem pode ser responsável da propriedade continua sendo o usuário ativo com a permissão `structures.properties.manage` (`listPropertyManagerCandidates`).
- O responsável do setor, já entregue, não muda; a spec só garante que as duas responsabilidades convivem.
- As telas de propriedade com vários responsáveis ainda não foram desenhadas; o desenho segue o modelo de lista com principal destacado proposto para o setor (PROP 05.1) até a UX/UI decidir.
- A implementação no `org-api`, no `users-api` e no aplicativo vem depois do plano e das tarefas, na mesma branch e no mesmo PR (ADR-039, item 3).
- Dependem desta spec: TASK-DOC-082 (acesso por pastas em Arquivos) e TASK-DOC-084 (consulta de usuário por identificador, que já aceita vários identificadores por chamada).
