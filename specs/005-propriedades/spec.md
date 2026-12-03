# Especificação da funcionalidade: Propriedades — detalhe, edição, inativação, CEP e situação

**Branch da spec**: `docs/SPEC-005-propriedades`

**Tarefa no Suricato**: SPEC-005 — Propriedades: detalhe, edição, inativação, CEP e situação

**Criada em**: 2026-11-23

**Entrada**: descrição de quem pediu: "Propriedades: detalhe, edição, inativação, CEP e situação. Use o número 005 e o nome curto `propriedades` (pasta specs/005-propriedades/). Use como base as Tasks TASK-ORG-031, TASK-ORG-032, TASK-ORG-051, TASK-ORG-052, TASK-ORG-065, TASK-DOC-060 (docs/09-tasks/), a referência FEAT-ORG-001 e as decisões já registradas no acervo. Descreva só o que ainda falta fazer, sem repetir o que já está entregue."

## Referências do acervo

Esta spec descreve só o que ainda falta. O comportamento já decidido e entregue fica nos documentos abaixo e não é copiado aqui.

- [FEAT-ORG-001 — Cadastro e manutenção de propriedades](../../docs/03-modulos/estrutura-organizacional/features/feat-org-001-cadastro-e-manutencao-de-propriedades.md): fluxos de cadastrar, listar, consultar, editar e inativar, e os critérios de aceite da feature.
- [Regras de Negócio — Estrutura Organizacional](../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md): `RN-ORG-03`, `RN-ORG-08`, `RN-ORG-10`, `RN-ORG-13`, `RN-ORG-16`, `RN-ORG-24` a `RN-ORG-26`, `RN-ORG-163`, `RN-ORG-198` e `RN-ORG-199`.
- [ADR-037 — Propriedade só Ativa e Inativa](../../docs/02-arquitetura/adrs/ADR-037-propriedade-so-ativa-e-inativa.md) (decisão DOC-059 e DEC-013 do Tech Lead).
- [ADR-027 — Consulta de endereço por CEP com ViaCEP](../../docs/02-arquitetura/adrs/ADR-027-consulta-de-endereco-por-cep-com-viacep.md) e a decisão DOC-058 do Suricato (TASK-DOC-058): endereço dividido em partes e consulta feita pelo Serviço de Estrutura Organizacional.
- [ADR-017 — Presença e vínculo de setores](../../docs/02-arquitetura/adrs/ADR-017-presenca-e-vinculo-setores.md): tipo imutável e controle de edição concorrente.
- [Especificação de UX/UI — Estrutura Organizacional](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md): seções 4.2 e 4.3 (estados e conflito), 5.1 (filtro de Região), 5.2.1 (CEP), 5.3 (detalhe), 5.4 (edição) e 5.5 (inativação).
- [Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml): contrato oficial; o que for alterado entra no PR da spec e do plano (constituição, princípio II).
- [SPEC-021 — Validação de CNPJ, CEP e telefone](../021-validacao-de-cnpj-cep-e-telefone/spec.md): formato do CNPJ, do CEP e do telefone da propriedade no cadastro e na edição, com a recusa no servidor. Esta spec usa essas regras e não as repete.
- [SPEC-020 — Escopo das permissões no backend e no aplicativo](../020-escopo-de-permissoes/spec.md): o escopo `property` de `structures.properties.read` limita o detalhe da propriedade e as operações sob ele à propriedade de quem consulta; fora do alcance, a tela mostra "sem permissão".
- Tasks que esta spec substitui (ADR-039): TASK-ORG-031, TASK-ORG-032, TASK-ORG-051, TASK-ORG-052, TASK-ORG-065 e TASK-DOC-060, em `docs/09-tasks/`.

### O que já está entregue e fica fora desta spec

