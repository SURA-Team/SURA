# Especificação da funcionalidade: Edição e reativação de usuário

**Branch da spec**: `feat/SPEC-016-edicao-e-reativacao-de-usuario`

**Tarefa no Suricato**: SPEC-016 — Edição e reativação de usuário

**Criada em**: 2026-11-23

**Entrada**: descrição de quem pediu: "Edição e reativação de usuário. Use o número 016 e o nome curto `edicao-e-reativacao-de-usuario` (pasta specs/016-edicao-e-reativacao-de-usuario/). Use como base as Tasks TASK-USER-027, TASK-USER-031, TASK-USER-038 (docs/09-tasks/), a referência FEAT-USER-004 e 006 e as decisões já registradas no acervo. Descreva só o que ainda falta fazer, sem repetir o que já está entregue."

## Referências do acervo

Esta spec não repete o que o acervo já descreve; ela cobre só o que falta entregar.

- [FEAT-USER-004 — Consulta e edição de usuários](../../docs/03-modulos/usuarios/features/feat-user-004-consulta-e-edicao-de-usuarios.md): no MVP ninguém edita os dados de outro usuário; o detalhe não oferece "Editar".
- [FEAT-USER-006 — Inativação de usuário com motivo e lista restritiva](../../docs/03-modulos/usuarios/features/feat-user-006-inativacao-de-usuario.md): inativação já entregue (`inactivateUser`); a reativação e a lista restritiva estão pendentes nela.
- [FEAT-USER-015 — Reativação de usuário](../../docs/03-modulos/usuarios/features/feat-user-015-reativacao-de-usuario.md): comportamento aprovado da reativação, com as pendências que esta spec herda.
- [FEAT-USER-012 — Convite de funcionário](../../docs/03-modulos/usuarios/features/feat-user-012-convite-de-funcionario.md) e `RN-AUTH-02`: o convite para o e-mail de usuário inativo é recusado e orienta a reativar.
- [ADR-034 — Edição de usuário por terceiros e reativação no MVP](../../docs/02-arquitetura/adrs/ADR-034-edicao-de-usuario-por-terceiros-e-reativacao-no-mvp.md) (decisão DOC-072, Eduardo Kipper, 2026-11-06): a edição de terceiros fica fora do MVP; a reativação entra.
- `RN-USER-86`, `RN-USER-87` e `RN-ORG-112` nas [Regras de negócio de Estrutura Organizacional](../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md); `RN-USER-88` a `RN-USER-95`, `RN-ORG-148` e `RN-ORG-150` pela FEAT-USER-015.
- [ADR-016](../../docs/02-arquitetura/adrs/ADR-016-mutacoes-colaboradores-servico-usuarios.md), [ADR-025](../../docs/02-arquitetura/adrs/ADR-025-dados-de-usuario-na-autenticacao.md), [ADR-026](../../docs/02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md), [ADR-030](../../docs/02-arquitetura/adrs/ADR-030-perfis-por-cargo-e-hierarquia-de-cargos.md), [ADR-008](../../docs/02-arquitetura/adrs/ADR-008-retencao-e-integridade-da-auditoria.md) e [ADR-029](../../docs/02-arquitetura/adrs/ADR-029-historico-funcional-separado-da-auditoria.md).
- [Contrato OpenAPI — Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml): operação de reativação `reactivateUser`, acrescentada no PR desta spec (plano); `inviteUser` já traz o erro `USER_EMAIL_BELONGS_TO_INACTIVE_USER`. O contrato de Autenticação e Acessos ganha a finalidade da emissão em `issueTemporaryPassword` (ADR-056).
- [Especificação de UX/UI — Usuários](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md), seções 5.3 e 14.2.
- Tasks substituídas por esta spec (ADR-039): [TASK-USER-027](../../docs/09-tasks/frontend/task-user-027-implementar-a-edicao-do-usuario.md), [TASK-USER-031](../../docs/09-tasks/backend/task-user-031-edicao-e-reativacao-de-usuario.md) e [TASK-USER-038](../../docs/09-tasks/frontend/task-user-038-integrar-a-edicao-e-a-reativacao-de-usuario.md). A [TASK-DOC-072](../../docs/09-tasks/documentacao/task-doc-072-decidir-a-edicao-e-a-reativacao-de-usuario.md) já registrou a decisão.

