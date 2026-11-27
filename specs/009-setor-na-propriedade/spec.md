# Especificação da funcionalidade: Setor dentro da propriedade

**Branch da spec**: `docs/SPEC-009-setor-na-propriedade`

**Tarefa no Suricato**: SPEC-009 — Setor dentro da propriedade (chave provisória `SPEC-NNN`, enquanto o Suricato não der chave à tarefa criada à mão)

**Criada em**: 2026-11-23

**Entrada**: descrição de quem pediu: "Setor dentro da propriedade. Use como base as Tasks TASK-ORG-035, TASK-ORG-063, TASK-ORG-066 (docs/09-tasks/), a referência FEAT-ORG-002 e as decisões já registradas no acervo. Descreva só o que ainda falta fazer, sem repetir o que já está entregue."

## Referências do acervo

O comportamento decidido já está no acervo e **não é repetido aqui**. Esta spec descreve só o que falta entregar: a implementação das operações no serviço de Estrutura Organizacional, a alteração do contrato de Usuários que elas exigem (FR-011) e as três telas no aplicativo, hoje em mock.

- [FEAT-ORG-002 — Vínculo de setores ao tipo de propriedade](../../docs/03-modulos/estrutura-organizacional/features/feat-org-002-vinculo-de-setores-a-propriedade.md), fluxo principal, passo 6, e seção "Pendências" (decisão DOC-068 do Suricato, do Tech Lead).
- [ADR-017 — Presença multivalorada e vínculo atômico de setores](../../docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md): os setores da propriedade vêm do tipo dela; por isso não existe "Inativar setor nesta propriedade".
- [ADR-036 — Permissões dos responsáveis do setor na propriedade](../../docs/02-arquitetura/adrs/ADR-036-permissoes-dos-responsaveis-do-setor-na-propriedade.md): `structures.propertySectorManagers.update` e a perda da responsabilidade ao sair do setor.
- [ADR-029 — Histórico funcional separado da auditoria](../../docs/02-arquitetura/adrs/ADR-029-historico-funcional-separado-da-auditoria.md) e [ADR-008 — Retenção e integridade da auditoria](../../docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md).
- Regras: `RN-ORG-38`, `RN-ORG-41` a `RN-ORG-51`, `RN-ORG-111`, `RN-ORG-164` e `RN-ORG-171` ([Regras de negócio de Estrutura Organizacional](../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md)).
- Contrato oficial já descrito, com `x-sura-status: APROVADO_NAO_IMPLEMENTADO`: `getPropertySector`, `getPropertySectorManagers`, `replacePropertySectorManagers`, `listPropertySectorHistory`, `exportPropertySectorHistory` e o filtro `sectorId` de `listPropertyLinkedUsers` ([Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml)).
- [Especificação de UX/UI — Estrutura Organizacional](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), seção 5.7, e mensagens da seção 4.6.
- Tasks substituídas por esta spec (ADR-039): [TASK-ORG-035](../../docs/09-tasks/frontend/task-org-035-atualizar-o-setor-na-propriedade.md), [TASK-ORG-063](../../docs/09-tasks/backend/task-org-063-setor-na-propriedade.md) e [TASK-ORG-066](../../docs/09-tasks/frontend/task-org-066-integrar-o-setor-na-propriedade-com-a-api.md).

**Telas (Figma, arquivo WIREFRAME, página REVIEW TELAS, seção PROPRIEDADES → Mobile):**

- [PROP 05 · Setor — Detalhes](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-8049)
- [PROP 05.1 · Setor — Editar — Responsável](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-8145)
- [PROP 05.2 · Setor — Histórico — Versão A](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-8649)

Componentes do Design System: os mesmos das telas de propriedades já entregues (TASK-ORG-012), citados pelo nome nos frames. O Figma só tem os três frames acima; os demais estados estão listados em "Estados de cada tela" e a UX/UI os desenha antes da implementação, seguindo o padrão das telas de propriedades.

## O que já existe e fica fora desta spec

- Os setores do tipo de propriedade e a edição da lista em Vínculos → Propriedades (FEAT-ORG-002, `replacePropertyTypeSectors`).
- O contrato, as regras e as permissões acima, já aprovados no acervo.
- As telas de propriedades, em mock (TASK-ORG-012).

**Fora do escopo**: "Inativar setor nesta propriedade" e "Exportar dados" do setor (não existem, decisão DOC-068 q11, q13 e q15); alterar os setores de uma única propriedade; novos perfis de permissão.

## Clarificações

### Sessão 2026-11-27

