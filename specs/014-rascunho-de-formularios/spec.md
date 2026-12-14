# Especificação da funcionalidade: Rascunho dos formulários

**Branch da spec**: `feat/SPEC-014-rascunho-de-formularios`

**Tarefa no Suricato**: SPEC-014 — Rascunho dos formulários

**Criada em**: 2026-11-23

**Módulos**: Estrutura Organizacional (módulo da spec), com efeito em Usuários e Arquivos, porque vale para os formulários de cadastro de todos os módulos.

**Entrada**: descrição de quem pediu: "Rascunho dos formulários. Use o número 014 e o nome curto `rascunho-de-formularios` (pasta specs/014-rascunho-de-formularios/). Use como base as Tasks TASK-ORG-064 (docs/09-tasks/) e as decisões já registradas no acervo. Descreva só o que ainda falta fazer, sem repetir o que já está entregue."

## Referências do acervo

O comportamento do rascunho já está decidido e registrado no acervo. Esta spec aponta para essas fontes e descreve só o que falta fazer: o mecanismo que ainda não existe no aplicativo ("Hoje o aplicativo não tem persistência de rascunho", segundo a TASK-ORG-064).

- [TASK-ORG-064 — Implementar o mecanismo de rascunho dos formulários](../../docs/09-tasks/frontend/task-org-064-implementar-o-mecanismo-de-rascunho-dos-formularios.md): origem desta spec, substituída por ela (ADR-039).
- [TASK-DOC-056 — Padrões transversais das telas revisadas](../../docs/09-tasks/documentacao/task-doc-056-padroes-transversais-das-telas-revisadas.md): decisões de 2026-10-29 (Eduardo Kipper e Bianca Volpato) sobre armazenamento, validade, "Cancelar" e arquivo já escolhido.
- [Especificação de UX/UI — Estrutura Organizacional](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), seção 4.5 (regras do rascunho), seção 4.2 ("Cancelar" no cadastro e na edição) e seção 11 (selo "Rascunho salvo" ainda sem componente do Design System).
- [Especificação de UX/UI — Usuários](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md), rascunho do convite (seção 4.3) e "Cancelar" no convite.
- [Especificação de UX/UI — Arquivos](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-arquivos.md), rascunho do envio (seção 4.4) e "Cancelar" no envio.
- Tasks visuais que dependem do mecanismo e ligam o rascunho a cada formulário, fora desta spec: [TASK-ORG-030](../../docs/09-tasks/frontend/task-org-030-atualizar-o-cadastro-de-propriedade.md), [TASK-ORG-037](../../docs/09-tasks/frontend/task-org-037-atualizar-o-cadastro-de-setor.md), [TASK-ORG-042](../../docs/09-tasks/frontend/task-org-042-atualizar-o-cadastro-de-cargo.md), [TASK-ORG-049](../../docs/09-tasks/frontend/task-org-049-ajustar-os-cadastros-de-setor-e-de-cargo-sem-vinculos.md), [TASK-ARQ-009](../../docs/09-tasks/frontend/task-arq-009-atualizar-o-envio-de-arquivo.md) e [TASK-USER-024](../../docs/09-tasks/frontend/task-user-024-atualizar-o-convite-de-colaborador.md). As specs que substituem essas Tasks saem sem rascunho (DEC-079 q2 e DEC-099); ele é ligado a cada formulário só depois do merge desta spec e do parecer do Jurídico (ver "Fora do escopo").
- [Constituição do SURA](../../.specify/memory/constitution.md), princípios IV (LGPD), VII (telas e estados) e VIII (cliente sem regra de negócio no servidor).
- Decisões da [aba Decisões do Suricato](https://suricatotask.lovable.app/decisoes): DEC-071 q1 (aviso "O rascunho anterior foi descartado.") e q2 (arquivo que sumiu do aparelho); DEC-074 q4 (o autocadastro não tem rascunho); DEC-103 q1 a q6 (caso parcial de arquivos, selo nesse caso, falha só na cópia, fechamento dos avisos, selo no PROP 14.04 e aviso na web; decidida em 2026-12-11); DEC-095 q1 e DEC-099 q1 e q2 (quando e onde o rascunho é ligado a cada cadastro).
- Não há ADR nem mudança de contrato: o rascunho fica no aparelho (decisão de 2026-10-29 na seção 4.5 da especificação de Estrutura Organizacional).

## Esclarecimentos

### Sessão 2026-12-04

- Q: O Jurídico já deu parecer, sob a LGPD, sobre guardar no aparelho por até 7 dias os dados pessoais dos cadastros e a cópia dos arquivos? → A: ainda não. Fica PENDENTE de parecer jurídico (DOC-056 q5): a spec segue para o plano, e o código do rascunho só começa com o parecer (FR-013). Alterado em 2026-12-13: ver a sessão dessa data.
- Q: Como o rascunho vence e quando é apagado? → A: os 7 dias contam da última alteração; o rascunho é apagado ao concluir o cadastro com sucesso no servidor e, todos eles, ao sair da conta; se o envio do cadastro falhar, o rascunho fica.
- Q: O autocadastro do colaborador tem rascunho? → A: não; o rascunho fica só nos cinco cadastros da DOC-056 q5.

### Sessão 2026-12-09

- Q: O ARQ 14.01 mostra o selo "Rascunho salvo" junto do aviso "Continuar de onde parou?", com o formulário vazio; o selo aparece no aviso? → A: Não. Vale o que a página desenha na nota e nos avisos PROP 14.01, SET 14.01, CARG 14.01 e USR 14.01: o selo só aparece depois de sair de um campo preenchido, nunca no aviso com o formulário vazio, também no envio de arquivo; o selo do ARQ 14.01 é exceção da página e não vale (revisão dos frames do Figma, 2026-12-09). Depois, o ARQ 14.01 foi corrigido e abre sem o selo (ver "Divergência resolvida" em "Telas e frames do Figma").

### Sessão 2026-12-10

- Q: O aviso flutuante "O rascunho anterior foi descartado." do PROP 14.04 entra como requisito? → A: Sim (DEC-071 q1, FR-017).
- Q: O que acontece quando a cópia da foto ou do arquivo não existe mais no aparelho ao restaurar? → A: Os demais campos voltam, o campo da foto ou do arquivo fica vazio, e o colaborador é avisado para escolher de novo (DEC-071 q2, FR-018; PROP 14.11 e ARQ 14.02).
- Q: O rascunho também é apagado quando a sessão expira e quando outra pessoa entra no mesmo aparelho? → A: Sim; cada pessoa tem os seus rascunhos (FR-016).
- Q: Quando o rascunho vencido sai do aparelho? → A: Na próxima vez que o aplicativo abre, mesmo que o colaborador não volte ao cadastro (FR-011).
- Q: O selo "Rascunho salvo" aparece no rascunho restaurado? → A: Sim, como no PROP 14.03 e no PROP 14.11 (FR-003).

### Sessão 2026-12-11

- Q: Quem liga o mecanismo a cada cadastro? → A: No envio de arquivo, uma spec de continuação da SPEC-001, aberta depois do merge desta spec e do parecer do Jurídico (DEC-095 q1). Nos cadastros de propriedade, setor e cargo e no convite, o rascunho saiu das specs atuais e só volta depois do merge desta, com o parecer (DEC-099 q1).
- Q: No envio de arquivo, quando um ou mais arquivos voltam e um ou mais somem do aparelho, qual é a tela? → A: Vale a tela do ARQ 14.02, com os arquivos que voltaram na lista. O aviso amarelo mostra o número de arquivos que sumiram: "1 arquivo escolhido antes não está mais no aparelho. Escolha de novo." ou "{n} arquivos escolhidos antes não estão mais no aparelho. Escolha de novo." (DEC-103 q1; FR-018). Não há frame novo.
- Q: Nesse caso (parte dos arquivos voltou), a tela mostra o selo "Rascunho salvo", como o PROP 14.11? → A: Não: segue o ARQ 14.02, sem o selo. O ARQ 14.02 também não mostra o selo quando nenhum arquivo volta, e vale o mesmo. Na maior parte dos casos, a pessoa faz uma alteração logo em seguida (escolhe de novo o arquivo que sumiu), e o selo volta a aparecer pela regra do FR-003. O PROP 14.11 continua com o selo (DEC-103 q2; FR-018).
- Q: Quando os campos são guardados, mas a cópia da foto ou do arquivo falha (por exemplo, sem espaço), qual aviso aparece? → A: A mesma faixa amarela do PROP 14.09, com texto próprio, e o selo "Rascunho salvo" continua, porque os campos foram salvos (DEC-103 q3; FR-019). Não há frame novo.
- Q: Como os avisos do rascunho são fechados, se nenhum frame tem botão de fechar? → A: Nenhum tem botão; cada um some sozinho: o aviso flutuante em 5 segundos, e cada faixa quando o problema dela deixa de existir (DEC-103 q4; FR-020). Não há frame novo.

### Sessão 2026-12-13

- Q: O código do mecanismo precisa esperar o parecer do Jurídico? → A: Não; o que espera o parecer é ligar o rascunho a um cadastro real. Esta spec entrega só o mecanismo, testado num formulário de teste, e nenhum dado pessoal é guardado até alguém ligá-lo. O prazo, a cópia de arquivos e os cadastros com rascunho ficam configuráveis, para seguir o que o parecer pedir (DEC-104 q1; FR-013).

### Sessão 2026-12-14

- Q: No ARQ 14.01, que só mostra o plural, qual é o texto do aviso com um arquivo só? → A: O singular: "Encontramos um envio com 1 arquivo, salvo neste celular em 07/12/2026, às 15:40." A partir de dois arquivos, vale o plural do frame (DEC-112 q1).
- Q: O aviso do USR 14.01 ("Há um rascunho do convite para "X" salvo neste celular em 07/12/2026, 15:40.") segue o modelo dos outros cadastros? → A: Sim: "Encontramos um rascunho do convite para "X", salvo neste celular em 07/12/2026, às 15:40.", porque os cinco cadastros usam os mesmos textos (DEC-112 q2; SC-005).

## Dependências entre specs

Specs sem merge na `dev` que este `spec.md` declara como dependência:

- SPEC-001 — Envio e pré-visualização de arquivo: o envio de vários arquivos de uma vez (FR-003 da SPEC-001), de que o FR-005 parte para guardar a cópia dos arquivos escolhidos (ARQ 14.01 a ARQ 14.03) (confirmar na trilha de specs).

## Telas e frames do Figma

Frames da página SPEC 014 — RASCUNHO DOS FORMULÁRIOS, seção Mobile, do arquivo WIREFRAME ([página](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3138-4590)). Os frames trazem os textos e os estados do aviso "Continuar de onde parou?" e do selo "Rascunho salvo", desenhados sobre o cadastro de propriedade e repetidos nos demais cadastros; esta spec não copia propriedades visuais. A tela de cada cadastro e seus demais estados continuam nas páginas das specs de cada módulo.

| Tela | Frames | Estados que se aplicam | Depende de |
| --- | --- | --- | --- |
| Aviso "Continuar de onde parou?" | [PROP 14.01 · Abre vazio com o aviso](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3138-4593), [PROP 14.02 · Lendo o rascunho](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3138-4732), [PROP 14.03 · Rascunho restaurado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3138-4820), [PROP 14.04 · Começou do zero (rascunho descartado)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3138-4932), [PROP 14.11 · Rascunho restaurado, foto não está mais no aparelho](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3342-9047) | Inicial, carregamento, preenchido (restaurado), rascunho descartado, arquivo que sumiu do aparelho | — |
| Selo "Rascunho salvo" e estados | [PROP 14.05 · Vazio, sem selo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3138-5047), [PROP 14.06 · Selo ao sair do campo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3138-5152), [PROP 14.07 · Enviando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3179-41301), [PROP 14.08 · Envio falhou (rascunho mantido)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3138-5381), [PROP 14.09 · Rascunho não pôde ser salvo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3138-5498), [PROP 14.10 · Sem conexão (rascunho salvo)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3138-5608) | Vazio, preenchido, carregamento (envio), erro, offline | — |
| Outros cadastros | [SET 14.01 · Cadastro de setor — Aviso](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3138-5720), [CARG 14.01 · Cadastro de cargo — Aviso](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3138-5818), [ARQ 14.01 · Envio de arquivo — Aviso](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3179-41493), [ARQ 14.02 · Envio de arquivo — Rascunho restaurado, arquivo não está mais no aparelho](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3342-9143), [ARQ 14.03 · Envio de arquivo — Selo "Rascunho salvo"](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3407-6203), [USR 14.01 · Convite de colaborador — Aviso](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3179-41610) | Inicial; no ARQ 14.02, arquivo que sumiu do aparelho | SPEC-001 (confirmar na trilha) |

O selo "Rascunho salvo" é o componente **Selo / Rascunho salvo** da página da spec no WIREFRAME, usado em todos os frames que mostram o selo. Ele ainda não está no Design System publicado (seção 11 da Especificação de UX/UI — Estrutura Organizacional).

> **Divergência resolvida:** vale o que a própria página desenha: a nota da página e os avisos PROP 14.01, SET 14.01, CARG 14.01 e USR 14.01 mostram o aviso sem o selo "Rascunho salvo", e o FR-003 segue igual. O ARQ 14.01 foi corrigido e abre o aviso sem selo, como os outros cadastros (conferido no Figma em 2026-12-10).

> **Divergência do PROP 14.04 (vale a regra):** o frame mostra o selo "Rascunho salvo" com o campo "Hotel Blumenau" ainda em foco, antes de sair dele. Vale o FR-003: ao começar de novo, o rascunho anterior é descartado na primeira letra (FR-007), mas o novo só é gravado, e o selo só aparece, quando o colaborador sai do campo (FR-002). Pedido à UX/UI: tirar o selo do PROP 14.04 ou desenhá-lo depois da saída do campo (DEC-103 q5).

## Cenários de usuário e testes

### História de usuário 1 - Retomar um cadastro de onde parou (Prioridade: P1)

O colaborador começa um cadastro (propriedade, setor, cargo, envio de arquivo ou convite de colaborador), sai antes de concluir, por engano ou por falta de conexão, e ao voltar encontra o que já tinha preenchido.

**Por que esta prioridade**: é o valor do rascunho: evitar que o colaborador perca o que preencheu. Sem esta história, nenhuma das seis Tasks visuais pode concluir seu critério de rascunho.

**Teste independente**: preencher parte de um cadastro, sair, voltar e aceitar o aviso "Continuar de onde parou?" mostra os campos preenchidos de volta.

**Cenários de aceite**:

1. **Dado** um cadastro com campos preenchidos, **quando** o colaborador sai de um campo preenchido, **então** o conteúdo desse campo fica guardado no aparelho e o selo "Rascunho salvo" aparece (PROP 14.06).
2. **Dado** um formulário vazio, **quando** o colaborador toca nos campos sem preencher nada, **então** o selo "Rascunho salvo" não aparece e nada é guardado (PROP 14.05).
3. **Dado** um cadastro com rascunho de até 7 dias, **quando** o colaborador abre o mesmo cadastro de novo, **então** o formulário abre vazio e mostra o aviso "Continuar de onde parou?", sem o selo "Rascunho salvo" (PROP 14.01; nos outros cadastros, SET 14.01, CARG 14.01, ARQ 14.01 e USR 14.01, também sem o selo).
4. **Dado** o aviso "Continuar de onde parou?", **quando** o colaborador o aceita, **então** os campos preenchidos e a foto ou o arquivo escolhidos voltam ao formulário, com o selo "Rascunho salvo" (PROP 14.03).
5. **Dado** um cadastro com rascunho, **quando** o colaborador toca em "Cancelar", **então** sai do cadastro sem pedir confirmação e o rascunho é mantido.
6. **Dado** um cadastro de propriedade com foto escolhida, **quando** o colaborador volta e aceita o aviso, **então** a foto escolhida volta junto com os campos (PROP 14.03).
7. **Dado** um rascunho cuja cópia da foto ou de algum arquivo não existe mais no aparelho, **quando** o colaborador aceita o aviso, **então** os demais campos e arquivos voltam, o campo da foto ou do arquivo que sumiu fica vazio, e o colaborador é avisado para escolher de novo (DEC-071 q2; PROP 14.11 e ARQ 14.02).

---

### História de usuário 2 - Começar de novo descarta o rascunho (Prioridade: P1)

O colaborador que não quer retomar começa a preencher o formulário vazio, e o rascunho anterior deixa de existir, sem botão para limpar o formulário.

**Por que esta prioridade**: sem ela, um rascunho antigo ficaria guardado indefinidamente no aparelho, inclusive com dados pessoais.

**Teste independente**: com um rascunho existente, preencher um campo do formulário vazio sem aceitar o aviso apaga o rascunho anterior.

**Cenários de aceite**:

1. **Dado** o formulário vazio com o aviso "Continuar de onde parou?", **quando** o colaborador começa a preencher um campo sem aceitar o aviso, **então** o rascunho anterior, com a cópia do arquivo ou da foto, é descartado, o aviso flutuante "O rascunho anterior foi descartado." aparece e um novo rascunho passa a ser formado (DEC-071 q1; PROP 14.04).
2. **Dado** um cadastro concluído com sucesso, **quando** o colaborador volta ao mesmo cadastro, **então** não há rascunho para retomar: ele foi apagado quando o servidor confirmou o cadastro (FR-010).
3. **Dado** um cadastro cujo envio falhou, **quando** o colaborador volta ao mesmo cadastro, **então** o rascunho continua disponível (PROP 14.08, FR-010).
4. **Dado** rascunhos de vários tipos de cadastro, **quando** o colaborador sai da conta, a sessão dele expira ou outra pessoa entra no mesmo aparelho, **então** todos os rascunhos dele, com as cópias de fotos e arquivos, são apagados do aparelho, e a outra pessoa não vê nenhum deles (FR-016).

---

### História de usuário 3 - Rascunho que vence é apagado (Prioridade: P1)

O rascunho vale por 7 dias contados da última alteração; depois disso não é oferecido e os dados saem do aparelho.

**Por que esta prioridade**: o rascunho guarda dados pessoais e cópia de arquivos no aparelho, então a validade é uma exigência de proteção de dados (LGPD), e não só de conveniência.

**Teste independente**: com um rascunho de mais de 7 dias, abrir o cadastro não mostra o aviso e nada do rascunho permanece no aparelho.

**Cenários de aceite**:

1. **Dado** um rascunho sem alteração há mais de 7 dias, **quando** o colaborador abre o cadastro, **então** o aviso "Continuar de onde parou?" não aparece e o formulário abre vazio.
2. **Dado** um rascunho vencido, **quando** o aplicativo é aberto de novo, mesmo sem o colaborador voltar ao cadastro, **então** os dados salvos, inclusive dados pessoais e a cópia do arquivo ou da foto, são apagados do aparelho.

---

### História de usuário 4 - Um mecanismo único para todos os formulários de cadastro (Prioridade: P2)

Quem constrói cada formulário de cadastro usa o mesmo mecanismo, sem reescrever a lógica de salvar, restaurar, expirar e limpar em cada tela.

**Por que esta prioridade**: o mecanismo é a base das seis Tasks visuais, mas a entrega de valor ao colaborador é a P1; esta história garante que o comportamento seja idêntico nos cinco cadastros.

**Teste independente**: o mecanismo é exercitado por testes automatizados com formulários de teste, sem depender das telas finais.

**Cenários de aceite**:

1. **Dado** os cadastros de propriedade, setor, cargo, envio de arquivo e convite de colaborador, **quando** cada um usa o mecanismo, **então** há um rascunho por tipo de cadastro e um não interfere no outro.
2. **Dado** a edição de um registro existente, **quando** o colaborador toca em "Cancelar", **então** o comportamento continua o de hoje ("Descartar alterações?"), sem rascunho: o rascunho não vale para edições.

### Casos de borda

- O que acontece quando o aparelho está sem conexão? O rascunho é local e continua salvo e restaurável, sem depender da rede (PROP 14.10).
- O que acontece quando o aparelho não tem espaço para guardar a cópia do arquivo ou da foto? Os campos continuam guardados, a foto ou o arquivo fica escolhido para o envio, o selo "Rascunho salvo" continua, e a faixa amarela do PROP 14.09 mostra um texto próprio (FR-019). A falha ao guardar o rascunho inteiro tem o aviso do PROP 14.09.
- O que acontece quando há rascunho e o colaborador abre outro tipo de cadastro? Cada tipo tem seu próprio rascunho, e nenhum é afetado.
- O que acontece quando o cadastro é concluído com sucesso, ou o envio falha? O rascunho só é removido quando o servidor confirma o cadastro; uma falha no envio o mantém (FR-010).
- O que acontece quando o arquivo escolhido já não existe no aparelho ao restaurar? Os demais campos voltam, o campo do arquivo fica vazio e o colaborador é avisado (FR-018; PROP 14.11 e ARQ 14.02).
- O que acontece com os 7 dias quando o rascunho é alterado de novo? A contagem recomeça a cada alteração (FR-009).
- O que acontece quando o colaborador sai da conta, a sessão expira ou outra pessoa entra no mesmo aparelho com rascunhos guardados? Todos os rascunhos de quem saiu são apagados, com as cópias de fotos e arquivos, e cada pessoa só vê os seus (FR-016).

## Estados da interface

Aplica-se ao aviso "Continuar de onde parou?" e ao selo "Rascunho salvo" nos cadastros. A tela de cada cadastro e seus demais estados continuam como nas Tasks visuais e nas especificações de UX/UI.

| Estado | Como o rascunho se apresenta |
| --- | --- |
| Inicial | O formulário abre vazio; se há rascunho válido, mostra o aviso "Continuar de onde parou?", sem o selo "Rascunho salvo" (PROP 14.01). Sem rascunho, abre vazio e sem aviso |
| Carregamento | Enquanto o rascunho é lido do aparelho, o formulário não é preenchido nem o aviso é exibido de forma instável (PROP 14.02). Durante o envio do cadastro, o selo continua (PROP 14.07) |
| Vazio | Formulário vazio: o selo "Rascunho salvo" não aparece (PROP 14.05) |
| Preenchido | Ao sair de um campo preenchido, o selo "Rascunho salvo" aparece (PROP 14.06); no rascunho restaurado, o selo também aparece (PROP 14.03 e 14.11), salvo no envio de arquivo em que algum arquivo sumiu do aparelho (ARQ 14.02) |
| Sucesso | Cadastro concluído: o rascunho é removido |
| Erro | Falha ao guardar ou ler o rascunho: o cadastro segue funcionando sem o rascunho, com o aviso do PROP 14.09. Falha só ao guardar a cópia da foto ou do arquivo: os campos ficam guardados, com o selo e a faixa do PROP 14.09 com o texto do FR-019. Falha no envio do cadastro: o rascunho é mantido (PROP 14.08). Foto ou arquivo que sumiu do aparelho ao restaurar: aviso do PROP 14.11 e do ARQ 14.02 |
| Indisponível | O rascunho não depende do servidor; não se aplica |
| Sem permissão | Não se aplica ao rascunho: ele só existe para quem consegue abrir o cadastro, e a permissão do cadastro continua a de cada módulo |
| Confirmação | O cadastro não pede confirmação ao cancelar e mantém o rascunho; a confirmação "Descartar alterações?" vale só para a edição, sem rascunho |
| Offline | O rascunho é salvo e restaurado normalmente sem conexão (PROP 14.10) |

Os frames de cada estado estão em "Telas e frames do Figma". O selo é o componente **Selo / Rascunho salvo** da página da spec, ainda fora do Design System publicado.

## Requisitos

### Requisitos funcionais

- **FR-001**: O aplicativo DEVE guardar o rascunho no aparelho, e não no servidor, sem alterar nenhum contrato.
- **FR-002**: O aplicativo DEVE salvar o rascunho a cada campo: quando o colaborador sai de um campo preenchido, o conteúdo desse campo é guardado.
- **FR-003**: O aplicativo DEVE mostrar o selo "Rascunho salvo" quando o colaborador sai de um campo preenchido e NÃO DEVE mostrá-lo com o formulário vazio, nem enquanto o aviso "Continuar de onde parou?" está aberto com o formulário vazio, em todos os cadastros, o envio de arquivo incluído (PROP 14.01, 14.05 e 14.06). O selo DEVE aparecer também no rascunho restaurado (PROP 14.03 e 14.11), salvo no envio de arquivo em que um ou mais arquivos sumiram do aparelho (FR-018, ARQ 14.02).
- **FR-004**: O aplicativo DEVE manter um único rascunho por pessoa e por tipo de cadastro: propriedade, setor, cargo, envio de arquivo e convite de colaborador, sem interferência entre eles.
- **FR-005**: O aplicativo DEVE guardar, junto com o rascunho, uma cópia da foto (cadastro de propriedade) ou dos arquivos escolhidos (envio de arquivo, que aceita vários arquivos de uma vez, FR-003 da SPEC-001).
- **FR-006**: Ao abrir um cadastro que tem rascunho válido, o formulário DEVE abrir vazio e mostrar o aviso "Continuar de onde parou?"; o formulário só DEVE ser preenchido se o colaborador aceitar o aviso (PROP 14.01 e 14.03).
- **FR-007**: Se o colaborador começar a preencher o formulário vazio sem aceitar o aviso, o rascunho anterior DEVE ser descartado, com a cópia da foto ou do arquivo. NÃO DEVE existir botão para limpar o formulário.
- **FR-008**: "Cancelar" nos cadastros DEVE sair do cadastro sem pedir confirmação e manter o rascunho. Nas edições, "Cancelar" DEVE continuar saindo sem salvar, com a confirmação "Descartar alterações?", e a edição NÃO tem rascunho.
- **FR-009**: O rascunho DEVE valer por 7 dias contados da última alteração, e cada alteração recomeça a contagem; depois disso NÃO DEVE ser oferecido e DEVE ser apagado do aparelho, inclusive dados pessoais e a cópia da foto ou do arquivo.
- **FR-010**: O rascunho DEVE ser removido, com a cópia da foto ou dos arquivos, quando o servidor confirmar o cadastro. Se o envio do cadastro falhar, o rascunho NÃO DEVE ser removido.
- **FR-011**: Nenhum dado pessoal nem arquivo DEVE permanecer no aparelho depois da validade do rascunho nem depois de ele ser descartado. O rascunho vencido DEVE ser apagado na próxima vez que o aplicativo abre, mesmo que o colaborador não volte ao cadastro.
- **FR-012**: O mecanismo DEVE ser reutilizável pelos formulários de cadastro dos módulos Estrutura Organizacional, Usuários e Arquivos, de modo que cada formulário apenas o ligue, e DEVE ter testes automatizados que cubram salvar, restaurar, expirar, limpar e "Cancelar".
- **FR-013**: Nenhum cadastro DEVE guardar rascunho antes do parecer de LGPD do Jurídico; o mecanismo PODE ser implementado antes dele, sem ficar ligado a nenhum cadastro (DEC-104 q1). O parecer é sobre guardar no aparelho, por até 7 dias, os dados pessoais dos cadastros (contato da propriedade; e-mail e data de admissão de outra pessoa no convite) e a cópia das fotos e dos arquivos escolhidos. PENDENTE: parecer do Jurídico, pedido na DOC-056 q5. O prazo da validade, a cópia da foto e dos arquivos e os cadastros que têm rascunho DEVEM poder mudar sem refazer o mecanismo. Se o parecer pedir mudança, ela é feita antes de ligar o primeiro cadastro.
- **FR-014**: O rascunho do aplicativo NÃO DEVE conter regra de negócio do servidor; a validação do cadastro continua valendo no envio.
- **FR-015**: O autocadastro do colaborador (Usuários, SPEC-017) NÃO DEVE ter rascunho; o rascunho vale só para os cinco tipos de cadastro do FR-004.
- **FR-016**: Ao sair da conta (logout), quando a sessão expira e quando outra pessoa entra no mesmo aparelho, o aplicativo DEVE apagar todos os rascunhos de quem saiu, com as cópias de fotos e arquivos. Cada pessoa tem os seus rascunhos, e nenhuma vê os de outra.
- **FR-017**: Quando o rascunho anterior é descartado porque o colaborador começou a preencher o formulário vazio (FR-007), o aplicativo DEVE mostrar o aviso flutuante "O rascunho anterior foi descartado." (DEC-071 q1; PROP 14.04).
- **FR-018**: Ao aceitar o aviso "Continuar de onde parou?", se a cópia da foto ou de algum arquivo não existir mais no aparelho, os demais campos e arquivos DEVEM voltar, o campo da foto ou do arquivo que sumiu DEVE ficar vazio, e o aplicativo DEVE avisar o colaborador para escolher de novo (DEC-071 q2; PROP 14.11 e ARQ 14.02). No envio de arquivo, quando um ou mais arquivos voltam e um ou mais somem, vale a tela do ARQ 14.02 com os arquivos que voltaram na lista, e o aviso amarelo DEVE mostrar o número de arquivos que sumiram: "1 arquivo escolhido antes não está mais no aparelho. Escolha de novo." ou "{n} arquivos escolhidos antes não estão mais no aparelho. Escolha de novo." (DEC-103 q1). No envio de arquivo, quando some um arquivo ou mais, voltem outros ou não, a tela segue o ARQ 14.02 e abre sem o selo "Rascunho salvo", que aparece na próxima alteração, como manda o FR-003; esta é uma exceção ao selo no rascunho restaurado (DEC-103 q2).
- **FR-019**: Se os campos forem guardados, mas a cópia da foto ou dos arquivos falhar (por exemplo, por falta de espaço no aparelho), o aplicativo DEVE manter os campos guardados e a foto ou os arquivos escolhidos para o envio, manter o selo "Rascunho salvo" e mostrar, na faixa amarela do PROP 14.09, "Não foi possível guardar a foto neste celular. Os outros dados do rascunho foram salvos." (cadastro de propriedade) ou "Não foi possível guardar os arquivos neste celular. Os outros dados do rascunho foram salvos." (envio de arquivo). Textos como proposta, até a UX/UI confirmar (DEC-103 q3).
- **FR-020**: Nenhum aviso do rascunho DEVE ter botão de fechar; cada um DEVE sumir sozinho: o aviso flutuante "O rascunho anterior foi descartado." (PROP 14.04), 5 segundos depois de aparecer; o aviso do arquivo que sumiu (PROP 14.11 e ARQ 14.02), quando o colaborador escolhe a foto ou os arquivos de novo ou sai da tela; o aviso de falha ao guardar (PROP 14.09), quando a próxima gravação dá certo; o de falha só na cópia (FR-019), quando a cópia da foto ou dos arquivos dá certo ou o colaborador tira a foto ou os arquivos do campo; o aviso de envio que falhou (PROP 14.08), quando o colaborador toca em "Tentar novamente" ou sai da tela; o aviso de sem internet (PROP 14.10), quando a conexão volta (DEC-103 q4).

### Fora do escopo

- O indicador visual "Rascunho salvo" e qualquer elemento visual, e ligar o mecanismo em cada formulário: ficam para depois do merge desta spec e do parecer do Jurídico. No envio de arquivo, numa spec de continuação da SPEC-001 (DEC-095 q1). Na propriedade, no setor, no cargo e no convite, as specs atuais (SPEC-005, 006, 007 e 015) saem sem rascunho, e cada módulo o liga depois (DEC-099 q1 e q2).
- Rascunho no servidor, operação de backend, ADR ou mudança de contrato: não há, porque o rascunho é local.
- Rascunho para edição de registros, para o autocadastro do colaborador (FR-015) e para formulários que não sejam de cadastro.

### Entidades principais

- **Rascunho**: o que o colaborador já preencheu num cadastro, identificado pela pessoa e pelo tipo de cadastro; guarda os valores dos campos, a cópia da foto ou do arquivo escolhido (quando houver) e o momento da última alteração, a partir do qual contam os 7 dias. Existe no máximo um por pessoa e por tipo de cadastro.
- **Tipo de cadastro**: propriedade, setor, cargo, envio de arquivo e convite de colaborador.

## Critérios de sucesso

### Resultados mensuráveis

- **SC-001**: Em 100% dos cadastros que usam o mecanismo, reabrir o cadastro em até 7 dias da última alteração e aceitar o aviso devolve todos os campos preenchidos antes de sair, inclusive a foto ou o arquivo escolhido.
- **SC-002**: Em 100% dos casos, um rascunho com mais de 7 dias não é oferecido, e nenhum dado pessoal nem cópia de arquivo dele permanece no aparelho.
- **SC-003**: Em 100% dos casos de "Cancelar" nos cadastros, o colaborador sai sem confirmação e o rascunho continua disponível; nas edições, nenhum rascunho é criado.
- **SC-004**: Concluir um cadastro, sair da conta ou começar de novo sem aceitar o aviso deixa o aparelho sem o rascunho anterior em 100% dos casos.
- **SC-005**: Os cinco cadastros se comportam de forma idêntica quanto a salvar, retomar, expirar e descartar, verificado pelos mesmos testes automatizados. Única exceção: no envio de arquivo em que algum arquivo sumiu do aparelho, o selo não aparece ao restaurar (FR-018, DEC-103 q2).

## Premissas

- Valem as decisões de 2026-10-29 registradas na TASK-DOC-056 e nas seções citadas das especificações de UX/UI; esta spec não as reabre.
- Esta spec cobre o mecanismo e o comportamento que ele produz para o colaborador (retomar, expirar, descartar, "Cancelar"). Ligar o mecanismo a cada formulário e desenhar o selo ficam para depois desta spec (ver "Fora do escopo").
- O rascunho existe só nos cadastros em etapas e no envio e no convite, que seguem os mesmos padrões; as edições não têm rascunho.
- O rascunho fica no aparelho do colaborador, isolado por pessoa e por tipo de cadastro; se outra pessoa entra no mesmo aparelho, os rascunhos de quem saiu são apagados (FR-016).
- Na versão web, o rascunho guarda só os campos, sem a cópia da foto ou dos arquivos; ao restaurar um rascunho que tinha arquivo, vale o FR-018, com a mesma mensagem do celular (DEC-103 q6).
- Depende da avaliação de LGPD do Jurídico sobre guardar dados pessoais e arquivos no aparelho por até 7 dias, pendente nas três especificações de UX/UI, e que deve acontecer antes de ligar o rascunho ao primeiro cadastro (FR-013, PENDENTE).

## Perguntas em aberto

1. Resolvida: o parecer do Jurídico é PENDENTE e bloqueia só a ligação do rascunho aos cadastros (FR-013).
2. Resolvida: ver FR-009, FR-010 e FR-016.
3. Resolvida: o autocadastro não tem rascunho (FR-015).
