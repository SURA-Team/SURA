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

- Responsáveis do setor em cada propriedade, em hotel e em sede: consulta e troca (`getPropertySector`, `getPropertySectorManagers`, `replacePropertySectorManagers`), permissão `structures.propertySectorManagers.update`, limite de 0 a 5, principal, só colaboradores do setor na propriedade, e encerramento na transferência ou inativação (`RN-ORG-41` a `RN-ORG-54`, DOC-068, ADR-036, TASK-DOC-068). A edição desses responsáveis tem tela própria, na página da SPEC 009 do Figma ([PROP 09.14](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3132-5904) a PROP 09.29).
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

### Sessão 2026-12-09

- Q: A nota "Propostas e pendências desta página" do Figma diz que o limite de responsáveis não foi decidido e que a transferência e o desligamento estão pendentes. O que vale? → A: Valem os frames, que já mostram o limite de 5 (PROP 13.30) e a inativação e a transferência (PROP 13.24 a PROP 13.29), de acordo com a sessão de 2026-11-25. A nota está desatualizada e não muda nada nesta spec; a UX/UI a atualiza no Figma (revisão dos frames do Figma, 2026-12-09).
- Q: Os PROP 13.24, 13.25 e 13.27 mostram o bloco "Novo principal" de uma só propriedade, e o FR-013 pede o novo principal de cada propriedade afetada. O que vale? → A: Vale a regra: toda propriedade ativa tem exatamente um principal, e o servidor não promove ninguém (`RN-ORG-34` e `RN-ORG-38`); seguir a tela deixaria propriedade gravada sem principal. A tela se encaixa assim: na inativação, o bloco "Novo principal da &lt;propriedade&gt;" se repete na mesma tela, um por propriedade de `details.properties`, cada um com a sua mensagem de PROP 13.25; na transferência só a propriedade de origem é afetada (FR-014), e o PROP 13.27 vale como está (revisão dos frames do Figma, 2026-12-09).
- Q: Os PROP 13.24 e 13.27 mostram o bloco "Novo principal" já na primeira tela, e a decisão D12 do plano o mostra depois do primeiro envio. O que vale? → A: Vale a regra (D12, decisão de Eduardo Kipper de 2026-12-09): nenhuma leitura do contrato diz, antes do envio, de quais propriedades a pessoa é a principal, e mostrar o bloco antes exigiria campo ou rota nova. Os PROP 13.24 e 13.27 são o estado depois do 409 `USER_IS_PRIMARY_PROPERTY_MANAGER`, que chega sem ninguém escolhido e com a mensagem de PROP 13.25, e o que já foi preenchido é mantido (revisão dos frames do Figma, 2026-12-09).
- Q: A confirmação da troca do principal (PROP 13.14) contraria o SC-004, que pede a troca "em uma única edição, sem passos extras"? → A: Não; vale a tela. A confirmação aparece ao tocar em "Tornar principal", dentro da mesma edição, e não salva nada; a troca é gravada com o salvamento da edição, junto com as demais mudanças. O SC-004 passa a contar um único salvamento, com a confirmação do PROP 13.14 incluída (revisão dos frames do Figma, 2026-12-09).
- Q: Como a propriedade e o setor aparecem nos textos montados para qualquer nome? → A: "da propriedade &lt;nome&gt;" e "do setor &lt;nome&gt;", como nas mensagens de bloqueio; o bloco da inativação passa a "Novo principal da propriedade &lt;nome&gt;" (DEC-078 q1, Bee, 2026-12-09)
- Q: Qual aviso o cadastro mostra no erro sem responsável (PROP 13.04)? → A: "Corrija o campo destacado para continuar." (PROP 02.5), o mesmo de todo o cadastro (DEC-078 q2, Bee, 2026-12-09)
- Q: Onde ficam os textos da reativação (PROP 13.18 a 13.23)? → A: Na seção 4.6 do Conteúdo e Mensagens de Estrutura Organizacional, sem o aviso de vínculos não restaurados; o documento é da UX/UI, que faz o ajuste (DEC-078 q3, Bee, 2026-12-09)
- Q: Qual o texto do erro da transferência sem novo principal? → A: "Escolha o novo principal da propriedade &lt;nome&gt; para transferir &lt;pessoa&gt;.", no padrão do PROP 13.25 (DEC-078 q4, Bee, 2026-12-09)
- Q: O que a folha de busca de responsáveis mostra quando a busca não encontra ninguém? → A: O padrão do PROP 09.48: "Nenhum … encontrado", a frase e **Limpar busca** (DEC-078 q5, Bee, 2026-12-09)
- Q: O aviso de limite de 5 do PROP 13.30 vale fora da edição? → A: Sim: o texto do PROP 13.30 vale no cadastro, na edição e na reativação (DEC-078 q6, Bee, 2026-12-09)
- Q: O ícone num círculo de fundo nos pop-ups entra nesta spec? → A: Não. Vira um Retoque à parte, para todos os pop-ups, fora desta spec e da SPEC-009 (DEC-078 q7, Bee, 2026-12-09)