- Reativação de propriedade (`RN-ORG-10`, TASK-ORG-023 e TASK-DOC-047), lista de propriedades e seus filtros (TASK-ORG-029 e TASK-DOC-057), cadastro (TASK-ORG-030), sugestão de nome pelo CNPJ (FEAT-ORG-001 e ADR-033), colaboradores vinculados e transferência (TASK-ORG-034), setor na propriedade (TASK-ORG-035).
- Gravação e consulta do histórico da propriedade (FEAT-ORG-006): ainda não entregues, são da SPEC-012 — Histórico da estrutura (PR #148, ainda sem merge). Esta spec depende dela no FR-023 e no cenário 3 da história 4, que só são verificados depois do merge da SPEC-012.
- Notificação do cancelamento dos convites pendentes e consulta prévia da contagem de convites: dependem da TASK-UX-022 e de mecanismo de notificações ainda não documentado.
- Validação de formato do CNPJ, do CEP e do telefone da propriedade, no aplicativo e no servidor: é da SPEC-021, que substituiu a TASK-ORG-055.
- Escopo das permissões de leitura da propriedade: é da SPEC-020.

## Clarificações

### Sessão 2026-11-27

- Q: Quais são as regiões das propriedades e como a região de cada propriedade é obtida? → A: As cinco regiões do IBGE (Norte, Nordeste, Centro-Oeste, Sudeste e Sul), derivadas do estado pelo servidor; a região não é campo do cadastro. A forma técnica de expor os valores fica no `plan.md`.
- Q: Em "Ver alterações" (conflito de edição), a tela deve mostrar quem alterou a propriedade e quando, ou só os campos que mudaram? → A: Só os campos que mudaram, com valor anterior e novo, sem "quem alterou e quando"; isso não exige permissão de histórico nem mudança de contrato, e pode ser acrescentado depois. A mesma resposta vale para a SPEC-012.
- Q: Como a seção Endereço da edição preenche os campos separados de uma propriedade cadastrada antes, cujo endereço está guardado como um só texto? → A: Não separa o texto antigo. CEP, estado e cidade vêm preenchidos, os demais campos ficam vazios, o endereço atual aparece como referência e só é substituído ao salvar a seção Endereço; sem migração de dados.

## Cenários de usuário e testes *(obrigatório)*

### História de usuário 1 - Propriedade com só duas situações: Ativa e Inativa (Prioridade: P1)

Quem cadastra ou edita uma propriedade não escolhe nem altera a situação. A propriedade nasce Ativa e só muda de situação ao ser inativada ou reativada. As propriedades hoje gravadas como "Em implantação" passam a Ativa, e nenhuma tela ou resposta volta a mostrar "Em implantação".

**Por que esta prioridade**: é decisão de mão única já aprovada (ADR-037), que retira um valor existente; todas as outras telas desta spec dependem de a situação estar assim.

**Teste independente**: cadastrar uma propriedade, conferir que fica Ativa, tentar enviar a situação no cadastro e na edição, e conferir que nenhuma propriedade existente aparece como "Em implantação".

**Cenários de aceite**:

1. **Dado** um cadastro válido, **quando** o colaborador conclui o cadastro, **então** a propriedade é criada Ativa, sem que ele tenha escolhido a situação.
2. **Dado** um cadastro ou uma edição em que a situação é informada, **quando** o envio é feito, **então** a operação é recusada como dado inválido e nada é gravado.
3. **Dado** propriedades existentes em "Em implantação", **quando** a migração é executada, **então** todas passam a Ativa, cada uma com evento de auditoria, e executar a migração de novo não muda nada.
4. **Dado** o formulário de cadastro ou de edição, **quando** o colaborador olha o campo de situação, **então** não há situação a escolher: na edição ela aparece só para leitura, com "Ativa" ou "Inativa" e o texto "A situação muda apenas por Inativar ou Reativar.", e o cadastro mostra que a propriedade entra como Ativa.
5. **Dado** qualquer lista, detalhe ou opção de formulário, **quando** a propriedade é exibida, **então** nenhuma tela nem resposta mostra a situação "Em implantação" ou oferece a lista de situações como opção do formulário.
6. **Dado** as regras que citavam "Em implantação" (responsável obrigatório, contagem de propriedades do setor e reativação), **quando** são aplicadas, **então** consideram só propriedades Ativas.

---

### História de usuário 2 - Preencher o endereço pelo CEP, no cadastro e na edição (Prioridade: P1)

O colaborador informa o CEP e o endereço é preenchido nos campos separados Estado, Cidade, Logradouro, Número, Complemento e Bairro, que ele confere e completa. A consulta é uma ajuda: se falhar, o colaborador preenche à mão.

**Por que esta prioridade**: o cadastro e a edição já deveriam funcionar assim (decisão de 2026-10-23 e DOC-058), e hoje a consulta do CEP da propriedade ainda não existe no Serviço de Estrutura Organizacional.

**Teste independente**: abrir o endereço de uma propriedade, informar um CEP existente, um inexistente e um incompleto, e conferir o preenchimento e os estados de cada caso, com o serviço de CEP externo simulado.

**Cenários de aceite**:

1. **Dado** um CEP com 8 dígitos existente, **quando** o colaborador o informa, **então** o campo CEP mostra "Endereço encontrado", Estado, Cidade, Logradouro e Bairro vêm preenchidos e bloqueados (para corrigir, ele corrige o CEP), e Número e Complemento ficam editáveis.
2. **Dado** a consulta em andamento, **quando** o colaborador aguarda, **então** o campo CEP mostra "Buscando o endereço…", os demais campos de endereço ficam esmaecidos e o botão de avançar ou salvar fica desabilitado até o resultado.
3. **Dado** um CEP não encontrado, ou o serviço de CEP indisponível ou sem resposta, **quando** a consulta termina, **então** o campo CEP fica em aviso, os campos de endereço ficam vazios e editáveis e o colaborador preenche à mão, sem bloqueio.
4. **Dado** um CEP fora do formato da SPEC-021, **quando** o colaborador o informa, **então** o campo CEP fica em erro, com "Informe um CEP válido.", sem consulta, e o botão de avançar ou salvar fica desabilitado.
5. **Dado** a edição de uma propriedade existente, **quando** o colaborador abre a seção Endereço, **então** a consulta não é disparada nem os valores atuais são substituídos; ela só acontece quando ele altera o CEP.
6. **Dado** um colaborador com permissão de cadastrar ou de editar propriedade, **quando** consulta um CEP, **então** a consulta é permitida; sem nenhuma das duas permissões, é recusada como sem permissão.
7. **Dado** os campos preenchidos, **quando** o colaborador salva, **então** Logradouro, Número, Complemento e Bairro são guardados juntos como um único endereço no formato `<logradouro>, <número>, <complemento> — <bairro>`, omitindo cada parte vazia com o separador dela (por exemplo, "Avenida Central, 120 — Centro"), sem migração dos dados atuais.
8. **Dado** uma propriedade já cadastrada, **quando** o colaborador abre a seção Endereço na edição, **então**, se o endereço gravado segue o formato do cenário 7, Logradouro, Número, Complemento e Bairro vêm preenchidos; se não segue (por exemplo, um endereço gravado antes desta decisão), CEP, estado e cidade vêm preenchidos, Logradouro, Número, Complemento e Bairro ficam vazios, o endereço atual aparece como referência e o texto antigo só é substituído ao salvar a seção Endereço (FR-012).

---

### História de usuário 3 - Detalhe da propriedade e inativação conforme a revisão de telas (Prioridade: P2)

O detalhe da propriedade segue o frame revisado, com o resumo organizacional e as informações agrupadas, e a inativação passa por confirmação, bloqueio, conclusão e aviso de sem permissão.

**Por que esta prioridade**: é a consulta mais usada e a ação de maior impacto da propriedade, mas depende da situação (história 1) e funciona em cima do que já existe.

**Teste independente**: abrir o detalhe de uma propriedade com e sem colaboradores, com e sem foto, e percorrer a inativação nos quatro resultados.

**Cenários de aceite**:

1. **Dado** uma propriedade, **quando** o colaborador abre o detalhe, **então** vê no topo a foto, o nome, a situação, "Tipo • Cidade, Estado" e o botão "Editar propriedade"; o "Resumo organizacional" com a quantidade de colaboradores, de cargos e de setores; as "Informações cadastrais" agrupadas em Identificação (CNPJ e tipo), Localização (endereço, cidade e estado) e Contato (responsável, telefone e e-mail); e "Setores vinculados" em chips, com "+N setores" quando passar do limite.
2. **Dado** o contato da propriedade, **quando** o colaborador toca no telefone ou no e-mail, **então** a ligação ou o e-mail é aberto.
3. **Dado** uma propriedade sem foto, ou com o Serviço de Arquivos indisponível, **quando** o detalhe abre, **então** aparece sem a foto e sem erro; com o Serviço de Usuários indisponível, a quantidade de colaboradores é omitida e a tela continua funcionando.
4. **Dado** o bloco "Inativar propriedade" no fim do detalhe, **quando** o colaborador toca em "Inativar", **então** o aplicativo pede a confirmação do frame PROP 03.1.
5. **Dado** uma propriedade com usuários de vínculo ativo, **quando** a inativação é confirmada, **então** é bloqueada com o aviso do frame PROP 03.2, que informa a quantidade de usuários a transferir ou inativar e, separada, a de convites pendentes que seriam cancelados, e "Ver colaboradores" abre a tela de usuários filtrada pela propriedade (decisão de 2026-11-03, TASK-DOC-066).
6. **Dado** uma propriedade sem usuários de vínculo ativo, mesmo com convites pendentes ou transferências pendentes, **quando** a inativação é confirmada, **então** a propriedade fica inativa e o aplicativo mostra a conclusão do frame PROP 03.3.
7. **Dado** um colaborador sem permissão para inativar, **quando** tenta a ação, **então** vê o aviso do frame PROP 07, "Sem permissão para esta ação", e a ação não é oferecida a quem sabidamente não a tem.
8. **Dado** uma propriedade já inativa, ou alterada por outra pessoa depois que o detalhe foi carregado, **quando** a inativação é confirmada, **então** a tela recarrega a situação atual (já inativa) ou segue o fluxo de conflito do FR-020.

---

### História de usuário 4 - Edição da propriedade por seções, com todos os estados (Prioridade: P2)

O colaborador edita a propriedade em quatro seções (Dados gerais, Endereço, Contato e Foto), com o resumo no topo, e vê os estados de salvo, conflito, descarte, remoção de foto, sem foto e sem permissão.

**Por que esta prioridade**: completa a manutenção da propriedade, mas só faz sentido depois das histórias 1 e 2, que mudam a situação e o endereço do formulário.

**Teste independente**: editar cada seção, salvar, provocar um conflito com outra edição, sair com alterações, remover a foto e abrir a edição sem permissão.

**Cenários de aceite**:

1. **Dado** o colaborador com permissão de editar, **quando** abre a edição, **então** vê o resumo da propriedade (nome, tipo, cidade e estado, situação), o seletor "Seção da edição" com Dados gerais, Endereço, Contato e Foto, e a barra de ação fixa no rodapé com "Cancelar" e "Salvar alterações".
2. **Dado** a seção Dados gerais, **quando** o colaborador a abre, **então** o tipo aparece bloqueado com "O tipo não pode ser alterado depois do cadastro", a situação aparece só para leitura (história 1) e o CNPJ é editável.
3. **Dado** alterações válidas, **quando** o colaborador salva, **então** vê "Alterações salvas" com "O histórico da propriedade foi atualizado." (frame PROP 04.5), e a alteração fica registrada no histórico (verificado depois do merge da SPEC-012, FR-023).
4. **Dado** um CNPJ de outra propriedade, **quando** o colaborador salva, **então** a duplicidade é indicada no campo e nada é gravado.
5. **Dado** que outra pessoa alterou a propriedade durante a edição, **quando** o colaborador salva, **então** nada é gravado e aparece "Edição em conflito" (frame PROP 04.6) com "Ver alterações" e "Recarregar versão atual", sem repetir o envio nem sobrescrever a alteração da outra pessoa.
6. **Dado** alterações não salvas, **quando** o colaborador toca em "Cancelar", **então** o aplicativo pergunta "Descartar alterações?" (frame PROP 04.8); sem alterações, sai direto.
7. **Dado** a seção Foto com foto, **quando** o colaborador pede para removê-la, **então** o aplicativo pede a confirmação "Remover foto?" (frame PROP 04.7); sem foto, a seção mostra "Esta propriedade ainda não tem foto." com "Adicionar foto" e "Salvar alterações" esmaecido (frame PROP 04.9).
8. **Dado** um colaborador sem permissão de editar, **quando** tenta abrir a edição, **então** vê o aviso do frame PROP 07.2.
9. **Dado** que o conflito de edição abriu "Ver alterações", **quando** o colaborador o toca, **então** vê os campos alterados pela outra pessoa com o valor anterior e o novo e escolhe descartar as próprias mudanças ou revisá-las sobre a versão atual (decisão DOC-064, UX/UI 4.3); a tela não mostra quem alterou nem quando (FR-021).

---

### História de usuário 5 - Região da propriedade e filtro de Região sem lista fixa no aplicativo (Prioridade: P3)

A região da propriedade tem valores e rótulos definidos em um só lugar, e o aplicativo não guarda mais lista própria: o filtro de Região da lista de propriedades mostra as opções que o servidor informa.

**Por que esta prioridade**: o filtro já funciona com valores provisórios; o vocabulário já está decidido (FR-024), e a parte técnica da limpeza do aplicativo (mocks e listas fixas) vai para o `plan.md`.

**Teste independente**: abrir o filtro de Região no modo API e conferir que as opções e rótulos são os do FR-024 e vêm do servidor.

**Cenários de aceite**:

1. **Dado** a lista de propriedades, **quando** o colaborador abre "Filtrar propriedades", **então** o campo "Região" oferece "Todas as regiões" e as regiões Norte, Nordeste, Centro-Oeste, Sudeste e Sul.
2. **Dado** o cadastro de uma propriedade com estado, **quando** ela é gravada, **então** o servidor deriva a região do estado, sem que o colaborador a informe, e a mesma região aparece no filtro.
3. **Dado** a mudança de uma região, **quando** o servidor passa a informar o novo valor, **então** o filtro reflete a mudança sem nova versão do aplicativo.

---

### Casos de borda

- Propriedade inexistente ao abrir detalhe, edição ou inativação: a tela informa que a propriedade não foi encontrada e volta à lista.
- CEP com máscara, com ou sem hífen: tratado como o mesmo CEP; o endereço guarda só os dígitos do CEP.
- CEP válido que o serviço externo devolve sem logradouro (CEP geral de cidade): os campos que vierem vazios ficam editáveis para preenchimento manual.
- Serviço externo de CEP lento ou fora do ar: a consulta termina sem travar o formulário, e o colaborador segue manualmente.
- Edição com o aplicativo sem conexão: a alteração não é enviada e o colaborador é avisado, sem perder o que digitou.
- Inativação com usuários vinculados e convites pendentes ao mesmo tempo: o bloqueio informa as duas quantidades separadas.
- Propriedade inativa aberta pela edição: a situação continua só para leitura e a edição não a reativa; a reativação segue o fluxo próprio, já entregue.
- Endereço antigo cujo texto não segue o formato novo: o texto não é separado e o colaborador preenche os campos à mão (FR-012).

## Requisitos *(obrigatório)*

### Telas e estados

Frames da página REVIEW TELAS do Figma (arquivo `3MlgOKlfzupVt9GX9dqxdw`, WIREFRAME). Os componentes do Design System são citados pelo nome, conforme a seção 10 da Especificação de UX/UI; nenhuma propriedade visual é copiada aqui.

| Tela | Frame no Figma | Estados | Componentes do Design System |
| --- | --- | --- | --- |
| Cadastro — Dados básicos | [PROP 02.1 · Cadastrar — Dados básicos](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-7689), [PROP 02.5 · Erros de validação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2238-1435), [PROP 02.6 · Enviando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2238-1529) | Preenchido, sem campo de situação, com o aviso de que a propriedade entra como Ativa (história 1), erro de validação, enviando | `Input`, `Dropdown`, `Button` |
| Cadastro — Endereço | [PROP 02.2 · Cadastrar — Endereço](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2013-15811) (a redesenhar com campos separados; ver seção 11 da UX/UI) | Inicial, consultando o CEP, CEP encontrado, CEP não encontrado ou serviço indisponível, CEP inválido, erro de validação. Equivalentes no autocadastro: USR 03.12, 03.2, 03.3 e 03.4 | `Input`, `Dropdown`, `Button` |
| Detalhe da propriedade | [PROP 03 · Detalhes](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-7494) | Carregando, erro de carregamento, preenchido, sem foto, Serviço de Arquivos indisponível, Serviço de Usuários indisponível, propriedade inexistente, sem permissão de edição | `Card (Vertical)`, `Badge & Chip`, `Button`, `Text Button` |
| Inativar propriedade | [PROP 03.1 · Confirmação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-9572), [PROP 03.2 · Bloqueio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-9580), [PROP 03.3 · Concluído](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-10349), [PROP 07 · Sem permissão — Inativar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-9698) | Confirmação, enviando, bloqueada por usuários vinculados, concluída, já inativa, conflito de edição, sem permissão, indisponível (erro de serviço) | `Pop-Up`, `Button` |
| Edição — Dados gerais | [PROP 04.1](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-7623) | Preenchido, erro de validação, enviando, CNPJ duplicado, tipo e situação só para leitura | `Input`, `Dropdown`, `Button` |
| Edição — Endereço | [PROP 04.2](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-7768) (a redesenhar com campos separados; ver seção 11 da UX/UI) | Preenchido, consultando o CEP, CEP encontrado, CEP não encontrado ou serviço indisponível, CEP inválido, enviando. Equivalentes no autocadastro: USR 03.12, 03.2, 03.3 e 03.4 | `Input`, `Dropdown`, `Button` |
| Edição — Contato | [PROP 04.3](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-7908) | Preenchido, erro de validação, enviando | `Input`, `Button` |
| Edição — Foto | [PROP 04.4](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-8204), [PROP 04.7 · Confirmar remoção](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-9564), [PROP 04.9 · Sem foto](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-9970) | Com foto, sem foto, pré-visualização, erro de envio da foto, confirmação de remoção, enviando | `Button`, `Text Button`, `Pop-Up` |
| Edição — resultado | [PROP 04.5 · Alterações salvas](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-9295), [PROP 04.6 · Conflito de edição](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-9369), [PROP 04.8 · Descartar alterações](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-9690), [PROP 07.2 · Sem permissão — Editar](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2541-10198) | Sucesso, conflito, confirmação de descarte, sem permissão, offline | `Pop-Up`, `Alert` (a confirmar pelo design) |
| Filtro de Região na lista | [PROP 01.9 · Opções do filtro](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=2260-2016) | Opções carregando, opções disponíveis, erro ao obter as opções (o filtro de Região fica indisponível sem bloquear a lista) | `Dropdown` |

Frames ainda não desenhados e que dependem da UX/UI (seção 11 da Especificação de UX/UI): campos Logradouro, Número, Complemento e Bairro no endereço e os estados do CEP da propriedade, no cadastro (PROP 02.2) e na edição (PROP 04.2); opções do filtro de Região; tela de "Ver alterações" do conflito. A UX/UI desenha antes da implementação.

### Requisitos funcionais

**Situação (história 1)**

- **FR-001**: O sistema DEVE cadastrar toda propriedade como Ativa, sem que quem cadastra escolha a situação.
- **FR-002**: O sistema DEVE recusar como dado inválido o cadastro e a edição que informem a situação.
- **FR-003**: O sistema DEVE mudar a situação da propriedade só pelas ações de inativar e reativar.
- **FR-004**: O sistema DEVE tratar a propriedade só como Ativa ou Inativa, sem a situação "Em implantação" em nenhuma tela, resposta ou opção de formulário.
- **FR-005**: O sistema DEVE passar a Ativa as propriedades gravadas como "Em implantação", registrando um evento de auditoria por propriedade, de forma que repetir a operação não tenha efeito novo.
- **FR-006**: As regras que consideravam "Em implantação" (responsável obrigatório, contagem de propriedades do setor e reativação) DEVEM considerar só propriedades Ativas.
- **FR-007**: O cadastro e a edição DEVEM mostrar a situação conforme as histórias 1 e 4 (cadastro: entra como Ativa; edição: só para leitura, com o texto "A situação muda apenas por Inativar ou Reativar.").

**Endereço e CEP (história 2)**

- **FR-008**: O sistema DEVE oferecer a consulta de endereço por CEP da propriedade, usada pelo cadastro e pela edição, sem que o aplicativo consulte o serviço externo diretamente.
- **FR-009**: A consulta DEVE devolver CEP, logradouro, bairro, cidade e estado; um CEP de formato inválido DEVE ser recusado sem consulta externa; um CEP não encontrado, ou o serviço externo indisponível ou sem resposta, DEVE ser tratado como "endereço não encontrado".
- **FR-010**: A consulta DEVE ser permitida a quem tem a permissão de cadastrar ou a de editar propriedade, e recusada como sem permissão a quem não tem nenhuma das duas.
- **FR-011**: O endereço DEVE ser dividido nos campos CEP, Estado, Cidade, Logradouro, Número, Complemento e Bairro, preenchidos pelo CEP ou à mão; são obrigatórios CEP, Estado, Cidade e Logradouro, e Número, Complemento e Bairro são opcionais (`RN-ORG-198`).
- **FR-012**: Na edição de uma propriedade já cadastrada, cujo endereço está guardado como um só texto, o sistema DEVE preencher Logradouro, Número, Complemento e Bairro da seção Endereço quando esse texto segue o formato do cenário 7 da história 2. Quando o texto não segue esse formato, o sistema NÃO DEVE separá-lo: CEP, estado e cidade, que são guardados à parte, DEVEM vir preenchidos; Logradouro, Número, Complemento e Bairro DEVEM ficar vazios, com o endereço atual mostrado como referência, e o texto antigo só é substituído quando o colaborador salva a seção Endereço (sessão de clarificação de 2026-11-27).
- **FR-013**: A edição NÃO DEVE disparar a consulta nem substituir os valores atuais ao abrir a seção Endereço; a consulta só ocorre quando o CEP é alterado.
- **FR-014**: A consulta é só uma ajuda: o endereço gravado DEVE ser o que o colaborador confirmar no formulário.
- **FR-015**: O formato do CEP é o da SPEC-021 (FR-004). A mensagem de CEP inválido DEVE seguir o texto adotado para a propriedade ("Informe um CEP válido."), que a SPEC-021 deixa para esta spec; a igualdade com o texto do autocadastro é pendência de UX/UI e não bloqueia esta spec.

**Detalhe e inativação (história 3)**

- **FR-016**: O detalhe DEVE seguir o frame PROP 03, com o resumo organizacional (colaboradores, cargos e setores), as informações cadastrais agrupadas, os setores vinculados em chips e o bloco "Inativar propriedade" com a explicação do efeito.
- **FR-017**: O telefone e o e-mail do contato DEVEM abrir a ligação e o e-mail.
- **FR-018**: A inativação DEVE seguir confirmação, bloqueio por usuários de vínculo ativo, conclusão e aviso de sem permissão, conforme os frames PROP 03.1, 03.2, 03.3 e 07, e a regra da FEAT-ORG-001: convites pendentes e transferências pendentes não impedem a inativação.
- **FR-019**: No bloqueio, "Ver colaboradores" DEVE abrir a tela de usuários filtrada pela propriedade que se tentou inativar.
- **FR-020**: Quando outra pessoa alterou a propriedade depois de carregada, a inativação DEVE seguir o conflito de edição da seção 4.3 da UX/UI, sem inativar.

**Edição (história 4)**

- **FR-021**: A edição DEVE seguir os frames PROP 04.1 a 04.9 e 07.2, com seletor de seção, tipo e situação só para leitura, "Alterações salvas", conflito, descarte, remoção de foto e sem permissão. Em "Ver alterações", o sistema DEVE mostrar os campos alterados pela outra pessoa, com valor anterior e novo, e as escolhas de descartar ou revisar sobre a versão atual. A tela NÃO DEVE mostrar quem alterou nem quando: o valor anterior é o que o aplicativo já carregou e o novo é o da versão atual do servidor, sem consultar o histórico e sem mudar permissão nem contrato. Os textos de "Ver alterações" e das duas escolhas não constam das Mensagens nem de frame e são da UX/UI (sessão de clarificação de 2026-11-27).
- **FR-022**: A edição NÃO DEVE alterar o tipo, os colaboradores nem os setores da propriedade.
- **FR-023**: Toda alteração salva DEVE ficar registrada no histórico da propriedade. O histórico é gravado pela SPEC-012, e este requisito só é verificado depois do merge dela.

**Região (história 5)**

- **FR-024**: A propriedade DEVE ter região com as cinco regiões do IBGE (Norte, Nordeste, Centro-Oeste, Sudeste e Sul), definidas em um só lugar, e o servidor DEVE derivá-la do estado da propriedade: a região não é um campo do cadastro nem da edição. Se os valores ficam como lista fixa no contrato ou são expostos pelas opções do formulário é decisão técnica do `plan.md` (sessão de clarificação de 2026-11-27).
- **FR-025**: O filtro de Região DEVE mostrar as opções informadas pelo servidor, e não uma lista fixa no aplicativo.

### Entidades principais

- **Propriedade**: unidade da Rede Andrade (hotel ou sede), com tipo (imutável), nome, CNPJ, endereço dividido em partes, responsável, contato, foto, situação (Ativa ou Inativa), região e contagens de colaboradores, cargos e setores.
- **Endereço da propriedade**: CEP, Estado, Cidade, Logradouro, Número, Complemento e Bairro, guardado como CEP, estado, cidade e um texto de endereço composto.
- **Resultado da consulta de CEP**: CEP, logradouro, bairro, cidade e estado devolvidos para preencher o formulário; não é gravado por si.
- **Região**: agrupamento geográfico da propriedade, usado no filtro da lista (valores e regra de obtenção no FR-024).

## Critérios de sucesso *(obrigatório)*

### Resultados mensuráveis

- **SC-001**: 100% das propriedades cadastradas depois da entrega ficam Ativas, e 0 respostas ou telas mostram a situação "Em implantação", inclusive nas propriedades migradas.
- **SC-002**: Um colaborador preenche o endereço de uma propriedade com um CEP existente informando só o CEP, o número e, se houver, o complemento, em menos de 1 minuto.
- **SC-003**: Com o serviço de CEP fora do ar, 100% dos cadastros e das edições continuam possíveis pelo preenchimento manual do endereço.
- **SC-004**: 100% das inativações bloqueadas informam as quantidades de usuários e de convites pendentes em separado, e "Ver colaboradores" abre a lista filtrada em um toque.
- **SC-005**: Nenhuma edição em conflito sobrescreve a alteração de outra pessoa: 100% dos conflitos são avisados antes de qualquer nova tentativa.
- **SC-006**: Cada estado listado em "Telas e estados" está coberto por um teste automatizado ou por verificação manual descrita no PR de implementação.
- **SC-007**: As opções do filtro de Região mudam sem publicar nova versão do aplicativo.

## Premissas

- A decisão ADR-037 (DOC-059 e DEC-013) está aprovada e vale para esta spec; a migração só alcança bancos locais, porque ainda não há ambiente publicado com essas propriedades (TASK-ORG-052, de 2026-11-16).
- O endereço continua guardado como um só texto, composto pelo aplicativo no formato da seção 5.2.1 da UX/UI, sem mudança de estrutura de dados nem migração (decisão do executor da TASK-DOC-058, 2026-11-17).
- A quantidade de cargos do resumo do detalhe vem do contrato atual, o que resolve a pendência da TASK-ORG-031.
- A permissão da consulta de CEP é "cadastrar ou editar propriedade" (decisão do executor da TASK-DOC-058, 2026-11-17).
- Quem inativa e os perfis que recebem a permissão seguem o que a UX/UI e a Matriz já registram (definidos na homologação), sem mudança nesta spec.
- A convivência do bloqueio com a `RN-ORG-16` (que ainda trata convites pendentes como impedimento) segue a decisão da TASK-DOC-066 (convites não impedem); a conciliação das regras é da TASK-DOC-052.
- O destino de "Ver colaboradores" é a tela de usuários filtrada pela propriedade (FEAT-ORG-001, decisão de 2026-11-03); o rótulo "Ver vínculos" da seção 5.5 da UX/UI está desatualizado e deve ser corrigido no acervo.
- A limpeza técnica do aplicativo (retirar importações de mock e vocabulários fixos do código de produção, `toQueryString` duplicado e funções sem uso, antes na TASK-ORG-065) é decisão técnica e fica no `plan.md`; esta spec só exige o resultado visível do filtro de Região (FR-025).
- Se os valores da região ficam como lista fixa no contrato ou são expostos pelas opções do formulário, e como o servidor mapeia o estado para a região, é decisão técnica do Tech Lead e fica no `plan.md`.
- Os frames de endereço com campos separados, os estados do CEP, as opções de Região e a tela de "Ver alterações" serão desenhados pela UX/UI antes da implementação.