## O que muda e o que fica de fora

- **Edição de outro usuário: não entra.** Por ADR-034, nenhum usuário edita os dados de outro no MVP. Por isso o objeto da TASK-USER-027 (as telas de edição do usuário) e a parte de edição da TASK-USER-031 e da TASK-USER-038 não geram entrega. Esta spec registra isso para que ninguém implemente a edição por engano. Cada pessoa continua alterando os próprios dados pela FEAT-USER-014.
- **Reativação de usuário inativo: é o que falta fazer.** Não existe operação no contrato, no serviço nem no aplicativo; o ponto de entrada está nos frames USR 15.38 e USR 15.30, da SPEC-015 (DEC-072 q3), e o formulário e os estados, nos frames USR 16.04 a 16.16.
- **Já entregue, não repetir:** inativação com motivo e revogação de sessões (FEAT-USER-006), edição do próprio perfil, convite que recusa o e-mail de usuário inativo e a transferência de usuário.
- **Fora desta spec:** o formato da máscara do CPF de outro usuário (pendência da FEAT-USER-004), a lista restritiva como funcionalidade (no MVP ela não impede a reativação, FR-013), a edição do próprio perfil e a transferência.

## Esclarecimentos

### Sessão 2026-12-04

As respostas da Q1 e da Q2 completam a DOC-072 e são de mão única: ficam registradas como proposta, a confirmar pelo Eduardo Kipper na aba Decisões, com ADR, antes do plano.

