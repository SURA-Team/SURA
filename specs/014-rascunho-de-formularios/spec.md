# Especificação da funcionalidade: Rascunho dos formulários

**Branch da spec**: `docs/SPEC-014-rascunho-de-formularios`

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
- Tasks visuais que dependem do mecanismo e ligam o rascunho a cada formulário, fora desta spec: [TASK-ORG-030](../../docs/09-tasks/frontend/task-org-030-atualizar-o-cadastro-de-propriedade.md), [TASK-ORG-037](../../docs/09-tasks/frontend/task-org-037-atualizar-o-cadastro-de-setor.md), [TASK-ORG-042](../../docs/09-tasks/frontend/task-org-042-atualizar-o-cadastro-de-cargo.md), [TASK-ORG-049](../../docs/09-tasks/frontend/task-org-049-ajustar-os-cadastros-de-setor-e-de-cargo-sem-vinculos.md), [TASK-ARQ-009](../../docs/09-tasks/frontend/task-arq-009-atualizar-o-envio-de-arquivo.md) e [TASK-USER-024](../../docs/09-tasks/frontend/task-user-024-atualizar-o-convite-de-colaborador.md).
- [Constituição do SURA](../../.specify/memory/constitution.md), princípios IV (LGPD), VII (telas e estados) e VIII (cliente sem regra de negócio no servidor).
- Não há ADR nem mudança de contrato: o rascunho fica no aparelho (decisão de 2026-10-29 na seção 4.5 da especificação de Estrutura Organizacional).

## Cenários de usuário e testes

### História de usuário 1 - Retomar um cadastro de onde parou (Prioridade: P1)

O colaborador começa um cadastro (propriedade, setor, cargo, envio de arquivo ou convite de colaborador), sai antes de concluir, por engano ou por falta de conexão, e ao voltar encontra o que já tinha preenchido.

**Por que esta prioridade**: é o valor do rascunho: evitar que o colaborador perca o que preencheu. Sem esta história, nenhuma das seis Tasks visuais pode concluir seu critério de rascunho.

**Teste independente**: preencher parte de um cadastro, sair, voltar e aceitar o aviso "Continuar de onde parou?" mostra os campos preenchidos de volta.

**Cenários de aceite**:

1. **Dado** um cadastro com campos preenchidos, **quando** o colaborador sai de um campo preenchido, **então** o conteúdo desse campo fica guardado no aparelho e o selo "Rascunho salvo" aparece.
2. **Dado** um formulário vazio, **quando** o colaborador toca nos campos sem preencher nada, **então** o selo "Rascunho salvo" não aparece e nada é guardado.
3. **Dado** um cadastro com rascunho de até 7 dias, **quando** o colaborador abre o mesmo cadastro de novo, **então** o formulário abre vazio e mostra o aviso "Continuar de onde parou?".
4. **Dado** o aviso "Continuar de onde parou?", **quando** o colaborador o aceita, **então** os campos preenchidos e a foto ou o arquivo escolhidos voltam ao formulário.
5. **Dado** um cadastro com rascunho, **quando** o colaborador toca em "Cancelar", **então** sai do cadastro sem pedir confirmação e o rascunho é mantido.
6. **Dado** um cadastro de propriedade com foto escolhida, **quando** o colaborador volta e aceita o aviso, **então** a foto escolhida volta junto com os campos.

---

### História de usuário 2 - Começar de novo descarta o rascunho (Prioridade: P1)

O colaborador que não quer retomar começa a preencher o formulário vazio, e o rascunho anterior deixa de existir, sem botão para limpar o formulário.

**Por que esta prioridade**: sem ela, um rascunho antigo ficaria guardado indefinidamente no aparelho, inclusive com dados pessoais.

**Teste independente**: com um rascunho existente, preencher um campo do formulário vazio sem aceitar o aviso apaga o rascunho anterior.

**Cenários de aceite**:

1. **Dado** o formulário vazio com o aviso "Continuar de onde parou?", **quando** o colaborador começa a preencher um campo sem aceitar o aviso, **então** o rascunho anterior, com a cópia do arquivo ou da foto, é descartado e um novo rascunho passa a ser formado.
2. **Dado** um cadastro concluído com sucesso, **quando** o colaborador volta ao mesmo cadastro, **então** não há rascunho para retomar (ver a pergunta 2 sobre o momento exato da limpeza).