## Dependências entre specs

Dependências declaradas neste `spec.md` com specs que ainda não têm merge na `dev`:

- SPEC-012 — histórico da propriedade: o registro da troca de responsáveis no histórico é entregue pela SPEC-012 (FR-009); na tela, o aviso de histórico da edição (confirmar na trilha de specs).
- SPEC-015 — inativação de usuário: a tela de inativação é da SPEC-015, que incorpora os PROP 13.24 a PROP 13.26 nas telas USR 15.44 a USR 15.55 ([DEC-072](https://suricatotask.lovable.app/decisoes), q1) (confirmar na trilha de specs).

## Telas e frames do Figma

Frames da página SPEC 013 — RESPONSÁVEIS DE PROPRIEDADE E SETOR, seção Mobile, do arquivo WIREFRAME ([página](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-4590)). Os frames trazem os textos e os estados de cada tela; esta spec não copia propriedades visuais. Eles substituem, nesta spec, os frames de responsável único da página REVIEW TELAS (cadastro, detalhe, edição, transferência e inativação de usuário) e o modelo provisório da edição dos responsáveis do setor.

A lista de responsáveis segue o mesmo modelo em todas as telas: cada pessoa com nome e cargo · propriedade; o principal com o selo "Principal"; os demais com "Tornar principal"; o "x" para retirar; e o contador de responsáveis acima da lista. "Adicionar responsável" abre a folha inferior com busca por nome e seleção múltipla.

| Tela | Frames | Estados que se aplicam | Depende de |
| --- | --- | --- | --- |
| Cadastro — Contato (o campo "Responsáveis" aceita uma ou mais pessoas, uma delas a principal) | [PROP 13.01 · Contato (inicial)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-4593), [PROP 13.02 · Escolher responsáveis](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-4728), [PROP 13.03 · Contato (preenchido)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-4844), [PROP 13.04 · Sem responsável](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-4991), [PROP 13.05 · Principal obrigatório](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-5109), [PROP 13.06 · Pessoas indisponíveis](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-5251) | Inicial, preenchido, erro (sem responsável, sem principal), indisponível (Serviço de Usuários). Enviando, sucesso e sem permissão seguem o fluxo de cadastro já entregue | — |
| Detalhe e lista (todos os responsáveis no detalhe, com o principal em destaque; o principal no card da lista) | [PROP 13.07 · Detalhe — Responsáveis com principal](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-5425), [PROP 13.08 · Detalhe — Responsáveis carregando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-5511), [PROP 13.09 · Detalhe — Nome indisponível](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-5585), [PROP 13.10 · Lista — Principal no card](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-5672) | Preenchido, carregamento, indisponível (nome de um responsável ausente, sem impedir a tela). Erro de carregamento, vazio e carregando da lista seguem as telas já entregues | — |
| Edição — Contato (adicionar e retirar responsáveis e trocar o principal; o aviso de histórico fica abaixo do formulário) | [PROP 13.11 · Responsáveis](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-5786), [PROP 13.12 · Principal removido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-5903), [PROP 13.13 · Único responsável](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-6021), [PROP 13.14 · Trocar o principal](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-6141), [PROP 13.15 · Salvando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-6146), [PROP 13.16 · Alterações salvas](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-6265), [PROP 13.17 · Conflito de edição](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-6371), [PROP 13.30 · Limite de 5 responsáveis](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3258-42033) | Preenchido, erro (principal retirado sem novo principal, FR-003; último responsável, FR-004; limite de 5 com "Adicionar responsável" desabilitado, FR-011), confirmação (troca do principal), carregamento (salvando), sucesso, conflito de edição ("Ver alterações" e "Carregar a versão mais nova"). Sem permissão segue a edição já entregue (a ação não é oferecida) | SPEC-012 (confirmar na trilha) |
| Reativação (pop-up: escolher uma ou mais pessoas, uma delas a principal) | [PROP 13.18 · Inicial](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-6390), [PROP 13.19 · Responsáveis escolhidos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-6422), [PROP 13.20 · Sem responsável](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-6480), [PROP 13.21 · Enviando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-6517), [PROP 13.22 · Propriedade reativada](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-6561), [PROP 13.23 · Pessoas indisponíveis](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3137-6666) | Inicial, preenchido, erro (sem responsável), carregamento (enviando), sucesso (de volta ao detalhe com aviso flutuante), indisponível (Serviço de Usuários) | — |
| Inativação e transferência de usuário (bloco "Novo principal da propriedade &lt;nome&gt;" com os responsáveis que ficam, FR-013, DEC-078 q1; bloqueio do último responsável, FR-012 e `RN-USER-85`; aviso de destino com 5 responsáveis, FR-012). A tela de inativação é da SPEC-015, que incorpora os PROP 13.24 a PROP 13.26 nas telas USR 15.44 a USR 15.55 ([DEC-072](https://suricatotask.lovable.app/decisoes), q1); esta spec fica com a transferência (PROP 13.27 a PROP 13.29) | [PROP 13.24 · Inativar usuário — Escolher novo principal](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3258-4980), [PROP 13.25 · Inativar usuário — Novo principal obrigatório](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3258-5061), [PROP 13.26 · Inativar usuário — Bloqueio pelo último responsável](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3258-5145), [PROP 13.27 · Transferir usuário — Escolher novo principal](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3258-41954), [PROP 13.28 · Transferir usuário — Bloqueio pelo último responsável](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3258-42011), [PROP 13.29 · Transferir usuário — Destino já tem 5 responsáveis](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3258-42022) | Preenchido, erro (sem novo principal), confirmação, bloqueio (último responsável), sucesso com aviso (destino cheio). Enviando, sucesso comum e sem permissão seguem a inativação e a transferência já entregues | SPEC-015 (confirmar na trilha) |

> O aviso 'Rascunho salvo' (SPEC-014) foi ocultado dos frames de entrega desta spec, conforme as Regras para telas do SURA (E2). Não implementar.

O estado "offline" segue o que a especificação de UX/UI de Estrutura Organizacional já define para as telas do módulo; a escolha de responsáveis exige conexão. Os responsáveis do setor na propriedade seguem a SPEC-009, sem mudança.

Textos ([DEC-078](https://suricatotask.lovable.app/decisoes), 2026-12-09): nos textos montados com um nome, a tela usa "da propriedade &lt;nome&gt;" e "do setor &lt;nome&gt;", como nas mensagens de bloqueio (q1); o cadastro mostra "Corrija o campo destacado para continuar." (PROP 02.5) em todos os erros, inclusive sem responsável (PROP 13.04) (q2); a transferência sem novo principal mostra "Escolha o novo principal da propriedade &lt;nome&gt; para transferir &lt;pessoa&gt;.", no padrão do PROP 13.25 (q4); a folha de busca de responsáveis sem resultado segue o padrão do PROP 09.48, com "Nenhum … encontrado", a frase e **Limpar busca** (q5); e o texto do limite de 5 do PROP 13.30 vale no cadastro, na edição e na reativação (q6). Os textos da reativação (PROP 13.18 a 13.23), sem o aviso de vínculos não restaurados, entram na seção 4.6 do Conteúdo e Mensagens de Estrutura Organizacional; esse ajuste é da UX/UI (q3).

Componentes do Design System, citados pelo nome: `Avatar` (pessoa na lista), `Badge & Chip` (selo "Principal"), `Text Button` ("Tornar principal"), `Button` (secundário em "Adicionar responsável" e ações), aviso flutuante (alteração salva, propriedade reativada) e pop-up de confirmação com ícone de estado. O ícone num círculo de fundo em todos os pop-ups é um Retoque à parte, fora desta spec (DEC-078 q7).

Conferência dos frames com esta spec em 2026-12-09. A tela segue o frame, salvo onde segui-lo quebraria regra, dado salvo ou contrato; nesse caso vale a regra, e a spec diz como a tela se encaixa nela (Clarifications, sessão 2026-12-09).

> **Telas a desenhar:** erro de carregamento do detalhe e da lista. A UX/UI desenha. Já resolvidos pela DEC-078: a busca em andamento na folha de busca, com "Buscando pessoas…" (q5, no [Conteúdo e Mensagens de Estrutura Organizacional](../../docs/05-experiencia-do-usuario/conteudo-e-mensagens/mensagens-de-estrutura-organizacional.md), seção 4.6); o erro da transferência sem novo principal (q4, no padrão do PROP 13.25), o aviso de limite de 5 no cadastro e na reativação (q6, com o texto do PROP 13.30) e a busca sem resultado (q5, no padrão do PROP 09.48).

> **Divergência resolvida:** valem os frames: o limite de 5 (PROP 13.30, decidido em 2026-11-25) e a inativação e a transferência (PROP 13.24 a PROP 13.29). A nota "Propostas e pendências desta página" está desatualizada e não muda esta spec; a UX/UI a atualiza no Figma.

> **Divergência resolvida:** vale a regra (FR-013, `RN-ORG-34` e `RN-ORG-38`): cada propriedade afetada recebe o seu novo principal. Na inativação, o bloco "Novo principal da propriedade &lt;nome&gt;" dos PROP 13.24 e 13.25 se repete na mesma tela, um por propriedade; na transferência, só a propriedade de origem é afetada (FR-014), e o PROP 13.27 vale como está.

> **Divergência resolvida:** vale a regra (contrato e research D12): o servidor só informa as propriedades afetadas e os responsáveis que ficam no 409 do primeiro envio. Os PROP 13.24 e 13.27 são o estado depois desse envio, que chega sem ninguém escolhido e com a mensagem do PROP 13.25, mantendo o que já foi preenchido. A UX/UI aceitou essa ordem e marcou os dois frames no Figma com a nota "Estado após o primeiro envio" (2026-12-14).

> **Divergência resolvida:** vale a tela: a confirmação do PROP 13.14 aparece ao tocar em "Tornar principal", dentro da edição, sem salvar nada; a troca é gravada no salvamento da edição. O SC-004 conta um único salvamento, com a confirmação incluída.

> **Frame de outra spec:** a barra de ações fixa, o "Salvando…" (PROP 13.15), o rodapé e o conflito de edição (PROP 13.17) valem para todas as seções da edição de propriedade e são da SPEC-005, no FR-027, pela [DEC-082](https://suricatotask.lovable.app/decisoes) q2 (2026-12-10), que substituiu a DEC-077 q1 e a spec própria prevista nela. Nesta spec, os PROP 13.15 a 13.17 valem só para o bloco de responsáveis: a barra, o "Salvando…", o rodapé e o conflito seguem a edição que estiver na `dev` (hoje o PROP 04.6, T074) e passam a seguir a da SPEC-005 depois do merge dela. Não implementar nesta spec.

## Cenários de usuário e testes *(obrigatório)*

### História de usuário 1 - Cadastrar e consultar uma propriedade com vários responsáveis (Prioridade: P1)

O colaborador com permissão de cadastro informa um ou mais responsáveis ao cadastrar a propriedade, marca qual é o principal e, depois, consulta o detalhe e a lista vendo todos eles.

**Por que esta prioridade**: é o que a decisão do Tech Lead de 2026-10-28 pede e o que o contrato ainda não permite.

**Teste independente**: cadastrar uma propriedade com dois responsáveis e conferir o detalhe e a lista.

**Cenários de aceite**:

1. **Dado** um colaborador com a permissão de cadastro, **quando** cadastra a propriedade com dois responsáveis elegíveis e um deles principal, **então** a propriedade é criada e o detalhe mostra os dois, com o principal em destaque (`RN-ORG-33` e `RN-ORG-34`; PROP 13.03 e PROP 13.07).
2. **Dado** o cadastro com um único responsável, **quando** é concluído, **então** ele é o principal automaticamente (`RN-ORG-35`).
3. **Dado** o cadastro com dois ou mais responsáveis e nenhum principal, ou com mais de um principal, **quando** é enviado, **então** é recusado com `VALIDATION_ERROR` no campo dos responsáveis, e nada é gravado (PROP 13.05).
4. **Dado** um responsável que não é candidato (inativo ou sem a permissão que marca quem pode ser responsável) ou repetido, **quando** o cadastro é enviado, **então** é recusado com `VALIDATION_ERROR`, sem expor o valor.
5. **Dado** o Serviço de Usuários indisponível, **quando** o cadastro é enviado, **então** a resposta é `SERVICE_UNAVAILABLE` e nada é gravado.

---

### História de usuário 2 - Manter os responsáveis da propriedade (Prioridade: P1)

O colaborador com permissão de edição adiciona ou remove responsáveis e troca o principal.

**Por que esta prioridade**: sem isso a propriedade não acompanha as mudanças de quem responde por ela.

**Teste independente**: editar uma propriedade com dois responsáveis, trocar o principal e remover o antigo.

**Cenários de aceite**:

1. **Dado** uma propriedade com um responsável, **quando** outro é adicionado, **então** o primeiro continua principal e o novo é adicional (`RN-ORG-36`; PROP 13.11).
2. **Dado** dois responsáveis, **quando** o colaborador toca em "Tornar principal" no adicional e confirma no PROP 13.14, **então** o anterior pode ficar como adicional (`RN-ORG-37`); a confirmação não salva, e a troca é gravada no salvamento da edição.
3. **Dado** a remoção do principal com outros responsáveis restantes e nenhum novo principal indicado, **quando** salva, **então** é recusado, e o servidor não promove ninguém por conta própria (`RN-ORG-38`); a tela mostra o PROP 13.12.
4. **Dado** a remoção do último responsável de uma propriedade ativa, **quando** salva, **então** é recusado (`RN-ORG-31` e `RN-ORG-39`); a tela orienta adicionar outra pessoa antes (PROP 13.13).
5. **Dado** a edição aberta com versão desatualizada, **quando** salva, **então** a tela mostra o conflito de edição (PROP 13.17) e nada é gravado.
6. **Dado** um colaborador sem a permissão de edição, **quando** tenta alterar os responsáveis, **então** a ação não é oferecida e, se enviada, é recusada com `FORBIDDEN`.
7. **Dado** uma propriedade com 5 responsáveis, **quando** o colaborador tenta adicionar o sexto, **então** a tela não oferece a adição e mostra o aviso do PROP 13.30, o mesmo no cadastro e na reativação (DEC-078 q6), e, se enviada, é recusada com `VALIDATION_ERROR`, e nada é gravado (FR-011).

---

### História de usuário 3 - Reativar a propriedade com responsáveis (Prioridade: P2)

Ao reativar uma propriedade inativa, o colaborador escolhe ao menos um responsável, com o principal; os anteriores não voltam sozinhos (`RN-ORG-21` e `RN-ORG-40`).

**Por que esta prioridade**: hoje a reativação pede um único `managerId`, e precisa ficar coerente com o cadastro.

**Teste independente**: reativar uma propriedade inativa escolhendo dois responsáveis.

**Cenários de aceite**:

1. **Dado** uma propriedade inativa, **quando** é reativada com um ou mais responsáveis elegíveis e um principal, **então** volta a Ativa com eles (PROP 13.19 e PROP 13.22).
2. **Dado** a reativação sem responsável, ou com responsável que não é candidato, **quando** é enviada, **então** é recusada com `VALIDATION_ERROR` e a propriedade continua inativa (PROP 13.20 para a reativação sem responsável).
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

1. **Dado** uma propriedade com dois responsáveis, **quando** um deles é inativado, **então** a inativação segue e a responsabilidade dele é encerrada (`RN-ORG-111`); se era o último, é bloqueada com `USER_IS_LAST_PROPERTY_MANAGER` (`RN-USER-85`; PROP 13.26).
2. **Dado** um responsável adicional da propriedade X, **quando** é transferido para a propriedade Y, **então** deixa de ser responsável por X, com o histórico preservado, e passa a ser responsável adicional por Y (FR-012).
3. **Dado** o único responsável da propriedade X, **quando** a transferência dele para Y é pedida, **então** é bloqueada com `USER_IS_LAST_PROPERTY_MANAGER` até outro responsável ser definido para X, e nada é gravado (FR-012; PROP 13.28).
4. **Dado** um usuário com vínculo oficial na sede que responde como adicional pelos hotéis A e B, **quando** é transferido, **então** continua responsável por A e B (FR-014).
5. **Dado** o principal da propriedade X, com outro responsável restante, **quando** é inativado ou transferido e quem faz a operação escolhe o novo principal entre os que ficam, **então** a operação é concluída e X passa a ter o novo principal (FR-013; PROP 13.24 e PROP 13.27). O bloco de escolha aparece depois do primeiro envio, a partir do 409 do cenário 6 (research D12).
6. **Dado** o mesmo caso, **quando** a operação é enviada sem o novo principal, **então** é recusada com `USER_IS_PRIMARY_PROPERTY_MANAGER`, a resposta indica as propriedades e os responsáveis que ficam, e nada é gravado (FR-013 e `RN-ORG-38`); a tela mostra o bloco "Novo principal" sem ninguém escolhido, com a mensagem do PROP 13.25 na inativação e, na transferência, o pop-up do PROP 13.27 com "Escolha o novo principal da propriedade &lt;nome&gt; para transferir &lt;pessoa&gt;." (DEC-078 q4), e mantém o que já foi preenchido.
7. **Dado** um responsável adicional da propriedade X e a propriedade Y com 5 responsáveis, **quando** ele é transferido para Y, **então** a transferência é concluída, ele deixa de ser responsável por X, não vira responsável por Y, e a resposta avisa quem transferiu (FR-012; PROP 13.29).
8. **Dado** o mesmo caso, **quando** o novo principal informado não está entre os responsáveis que ficam, **então** é recusada com `VALIDATION_ERROR` e nada é gravado (FR-013).

### Casos de borda

- Propriedade inativa não tem responsáveis (`RN-ORG-40`); a leitura não traz a lista.
- Responsável cujo nome não vem do Serviço de Usuários: a tela mostra a propriedade sem o nome, sem impedir a resposta (PROP 13.09).
- Usuário escolhido duas vezes na mesma lista: recusado como repetido.
- Propriedades já gravadas com um único responsável: o responsável atual passa a ser o principal, sem perda de histórico.
- A troca de responsáveis fica no histórico da propriedade, separado da auditoria.
- Transferência para uma propriedade que já tem 5 responsáveis: a transferência segue, sem criar a responsabilidade no destino, com aviso a quem transferiu (FR-012).
- Gerente regional, com vínculo oficial fora dos hotéis pelos quais responde: a transferência dele não altera esses hotéis (FR-014).
- Usuário inativado que é o principal de várias propriedades com outros responsáveis: a tela de inativação mostra um bloco "Novo principal da propriedade &lt;nome&gt;" por propriedade (PROP 13.24), e a inativação só segue com o novo principal de todas (FR-013).

## Requisitos *(obrigatório)*

### Requisitos funcionais

- **FR-001**: O sistema DEVE permitir que uma propriedade ativa tenha um ou mais responsáveis ativos, com exatamente um principal (`RN-ORG-31` a `RN-ORG-35`).
- **FR-002**: O sistema DEVE aceitar os responsáveis, com o principal, no cadastro, na edição e na reativação da propriedade, e recusar com `VALIDATION_ERROR`, sem expor o valor, lista repetida, sem principal quando há dois ou mais, com mais de um principal, ou com quem não é candidato.
- **FR-003**: O sistema DEVE exigir a escolha explícita de um novo principal quando o principal é retirado e sobram outros, sem promoção automática (`RN-ORG-38`).
- **FR-004**: O sistema DEVE impedir que uma propriedade ativa fique sem responsável ativo, exceto na inativação da propriedade (`RN-ORG-39` e `RN-ORG-40`).
- **FR-005**: O sistema DEVE mostrar todos os responsáveis, com o principal em destaque, no detalhe da propriedade, e o principal na lista (PROP 13.07 e PROP 13.10).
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
- **SC-004**: O colaborador troca o principal e mantém o antigo como adicional em uma única edição, com um só salvamento; a confirmação do PROP 13.14 faz parte da troca e não conta como passo extra.
- **SC-005**: O contrato do responsável do setor na propriedade (`getPropertySector`, `getPropertySectorManagers` e `replacePropertySectorManagers`) e a permissão `structures.propertySectorManagers.update` não mudam, exceto pela referência organizacional, que passa a ser o principal da propriedade (`RN-ORG-46`); e as duas responsabilidades não se confundem (cenário 2 da história 4).

## Premissas

- Quem pode ser responsável da propriedade continua sendo o usuário ativo com a permissão `structures.properties.manage` (`listPropertyManagerCandidates`).
- O responsável do setor, já entregue, não muda; a spec só garante que as duas responsabilidades convivem.
- As telas de propriedade com vários responsáveis, a reativação e a escolha do novo principal na inativação e na transferência estão desenhadas na página SPEC 013 do Figma (PROP 13.01 a PROP 13.30); o que ainda falta desenhar está no aviso "Telas a desenhar" da seção de telas.
- A implementação no `org-api`, no `users-api` e no aplicativo vem depois do plano e das tarefas, na mesma branch e no mesmo PR (ADR-039, item 3).
- Dependem desta spec: TASK-DOC-082 (acesso por pastas em Arquivos) e TASK-DOC-084 (consulta de usuário por identificador, que já aceita vários identificadores por chamada).
