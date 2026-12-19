# Especificação da funcionalidade: Rascunho no cadastro de propriedade

**Branch da spec**: `feat/SPEC-041-rascunho-no-cadastro-de-propriedade`

**Tarefa no Suricato**: Rascunho no cadastro de propriedade (lista Specs)

**Criada em**: 2026-12-19

**Módulos**: Estrutura Organizacional (cadastro de propriedade, no aplicativo).

**Entrada**: pedido de quem coordena a spec: ligar o mecanismo de rascunho da SPEC-014, já integrado na `dev`, ao cadastro de propriedade, guardando só os dados da propriedade, conforme a DEC-127.

## Referências do acervo

- [SPEC-014 — Rascunho dos formulários](../014-rascunho-de-formularios/spec.md): o mecanismo (`useFormDraft`), o comportamento do rascunho (FR-001 a FR-020) e os textos. Esta spec não repete esse comportamento: ela diz quais campos do cadastro de propriedade entram no rascunho e como a tela mostra o aviso, o selo e as faixas. A interface do gancho está em [use-form-draft.md](../014-rascunho-de-formularios/contracts/use-form-draft.md).
- [SPEC-005 — Propriedades](../005-propriedades/spec.md): o cadastro em quatro etapas (Dados, Endereço, Contato e Revisão), com a foto na Revisão (DEC-082 q1; FR-026 da SPEC-005). A SPEC-005 saiu sem rascunho e ocultou o aviso dos frames de entrega (DEC-099 q1).
- [TASK-ORG-030 — Atualizar o cadastro de propriedade](../../docs/09-tasks/frontend/task-org-030-atualizar-o-cadastro-de-propriedade.md): Task visual que previa ligar o rascunho a este cadastro.
- [Especificação de UX/UI — Estrutura Organizacional](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), seção 4.5 (regras do rascunho) e seção 4.2 ("Cancelar" no cadastro e na edição).
- [Constituição do SURA](../../.specify/memory/constitution.md), princípios IV (LGPD), VII (telas e estados) e VIII (cliente sem regra de negócio do servidor).
- Decisões da [aba Decisões do Suricato](https://suricatotask.lovable.app/decisoes):
  - DEC-127 q1 e q2 (Eduardo Kipper, 2026-12-19): o rascunho pode ser ligado à propriedade antes do parecer do Jurídico, só com CNPJ, nome, tipo, situação e endereço; contato, observações, responsáveis e foto ficam fora;
  - DEC-099 q1 (o rascunho volta aos cadastros depois do merge da SPEC-014);
  - DEC-104 q1 e FR-013 da SPEC-014 (nada pessoal no aparelho antes do parecer).
- Não há ADR nem mudança de contrato: o rascunho fica no aparelho (FR-001 da SPEC-014).

## Esclarecimentos

### Sessão 2026-12-19

- Q: Está aprovado ligar o rascunho à propriedade numa entrega simples, com as regras de "Cancelar", dos frames e do aviso sem nome já propostas? → A: Sim (DEC-129, Eduardo Kipper). A DEC-129 responde as quatro perguntas da DEC-128:
  - q1: toda propriedade é tratada como pessoa jurídica; nada muda para MEI;
  - q2: "Cancelar" pergunta "Descartar alterações?" só se responsáveis, telefone, e-mail, observações ou foto estiverem preenchidos; sem eles, sai direto e mantém o rascunho (FR-011);
  - q3: valem os frames PROP 14.01 a 14.10, com a foto na Revisão e sem foto no rascunho;
  - q4: sem nome, o aviso diz "Encontramos um rascunho de propriedade, salvo neste celular em {dd/mm/aaaa}, às {hh:mm}." (FR-012).

## Dependências entre specs

- SPEC-014 — Rascunho dos formulários: integrada na `dev` em 2026-12-19 (PR SURA#194, `7d815702`). Nenhuma dependência sem merge.

## Campos do rascunho

O cadastro decide, campo a campo, o que vai para o rascunho: o gancho só grava o que o formulário entrega em `fieldLeft` (contrato da SPEC-014).

| Etapa | Campo | No rascunho? | Fonte |
| --- | --- | --- | --- |
| Dados | Nome da propriedade (`name`) | Sim | DEC-127 q1 |
| Dados | Tipo de propriedade (`type`) | Sim | DEC-127 q1 |
| Dados | CNPJ (`document`) | Sim | DEC-127 q1 |
| Endereço | CEP, estado, cidade, logradouro, número, complemento e bairro | Sim | DEC-127 q1 |
| Contato | Responsáveis (`managers`) | **Não** | DEC-127 q2 |
| Contato | Telefone, e-mail e observações | **Não** | DEC-127 q2 |
| Revisão | Foto e descrição da foto | **Não** | DEC-127 q2 |

A situação, citada na DEC-127 q1, não é campo do cadastro: a propriedade nasce Ativa (ADR-037). Não há o que guardar.

Os campos marcados **Não** voltam a ser avaliados depois do parecer de LGPD do Jurídico (FR-013 da SPEC-014), numa entrega própria.

## Telas e frames do Figma

Frames da página SPEC 014 — RASCUNHO DOS FORMULÁRIOS, seção Mobile, do arquivo WIREFRAME ([página](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3138-4590)). Eles foram desenhados sobre o cadastro de propriedade.

| Tela | Frames | Vale nesta spec? |
| --- | --- | --- |
| Aviso "Continuar de onde parou?" | [PROP 14.01](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3138-4593), [PROP 14.02](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3138-4732) | Sim |
| Rascunho restaurado | [PROP 14.03](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3138-4820) | Sim, sem a foto (ver "Divergências com os frames") |
| Começou do zero | [PROP 14.04](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3138-4932) | Sim, com o selo só depois de sair do campo (DEC-103 q5) |
| Selo e estados | [PROP 14.05](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3138-5047), [PROP 14.06](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3138-5152), [PROP 14.07](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3179-41301), [PROP 14.08](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3138-5381), [PROP 14.09](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3138-5498), [PROP 14.10](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3138-5608) | Sim; no PROP 14.09, só a faixa de falha ao guardar o rascunho |
| Foto que sumiu do aparelho | [PROP 14.11](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3342-9047) | **Não**: a foto não entra no rascunho |

A tela de cada etapa continua a da SPEC-005. O selo é o componente **Selo / Rascunho salvo** da página da SPEC-014, ainda fora do Design System publicado.

### Divergências com os frames

Conferido no Figma em 2026-12-19:

- **Foto na etapa Dados.** Os PROP 14.01 e 14.03 desenham a foto na etapa Dados ("Foto da propriedade"). O formulário atual tem a foto na etapa Revisão (DEC-082 q1). Vale o formulário atual: o aviso e o selo ficam no topo da etapa Dados, e a foto fica onde está.
- **Foto restaurada.** O PROP 14.03 mostra "fachada-joinville.jpg · cópia guardada com o rascunho". Pela DEC-127 q2, a foto não entra no rascunho: o campo da foto volta vazio (DEC-129).

## Cenários de usuário e testes

### História de usuário 1 - Retomar o cadastro de propriedade (Prioridade: P1)

O colaborador começa a cadastrar uma propriedade, sai antes de concluir e, ao voltar, encontra os dados da propriedade que já tinha preenchido.

**Por que esta prioridade**: é o valor da entrega. O mecanismo já existe, mas nenhum cadastro o usa.

**Teste independente**: preencher nome, tipo, CNPJ e parte do endereço, tocar em "Cancelar", abrir o cadastro de novo e aceitar o aviso devolve esses campos.

**Cenários de aceite**:

1. **Dado** o cadastro de propriedade, **quando** o colaborador sai de um campo preenchido da tabela "Campos do rascunho" marcado Sim, **então** o campo é guardado no aparelho e o selo "Rascunho salvo" aparece (PROP 14.06).
2. **Dado** o tipo de propriedade, que é escolhido numa lista, **quando** o colaborador escolhe uma opção, **então** o tipo é guardado como se ele tivesse saído do campo.
3. **Dado** um CEP válido, **quando** a busca do CEP preenche estado, cidade, logradouro e bairro, **então** esses campos também são guardados.
4. **Dado** um rascunho de até 7 dias, **quando** o colaborador abre "Cadastrar nova propriedade", **então** a etapa Dados abre vazia, com o aviso "Continuar de onde parou?", o nome da propriedade, a data e a hora, sem o selo (PROP 14.01).
5. **Dado** o aviso, **quando** o colaborador toca em "Continuar de onde parou", **então** os campos guardados voltam, o formulário fica na etapa Dados e o selo aparece (PROP 14.03).
6. **Dado** um rascunho sem nome (por exemplo, só o CNPJ preenchido), **quando** o aviso aparece, **então** o texto é "Encontramos um rascunho de propriedade, salvo neste celular em {dd/mm/aaaa}, às {hh:mm}.", sem aspas vazias (FR-012; DEC-129).

---

### História de usuário 2 - Nada além dos dados da propriedade fica no aparelho (Prioridade: P1)

Contato, responsáveis, observações e foto podem ter dado pessoal e não são guardados até o parecer do Jurídico.

**Por que esta prioridade**: é a condição da DEC-127 para ligar o rascunho antes do parecer. Sem ela, a entrega não pode ir para a `dev`.

**Teste independente**: preencher todos os campos, inclusive contato, responsáveis e foto, sair e verificar que o rascunho guardado só tem os campos marcados Sim.

**Cenários de aceite**:

1. **Dado** telefone, e-mail, observações ou responsáveis preenchidos, **quando** o colaborador sai desses campos, **então** nada deles é guardado e o selo não aparece por causa deles.
2. **Dado** uma foto escolhida na Revisão, **quando** o colaborador sai do cadastro, **então** a foto não é copiada para o aparelho e a descrição não é guardada.
3. **Dado** um rascunho restaurado, **quando** o colaborador chega às etapas Contato e Revisão, **então** esses campos estão vazios.

---

### História de usuário 3 - Concluir, falhar, cancelar e começar de novo (Prioridade: P1)

O cadastro de propriedade segue as regras da SPEC-014 para apagar e manter o rascunho.

**Teste independente**: cada cenário abaixo, no aplicativo, com o modo mock e com a API local.

**Cenários de aceite**:

1. **Dado** um rascunho, **quando** o servidor confirma o cadastro, **então** o rascunho é apagado; "Cadastrar outra propriedade" (PROP 02.8) abre o formulário vazio, sem aviso.
2. **Dado** um rascunho, **quando** o envio falha, **então** o rascunho continua e a tela mostra a faixa do PROP 14.08.
3. **Dado** o aviso aberto, **quando** o colaborador começa a preencher qualquer campo do formulário vazio, inclusive um que não entra no rascunho, **então** o rascunho anterior é apagado e aparece "O rascunho anterior foi descartado." (PROP 14.04).
4. **Dado** um rascunho, **quando** o colaborador toca em "Cancelar", **então** sai do cadastro sem perguntar e o rascunho é mantido; se responsáveis, telefone, e-mail, observações ou foto estiverem preenchidos, pergunta "Descartar alterações?" antes de sair (FR-011; DEC-129).
5. **Dado** a edição de uma propriedade existente, **quando** o colaborador edita e cancela, **então** não há rascunho, e "Descartar alterações?" continua como hoje.

### Casos de borda

- Sem internet: o rascunho é salvo e restaurado, e a faixa do PROP 14.10 aparece (FR-020 da SPEC-014).
- Falha ao guardar o rascunho: o cadastro segue sem rascunho, com a faixa do PROP 14.09.
- CNPJ ou CEP incompletos: são guardados como estão, sem validação (FR-014 da SPEC-014). A validação continua nas etapas e no envio.
- Sair da conta, sessão expirada ou outra pessoa no aparelho: o rascunho é apagado (FR-016 da SPEC-014).
- Desfazer a ligação: tirar `property` de `enabledFormTypes` volta o cadastro ao comportamento de hoje, sem rascunho.

## Estados da interface

| Estado | No cadastro de propriedade |
| --- | --- |
| Inicial | Sem rascunho: etapa Dados vazia, sem aviso. Com rascunho: aviso no topo da etapa Dados, sem selo (PROP 14.01) |
| Carregamento | Lendo o rascunho: o formulário não pisca nem mostra o aviso de forma instável (PROP 14.02). Enviando: o selo continua (PROP 14.07) |
| Vazio | Sem selo (PROP 14.05) |
| Preenchido | Selo depois de sair de um campo guardado (PROP 14.06) e no rascunho restaurado (PROP 14.03, sem a foto) |
| Sucesso | Rascunho apagado; diálogo de cadastro concluído como hoje |
| Erro | Envio falhou: faixa do PROP 14.08, rascunho mantido. Falha ao guardar: faixa do PROP 14.09 |
| Indisponível | Não se aplica ao rascunho; a carga das opções do cadastro continua como hoje |
| Sem permissão | Sem permissão de cadastrar, o formulário não abre e o rascunho não é lido |
| Confirmação | "Cancelar" no cadastro sai sem perguntar, salvo com campos fora do rascunho preenchidos, quando pergunta "Descartar alterações?" (FR-011); a edição continua com "Descartar alterações?" |
| Offline | Faixa do PROP 14.10; o rascunho continua sendo salvo |

## Requisitos

### Requisitos funcionais

- **FR-001**: O cadastro de propriedade DEVE usar o mecanismo da SPEC-014 com o tipo `property`, e `property` DEVE entrar em `enabledFormTypes`.
- **FR-002**: O cadastro DEVE gravar no rascunho só nome, tipo, CNPJ, CEP, estado, cidade, logradouro, número, complemento e bairro (DEC-127 q1).
- **FR-003**: O cadastro NÃO DEVE gravar no rascunho responsáveis, telefone, e-mail, observações, foto e descrição da foto, nem copiar a foto para o aparelho (DEC-127 q2).
- **FR-004**: O tipo de propriedade DEVE ser gravado ao ser escolhido, e os campos preenchidos pela busca do CEP DEVEM ser gravados ao serem preenchidos.
- **FR-005**: O aviso "Continuar de onde parou?" DEVE aparecer no topo da etapa Dados, com o nome da propriedade guardado, e o rascunho restaurado DEVE abrir na etapa Dados (PROP 14.01 e 14.03).
- **FR-006**: Qualquer campo preenchido com o aviso aberto DEVE descartar o rascunho anterior, inclusive os campos que não entram no rascunho (FR-007 da SPEC-014; PROP 14.04).
- **FR-007**: O cadastro DEVE mostrar o selo e as faixas dos PROP 14.05 a 14.10 com os textos de `draft-messages.js`, sem botão de fechar (FR-020 da SPEC-014).
- **FR-008**: O rascunho DEVE ser apagado só quando o servidor confirmar o cadastro, e mantido quando o envio falhar.
- **FR-009**: A edição de propriedade NÃO DEVE ter rascunho.
- **FR-010**: Os testes automatizados DEVEM cobrir: campos gravados e não gravados (FR-002 e FR-003), restauração na etapa Dados, descarte ao começar de novo, apagamento no sucesso e permanência na falha.
- **FR-011**: "Cancelar" na primeira etapa DEVE sair sem confirmação e manter o rascunho; se algum campo fora do rascunho (FR-003) estiver preenchido, DEVE perguntar "Descartar alterações?" antes de sair (DEC-129).
- **FR-012**: Sem nome guardado, o aviso DEVE dizer "Encontramos um rascunho de propriedade, salvo neste celular em {dd/mm/aaaa}, às {hh:mm}." (DEC-129).

### Fora do escopo

- Guardar contato, responsáveis, observações e foto: depende do parecer do Jurídico (FR-013 da SPEC-014).
- Rascunho no cadastro de setor e de cargo: spec própria, com os campos listados um a um (DEC-127 q3).
- Rascunho no envio de arquivo (DEC-095 q1) e no convite: depende do parecer do Jurídico.
- Mudança no mecanismo da SPEC-014, em contrato ou no servidor.

### Entidades principais

- **Rascunho de propriedade**: o rascunho da SPEC-014 com o tipo `property`, contendo só os campos do FR-002.

## Critérios de sucesso

- **SC-001**: Em 100% dos testes, o rascunho guardado do cadastro de propriedade contém só os campos do FR-002.
- **SC-002**: Reabrir o cadastro em até 7 dias e aceitar o aviso devolve 100% dos campos do FR-002 preenchidos antes de sair.
- **SC-003**: O teste manual do `quickstart.md` da SPEC-014 passa no cadastro de propriedade em Android e iOS, com a gravação ao sair do campo abaixo de 100 ms e a leitura ao abrir abaixo de 300 ms. A medição da gravação e o iOS ficaram de fora da T053 da SPEC-014.
- **SC-004**: A tela confere com os PROP 14.01 a 14.10, salvo as divergências registradas.

## Premissas

- Toda propriedade é pessoa jurídica (DEC-127 q1; DEC-129). O cadastro não distingue MEI nem empresário individual: só pede o CNPJ.
- O parecer do Jurídico continua necessário para os demais campos e cadastros.

## Perguntas em aberto

Nenhuma. As quatro perguntas da DEC-128 foram respondidas pela DEC-129 em 2026-12-19 (ver "Esclarecimentos").