---

### História de usuário 3 - Rascunho que vence é apagado (Prioridade: P1)

O rascunho vale por 7 dias; depois disso não é oferecido e os dados saem do aparelho.

**Por que esta prioridade**: o rascunho guarda dados pessoais e cópia de arquivos no aparelho, então a validade é uma exigência de proteção de dados (LGPD), e não só de conveniência.

**Teste independente**: com um rascunho de mais de 7 dias, abrir o cadastro não mostra o aviso e nada do rascunho permanece no aparelho.

**Cenários de aceite**:

1. **Dado** um rascunho com mais de 7 dias, **quando** o colaborador abre o cadastro, **então** o aviso "Continuar de onde parou?" não aparece e o formulário abre vazio.
2. **Dado** um rascunho vencido, **quando** o aplicativo o encontra, **então** os dados salvos, inclusive dados pessoais e a cópia do arquivo ou da foto, são apagados do aparelho.

---

### História de usuário 4 - Um mecanismo único para todos os formulários de cadastro (Prioridade: P2)

Quem constrói cada formulário de cadastro usa o mesmo mecanismo, sem reescrever a lógica de salvar, restaurar, expirar e limpar em cada tela.

**Por que esta prioridade**: o mecanismo é a base das seis Tasks visuais, mas a entrega de valor ao colaborador é a P1; esta história garante que o comportamento seja idêntico nos cinco cadastros.

**Teste independente**: o mecanismo é exercitado por testes automatizados com formulários de teste, sem depender das telas finais.

**Cenários de aceite**:

1. **Dado** os cadastros de propriedade, setor, cargo, envio de arquivo e convite de colaborador, **quando** cada um usa o mecanismo, **então** há um rascunho por tipo de cadastro e um não interfere no outro.
2. **Dado** a edição de um registro existente, **quando** o colaborador toca em "Cancelar", **então** o comportamento continua o de hoje ("Descartar alterações?"), sem rascunho: o rascunho não vale para edições.

### Casos de borda

- O que acontece quando o aparelho está sem conexão? O rascunho é local e continua salvo e restaurável, sem depender da rede.
- O que acontece quando o aparelho não tem espaço para guardar a cópia do arquivo ou da foto? Não há decisão registrada; o plano deve propor o tratamento, e o colaborador não pode perder o que já digitou por causa da falha ao guardar o arquivo.
- O que acontece quando há rascunho e o colaborador abre outro tipo de cadastro? Cada tipo tem seu próprio rascunho, e nenhum é afetado.
- O que acontece quando o cadastro é concluído com sucesso, ou o envio falha? Concluir remove o rascunho; falhar não pode apagá-lo (ver a pergunta 2).
- O que acontece quando o arquivo escolhido já não existe no aparelho ao restaurar? O plano deve definir o aviso ao colaborador, sem perder os demais campos.
- O que acontece com os 7 dias quando o rascunho é alterado de novo? Ver a pergunta 2.

## Estados da interface

Aplica-se ao aviso "Continuar de onde parou?" e ao selo "Rascunho salvo" nos cadastros. A tela de cada cadastro e seus demais estados continuam como nas Tasks visuais e nas especificações de UX/UI.

| Estado | Como o rascunho se apresenta |
| --- | --- |
| Inicial | O formulário abre vazio; se há rascunho válido, mostra o aviso "Continuar de onde parou?". Sem rascunho, abre vazio e sem aviso |
| Carregamento | Enquanto o rascunho é lido do aparelho, o formulário não deve ser preenchido nem o aviso exibido de forma instável; o tratamento visual não tem frame (ver "Pendências de UX") |
| Vazio | Formulário vazio: o selo "Rascunho salvo" não aparece |
| Preenchido | Ao sair de um campo preenchido, o selo "Rascunho salvo" aparece |
| Sucesso | Cadastro concluído: o rascunho é removido |
| Erro | Falha ao guardar ou ler o rascunho: o cadastro segue funcionando sem o rascunho; o texto do aviso ao colaborador não está definido (ver "Pendências de UX") |
| Indisponível | O rascunho não depende do servidor; não se aplica |
| Sem permissão | Não se aplica ao rascunho: ele só existe para quem consegue abrir o cadastro, e a permissão do cadastro continua a de cada módulo |
| Confirmação | O cadastro não pede confirmação ao cancelar e mantém o rascunho; a confirmação "Descartar alterações?" vale só para a edição, sem rascunho |
| Offline | O rascunho é salvo e restaurado normalmente sem conexão |

