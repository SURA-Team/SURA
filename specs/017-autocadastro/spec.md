# Especificação da funcionalidade: Autocadastro no primeiro acesso

**Branch da spec**: `feat/SPEC-017-autocadastro`

**Tarefa no Suricato**: SPEC-017

**Criada em**: 2026-11-23

**Entrada**: descrição de quem pediu: "Autocadastro no primeiro acesso. Use como base as Tasks TASK-USER-029 (docs/09-tasks/), a referência FEAT-USER-013 e as decisões já registradas no acervo. Descreva só o que ainda falta fazer, sem repetir o que já está entregue."

## Referências do acervo

O comportamento do autocadastro já está descrito e, em boa parte, entregue. Esta spec cobre só o que falta: levar ao aplicativo as telas da página da spec no Figma (ver "Telas e frames do Figma") e fechar as decisões que ainda estão em aberto.

- [FEAT-USER-013 — Autocadastro no primeiro acesso](../../docs/03-modulos/usuarios/features/feat-user-013-autocadastro-no-primeiro-acesso.md): fluxo, exceções, validações e critérios de aceite do autocadastro (não repetidos aqui).
- [Especificação de UX/UI — Usuários](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md), seção 8: etapas, campos, mensagens e estados do autocadastro.
- [Fluxo do Usuário — Convite e Primeiro Acesso](../../docs/05-experiencia-do-usuario/userflows/fluxo-de-convite-e-primeiro-acesso.md).
- [Contrato OpenAPI de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml): `getMyProfile`, `completeMyRegistration` e `lookupAddressByPostalCode`. Esta spec muda o contrato: a situação da foto de perfil nas respostas do próprio perfil (FR-010), a lista de campos com erro na recusa por validação (FR-002) e a resposta do limite de tentativas (FR-015). A mudança está no `plan.md`.
- [ADR-015](../../docs/02-arquitetura/adrs/ADR-015-fotos-pelo-servico-de-arquivos.md) (fotos pelo Serviço de Arquivos), [ADR-023](../../docs/02-arquitetura/adrs/ADR-023-verificacao-de-conteudo-e-antimalware.md) (verificação de conteúdo), [ADR-026](../../docs/02-arquitetura/adrs/ADR-026-convite-e-credencial-temporaria.md) (convite e credencial temporária) e [ADR-027](../../docs/02-arquitetura/adrs/ADR-027-consulta-de-endereco-por-cep-com-viacep.md) (consulta de CEP).
- Já entregue, fora desta spec: [TASK-USER-021](../../docs/09-tasks/backend/task-user-021-perfil-proprio-e-autocadastro.md) (backend do autocadastro) e [TASK-USER-022](../../docs/09-tasks/frontend/task-user-022-autocadastro-na-api-real.md) (autocadastro na API real, com os serviços, o mock de cliente e os componentes que esta spec reaproveita).
- Decisões relacionadas: [TASK-DOC-062](../../docs/09-tasks/documentacao/task-doc-062-formato-e-validacao-de-cnpj-cep-e-telefone.md) (formato do telefone, decidido na DOC-062) e [TASK-DOC-063](../../docs/09-tasks/documentacao/task-doc-063-formatos-de-imagem-aceitos.md) (formatos de imagem).
- Substitui a [TASK-USER-029](../../docs/09-tasks/frontend/task-user-029-atualizar-o-autocadastro-no-primeiro-acesso.md).

## Esclarecimentos

### Sessão 2026-12-04

Decisões já registradas, aplicadas sem nova pergunta:

- Q: Qual a validação do telefone? → A: só Brasil: DDD + 8 números (fixo) ou DDD + 9 números começando com 9 (celular), guardado só com números; o erro é o padrão de validação, com o campo e o motivo (DOC-062 q4, q5 e q6, Eduardo Kipper, 2026-11-06).
- Q: Quais formatos de foto a tela oferece? → A: os do ADR-015: JPEG, PNG, WebP e HEIC, até 10 MB, com HEIC convertido para JPEG na entrada; os frames passam a seguir o ADR-015, a mesma lista de imagens confirmada no esclarecimento de 2026-12-04 da SPEC-001.

Pergunta desta sessão:

- Q: Quando e onde aparece o aviso de foto recusada depois da conclusão do autocadastro? → A: ao abrir o aplicativo ou voltar a ele, se a foto de perfil foi recusada e o aviso ainda não foi visto, o pop-up USR 17.21 aparece uma vez; não depende das notificações (SPEC-028), e, quando elas existirem, também chega uma notificação.

### Sessão 2026-12-09

- Q: Qual a mensagem de CEP em formato inválido no autocadastro? → A: "Confira o CEP: são 8 números.", a mesma da propriedade (PROP 05.10, SPEC-005). (DEC-062 q1, Bee, 2026-12-09)
- Q: O link "Já tenho conta — Entrar" fica no autocadastro? → A: não; sai no MVP, porque a pessoa já está autenticada com a senha temporária. (DEC-074 q1, Bee, 2026-12-09)
- Q: O campo "E-mail de acesso" (USR 17.01 a 17.06) entra? → A: não; o e-mail vem do convite, e a UX/UI o tira dos frames. (DEC-074 q2, Bee, 2026-12-09)
- Q: O aceite de termo de uso e privacidade e outro dado obrigatório entram no MVP? → A: não (P-03 e P-05 da TASK-DOC-041). (DEC-074 q3, Bee, 2026-12-09)
- Q: O autocadastro tem rascunho? → A: não. (DEC-074 q4, Bee, 2026-12-09)
- Q: Quantas vezes a pessoa pode informar um CPF que já está em uso? → A: até 5 recusas em 24 horas; depois, o autocadastro é recusado até completar 24 horas da primeira recusa contada, sem consultar o CPF. A mensagem "Este CPF já tem uma conta na rede." continua (Eduardo Kipper, 2026-12-09, ADR-057 — CPF já em uso e limite de tentativas, do PR #205, que recebeu merge em 2026-12-13).

### Sessão 2026-12-10

- Q: O que a tela mostra depois de "Enviar nova foto" no pop-up do USR 17.21? → A: Com a foto escolhida, o botão vira "Enviando foto…"; o pop-up fecha quando o envio dá certo; se falhar, aparece um alerta com "Tentar novamente", como no USR 17.19. Frames: USR 17.23 e USR 17.24. (DEC-084 q1, Bee, 2026-12-10)
- Q: O que faz o "Cancelar" da etapa Dados (USR 17.01 a 17.06 e 17.22)? → A: Encerra a sessão e volta ao login, porque o autocadastro não tem rascunho (DEC-074 q4). (DEC-084 q2, Bee, 2026-12-10)
- Q: Quando aparece a foto já recusada na verificação durante o autocadastro? → A: Só quando a pessoa toca em "Criar conta"; enquanto está na etapa Perfil, a foto segue como em verificação (USR 17.15).
- Q: Qual texto aparece com o serviço de consulta de CEP fora do ar? → A: O do USR 17.09, como no CEP não encontrado; o do USR 17.10 fica para quando o próprio Serviço de Usuários não responde.

## Dependências entre specs

- **PR #205 — ADR-055 a ADR-057** (merge em 2026-12-13): o FR-015, a resposta 429 do contrato e as tarefas marcadas com ⏳ ADR-057 dependem do [ADR-057 — CPF já em uso no autocadastro e limite de tentativas](../../docs/02-arquitetura/adrs/ADR-057-cpf-ja-em-uso-e-limite-de-tentativas.md). A condição de merge do `AGENTS.md` ("Como agir", item 2) está cumprida.

## Telas e frames do Figma

Frames da página SPEC 017 — AUTOCADASTRO, seção Mobile, do arquivo WIREFRAME ([página](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3143-4590)). Os frames trazem os textos e os estados de cada tela; esta spec não copia propriedades visuais.

| Tela | Frames | Estados que se aplicam | Depende de |
| --- | --- | --- | --- |
| Dados pessoais | [USR 17.01 · Inicial](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3197-4450), [USR 17.02 · Preenchido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3197-4570), [USR 17.03 · Mensagens de validação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3197-4685), [USR 17.04 · Nome e sobrenome vazios](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3197-4801), [USR 17.05 · CPF já usado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3197-4916), [USR 17.06 · Servidor recusou o envio](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3197-5032) | Inicial, preenchido, erro | — |
| Endereço | [USR 17.07 · Consultando o CEP](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3198-4685), [USR 17.08 · CEP encontrado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3198-4829), [USR 17.09 · CEP não encontrado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3198-4972), [USR 17.10 · Consulta indisponível](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3198-5109), [USR 17.11 · CEP inválido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3198-5245) | Carregamento, preenchido, aviso com preenchimento manual, indisponível, erro | — |
| Perfil (foto) | [USR 17.12 · Inicial](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3198-5453), [USR 17.13 · Foto escolhida](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3198-5508), [USR 17.14 · Erro de tamanho](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3198-5571), [USR 17.15 · Foto em verificação](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3198-5626), [USR 17.16 · Foto recusada](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3198-5681) | Vazio/inicial, preenchido, erro, em verificação, recusado | — |
| Revisão e conclusão | [USR 17.17 · Revisão preenchida](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3199-4909), [USR 17.18 · Criando conta](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3199-5005), [USR 17.19 · Falha ao criar conta](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3199-5105), [USR 17.20 · Autocadastro concluído](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3199-5204), [USR 17.21 · Foto recusada — aviso ao abrir o app](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3199-5231) | Preenchido, carregamento, erro, indisponível, offline (no envio), sucesso, aviso | — |

Componentes do Design System: o indicador de etapas (stepper), campos de texto com máscara e mensagem de erro, botão de ação fixa no rodapé, alerta, pop-up e miniatura de foto, pelos nomes dos componentes já usados nas telas de Usuários.

**Estados que não se aplicam a esta tela:** vazio de lista (não há lista) e sem permissão (a tela exige só autenticação, e o usuário está em cadastro pendente). O estado offline é tratado como "Falha ao criar conta" (USR 17.19) no envio. Os frames não mostram o estado offline nas etapas anteriores ao envio.

> **Frame sem requisito — resolvido (`DEC-074` q2):** os frames da etapa Dados (USR 17.01 a 17.06) mostravam o campo "E-mail de acesso", travado e "Definido pelo convite.". O campo fica fora e já não aparece nesses frames; a Revisão (USR 17.17 a 17.19) continua mostrando o e-mail que veio do convite.

> **Frame novo (ADR-057):** o [USR 17.22 · Limite de tentativas com CPF já cadastrado](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3403-10435) mostra, na etapa Dados, o aviso "Muitas tentativas com CPF já cadastrado" com "Tente de novo amanhã ou fale com o RH." (FR-015).

> **Frames novos (DEC-084 q1):** [USR 17.23 · Foto recusada — Enviando nova foto](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3461-1321) e [USR 17.24 · Foto recusada — Falha ao enviar a nova foto](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3461-1353) mostram os estados depois de "Enviar nova foto" no USR 17.21. O texto do alerta do USR 17.24 ("Não foi possível enviar a foto" / "Confira sua conexão e tente de novo. A foto anterior continua recusada.") segue o alerta do USR 17.19.

> **Divergências entre frames e fontes:** nos pontos abaixo, o frame contradiz a [Especificação de UX/UI — Usuários](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md), aprovada, e vale a especificação (`AGENTS.md`, Spec-Driven Development, regra 8). Cada divergência vai à UX/UI como pedido de ajuste do frame, na descrição do PR.
>
> - USR 17.11: "Continuar: Perfil" aparece habilitado com o CEP em formato inválido; a seção 8.1 deixa "Continuar" desabilitado.
> - USR 17.14: "Continuar: Revisão" aparece habilitado com a foto acima de 10 MB; a seção 8.2 deixa "Continuar" desabilitado, com "Pular por agora" disponível.
> - USR 17.18: durante "Criando conta…", o "← Voltar" do topo e os "Editar" não aparecem esmaecidos; a seção 8.3 e o estado "Enviando" da seção 4.2 os esmaecem.
> - USR 17.07 a 17.19: as etapas 2 a 4 mostram "cerca de 2 min", "cerca de 1 min" e "menos de 1 min"; a seção 4.3 mantém "cerca de 3 min" em todas as etapas.
>
> No USR 17.04, "Informe seu nome." e "Informe seu sobrenome." valem no lugar de "Campo obrigatório.", que a seção 8 marca como proposto, sem frame (seção 14.1).

## Cenários de usuário e testes

### História de usuário 1 - Atualizar as quatro etapas ao desenho revisado (Prioridade: P1)

O funcionário convidado, depois de trocar a senha temporária, vê "Crie sua conta" em quatro etapas (Dados, Endereço, Perfil e Revisão), com "Etapa X de 4", igual aos frames da página da spec, e conclui o autocadastro com o aplicativo liberado ao final.

**Por que esta prioridade**: é o caminho obrigatório de todo funcionário convidado; enquanto ele não é concluído, o aplicativo não libera nenhuma outra função (FEAT-USER-013).

**Teste independente**: com um usuário em cadastro pendente, percorrer as quatro etapas com dados válidos e sem foto até a tela de conclusão e conferir cada tela contra os frames USR 17.01, 17.08, 17.12, 17.17 e 17.20.

**Cenários de aceite**:

1. **Dado** um usuário em cadastro pendente, **quando** ele abre o autocadastro, **então** vê a etapa Dados com o indicador "Etapa 1 de 4" e os campos nome, sobrenome, telefone e CPF, como no USR 17.01.
2. **Dado** dados pessoais válidos, **quando** ele toca em "Continuar", **então** segue para a etapa Endereço, e a etapa anterior aparece como concluída.
3. **Dado** o usuário na etapa Revisão, **quando** ele toca em "Editar" de um bloco (dados pessoais, endereço ou foto), **então** volta à etapa do bloco com os dados mantidos.
4. **Dado** a revisão com os dados corretos, **quando** ele toca em "Criar conta" e a resposta é de sucesso, **então** vê a tela de conclusão (USR 17.20) com "Ir para o início", e só então o aplicativo libera as demais funções, conforme as permissões.
5. **Dado** a rolagem de uma etapa longa, **quando** a tela rola, **então** a barra de ação fica fixa no rodapé onde o frame a mostra.
6. **Dado** a etapa Dados (USR 17.01 a 17.06 e 17.22), **quando** a pessoa toca em "Cancelar", **então** a sessão é encerrada e o aplicativo volta ao login, sem guardar o que foi preenchido (DEC-084 q2).

---

### História de usuário 2 - Validação dos dados pessoais (Prioridade: P1)

O funcionário vê, junto a cada campo recusado, a mensagem do frame, e um CPF já cadastrado leva a uma saída clara.

**Por que esta prioridade**: sem a validação visível, o funcionário não consegue corrigir o dado e concluir o cadastro.

**Teste independente**: na etapa Dados, enviar campos vazios, telefone sem DDD, CPF inválido e CPF já usado, e conferir contra os frames USR 17.03 a 17.06.

**Cenários de aceite**:

1. **Dado** nome e sobrenome vazios, **quando** ele toca em "Continuar", **então** cada campo mostra a mensagem de campo obrigatório, como no USR 17.04, e a etapa não avança.
2. **Dado** um telefone fora da regra, **quando** ele toca em "Continuar", **então** o campo mostra "Informe um telefone com DDD." (USR 17.03).
3. **Dado** um CPF com dígito verificador inválido ou com todos os números iguais, **quando** ele toca em "Continuar", **então** o campo mostra "Informe um CPF válido." (USR 17.03).
4. **Dado** um CPF já usado por outro usuário, **quando** o servidor recusa o autocadastro, **então** a tela leva à etapa Dados e mostra "Este CPF já tem uma conta na rede.", sem o link "Já tenho conta — Entrar", que saiu pela `DEC-074` q1 (USR 17.05).
5. **Dado** que o servidor recusa o envio por validação em campos de mais de uma etapa, **quando** a resposta chega, **então** a tela leva à primeira etapa que tem campo indicado, com o aviso "A conta não foi criada" no topo (USR 17.06).
6. **Dado** uma pessoa que teve 5 recusas por CPF já cadastrado em 24 horas, **quando** ela envia o autocadastro de novo, com qualquer CPF, **então** o envio é recusado sem consultar o CPF, a tela leva à etapa Dados e mostra "Muitas tentativas com CPF já cadastrado. Tente de novo amanhã ou fale com o RH.", como no USR 17.22, até completar 24 horas da primeira recusa contada (FR-015, ADR-057).

---

### História de usuário 3 - Endereço pelo CEP, com preenchimento manual (Prioridade: P1)

O funcionário informa o CEP e o endereço é preenchido; se o CEP não for encontrado ou o serviço de consulta falhar, ele preenche à mão e segue.

**Por que esta prioridade**: o endereço é obrigatório, e a falha da consulta não pode bloquear o cadastro (FEAT-USER-013 e ADR-027).

**Teste independente**: na etapa Endereço, testar um CEP existente, um inexistente, um com formato inválido e a consulta lenta, e conferir contra os frames USR 17.07 a 17.11.

**Cenários de aceite**:

1. **Dado** um CEP com 8 dígitos, **quando** a consulta está em andamento, **então** o campo mostra "Buscando o endereço…", os demais campos ficam esmaecidos e "Continuar" fica desabilitado (USR 17.07).
2. **Dado** um CEP encontrado, **quando** a consulta termina, **então** os campos Estado, Cidade, Logradouro e Bairro, separados, aparecem preenchidos e bloqueados, e Número e Complemento ficam editáveis (USR 17.08). Estado e Cidade são campos separados, como `state` e `city` no contrato; o campo único "Cidade / UF" sai.
3. **Dado** um CEP não encontrado, ou o serviço de consulta de CEP fora do ar ou sem resposta, **quando** a consulta termina, **então** o campo mostra "CEP não encontrado. Preencha o endereço abaixo." (USR 17.09); só quando o próprio Serviço de Usuários não responde, mostra "Não foi possível buscar o endereço agora. Preencha abaixo." (USR 17.10). Nos dois casos, os campos de endereço ficam editáveis e "Continuar" fica habilitado.
4. **Dado** um CEP em formato inválido, **quando** o usuário o digita, **então** o campo mostra "Confira o CEP: são 8 números." (DEC-062 q1), não há consulta e "Continuar" fica desabilitado (USR 17.11; seção 8.1 da [Especificação de UX/UI — Usuários](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md), ver "Divergências entre frames e fontes").

---

### História de usuário 4 - Foto de perfil opcional e seus estados (Prioridade: P2)

O funcionário escolhe, troca, remove ou pula a foto, e vê o resultado da verificação sem ficar bloqueado.

**Por que esta prioridade**: a foto é opcional; o cadastro conclui sem ela, mas a experiência da verificação assíncrona precisa estar correta.

**Teste independente**: na etapa Perfil, escolher uma foto válida, uma acima de 10 MB e uma recusada na verificação, e conferir contra os frames USR 17.12 a 17.16.

**Cenários de aceite**:

1. **Dado** nenhuma foto escolhida, **quando** a etapa abre, **então** aparecem "Escolher foto", "Continuar" e "Pular por agora" (USR 17.12).
2. **Dado** uma foto escolhida, **quando** a miniatura aparece, **então** o usuário pode "Trocar foto", "Remover foto" ou "Continuar" (USR 17.13).
3. **Dado** uma foto acima de 10 MB, **quando** ela é escolhida, **então** a tela mostra "O arquivo tem mais de 10 MB. Escolha outra foto.", "Continuar" fica desabilitado e "Pular por agora" segue disponível (USR 17.14; seção 8.2 da [Especificação de UX/UI — Usuários](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md), ver "Divergências entre frames e fontes").
4. **Dado** uma foto enviada, **quando** a verificação está em andamento, **então** a tela mostra "Foto em verificação. Você já pode continuar." e o usuário pode continuar (USR 17.15).
5. **Dado** uma foto recusada na verificação, **quando** a pessoa toca em "Criar conta" na Revisão, **então** a tela leva à etapa Perfil e oferece "Escolher outra foto" e "Continuar sem foto", e o autocadastro pode ser concluído sem ela (USR 17.16). Enquanto a pessoa ainda está na etapa Perfil, a recusa não aparece, e a foto segue como em verificação (USR 17.15).

---

### História de usuário 5 - Revisão, envio e falha ao criar a conta (Prioridade: P1)

O funcionário confere os dados, cria a conta e, se o envio falhar, mantém tudo o que preencheu e tenta de novo.

**Por que esta prioridade**: a falha de conexão não pode fazer o funcionário perder os dados.

**Teste independente**: na Revisão, criar a conta com sucesso, com o servidor indisponível e sem conexão, e conferir contra os frames USR 17.17 a 17.20.

**Cenários de aceite**:

1. **Dado** a etapa Revisão, **quando** ela abre, **então** mostra os blocos Dados pessoais, Endereço e Foto de perfil, cada um com "Editar" (USR 17.17).
2. **Dado** o envio em andamento, **quando** o usuário toca em "Criar conta", **então** o botão mostra "Criando conta…" e fica bloqueado, e "Voltar" e "Editar" ficam esmaecidos, inclusive o "← Voltar" do topo (USR 17.18; seção 8.3 da [Especificação de UX/UI — Usuários](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md), ver "Divergências entre frames e fontes").
3. **Dado** uma falha de conexão ou serviço indisponível, **quando** o envio falha, **então** o alerta "Não foi possível criar sua conta" aparece, os dados são mantidos, o botão vira "Tentar novamente" e a conta não é mostrada como criada (USR 17.19).
4. **Dado** a resposta de sucesso, **quando** ela chega, **então** a tela de conclusão aparece (USR 17.20); antes dela, a ação não aparece como concluída.

---

### História de usuário 6 - Aviso de foto recusada depois da conclusão (Prioridade: P3)

Quando a verificação recusa a foto depois que o funcionário já seguiu em frente, ele é avisado e pode enviar outra.

**Por que esta prioridade**: não impede o cadastro, mas fecha o ciclo da foto em verificação (USR 17.15 promete "Avisaremos quando terminar").

**Teste independente**: recusar uma foto depois da conclusão e conferir o pop-up contra o USR 17.21. O aviso aparece ao abrir o aplicativo ou voltar a ele (FR-010).

**Cenários de aceite**:

1. **Dado** uma foto recusada depois da conclusão, **quando** o aviso é exibido, **então** o pop-up "Sua foto foi recusada" mostra "Enviar nova foto", que abre a escolha de foto, e "Agora não", que o fecha (USR 17.21).
2. **Dado** uma foto de perfil recusada depois da conclusão e ainda sem aviso visto, **quando** o usuário abre o aplicativo ou volta a ele, **então** o pop-up do USR 17.21 aparece uma vez e não volta depois de "Agora não" para a mesma foto (FR-010).
3. **Dado** o pop-up do USR 17.21, **quando** o usuário toca em "Enviar nova foto" e escolhe uma foto, **então** o botão mostra "Enviando foto…"; se o envio der certo, o pop-up fecha; se falhar, aparece um alerta com "Tentar novamente", como no USR 17.19 (DEC-084 q1; USR 17.23 e USR 17.24).

---

### Casos de borda

- O aplicativo fecha antes da conclusão: no próximo acesso, volta ao formulário de autocadastro (FEAT-USER-013).
- Falta de permissão de acesso às fotos do aparelho: **PENDENTE (UX/UI):** nenhum frame da página mostra este estado. Falta o frame da etapa Perfil (Etapa 3 de 4) com a orientação para permitir o acesso; o frame mais próximo é o USR 17.12 (sem foto), com o alerta no padrão do USR 17.14. Até o frame, a tela não tem texto próprio para este caso, e "Pular por agora" continua disponível (FR-005).
- O usuário volta a uma etapa anterior: os dados já preenchidos são mantidos.
- A pessoa erra o próprio CPF várias vezes, ou de fato já tem conta, e chega a 5 recusas por CPF em uso em 24 horas: fica sem concluir o autocadastro até completar 24 horas da primeira recusa contada, inclusive se corrigir o CPF (FR-015).
- CEP alterado depois de encontrado: o endereço é consultado de novo e o preenchido é substituído.
- Falha de conexão ou serviço indisponível no envio: dados mantidos e nova tentativa segura (a repetição não duplica o cadastro).
- Mensagem de falta de permissão (se aparecer em qualquer chamada): não mostra o nome técnico da permissão.

## Requisitos

### Requisitos funcionais

- **FR-001**: O aplicativo DEVE mostrar "Crie sua conta" em quatro etapas (Dados, Endereço, Perfil e Revisão), com "Etapa X de 4", conforme os frames USR 17.01, 17.08, 17.12 e 17.17.
- **FR-002**: O aplicativo DEVE mostrar, junto a cada campo recusado, as mensagens dos frames USR 17.03, 17.04 e 17.05, e DEVE levar o usuário à primeira etapa que tem campo indicado quando o servidor recusar o envio (USR 17.06).
- **FR-003**: Um CPF já usado DEVE levar à etapa Dados com a mensagem do USR 17.05. O link "Já tenho conta — Entrar" NÃO DEVE aparecer (`DEC-074` q1), como no USR 17.05. A resposta NÃO DEVE dizer a quem o CPF pertence nem a situação dessa pessoa (ADR-057, item 1).
- **FR-004**: O aplicativo DEVE mostrar os estados do endereço pelo CEP: consulta em andamento, encontrado, não encontrado com preenchimento manual e inválido, conforme os frames USR 17.07 a 17.11. Com o serviço de consulta de CEP fora do ar, DEVE aparecer o texto do USR 17.09, como no CEP não encontrado; o texto do USR 17.10 DEVE aparecer só quando o próprio Serviço de Usuários não responde; a mensagem de CEP inválido DEVE ser "Confira o CEP: são 8 números.", a mesma da propriedade (DEC-062 q1).
- **FR-005**: A foto de perfil DEVE ser opcional e permitir escolher, trocar, remover e pular, com os estados de erro de tamanho, foto em verificação e foto recusada (USR 17.12 a 17.16), e uma foto recusada NÃO DEVE impedir a conclusão. A foto recusada na verificação DEVE aparecer só quando a pessoa toca em "Criar conta", e não enquanto ainda está na etapa Perfil.
- **FR-006**: A revisão DEVE mostrar dados pessoais, endereço e foto, cada bloco com "Editar", o estado de envio ("Criando conta…") e a falha ao criar a conta com os dados mantidos e "Tentar novamente" (USR 17.17, 17.18 e 17.19).
- **FR-007**: A ação DEVE aparecer como concluída só depois da resposta de sucesso; em falha, o aplicativo DEVE informar que ela não foi concluída e permitir repetir.
- **FR-008**: A tela de conclusão DEVE mostrar "Ir para o início" (USR 17.20), e o aplicativo só libera as demais funções depois dela.
- **FR-009**: A mensagem de falta de permissão NÃO DEVE mostrar o nome técnico da permissão.
- **FR-010**: Quando a foto de perfil for recusada depois da conclusão, o aplicativo DEVE mostrar o pop-up do USR 17.21, com "Enviar nova foto" e "Agora não", ao ser aberto ou ao voltar ao primeiro plano, uma única vez por foto recusada; "Agora não" fecha o pop-up, e ele não volta para a mesma foto. O aviso NÃO DEVE depender das notificações do aplicativo; quando elas existirem (SPEC-028), a recusa também gera uma notificação. A situação da foto vem do servidor, e o aplicativo só guarda que o aviso já foi visto.
- **FR-011**: A tela DEVE oferecer os formatos de foto do ADR-015 (JPEG, PNG, WebP e HEIC, até 10 MB, com HEIC convertido para JPEG na entrada), e o servidor valida de novo. Os frames USR 17.12 a 17.16 citam essa lista ("JPEG, PNG, WebP ou HEIC, até 10 MB.").
- **FR-012**: O telefone DEVE ser só do Brasil, com DDD obrigatório: DDD + 8 números (fixo) ou DDD + 9 números começando com 9 (celular), e DEVE ser guardado só com números, sem máscara; a máscara "(12) 34567-8901" é só de exibição. Fora da regra, o campo DEVE mostrar "Informe um telefone com DDD." (USR 17.03), e o servidor DEVE recusar com o erro padrão de validação, com o campo e o motivo (DOC-062 q4, q5 e q6).
- **FR-013**: A barra de ação DEVE ficar fixa no rodapé enquanto a tela rola, onde o frame a mostra, e textos, cores, espaçamentos e componentes DEVEM seguir os frames e o Design System.
- **FR-014**: O aplicativo DEVE reaproveitar os serviços, o mock de cliente e os componentes criados na TASK-USER-022, sem regra de negócio no cliente além da validação de resposta rápida (a regra vale no servidor).
- **FR-015**: Depois de 5 recusas por CPF já cadastrado em 24 horas, o autocadastro da pessoa DEVE ser recusado, sem consultar o CPF, até completar 24 horas da primeira recusa contada, e a tela DEVE mostrar, na etapa Dados, "Muitas tentativas com CPF já cadastrado. Tente de novo amanhã ou fale com o RH.". O limite vale no servidor, e cada recusa, por CPF em uso ou pelo limite, fica na auditoria sem o CPF em texto claro (ADR-057 — CPF já em uso e limite de tentativas, itens 2 a 4). Tela: USR 17.22.
- **FR-016**: Depois de "Enviar nova foto" no pop-up do USR 17.21, com a foto escolhida, o botão DEVE mostrar "Enviando foto…"; o pop-up DEVE fechar quando o envio der certo; se falhar, DEVE aparecer o alerta "Não foi possível enviar a foto" / "Confira sua conexão e tente de novo. A foto anterior continua recusada." com "Tentar novamente", como no USR 17.19 (DEC-084 q1, na [aba Decisões do Suricato](https://suricatotask.lovable.app/decisoes)). Frames: USR 17.23 e USR 17.24.
- **FR-017**: "Cancelar" na etapa Dados (USR 17.01 a 17.06 e 17.22) DEVE encerrar a sessão e voltar ao login, sem guardar o que foi preenchido, porque o autocadastro não tem rascunho (DEC-084 q2 e DEC-074 q4).

### Entidades principais

- **Autocadastro**: dados pessoais (nome, sobrenome, telefone e CPF), endereço (CEP, estado, cidade, logradouro, número, bairro e complemento) e foto de perfil opcional, que passam o usuário de cadastro pendente a ativo (definidos na FEAT-USER-013 e no contrato de Usuários; não alterados aqui).
- **Foto de perfil**: arquivo enviado ao Serviço de Arquivos, com situação de verificação (em verificação, aprovada ou recusada).

## Critérios de sucesso

### Resultados mensuráveis

- **SC-001**: Cada um dos 24 frames USR 17.01 a 17.24 tem a tela ou o estado correspondente no aplicativo, conferidos pela UX.
- **SC-002**: Um funcionário conclui o autocadastro com dados válidos e sem foto em até 3 minutos, o tempo anunciado na primeira etapa ("cerca de 3 min").
- **SC-003**: Em 100% dos envios que falham, os dados preenchidos são mantidos e o funcionário repete o envio sem digitar de novo.
- **SC-004**: Em 100% dos casos de campo recusado, o funcionário vê a mensagem do frame junto ao campo, sem avançar com erro.
- **SC-005**: Nenhuma tela mostra o nome técnico de permissão nem de erro ao funcionário.

## Premissas

- O funcionário já concluiu a troca da senha temporária e está em cadastro pendente; o primeiro acesso e a troca de senha estão fora desta spec.
- O backend, o contrato e a consulta de CEP já existem (TASK-USER-021, TASK-USER-016) e mudam para o limite de tentativas (FR-015, ADR-057), a lista de campos recusados (FR-002), a situação da foto nas respostas do próprio perfil (FR-010) e o vínculo da foto nova em `updateMyProfile`; o detalhe está no `plan.md`; o e-mail do convite é tratado pelas TASK-AUTH-041 e TASK-AUTH-043.
- O mock de cliente da TASK-USER-022 continua disponível para os estados que o servidor ainda não reproduz.
- Ficaram decididas pela `DEC-074`, e a Especificação de UX/UI — Usuários (seção 8) e a FEAT-USER-013 foram atualizadas com elas neste PR: o link "Já tenho conta — Entrar" sai (q1); o autocadastro não tem rascunho (q4); outro dado obrigatório e o aceite de termo de uso e privacidade ficam fora do MVP (q3). Segue aberto na especificação, e não é decidido aqui, o alinhamento das maiúsculas no texto da etapa. Se alguma dessas decisões mudar uma tela, esta spec é atualizada antes do plano.
- O trabalho é no aplicativo (`apps/mobile/`) e segue o `apps/mobile/AGENTS.md`.