- Q: A alteração do contrato de Usuários (filtro por setor, contagem de convites pendentes por setor e propriedade, aviso de inativação e transferência) entra nesta spec ou numa spec própria que a antecede? → A: Entra nesta spec, no PR da spec e do plano, antes do código; as SPEC-010 e SPEC-018 esperam o merge dela para usar esse contrato.
- Q: A UX/UI aprova as propostas da seção 5.7 (principal destacado com "Tornar principal"; busca por nome entre os colaboradores do setor; 5 colaboradores no detalhe e "Ver todos" com 20 por página)? → A: Aprova as três primeiras (principal destacado, busca por nome e 5 no detalhe), e "Ver todos" segue o passo de 10 por página das outras listas, em vez de 20.
- Q: No detalhe da propriedade, o que acontece ao tocar num setor e ao tocar no chip "+n setores"? → A: Tocar num setor abre o PROP 05; "+n setores" mostra os demais setores na própria tela do detalhe, sem tela nova. Os estados que faltam nos frames seguem o padrão das telas de propriedades e a UX/UI os desenha antes da implementação.

## Cenários de usuário e testes

### História de usuário 1 - Ver o setor dentro da propriedade (Prioridade: P1)

O colaborador abre uma propriedade, toca num setor e vê o "Detalhes do setor" com dados reais: situação, responsáveis específicos, colaboradores e cargos.

**Por que esta prioridade**: é a base das outras duas telas e a primeira ligação do aplicativo com a API real neste fluxo.

**Teste independente**: com a propriedade e o setor existentes, abrir o detalhe no modo API e conferir os dados contra o que o serviço devolve, sem usar o mock.

**Cenários de aceite**:

1. **Dado** um setor do tipo da propriedade com colaboradores, **quando** o colaborador com `structures.properties.read` abre o detalhe, **então** vê a situação "Com colaboradores", os responsáveis específicos (com o principal), os colaboradores (foto, nome e cargo abaixo do nome) e os cargos do setor (`RN-ORG-164`).
2. **Dado** um setor sem responsável específico, **quando** abre o detalhe, **então** a tela indica que vale o responsável da propriedade (`RN-ORG-46` e `RN-ORG-48`).
3. **Dado** mais colaboradores do que cabem no detalhe, **quando** toca em "Ver todos", **então** vê a lista completa paginada dos colaboradores do setor naquela propriedade.
4. **Dado** um setor que não é do tipo da propriedade ou que não existe, **quando** o detalhe é pedido, **então** o colaborador vê a mensagem de setor ou propriedade não encontrados, e nada é exibido.
5. **Dado** um colaborador sem `structures.properties.read` para aquela propriedade, **quando** tenta abrir o detalhe, **então** é recusado (HTTP 403, ADR-019) e vê a tela de sem permissão.
6. **Dado** o detalhe da propriedade com setores em chips, **quando** o colaborador toca num setor, **então** abre o detalhe do setor (PROP 05); **e** ao tocar em "+n setores", os demais setores aparecem na própria tela do detalhe, também em chips que abrem o PROP 05, sem tela nova.

---

### História de usuário 2 - Trocar os responsáveis do setor na propriedade (Prioridade: P1)

Quem tem `structures.propertySectorManagers.update` abre "Editar responsável" (PROP 05.1), define de 0 a 5 responsáveis específicos entre os colaboradores do setor naquela propriedade, marca o principal e salva.

**Por que esta prioridade**: é a única ação de alteração do setor na propriedade e a razão de a tela existir.

**Teste independente**: trocar a lista de responsáveis e reabrir o detalhe, que mostra a nova lista; o histórico do setor registra a troca.

**Cenários de aceite**:

1. **Dado** um setor com colaboradores, **quando** o colaborador autorizado escolhe até 5 responsáveis, define o principal e salva, **então** o detalhe passa a mostrar a nova lista e a troca fica no histórico do setor na propriedade (`managersChanged`) e na auditoria (ADR-008).
2. **Dado** a lista de responsáveis com um único nome, **quando** salva, **então** esse responsável é o principal (`RN-ORG-44`).
3. **Dado** que o principal foi removido e restam outros, **quando** tenta salvar, **então** a tela exige escolher o novo principal antes (`RN-ORG-38` e `RN-ORG-47`).
4. **Dado** a lista vazia, **quando** salva, **então** o setor passa a valer o responsável da propriedade (`RN-ORG-46`).
5. **Dado** mais de 5 responsáveis, **ou** a mesma pessoa repetida, **ou** alguém que não é colaborador do setor naquela propriedade, **quando** envia, **então** nada é alterado, e a tela mostra o erro de validação (HTTP 400, ADR-011).
6. **Dado** que a lista foi alterada por outra pessoa durante a edição, **quando** salva, **então** a alteração é recusada (HTTP 412), a tela avisa e oferece recarregar.
7. **Dado** um colaborador com `structures.properties.read`, mas sem `structures.propertySectorManagers.update`, **quando** abre o detalhe, **então** não vê a ação de editar responsável, e o serviço recusa a troca (HTTP 403).
8. **Dado** uma propriedade inativa, **quando** a troca é enviada, **então** é recusada com `PROPERTY_ALREADY_INACTIVE`, e a tela informa o motivo.
9. **Dado** um responsável específico que é transferido para fora do setor ou da propriedade, **quando** a transferência é concluída, **então** a responsabilidade dele é encerrada, e a troca aparece no histórico (ADR-036, item 4).