**Frames do Figma:** o aviso "Continuar de onde parou?" não tem frame (decisão de UX pendente). O selo "Rascunho salvo" é um frame solto, sem componente do Design System definido. Os frames dos cadastros, onde o selo e o aviso aparecem, são os do acervo: [PROP 02.1 · Dados básicos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-7689), [SET 02.1](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-11476), [CARG 02.1](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-13826), [ARQ 02.1 · Arquivo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2101-3974) e, para o convite, os frames de USR indicados na especificação de Usuários. Os frames foram tomados das especificações do acervo; esta spec não copia propriedades visuais.

### Pendências de UX (não bloqueiam a descrição do comportamento)

- Os textos e as ações do aviso "Continuar de onde parou?", que não tem frame, e o seu estado de carregamento (pendência já registrada na seção 4.5 da especificação de Estrutura Organizacional).
- Os frames que mostram o selo "Rascunho salvo" com o formulário vazio e durante o envio precisam ser ajustados.
- O componente do Design System do selo "Rascunho salvo".

## Requisitos

### Requisitos funcionais

- **FR-001**: O aplicativo DEVE guardar o rascunho no aparelho, e não no servidor, sem alterar nenhum contrato.
- **FR-002**: O aplicativo DEVE salvar o rascunho a cada campo: quando o colaborador sai de um campo preenchido, o conteúdo desse campo é guardado.
- **FR-003**: O aplicativo DEVE mostrar o selo "Rascunho salvo" quando o colaborador sai de um campo preenchido e NÃO DEVE mostrá-lo com o formulário vazio.
- **FR-004**: O aplicativo DEVE manter um único rascunho por tipo de cadastro: propriedade, setor, cargo, envio de arquivo e convite de colaborador, sem interferência entre eles.
- **FR-005**: O aplicativo DEVE guardar, junto com o rascunho, uma cópia da foto (cadastro de propriedade) ou do arquivo escolhido (envio de arquivo).
- **FR-006**: Ao abrir um cadastro que tem rascunho válido, o formulário DEVE abrir vazio e mostrar o aviso "Continuar de onde parou?"; o formulário só DEVE ser preenchido se o colaborador aceitar o aviso.
- **FR-007**: Se o colaborador começar a preencher o formulário vazio sem aceitar o aviso, o rascunho anterior DEVE ser descartado, com a cópia da foto ou do arquivo. NÃO DEVE existir botão para limpar o formulário.
- **FR-008**: "Cancelar" nos cadastros DEVE sair do cadastro sem pedir confirmação e manter o rascunho. Nas edições, "Cancelar" DEVE continuar saindo sem salvar, com a confirmação "Descartar alterações?", e a edição NÃO tem rascunho.
- **FR-009**: O rascunho DEVE valer por 7 dias; depois disso NÃO DEVE ser oferecido e DEVE ser apagado do aparelho, inclusive dados pessoais e a cópia da foto ou do arquivo.
- **FR-010**: Concluir o cadastro DEVE remover o rascunho (momento exato na pergunta 2).
- **FR-011**: Nenhum dado pessoal nem arquivo DEVE permanecer no aparelho depois da validade do rascunho nem depois de ele ser descartado.
- **FR-012**: O mecanismo DEVE ser reutilizável pelos formulários de cadastro dos módulos Estrutura Organizacional, Usuários e Arquivos, de modo que cada formulário apenas o ligue, e DEVE ter testes automatizados que cubram salvar, restaurar, expirar, limpar e "Cancelar".
- **FR-013**: O rascunho NÃO DEVE ser iniciado nem consumido antes de concluída a avaliação de LGPD do Jurídico (ver a pergunta 1).
- **FR-014**: O rascunho do aplicativo NÃO DEVE conter regra de negócio do servidor; a validação do cadastro continua valendo no envio.
- **FR-015**: [NEEDS CLARIFICATION: o autocadastro do colaborador (Usuários) tem rascunho? A decisão de 2026-10-29 não trata dele e os frames não mostram o selo "Rascunho salvo" (UX)]