- Q: Em que situação o usuário volta depois da reativação, e como recupera o acesso? (Q1) → A: volta ativo, com os perfis do novo cargo (ADR-030), e recebe nova credencial temporária por e-mail (ADR-026), com troca obrigatória no primeiro acesso; a senha anterior deixa de valer.
- Q: Qual permissão reativa, com que alcance, e a lista restritiva impede a reativação? (Q2) → A: permissão própria `users.users.reactivate`, com o mesmo alcance de `users.users.transfer`: escopos `property` ou `sector`, ou nenhum; com escopo, o cargo do novo vínculo é inferior ao de quem reativa e o novo vínculo fica dentro do alcance (ADR-030). A lista restritiva não impede a reativação no MVP, porque ainda não existe; quando for definida, a regra é revista. *(O alcance foi substituído pelo item 6 do ADR-056 — Reativação de usuário, no PR #205: no MVP, `users.users.reactivate` é sem escopo, e quem a tem reativa qualquer usuário inativo, para qualquer cargo, em qualquer propriedade e setor.)*
- Q: De onde a reativação é iniciada e como é a tela? (Q3) → A: botão "Reativar usuário" no fim do detalhe do usuário inativo (USR 04.4), como o bloco "Inativar usuário" do ativo; no USR 02.10, quem tem a permissão vê "Reativar usuário", que leva a esse detalhe; formulário de etapa única com propriedade, setor e cargo, como o convite, com os campos travados pelo escopo, e confirmação antes de enviar. Decisão de tela da Bianca Volpato: registrada como pedido à UX/UI, que desenha os frames e escreve os textos. *(Os pontos de entrada passam a ser os frames USR 15.38 e USR 15.30, da SPEC-015, pela DEC-072 q3.)*

### Sessão 2026-12-09

- Q: Qual o alcance da permissão de reativar, e o e-mail da reativação é o do convite? → A: `users.users.reactivate` é sem escopo no MVP: quem a tem reativa qualquer usuário inativo, sem trava de cargo, porque o inativo não tem vínculo atual para o escopo avaliar; o e-mail da reativação tem texto próprio, que não fala em convite (Eduardo Kipper, 2026-12-09, itens 3 e 6 e consequências do ADR-056 — Reativação de usuário, no PR #205).
- Q: O detalhe do usuário inativo e o aviso de e-mail inativo no convite viram um frame só cada um, com o botão desta spec? E o detalhe do inativo mostra do vínculo e do motivo só o que o contrato devolve? → A: Sim, as duas. O USR 15.38 (detalhe do usuário inativo) e o USR 15.30 (e-mail de usuário inativo no convite), da SPEC-015, são o frame único de cada ponto de entrada, com "Reativar usuário" só para quem tem `users.users.reactivate`; os USR 16.01 a 16.03 deixam de valer. Do vínculo e do motivo, o detalhe do inativo mostra só o que o contrato devolve; se o Tech Lead incluir no contrato o que o frame mostra a mais, o frame fica como está (DEC-072 q3, Bee, 2026-12-09).

### Sessão 2026-12-14

Decisões do Tech Lead, abertas pela revisão do código. A primeira está no item 2 do ADR-056; a segunda, no research D5.

- Q: Em que situação volta quem foi inativado antes de concluir o autocadastro? → A: com o cadastro pendente, e não ativo. Depois de trocar a senha temporária, ele conclui o cadastro e passa a ativo. Quem já tinha concluído volta ativo.
- Q: O convidado que já trocou a senha temporária, mas ainda aparece como convidado, pode redefinir a senha? → A: pode. Só o convidado sem senha definitiva é recusado, em silêncio e com a resposta de sempre.

## Dependências entre specs

Specs sem merge na `dev` que este `spec.md` declara como dependência:

- SPEC-015 — Usuários: lista, convite, detalhe e inativação: os pontos de entrada da reativação, o detalhe do usuário inativo (USR 15.38) e o e-mail de usuário inativo no convite (USR 15.30), em que esta spec liga o botão "Reativar usuário" (DEC-072 q3, FR-016). Esta branch está empilhada na da SPEC-015 (ADR-039, item 3; PR #196).

## Telas e frames do Figma

Frames da página SPEC 016 — EDIÇÃO E REATIVAÇÃO DE USUÁRIO, seção Mobile, do arquivo WIREFRAME ([página](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3142-4590)). Os frames trazem os textos e os estados de cada tela; esta spec não copia propriedades visuais. A edição de outro usuário fica fora do MVP (ADR-034) e não tem frame na página.

| Tela | Frames | Estados que se aplicam | Depende de |
| --- | --- | --- | --- |
| Pontos de entrada (página SPEC 015, DEC-072 q3) | [USR 15.38 · Detalhe — Usuário inativo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3141-6318), [USR 15.30 · Convidar — E-mail de usuário inativo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3140-6588) | Preenchido e sem permissão no mesmo frame: "Reativar usuário" só com `users.users.reactivate`; erro (convite) | SPEC-015 (empilhada) |
| Formulário de reativação | [USR 16.04 · Inicial](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3142-4870), [USR 16.05 · Preenchido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3142-4967), [USR 16.07 · Confirmação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3142-5179), [USR 16.08 · Enviando](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3142-5184), [USR 16.09 · Reativado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3142-5281) | Inicial, preenchido, confirmação, carregamento, sucesso | — |
| Reativação — estados | [USR 16.10 · Vínculo ausente](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3142-5364), [USR 16.11 · Vínculo inválido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3142-5471), [USR 16.12 · Usuário não está inativo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3142-5577), [USR 16.13 · Não foi possível concluir agora](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3142-5596), [USR 16.14 · Descartar alterações](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3142-5615), [USR 16.15 · Sem permissão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3142-5627), [USR 16.16 · Sem conexão](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3142-5638) | Erro de validação, usuário não está inativo, indisponível, confirmação, sem permissão, offline | — |

## Cenários de usuário e testes *(obrigatório)*

### História de usuário 1 - Reativar um usuário inativo com novo vínculo (Prioridade: P1)

Um colaborador com a permissão de reativação abre um usuário inativo, informa o novo vínculo oficial (propriedade, setor e cargo), confirma, e o usuário volta a estar ativo com só o novo vínculo, sem o vínculo nem as responsabilidades anteriores.

**Por que esta prioridade**: sem a reativação, o e-mail de um usuário inativo fica sem caminho de volta, porque o convite o recusa (ADR-034). É o valor central desta spec.

**Teste independente**: com um usuário inativo e um colaborador com a permissão, reativar com um vínculo válido e conferir a situação, o vínculo e o histórico do usuário.

**Cenários de aceite**:

1. **Dado** um usuário inativo e um colaborador com a permissão de reativação, **quando** ele reativa o usuário com um novo vínculo válido, **então** o usuário deixa de estar inativo e passa a ter só o novo vínculo oficial (USR 16.04 a 16.09).
2. **Dado** um usuário reativado, **quando** se consultam o vínculo e as responsabilidades, **então** o vínculo e as responsabilidades encerrados na inativação não foram restaurados (`RN-USER-86` e `RN-ORG-112`), mesmo que o novo vínculo coincida com o anterior (`RN-USER-87`).
3. **Dado** uma reativação concluída, **quando** se consulta o histórico funcional do usuário, **então** ela aparece com a situação anterior e a nova (`RN-ORG-148` e `RN-ORG-150`), e o evento de auditoria guarda o valor anterior e o novo sem CPF nem endereço em texto claro.
4. **Dado** um usuário reativado, **quando** ele tenta entrar no aplicativo, **então** entra só com a nova credencial temporária enviada por e-mail, troca a senha no primeiro acesso e tem os perfis do novo cargo; a senha anterior não funciona (FR-014).
5. **Dado** um usuário inativado antes de concluir o autocadastro, **quando** ele é reativado, **então** volta com o cadastro pendente, e não ativo; depois de entrar com a senha temporária e trocá-la, consegue concluir o cadastro e passa a ativo (FR-006).

---

### História de usuário 2 - Reativação recusada com segurança (Prioridade: P1)

A reativação não altera nada quando as condições não são atendidas, e quem tenta é informado do motivo.

**Por que esta prioridade**: reativar devolve acesso; uma recusa insegura é risco de segurança e de LGPD.

**Teste independente**: tentar a reativação em cada situação de recusa e conferir que o usuário permanece como estava.

**Cenários de aceite**:

1. **Dado** um usuário que não está inativo, **quando** a reativação é enviada, **então** ela é recusada e nada é alterado (USR 16.12).
2. **Dado** um novo vínculo ausente ou inválido (incluindo incompatibilidades das `RN-USER-88` a `RN-USER-95`), **quando** a reativação é enviada, **então** ela é recusada e o usuário continua inativo (USR 16.10 e 16.11).
3. **Dado** um colaborador sem a permissão de reativação, **quando** ele abre um usuário inativo, **então** a ação não é oferecida (USR 15.38, sem o botão); se a requisição for enviada mesmo assim, ela é recusada com a resposta de autorização do ADR-019 (USR 16.15).
4. **Dado** que a Auth API ou a Estrutura Organizacional estão indisponíveis, **quando** a reativação é feita, **então** ela não aparece como concluída, o usuário continua inativo e a repetição é segura, sem efeito duplicado (USR 16.13; sem conexão, USR 16.16).
5. **Dado** um colaborador com `users.users.reactivate`, **quando** ele reativa um usuário inativo de qualquer propriedade e setor, com um novo vínculo em qualquer propriedade, setor e cargo, **então** a reativação não é recusada por escopo nem por cargo, porque a permissão é sem escopo no MVP (FR-015).

---

### História de usuário 3 - Chegar à reativação a partir do convite e do detalhe (Prioridade: P2)

Quem tenta convidar o e-mail de um usuário inativo, ou abre o detalhe de um usuário inativo, encontra o caminho para reativá-lo.

**Por que esta prioridade**: sem o ponto de entrada, a operação existe mas não é usada. Os frames são o USR 15.38 e o USR 15.30, da SPEC-015 (DEC-072 q3, FR-016).

**Teste independente**: no aplicativo, partir do convite com e-mail de inativo (USR 15.30) e do detalhe de usuário inativo (USR 15.38) e chegar ao fluxo de reativação.

**Cenários de aceite**:

1. **Dado** um convite para o e-mail de um usuário inativo, **quando** o convite é recusado (USR 15.30), **então** quem convidou é orientado a reativar o usuário e vê "Reativar usuário", que leva ao detalhe do usuário inativo, só se tiver `users.users.reactivate`, `users.users.read` sem escopo e `users.personalData.read` e o usuário inativo for encontrado pela busca do e-mail; nos demais casos, vê só o aviso (FR-016).
2. **Dado** o detalhe de um usuário inativo (USR 15.38), **quando** o colaborador tem a permissão, **então** o botão "Reativar usuário" aparece no fim do detalhe e abre o formulário do novo vínculo (USR 16.04, FR-016); sem a permissão, ele não aparece (o mesmo USR 15.38, sem o botão).
3. **Dado** o detalhe de qualquer usuário, **quando** o colaborador o abre, **então** não há ação "Editar" (ADR-034); "Transferir" e "Inativar" continuam sendo as ações próprias de lotação e situação (ADR-016).

---

### Estados das telas

Os frames de cada estado estão em "Telas e frames do Figma".

| Tela | Estado | Comportamento esperado | Frame |
| --- | --- | --- | --- |
| Detalhe de usuário inativo | Preenchido | Mostra o usuário inativo, com o vínculo e o motivo só no que o contrato devolve (DEC-072 q3); a ação de reativar aparece só com a permissão | USR 15.38 |
| Detalhe de usuário inativo | Sem permissão | A ação de reativar não é oferecida | USR 15.38, sem o botão |
| Convite com e-mail de inativo | Erro | Aviso "Este e-mail pertence a um usuário inativo.", orientação a reativar e, com a permissão, "Reativar usuário" | USR 15.30 |
| Reativação (formulário do novo vínculo) | Inicial | Pede propriedade, setor e cargo, todos livres, sem campo travado (FR-015) | USR 16.04 e 16.05 |
| Reativação | Carregamento | Indica envio em andamento e impede repetir o toque | USR 16.08 |
| Reativação | Confirmação | Pede confirmação antes de devolver o acesso; cancelar com dados preenchidos pede "Descartar alterações?" | USR 16.07 e 16.14 |
| Reativação | Sucesso | O usuário aparece como reativado, com o novo vínculo, só depois da resposta de sucesso | USR 16.09 |
| Reativação | Erro de validação | Vínculo ausente ou inválido: mensagem junto ao campo, usuário continua inativo | USR 16.10 e 16.11 |
| Reativação | Usuário não está inativo | Informa que a reativação não se aplica, sem alterar nada. Para quem não tem nome, que pode já ter voltado com o cadastro pendente, usa o texto de situação inválida da transferência, sem dizer que o usuário está ativo | USR 16.12 |
| Reativação | Indisponível | "Não foi possível concluir agora", sem apresentar como concluída, com opção de repetir | USR 16.13 |
| Reativação | Sem permissão | Mensagem de ação não disponível, sem mostrar o nome técnico da permissão | USR 16.15 |
| Reativação | Cargo sem perfil | Recusa junto ao campo Cargo, e o usuário continua inativo; texto e tratamento do convite, da seção 5.6 da Especificação de UX/UI — Usuários | Sem frame (DEC-108 q2) |
| Reativação | Usuário não encontrado | Usuário inexistente ou fora do acesso: a mesma tela de não encontrado ou sem acesso do detalhe da SPEC-015 | USR 15.42 |
| Reativação | Offline | Informa que é preciso conexão; não registra a ação | USR 16.16 |
| Reativação | Vazio | Não se aplica: a tela parte sempre de um usuário inativo selecionado | — |

### E-mail da reativação

Enviado pela Autenticação e Acessos na reativação (`issueTemporaryPassword` com a finalidade `reactivation`, ADR-056, item 3). Segue os princípios, o padrão de UX Writing, o cabeçalho e o rodapé do [Conteúdo e Mensagens — E-mails do Convite](../../docs/05-experiencia-do-usuario/conteudo-e-mensagens/conteudo-dos-e-mails-do-convite.md), seção 2, e o layout do frame EMAIL 01 do convite, sem frame próprio. Não fala em convite, não informa o novo vínculo nem quem reativou, e não traz o passo de completar os dados, que só falta a quem foi inativado antes de concluir o autocadastro.

| Elemento | Conteúdo |
| --- | --- |
| Assunto | **Seu acesso ao S.U.R.A. foi reativado** |
| Título | **Olá! Seu acesso foi reativado** |
| Texto | **O seu acesso ao S.U.R.A., o sistema da Rede Andrade Hotéis que conecta as nossas equipes, foi reativado. Use os dados abaixo para entrar de novo.** |
| Rótulo | **E-MAIL DE ACESSO** |
| Dado | `{email}` |
| Apoio | **Use este e-mail para entrar no aplicativo.** |
| Rótulo | **SENHA TEMPORÁRIA** |
| Dado | `{senha_temporaria}` |
| Ação | **Copiar senha** (mesma pendência do e-mail do convite) |
| Apoio | **Ela vale por 24 horas e só até você criar a sua nova senha. A senha que você usava antes não vale mais.** |
| Ação | **Baixar o aplicativo** — abre `{link_de_download}` |
| Link alternativo | **O botão não funcionou? Copie e cole este link no navegador do seu celular:** `{link_de_download}` |
| Subtítulo | **Como voltar a entrar** |
| Passo 1 | **Abra o aplicativo no seu celular. Se ele não estiver instalado, baixe pelo botão acima.** |
| Passo 2 | **Entre com o seu e-mail e a senha temporária acima.** |
| Passo 3 | **Crie a sua nova senha e pronto — é só começar!** |
| Texto | **Se a senha temporária vencer, toque em "Esqueci minha senha" na tela de entrada para criar uma nova.** |
| Aviso de segurança | **Por segurança, não compartilhe esta senha com ninguém. Se você não esperava este e-mail, pode ignorá-lo.** |

| Frase | Fonte |
| --- | --- |
| "A senha que você usava antes não vale mais." | A reativação invalida a senha definitiva anterior (ADR-056, item 3; FR-014) |
| Validade de 24 horas | ADR-056, item 3, e ADR-026 |
| "Esqueci minha senha" | O reativado que não usar a senha em 24 horas já está ativo ou com o cadastro pendente e recupera o acesso pela redefinição de senha do ADR-014, sem reenvio da reativação (ADR-056, item 5; frame AUTH 03.1) |

Os dados variáveis são os do e-mail do convite (`{email}`, `{senha_temporaria}` e `{link_de_download}`), com a mesma origem.

### Casos de borda

- Reativar duas vezes seguidas (duplo toque ou repetição após falha): o segundo pedido não duplica efeito nem histórico.
- Usuário reativado cujo novo vínculo coincide com o anterior: continua sendo um vínculo novo, sem restaurar o antigo nem as responsabilidades.
- Usuário que era o último responsável de uma propriedade na inativação: depois da reativação ele não volta a ser responsável; a atribuição é explícita (`RN-ORG-112`).
- Usuário cuja inativação ainda não foi concluída, porque falta confirmar o fim das sessões ou definir outro responsável da propriedade: a reativação é recusada como a de quem não está inativo, até a inativação ser concluída (`RN-ORG-112`).
- Usuário inativado antes de concluir o autocadastro: volta com o cadastro pendente, sem nome, e aparece assim no detalhe até concluí-lo (FR-006).
- Convite para o e-mail de um usuário inativo continua recusado; a reativação é o único caminho (`RN-AUTH-02`).
- Tentativa de editar CPF, e-mail, nome ou data de admissão de outro usuário: não existe caminho no MVP; um pedido assim ao servidor é recusado.

## Requisitos *(obrigatório)*

### Requisitos funcionais

- **FR-001**: O sistema DEVE permitir reativar um usuário inativo, informando um novo vínculo oficial (propriedade, setor e cargo), conforme FEAT-USER-015.
- **FR-002**: O sistema DEVE recusar a reativação de usuário que não está inativo, sem alterar nada.
- **FR-003**: O sistema DEVE recusar a reativação sem novo vínculo válido, mantendo o usuário inativo, e aplicar as regras de compatibilidade do vínculo oficial (`RN-USER-88` a `RN-USER-95`).
- **FR-004**: O sistema NÃO DEVE restaurar o vínculo nem as responsabilidades encerrados na inativação (`RN-USER-86` e `RN-ORG-112`).
- **FR-005**: O sistema DEVE oferecer a reativação só a quem tem a permissão de reativação e recusar o pedido de quem não tem, conforme o ADR-019 (FR-015).
- **FR-006**: O sistema DEVE devolver à situação ativo o usuário reativado que concluiu o autocadastro, e à situação cadastro pendente o que foi inativado antes de concluí-lo (ADR-056, item 2), com acesso pela nova credencial temporária (FR-014), e só dar a reativação por concluída depois que o acesso estiver consistente na Auth API (ADR-025).
- **FR-007**: O sistema DEVE tornar a repetição da reativação segura: sem efeito, histórico ou evento duplicados.
- **FR-008**: O sistema DEVE registrar a reativação no histórico funcional do usuário, com a situação anterior e a nova (ADR-029), e gerar evento de auditoria com valor anterior e novo, sem CPF nem endereço em texto claro (ADR-008).
- **FR-009**: O sistema DEVE manter recusado o convite para o e-mail de usuário inativo e orientar a reativar (FEAT-USER-012 e `RN-AUTH-02`).
- **FR-010**: O contrato oficial DEVE ganhar a operação de reativação, com permissão, erros e evento de auditoria, no PR da spec e do plano, antes da implementação (constituição, princípio II).
- **FR-011**: O aplicativo DEVE oferecer o ponto de entrada, o formulário do novo vínculo e os estados da seção "Estados das telas" (USR 15.38, USR 15.30 e USR 16.04 a 16.16), sem regra de negócio no cliente (FR-016).
- **FR-012**: O sistema NÃO DEVE oferecer nem aceitar a edição dos dados de outro usuário no MVP (ADR-034), mantendo "Transferir" e "Inativar" como as ações próprias de lotação e situação.
- **FR-013**: A lista restritiva NÃO DEVE impedir a reativação no MVP, porque ainda não existe (FEAT-USER-006); quando ela for definida, esta regra é revista. O usuário reativado DEVE ter os perfis do novo cargo (FR-014).
- **FR-014**: O usuário reativado DEVE voltar na situação do FR-006, com os perfis do novo cargo (ADR-030), e DEVE receber por e-mail uma nova credencial temporária (ADR-026), com troca obrigatória da senha no primeiro acesso; a senha anterior à inativação NÃO DEVE voltar a valer. O e-mail da reativação DEVE ter texto próprio, que não fala em convite, com o conteúdo da seção "E-mail da reativação". Decidido no ADR-056 — Reativação de usuário, no PR #205, itens 3 a 5 (Eduardo Kipper, 2026-12-09).
- **FR-015**: A reativação DEVE exigir a permissão própria `users.users.reactivate`, sem escopo no MVP: quem a tem reativa qualquer usuário inativo, com o novo vínculo em qualquer propriedade, setor e cargo, sem trava de cargo, porque o inativo não tem vínculo atual para o escopo avaliar. O `admin` a recebe implicitamente. Reativar com escopo `property` ou `sector` exige revisão do ADR (item 6 do ADR-056 — Reativação de usuário, no PR #205, Eduardo Kipper, 2026-12-09).
- **FR-016**: A reativação DEVE ser iniciada pelo botão "Reativar usuário" no fim do detalhe do usuário inativo (USR 15.38), no lugar do bloco "Inativar usuário" do ativo, e pelo erro de e-mail de usuário inativo do convite (USR 15.30), que mostra "Reativar usuário" a quem tem `users.users.reactivate`, `users.users.read` sem escopo e `users.personalData.read`, e só quando o usuário inativo é encontrado pela busca do e-mail (a busca por e-mail exige a permissão de dados pessoais, ADR-055) e leva ao detalhe do usuário. O formulário DEVE ser de etapa única, com propriedade, setor e cargo, como o convite, sem campos travados (FR-015), e DEVE pedir confirmação antes de enviar (USR 16.04 a 16.07).

### Entidades principais

- **Usuário**: pessoa com situação (ativo, inativo, convite pendente, cadastro pendente), vínculo oficial e perfis; a reativação muda a situação de inativo para ativo ou, sem o autocadastro concluído, para cadastro pendente (FR-006).
- **Vínculo oficial**: propriedade, setor e cargo; na reativação é sempre novo.
- **Histórico funcional**: registro mostrado ao usuário, com a situação anterior e a nova, separado da auditoria.
- **Evento de auditoria**: registro de segurança da reativação, com valor anterior e novo, sem dados pessoais em texto claro.

## Critérios de sucesso *(obrigatório)*

### Resultados mensuráveis

- **SC-001**: Um colaborador com a permissão reativa um usuário inativo, informando o novo vínculo, em menos de 2 minutos, a partir do detalhe do usuário.
- **SC-002**: 100% das tentativas de reativar usuário que não está inativo, sem permissão ou sem vínculo válido são recusadas sem alterar o usuário.
- **SC-003**: 100% das reativações concluídas aparecem no histórico do usuário com a situação anterior e a nova, e geram evento de auditoria sem dados pessoais em texto claro.
- **SC-004**: Nenhum usuário reativado recupera o vínculo ou as responsabilidades da inativação; a conferência vale em 100% dos casos de teste, inclusive quando o novo vínculo coincide com o anterior.
- **SC-005**: Todo e-mail de usuário inativo que cai no convite leva quem convidou à orientação de reativar, e nenhum convite novo é criado para ele.
- **SC-006**: Nenhuma tela do MVP oferece a edição dos dados de outro usuário.

## Premissas

- A edição de outro usuário está fora do MVP por decisão (ADR-034); não é reaberta aqui. Se Produto a trouxer de volta, será uma spec nova.
- As TASK-USER-027, TASK-USER-031 e TASK-USER-038 passam a ser substituídas por esta spec; o que sobra delas é só a reativação.
- A reativação é executada pelo Serviço de Usuários, e a Auth API trata de sessões e acesso (ADR-016 e ADR-025).
- O novo vínculo segue as mesmas regras de compatibilidade do vínculo oficial usadas no convite e na transferência.
- A reativação é restrita a quem tem `users.users.reactivate`, sem escopo (FR-015); sem ela, vale a resposta de autorização do ADR-019. O ponto de entrada é o detalhe do usuário inativo, que só quem tem `users.users.read` sem escopo abre (SPEC-020); por isso quem reativa precisa das duas permissões (ADR-056).
- A máscara do CPF de outro usuário (FEAT-USER-004) é pendência separada e não bloqueia esta spec.
- O contrato muda no PR da spec e do plano: `reactivateUser` no contrato de Usuários e a finalidade de `issueTemporaryPassword` no de Autenticação e Acessos (ADR-056).
- Dependências: o [ADR-056 — Reativação de usuário](../../docs/02-arquitetura/adrs/ADR-056-reativacao-de-usuario.md), que completa a DOC-072 nas Q1 e Q2, e a validação pela UX/UI (Bianca Volpato) dos frames e textos da reativação, USR 16.04 a 16.16, que a nota da página marca como proposta (FR-016).