---

### História de usuário 3 - Consultar e exportar o histórico do setor na propriedade (Prioridade: P2)

Quem tem `structures.history.read` abre o histórico (PROP 05.2), filtra por período e por tipo de ação e exporta o resultado em CSV.

**Por que esta prioridade**: dá rastreabilidade às trocas de responsáveis, mas o detalhe e a troca funcionam sem ela.

**Teste independente**: depois de uma troca de responsáveis, abrir o histórico, filtrar e baixar o CSV com os mesmos filtros.

**Cenários de aceite**:

1. **Dado** alterações e trocas de responsáveis do setor naquela propriedade, **quando** abre o histórico, **então** vê a lista em ordem do mais recente, no mesmo formato do histórico da propriedade (seção 4.6 da especificação de UX/UI).
2. **Dado** filtros de período e de ação, **quando** os aplica, **então** a lista mostra só o que corresponde.
3. **Dado** o histórico filtrado, **quando** toca em exportar, **então** recebe um CSV com as colunas do contrato e os mesmos filtros, sem paginação.
4. **Dado** um histórico sem registros, **quando** abre, **então** vê o estado vazio.
5. **Dado** um colaborador sem `structures.history.read`, **quando** tenta abrir o histórico, **então** a ação não aparece, e o serviço recusa (HTTP 403).

---

### Casos de borda

- Setor sem colaboradores na propriedade: o selo "Com colaboradores" não aparece (`withoutCollaborators`) e, no detalhe da propriedade, o setor fica oculto até alguém ser transferido ou convidado para ele (DOC-068 q5 e q13).
- Convite pendente no setor naquela propriedade conta para a situação "Com colaboradores" (q13); depende da contagem de convites pendentes que esta spec acrescenta ao contrato de Usuários (FR-011).
- Propriedade inativa: sem responsáveis (`RN-ORG-21`); a troca é recusada.
- Setor retirado do tipo de propriedade ou inativado durante a edição: o serviço responde setor não encontrado, e a tela volta ao detalhe da propriedade com a mensagem.
- Serviço de Usuários indisponível ao conferir colaboradores ou nomes: a tela mostra o erro de serviço indisponível (HTTP 503) e nada é gravado.
- Responsável que é inativado: perde a responsabilidade (`RN-ORG-111`).
- Sem conexão: o aplicativo mostra o estado offline, sem permitir salvar.

## Estados de cada tela

Para cada tela, os estados que se aplicam (constituição, princípio VII). Os frames só desenham o estado preenchido; os demais seguem o padrão das telas de propriedades e as mensagens da seção 4.6 da especificação de UX/UI, com os textos validados pela UX/UI antes da implementação.

| Tela | Estados |
| --- | --- |
| PROP 05 · Detalhes | carregamento, preenchido, sem responsável específico (vale o da propriedade), sem colaboradores na lista, erro de carregamento, setor ou propriedade não encontrados, sem permissão, indisponível (503), offline |
| PROP 05.1 · Editar responsável | inicial (lista atual), edição, validação (limite de 5, principal obrigatório, pessoa fora do setor), confirmação de descarte, salvando, sucesso, conflito de edição (412), erro, sem permissão, indisponível, offline |
| PROP 05.2 · Histórico | carregamento, preenchido, vazio, sem resultados do filtro, erro, exportando, exportação concluída, erro na exportação, sem permissão, offline |

## Requisitos

### Requisitos funcionais