### Fora do escopo

- O indicador visual "Rascunho salvo" e qualquer elemento visual, e ligar o mecanismo em cada formulário: ficam nas Tasks visuais ORG-030, 037, 042, 049, ARQ-009 e USER-024 (ou nas specs que as substituírem).
- Rascunho no servidor, operação de backend, ADR ou mudança de contrato: não há, porque o rascunho é local.
- Rascunho para edição de registros e para formulários que não sejam de cadastro.

### Entidades principais

- **Rascunho**: o que o colaborador já preencheu num cadastro, identificado pelo tipo de cadastro; guarda os valores dos campos, a cópia da foto ou do arquivo escolhido (quando houver) e o momento de criação ou de alteração, a partir do qual contam os 7 dias (ver a pergunta 2). Existe no máximo um por tipo de cadastro.
- **Tipo de cadastro**: propriedade, setor, cargo, envio de arquivo e convite de colaborador.

## Critérios de sucesso

### Resultados mensuráveis

- **SC-001**: Em 100% dos cadastros que usam o mecanismo, reabrir o cadastro em até 7 dias e aceitar o aviso devolve todos os campos preenchidos antes de sair, inclusive a foto ou o arquivo escolhido.
- **SC-002**: Em 100% dos casos, um rascunho com mais de 7 dias não é oferecido, e nenhum dado pessoal nem cópia de arquivo dele permanece no aparelho.
- **SC-003**: Em 100% dos casos de "Cancelar" nos cadastros, o colaborador sai sem confirmação e o rascunho continua disponível; nas edições, nenhum rascunho é criado.
- **SC-004**: Concluir um cadastro ou começar de novo sem aceitar o aviso deixa o aparelho sem o rascunho anterior em 100% dos casos.
- **SC-005**: Os cinco cadastros se comportam de forma idêntica quanto a salvar, retomar, expirar e descartar, verificado pelos mesmos testes automatizados.

## Premissas

- Valem as decisões de 2026-10-29 registradas na TASK-DOC-056 e nas seções citadas das especificações de UX/UI; esta spec não as reabre.
- Esta spec cobre o mecanismo e o comportamento que ele produz para o colaborador (retomar, expirar, descartar, "Cancelar"). Ligar o mecanismo a cada formulário e o desenho do selo continuam nas Tasks visuais citadas, que dependem desta spec.
- O rascunho existe só nos cadastros em etapas e no envio e no convite, que seguem os mesmos padrões; as edições não têm rascunho.
- O rascunho fica no aparelho do colaborador, isolado por tipo de cadastro; o aparelho é de uso do próprio colaborador.
- Depende da avaliação de LGPD do Jurídico sobre guardar dados pessoais e arquivos no aparelho por até 7 dias, pendente nas três especificações de UX/UI, e que deve acontecer antes da implementação (pergunta 1).

## Perguntas em aberto

1. [NEEDS CLARIFICATION: o Jurídico avaliou, sob a LGPD, guardar no aparelho por até 7 dias os dados pessoais preenchidos nos cadastros (contato da propriedade; e-mail e data de admissão de outra pessoa no convite) e a cópia dos arquivos e fotos escolhidos? Qual foi o resultado? A avaliação precisa acontecer antes da implementação]
2. [NEEDS CLARIFICATION: a partir de quando contam os 7 dias (da criação do rascunho ou da última alteração), o rascunho é apagado ao concluir o cadastro e ao sair da conta (logout)? E o que acontece com o rascunho quando o envio do cadastro falha?]
3. [NEEDS CLARIFICATION: o autocadastro do colaborador (Usuários) tem rascunho, já que a decisão de 2026-10-29 não trata dele e os frames não mostram o selo "Rascunho salvo"?]
