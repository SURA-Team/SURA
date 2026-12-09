# Especificação da funcionalidade: Validação de CNPJ, CEP e telefone

**Branch da spec**: `docs/SPEC-021-validacao-de-cnpj-cep-e-telefone`

**Tarefa no Suricato**: SPEC-021 — Validação de CNPJ, CEP e telefone

**Criada em**: 2026-11-23

**Entrada**: descrição de quem pediu: "Validação de CNPJ, CEP e telefone. Use como base as Tasks TASK-ORG-055, TASK-DOC-062 (docs/09-tasks/), a referência FEAT-USER-013 e as decisões já registradas no acervo. Descreva só o que ainda falta fazer, sem repetir o que já está entregue."

**Módulo**: Transversal (Estrutura Organizacional e Usuários). As specs de Propriedades e de Autocadastro usam esta spec e a citam em vez de repetir as regras de formato.

## Referências do acervo

Esta spec descreve só o que falta. O que já está decidido ou entregue fica nos documentos abaixo e não é repetido aqui.

- [FEAT-USER-013 — Autocadastro no primeiro acesso](../../docs/03-modulos/usuarios/features/feat-user-013-autocadastro-no-primeiro-acesso.md): o CEP do autocadastro tem 8 dígitos e o CPF já tem dígito verificador; a validação do telefone está **PENDENTE** nela.
- [ADR-027 — Consulta de endereço por CEP com ViaCEP](../../docs/02-arquitetura/adrs/ADR-027-consulta-de-endereco-por-cep-com-viacep.md): o CEP é aceito com 8 dígitos, com ou sem hífen, e o formato inválido é recusado com HTTP 400 sem consultar o ViaCEP. A consulta de CEP é ajuda ao preenchimento, e não validação de existência.
- [ADR-033 — Consulta de empresa por CNPJ com a BrasilAPI](../../docs/02-arquitetura/adrs/ADR-033-consulta-de-empresa-por-cnpj-com-brasilapi.md): o CNPJ da consulta é aceito com 14 dígitos, com ou sem máscara, e a regra do dígito verificador "é a da TASK-DOC-062 e da TASK-ORG-055", isto é, a que esta spec define. Com o CNPJ com letras aceito (DOC-062, q2), o texto "14 dígitos" do ADR-033 fica desatualizado e deve passar a "14 caracteres" no PR da spec e do plano.
- [DOC-062 — Formato e validação de CNPJ, CEP e telefone](https://suricatotask.lovable.app/decisoes), na aba Decisões do Suricato, decidida por Eduardo Kipper em 2026-11-06 e 2026-11-09: dígito verificador do CNPJ e recusa de CNPJ com todos os caracteres iguais (q1), CNPJ com letras (q2), CEP (q3), telefone (q4), erro padrão de validação (q5), gravação sem máscara (q6) e ADR próprio para a regra do telefone (q7, revista em 2026-11-24; veja Esclarecimentos).
- [ADR-011 — Validação HTTP 400 segura e estrita](../../docs/02-arquitetura/adrs/ADR-011-validacao-http-400-segura-e-estrita.md): o erro de validação é HTTP 400 com `VALIDATION_ERROR` e identifica o campo sem devolver o valor.
- [Contrato OpenAPI de Estrutura Organizacional](../../docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml): `PropertyInput`, `PropertyUpdateInput` e `Property` (`document`, `zipCode`, `phone`).
- [Contrato OpenAPI de Usuários](../../docs/04-contratos/openapi/usuarios.openapi.yaml): `completeMyRegistration` e `updateMyProfile` (`phone`, `address.postalCode`), com o telefone marcado como `PENDENTE`.
- [Regras de Negócio — Estrutura Organizacional](../../docs/03-modulos/estrutura-organizacional/regras-de-negocio.md), que também contém as `RN-USER`: o cadastro de propriedade exige o CNPJ e o endereço com CEP (`RN-ORG-198`). Nenhuma regra atual trata do formato de CNPJ, CEP ou telefone, e esta spec não cria regra nova lá: as regras de formato ficam nesta spec e nos contratos (ADR-039, item 6).
- [Especificação de UX/UI de Estrutura Organizacional](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-estrutura-organizacional.md), seções 5.2 (cadastro de propriedade) e 5.4 (edição), e [Especificação de UX/UI de Usuários](../../docs/05-experiencia-do-usuario/especificacoes/especificacao-de-ux-ui-usuarios.md), seção 8 (autocadastro).
- Tasks substituídas por esta spec: [TASK-DOC-062](../../docs/09-tasks/documentacao/task-doc-062-formato-e-validacao-de-cnpj-cep-e-telefone.md) e [TASK-ORG-055](../../docs/09-tasks/backend/task-org-055-validacoes-de-formato-no-backend.md).

### O que falta hoje

- O `org-api` valida o CNPJ só por 14 dígitos, sem dígito verificador, e o aplicativo só conta os dígitos. No aplicativo, o CPF tem dígito verificador e o CNPJ não. Nenhum dos dois aceita o CNPJ com letras da Receita Federal.
- O `zipCode` e o `phone` da propriedade não têm formato no contrato nem validação no `org-api`.
- O `phone` do usuário não tem validação no `users-api` nem no contrato de Usuários.
- O `postalCode` do endereço do usuário já tem o formato de 8 dígitos no contrato; falta garantir que a mesma regra e o mesmo tratamento valem em todos os pontos de entrada do CEP.
- Os contratos não registram a regra nem o erro dessas validações.

## Esclarecimentos

### Sessão 2026-11-24

As respostas abaixo já estavam decididas na DOC-062 da aba Decisões do Suricato e foram incorporadas sem nova pergunta:

- P: O CNPJ exige dígito verificador e recusa CNPJ com todos os caracteres iguais? → R: Sim, no aplicativo e no servidor (DOC-062, q1).
- P: O CNPJ aceita o formato com letras da Receita Federal? → R: Sim (DOC-062, q2).
- P: Qual é o formato do CEP e onde vale? → R: 8 números, gravado sem hífen, na propriedade e no endereço do usuário (DOC-062, q3).
- P: Qual é o formato do telefone? → R: Só do Brasil: DDD seguido de 8 números (fixo) ou de 9 números começando com 9 (celular), gravado só com os números (DOC-062, q4).
- P: Que erro o sistema devolve e como grava os valores? → R: O erro padrão de validação, com o campo e o motivo, e os valores gravados sem máscara (DOC-062, q5 e q6).
- P: Onde fica a regra do telefone, que vale para dois módulos? → R: A DOC-062, q7, pedia um ADR próprio. Foi revista em 2026-11-24 (pergunta sobre as regras de negócio, abaixo): a regra fica nesta spec e nos contratos, sem ADR.

Perguntas feitas nesta sessão:

- P: O que acontece com as propriedades e os usuários já gravados com CNPJ, CEP ou telefone fora das novas regras? → R: Os dados gravados não mudam, e não há migração: a regra vale para o campo enviado no cadastro ou na edição, a edição que não envia o campo não é bloqueada, e o valor antigo é devolvido como está. Hoje não há servidor de homologação nem de produção.
- P: Quando alguém digita o telefone com o código do país (+55), o sistema aceita e grava sem ele, ou recusa? → R: Aceita o prefixo "+55" opcional, só quando vem com o "+", e grava sem ele.
- P: O sistema confere só que o DDD do telefone tem 2 números, ou também que esse DDD existe no Brasil? → R: Aceita só os DDDs que existem no Brasil, pela lista oficial da Anatel (67 códigos), listada em [contracts/regras-de-formato.md](contracts/regras-de-formato.md).
- P: No CNPJ com letras, o sistema aceita letras minúsculas e as grava em maiúsculas, ou aceita só maiúsculas? → R: Aceita minúsculas e grava em maiúsculas, no aplicativo e no servidor.
- P: As regras de formato também viram regras de negócio no acervo e ADR do telefone? → R: Não. Elas ficam nesta spec e nos contratos, que já as registram, citando a DOC-062: no trabalho novo, só contratos e ADRs de mão única continuam em `docs/` (ADR-039, item 6), uma decisão mora em um lugar só, e a DOC-062 não é de mão única. Decisão de Eduardo Kipper em 2026-11-24, durante o `/speckit-plan`; a q7 da DOC-062 deve ser reaberta com esta resposta.

### Sessão 2026-12-09

- P: O PROP 21.02 diz "CNPJ válido. Vamos salvar como 12.345.678/0001-95.", com máscara, mas o CNPJ é gravado sem máscara; qual dos dois vale? → R: Os dois: o texto da tela fica, e a máscara é só a forma de exibir o CNPJ ao colaborador; o valor enviado ao servidor e gravado segue com os 14 caracteres, sem máscara (DOC-062, q6, e FR-002), sem mudança na decisão (revisão dos frames do Figma, 2026-12-09).

## Telas e frames do Figma

Frames da página SPEC 021 — VALIDAÇÃO DE CNPJ, CEP E TELEFONE, seção Mobile, do arquivo WIREFRAME ([página](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3148-4590)). Os frames trazem os textos e os estados de cada tela; esta spec não copia propriedades visuais. Esta funcionalidade não cria tela: ela define a validação de campos de telas que já existem e são especificadas pelas specs de Propriedades e de Autocadastro, e a página desenha só os estados de campo que ela acrescenta.

| Tela | Frames | Estados que se aplicam |
| --- | --- | --- |
| Cadastro de propriedade | [PROP 21.01 · CNPJ inválido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3148-4593), [PROP 21.02 · CNPJ sem pontuação aceito](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3148-4720), [PROP 21.03 · CEP fora do formato](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3148-4831), [PROP 21.04 · CEP com ou sem hífen](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3148-4963), [PROP 21.05 · Telefone inválido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3148-5101), [PROP 21.06 · Telefone vazio aceito](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3148-5207) | Preenchido, erro (campo indicado e envio bloqueado); campo opcional vazio aceito |
| Edição de propriedade | [PROP 21.07 · Dados gerais com CNPJ inválido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3148-5310), [PROP 21.08 · Endereço com CEP fora do formato](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3148-5396), [PROP 21.09 · Contato com telefone inválido](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3148-5511), [PROP 21.10 · Dado antigo fora da regra](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3148-5599) | Preenchido, erro, valor antigo fora da regra |
| Envio e sem conexão | [PROP 21.11 · Enviando (servidor valida)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3179-41354), [PROP 21.12 · Servidor recusou um campo](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3148-5804), [PROP 21.13 · Sem conexão (validação no aparelho)](https://www.figma.com/design/3MlgOKlfzupVt9GX9dqxdw/WIREFRAME?node-id=3148-5918) | Carregamento (enviando), erro do servidor (HTTP 400 com o campo), offline |

O autocadastro não tem frame nesta página: os estados de telefone e CEP dele estão na página SPEC 017 — AUTOCADASTRO, em USR 17.01 e 17.02 (dados), USR 17.03 (telefone inválido, "Informe um telefone com DDD."), USR 17.11 (CEP inválido) e USR 17.18 (criando a conta, enquanto o servidor valida).

Os estados inicial, vazio, sucesso, indisponível, sem permissão e confirmação não se aplicam a esta funcionalidade, porque ela só define a validação de campos. As mensagens são as dos frames: "CNPJ inválido. Confira os números." (PROP 21.01 e 21.07), "Informe um telefone com DDD." (PROP 21.05 e 21.09, o mesmo texto do autocadastro) e, para o CEP, "Confira o CEP: são 8 números." na propriedade (PROP 21.03 e 21.08) e "Informe um CEP válido." no autocadastro (USR 17.11). Sem conexão, a validação de formato no aparelho continua funcionando e a recusa do servidor só ocorre ao enviar (PROP 21.13).

> **Divergência resolvida:** os dois lados conciliam: vale o texto da tela, "CNPJ válido. Vamos salvar como 12.345.678/0001-95.", em que a máscara é só a forma de exibir o CNPJ ao colaborador, e vale a regra de gravação, com os 14 caracteres sem máscara (DOC-062, q6, e FR-002).

## Cenários de usuário e testes *(obrigatório)*

### História de usuário 1 - CNPJ da propriedade com dígito verificador válido (Prioridade: P1)

Quem cadastra ou edita uma propriedade informa o CNPJ, só com números ou no formato com letras da Receita Federal (DOC-062, q2). O sistema recusa um CNPJ cujo dígito verificador não confere ou que tem todos os caracteres iguais (DOC-062, q1), no aplicativo, para resposta rápida, e no servidor, onde a regra vale (princípio VIII da constituição). Um CNPJ válido segue normalmente para a consulta do nome sugerido (ADR-033) e para o cadastro.

**Por que esta prioridade**: o CNPJ identifica a propriedade e é único. Hoje um CNPJ digitado com um dígito trocado é aceito e grava um cadastro que não corresponde a nenhuma empresa, e o CNPJ com letras, emitido pela Receita Federal, é recusado.

**Teste independente**: cadastrar uma propriedade com um CNPJ de dígito verificador errado e conferir que é recusado; cadastrar com um CNPJ válido só com números e com um CNPJ válido com letras e conferir que ambos são aceitos.

**Cenários de aceite**:

1. **Dado** o cadastro de propriedade aberto, **quando** o colaborador informa um CNPJ de 14 caracteres com dígito verificador inválido ou com todos os caracteres iguais, **então** o campo é indicado como inválido, o envio fica bloqueado e nenhuma consulta de nome é feita (DOC-062, q1), como no PROP 21.01 e, na edição, no PROP 21.07.
2. **Dado** um CNPJ com dígito verificador inválido enviado direto ao servidor no cadastro ou na edição, **quando** o servidor valida, **então** responde HTTP 400 com o campo identificado, sem devolver o valor informado, e a tela indica o campo recusado (PROP 21.12).
3. **Dado** um CNPJ válido, com ou sem máscara, **quando** o colaborador conclui o cadastro, **então** a propriedade é gravada com o CNPJ só com os 14 caracteres, sem máscara (DOC-062, q6). No aplicativo, o CNPJ aceito é confirmado com a máscara, só para exibição: "CNPJ válido. Vamos salvar como 12.345.678/0001-95." (PROP 21.02).
4. **Dado** um CNPJ válido já cadastrado em outra propriedade, **quando** o colaborador conclui o cadastro, **então** continua valendo o comportamento atual de CNPJ duplicado (`PROPERTY_ALREADY_EXISTS`), que esta spec não altera.
5. **Dado** um CNPJ válido no formato com letras da Receita Federal, com letras maiúsculas ou minúsculas, **quando** o colaborador conclui o cadastro, **então** ele é aceito pela mesma regra de dígito verificador e gravado com os 14 caracteres, com as letras em maiúsculas e sem máscara (DOC-062, q2).

---

### História de usuário 2 - Telefone com formato definido (Prioridade: P1)

O telefone da propriedade e o telefone do usuário (autocadastro e perfil) passam a ter um formato único, só do Brasil: DDD seguido de 8 números (fixo) ou de 9 números começando com 9 (celular) (DOC-062, q4), com um DDD que existe, pela lista oficial da Anatel. Hoje o telefone do usuário aceita qualquer texto não vazio, e o da propriedade aceita qualquer texto. O formato é o mesmo no aplicativo e no servidor.

**Por que esta prioridade**: o telefone é obrigatório no autocadastro, e a TASK-USER-029 do aplicativo depende desta regra para fechar o critério de telefone. Sem ela, o autocadastro grava telefones inutilizáveis.

**Teste independente**: enviar telefones válidos e inválidos no autocadastro e no cadastro de propriedade e conferir que só os válidos são aceitos, com a mesma regra nos dois lugares.

**Cenários de aceite**:

1. **Dado** o formulário de autocadastro ou o cadastro de propriedade, **quando** o telefone é informado fora do formato definido, **então** o campo é indicado com "Informe um telefone com DDD." (PROP 21.05 e 21.09 na propriedade; USR 17.03, da página SPEC 017, no autocadastro) e o envio fica bloqueado.
2. **Dado** um telefone fora do formato enviado direto ao servidor, **quando** o servidor valida, **então** responde HTTP 400 com o campo identificado, sem devolver o valor.
3. **Dado** um telefone válido, fixo ou celular, com ou sem máscara e com ou sem o prefixo "+55", **quando** o cadastro é concluído, **então** o telefone é gravado só com os números, sem o código do país: o DDD seguido dos 8 ou 9 números (DOC-062, q4 e q6).
4. **Dado** o telefone opcional da propriedade, **quando** é deixado em branco, **então** o cadastro segue sem erro; o formato só se aplica quando há valor (PROP 21.06).
5. **Dado** o perfil do usuário, **quando** o usuário altera o telefone, **então** vale a mesma regra do autocadastro.

---

### História de usuário 3 - CEP com o mesmo formato em todos os pontos de entrada (Prioridade: P2)

O CEP da propriedade (cadastro e edição) e o CEP do endereço do usuário (autocadastro e perfil) são aceitos com 8 dígitos, com ou sem hífen, e gravados só com os dígitos (DOC-062, q3). CEP fora do formato é recusado sem consultar o ViaCEP, como já decidido no ADR-027.

**Por que esta prioridade**: a regra do CEP já está decidida e já vale no autocadastro; falta estendê-la à propriedade, que hoje não tem formato no contrato nem no servidor. O risco é menor que o das outras duas.

**Teste independente**: enviar CEP de 7 dígitos, de 9 dígitos, com letras e válido à propriedade e ao usuário e conferir a recusa ou a aceitação.

**Cenários de aceite**:

1. **Dado** o cadastro ou a edição de propriedade, **quando** o CEP não tem 8 dígitos (ignorando o hífen), **então** o campo é indicado e o envio fica bloqueado (PROP 21.03 e 21.08).
2. **Dado** o endereço do usuário no autocadastro ou no perfil, **quando** o CEP não tem 8 dígitos, **então** o campo é indicado (USR 17.11, da página SPEC 017), sem consulta ao ViaCEP.
3. **Dado** um CEP fora do formato enviado direto ao servidor da propriedade ou do usuário, **quando** o servidor valida, **então** responde HTTP 400 com o campo identificado.
4. **Dado** um CEP válido, com ou sem hífen, **quando** o cadastro é concluído, **então** é gravado só com os 8 dígitos (PROP 21.04).
5. **Dado** um CEP de formato válido que o ViaCEP não encontra, **quando** o colaborador preenche o endereço manualmente, **então** o CEP é aceito, porque a consulta é ajuda e não validação de existência (ADR-027).

---

### História de usuário 4 - Regras e erros registrados nos contratos (Prioridade: P2)

Cada validação tem o padrão do campo, a regra e o código de erro registrados nos contratos de Estrutura Organizacional e de Usuários, para que o servidor e o aplicativo validem da mesma forma. As regras ficam nesta spec e nos contratos, sem regra de negócio nem ADR novos (ADR-039, item 6). O contrato é alterado no PR da spec e do plano, antes do código (princípio II da constituição).

**Por que esta prioridade**: sem o registro no contrato, o aplicativo e o servidor voltam a divergir, e a revisão cruzada não tem o que conferir.

**Teste independente**: conferir que o contrato traz o padrão, a regra e o código de erro de cada campo, citando a DOC-062, sem `PENDENTE` no telefone do contrato de Usuários.

**Cenários de aceite**:

1. **Dado** as regras decididas, **quando** os contratos são atualizados, **então** a descrição de cada campo validado traz a regra e cita a decisão de origem (DOC-062).
2. **Dado** o contrato de Estrutura Organizacional, **quando** atualizado, **então** `document`, `zipCode` e `phone` de `PropertyInput` e `PropertyUpdateInput` trazem o padrão e o erro de cada validação.
3. **Dado** o contrato de Usuários, **quando** atualizado, **então** `phone` de `completeMyRegistration` e de `updateMyProfile` traz o padrão e o erro, a pendência de telefone sai e os exemplos passam à forma gravada, só com os números (hoje `+5541999998888`).

---

### Casos de borda

- CNPJ, CEP ou telefone digitados com máscara, espaços ou pontuação: o sistema aceita a máscara e a retira antes de validar e gravar (DOC-062, q6).
- CNPJ digitado sem pontuação: o aplicativo o mostra com a máscara na confirmação "Vamos salvar como" (PROP 21.02), mas o valor enviado e gravado continua sem máscara; a máscara da tela não muda o dado salvo.
- CNPJ com letras minúsculas: aceito, e as letras são gravadas em maiúsculas, para que o mesmo CNPJ tenha uma só forma gravada e a regra de CNPJ único valha.
- CNPJ com menos ou mais de 14 caracteres, ou fora do formato da Receita Federal (as 12 primeiras posições com letras ou números e os 2 dígitos verificadores só com números): recusado como fora do formato.
- CNPJ com todos os caracteres iguais, como "00000000000000": recusado, mesmo que o cálculo do dígito verificador confira (DOC-062, q1).
- Telefone com o prefixo "+55": aceito, e gravado sem o código do país. O prefixo só é reconhecido com o "+": sem ele, o número é validado como foi digitado, e um "55" a mais o deixa fora do formato. Outro código de país, como "+1", é recusado, porque só vale telefone do Brasil (DOC-062, q4).
- Telefone com DDD que não existe no Brasil, como 20 ou 30: recusado, mesmo com a quantidade certa de números. Vale a lista oficial de DDDs da Anatel, com 67 códigos, em [contracts/regras-de-formato.md](contracts/regras-de-formato.md).
- CEP "00000000": tem formato válido; a existência não é verificada pela validação (ADR-027).
- Campo opcional em branco (telefone da propriedade): não é validado.
- Edição do perfil: só os campos enviados são validados, e um campo não enviado mantém o valor atual. Edição de propriedade: substitui a propriedade inteira, então o CNPJ e o CEP são sempre enviados e validados, e o telefone, quando enviado.
- Registros já gravados que não atendem às novas regras: os dados gravados não mudam, e não há migração. A regra vale para o campo enviado no cadastro ou na edição; a edição que não envia o campo não é bloqueada por um valor antigo, e o valor antigo é devolvido como está. Na edição de propriedade, que envia todos os campos, o valor antigo fora da regra é indicado para correção (PROP 21.10). Hoje não há servidor de homologação nem de produção, então esses registros existem só nos ambientes de desenvolvimento.
- A resposta de erro identifica o campo recusado e nunca devolve o valor informado (ADR-011), para não expor CNPJ nem telefone em log ou mensagem.

## Requisitos *(obrigatório)*

### Requisitos funcionais

- **FR-001**: O sistema DEVE recusar o CNPJ da propriedade, no cadastro e na edição, quando o dígito verificador não confere ou quando todos os caracteres são iguais, com HTTP 400 (DOC-062, q1).
- **FR-002**: O sistema DEVE aceitar o CNPJ só com números ou no formato com letras da Receita Federal (DOC-062, q2), com ou sem máscara e com letras maiúsculas ou minúsculas, e gravá-lo com os 14 caracteres, com as letras em maiúsculas e sem máscara (DOC-062, q6).
- **FR-003**: O sistema DEVE validar o CNPJ pela mesma regra na consulta de empresa por CNPJ (ADR-033), inclusive no formato com letras, recusando o CNPJ inválido sem chamar o provedor externo.
- **FR-004**: O sistema DEVE aceitar o CEP da propriedade e o CEP do endereço do usuário com 8 dígitos, com ou sem hífen, gravá-lo só com os dígitos e recusar o formato inválido com HTTP 400, sem consultar o ViaCEP (DOC-062, q3).
- **FR-005**: O sistema DEVE validar o telefone da propriedade (quando informado) e o telefone do usuário, no autocadastro e no perfil, pelo formato da DOC-062, q4 (só do Brasil: DDD seguido de 8 números, fixo, ou de 9 números começando com 9, celular), com DDD da lista oficial da Anatel, aceitar o prefixo "+55" opcional, só com o "+", gravá-lo só com os números, sem o código do país, e responder HTTP 400 quando estiver fora do formato.
- **FR-006**: O sistema DEVE aplicar a mesma regra de cada campo no Serviço de Estrutura Organizacional e no Serviço de Usuários; o aplicativo DEVE aplicá-la no aparelho apenas para resposta rápida, valendo sempre a do servidor.
- **FR-007**: A resposta de erro DEVE ser o erro padrão de validação (ADR-011), DEVE identificar o campo recusado e o motivo (DOC-062, q5) e NÃO DEVE devolver o valor informado.
- **FR-008**: O padrão de cada campo, a regra e o código de erro de cada validação DEVEM ser registrados nos schemas dos contratos de Estrutura Organizacional e de Usuários, citando a DOC-062, no PR da spec e do plano. As regras ficam nesta spec e nos contratos, sem regra de negócio nem ADR novos (ADR-039, item 6).
- **FR-009**: A validação NÃO DEVE verificar a existência do CNPJ ou do CEP em provedor externo; a consulta externa é ajuda ao preenchimento (ADR-027 e ADR-033).
- **FR-010**: O sistema NÃO DEVE alterar os registros já gravados que não atendem às regras. A validação DEVE valer só para os campos enviados no cadastro ou na edição, a edição que não envia o campo NÃO DEVE ser bloqueada por um valor antigo, e a resposta DEVE devolver o valor gravado como está.
- **FR-011**: Cada validação DEVE ter teste automatizado com casos válidos e inválidos no serviço que a executa, e teste de contrato nas operações afetadas (`createProperty`, `updateProperty`, `lookupCompanyByDocument`, `completeMyRegistration`, `updateMyProfile`), uma verificação por cenário de aceite.

### Entidades principais

- **Propriedade**: CNPJ (único), CEP e telefone (opcional), que passam a ter formato validado.
- **Usuário**: telefone (obrigatório no autocadastro) e CEP do endereço, com formato validado.
- **Regra de formato**: definição de um campo (quantidade de caracteres, dígito verificador, normalização) e do código de erro associado, registrada nesta spec e no contrato.

## Critérios de sucesso *(obrigatório)*

### Resultados mensuráveis

- **SC-001**: 100% dos CNPJ com dígito verificador inválido ou com todos os caracteres iguais são recusados no cadastro e na edição de propriedade, e 100% dos válidos, com ou sem máscara e com ou sem letras, são aceitos.
- **SC-002**: 100% dos CEP e telefones fora do formato definido são recusados em todos os pontos de entrada (propriedade e usuário), e 100% dos válidos são aceitos.
- **SC-003**: Em todos os campos validados, o colaborador vê o campo inválido indicado antes de enviar, sem esperar a resposta do servidor.
- **SC-004**: Nenhuma resposta de erro de validação contém o valor informado de CNPJ, CEP ou telefone.
- **SC-005**: O mesmo valor recebe o mesmo resultado (aceito ou recusado) no aplicativo, no Serviço de Estrutura Organizacional e no Serviço de Usuários.
- **SC-006**: Os contratos não têm mais `PENDENTE` na validação de telefone, e cada campo validado cita a decisão de origem (DOC-062).

## Premissas

- O CPF não faz parte desta spec: o dígito verificador do CPF já está entregue (FEAT-USER-013).
- O formato do CEP (8 dígitos) já está decidido no ADR-027 e é estendido à propriedade pela DOC-062, q3; o dígito verificador do CNPJ, o CNPJ com letras e o formato do telefone estão decididos na DOC-062 (q1, q2 e q4).
- O erro de cada validação é o erro padrão de validação do ADR-011 (`VALIDATION_ERROR` com `details.field`), com o motivo (DOC-062, q5); a forma de informar o motivo é fechada no plano, pelo Tech Lead.
- O endereço estruturado da propriedade (TASK-ORG-051) e a consulta de CNPJ (TASK-ORG-054) ficam fora desta spec; ela só define a regra de formato que elas usam.
- As telas e os fluxos de propriedade e de autocadastro são das specs de Propriedades e de Autocadastro; aqui só se define a validação dos campos.
- O telefone da propriedade continua opcional, e o do autocadastro continua obrigatório.
- Depende do Serviço de Estrutura Organizacional e do Serviço de Usuários existentes, e destrava o critério de telefone da TASK-USER-029.