- **FR-001**: O sistema DEVE devolver o detalhe do setor numa propriedade (situação, responsáveis específicos com o principal, indicação de que vale o da propriedade, quantidade de colaboradores ativos e cargos) a quem tem `structures.properties.read`, conforme o contrato.
- **FR-002**: O sistema DEVE listar os colaboradores do setor numa propriedade, paginados, pelo filtro `sectorId` de `listPropertyLinkedUsers`, com total igual à contagem de colaboradores do detalhe.
- **FR-003**: O sistema DEVE permitir consultar e substituir a lista de responsáveis específicos (de 0 a 5, com um principal quando houver algum), com `If-Match`, só a quem tem `structures.propertySectorManagers.update`, e só com colaboradores do setor naquela propriedade.
- **FR-004**: O sistema DEVE encerrar a responsabilidade específica de quem deixa o setor ou a propriedade ou é inativado (ADR-036, `RN-ORG-111`).
- **FR-005**: O sistema DEVE registrar na auditoria (ADR-008) e no histórico do setor na propriedade (ADR-029) cada troca de responsáveis.
- **FR-006**: O sistema DEVE listar o histórico do setor na propriedade, com filtros de período e de ação, e exportá-lo em CSV com os mesmos filtros, a quem tem `structures.history.read`.
- **FR-007**: O sistema DEVE responder 404 a propriedade ou setor inexistente, ou setor que não é do tipo da propriedade, e 403 a quem não tem a permissão, conforme o contrato e o ADR-019.
- **FR-008**: O aplicativo DEVE mostrar PROP 05, 05.1 e 05.2 com dados da API real no modo API, mantendo o mock no modo mock, e DEVE tratar os erros definidos no contrato.
- **FR-009**: O aplicativo DEVE esconder as ações para quem não tem a permissão e NÃO DEVE oferecer "Inativar setor nesta propriedade" nem "Exportar dados" do setor.
- **FR-010**: O aplicativo NÃO DEVE conter a regra de negócio dos responsáveis; pode validar para resposta rápida, mas a regra vale no servidor.
- **FR-011**: O sistema DEVE obter do Serviço de Usuários os colaboradores por setor, os convites pendentes por setor e propriedade e o aviso de transferência e inativação de usuário. O contrato de Usuários ainda não os oferece, e esta spec DEVE acrescentá-los ao contrato e ao Serviço de Usuários, no PR da spec e do plano, antes do código (sessão de clarificação de 2026-11-27).
- **FR-012**: A edição do responsável DEVE mostrar o principal destacado, com a ação "Tornar principal", e oferecer busca por nome entre os colaboradores do setor naquela propriedade (sessão de clarificação de 2026-11-27). O detalhe DEVE mostrar 5 colaboradores, e "Ver todos" DEVE paginar no mesmo passo de 10 por página das outras listas do aplicativo.

### Entidades principais

- **Setor na propriedade**: o setor visto numa propriedade, que existe pelo tipo da propriedade; tem situação "Com colaboradores" ou "Sem colaboradores", cargos e colaboradores, e não tem situação própria de inativação.
- **Responsável do setor na propriedade**: colaborador do setor naquela propriedade, de 0 a 5 por setor, com um principal.
- **Histórico do setor na propriedade**: registros funcionais das alterações e das trocas de responsáveis, separados da auditoria.

## Critérios de sucesso

### Resultados mensuráveis

- **SC-001**: Todos os cenários de aceite das histórias 1 a 3 passam com testes automatizados ou verificação manual descrita no PR de implementação.
- **SC-002**: No modo API, as três telas funcionam sem nenhuma chamada ao mock, e a tela PROP 05 deixa de depender do mock nos dois modos.
- **SC-003**: Um colaborador autorizado troca os responsáveis de um setor em até 1 minuto, a partir do detalhe.
- **SC-004**: 100% das trocas de responsáveis aparecem no histórico do setor na propriedade e na auditoria.
- **SC-005**: Nenhuma ação "Inativar setor nesta propriedade" ou "Exportar dados" do setor aparece no aplicativo, e a contagem de colaboradores do detalhe é igual à da lista completa.

## Premissas

- No MVP o único perfil é o `admin`, com todas as permissões sem escopo (ADR-036 e ADR-030); o escopo `property` só é avaliado quando o serviço passar a avaliá-lo.
- Os nomes dos responsáveis vêm de `lookupUsersByIds` do Serviço de Usuários (TASK-DOC-084).
- `reference.manager` traz o responsável único da propriedade, como o contrato está hoje; muda se a TASK-DOC-083 passar a ter vários responsáveis por propriedade.
- A situação de cada setor em `Property.sectors` (para ocultar setores sem colaboradores no detalhe da propriedade) é acréscimo opcional ao contrato, a descrever no plano.
- O detalhe mostra 5 colaboradores e a lista completa de "Ver todos" pagina de 10 em 10, como as outras listas do aplicativo; a proposta de 20 por página da seção 5.7 da especificação de UX/UI não foi adotada, e o ajuste dessa seção é da UX/UI.
- A alteração do contrato de Usuários feita por esta spec também serve às SPEC-010 (contagem de convites pendentes) e SPEC-018 (colaboradores vinculados e transferência), que esperam o merge dela para usar o contrato (regra 4 do Spec-Driven Development do AGENTS.md).
- O PR de implementação segue a Definição de Pronto: testes de contrato do serviço conferidos contra o contrato oficial e testes de serviço do aplicativo.
- O dono da spec é o dev responsável no Suricato; a validação é de quem não é o dono.
